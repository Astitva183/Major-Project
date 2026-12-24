"""Read-only comparisons on locked query groups. No optimization."""

import json
from collections import defaultdict

import numpy as np
import torch
from torch.nn.functional import normalize

from backend.app.services.embeddings import encode, local_encoder
from ml.sk2.source import sha
from ml.sk3.model import standardize
from ml.sk3.report import latency, top
from ml.sk5.prepare import write
from ml.sk5.report import FIELDS, interval, measures, spread
from ml.sk6.model import evidence
from ml.sk7.data import DOC, WORK, artifact, read
from ml.sk7.model import batch, panel
from ml.sk7.train import codes, restore, setup
from ml.sk7.walk import probes
from ml.skills.study import ranks


def locked():
    data, emb, train = setup()
    lock = json.loads((DOC / "lock.json").read_bytes())
    assert sha(DOC / "split.json") == lock["split"]
    models = defaultdict(list)
    for r in lock["runs"]:
        models[r["arm"]].append(restore(r, emb, train))
    return data, emb, train, models, lock["selected"]


def reference(data, p, x, bonus):
    from ml.sk4.study import load

    ref, old = load()
    idx = {node["uid"]: i for i, node in enumerate(old["nodes"])}
    ids = torch.tensor([idx.get(k, -1) for k in data["keys"]])[x]
    valid = (ids >= 0).all(1)
    assert valid.any()
    return ref(ids[valid])[:, [old["codes"].index(j) for j in p.codes]] + bonus[valid], valid


def compare(values, sel):
    return {k: interval(values[sel] - v) for k, v in values.items() if k != sel}


def masked(rows, p, models, sel, d):
    jobs = [q[0] for q in rows if q[0] in d["hidden"]]
    x = torch.full((len(jobs), 1), -1)
    c = torch.tensor([[-1, d["hidden"][j]] for j in jobs])
    y = torch.tensor([p.index[j] for j in jobs])
    mask = p.ctx[c[:, 1]] > 0
    assert not mask[torch.arange(len(y)), y].any()
    removed = torch.tensor([d["hidden"].get(j, -2) for j in p.codes])
    mask |= removed[None, :] == c[:, 1, None]
    mask[torch.arange(len(y)), y] = False

    def metric(s):
        rank = ranks(s.masked_fill(mask, -1e20), y).double()
        return torch.stack([1 / rank, rank <= 5, rank <= 10], 1).numpy()

    vals = {k: np.mean([metric(m(x, c, p)) for m in ms], 0) for k, ms in models.items()}
    vals["evidence"] = metric(p.ctx[c[:, 1]])
    return dict(
        n=len(jobs), metrics={k: interval(v) for k, v in vals.items()}, paired=compare(vals, sel)
    )


def group(rows, p, models, sel, d, vectors, task, legacy):
    x, c, y = batch(rows, p)
    k, a = p.ctx[c[:, 0]], p.ctx[c[:, 1]]
    if task == "short":
        x = x[:, :1]
    if task == "absent":
        c = torch.full_like(c, -1)
    h = p.evidence(x)[:, :, 0]
    direct, bonus = evidence(p.evidence, p.ctx, x, c)
    base = direct + bonus
    values = {}
    metrics = {}

    def add(name, ss):
        vals = np.stack([measures(s, y, h, k, a) for s in ss])
        values[name] = vals.mean(0)
        metrics[name] = dict(
            **interval(values[name]),
            seeds=vals[:, :, 0].mean(1).tolist(),
            coverage=float(np.mean([top(s).unique().numel() / len(p.codes) for s in ss])),
        )

    add("evidence", [base])
    add("direct", [h + bonus / 8])
    roots = normalize(p.evidence.visible.T.float() @ vectors)
    add("MiniLM", [normalize(vectors[x].mean(1)) @ roots.T])
    extras = defaultdict(list)
    changes = []
    distribution = []
    for name, ms in models.items():
        scores = []
        for m in ms:
            if name == sel and task == "full":
                t = {}
                s = m(x, c, p, t)
                scores.append(s)
                counts = {}
                for key, keep in [("dropGCN", "mf"), ("dropGMF", "graph")]:
                    reduced = 0.5 * standardize(t[keep]) + base
                    counts[key] = int((top(reduced) != top(s)).any(1).sum())
                    extras[key].append(reduced)
                changes.append(counts)
                extras["neural"].append(t["neural"])
                extras["noDirect"].append(t["neural"] + bonus)
                distribution.append(
                    {k: spread(t[k]) for k in ["graph", "mf", "neural", "direct", "bonus"]}
                )
                for term, drop in [
                    ("noRoot", "root"),
                    ("noFactor", "factor"),
                    ("noSoftware", 5),
                    ("noKnowledge", 6),
                    ("noActivity", 7),
                ]:
                    extras[term].append(m(x, c, p, drop=drop))
            else:
                scores.append(m(x, c, p))
        add(name, scores)
    for name, scores in extras.items():
        add(name, scores)
    soc = np.array([q[0][:2] for q in rows])
    result = dict(
        metrics=metrics,
        paired=compare(values, sel),
        changes=changes,
        distribution=distribution,
        soc={
            j: dict(
                n=int((soc == j).sum()),
                mrr={k: v[soc == j, 0].mean().item() for k, v in values.items()},
            )
            for j in sorted(set(soc))
        },
    )
    if legacy and task == "full":
        scores, valid = reference(d, p, x, bonus)
        other = measures(scores, y[valid], h[valid], k[valid], a[valid])
        current = values[sel][valid.numpy()]
        result["common"] = dict(
            n=len(other),
            SK4=interval(other),
            candidate=interval(current),
            delta=interval(current - other),
        )
    return result


def gates(z):
    sel = z["selected"]
    strict = z["strict"]

    def better(diff, delta):
        return diff["mean"][0] >= delta and diff["ci"][0][0] > 0

    ok = {k: better(strict["full"]["paired"][k], 0.01) for k in ["evidence", "GCN"]}
    ok["visible"] = better(z["visible"]["full"]["paired"]["B"], 0.005)
    ok["masked"] = strict["masked"]["paired"]["gmf"]["mean"][0] >= 0.005
    for label in ("seen", "visible"):
        ok[label + "SK4"] = all(
            z[label]["full"]["common"]["delta"]["mean"][i] >= -0.01 for i in [0, 4, 7]
        )
    for task in ("short", "absent"):
        ok[task] = strict[task]["paired"]["evidence"]["mean"][0] >= -0.02
    ok["coverage"] = strict["strictSupported"] >= 0.9
    ok["participation"] = all(all(v.values()) for v in strict["full"]["changes"]) and all(
        all(r["gradients"]["branches"])
        and r["gradients"]["root.weight"] > 0
        and r["gradients"]["factor.weight"] > 0
        for r in json.loads((DOC / "lock.json").read_bytes())["runs"]
        if r["arm"] == sel
    )
    ok["latency"] = max(strict["latency"][sel]) < 20
    ok["size"] = z["bytes"] < 64 * 1024**2
    return ok


@torch.no_grad()
def run(dev=False):
    d, emb, train, all_models, sel = locked()
    vectors = torch.tensor(encode(local_encoder(), [n["name"] for n in d["nodes"]]))
    z = dict(
        selected=sel,
        lock=sha(DOC / "lock.json"),
        fields=FIELDS,
        bytes=sum(
            f.stat().st_size
            for f in [
                artifact("fit.safetensors"),
                artifact("data.json"),
                WORK / f"{sel}-7101.safetensors",
            ]
        ),
    )
    for label in ["dev"] if dev else ["seen", "visible", "strict"]:
        legacy = label in ("seen", "visible")
        parts = ["seen", "visible"] + ([] if legacy else ["dev"] if dev else ["dev", "strict"])
        p = panel(d, emb, codes(d, *parts), train.codes, legacy, 7101)
        ms = {k: v for k, v in all_models.items() if legacy or k not in ["A", "B"]}
        queries = read(label)
        x, c, _ = batch(queries[:1], p)
        out = {
            t: group(queries, p, ms, sel, d, vectors, t, legacy)
            for t in ["full", "short", "absent"]
        }
        out.update(
            masked=masked(queries, p, ms, sel, d),
            n=len(queries),
            candidates=len(p.codes),
            latency={
                k: [latency(lambda q, m=m, p=p, c=c: m(q, c, p), x) for m in v]
                for k, v in ms.items()
            },
        )
        out["strictSupported"] = sum(j in p.index for j in d["parts"][label]) / len(
            d["parts"][label]
        )
        z[label] = out
    demo = probes(ms[sel][0], d, emb, train, p, queries)
    if not dev:
        z["checks"] = gates(z)
    return z, demo


if __name__ == "__main__":
    assert not (DOC / "results.json").exists()
    z, demo = run()
    write(DOC / "results.json", z)
    write(DOC / "walk.json", demo)
    print(z["checks"])
