"""Matched source cross entropy with no cold jobs in normalization or loss."""

from time import perf_counter

import torch
from safetensors.torch import load_file, save
from torch.nn import functional as F

from ml.joint.translation import private_write
from ml.sk2.source import sha
from ml.sk4.study import load
from ml.sk5.model import batch
from ml.sk5.prepare import write
from ml.sk6.data import DOC, WORK, artifact, rows
from ml.sk6.model import COEFF, Model
from ml.skills.study import ranks

SEEDS = [6101, 6102, 6103]
ARMS = ["A", "B", "C", "half", "GCN", "graph", "id", "generated", "matched", "free", "shuffle"]
CHOICES = ["B", "C", "half"]


def make(ref, arm, seed):
    torch.manual_seed(seed)
    return Model(
        arm,
        load_file(artifact("embedding.safetensors")),
        load_file(artifact("graph.safetensors")),
        ref,
    )


def restore(ref, r):
    m = make(ref, r["arm"], r["seed"])
    assert sha(WORK / r["file"]) == r["sha"]
    m.load_state_dict(load_file(WORK / r["file"]))
    return m.eval()


def fit(ref, arm, seed, train, dev):
    m = make(ref, arm, seed)
    x, c, y = train
    target = torch.searchsorted(m.jobs, y)
    assert torch.equal(m.jobs[target], y) and not torch.isin(dev[-1], m.jobs).any()
    opt = torch.optim.AdamW(m.parameters(), lr=0.005, weight_decay=0.01)
    gen = torch.Generator().manual_seed(seed)
    curve = []
    start = perf_counter()
    for epoch in range(12):
        m.train()
        total = 0
        for ix in torch.randperm(len(y), generator=gen).split(128):
            logits = m(x[ix], c[ix])
            assert logits.size(1) == len(m.jobs)
            loss = F.cross_entropy(logits, target[ix])
            if arm == "C":
                loss = loss + 0.01 * m.residual.square().sum(1).mean()
            opt.zero_grad()
            loss.backward()
            if epoch == 0 and not total:
                gradients = {
                    k: p.grad.norm().item() for k, p in m.named_parameters() if p.grad is not None
                }
                if arm in CHOICES:
                    gradients["branches"] = m.head.grad.norm(dim=1).tolist()
                    assert all(gradients["branches"]) and all(
                        gradients[k] > 0
                        for k in [
                            "skill.weight",
                            "context.weight",
                            "message.weight",
                            "query.weight",
                            "generator.weight",
                            "relation",
                            "role",
                        ]
                    )
            opt.step()
            total += loss.item() * len(ix)
        with torch.no_grad():
            m.eval()
            s = m(*dev[:2])
            curve.append(
                [
                    total / len(y),
                    F.cross_entropy(s, dev[2]).item(),
                    (1 / ranks(s, dev[-1]).double()).mean().item(),
                ]
            )
    secs = perf_counter() - start
    f = WORK / f"{arm}-{seed}.safetensors"
    private_write(f, save(m.state_dict()))
    record = dict(
        arm=arm,
        seed=seed,
        sha=sha(f),
        file=f.name,
        bytes=f.stat().st_size,
        params=sum(p.numel() for p in m.parameters() if p.requires_grad),
        gradients=gradients,
        curve=curve,
        seconds=secs,
        mrr=curve[-1][-1],
    )
    with torch.no_grad():
        assert torch.equal(s, restore(ref, record)(*dev[:2]))
    print(arm, seed, record["mrr"], secs, flush=True)
    return record


def main():
    ref, _ = load()
    data = [batch(rows(k)) for k in ("train", "dev")]
    runs = [
        fit(ref, arm, seed, *data)
        for arm in ARMS
        for seed in (SEEDS[:1] if arm in ("free", "shuffle") else SEEDS)
    ]
    means = {arm: sum(r["mrr"] for r in runs if r["arm"] == arm) / 3 for arm in CHOICES}
    write(
        DOC / "lock.json",
        dict(
            split=sha(DOC / "split.json"),
            coefficients=COEFF,
            runs=runs,
            development=means,
            selected=max(means, key=means.get),
        ),
    )


if __name__ == "__main__":
    main()
