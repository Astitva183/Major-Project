"""Locked evaluation. Average per-origin metrics, then resample paired origins."""

import json
from collections import defaultdict

import numpy as np
import torch
from safetensors.torch import load_file

from ml.sk2.source import sha
from ml.sk3.model import standardize
from ml.sk3.report import latency, top
from ml.sk4.study import load
from ml.sk5.model import batch
from ml.sk5.prepare import D, J, write
from ml.sk5.report import FIELDS, interval, measures, spread
from ml.sk6.data import DOC, WORK, artifact, rows
from ml.sk6.model import COEFF, evidence
from ml.sk6.train import restore
from ml.sk6.walk import walkthrough
from ml.skills.study import ranks


def locked():
    ref, d = load()
    lock = json.loads((DOC / "lock.json").read_bytes())
    assert lock["split"] == sha(DOC / "split.json") and lock["coefficients"] == COEFF
    models = defaultdict(list)
    for row in lock["runs"]:
        models[row["arm"]].append(restore(ref, row))
    return ref, d, models, lock["selected"], load_file(artifact("graph.safetensors"))


def compare(values, selected):
    tests = [
        (selected, other)
        for other in ["A", "GCN", "evidence", "matched", "SK4", "B", "C"]
        if other in values and other != selected
    ]
    tests.extend([("generated", "id"), ("B", "A"), ("B", "GCN"), ("B", "evidence")])
    return {f"{a}-{b}": interval(values[a] - values[b]) for a, b in tests}


def masked(data, models, selected, g):
    y = torch.tensor([q[0] for q in data])
    t = g["hidden"][y]
    assert (t >= 0).all() and not g["ctx"][t, y].any()
    x = torch.full_like(t[:, None], -1)
    c = torch.stack([-torch.ones_like(t), t], 1)
    mask = g["known"][:, J + D + t].T.contiguous()
    mask[torch.arange(len(y)), y] = False
    assert not ((g["ctx"][t] > 0) & ~mask).any()

    def score(s):
        rank = ranks(s.masked_fill(mask, -1e20), y).double()
        return torch.stack([1 / rank, rank <= 5, rank <= 10], 1).numpy()

    values = {
        k: np.mean([score(m(x, c)) for m in ms], axis=0)
        for k, ms in models.items()
        if k != "matched"
    }
    values["evidence"] = score(g["ctx"][t])
    return dict(
        metrics={k: interval(v) for k, v in values.items()}, paired=compare(values, selected)
    )


def evaluate(data, models, selected, g, ref, d, task):
    x, c, y = batch(data)
    k, a = g["ctx"][c[:, 0]], g["ctx"][c[:, 1]]
    if task == "short":
        x = x[:, :1]
    if task == "absent":
        c = torch.full_like(c, -1)
    h = ref.evidence(x)[:, :, 0]
    direct, bonus = evidence(ref.evidence, g["ctx"], x, c)
    values = {}
    summaries = {}

    def add(name, scores):
        result = np.array([measures(s, y, h, k, a) for s in scores])
        values[name] = result.mean(0)
        summaries[name] = dict(
            **interval(values[name]),
            seed_mrr=result[:, :, 0].mean(1).tolist(),
            coverage=float(np.mean([top(s).unique().numel() / J for s in scores])),
        )

    add("SK4", [ref(x) + bonus])
    add("direct", [h + bonus / 8])
    add("evidence", [direct + bonus])
    extra = defaultdict(list)
    stats = []
    for name, ms in models.items():
        scores = []
        for m in ms:
            if name == selected and task == "full":
                t = {}
                scores.append(m(x, c, t))
                scale = 0.5 if selected == "half" else 1
                for omit, keep in [("dropGCN", "mf"), ("dropGMF", "graph")]:
                    extra[omit].append(scale * standardize(t[keep]) + direct + bonus)
                extra["neural"].append(t["neural"])
                extra["noKnowledge"].append(m(x, c, drop=6))
                extra["noActivity"].append(m(x, c, drop=7))
                q = t["factors"]
                stats.append(
                    dict(
                        **{k: spread(t[k]) for k in ["graph", "mf", "neural", "direct", "bonus"]},
                        distinct=q.unique(dim=0).size(0),
                        factor_norm=spread(q.norm(dim=1)),
                        distance=spread(torch.pdist(q)),
                    )
                )
            else:
                scores.append(m(x, c))
        add(name, scores)
    for name, scores in extra.items():
        add(name, scores)
    soc = np.array([d["codes"][i][:2] for i in y])
    groups = {
        s: dict(
            n=int((soc == s).sum()),
            mrr={k: v[soc == s, 0].mean().item() for k, v in values.items()},
        )
        for s in sorted(set(soc))
    }
    return dict(
        metrics=summaries, paired=compare(values, selected), groups=groups, distributions=stats
    )


def gates(z):
    sel = z["selected"]
    cold = z["cold"]["full"]

    def gain(pair, amount):
        d = cold["paired"][pair]
        return d["mean"][0] >= amount and d["ci"][0][0] > 0

    ok = {k: gain(sel + "-" + k, 0.01) for k in ["A", "GCN", "evidence"]}
    ok["standalone"] = gain("generated-id", 0)
    for label in ["cold", "seen"]:
        for method in ["matched", "SK4"]:
            pair = sel + "-" + method
            ok[label + method] = all(
                z[label]["full"]["paired"][pair]["mean"][i] >= -0.01 for i in [0, 4, 7]
            )
            for task in ["short", "absent"]:
                ok[label + method + task] = z[label][task]["paired"][pair]["mean"][0] >= -0.02
    ok["masked"] = all(
        z[label]["masked"]["paired"][sel + "-A"]["mean"][0] >= -0.01 for label in ["cold", "seen"]
    )
    ok["groups"] = all(
        v["n"] < 10 or v["mrr"][sel] >= v["mrr"]["matched"] - 0.10 for v in cold["groups"].values()
    )
    ok["cost"] = max(z["ms"][sel]) < 20 and z["bytes"] < 32 * 1024**2
    ok["context"] = all(
        all(p["changes"][k] > 0 for k in ["student", "weights", "gcn", "gmf"]) for p in z["pairs"]
    )
    ok["gradients"] = all(
        all(r["gradients"]["branches"])
        and all(
            r["gradients"][k] > 0
            for k in [
                "generator.weight",
                "query.weight",
                "message.weight",
                "context.weight",
                "skill.weight",
            ]
        )
        for r in json.loads((DOC / "lock.json").read_bytes())["runs"]
        if r["arm"] == sel
    )
    return ok


@torch.no_grad()
def run(dev=False):
    ref, d, models, sel, g = locked()
    z = dict(selected=sel, lock=sha(DOC / "lock.json"), fields=FIELDS)
    for label in ["dev"] if dev else ["seen", "cold"]:
        data = rows(label)
        z[label] = {
            task: evaluate(data, models, sel, g, ref, d, task)
            for task in ["full", "short", "absent"]
        }
        z[label]["masked"] = masked(data, models, sel, g)
    m = models[sel][0]
    z.update(walkthrough(m, d, g, data[0]))
    x, c, _ = batch(data[:1])
    z["ms"] = {k: [latency(lambda q, m=m: m(q, c), x) for m in ms] for k, ms in models.items()}
    z["ms"]["SK4"] = [
        latency(lambda q: ref(q) + 8 * (g["ctx"][c[0, 0]] + 2 * g["ctx"][c[0, 1]]) / 3, x)
    ]
    z["bytes"] = sum(
        p.stat().st_size
        for p in [
            artifact("graph.safetensors"),
            artifact("embedding.safetensors"),
            WORK / f"{sel}-6101.safetensors",
        ]
    )
    if not dev:
        z["checks"] = gates(z)
    return z


if __name__ == "__main__":
    path = DOC / "results.json"
    assert not path.exists()
    z = run()
    write(path, z)
    print(z["checks"])
