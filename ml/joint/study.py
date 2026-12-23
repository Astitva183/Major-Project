"""Fixed exploratory protocol. Only aggregates and a fictional trace leave this process."""

import json
import platform
import sys
from collections import Counter
from copy import deepcopy

import torch
import torch_geometric

from backend.app.services.embeddings import read_index
from backend.app.services.graph_service import graph_from_snapshot
from ml.export_graph import export_graph
from ml.joint.model import RELATIONS, Joint, graph_free, observations, panel, swap
from ml.scibs.mapping import require
from ml.scibs.models import (
    Ordinal,
    expected,
    fit_encoder,
    inputs,
    linear,
    ridge,
    tensors,
    transform,
)
from ml.scibs_dev import demo
from ml.scibs_dev.data import DEVELOPMENT, development
from ml.scibs_dev.experiment import SEEDS, grid
from ml.scibs_dev.network import Model, adjacency, blend, metrics, ndcg, objective, public_inputs

DRAWS = ("swap481", "swap482", "swap483")
ARMS = (
    "joint",
    "combined",
    *DRAWS,
    "graph_free",
    "no_relation",
    "no_weight",
    "uniform",
    "no_semantics",
    "gmf",
    "original",
    "optimized",
)


def fit(model, call, x, y, v, z, kind):
    opt = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=0.0001)
    best = -1
    curve = []
    for epoch in range(1, 141):
        model.train()
        opt.zero_grad()
        error = objective(call(x), y, kind)
        require(torch.isfinite(error))
        error.backward()
        if epoch == 1:
            gradients = {
                n: p.grad.norm().item() for n, p in model.named_parameters() if p.grad is not None
            }
        opt.step()
        model.eval()
        with torch.no_grad():
            a = call(v)
            score = ndcg(expected(a), z, 10)
            curve.append([error.item(), objective(a, z, kind).item(), score])
            if score > best:
                state = deepcopy(model.state_dict())
                best, chosen = score, epoch
            if epoch - chosen >= 30:
                break
    model.load_state_dict(state)
    with torch.no_grad():
        return call(v), dict(
            epoch=chosen,
            curve=curve,
            gradients=gradients,
            parameters=sum(p.numel() for p in model.parameters()),
        )


def student_scores(scores, z):
    finite = z.isfinite()
    gain = (z - 1).nan_to_num()
    discounts = 1 / torch.arange(2, 12, dtype=torch.float64).log2()
    ranked = scores.masked_fill(~finite, -torch.inf).argsort(descending=True, stable=True)[:, :10]
    ideal = (gain.sort(descending=True).values[:, :10] * discounts).sum(1)
    require((finite.sum(1) >= 10).all() and (ideal > 0).all())
    values = (gain.gather(1, ranked) * discounts).sum(1) / ideal
    require(abs(values.mean().item() - ndcg(scores, z, 10)) < 1e-10)
    return values


def contrasts(per_student):
    avgs = {name: torch.stack(rows).mean(0) for name, rows in per_student.items()}
    avgs["swaps"] = torch.stack([avgs[n] for n in DRAWS]).mean(0)
    sample = avgs["joint"]
    ids = torch.randint(
        len(sample), (2000, len(sample)), generator=torch.Generator().manual_seed(42)
    )
    result = {}
    for name, value in avgs.items():
        delta = sample - value
        ci = torch.quantile(delta[ids].mean(1), delta.new_tensor([0.025, 0.975]))
        result[name] = [delta.mean().item(), *ci.tolist()]
    return result


@torch.no_grad()
def fictional(model, codes, encoder, names):
    levels = [4, 3, 4, 6, 7, 6]
    six, _ = demo.score_answers([8 - n if i in (3, 6) else n for n in levels for i in range(10)])
    x = transform(six, encoder)
    logits, p, msg, att, h, g, f, score = model.components(x)
    ratings = expected(logits)[0]
    j = codes.index("15-2021.00")
    d = model.data
    a = att[j, 0]
    i = int(a.argmax())
    graph = (g[0, j] * model.head.weight[0, :32]).sum()
    factor = (f[0, j] * model.head.weight[0, 32:]).sum()
    offset = model.head.bias[0] + model.bias[j]
    torch.testing.assert_close(graph + factor + offset, score[0, j])
    return dict(
        profile=x[0].tolist(),
        student=p[0, :6].tolist(),
        job=codes[j],
        degree=int(d.mask[j].sum()),
        concept=names[int(d.ids[j, i])],
        relation=RELATIONS[int(d.types[j, i])],
        weight=d.values[j, i].item(),
        message=msg[j, i, :6].tolist(),
        energy=float(p[0] @ msg[j, i] / 32**0.5),
        attention=a[i].item(),
        context=h[0, j, :6].tolist(),
        graph_product=g[0, j, :6].tolist(),
        factor_product=f[0, j, :6].tolist(),
        graph=graph.item(),
        factor=factor.item(),
        offset=offset.item(),
        score=score[0, j].item(),
        cuts=(score[0, j] - logits[0, j]).tolist(),
        logits=logits[0, j].tolist(),
        tails=logits[0, j].sigmoid().tolist(),
        rating=ratings[j].item(),
        rank=int((ratings.argsort(descending=True, stable=True) == j).nonzero().item()) + 1,
        top=[
            (codes[i], ratings[i].item()) for i in ratings.argsort(descending=True, stable=True)[:5]
        ],
    )


def load():
    train, valid, codes, generation = development()
    require((len(train), len(valid), len(codes)) == (204, 43, 48) and codes == sorted(set(codes)))
    cfg = demo.get_settings()
    snap = demo.CatalogueRepository(cfg.catalogue_path).snapshot()
    require(snap.generation == generation and DEVELOPMENT == demo.LOCK["development"])
    graph = graph_from_snapshot(snap)
    labels = read_index(graph, cfg.embedding_path)
    public = export_graph(graph, labels)
    require(public.metadata == demo.LOCK["graph"] and demo.LOCK["gcn_weight"] == 0)
    by_id = {n["uid"]: n["name"] for n in graph.nodes if "name" in n}
    return (
        train,
        valid,
        codes,
        public,
        observations(graph, labels),
        torch.tensor(labels.vectors),
        [by_id[uid] for uid in labels.uids],
    )


def run():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    train, valid, codes, public, edges, vectors, names = load()
    raw, y = tensors(train)
    val, z = tensors(valid)
    require(y.isfinite().sum() == 9763 and z.isfinite().sum() == 2056)
    encoder = fit_encoder(raw)
    x, v = transform(raw, encoder), transform(val, encoder)
    means = y.nanmean(0)
    idx = inputs(public, codes)
    adj = adjacency(public)
    data = panel(edges, codes, vectors)
    panels = {"graph_free": graph_free(len(codes))}
    info = dict(
        python=platform.python_version(),
        torch=str(torch.__version__),
        pyg=torch_geometric.__version__,
        machine=platform.machine(),
        development=DEVELOPMENT,
        graph=public.metadata,
        counts=dict(Counter(RELATIONS[int(i)] for i in data.types[data.mask])),
        shape=list(data.ids.shape),
        overlap={},
    )
    for name in DRAWS:
        alt = panel(swap(edges, int(name[-3:])), codes, vectors)
        require(torch.equal(alt.mask, data.mask) and torch.equal(alt.types, data.types))
        info["overlap"][name] = sum(
            len(set(a[m].tolist()) & set(b[m].tolist()))
            for a, b, m in zip(data.ids, alt.ids, data.mask, strict=True)
        ) / int(data.mask.sum())
        panels[name] = alt
    runs = []
    paired = {}

    def record(name, seed, scores, **kw):
        runs.append(dict(name=name, seed=seed, **metrics(scores, z), **kw))
        paired.setdefault(name, []).append(student_scores(scores, z))

    record("mean", None, means.expand_as(z), parameters=len(codes))
    record("ridge", None, linear(v, ridge(x, y, 0.1)), parameters=13 * len(codes))
    for seed in SEEDS:
        logits = {}
        for name in ARMS:
            torch.manual_seed(seed)
            if name == "original":
                model = Ordinal("gcn", public)
            elif name in {"gmf", "optimized"}:
                c = grid()["gmf" if name == "gmf" else "combined_center"]
                model = Model(c, 12, public_inputs(public, adj, idx, c.graph), means)
            else:
                model = Joint(panels.get(name, data), means, name)

            def forward(a, net=model):
                return net(a, idx, public) if isinstance(net, Ordinal) else net(a)

            kind = "combined" if name in {"optimized", "combined"} else "ordinal"
            pred, stats = fit(model, forward, x, y, v, z, kind)
            record(name, seed, expected(pred), **stats)
            if name in {"gmf", "optimized"}:
                logits[name] = pred
            if seed == 42 and name == "joint":
                info["fictional"] = fictional(model, codes, encoder, names)
            print(seed, name, stats["epoch"], file=sys.stderr, flush=True)
        fused = blend(
            lambda logits=logits: logits["optimized"],
            lambda logits=logits: logits["gmf"],
            0,
            "logits",
        )
        require(torch.equal(fused, expected(logits["gmf"])))
        record("fusion", seed, fused)
    return dict(info=info, runs=runs, contrasts=contrasts(paired))


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
