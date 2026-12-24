"""Run CC-OC1 from the approved development object. No checkpoint or row-level export."""

import hashlib
import json
import platform
import sys
from collections import Counter
from statistics import median
from time import perf_counter

import numpy as np
import torch

from backend.app.core.config import get_settings
from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.services.embeddings import encode, local_encoder, read_index
from backend.app.services.graph_service import graph_from_snapshot
from ml.cold_start.metrics import student, summarize
from ml.cold_start.model import InductiveJoint, degree_basis, select, singleton
from ml.joint.model import observations, panel, swap
from ml.scibs.mapping import require
from ml.scibs.models import expected, fit_encoder, tensors, transform
from ml.scibs_dev.data import DEVELOPMENT, development
from ml.scibs_dev.network import objective

SEEDS = (17, 29, 53)
DRAWS = (601, 602, 603)
STEPS = 50
ARMS = ("graph", "title", "description", "degree", *(f"swap{i}" for i in DRAWS))
GENERATION = "9cbedaf6d58a7e1df82a9f61e0416ccbfb9197aaf99f3dbad4695c2ac515b5bd"
VECTOR_HASH = "12db9c510d8ad1522156a9d18a84d944fd3149524ade32b13867778bf5e9f948"


def folds(codes):
    require(len(codes) == 48 and codes == sorted(set(codes)))
    order = sorted(
        range(48), key=lambda i: hashlib.sha256(("CC-OC1/" + codes[i]).encode()).digest()
    )
    for start in range(0, 48, 8):
        unseen = sorted(order[start : start + 8])
        yield sorted(set(order) - set(unseen)), unseen


def columns(rows, indices):
    # Never tensorize the other labels, even transiently.
    return torch.tensor(
        [[float("nan") if y[i] is None else y[i] for i in indices] for _, y in rows],
        dtype=torch.float32,
    )


def features(rows):
    return tensors([(x, [0]) for x, _ in rows])[0]


def public(codes, generation):
    cfg = get_settings()
    snap = CatalogueRepository(cfg.catalogue_path).snapshot()
    require(snap.generation == generation == GENERATION)
    graph = graph_from_snapshot(snap)
    labels = read_index(graph, cfg.embedding_path)
    require(labels.metadata["vectors_sha256"] == VECTOR_HASH)
    edges = observations(graph, labels)
    require(len(edges) == 39540)
    lookup = {j.occupation_id: j for j in snap.summaries}
    require(len(lookup) == 1016)
    vec = torch.tensor(labels.vectors)
    base = panel(edges, codes, vec)
    require(int(base.mask.sum()) == 2082)
    counts = Counter(e.job for e in edges)
    groups = {"graph": base, "degree": singleton(degree_basis(base.mask.sum(1)))}
    encoder = local_encoder()
    meta = dict(
        generation=generation,
        model=labels.metadata["model_id"],
        revision=labels.metadata["model_revision"],
        vector_digest=VECTOR_HASH,
        overlap={},
        text_hashes={},
    )
    for field in ("title", "description"):
        texts = [getattr(lookup[c], field) for c in codes]
        require(all(texts))
        matrix = encode(encoder, texts)
        groups[field] = singleton(torch.tensor(matrix))
        meta["text_hashes"][field] = hashlib.sha256(matrix.tobytes()).hexdigest()
    for draw in DRAWS:
        alt = panel(swap(edges, draw), codes, vec)
        require(torch.equal(alt.mask, base.mask) and torch.equal(alt.types, base.types))
        meta["overlap"][draw] = (
            sum(
                len(set(a[m].tolist()) & set(b[m].tolist()))
                for a, b, m in zip(base.ids, alt.ids, base.mask, strict=True)
            )
            / 2082
        )
        groups[f"swap{draw}"] = alt
    return groups, meta, edges, counts, lookup, labels


def fit(x, y, data, seed):
    require(x.shape == (204, 12) and y.shape == (204, 40) and len(data.ids) == 40)
    require(y.isfinite().any(0).all() and x.isfinite().all())
    torch.manual_seed(seed)
    net = InductiveJoint()
    opt = torch.optim.Adam(net.parameters(), lr=0.005, weight_decay=0.0001)
    losses = []
    start = perf_counter()
    for step in range(STEPS):
        opt.zero_grad()
        loss = objective(net(x, data), y, "combined")
        require(loss.isfinite())
        loss.backward()
        if not step:
            norms = {name: float(param.grad.norm()) for name, param in net.named_parameters()}
            norms["graph_head"] = float(net.head.weight.grad[:, :32].norm())
            norms["factor_head"] = float(net.head.weight.grad[:, 32:].norm())
            require(all(0 < v < float("inf") for v in norms.values()))
        opt.step()
        losses.append(loss.item())
    return net.eval(), dict(seconds=perf_counter() - start, curve=losses, gradient=norms)


@torch.inference_mode()
def timed(net, x, data):
    for _ in range(2):
        net(x, data)
    times = []
    for _ in range(11):
        start = perf_counter()
        pred = expected(net(x, data))
        times.append((perf_counter() - start) * 1000)
    require(torch.isfinite(pred).all() and ((pred >= 1) & (pred <= 5)).all())
    return pred.double().numpy(), median(times)


@torch.inference_mode()
def walkthrough(net, encoder, held, edges, counts, lookup, labels):
    # The spatial demonstration's six keyed block means in model order.
    x = transform(torch.tensor([[6.0, 7.0, 4.0, 6.0, 3.0, 4.0]]), encoder)
    vectors = torch.tensor(labels.vectors)
    data = panel(edges, held, vectors)
    p = net.components(x, data)
    ratings = expected(p.logits)[0]
    order = ratings.argsort(descending=True, stable=True).tolist()
    slot = int(p.attention[0, 0].argmax())
    i = int(data.ids[0, slot])
    rel = int(data.types[0, slot])
    message = p.messages[0, slot]
    weights = p.attention[0, 0]
    terms = (p.joined[0, 0] * net.head.weight[0]).reshape(2, 32).sum(1)
    require((weights[~data.mask[0]] == 0).all() and (p.cuts.diff() > 0).all())
    torch.testing.assert_close(weights.sum(), torch.tensor(1.0))
    torch.testing.assert_close(terms.sum() + net.head.bias[0], p.score[0, 0])
    usable = sorted(counts)
    all_data = panel(edges, usable, vectors)
    wide = expected(net(x, all_data))[0]
    require(wide.isfinite().all() and ((wide >= 1) & (wide <= 5)).all())
    torch.testing.assert_close(wide[[usable.index(c) for c in held]], ratings, atol=1e-6, rtol=1e-6)
    uid = labels.uids[i]
    return dict(
        x=x[0].tolist(),
        student=p.student[0, :4].tolist(),
        code=held[0],
        title=lookup[held[0]].title,
        degree=int(data.mask[0].sum()),
        slot=slot,
        concept_uid=uid,
        relation=rel,
        value=float(data.values[0, slot]),
        projected=float(net.semantic(data.vectors[i])[0]),
        relation_offset=float(net.relations[rel, 0]),
        scaled=float(data.values[0, slot] * net.scale[0]),
        message=float(message[0]),
        energy=float(message @ p.student[0] / 32**0.5),
        attention=float(weights[slot]),
        context=float(p.context[0, 0, 0]),
        mean=float(p.messages[0, data.mask[0], 0].mean()),
        factor=float(p.factors[0, 0]),
        products=p.joined[0, 0, [0, 32]].tolist(),
        terms=terms.tolist(),
        bias=float(net.head.bias[0]),
        score=float(p.score[0, 0]),
        cuts=p.cuts.tolist(),
        tails=p.logits[0, 0].sigmoid().tolist(),
        ranking=[[held[j], lookup[held[j]].title, float(ratings[j])] for j in order],
        supported=len(usable),
        empty=len(lookup) - len(usable),
        outside=len(usable) - 48,
        minimum=min(counts.values()),
        maximum=max(counts.values()),
    )


def run():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    train, valid, codes, generation = development()
    require((len(train), len(valid)) == (204, 43))
    raw = features(train)
    encoder = fit_encoder(raw)
    x, v = transform(raw, encoder), transform(features(valid), encoder)
    groups, meta, *public_info = public(codes, generation)
    records, assignments, pending = [], [], []
    started = perf_counter()
    for fold, (seen, unseen) in enumerate(folds(codes), 1):
        held = [codes[i] for i in unseen]
        y = columns(train, seen)
        assignments.append(dict(fold=fold, held=held, train_ratings=int(y.isfinite().sum())))
        predictions = {name: [] for name in (*ARMS, "population")}
        for name in ARMS:
            train_data = select(groups[name], seen)
            test_data = select(groups[name], unseen)
            for seed in SEEDS:
                net, info = fit(x, y, train_data, seed)
                pred, ms = timed(net, v, test_data)
                predictions[name].append(pred)
                records.append(dict(fold=fold, arm=name, seed=seed, ms=ms, **info))
                if name == "graph":
                    with torch.inference_mode():
                        prior = expected(net(x, test_data)).mean(0)
                        predictions["population"].append(prior.expand(43, -1).double().numpy())
                    if fold == 1 and seed == SEEDS[0]:
                        trace = walkthrough(net, encoder, held, *public_info)
                        parameters = sum(p.numel() for p in net.parameters())
        pending.append((unseen, predictions))
        print(f"Fold {fold}: {len(records)} fits complete", file=sys.stderr, flush=True)

    # First access to validation outcomes occurs after every fit and prediction.
    results = []
    for assignment, (unseen, predictions) in zip(assignments, pending, strict=True):
        truth = columns(valid, unseen).double().numpy()
        assignment["observed"] = int(np.isfinite(truth).sum())
        metrics = {
            k: np.stack([student(pr, truth) for pr in values]) for k, values in predictions.items()
        }
        metrics["randomized"] = np.mean([metrics[f"swap{i}"] for i in DRAWS], axis=0)
        results.append(metrics)
    pooled = {k: np.stack([r[k].mean(0) for r in results]) for k in results[0]}
    require(len(records) == 126 and sum(r["observed"] for r in assignments) == 2056)
    return dict(
        plan="9c25ac7",
        development=DEVELOPMENT,
        meta=meta,
        parameters=parameters,
        machine=platform.machine(),
        python=platform.python_version(),
        torch=str(torch.__version__),
        numpy=np.__version__,
        assignments=assignments,
        trace=trace,
        records=records,
        summary=summarize(pooled),
        elapsed=perf_counter() - started,
    )


if __name__ == "__main__":
    print(json.dumps(run(), allow_nan=False, indent=2))
