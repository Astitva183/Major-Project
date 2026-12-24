"""Validation screen and freeze. No final query access."""

import json
from collections import Counter
from time import perf_counter

import torch
from safetensors.torch import load_file, save
from torch.nn import functional as F

from ml.joint.translation import private_write
from ml.sk2.model import REF, SCREEN, build, restore
from ml.sk2.pretrain import development
from ml.sk2.source import DOC, WORK, sha
from ml.skills.study import ranks


def xy(rows):
    y, x = zip(*rows, strict=True)
    return torch.nn.utils.rnn.pad_sequence(
        list(map(torch.tensor, x)), batch_first=True, padding_value=-1
    ), torch.tensor(y)


def objective(s, y, design):
    if design not in ("pair", "combined"):
        return F.cross_entropy(s, y)
    col = y[:, None]
    hard = s.scatter(1, col, -torch.inf).topk(16).values
    pair = F.softplus(hard - s.gather(1, col)).mean()
    return pair if design == "pair" else pair + F.cross_entropy(s, y)


def checkpoint(run):
    file = WORK / run["file"]
    assert sha(file) == run["sha"]
    return restore(load_file(file), run["design"], run["arm"])


@torch.no_grad()
def verify(model, x):
    t = {"full": True}
    s = model(x, t)
    explicit = model.head(
        torch.cat([t["alpha"][:, None] * t["gcn"], t["beta"][:, None] * t["gmf"]], -1)
    ).squeeze(-1)
    torch.testing.assert_close(s, explicit, rtol=1e-5, atol=1e-5)
    out = {k: float((t[k][0] - t[k][1]).norm()) for k in ["student", "gcn", "gmf"]}
    assert min(out.values()) > 0
    return dict(
        change=out, max_error=(s - explicit).abs().max().item(), gate=float(t["alpha"].mean())
    )


def fit(design, arm, seed, data, edges, jobs):
    variant = "sorted" if design in (*REF, "typed") else "shuffled"
    path = WORK / (variant + ".safetensors")
    assert sha(path) == json.loads((DOC / "embedding.json").read_bytes())[variant]["sha"]
    v = load_file(path)
    torch.manual_seed(seed)
    start = perf_counter()
    model = build(v["entity"], v["relation"], edges, jobs, design, arm, seed)
    rows = data["train"]
    if design in ("sparse", "six"):
        counts = Counter()
        rows = []
        for j, ids in data["train"]:
            if len(ids) == 6 and (design == "six" or counts[j] < 3):
                counts[j] += 1
                rows.append([j, ids])
    x, y = xy(rows)
    val, target = xy(data["validation"])
    groups = [
        dict(params=[p for k, p in model.named_parameters() if k != "factor"]),
        dict(params=[model.factor], weight_decay=0 if design in REF else 0.001),
    ]
    opt = torch.optim.Adam(groups, lr=0.005)
    gen = torch.Generator().manual_seed(seed + 200)
    curve = []
    best = -1
    for epoch in range(1, 15):
        model.train()
        total = 0
        for i in torch.randperm(len(x), generator=gen).split(256):
            opt.zero_grad()
            loss = objective(model(x[i]), y[i], design)
            loss.backward()
            if not curve and not total:
                grads = {
                    k: p.grad.norm().item()
                    for k, p in model.named_parameters()
                    if p.grad is not None
                }
                active = sum(p.numel() for p in model.parameters() if p.grad is not None) - (
                    32 if arm in ("gcn", "gmf") else 0
                )
                if arm == "joint":
                    assert (
                        min(
                            grads[k]
                            for k in ("project.weight", "relation", "forward_map.weight", "factor")
                        )
                        > 0
                    )
            opt.step()
            total += loss.item() * len(i)
        with torch.no_grad():
            scores = model.eval()(val)
            mrr = ranks(scores, target).double().reciprocal().mean().item()
            curve.append([total / len(x), mrr])
            if mrr > best:
                best = mrr
                selected = epoch
                expected = scores
                blob = save(model.state_dict())
    file = WORK / f"{design}-{arm}-{seed}.safetensors"
    private_write(file, blob)
    run = dict(
        design=design,
        arm=arm,
        seed=seed,
        queries=len(x),
        seconds=perf_counter() - start,
        parameters=active,
        epoch=selected,
        mrr=best,
        curve=curve,
        gradients=grads,
        file=file.name,
        sha=sha(file),
        bytes=len(blob),
    )
    with torch.no_grad():
        frozen = checkpoint(run)
        assert torch.equal(expected, frozen(val))
        if arm == "joint":
            run["parity"] = verify(frozen, val[:2])
    print(design, arm, seed, selected, best, flush=True)
    return run


def main():
    torch.set_num_threads(1)
    d, data, edges = development()
    runs = []

    def train(design, arm="joint", seed=42):
        result = fit(design, arm, seed, data, edges, len(d["codes"]))
        runs.append(result)
        return result

    for name in REF:
        train(name, name)
    winner = max([train(name) for name in SCREEN], key=lambda r: r["mrr"])
    design = winner["design"]
    for seed in (42, 43, 44):
        if seed != 42:
            train("reference", "reference", seed)
            train(design, "joint", seed)
        for arm in ("gcn", "gmf", "free", "randomized"):
            train(design, arm, seed)
    chosen = max(
        (r for r in runs if r["arm"] == "joint" and r["design"] == design), key=lambda r: r["mrr"]
    )
    lock = dict(
        protocol=sha(DOC / "protocol.md"),
        split=sha(DOC / "audit.json"),
        winner=design,
        selected=chosen["file"],
        runs=runs,
    )
    with (DOC / "lock.json").open("x") as f:
        f.write(json.dumps(lock, indent=2) + "\n")


if __name__ == "__main__":
    main()
