"""One locked comparison, including the diagnostic where direct observations exist."""

import json
from collections import defaultdict
from time import perf_counter

import numpy as np
import torch
from torch.nn.functional import normalize

from backend.app.repositories.occupation_facts import raw_tokens
from backend.app.services.embeddings import encode, local_encoder
from ml.sk2.fit import checkpoint, xy
from ml.sk2.pretrain import development
from ml.sk2.source import DOC, WORK, sha
from ml.skills.study import ranks

KEYS = ["P5", "R5", "NDCG5", "P10", "R10", "NDCG10", "MRR"]


def metrics(scores, y):
    rank = ranks(scores, y).double()
    values = []
    for k in (5, 10):
        h = (rank <= k).double()
        values.extend([h / k, h, h / (rank + 1).log2()])
    return torch.stack([*values, 1 / rank], 1).numpy()


def compare(d, rows, lock, v):
    x, y = xy(rows)
    jobs = len(d["codes"])
    edges = [set() for _ in range(jobs)]
    for j, _, i, *_ in d["train"]:
        edges[j].add(i)
    words = [set(raw_tokens(n["name"])) for n in d["nodes"]]

    def union(ids):
        return set().union(*(words[k] for k in ids))

    def overlap(q, fn, sets):
        return torch.tensor(
            [[len(a & b) for b in sets] for a in (fn([i for i in z if i >= 0]) for z in q.tolist())]
        )

    jobs_v = normalize(torch.stack([v[sorted(ids)].mean(0) for ids in edges]))

    def semantic(q):
        return normalize((v[q.clamp_min(0)] * (q >= 0)[:, :, None]).sum(1)) @ jobs_v.T

    runs = []
    values = defaultdict(list)

    def record(name, s, seed=None, timing=None):
        a = metrics(s, y)
        values[name].append(a)
        cover = s.argsort(descending=True, stable=True)[:, :5].unique().numel() / jobs
        runs.append(
            dict(
                method=name,
                seed=seed,
                coverage=cover,
                ms=timing,
                **dict(zip(KEYS, a.mean(0), strict=True)),
            )
        )

    def measure(name, fn, seed=None):
        one = x[:1]
        fn(one)
        times = []
        for _ in range(31):
            start = perf_counter()
            fn(one)
            times.append(1000 * (perf_counter() - start))
        record(name, fn(x), seed, float(np.median(times)))

    lex = list(map(union, edges))
    measure("uniform", lambda q: torch.zeros(len(q), jobs))
    measure("lexical", lambda q: overlap(q, union, lex))
    measure("direct", lambda q: overlap(q, set, edges))
    measure("MiniLM", semantic)
    for r in lock["runs"]:
        if r["design"] not in ("reference", lock["winner"]):
            continue
        model = checkpoint(r)
        measure(r["arm"], model, r["seed"])
        if r["arm"] == "joint":
            trace = {}
            model(x, trace)
            record("remove_GMF", trace["graph_score"], r["seed"])
            record("remove_GCN", trace["gmf_score"], r["seed"])
            runs[-1]["std_graph"] = trace["graph_score"].std(1).mean().item()
            runs[-1]["std_gmf"] = trace["gmf_score"].std(1).mean().item()
    idx = np.random.default_rng(2804).integers(len(y), size=(2000, len(y)))

    def ci(a):
        return dict(
            zip(KEYS, np.percentile(a[idx].mean(1), [2.5, 97.5], axis=0).T.tolist(), strict=True)
        )

    summary = {}
    joint = np.mean(values["joint"], 0)
    for name, arr in values.items():
        a = np.mean(arr, 0)
        stats = [r for r in runs if r["method"] == name]
        means = {k: np.mean([r[k] for r in stats]) for k in [*KEYS, "coverage"]}
        ms = [r["ms"] for r in stats if r["ms"] is not None]
        summary[name] = dict(
            **means,
            ms=float(np.mean(ms)) if ms else None,
            ci=ci(a),
            joint_minus_method=ci(joint - a),
        )
        print(name, *(round(z, 5) for z in means.values()), flush=True)
    groups = {}
    for kind, labels in [
        ("length", [len(ids) for _, ids in rows]),
        ("soc", [d["codes"][j][:2] for j, _ in rows]),
    ]:
        for label in sorted(set(labels)):
            mask = np.array(labels) == label
            groups[f"{kind}-{label}"] = dict(
                n=int(mask.sum()),
                **{k: float(np.mean(a, 0)[mask, -1].mean()) for k, a in values.items()},
            )
    return dict(summary=summary, runs=runs, groups=groups)


def decision(results, lock):
    s = results["final"]["summary"]
    v = results["visible"]["summary"]
    j = s["joint"]
    return dict(
        gain={k: float(j[k] - s["reference"][k]) >= 0.005 for k in ["MRR", "R5", "NDCG5"]},
        paired=s["reference"]["joint_minus_method"]["MRR"][0] > 0,
        standalone=bool(j["MRR"] >= max(s["gcn"]["MRR"], s["gmf"]["MRR"]) - 0.005),
        groups=all(
            g["n"] < 20 or g["joint"] >= g["reference"] - 0.02
            for g in results["final"]["groups"].values()
        ),
        complementary=bool(j["MRR"] > max(s["remove_GCN"]["MRR"], s["remove_GMF"]["MRR"])),
        visible=bool(v["joint"]["MRR"] >= v["reference"]["MRR"] - 0.01),
        size=all(r["bytes"] < 20000000 for r in lock["runs"] if r["file"] == lock["selected"]),
        latency=all(r["ms"] < 50 for r in results["final"]["runs"] if r["method"] == "joint"),
    )


@torch.no_grad()
def main():
    torch.set_num_threads(1)
    lock = json.loads((DOC / "lock.json").read_bytes())
    assert lock["protocol"] == sha(DOC / "protocol.md") and lock["split"] == sha(DOC / "audit.json")
    d, _, _ = development()
    assert not (DOC / "results.json").exists()
    v = torch.tensor(encode(local_encoder(), [n["name"] for n in d["nodes"]]))
    assert (
        sha(WORK / "sealed.json")
        == json.loads((DOC / "audit.json").read_bytes())["hashes"]["sealed.json"]
    )
    results = {
        k: compare(d, rows, lock, v)
        for k, rows in json.loads((WORK / "sealed.json").read_bytes()).items()
    }
    results["checks"] = decision(results, lock)
    print(results["checks"])
    (DOC / "results.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
