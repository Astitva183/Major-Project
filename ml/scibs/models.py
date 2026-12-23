"""Feature-only cold student models and ordered cumulative logits on the four cut points."""

import math
from copy import deepcopy

import torch
from torch import nn
from torch.nn import functional as F

from ml.models.gcn_ranker import GCNRanker
from ml.models.gmf import GMF
from ml.scibs.mapping import FEATURES, require

ALPHAS = (0.0, 0.25, 0.5, 0.75, 1.0)
PENALTIES = (0.1, 1.0, 10.0, 100.0)
EPOCHS = 60
SEED = 42


def tensors(pairs):
    def matrix(rows):
        return torch.tensor(
            [[float("nan") if v is None else v for v in row] for row in rows], dtype=torch.float32
        )

    x, y = zip(*pairs, strict=True)
    return matrix(x), matrix(y)


def fit_encoder(x):
    means = x.nanmean(0)
    require(x.size(1) == len(FEATURES) and torch.isfinite(means).all())
    scale = (x - means).square().nanmean(0).sqrt()
    return means, torch.where(scale > 0, scale, 1.0)


def transform(x, encoder):
    means, scale = encoder
    return torch.cat([((x - means) / scale).nan_to_num(), x.isnan().float()], 1)


def ridge(x, y, penalty):
    weights = []
    for col in y.T:
        mask = col.isfinite()
        z = x[mask]
        target = col[mask]
        center = z.mean(0)
        z = z - center
        beta = torch.linalg.solve(
            z.T @ z + penalty * torch.eye(z.size(1)), z.T @ (target - target.mean())
        )
        weights.append(torch.cat([beta, (target.mean() - center @ beta).view(1)]))
    return torch.stack(weights, 1)


def linear(x, w):
    return (x @ w[:-1] + w[-1]).clamp(1, 5)


class Ordinal(nn.Module):
    def __init__(self, kind, graph):
        super().__init__()
        features = 2 * len(FEATURES)
        self.kind = kind
        self.rank = (
            GCNRanker(graph.x.size(1), features)
            if kind == "gcn"
            else GMF(features, len(graph.occupation_ids))
        )
        self.gaps = nn.Parameter(torch.zeros(3))

    def forward(self, x, indices, graph):
        # Index once for the full student x surveyed-occupation grid.
        jobs = (
            self.rank.career_embeddings(graph)[indices]
            if self.kind == "gcn"
            else self.rank.career(indices)
        )
        scores = self.rank.head(self.rank.student(x)[:, None, :] * jobs).squeeze(-1)
        cuts = F.pad(F.softplus(self.gaps).cumsum(0), (1, 0))
        return scores[:, :, None] - (cuts - cuts.mean())


def loss(logits, y):
    observed = y.isfinite()
    labels = (y[observed][:, None] > torch.arange(1, 5)).float()
    return F.binary_cross_entropy_with_logits(logits[observed], labels)


def expected(logits):
    return 1 + logits.sigmoid().sum(-1)


def optimize(model, train, valid, indices, graph, epochs):
    opt = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=0.0001)
    best = math.inf
    curve = []
    for epoch in range(1, epochs + 1):
        model.train()
        opt.zero_grad()
        error = loss(model(train[0], indices, graph), train[1])
        error.backward()
        opt.step()
        model.eval()
        with torch.no_grad():
            training = loss(model(train[0], indices, graph), train[1]).item()
            validation = loss(model(valid[0], indices, graph), valid[1]).item()
        require(math.isfinite(training) and math.isfinite(validation))
        curve.append([training, validation])
        if validation < best:
            best, chosen, state = validation, epoch, deepcopy(model.state_dict())
    model.load_state_dict(state)
    return state, dict(epoch=chosen, curve=curve)


def inputs(graph, codes):
    indices = torch.tensor([graph.occupation_ids.index(c) for c in codes])
    require(torch.isin(graph.occupation_indices[indices], graph.edge_index[0]).all())
    return indices


def fit(dev, graph, epochs=EPOCHS):
    torch.manual_seed(SEED)
    indices = inputs(graph, dev["codes"])
    raw, y = tensors(dev["train"])
    valid, vy = tensors(dev["valid"])
    require(y.isfinite().any(0).all() and vy.isfinite().any())
    encoder = fit_encoder(raw)
    x, v = transform(raw, encoder), transform(valid, encoder)
    weights = {"encoder": encoder, "mean": y.nanmean(0)}
    paths = {p: ridge(x, y, p) for p in PENALTIES}
    errors = {p: float((linear(v, w) - vy).square().nanmean()) for p, w in paths.items()}
    selected = min(errors, key=errors.get)
    weights["ridge"] = paths[selected]
    info = dict(seed=SEED, epochs=epochs, ridge_penalty=selected, validation_mse=errors)
    predictions = []
    for kind in ("gcn", "gmf"):
        model = Ordinal(kind, graph)
        weights[kind], info[kind] = optimize(model, (x, y), (v, vy), indices, graph, epochs)
        with torch.no_grad():
            predictions.append(model(v, indices, graph))
    a, b = predictions
    scores = {p: loss(p * a + (1 - p) * b, vy).item() for p in ALPHAS}
    weights["alpha"] = min(scores, key=scores.get)
    info.update(alpha=weights["alpha"], validation_bce=scores)
    return weights, info


def predictors(weights, graph, codes):
    indices = inputs(graph, codes)

    def load(kind):
        model = Ordinal(kind, graph)
        model.load_state_dict(weights[kind])
        model.eval()
        return lambda x: model(x, indices, graph)

    gcn, gmf = load("gcn"), load("gmf")
    alpha = weights["alpha"]

    def wrap(fn):
        return lambda raw: fn(transform(raw, weights["encoder"]))

    return {
        "item_mean": lambda raw: weights["mean"].expand(len(raw), -1),
        "ridge": wrap(lambda x: linear(x, weights["ridge"])),
        "gcn": wrap(lambda x: expected(gcn(x))),
        "gmf": wrap(lambda x: expected(gmf(x))),
        "fusion": wrap(lambda x: expected(alpha * gcn(x) + (1 - alpha) * gmf(x))),
    }
