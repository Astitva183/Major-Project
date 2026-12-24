"""Locked exploratory grouped CV. Separate formula agreement from unseen DWA overlap."""

import json
from collections import defaultdict

import numpy as np
import torch

from ml.sk2.source import sha
from ml.sk3.report import latency, top
from ml.sk4.study import load
from ml.sk5.prepare import write
from ml.sk5.report import interval, spread
from ml.sk6.model import evidence
from ml.sk7.data import eligible
from ml.sk7.model import batch, panel
from ml.sk8.data import DOC, FOLDS, frame, read
from ml.sk8.model import proxy, standard
from ml.sk8.train import restore
from ml.skills.study import ranks

FIELDS = ["NDCG5", "NDCG10", "P5", "R5", "MRR"]
EXTRA = ["skill", "context", "diversity", "originRR"]


def discounts(grades):
    gains = 2.0**grades - 1
    return gains[:, :10] / torch.arange(2, 12).float().log2()


def metric(scores, grades):
    assert scores.isfinite().all() and grades.any(1).all()
    order = scores.argsort(dim=1, descending=True, stable=True)
    ranked = grades.gather(1, order)
    ideal = discounts(grades.sort(1, descending=True).values)
    dcg = discounts(ranked)
    hits = ranked[:, :5].gt(0).sum(1)
    rr = 1 / (1 + ranked.gt(0).int().argmax(1))
    return (
        torch.stack(
            [
                *((dcg[:, :k].sum(1) / ideal[:, :k].sum(1)) for k in (5, 10)),
                hits / 5,
                hits / (grades > 0).sum(1),
                rr,
            ],
            1,
        )
        .double()
        .numpy()
    )


def metrics(s, y, labels, hidden, skill, ctx, soc):
    idx = top(s)
    groups = soc[idx].sort(1).values
    diversity = (1 + (groups[:, 1:] != groups[:, :-1]).sum(1)) / 5
    detail = torch.stack(
        [skill.gather(1, idx).mean(1), ctx.gather(1, idx).mean(1), diversity, 1 / ranks(s, y)], 1
    ).numpy()
    valid = hidden.any(1)
    reduced = s.scatter(1, y[:, None], -1e20)
    return dict(
        visible=np.column_stack([metric(s, labels), detail]),
        masked=metric(reduced[valid], hidden[valid]),
    )


def outcomes(p, masks, y):
    keys = sorted({t for j in p.codes for t in masks[j]})
    index = {k: i for i, k in enumerate(keys)}
    mat = torch.zeros(len(p.codes), len(keys))
    for j, code in enumerate(p.codes):
        mat[j, [index[t] for t in masks[code]]] = 1
    return (mat[y] @ mat.T).clamp_max(3).scatter_(1, y[:, None], 0)


def locked(i):
    lock = json.loads((DOC / "typed-lock.json").read_bytes())
    assert lock["split"] == sha(DOC / "typed-split.json")
    d, emb = read(i, "data"), read(i, "emb.safetensors")
    p = panel(d, emb, sorted(j for j, v in d["rows"].items() if eligible(v)), seed=8101)
    ms = defaultdict(list)
    for r in lock["folds"][i]["runs"]:
        ms[r["arm"]].append(restore(i, r, emb))
    return d, p, ms


def evaluate(d, p, ms, masks, rows, task, ref, old):
    x, c, y = batch(rows, p)
    if task == "sparse":
        x = x[:, :1]
    if task == "absent":
        c = torch.full_like(c, -1)
    grades, _, _ = proxy(x, c, p)
    hidden = outcomes(p, masks, y)
    h = p.evidence(x)[:, :, 0]
    direct, bonus = evidence(p.evidence, p.ctx, x, c)
    soc = torch.tensor([int(j[:2]) for j in p.codes])
    values, coverage, stats = {}, {}, []

    def add(name, ss):
        items = [metrics(s, y, grades, hidden, h, bonus / 8, soc) for s in ss]
        values[name] = {k: np.mean([v[k] for v in items], 0) for k in items[0]}
        coverage[name] = float(np.mean([top(s).unique().numel() / len(p.codes) for s in ss]))

    add("direct", [h + bonus / 8])
    add("evidence", [direct + bonus])
    drop = defaultdict(list)
    for name, models in ms.items():
        if task != "full" and name not in ("sk8", "sk7", "GCN"):
            continue
        scores = []
        for model in models:
            if name == "sk8" and task == "full":
                t = {}
                s = model(x, c, p, trace=t)
                fixed = t["scale"] * (direct + bonus)
                for key, keep in [("noGCN", "mf"), ("noGMF", "graph")]:
                    drop[key].append(standard(t[keep], None) + fixed)
                drop["neural"].append(t["neural"])
                stats.append(
                    dict(
                        scale=t["scale"].item(),
                        direct=spread(fixed),
                        neural=spread(t["neural"]),
                        roots=spread(torch.pdist(t["root"])),
                        factors=spread(torch.pdist(t["factor"])),
                        students=spread(torch.pdist(t["unit"])),
                        changes=[
                            int((top(drop[k][-1]) != top(s)).any(1).sum())
                            for k in ["noGCN", "noGMF"]
                        ],
                        degree_exposure=torch.corrcoef(
                            torch.stack(
                                [
                                    p.evidence.visible.float().sum(0),
                                    top(s).flatten().bincount(minlength=len(p.codes)).float(),
                                ]
                            )
                        )[0, 1].item(),
                    )
                )
            else:
                s = model(x, c, p)
            scores.append(s)
        add(name, scores)
    for k, ss in drop.items():
        add(k, ss)
    if task == "full":
        lookup = {n["uid"]: i for i, n in enumerate(old["nodes"])}
        mapped = torch.tensor([lookup.get(u, -1) for u in d["keys"]])[x]
        good = (mapped >= 0).all(1)
        # External transductive comparator only, never feeds inductive models.
        s = ref(mapped[good])[:, [old["codes"].index(j) for j in p.codes]] + bonus[good]
        values["SK4"] = metrics(
            s, y[good], grades[good], hidden[good], h[good], bonus[good] / 8, soc
        )
        values["common"] = {
            k: v[good.numpy() if k == "visible" else good[hidden.any(1)].numpy()]
            for k, v in values["sk8"].items()
        }
    return values, dict(
        n=len(rows),
        masked=int(hidden.any(1).sum()),
        multi=int(((grades > 0).sum(1) > 1).sum()),
        coverage=coverage,
        stats=stats,
    )


def summarize(all_values):
    out = {}
    for k, values in all_values.items():
        out[k] = {}
        for task in ["visible", "masked"]:
            v = np.concatenate([q[task] for q in values])
            target = "common" if k == "SK4" else "sk8"
            base = np.concatenate([q[task] for q in all_values[target]])
            out[k][task] = dict(n=len(v), **interval(v))
            if k != "common":
                out[k][task]["delta"] = interval(base - v)
    return out


def gates(z):
    a = z["full"]
    checks = {
        k: a[k]["masked"]["delta"]["mean"][0] >= 0.01 and a[k]["masked"]["delta"]["ci"][0][0] > 0
        for k in ["sk7", "GCN", "evidence"]
    }
    checks["SK4"] = a["SK4"]["masked"]["delta"]["mean"][0] >= 0.005
    checks["visible"] = all(
        a["evidence"]["visible"]["delta"]["mean"][i] >= -0.02 for i in [0, 5, 6]
    )
    for k in ["seen", "sparse"]:
        checks[k] = z[k]["sk7"]["masked"]["delta"]["mean"][0] >= -0.02
    checks["coverage"] = min(f["candidates"] for f in z["folds"]) >= 0.9 * 920
    checks["participation"] = all(
        min(r["changes"]) > 0 for f in z["folds"] for r in f["full"]["stats"]
    )
    checks["latency"] = max(max(f["ms"]["sk8"]) for f in z["folds"]) < 20
    return checks


@torch.no_grad()
def main():
    assert not (DOC / "results.json").exists()
    ref, old = load()
    masks = frame()[-1]
    tasks = ["full", "seen", "sparse", "absent"]
    vals = {task: defaultdict(list) for task in tasks}
    z = dict(fields=FIELDS + EXTRA, lock=sha(DOC / "typed-lock.json"), folds=[])
    for i in FOLDS:
        d, p, ms = locked(i)
        fold = dict(candidates=len(p.codes))
        for task in tasks:
            rows = read(i, "seen" if task == "seen" else "cold")
            v, fold[task] = evaluate(d, p, ms, masks, rows, task, ref, old)
            for k, r in v.items():
                vals[task][k].append(r)
            fold[task]["means"] = {
                k: {t: a.mean(0).tolist() for t, a in r.items()} for k, r in v.items()
            }
        x, c, _ = batch(rows[:1], p)
        fold["ms"] = {
            k: [latency(lambda b, m=m, p=p, c=c: m(b, c, p), x) for m in models]
            for k, models in ms.items()
        }
        z["folds"].append(fold)
        print("Completed", i, flush=True)
    for task in tasks:
        z[task] = summarize(vals[task])
    z["checks"] = gates(z)
    write(DOC / "results.json", z)
    print(z["checks"])


if __name__ == "__main__":
    main()
