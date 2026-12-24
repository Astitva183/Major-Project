"""Train once, using only train/dev queries. Lock before evaluation."""

import json
from time import perf_counter

import torch
from safetensors.torch import load_file, save
from torch.nn import functional as F

from ml.joint.translation import private_write
from ml.sk2.source import sha
from ml.sk4.study import load
from ml.sk5.model import Joint, batch
from ml.sk5.prepare import DOC, SEEDS, WORK, write
from ml.skills.study import ranks

RUNS = [("evidence", seed) for seed in SEEDS] + [
    (arm, 5102)
    for arm in [
        "gated",
        "six",
        "skills",
        "gcn",
        "gmf",
        "joint",
        "free",
        "random",
        "plain",
        "noK",
        "noA",
        "skip",
    ]
]


def checked(name):
    data = json.loads((DOC / "projection.json").read_bytes())
    assert data["protocol"] == sha(DOC / "protocol.md")
    assert sha(WORK / name) == data["hashes"][name]
    return WORK / name


def inputs(part):
    return json.loads(checked(part + ".json").read_bytes())


def make(ref, arm, seed):
    emb = load_file(checked(("six" if arm == "six" else "full") + ".safetensors"))
    graph = load_file(checked("graph.safetensors"))
    torch.manual_seed(seed)
    return Joint(arm, emb, graph, ref)


def restore(ref, row):
    model = make(ref, row["arm"], row["seed"])
    path = WORK / row["file"]
    assert sha(path) == row["sha"]
    model.load_state_dict(load_file(path))
    return model.eval()


def train(ref, arm, seed, trainset, dev):
    x, c, y = trainset
    model = make(ref, arm, seed)
    opt = torch.optim.AdamW(model.parameters(), lr=0.005, weight_decay=0.01)
    gen = torch.Generator().manual_seed(seed)
    start = perf_counter()
    curve = []
    for epoch in range(12):
        total = 0
        for i in torch.randperm(len(y), generator=gen).split(128):
            s = model(x[i], c[i])
            loss = F.cross_entropy(s, y[i])
            opt.zero_grad()
            loss.backward()
            if epoch == 0 and not total:
                gradients = {
                    k: p.grad.norm().item()
                    for k, p in model.named_parameters()
                    if p.grad is not None
                }
                gradients["branches"] = model.head.grad.norm(dim=1).tolist()
                if arm in ("evidence", "gated"):
                    assert all(gradients["branches"]) and all(
                        gradients[k] > 0
                        for k in [
                            "factor",
                            "relation",
                            "message.weight",
                            "skill.weight",
                            "context.weight",
                            "role",
                            "raw",
                        ]
                    )
            opt.step()
            total += loss.item() * len(i)
        with torch.no_grad():
            scores = model(*dev[:2])
            curve.append(
                [
                    total / len(y),
                    F.cross_entropy(scores, dev[2]).item(),
                    (1 / ranks(scores, dev[2]).double()).mean().item(),
                ]
            )
    seconds = perf_counter() - start
    path = WORK / f"{arm}-{seed}.safetensors"
    private_write(path, save(model.state_dict()))
    record = dict(
        arm=arm,
        seed=seed,
        sha=sha(path),
        file=path.name,
        bytes=path.stat().st_size,
        params=sum(p.numel() for p in model.parameters()),
        gradients=gradients,
        curve=curve,
        seconds=seconds,
        mrr=curve[-1][-1],
    )
    with torch.no_grad():
        assert torch.equal(scores, restore(ref, record)(*dev[:2]))
    print(arm, seed, seconds, record["mrr"], flush=True)
    return record


def main():
    ref, _ = load()
    data = [batch(inputs(k)["full"]) for k in ("train", "dev")]
    runs = [train(ref, arm, seed, *data) for arm, seed in RUNS]
    selected = max(range(4), key=lambda i: runs[i]["mrr"])
    write(
        DOC / "lock.json",
        dict(projection=sha(DOC / "projection.json"), runs=runs, selected=selected),
    )


if __name__ == "__main__":
    main()
