"""Shared offline training and evaluation utilities."""

import math
from dataclasses import dataclass

import torch

from backend.app.services.embeddings import DIMENSION, local_encoder
from ml.features import profile_features
from ml.models.gcn_ranker import GCNRanker
from ml.prepare_dataset import DataError


@dataclass
class Pairs:
    profiles: torch.Tensor
    items: torch.Tensor
    labels: torch.Tensor
    groups: tuple[tuple[int, int], ...]


def prepare(records, graph, encoder=None):
    encoder = encoder if encoder is not None else local_encoder()
    lookup = {code: i for i, code in enumerate(graph.occupation_ids)}
    profiles, items, labels, groups = [], [], [], []
    for record in records:
        features = profile_features(record.profile, encoder)
        if not features[-3:].any():
            raise DataError("Each research profile requires at least one supported input")
        start = len(items)
        for judgment in record.judgments:
            profiles.append(features)
            items.append(lookup[judgment.occupation_id])
            labels.append(judgment.relevant)
        groups.append((start, len(items)))
    return Pairs(
        torch.stack(profiles),
        torch.tensor(items),
        torch.tensor(labels, dtype=torch.float32),
        tuple(groups),
    )


def predict(model, pairs, graph):
    model.eval()
    with torch.no_grad():
        if isinstance(model, GCNRanker):
            return model(pairs.profiles, pairs.items, graph, model.career_embeddings(graph))
        return model(pairs.profiles, pairs.items)


def fit(model, train, validation, graph, *, epochs, batch_size, lr, seed):
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = torch.nn.BCEWithLogitsLoss()
    rng = torch.Generator().manual_seed(seed)
    best_loss, best_state, best_epoch = float("inf"), None, 0
    for epoch in range(1, epochs + 1):
        model.train()
        for indices in torch.randperm(len(train.items), generator=rng).split(batch_size):
            optimizer.zero_grad()
            inputs = (train.profiles[indices], train.items[indices])
            scores = model(*inputs, graph) if isinstance(model, GCNRanker) else model(*inputs)
            loss = loss_fn(scores, train.labels[indices])
            if not torch.isfinite(loss):
                raise ValueError("Non-finite training loss")
            loss.backward()
            optimizer.step()
        loss = loss_fn(predict(model, validation, graph), validation.labels).item()
        if loss < best_loss:
            best_loss, best_epoch = loss, epoch
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
    if best_state is None:
        raise ValueError("No finite validation checkpoint")
    model.load_state_dict(best_state)
    return {"epoch": best_epoch, "validation_bce": best_loss}


def item_rates(train, occupation_count):
    counts, positives = torch.zeros(occupation_count), torch.zeros(occupation_count)
    counts.scatter_add_(0, train.items, torch.ones_like(train.labels))
    positives.scatter_add_(0, train.items, train.labels)
    return positives / counts.clamp_min(1)


def cosine_baseline(pairs, graph):
    axes = pairs.profiles[:, : 3 * DIMENSION].reshape(-1, 3, DIMENSION)
    masks = pairs.profiles[:, -3:]
    similarity = (axes * graph.career_centroids[pairs.items, None, :]).sum(-1)
    return (similarity * masks).sum(-1) / masks.sum(-1).clamp_min(1)


def ranking_metrics(scores, pairs, seed=42, bootstrap=1000):
    """Macro student, judged candidates only; stable ties by sorted occupation ID."""
    if scores.shape != pairs.labels.shape or not torch.isfinite(scores).all():
        raise ValueError("Invalid scores")
    values = {}
    for k in (5, 10):
        recalls, ndcgs = [], []
        for start, end in pairs.groups:
            order = sorted(
                range(start, end), key=lambda i: (-float(scores[i]), int(pairs.items[i]))
            )
            labels = [float(pairs.labels[i]) for i in order[:k]]
            positives = int(pairs.labels[start:end].sum())

            def dcg(seq):
                return sum(value / math.log2(i + 2) for i, value in enumerate(seq))

            recalls.append(sum(labels) / positives)
            ndcgs.append(dcg(labels) / dcg([1] * min(k, positives)))
        for name, rows in ((f"recall@{k}", recalls), (f"ndcg@{k}", ndcgs)):
            data = torch.tensor(rows, dtype=torch.float64)
            entry = {"mean": float(data.mean()), "ci95": None}
            if len(rows) > 1:
                generator = torch.Generator().manual_seed(seed)
                means = torch.stack(
                    [
                        data[torch.randint(len(rows), (len(rows),), generator=generator)].mean()
                        for _ in range(bootstrap)
                    ]
                )
                entry["ci95"] = torch.quantile(
                    means, torch.tensor([0.025, 0.975], dtype=means.dtype)
                ).tolist()
            values[name] = entry
    return {"students": len(pairs.groups), "judgments": len(pairs.items), "metrics": values}


def compare(gcn, gmf, pairs, graph, rates, alpha):
    a, b = predict(gcn, pairs, graph), predict(gmf, pairs, graph)
    return {
        name: ranking_metrics(scores, pairs)
        for name, scores in {
            "train_item_relevance": rates[pairs.items],
            "public_concept_cosine": cosine_baseline(pairs, graph),
            "gcn": a,
            "gmf": b,
            "fusion": alpha * a + (1 - alpha) * b,
        }.items()
    }
