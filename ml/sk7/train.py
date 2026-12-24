"""Fit on supervised rows only. Freeze before reserved comparisons."""

from time import perf_counter

import torch
from safetensors.torch import load_file, save
from torch.nn import functional as F

from ml.joint.translation import private_write
from ml.sk2.source import sha
from ml.sk5.prepare import write
from ml.sk7.data import DOC, WORK, artifact, eligible, read
from ml.sk7.model import Joint, batch, panel
from ml.skills.study import ranks

ARMS = ["A", "B", "C", "D", "shared", "gcn", "gmf", "GCN", "free", "shuffle"]
CHOICES = ["C", "D", "shared"]


def setup():
    torch.set_num_threads(1)
    data = read("data")
    emb = load_file(artifact("fit.safetensors"))
    jobs = sorted({q[0] for q in read("train")})
    train = panel(data, emb, jobs, jobs, True, 7101)
    return data, emb, train


def codes(data, *parts):
    return sorted(j for part in parts for j in data["parts"][part] if eligible(data["rows"][j]))


def make(name, seed, emb, train):
    torch.manual_seed(seed)
    return Joint(name, emb, train)


def restore(row, emb, train):
    m = make(row["arm"], row["seed"], emb, train)
    file = WORK / row["file"]
    assert sha(file) == row["sha"]
    m.load_state_dict(load_file(file))
    return m.eval()


def fit(name, seed, emb, train, dev, queries, validation):
    model = make(name, seed, emb, train)
    opt = torch.optim.AdamW(model.parameters(), lr=0.005, weight_decay=0.01)
    rng = torch.Generator().manual_seed(seed)
    x, c, y = queries
    curve = []
    start = perf_counter()
    for epoch in range(12):
        total = 0
        for ids in torch.randperm(len(y), generator=rng).split(128):
            logits = model(x[ids], c[ids], train)
            loss = F.cross_entropy(logits, y[ids])
            if name == "D":
                loss = loss + 0.01 * model.residual.square().sum(1).mean()
            opt.zero_grad()
            loss.backward()
            if epoch == 0 and not total:
                gradients = {
                    k: p.grad.norm().item()
                    for k, p in model.named_parameters()
                    if p.grad is not None
                }
                gradients["branches"] = model.head.grad.norm(dim=1).tolist()
                if name in CHOICES:
                    assert all(gradients["branches"]) and all(
                        gradients[k] > 0
                        for k in [
                            "skill.weight",
                            "context.weight",
                            "query.weight",
                            "message.weight",
                            "factor.weight",
                            "root.weight",
                            "relation",
                            "role",
                        ]
                    )
            opt.step()
            total += loss.item() * len(ids)
        item = [total / len(y)]
        if name not in ("A", "B"):
            with torch.no_grad():
                s = model(*validation[:2], dev)
                item.extend(
                    [
                        F.cross_entropy(s, validation[-1]).item(),
                        (1 / ranks(s, validation[-1]).double()).mean().item(),
                    ]
                )
        curve.append(item)
    elapsed = perf_counter() - start
    label = "gcn_evidence" if name == "GCN" else name
    path = WORK / f"{label}-{seed}.safetensors"
    if path.exists():
        previous = load_file(path)
        assert all(torch.equal(v, previous[k]) for k, v in model.state_dict().items())
    else:
        private_write(path, save(model.state_dict()))
    row = dict(
        arm=name,
        seed=seed,
        file=path.name,
        sha=sha(path),
        bytes=path.stat().st_size,
        params=sum(p.numel() for p in model.parameters() if p.requires_grad),
        gradients=gradients,
        curve=curve,
        seconds=elapsed,
    )
    with torch.no_grad():
        check = restore(row, emb, train)
        assert torch.equal(check(x[:5], c[:5], train), model(x[:5], c[:5], train))
    print(name, seed, curve[-1], elapsed, flush=True)
    return row


def main():
    assert not (DOC / "lock.json").exists()
    data, emb, train = setup()
    dev = panel(data, emb, codes(data, "seen", "visible", "dev"), train.codes, seed=7101)
    args = (emb, train, dev, batch(read("train"), train), batch(read("dev"), dev))
    runs = [
        fit(name, seed, *args)
        for name in ARMS
        for seed in ([7101] if name in ["free", "shuffle"] else [7101, 7102, 7103])
    ]
    means = {k: sum(r["curve"][-1][2] for r in runs if r["arm"] == k) / 3 for k in CHOICES}
    write(
        DOC / "lock.json",
        dict(
            split=sha(DOC / "split.json"),
            development=means,
            selected=max(means, key=means.get),
            runs=runs,
        ),
    )


if __name__ == "__main__":
    main()
