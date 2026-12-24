"""One-way projection of public observations. No historical evaluation files."""

import json
import random
from collections import Counter
from time import perf_counter

import numpy as np
import torch
from safetensors.torch import save
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from torch.nn import functional as F

from backend.app.services.context_rank import strengths
from ml.joint.translation import private_write
from ml.sk2.pretrain import development
from ml.sk2.source import ROOT, sha
from ml.sk2.source import WORK as SK2
from ml.skills.data import REL

DOC = ROOT / "docs/skill_model/sk5"
WORK = ROOT / "private/cc-sk5"
J = 920
D = 8724
SEEDS = [5102, 5103, 5104]


def write(path, data):
    with path.open("x") as f:
        json.dump(data, f, allow_nan=False, indent=2)
        f.write("\n")


def project():
    d, _, base = development()
    codes = d["codes"]
    assert len(codes) == J and len(d["nodes"]) == D
    ids = {c: i for i, c in enumerate(codes)}
    cols = strengths()
    keys = sorted(k for k in cols if any(c in ids and x[0] > 0 for c, x in cols[k].items()))
    ctx = torch.zeros(len(keys), J)
    for i, k in enumerate(keys):
        for c, (v, _) in cols[k].items():
            if c in ids:
                ctx[i, ids[c]] = v
    known = torch.cat([torch.from_numpy(np.load(SK2 / "mask.npy")), ctx.T > 0], 1)
    assert known[base[:, 0], base[:, 2]].all()
    is_task = torch.tensor([k.startswith("DWA:") for k in keys])
    assert all(k.startswith(("DWA:", "Knowledge:")) for k in keys)
    rng = random.Random(5100)
    order = list(range(J))
    rng.shuffle(order)
    skills = [[] for _ in order]
    for j, r, i, *_ in d["train"]:
        if r in (2, 3, 5):
            skills[j].append(i)
    seen = set()
    split = {k: dict(full=[], masked=[]) for k in ("train", "dev", "final")}
    degree = (ctx > 0).sum(1)
    for pos, j in enumerate(order):
        part = "train" if pos < 552 else "dev" if pos < 690 else "final"
        group = split[part]
        a = torch.where(is_task & (ctx[:, j] > 0))[0].tolist()
        k = torch.where(~is_task & (ctx[:, j] > 0))[0].tolist()
        candidates = [i for i in a if degree[i] >= 3]
        if part != "train" and candidates:
            t = rng.choice(candidates)
            a.remove(t)
            ctx[t, j] = 0
            degree[t] -= 1
            group["masked"].append([j, t])
        if not skills[j] or not a or not k or (part != "train" and len(skills[j]) < 4):
            continue
        for _ in range(6 if part == "train" else 1):
            n = rng.randint(1, min(6, len(skills[j]))) if part == "train" else 4
            for _attempt in range(25):
                x = rng.sample(skills[j], n)
                sig = tuple(sorted(x))
                if sig not in seen:
                    seen.add(sig)

                    def keep(part=part):
                        return part != "train" or rng.random() >= 0.3

                    group["full"].append(
                        [j, x, rng.choice(k) if keep() else -1, rng.choice(a) if keep() else -1]
                    )
                    break
    i, j = torch.where(ctx > 0)
    edges = torch.cat([base, torch.stack([j, 6 + is_task[i].long(), J + D + i], 1)])
    assert edges.unique(dim=0).size(0) == len(edges)
    for group in split.values():
        for job, t in group["masked"]:
            assert known[job, J + D + t] and not ctx[t, job]
    return codes, keys, ctx, known, edges, split


def corrupt(edges, known, count):
    t = edges[:, 2, None].expand(-1, count)
    jobs = torch.randint(len(known), t.shape)
    for _ in range(20000):
        bad = known[jobs, t]
        if not bad.any():
            return jobs
        jobs[bad] = torch.randint(len(known), (int(bad.sum()),))
    raise ValueError("No unobserved job")


def distance(e, r, h, rel, t):
    return (e[h] + r[rel] - e[t]).norm(dim=-1)


def fit(edges, known, width):
    torch.manual_seed(5101)
    start = perf_counter()
    h, rel, t = edges.T
    n = known.size(1)
    e = (torch.randn(n, width) * 0.1).requires_grad_()
    r = (torch.randn(int(rel.max()) + 1, width) * 0.1).requires_grad_()
    stats = {}
    for phase, epochs in [("skipgram", 4), ("transe", 8)]:
        opt = torch.optim.Adam([e, r], lr=0.005)
        curve = []
        for _ in range(epochs):
            neg = corrupt(edges, known, 4 if phase == "skipgram" else 1)
            total = 0
            for b in torch.randperm(len(h)).split(2048):
                if phase == "skipgram":
                    u = e[t[b]] + r[rel[b]]
                    pos = (u * e[h[b]]).sum(-1)
                    contrast = (u[:, None] * e[neg[b]]).sum(-1)
                    loss = (F.softplus(-pos) + F.softplus(contrast).sum(1)).mean()
                else:
                    pos = distance(e, r, h[b], rel[b], t[b])
                    other = distance(e, r, neg[b, 0], rel[b], t[b])
                    loss = F.relu(1 + pos - other).mean()
                opt.zero_grad()
                loss.backward()
                opt.step()
                if phase == "transe":
                    with torch.no_grad():
                        e.copy_(F.normalize(e))
                total += loss.item() * len(b)
            curve.append(total / len(h))
        stats[phase] = curve
        if phase == "skipgram":
            with torch.no_grad():
                e.copy_(F.normalize(e))
                r.copy_(F.normalize(r))
                w = e.detach().clone()
                wr = r.detach().clone()
    with torch.no_grad():
        p = distance(e, r, h, rel, t)
        q = distance(e, r, neg[:, 0], rel, t)
        stats["distances"] = {
            str(i): [
                torch.quantile(x[rel == i], torch.tensor([0.1, 0.5, 0.9])).tolist() for x in (p, q)
            ]
            for i in rel.unique().tolist()
        }
        stats["seconds"] = perf_counter() - start
        stats["tokens"] = n + len(r)
        stats["edges"] = len(edges)
        return dict(e=e.detach(), r=r.detach(), w=w, wr=wr), stats


def inventory(edges, n):
    h, r, t = edges.T
    mat = coo_matrix((np.ones(len(h)), (h.numpy(), t.numpy())), shape=(n, n))
    components, labels = connected_components(mat, directed=False)

    def summary(x):
        return dict(
            active=int((x > 0).sum()), degrees=np.percentile(x, [0, 25, 50, 75, 95, 100]).tolist()
        )

    out = {}
    for i, name in enumerate([*REL, "knowledge", "task_to_dwa"]):
        out[name] = dict(
            count=int((r == i).sum()),
            jobs=summary(torch.bincount(h[r == i], minlength=J)),
            tails=summary(torch.unique(t[r == i], return_counts=True)[1]),
        )
    return dict(
        relations=out,
        components=components,
        largest=int(np.bincount(labels).max()),
        nodes=n,
        degree=summary(torch.bincount(torch.cat([h, t]), minlength=n)),
    )


def main():
    torch.set_num_threads(1)
    WORK.mkdir(mode=0o700, exist_ok=True)
    codes, keys, ctx, known, edges, split = project()
    data = dict(
        protocol=sha(DOC / "protocol.md"),
        graph=inventory(edges, known.size(1)),
        splits={},
        representations={},
        hashes={},
    )

    private_write(WORK / "graph.safetensors", save(dict(ctx=ctx, edges=edges, known=known)))
    private_write(WORK / "keys.json", json.dumps(keys).encode())
    for label, z in split.items():
        private_write(WORK / (label + ".json"), json.dumps(z).encode())
        data["splits"][label] = dict(
            full=len(z["full"]),
            masked=len(z["masked"]),
            jobs=len(set(x[0] for x in z["full"])),
            sizes=dict(Counter(len(x[1]) for x in z["full"])),
            channels=dict(Counter(str((x[2] >= 0, x[3] >= 0)) for x in z["full"])),
        )
    for name, width, g in [
        ("full", 32, edges),
        ("wide", 64, edges),
        ("six", 32, edges[edges[:, 1] < 6]),
    ]:
        tensors, stats = fit(g, known, width)
        data["representations"][name] = stats
        private_write(WORK / (name + ".safetensors"), save(tensors))
        print(name, stats["seconds"], flush=True)
    data["hashes"] = {p.name: sha(p) for p in sorted(WORK.iterdir())}
    write(DOC / "projection.json", data)


if __name__ == "__main__":
    main()
