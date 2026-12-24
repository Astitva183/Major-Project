"""CC-KG1 matched development comparison. No original student test entry point."""

import json
import platform
from statistics import median
from time import perf_counter

import torch
from safetensors.torch import load, save

from ml.joint import study, supplement
from ml.joint.kgcn import MODES, SERVED, KGJoint, neighborhood
from ml.joint.model import Joint, panel
from ml.joint.translation import DOC, PUBLIC, ROOT, digest, private_write
from ml.scibs.mapping import require
from ml.scibs.models import expected, fit_encoder, inputs, tensors, transform
from ml.scibs_dev.data import DEVELOPMENT
from ml.scibs_dev.experiment import grid
from ml.scibs_dev.network import Model, adjacency, objective, public_inputs

BUNDLE = ROOT / "private/scibs-kg1.safetensors"


def fit(net, x, y, v):
    opt = torch.optim.Adam(net.parameters(), lr=0.01, weight_decay=0.0001)
    curve = []
    start = perf_counter()
    for step in range(50):
        opt.zero_grad()
        loss = objective(net(x), y, "combined")
        require(loss.isfinite())
        loss.backward()
        if step == 0:
            norms = {k: float(p.grad.norm()) for k, p in net.named_parameters()}
            require(all(0 <= n < float("inf") for n in norms.values()))
            if isinstance(net, KGJoint):
                require(
                    norms["layers.0.weight"] > 0
                    and norms.get("factor", norms.get("generator.weight")) > 0
                )
        curve.append(loss.item())
        opt.step()
    seconds = perf_counter() - start
    net.eval()
    with torch.inference_mode():
        times = []
        for _ in range(13):
            start = perf_counter()
            pred = expected(net(v))
            times.append(1000 * (perf_counter() - start))
    return pred, dict(
        seconds=seconds,
        curve=curve,
        gradient=norms,
        ms=median(times[2:]),
        parameters=sum(p.numel() for p in net.parameters()),
    )


@torch.no_grad()
def trace(net, codes, encoder):
    x = transform(torch.tensor([[6.0, 7.0, 4.0, 6.0, 3.0, 4.0]]), encoder)
    z, p, steps, a, b, f, s, c = net.components(x)
    j = codes.index("15-2021.00")
    result = []
    for i, (score, weight, summary, h) in enumerate(steps):
        rel = getattr(net, "rel" + str(len(steps) - i - 1))
        result.append(
            dict(
                shape=list(h.shape),
                types=rel[j].tolist(),
                energy=score[0, j].tolist(),
                alpha=weight[0, j].tolist(),
                mean=float(summary[0, j, 0]),
                updated=float(h[0, j, 0]),
            )
        )
    ratings = expected(z)[0]
    return dict(
        x=x[0].tolist(),
        student=p[0, :4].tolist(),
        entity_shape=list(net.entities.shape),
        layers=result,
        products=[float(a[0, j, 0]), float(b[0, j, 0])],
        joined=float(f[0, j, 0]),
        linear=float(f[0, j] @ net.head.weight[0]),
        offset=float(net.head.bias[0] + (net.bias[j] if net.bias is not None else 0)),
        score=float(s[0, j]),
        cuts=c.tolist(),
        tails=z[0, j].sigmoid().tolist(),
        rating=float(ratings[j]),
        rank=1 + int((ratings > ratings[j]).sum()),
    )


def run():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    require(not BUNDLE.exists() and not BUNDLE.is_symlink())
    raw = PUBLIC.read_bytes()
    require(digest(raw) == json.loads((DOC / "links.json").read_bytes())["sha256"])
    weights = load(raw)
    train, valid, codes, public, edges, vectors, _ = study.load()
    raw, y = tensors(train)
    encoder = fit_encoder(raw)
    x = transform(raw, encoder)
    v = transform(tensors([(a, [0]) for a, _ in valid])[0], encoder)
    require(y.isfinite().sum() == 9763)
    means = y.nanmean(0)
    idx = inputs(public, codes)
    adj = adjacency(public)
    data = panel(edges, codes, vectors)
    graphs = {k: neighborhood(weights, idx.tolist(), k) for k in MODES}
    names = ("joint", "gcn", "gmf", *MODES)
    records = []
    states = dict(mu=encoder[0], sd=encoder[1])
    pending = {k: [] for k in names}
    examples = {}
    for seed in (42, 73, 101):
        for arm in names:
            torch.manual_seed(seed)
            if arm == "joint":
                net = Joint(data, means)
            elif arm in ("gcn", "gmf"):
                c = grid()["combined_center" if arm == "gcn" else "gmf"]
                net = Model(c, 12, public_inputs(public, adj, idx, c.graph), means)
            else:
                graph, rels = graphs[arm]
                net = KGJoint(graph, rels, means, *MODES[arm])
            pred, info = fit(net, x, y, v)
            pending[arm].append(pred)
            records.append(dict(arm=arm, seed=seed, **info))
            if arm in SERVED and seed == 42:
                examples[arm] = trace(net, codes, encoder)
                for k, value in net.state_dict().items():
                    states[arm + "." + k] = value.contiguous().clone()
            print(seed, arm, "done", flush=True)
    z = tensors(valid)[1]
    require(z.isfinite().sum() == 2056 and len(records) == 36)
    measured = {
        k: torch.stack([supplement.student_metrics(pred, z) for pred in values])
        for k, values in pending.items()
    }
    for r in records:
        r["metrics"] = measured[r["arm"]][(42, 73, 101).index(r["seed"])].mean(0).tolist()
    summary = supplement.summarize(
        {("real" if k == "sum" else k): v for k, v in measured.items()},
        torch.ones(len(valid), dtype=torch.bool),
    )
    for group in ("estimates", "paired"):
        if "real" in summary[group]:
            summary[group]["sum"] = summary[group].pop("real")
    result = dict(
        protocol="d4661d9",
        development=DEVELOPMENT,
        graph=public.metadata,
        torch=str(torch.__version__),
        machine=platform.machine(),
        python=platform.python_version(),
        summary=summary,
        records=records,
        examples=examples,
    )
    payload = save(states)
    lock = dict(
        sha256=digest(payload),
        catalogue_generation=public.metadata["catalogue_generation"],
        codes=codes,
        seed=42,
    )
    output = json.dumps(result, allow_nan=False, indent=2)
    private_write(BUNDLE, payload)
    (DOC / "results.json").write_text(output + "\n")
    (ROOT / "ml/joint/kg_lock.json").write_text(json.dumps(lock, indent=2) + "\n")


if __name__ == "__main__":
    run()
