"""Fixed development sweep. No test input or finalization action."""

import argparse
import os
import platform
from copy import deepcopy
from dataclasses import asdict, replace
from importlib.metadata import version
from statistics import median
from time import perf_counter_ns

import torch
from torch.nn import functional as F

from evaluation.panel import private_folder
from ml.export_graph import load_graph
from ml.scibs.data import encode, write
from ml.scibs.mapping import require
from ml.scibs.models import PENALTIES, Ordinal, expected, fit, inputs, linear, ridge
from ml.scibs_dev.data import DEVELOPMENT, development, features, questionnaire
from ml.scibs_dev.network import (
    Config,
    Model,
    adjacency,
    blend,
    metrics,
    ndcg,
    objective,
    public_inputs,
    scorer,
)

SEEDS = (42, 73, 101)


def grid():
    base = Config()
    full = replace(base, residual=True, factors=True, bias=True)
    gmf = replace(full, layers=0, residual=False, mlp=False, graph="self")
    return {
        "plain": base,
        "one": replace(base, layers=1),
        "three": replace(base, layers=3),
        "residual": replace(base, residual=True),
        "bias": replace(base, bias=True),
        "factors": replace(base, factors=True),
        "full": full,
        "no_residual": replace(full, residual=False),
        "no_factors": replace(full, factors=False),
        "no_bias": replace(full, bias=False),
        "graph_free": replace(full, graph="self"),
        "no_semantics": replace(full, graph="no_semantics"),
        "shuffled": replace(full, graph="shuffle"),
        "rewired": replace(full, graph="rewire"),
        "small": replace(full, width=16),
        "wide": replace(full, width=64),
        "no_dropout": replace(full, dropout=0),
        "heavy_dropout": replace(full, dropout=0.4),
        "slow": replace(full, lr=0.003),
        "fast": replace(full, lr=0.03),
        "decay": replace(full, decay=0.005),
        "unpenalized": replace(full, decay=0),
        "long": replace(full, epochs=240, patience=240),
        "pair": replace(full, objective="pair"),
        "combined": replace(full, objective="combined"),
        "centered": replace(base, center=True),
        **{
            f"center_{mode}": replace(full, objective="combined", center=True, graph=mode)
            for mode in ("self", "no_semantics", "shuffle", "rewire")
        },
        "combined_center": replace(full, objective="combined", center=True),
        "combined_free": replace(full, objective="combined", graph="self"),
        "combined_both": replace(full, objective="combined", features="both"),
        "combined_both_free": replace(full, objective="combined", features="both", graph="self"),
        "combined_items": replace(full, objective="combined", features="items"),
        "gmf": gmf,
        "gmf_both_pair": replace(gmf, features="both", objective="pair"),
        "gmf_both_combined": replace(gmf, features="both", objective="combined"),
        "gmf_items_combined": replace(gmf, features="items", objective="combined"),
        "gmf_both_mlp": replace(gmf, features="both", mlp=True),
        "gmf_mlp": replace(gmf, mlp=True),
        "gmf_small": replace(gmf, width=16),
        "gmf_pair": replace(gmf, objective="pair"),
        "gmf_combined": replace(gmf, objective="combined"),
        **{
            f"{k}_{f}": replace(c, features=f)
            for k, c in (("full", full), ("gmf", gmf))
            for f in ("items", "both")
        },
    }


def train(c, seed, design, y, z, public):
    torch.manual_seed(seed)
    x, v = design[c.features]
    model = Model(c, x.size(1), public, y.nanmean(0))
    optimizer = torch.optim.Adam(model.parameters(), lr=c.lr, weight_decay=c.decay)
    curve = []
    best = -1
    for epoch in range(1, c.epochs + 1):
        model.train()
        optimizer.zero_grad()
        error = objective(model(x), y, c.objective)
        error.backward()
        optimizer.step()
        model.eval()
        with torch.no_grad():
            logits = model(v)
            score = ndcg(expected(logits), z, 10)
            curve.append([error.item(), objective(logits, z, c.objective).item(), score])
            if score > best:
                best, chosen, state = score, epoch, deepcopy(model.state_dict())
            if epoch - chosen >= c.patience:
                break
    model.load_state_dict(state)
    with torch.no_grad():
        pred = model(v)
    return model, pred, dict(seed=seed, epoch=chosen, curve=curve, **metrics(expected(pred), z))


def cosine(x):
    dots = F.normalize(x) @ F.normalize(x).T
    return dots.triu(1).sum().item() * 2 / (len(x) * (len(x) - 1))


def correlation(a, b):
    return torch.corrcoef(torch.stack([a, b]))[0, 1].item()


def original(train_rows, valid_rows, codes, g, idx, design, y, z):
    weights, info = fit(dict(train=train_rows, valid=valid_rows, codes=codes), g)
    nodes = g.occupation_indices[idx]
    mask = torch.zeros_like(g.x[:, 0], dtype=torch.bool)
    mask[g.occupation_indices] = True
    src, dst = g.edge_index
    degree = torch.bincount(src, minlength=len(mask))
    neighbors = torch.zeros((len(mask), len(mask)))
    neighbors[src, dst] = 1
    jobs = neighbors[nodes]
    common = jobs @ jobs.T
    sizes = degree[nodes].float()
    jac = common / (sizes[:, None] + sizes - common)
    target = y.nanmean(0)
    concepts = g.x[~mask, :-4]
    kind = g.x[~mask, -4:].argmax(1)
    pairs = torch.triu_indices(len(kind), len(kind), 1)
    same = kind[pairs[0]] == kind[pairs[1]]
    similarity = (F.normalize(concepts) @ F.normalize(concepts).T)[pairs[0], pairs[1]]
    diagnostics = dict(
        degree_min=int(sizes.min()),
        degree_max=int(sizes.max()),
        unique_neighborhoods=len(jobs.unique(dim=0)),
        isolated=int((sizes == 0).sum()),
        mean_jaccard=jac.triu(1).sum().item() * 2 / (len(nodes) * (len(nodes) - 1)),
        concept_norm_min=concepts.norm(dim=1).min().item(),
        same_kind_cosine=similarity[same].mean().item(),
        other_kind_cosine=similarity[~same].mean().item(),
        centroid_cosine=cosine(g.career_centroids[idx]),
        target_sd=target.std(correction=0).item(),
        target_degree=correlation(target, sizes),
    )
    baselines = {"item_mean": metrics(target.expand_as(z), z)}
    with torch.no_grad():
        for k in ("gcn", "gmf"):
            model = Ordinal(k, g)
            model.load_state_dict(weights[k])
            model.eval()
            score = expected(model(design["six"][1], idx, g))
            baselines[k] = metrics(score, z)
            if k == "gcn":
                first = model.rank.conv1(g.x, g.edge_index).relu()
                last = model.rank.conv2(first, g.edge_index)
                mu = score.mean(0)
                diagnostics.update(
                    first_cosine=cosine(first[nodes]),
                    second_cosine=cosine(last[nodes]),
                    prediction_degree=correlation(mu, sizes),
                    prediction_target=correlation(mu, target),
                    predicted_item_sd=mu.std(correction=0).item(),
                    overall_bias=(score - z).nanmean().item(),
                )
        for name, (x, v) in design.items():
            for p in PENALTIES:
                baselines[f"ridge_{name}_{p}"] = metrics(linear(v, ridge(x, y, p)), z)
    return diagnostics, baselines, info


@torch.inference_mode()
def benchmark(model, v):
    raw = model
    fast = scorer(model)
    require(torch.equal(raw(v), fast(v)))

    def time(fn):
        times = []
        for row in v.split(1):
            start = perf_counter_ns()
            fn(row)
            times.append((perf_counter_ns() - start) / 1e6)
        return median(times)

    return {"raw_ms": time(raw), "cached_ms": time(fast)}


@torch.inference_mode()
def fusion_time(left, right, a, b, alpha, rule):
    def both(x, y):
        first, second = left(x), right(y)
        return blend(lambda: first, lambda: second, alpha, rule)

    g = scorer(left) if alpha else None
    m = scorer(right) if alpha != 1 else None

    def fast(x, y):
        return blend(lambda: g(x), lambda: m(y), alpha, rule)

    require(torch.equal(both(a, b), fast(a, b)))

    def measure(fn):
        times = []
        for x, y in zip(a.split(1), b.split(1), strict=True):
            t = perf_counter_ns()
            fn(x, y)
            times.append((perf_counter_ns() - t) / 1e6)
        return median(times)

    return dict(raw_ms=measure(both), cached_ms=measure(fast))


def run(source, out):
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    a, b, codes, generation = development()
    items = questionnaire(source, [x for x, _ in a + b])
    design, y, z, qa = features(a, b, items)
    g = load_graph()
    require(generation == g.metadata["catalogue_generation"])
    idx = inputs(g, codes)
    diagnostics, baselines, info = original(a, b, codes, g, idx, design, y, z)
    configs = grid()
    meta = dict(
        development=DEVELOPMENT,
        environment=dict(
            python=platform.python_version(),
            system=platform.system(),
            machine=platform.machine(),
            torch=version("torch"),
            pyg=version("torch-geometric"),
        ),
        selection="Highest mean per-seed peak validation NDCG@10",
        optimizer="Adam",
        seeds=SEEDS,
        training_students=len(a),
        validation_students=len(b),
        training_ratings=int(y.isfinite().sum()),
        validation_ratings=int(z.isfinite().sum()),
        eligible={
            str(k): int(((z.isfinite().sum(1) >= k) & (z.nan_to_num().amax(1) > 1)).sum())
            for k in (5, 10)
        },
        features=qa,
        diagnostics=diagnostics,
        graph=g.metadata,
        baselines=baselines,
        original=info,
        configs={k: asdict(c) for k, c in configs.items()},
    )
    write(out / "setup.json", encode(meta))
    adj = adjacency(g)
    public = {
        mode: public_inputs(g, adj, idx, mode)
        for mode in sorted({c.graph for c in configs.values()})
    }
    snapshots = {}
    results = {}
    predictions = {}
    timing = {}
    for name, c in configs.items():
        runs = []
        predictions[name] = []
        for seed in SEEDS:
            model, pred, row = train(c, seed, design, y, z, public[c.graph])
            runs.append(row)
            predictions[name].append(pred)
            if seed == 42:
                snapshots[name] = model
            if seed == 42 and name in ("plain", "full", "gmf", "graph_free"):
                timing[name] = benchmark(model, design[c.features][1])
        results[name] = runs
        write(out / (name + ".json"), encode(runs))
        print(name, round(sum(r["n10"] for r in runs) / len(runs), 4), flush=True)

    def mean(name):
        return sum(r["n10"] for r in results[name]) / len(SEEDS)

    gcn = max((k for k, c in configs.items() if c.layers and c.graph == "public"), key=mean)
    gmf = max((k for k, c in configs.items() if not c.layers), key=mean)
    fusion = {}
    for rule in ("logits", "ratings"):
        for i in range(11):
            alpha = i / 10
            fusion[f"{rule}_{alpha}"] = [
                metrics(blend(lambda a=left: a, lambda b=right: b, alpha, rule), z)
                for left, right in zip(predictions[gcn], predictions[gmf], strict=True)
            ]
    winner = max(fusion, key=lambda k: sum(r["n10"] for r in fusion[k]))
    rule, weight = winner.split("_")
    timing["selected"] = fusion_time(
        snapshots[gcn],
        snapshots[gmf],
        design[configs[gcn].features][1],
        design[configs[gmf].features][1],
        float(weight),
        rule,
    )
    write(
        out / "selection.json",
        encode(dict(gcn=gcn, gmf=gmf, fusion=fusion, timing=timing, winner=winner, seeds=SEEDS)),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    os.umask(0o077)
    run(private_folder(args.source), private_folder(args.out))
