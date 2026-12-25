"""Shared public concept representations and exclusive artifact writes."""

import hashlib
import os
import re

import torch
from torch.nn import functional as F


def require(condition):
    if not condition:
        raise ValueError("Invalid concept representation")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def private_write(path, data):
    with open(path, "xb", opener=lambda name, flags: os.open(name, flags, 0o600)) as f:
        f.write(data)


def skipgram_loss(w, context, batch, negatives):
    vec = w[batch[:, 0]]
    return (
        F.softplus(-(vec * context[batch[:, 1]]).sum(1))
        + F.softplus((vec[:, None] * context[negatives]).sum(-1)).sum(1)
    ).mean()


def word2vec(docs):
    torch.manual_seed(908)
    tokens = [re.findall(r"[^\W_]+", s.casefold()) for s in docs]
    vocab = sorted(set(w for row in tokens for w in row))
    idx = {w: i for i, w in enumerate(vocab)}
    rows = [torch.tensor([idx[w] for w in row]) for row in tokens]
    require(all(len(row) > 0 for row in rows))
    unigram = torch.bincount(torch.cat(rows)).float().pow(0.75)
    pairs = torch.tensor(
        [
            (row[i], row[j])
            for ids in rows
            for row in [ids.tolist()]
            for i in range(len(row))
            for j in range(max(0, i - 2), min(len(row), i + 3))
            if i != j
        ]
    )
    w = torch.nn.Parameter(torch.empty(len(vocab), 32).uniform_(-1 / 64, 1 / 64))
    context = torch.nn.Parameter(torch.zeros_like(w))
    opt = torch.optim.Adam([w, context], lr=0.01)
    curve = []
    for _ in range(5):
        cost = 0
        for b in pairs[torch.randperm(len(pairs))].split(2048):
            neg = torch.multinomial(unigram, len(b) * 5, replacement=True).reshape(-1, 5)
            loss = skipgram_loss(w, context, b, neg)
            require(loss.isfinite())
            opt.zero_grad()
            loss.backward()
            opt.step()
            cost += loss.item() * len(b)
        curve.append(cost / len(pairs))
    vectors = F.normalize(torch.stack([w.detach()[r].mean(0) for r in rows]))
    require((vectors.norm(dim=1) > 0.99).all())
    return vectors, dict(
        vocabulary=len(vocab), tokens=sum(map(len, rows)), pairs=len(pairs), curve=curve
    )


def distance(entities, relations, batch):
    i, r, j = batch.T
    return (entities[i] + relations[r] - entities[j]).abs().sum(-1)
