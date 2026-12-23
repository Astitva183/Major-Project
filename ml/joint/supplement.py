"""Fixed combined-loss controls on the locked development object. Aggregate output only."""

import json
import random
import sys
from dataclasses import fields

import torch

from ml.joint import frozen, study
from ml.joint.model import RELATIONS, Joint, Panel, graph_free, panel, swap
from ml.scibs.mapping import require
from ml.scibs.models import expected, fit_encoder, tensors, transform
from ml.scibs_dev.data import DEVELOPMENT
from ml.scibs_dev.network import metrics, objective

SCHEDULE = ((42, 61), (73, 60), (101, 62))
DRAWS = range(481, 501)
METRICS = ("n5", "n10", "mae", "rmse")


def accepted_switches(edges, seed):
    """Count successful moves independently without modifying the released swap function."""
    rng = random.Random(seed)
    count = 0
    for r in range(len(RELATIONS)):
        pairs = [(e.job, e.concept) for e in edges if e.relation == r]
        active = set(pairs)
        if len(pairs) < 2:
            continue
        for _ in range(10 * len(pairs)):
            i, j = rng.sample(range(len(pairs)), 2)
            a, b = pairs[i], pairs[j]
            left, right = (a[0], b[1]), (b[0], a[1])
            if left in active or right in active:
                continue
            active.difference_update((a, b))
            active.update((left, right))
            pairs[i], pairs[j] = left, right
            count += 1
        yield count, pairs
        count = 0


def randomized(edges, seed, codes, vectors, real):
    altered = swap(edges, seed)
    counts, pairs = zip(*accepted_switches(edges, seed), strict=True)
    require([p for group in pairs for p in group] == [(e.job, e.concept) for e in altered])
    data = panel(altered, codes, vectors)
    require(torch.equal(data.mask, real.mask) and torch.equal(data.types, real.types))
    overlap = sum(
        len(set(a[m].tolist()) & set(b[m].tolist()))
        for a, b, m in zip(real.ids, data.ids, real.mask, strict=True)
    )
    return data, dict(draw=seed, accepted=sum(counts), overlap=overlap / int(real.mask.sum()))


def degree_model(data, means):
    degree = data.mask.sum(1).float().log1p()
    require(degree.std(correction=0) > 0)
    value = (degree - degree.mean()) / degree.std(correction=0)
    # A single dummy unit vector, constant type, and fixed first-coordinate scale.
    fixed = Panel(
        torch.eye(1, 384),
        torch.zeros_like(data.ids),
        torch.zeros_like(data.types),
        value[:, None] * data.mask,
        data.mask,
    )
    net = Joint(fixed, means)
    for p in (net.semantic.weight, net.relations, net.scale):
        p.requires_grad_(False).zero_()
    net.scale[0] = 1
    return net


def fit(data, x, y, seed, epochs, degree=False):
    torch.manual_seed(seed)
    means = y.nanmean(0)
    net = degree_model(data, means) if degree else Joint(data, means)
    params = [p for p in net.parameters() if p.requires_grad]
    require(sum(p.numel() for p in params) == (2068 if degree else 14548))
    opt = torch.optim.Adam(params, **frozen.LOCK["adam"])
    for _ in range(epochs):
        opt.zero_grad()
        loss = objective(net(x), y, "combined")
        require(loss.isfinite())
        loss.backward()
        opt.step()
    return net.eval()


def student_metrics(scores, z):
    require(
        scores.shape == z.shape
        and scores.isfinite().all()
        and ((scores >= 1) & (scores <= 5)).all()
    )
    mask = z.isfinite()
    gain = (z - 1).nan_to_num().double()
    require((mask.sum(1) >= 10).all() and (gain.sum(1) > 0).all())
    order = scores.masked_fill(~mask, -torch.inf).argsort(descending=True, stable=True)
    ideal = gain.sort(descending=True).values
    ranked = gain.gather(1, order)
    columns = []
    for k in (5, 10):
        w = 1 / torch.arange(2, k + 2, dtype=torch.float64).log2()
        columns.append((ranked[:, :k] @ w) / (ideal[:, :k] @ w))
    err = scores - z
    columns.extend([err.abs().nanmean(1), err.square().nanmean(1).sqrt()])
    result = torch.stack(columns, 1)
    check = metrics(scores, z)
    require(
        all(abs(result[:, i].mean().item() - check[key]) < 1e-6 for i, key in enumerate(METRICS))
    )
    return result


def summarize(arms, keep):
    means = {name: values.mean(0)[keep] for name, values in arms.items()}
    n = int(keep.sum())
    ids = torch.randint(n, (10000, n), generator=torch.Generator().manual_seed(42))

    def interval(x):
        ci = torch.quantile(x[ids].mean(1), x.new_tensor([0.025, 0.975]), dim=0)
        return [x.mean(0).tolist(), *ci.tolist()]

    return dict(
        students=n,
        estimates={k: interval(v) for k, v in means.items()},
        paired={k: interval(means["real"] - v) for k, v in means.items() if k != "real"},
    )


def run():
    frozen.setup()
    raw = (frozen.DIR / "aggregate.json").read_bytes()
    require(frozen.digest(raw) == frozen.LOCK["aggregate"])
    history = json.loads(raw)
    require(
        tuple((r["seed"], r["epochs"]) for r in frozen.LOCK["runs"] if r["objective"] == "combined")
        == SCHEDULE
    )
    train, valid, codes, public, edges, vectors, _ = study.load()
    require(public.metadata == history["info"]["graph"] and len(edges) == 39540)
    original = panel(edges, codes, vectors)
    require(int(original.mask.sum()) == 2082)
    features, y = tensors(train)
    valid_features, z = tensors(valid)
    require(y.isfinite().sum() == 9763 and z.isfinite().sum() == 2056)
    encoder = fit_encoder(features)
    x, v = transform(features, encoder), transform(valid_features, encoder)

    @torch.no_grad()
    def score(net):
        return student_metrics(expected(net(v)), z)

    real = []
    for seed, epochs in SCHEDULE:
        net, enc, index = frozen.restore_state("combined", seed)
        require(
            index["codes"] == codes
            and all(torch.equal(a, b) for a, b in zip(enc, encoder, strict=True))
        )
        require(
            all(
                torch.equal(getattr(original, f.name), getattr(net.data, f.name))
                for f in fields(Panel)
            )
        )
        (row,) = [r for r in history["runs"] if r["name"] == "combined" and r["seed"] == seed]
        observed = score(net)
        require(
            row["epoch"] == epochs
            and all(
                abs(observed[:, i].mean().item() - row[m]) < 1e-6 for i, m in enumerate(METRICS)
            )
        )
        real.append(observed)

    def controls(data, degree=False):
        return torch.stack([score(fit(data, x, y, s, e, degree)) for s, e in SCHEDULE])

    draws, audit = [], []
    for draw in DRAWS:
        data, record = randomized(edges, draw, codes, vectors, original)
        draws.append(controls(data))
        audit.append(dict(record, by_seed=draws[-1].mean(1).tolist()))
        print("Completed graph", draw, file=sys.stderr, flush=True)
    swaps = torch.stack(draws)
    arms = dict(
        real=torch.stack(real),
        randomized=swaps.mean(0),
        graph_free=controls(graph_free(len(codes))),
        degree=controls(original, True),
    )
    return dict(
        plan="c7331b4",
        development=DEVELOPMENT,
        checkpoint=frozen.LOCK["sha256"],
        metrics=METRICS,
        schedule=SCHEDULE,
        torch=str(torch.__version__),
        draws=audit,
        draw_sd=swaps.mean((1, 2)).std(0).tolist(),
        by_seed={k: a.mean(1).tolist() for k, a in arms.items()},
        validation=summarize(arms, z.isfinite().any(1)),
        complete=summarize(arms, z.isfinite().all(1)),
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
