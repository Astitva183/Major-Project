"""Train and lock before running report.py."""

import json
import random
from time import perf_counter

import numpy as np
import torch
from safetensors.torch import save
from torch.nn import functional as F

from ml.joint.translation import distance, private_write, word2vec
from ml.sk2.diagnose import stats as geometry
from ml.sk2.source import DOC, WORK, sha, source
from ml.skills.model import noise


def encode(d, edges, mask, variant):
    names = [n["name"] for n in d["nodes"]]
    docs = [[] for _ in d["codes"]]
    for j, _r, i, *_ in d["train"]:
        docs[j].append(names[i])
    if variant == "shuffled":
        rng = random.Random(2803)
        for row in docs:
            rng.shuffle(row)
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
    stats["jobs"] = geometry(initial[: len(d["codes"])])
    return e.detach(), r.detach(), dict(skipgram=stats, transe=curve)


def development():
    hashes = json.loads((DOC / "audit.json").read_bytes())["hashes"]
    for path in ["mask.npy", "development.json"]:
        assert sha(WORK / path) == hashes[path]
    d = source()
    data = json.loads((WORK / "development.json").read_bytes())
    d["train"] = data["graph"]
    return d, data, torch.tensor([[j, r, len(d["codes"]) + i] for j, r, i, *_ in d["train"]])


if __name__ == "__main__":
    torch.set_num_threads(1)
    d, _, edges = development()
    mask = torch.from_numpy(np.load(WORK / "mask.npy"))
    results = {}
    for variant in ["sorted", "shuffled"]:
        start = perf_counter()
        e, r, metrics = encode(d, edges, mask, variant)
        file = WORK / (variant + ".safetensors")
        private_write(file, save(dict(entity=e, relation=r)))
        results[variant] = dict(
            seconds=perf_counter() - start,
            sha=sha(file),
            jobs=geometry(e[: len(mask)]),
            concepts=geometry(e[len(mask) :]),
            **metrics,
        )
    (DOC / "embedding.json").write_text(json.dumps(results, indent=2) + "\n")
