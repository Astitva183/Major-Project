"""Fixed-policy grouped validation on reused public observations."""

import json
import random
from collections import defaultdict
from time import perf_counter

import numpy as np
import torch

from backend.app.services.context_graph import DOC, GEN, graph, unique
from backend.app.services.context_rank import strengths
from backend.app.services.ranking.skills import bundle
from ml.sk3.fit import historical

from .policy import compare, rank, relationships

OUT = DOC.parent / "sk9"
METRICS = "N5 N10 P5 R5 MRR hit skills activity families related degree".split()
DISCOUNT = 1 / np.log2(np.arange(2, 12))


def draw(model, d):
    rng = random.Random(9409)
    codes = d["codes"]
    jobs = list(range(len(codes)))
    rng.shuffle(jobs)
    columns = strengths()
    z = graph()
    panel = set(codes)
    shared = {k for k, col in columns.items() if len(panel.intersection(col)) >= 3}
    for pos, j in enumerate(jobs):
        c = codes[j]
        terms = torch.where(model.evidence.visible[:, j] & (model.evidence.kind < 2))[0].tolist()
        knowledge = []
        tasks = []
        for row, node in unique(z, c):
            k = row["key"]
            if node["kind"] == "Knowledge" and columns[k][c][0] >= 0.625:
                knowledge.append(k)
            if node["kind"] == "DWA" and k in shared:
                tasks.append(k)
        if len(terms) < 4 or not knowledge or len(tasks) < 2:
            continue
        yield (
            pos % 5,
            j,
            rng.sample(terms, 4),
            rng.choice(sorted(knowledge)),
            *rng.sample(sorted(tasks), 2),
        )


def metrics(order, target, share, activity, family, sim, degree):
    hits = target[order]
    total = target.sum()

    def ndcg(n):
        take = hits[:n]
        return take @ DISCOUNT[: len(take)] / DISCOUNT[: min(n, total)].sum()

    positions = np.flatnonzero(hits)
    top = order[:5]
    found = hits[:5].sum()
    return [
        ndcg(5),
        ndcg(10),
        found / 5,
        found / total,
        1 / (positions[0] + 1) if len(positions) else 0,
        float(found > 0),
        share[top].mean(),
        activity[top].mean(),
        len(set(family[top])),
        np.triu(sim[np.ix_(top, top)] == 1, 1).sum(),
        degree[top].mean(),
    ]


def values(x):
    return dict(zip(METRICS, x.tolist(), strict=True))


def summarize(records, exposures, degree, folds, groups):
    result = {}
    resample = np.random.default_rng(9409).multinomial(
        len(groups), np.full(len(groups), 1 / len(groups)), size=2000
    ) / len(groups)
    for task, arms in records.items():
        report = {}
        for name, rows in arms.items():
            arr = np.asarray(rows)
            delta = arr - arms["SK4"]
            bounds = np.quantile(resample @ delta, [0.025, 0.975], axis=0)
            counts = exposures[task][name]
            report[name] = dict(
                mean=values(arr.mean(0)),
                delta=values(delta.mean(0)),
                low=values(bounds[0]),
                high=values(bounds[1]),
                coverage=int((counts > 0).sum()),
                degree_r=float(np.corrcoef(counts, degree)[0, 1]),
            )
            if name in ("SK4", "MMR"):
                for label, ids in (("fold", folds), ("soc", groups)):
                    report[name][label] = {
                        str(g): dict(n=int((ids == g).sum()), **values(arr[ids == g].mean(0)))
                        for g in np.unique(ids)
                    }
        result[task] = report
    return result


def decision(results, p95):
    h = results["hidden"]
    a = h["MMR"]
    b = h["SK4"]
    checks = dict(
        hidden=a["delta"]["N5"] >= 0.01 and a["low"]["N5"] > 0,
        hit=a["delta"]["hit"] >= 0.01,
        activity=a["delta"]["activity"] >= 0.05,
        skills=a["delta"]["skills"] >= -0.04,
        origin=results["origin"]["MMR"]["delta"]["N5"] >= -0.03,
        families=a["delta"]["families"] >= 0,
        coverage=a["coverage"] >= 0.95 * b["coverage"],
        exposure=a["degree_r"] - b["degree_r"] <= 0.05,
        latency=p95 < 100,
        groups=all(
            row["N5"] - b["soc"][g]["N5"] >= -0.05 for g, row in a["soc"].items() if row["n"] >= 20
        ),
    )
    for n in ("one", "two", "none"):
        checks[n] = results[n + "_hidden"]["MMR"]["delta"]["N5"] >= -0.02
    return checks


@torch.no_grad()
def main():
    torch.set_num_threads(1)
    m, d, digest = bundle(GEN)
    codes = d["codes"]
    controls = {a: historical(a) for a in ("gcn", "gmf")}
    family, sim = relationships(codes)
    degree = m.evidence.visible.sum(0).numpy()
    rows = list(draw(m, d))
    assert len(set(r[1] for r in rows)) == len(rows)
    folds = np.array([r[0] for r in rows])
    groups = family[[r[1] for r in rows]]
    records = defaultdict(lambda: defaultdict(list))
    exposures = defaultdict(lambda: defaultdict(lambda: np.zeros(len(codes))))
    times = []

    def mask(key):
        col = strengths()[key]
        return np.array([c in col for c in codes])

    for prefix, n in (("", 4), ("one_", 1), ("two_", 2), ("none_", 4)):
        for _fold, j, terms, k, a, hidden in rows:
            ids = sorted(terms[:n])
            choices = [] if prefix == "none_" else [("knowledge", k), ("activity", a)]
            activity = mask(a)
            truth = mask(hidden)
            truth[j] = False
            assert truth.sum() >= 2
            start = perf_counter()
            arms, t = compare(m, codes, ids, choices)
            order, _ = rank(arms["MMR"], t["support"], sim)
            if not prefix:
                times.append(1000 * (perf_counter() - start))
            assert np.isfinite(list(arms.values())).all()
            x = torch.tensor([ids])
            for name, control in controls.items():
                arms[name] = control(x)[0].numpy()
            for task, target, omit in (
                ("hidden", truth, j),
                ("origin", np.arange(len(codes)) == j, None),
            ):
                for name, s in arms.items():
                    order, _ = rank(
                        s,
                        t["support"],
                        sim if name in ("MMR", "required") else None,
                        omit,
                        name == "required",
                    )
                    if name == "required":
                        assert activity[order].all()
                    key = prefix + task
                    records[key][name].append(
                        metrics(order, target, arms["direct"], activity, family, sim, degree)
                    )
                    exposures[key][name][order[:5]] += 1
        print(prefix, len(rows), flush=True)
    results = summarize(records, exposures, degree, folds, groups)
    assert len(times) > 100
    p95 = float(np.percentile(times[1:], 95))
    checks = decision(results, p95)
    print(checks, p95)
    write("results", dict(checkpoint=digest, n=len(rows), p95_ms=p95, checks=checks, tasks=results))


def write(name, record):
    path = OUT / (name + ".json")
    if path.exists():
        expected = json.loads(path.read_bytes())
        # The elapsed time is machine dependent. Still require the same latency decision.
        if name == "results":
            expected["p95_ms"] = record["p95_ms"]
        assert expected == record, f"Mismatch with archived {name}"
    else:
        with path.open("x") as f:
            f.write(json.dumps(record, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
