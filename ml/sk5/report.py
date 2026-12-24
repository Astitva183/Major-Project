"""One reserved comparison. No fitting or configuration changes."""

import json

import numpy as np
import torch
from safetensors.torch import load_file
from torch.nn.functional import normalize, softplus

from backend.app.services.embeddings import encode, local_encoder
from ml.sk2.source import sha
from ml.sk3.model import standardize
from ml.sk3.report import latency, top
from ml.sk4.study import load
from ml.sk5.model import batch
from ml.sk5.prepare import DOC, WORK, D, J, write
from ml.sk5.train import checked, inputs, restore
from ml.sk5.walk import pairs
from ml.skills.study import ranks

FIELDS = ["MRR", "P5", "R5", "NDCG5", "skill", "knowledge", "activity", "context"]


def measures(scores, y, h, k, a):
    rank = ranks(scores, y).double()
    hit = (rank <= 5).double()
    ids = top(scores)
    return torch.stack(
        [
            1 / rank,
            hit / 5,
            hit,
            hit / (rank + 1).log2(),
            *(v.gather(1, ids).mean(1) for v in [h, k, a, (k + 2 * a) / 3]),
        ],
        1,
    ).numpy()


def interval(data):
    n = len(data)
    ids = np.random.default_rng(5105).integers(n, size=(2000, n))
    return dict(
        mean=data.mean(0).tolist(),
        ci=np.percentile(data[ids].mean(1), [2.5, 97.5], axis=0).T.tolist(),
    )


def summarize(scores, y, h, k, a, codes):
    result = {}
    base = measures(scores["SK4"], y, h, k, a)
    soc = np.array([codes[i][:2] for i in y])
    for name, s in scores.items():
        vals = measures(s, y, h, k, a)
        result[name] = dict(
            **interval(vals),
            delta=interval(vals - base),
            coverage=top(s).unique().numel() / J,
            groups={
                g: [int((soc == g).sum()), *vals[soc == g].mean(0).tolist()]
                for g in sorted(set(soc))
            },
        )
    return result


def masked(rows, models, graph):
    y, t = torch.tensor(rows).T
    x = torch.full_like(t[:, None], -1)
    c = torch.stack([-torch.ones_like(t), t], 1)
    mask = graph["known"][:, J + D + t].T.contiguous()
    assert mask[torch.arange(len(y)), y].all()
    mask[torch.arange(len(y)), y] = False
    # Another job sharing this activity can also have its edge withheld.
    assert not graph["ctx"][t, y].any()
    assert not ((graph["ctx"][t] > 0) & ~mask).any()
    scores = {"SK4": graph["ctx"][t] * 8}
    scores.update({n: m(x, c) for n, m in models.items()})
    for variant in ("full", "wide"):
        emb = load_file(checked(variant + ".safetensors"))
        scores[variant] = -torch.cdist(emb["e"][J + D + t] - emb["r"][7], emb["e"][:J])
    result = {}
    for name, s in scores.items():
        rank = ranks(s.masked_fill(mask, -1e20), y).double()
        vals = torch.stack([1 / rank, rank == 1, rank <= 5, rank <= 10], 1).numpy()
        if name == "SK4":
            base = vals
        result[name] = dict(**interval(vals), delta=interval(vals - base))
    return result


def spread(values):
    return [
        values.mean().item(),
        values.std(correction=0).item(),
        values.min().item(),
        values.max().item(),
    ]


@torch.no_grad()
def evaluate(part):
    ref, d = load()
    lock = json.loads((DOC / "lock.json").read_bytes())
    assert lock["projection"] == sha(DOC / "projection.json")
    models = {row["file"].split(".")[0]: restore(ref, row) for row in lock["runs"]}
    row = lock["runs"][lock["selected"]]
    selected = list(models)[lock["selected"]]
    m = models[selected]
    examples = pairs(m, d)
    vectors = torch.tensor(encode(local_encoder(), [node["name"] for node in d["nodes"]]))
    roots = normalize(ref.evidence.visible.T.float() @ vectors)
    graph = load_file(checked("graph.safetensors"))
    z = inputs(part)
    x, c, y = batch(z["full"])
    k, a = m.ctx[c[:, 0]], m.ctx[c[:, 1]]
    assert torch.all(k[torch.arange(len(y)), y] > 0) and torch.all(a[torch.arange(len(y)), y] > 0)
    record = dict(
        selected=selected,
        fields=FIELDS,
        lock=sha(DOC / "lock.json"),
        pairs=examples,
        masked=masked(z["masked"], models, graph),
    )
    for task, q, ctx in [
        ("full", x, c),
        ("short", x[:, :1], c),
        ("absent", x, torch.full_like(c, -1)),
    ]:
        support = ref.evidence(q)[:, :, 0]
        match = (k + 2 * a) / 3 if task != "absent" else torch.zeros_like(k)
        scores = {
            "SK4": ref(q) + 8 * match,
            "direct": support,
            "enriched": support + match,
            "MiniLM": normalize(vectors[q].mean(1)) @ roots.T,
        }
        scores.update({n: model(q, ctx) for n, model in models.items()})
        if task == "full":
            trace = {}
            s = m(q, ctx, trace)
            assert torch.equal(s, scores[selected])
            scores["evidenceOnly"] = trace["evidence"]
            scores["neuralOnly"] = trace["neural"]
            drops = {}
            for branch, key in [("GCN", "mf"), ("GMF", "graph")]:
                reduced = standardize(trace[key]) + trace["evidence"]
                scores["drop" + branch] = reduced
                drops[branch] = int((top(s) != top(reduced)).any(1).sum())
            gated = {}
            models["gated-5102"](q, ctx, gated)
            record.update(
                removals=drops,
                coefficients=softplus(m.raw).tolist(),
                heads=m.head.tolist(),
                gated=spread(gated["gate"]),
                distributions={
                    key: spread(trace[key])
                    for key in ["direct", "bonus", "neural", "graph", "mf", "evidence"]
                },
                latency={
                    n: latency(lambda b, model=model: model(b, c[:1]), x)
                    for n, model in models.items()
                },
            )
            record["latency"]["SK4"] = latency(lambda b, match=match: ref(b) + 8 * match[:1], x)
        record[task] = summarize(scores, y, support, k, a, d["codes"])
    f = record["full"][selected]
    diff = f["delta"]
    groups = record["full"]["SK4"]["groups"]
    record["checks"] = dict(
        mrr=diff["mean"][0] >= 0.01 and diff["ci"][0][0] > 0,
        context=diff["mean"][-1] >= 0.01,
        skill=diff["mean"][4] >= -0.02,
        absent=record["absent"][selected]["delta"]["mean"][0] >= -0.02,
        masked=record["masked"][selected]["delta"]["mean"][0] >= -0.02,
        disciplines=all(v[0] < 10 or f["groups"][g][1] >= v[1] - 0.1 for g, v in groups.items()),
        branches=all(row["gradients"]["branches"]) and all(record["removals"].values()),
        internal=all(
            all(p["maximum_change"][k] > 0 for k in ["student", "weights", "gcn", "gmf"])
            for p in examples
        ),
        runtime=record["latency"][selected] < 20
        and sum(
            (WORK / name).stat().st_size
            for name in [row["file"], "full.safetensors", "graph.safetensors", "keys.json"]
        )
        < 30 * 1024**2,
    )
    return record


if __name__ == "__main__":
    path = DOC / "results.json"
    assert not path.exists()
    result = evaluate("final")
    write(path, result)
    print(result["checks"])
