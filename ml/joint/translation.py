"""CC-KG1 public representation learning. Link ranks never enter the fact store."""

import hashlib
import json
import os
import random
import re
from collections import Counter
from pathlib import Path
from time import perf_counter

import torch
from safetensors.torch import save
from torch.nn import functional as F

from backend.app.services.embeddings import read_index
from backend.app.services.graph_service import graph_from_snapshot
from ml.joint.model import observations, swap
from ml.scibs.mapping import require
from ml.scibs_dev import demo

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/methodology/joint/translation"
PUBLIC = ROOT / "private/cc-kg1-public.safetensors"
JOBS = 1016
N = 1142


def digest(data):
    return hashlib.sha256(data).hexdigest()


def private_write(path, data):
    with open(path, "xb", opener=lambda name, flags: os.open(name, flags, 0o600)) as f:
        f.write(data)


def split(rows, size=3954):
    order = sorted(rows)
    require(len(set(order)) == len(order))
    random.Random(907).shuffle(order)
    counts = [Counter(r[i] for r in rows) for i in range(3)]
    train, hold = [], []
    for row in order:
        if len(hold) < 2 * size and all(counts[i][k] > 1 for i, k in enumerate(row)):
            hold.append(row)
            for i, k in enumerate(row):
                counts[i][k] -= 1
        else:
            train.append(row)
    require(len(hold) == 2 * size)
    return dict(train=train, valid=hold[size:], test=hold[:size])


def inputs():
    cfg = demo.get_settings()
    snap = demo.CatalogueRepository(cfg.catalogue_path).snapshot()
    graph = graph_from_snapshot(snap)
    labels = read_index(graph, cfg.embedding_path)
    lock = demo.LOCK["graph"]
    require(
        snap.generation == lock["catalogue_generation"]
        and labels.metadata["vectors_sha256"] == lock["embedding_vectors_sha256"]
    )
    jobs = sorted(snap.summaries, key=lambda j: j.occupation_id)
    ids = {job.occupation_id: i for i, job in enumerate(jobs)}
    nodes = {n["uid"]: n for n in graph.nodes}
    docs = [j.title + " " + (j.description or "") for j in jobs]
    docs.extend(nodes[u]["name"] + " " + (nodes[u]["description"] or "") for u in labels.uids)
    edges = {(ids[e.job], e.relation, JOBS + e.concept): e for e in observations(graph, labels)}
    require(len(ids) == JOBS and len(edges) == 39540 and len(docs) == N)
    parts = split(list(edges))
    fake = swap([edges[t] for t in parts["train"]], 911)
    parts["swap"] = [(ids[e.job], e.relation, JOBS + e.concept) for e in fake]
    return docs, parts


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


def known(rows, jobs=JOBS, n=N):
    mask = torch.zeros(jobs, 5, n - jobs, dtype=torch.bool)
    h, r, t = torch.tensor(rows).T
    mask[h, r, t - jobs] = True
    return mask


def corrupt(batch, mask):
    jobs, _, concepts = mask.shape
    h, r, t = batch.T
    head = torch.rand(len(h)) < 0.5
    head[mask.all(0)[r, t - jobs]] = False
    head[mask.all(2)[h, r]] = True
    out = batch.clone()
    pending = torch.arange(len(h))
    for _ in range(1000):
        if not len(pending):
            return out
        a = pending[head[pending]]
        b = pending[~head[pending]]
        out[a, 0] = torch.randint(jobs, (len(a),))
        out[b, 2] = jobs + torch.randint(concepts, (len(b),))
        i, j, k = out[pending].T
        pending = pending[mask[i, j, k - jobs]]
    raise ValueError("Negative pool exhausted")


def distance(entities, relations, batch):
    i, r, j = batch.T
    return (entities[i] + relations[r] - entities[j]).abs().sum(-1)


def fit(rows, initial=None):
    torch.manual_seed(909)
    base = F.normalize(torch.randn(N, 32))
    entities = torch.nn.Parameter(base if initial is None else initial.clone())
    relations = torch.nn.Parameter(F.normalize(torch.randn(5, 32)))
    opt = torch.optim.Adam([entities, relations], lr=0.005)
    mask = known(rows)
    triples = torch.tensor(rows)

    curve = []
    for _ in range(40):
        cost = 0
        shuffled = triples[torch.randperm(len(rows))]
        negatives = corrupt(shuffled, mask)
        for positive, negative in zip(shuffled.split(1024), negatives.split(1024), strict=True):
            loss = (
                (
                    1
                    + distance(entities, relations, positive)
                    - distance(entities, relations, negative)
                )
                .relu()
                .mean()
            )
            require(loss.isfinite())
            opt.zero_grad()
            loss.backward()
            opt.step()
            with torch.no_grad():
                entities.copy_(F.normalize(entities))
            cost += loss.item() * len(positive)
        curve.append(cost / len(rows))
    return entities.detach(), relations.detach(), curve


def filtered(rows, ent, rel, truth):
    jobs = len(truth)
    ranks = {"head": [], "tail": []}
    for batch in torch.tensor(rows).split(128):
        h, r, t = batch.T
        for side in ranks:
            if side == "tail":
                target = t
                distance = torch.cdist(ent[h] + rel[r], ent, p=1)
                distance[:, jobs:].masked_fill_(truth[h, r], torch.inf)
            else:
                target = h
                distance = torch.cdist(ent[t] - rel[r], ent, p=1)
                distance[:, :jobs].masked_fill_(truth[:, r, t - jobs].T, torch.inf)
            # Restore the held target with the same floating-point arithmetic as candidates.
            center = ent[h] + rel[r] if side == "tail" else ent[t] - rel[r]
            own = torch.cdist(center[:, None], ent[target, None], p=1).reshape(-1, 1)
            distance.scatter_(1, target[:, None], own)
            rank = 1 + (distance < own).sum(1) + ((distance == own).sum(1) - 1) * 0.5
            ranks[side].append(rank)

    def report(r):
        return dict(
            queries=len(r),
            hits1=(r <= 1).double().mean().item(),
            hits10=(r <= 10).double().mean().item(),
            mrr=r.double().reciprocal().mean().item(),
        )

    return {
        **{k: report(torch.cat(v)) for k, v in ranks.items()},
        "both": report(torch.cat(ranks["head"] + ranks["tail"])),
    }


def run():
    require(not PUBLIC.exists() and not PUBLIC.is_symlink(), "Public stage already exists")
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    docs, parts = inputs()
    meta = dict(
        splits={
            k: dict(count=len(v), sha256=digest(json.dumps(v).encode())) for k, v in parts.items()
        }
    )
    start = perf_counter()
    vectors, stats = word2vec(docs)
    meta["word2vec"] = dict(**stats, seconds=perf_counter() - start)
    truth = known(parts["train"] + parts["valid"] + parts["test"])
    tensors = {
        "text": vectors,
        "train": torch.tensor(parts["train"]),
        "swap": torch.tensor(parts["swap"]),
    }
    for arm in ("standard", "word", "rewired"):
        start = perf_counter()
        e, r, c = fit(
            parts["swap" if arm == "rewired" else "train"], None if arm == "standard" else vectors
        )
        meta[arm] = dict(curve=c, seconds=perf_counter() - start)
        tensors[arm + ".entity"] = e
        tensors[arm + ".relation"] = r
        if arm != "rewired":
            for key in ("valid", "test"):
                meta[arm][key] = filtered(parts[key], e, r, truth)
        print(arm, "complete", flush=True)
    payload = save(tensors)
    private_write(PUBLIC, payload)
    meta["sha256"] = digest(payload)
    (DOC / "links.json").write_text(json.dumps(meta, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    run()
