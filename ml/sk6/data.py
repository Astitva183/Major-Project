"""Fresh public source queries and an additional pretraining mask."""

import json
import random
from collections import Counter

import torch
from safetensors.torch import load_file, save

from ml.joint.translation import private_write
from ml.sk2.source import ROOT, sha
from ml.sk5.prepare import D, J, fit, inventory, write
from ml.sk5.train import checked

DOC = ROOT / "docs/skill_model/sk6"
WORK = ROOT / "private/cc-sk6"


def construct():
    rng = random.Random(6100)
    g = load_file(checked("graph.safetensors"))
    ctx = g["ctx"].clone()
    skills = [[] for _ in range(J)]
    for j, r, i in g["edges"].tolist():
        if r in (2, 3, 5):
            skills[j].append(i - J)
    keys = json.loads(checked("keys.json").read_bytes())
    task = torch.tensor([k.startswith("DWA:") for k in keys])
    degree = (ctx > 0).sum(1)
    groups = []
    hidden = {}
    used = set()
    for j, terms in enumerate(skills):
        a = torch.where(task & (ctx[:, j] > 0))[0].tolist()
        k = torch.where(~task & (ctx[:, j] > 0))[0].tolist()
        if len(terms) < 4 or not k or len(a) < 2:
            continue
        choices = [i for i in a if degree[i] >= 3]
        if choices:
            h = rng.choice(choices)
            hidden[j] = h
            degree[h] -= 1
            ctx[h, j] = 0
            a.remove(h)
        for _ in range(100):
            x = rng.sample(terms, 3)
            signature = tuple(sorted(x))
            if signature not in used:
                used.add(signature)
                groups.append(([j, x, rng.choice(k), rng.choice(a)], k, a))
                break
    rng.shuffle(groups)
    train = []
    seen = []
    n = int(0.6 * len(groups))
    v = int(0.15 * len(groups))
    for q, k, a in groups[:n]:
        j = q[0]
        start = len(train)
        for size in [2, 4, 5, 6]:
            for _ in range(40):
                x = rng.sample(skills[j], min(size, len(skills[j])))
                signature = tuple(sorted(x))
                if signature not in used:
                    used.add(signature)
                    train.append(
                        [
                            j,
                            x,
                            rng.choice(k) if rng.random() >= 0.3 else -1,
                            rng.choice(a) if rng.random() >= 0.3 else -1,
                        ]
                    )
                    break
        if len(train) > start:
            seen.append(q)
    parts = dict(
        train=train,
        seen=seen,
        dev=[r[0] for r in groups[n : n + v]],
        cold=[r[0] for r in groups[n + v :]],
    )
    edges = torch.tensor(
        [[j, r, i] for j, r, i in g["edges"].tolist() if r != 7 or hidden.get(j) != i - J - D]
    )
    graph = dict(
        ctx=ctx,
        edges=edges,
        known=g["known"],
        hidden=torch.tensor([hidden.get(j, -1) for j in range(J)]),
        supervised=torch.tensor(sorted({r[0] for r in train})),
    )
    assert len(g["edges"]) - len(edges) == len(hidden)
    return graph, parts


def audit(g, parts):
    positive = set(g["supervised"].tolist())
    targets = {k: {r[0] for r in rows} for k, rows in parts.items()}
    assert positive == targets["train"] == targets["seen"]
    assert len(positive | targets["cold"] | targets["dev"]) == sum(
        len(targets[k]) for k in ["seen", "cold", "dev"]
    )
    edges = {(j, t) for j, _, t in g["edges"].tolist()}
    assert len(edges) == len(g["edges"])
    used = set()
    for rows in parts.values():
        for j, x, k, a in rows:
            sig = tuple(sorted(x))
            assert sig not in used and all((j, J + i) in edges for i in x)
            used.add(sig)
            assert all(t < 0 or ((j, J + D + t) in edges and g["ctx"][t, j] > 0) for t in [k, a])
    for j, t in enumerate(g["hidden"].tolist()):
        if t >= 0:
            assert (j, J + D + t) not in edges and g["known"][j, J + D + t] and g["ctx"][t, j] == 0
    return {
        k: dict(
            rows=len(rows),
            jobs=len(targets[k]),
            masked=sum(int(g["hidden"][j] >= 0) for j in targets[k]),
            sizes=dict(Counter(len(x) for _, x, *_ in rows)),
        )
        for k, rows in parts.items()
    }


def artifact(name):
    meta = json.loads((DOC / "split.json").read_bytes())
    assert meta["protocol"] == sha(DOC / "protocol.md")
    path = WORK / name
    assert sha(path) == meta["files"][name]
    return path


def rows(label):
    return json.loads(artifact(label + ".json").read_bytes())


def main():
    torch.set_num_threads(1)
    g, parts = construct()
    stats = audit(g, parts)
    print(stats, flush=True)
    WORK.mkdir(mode=0o700)
    for k, v in parts.items():
        private_write(WORK / (k + ".json"), json.dumps(v).encode())
    private_write(WORK / "graph.safetensors", save(g))
    emb, history = fit(g["edges"], g["known"], 32)
    private_write(WORK / "embedding.safetensors", save({"e": emb["e"], "r": emb["r"]}))
    write(
        DOC / "split.json",
        dict(
            protocol=sha(DOC / "protocol.md"),
            queries=stats,
            graph=inventory(g["edges"], len(emb["e"])),
            history=history,
            files={p.name: sha(p) for p in sorted(WORK.iterdir())},
        ),
    )


if __name__ == "__main__":
    main()
