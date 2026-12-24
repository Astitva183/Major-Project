"""Fit and freeze the incremental head and the separate masked controls."""

import json
from time import perf_counter

import torch
from safetensors.torch import load, load_file, save
from torch.nn import functional as F

from ml.joint.translation import private_write
from ml.sk2.source import OLD, sha
from ml.sk3.data import DOC, WORK, write
from ml.sk3.model import Evidence, Head, Ranker, restore
from ml.skills.model import Ranker as Neural
from ml.skills.model import projection
from ml.skills.model import restore as neural
from ml.skills.study import ranks


def historical(arm):
    lock = json.loads((DOC.parent / "lock.json").read_bytes())
    run = next(r for r in lock["runs"] if r["arm"] == arm and r["seed"] == 44)
    file = OLD / run["file"]
    assert sha(file) == run["sha256"]
    model = neural(load_file(file))
    model.arm = arm
    return model


def tensor(rows, part=1):
    return torch.tensor([r[part] for r in rows]), torch.tensor([r[0] for r in rows])


def learn(name, model, train, y, val, target, epochs, lr, seed):
    start = perf_counter()
    gen = torch.Generator().manual_seed(seed)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    curve = []
    peak = -1
    for epoch in range(1, epochs + 1):
        cost = 0
        for i in torch.randperm(len(y), generator=gen).split(128):
            loss = F.cross_entropy(model(*(z[i] for z in train)), y[i])
            opt.zero_grad()
            loss.backward()
            opt.step()
            cost += loss.item() * len(i)
        with torch.no_grad():
            scores = model(*val)
            mrr = ranks(scores, target).double().reciprocal().mean().item()
            curve.append([cost / len(y), mrr])
            if mrr > peak:
                peak = mrr
                best = save(model.state_dict())
                expected = scores
                selected = epoch
    model.load_state_dict(load(best))
    with torch.no_grad():
        assert torch.equal(model(*val), expected)
    path = WORK / (name + ".safetensors")
    private_write(path, best)
    print(name, selected, peak, flush=True)
    return dict(
        name=name,
        seed=seed,
        epoch=selected,
        curve=curve,
        validation=peak,
        sha=sha(path),
        seconds=perf_counter() - start,
    )


@torch.no_grad()
def cache(model, ev, x):
    def chunk(i):
        t = {}
        s = model(i, t)
        return s, t["student"], ev(i)

    return tuple(torch.cat(z) for z in zip(*(chunk(i) for i in x.split(32)), strict=True))


def main():
    torch.set_num_threads(1)
    audit = json.loads((DOC / "audit.json").read_bytes())
    for file in ("dev.json", "pre.safetensors", "public.safetensors"):
        assert sha(WORK / file) == audit["files"][file]
    data = json.loads((WORK / "dev.json").read_bytes())
    x, y = tensor(data["train"])
    v, target = tensor(data["validation"])
    model = historical("joint")
    jobs = len(model.means)
    ev = Evidence(jobs, **load_file(WORK / "public.safetensors"))
    train = cache(model, ev, x)
    valid = tuple(
        torch.cat(z) for z in zip(cache(model, ev, v), cache(model, ev, v[:, :2]), strict=True)
    )
    arms = {}
    for design in ("add", "gate"):
        arms[design] = []
        for seed in [42, 43, 44]:
            torch.manual_seed(seed)
            head = Head(design == "gate")
            run = learn(f"{design}-{seed}", head, train, y, valid, target.repeat(2), 30, 0.05, seed)
            run["weights"] = F.softplus(head.raw).detach().tolist()
            arms[design].append(run)
    chosen = max(arms, key=lambda k: sum(r["validation"] for r in arms[k]))
    best = max(arms[chosen], key=lambda r: r["validation"])
    head = Head(chosen == "gate")
    head.load_state_dict(load_file(WORK / (best["name"] + ".safetensors")))
    ranker = Ranker(model, ev, head)
    file = WORK / "joint.safetensors"
    private_write(file, save(ranker.state_dict()))
    with torch.no_grad():
        assert torch.equal(restore(load_file(file))(v[:8]), ranker(v[:8]))
    del train, valid
    state = load_file(WORK / "pre.safetensors")
    e, r = state["entity"], state["relation"]
    triples = torch.tensor([[j, t, i + jobs] for j, t, i, *_ in data["graph"]])
    means, present = projection(e, triples, jobs)
    controls = []
    for arm in ("joint", "gcn", "gmf", "free", "randomized"):
        torch.manual_seed(42)
        gen = torch.Generator().manual_seed(142)
        roots = e[:jobs]
        m, p = means, present
        if arm == "free":
            roots = F.normalize(torch.randn(roots.shape, generator=gen))
            m = F.normalize(torch.randn(m.shape, generator=gen), dim=-1)
            p = torch.ones_like(p)
        if arm == "randomized":
            perm = torch.randperm(jobs, generator=gen)
            roots, m, p = roots[perm], m[perm], p[perm]
        base = Neural(torch.cat([roots, e[jobs:]]), r, m, p, arm)
        controls.append(learn("masked-" + arm, base, (x,), y, (v,), target, 10, 0.005, 42))
    write(
        "lock.json",
        dict(
            protocol=sha(DOC / "protocol.md"),
            profiles=sha(DOC / "profiles.json"),
            audit=sha(DOC / "audit.json"),
            mapping=sha(OLD / "mapping.json"),
            selected=best["name"],
            checkpoint=sha(file),
            bytes=file.stat().st_size,
            arms=arms,
            controls=controls,
        ),
    )


if __name__ == "__main__":
    main()
