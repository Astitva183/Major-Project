"""Train and lock before running report.py."""

import json
from time import perf_counter

import torch
from safetensors.torch import load, save
from torch.nn import functional as F

from ml.joint.translation import digest as sha
from ml.joint.translation import distance, private_write, word2vec
from ml.skills.data import DOC, WORK, digest, read
from ml.skills.model import Ranker, noise, projection, restore, triples


def encode(d, edges, mask):
    names = [n["name"] for n in d["nodes"]]
    docs = [[] for _ in d["codes"]]
    for j, _r, i, *_ in d["train"]:
        docs[j].append(names[i])
    initial, stats = word2vec([" ".join(row) for row in docs] + names)
    torch.manual_seed(909)
    e = initial.clone().requires_grad_()
    r = (torch.randn(6, 32) * 0.1).requires_grad_()
    opt = torch.optim.Adam([e, r], lr=0.005)
    curve = []
    for _ in range(12):
        negatives = noise(edges, mask)
        assert not mask[negatives[:, 0], negatives[:, 2]].any()
        cost = 0
        for i in torch.randperm(len(edges)).split(1024):
            loss = F.relu(1 + distance(e, r, edges[i]) - distance(e, r, negatives[i])).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
            with torch.no_grad():
                e.copy_(F.normalize(e))
            cost += loss.item() * len(i)
        curve.append(cost / len(edges))
    private_write(WORK / "initial.safetensors", save(dict(initial=initial)))
    return e.detach(), r.detach(), dict(skipgram=stats, transe=curve)


def xy(d, part):
    y, x = zip(*d["queries"][part], strict=True)
    return torch.tensor(x), torch.tensor(y)


def ranks(scores, y):
    assert scores.isfinite().all()
    return 1 + (scores.argsort(descending=True, stable=True) == y[:, None]).long().argmax(1)


def fit(arm, seed, e, r, means, present, d):
    start = perf_counter()
    torch.manual_seed(seed)
    gen = torch.Generator().manual_seed(seed + 100)
    if arm == "randomized":
        perm = torch.randperm(len(means), generator=gen)
        e = torch.cat([e[perm], e[len(means) :]])
        means, present = means[perm], present[perm]
    if arm == "free":

        def random_like(x):
            return F.normalize(torch.randn(x.shape, generator=gen))

        e = torch.cat([random_like(e[: len(means)]), e[len(means) :]])
        means, present = random_like(means), torch.ones_like(present)
    model = Ranker(e, r, means, present, arm)
    opt = torch.optim.Adam(model.parameters(), lr=0.005)
    x, y = xy(d, "train")
    val, target = xy(d, "validation")
    best = 0
    curve = []
    for epoch in range(1, 21):
        cost = 0
        for i in torch.randperm(len(x)).split(128):
            loss = F.cross_entropy(model(x[i]), y[i])
            opt.zero_grad()
            loss.backward()
            if not curve and not cost:
                grads = {
                    k: p.grad.norm().item()
                    for k, p in model.named_parameters()
                    if p.grad is not None
                }
                if arm == "joint":
                    assert min(grads.values()) > 0
            opt.step()
            cost += loss.item() * len(i)
        with torch.no_grad():
            scores = model(val)
            mrr = ranks(scores, target).double().reciprocal().mean().item()
            curve.append([cost / len(x), mrr])
            if mrr > best:
                best = mrr
                selected = epoch
                blob = save(model.state_dict())
                ref = scores
    filename = f"{arm}-{seed}.safetensors"
    private_write(WORK / filename, blob)
    with torch.no_grad():
        restored = restore(load(blob))
        restored.arm = arm
        torch.testing.assert_close(ref, restored(val), rtol=0, atol=0)
    print(filename, best, flush=True)
    return dict(
        arm=arm,
        seed=seed,
        epoch=selected,
        validation=best,
        sha256=sha(blob),
        file=filename,
        seconds=perf_counter() - start,
        curve=curve,
        gradients=grads,
    )


def main():
    torch.set_num_threads(1)
    d = read()
    edges, mask = triples(d)
    e, r, stats = encode(d, edges, mask)
    means, present = projection(e, edges, len(mask))
    runs = [
        fit(a, s, e, r, means, present, d)
        for s in (42, 43, 44)
        for a in ("gcn", "gmf", "joint", "free", "randomized")
    ]
    chosen = max((v for v in runs if v["arm"] == "joint"), key=lambda v: v["validation"])
    assert chosen["validation"] > (xy(d, "validation")[1] + 1).double().reciprocal().mean().item()
    with torch.no_grad():
        model = restore(load((WORK / chosen["file"]).read_bytes()))
        trace = {}
        model(xy(d, "train")[0][:2], trace)
        for k in ("aggregate", "weights", "gmf"):
            assert not torch.allclose(*trace[k])
    meta = json.dumps(dict(nodes=d["nodes"], codes=d["codes"], generation=d["generation"])).encode()
    private_write(WORK / "mapping.json", meta)
    record = dict(mapping=sha(meta), split=digest(d), selected=chosen["file"], runs=runs, **stats)
    private_write(WORK / "replay.json", json.dumps(record, indent=2).encode())
    expected = json.loads((DOC / "lock.json").read_bytes())
    for item in [record, expected]:
        for run in item["runs"]:
            run.pop("seconds")
    if record != expected:
        raise ValueError("Replay differs from frozen release. Do not serve it.")


if __name__ == "__main__":
    main()
