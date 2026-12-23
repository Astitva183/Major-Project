"""Development-only ordinal and pairwise models over a fixed public graph."""

from dataclasses import dataclass

import torch
from torch import nn
from torch.nn import functional as F
from torch_geometric.nn.conv.gcn_conv import gcn_norm

from ml.scibs.mapping import require
from ml.scibs.models import expected, loss


@dataclass(frozen=True)
class Config:
    layers: int = 2
    width: int = 32
    dropout: float = 0.1
    center: bool = False
    residual: bool = False
    factors: bool = False
    bias: bool = False
    graph: str = "public"
    objective: str = "ordinal"
    features: str = "six"
    mlp: bool = True
    lr: float = 0.01
    decay: float = 0.0001
    epochs: int = 140
    patience: int = 30


def adjacency(graph):
    links, w = gcn_norm(graph.edge_index, num_nodes=len(graph.x))
    return torch.sparse_coo_tensor(links, w, (len(graph.x),) * 2).coalesce()


def public_inputs(graph, adj, indices, mode):
    x = graph.x
    jobs = graph.occupation_indices[indices]
    generator = torch.Generator().manual_seed(481)
    if mode == "no_semantics":
        x = x.clone()
        x[:, :-4] = 0
    elif mode == "shuffle":
        x = x.clone()
        for col in (-3, -2, -1):
            group = torch.where(x[:, col] == 1)[0]
            x[group, :-4] = x[group[torch.randperm(len(group), generator=generator)], :-4]
    elif mode == "rewire":
        # Permute whole occupation neighborhoods, preserving graph degree distribution.
        jobs = jobs[torch.randperm(len(jobs), generator=generator)]
    elif mode == "self":
        adj = None
    else:
        require(mode == "public")
    return (x if adj is None else adj @ x), adj, jobs


class Model(nn.Module):
    def __init__(self, c, dim, public, means):
        super().__init__()
        self.c = c
        self.first, self.adj, self.jobs = public
        h = c.width
        self.student = (
            nn.Sequential(nn.Linear(dim, 64), nn.ReLU(), nn.Dropout(c.dropout), nn.Linear(64, h))
            if c.mlp
            else nn.Linear(dim, h)
        )
        self.head = nn.Linear(h, 1)
        self.gaps = nn.Parameter(torch.zeros(3))
        self.factor = nn.Parameter(torch.randn(len(means), h) * 0.2) if c.factors else None
        self.bias = (
            nn.Parameter(torch.logit(((means - 1) / 4).clamp(0.01, 0.99))) if c.bias else None
        )
        self.layers = nn.ModuleList(
            nn.Linear(self.first.size(1) if i == 0 else h, h) for i in range(c.layers)
        )
        require(c.layers or c.factors)

    def careers(self):
        if not self.layers:
            return self.factor
        x = self.layers[0](self.first)
        for layer in self.layers[1:]:
            a = F.dropout(x.relu(), self.c.dropout, self.training)
            delta = layer(a if self.adj is None else self.adj @ a)
            x = x + delta if self.c.residual else delta
        out = x[self.jobs]
        if self.c.center:
            out = out - out.mean(0)
        return out if self.factor is None else out + self.factor

    def forward(self, x, cached=None):
        jobs = self.careers() if cached is None else cached
        score = self.head(self.student(x)[:, None, :] * jobs).squeeze(-1)
        if self.bias is not None:
            score = score + self.bias
        cuts = F.pad(F.softplus(self.gaps).cumsum(0), (1, 0))
        return score.unsqueeze(-1) - (cuts - cuts.mean())


def objective(logits, y, kind):
    require(kind in {"ordinal", "combined", "pair"})
    if kind == "ordinal":
        return loss(logits, y)
    # A NaN or tie cannot satisfy strict preference. Each observed pair contributes once.
    i, j, k = torch.where(y[:, :, None] > y[:, None, :])
    require(len(i) > 0)
    s = logits.mean(-1)
    pair = F.softplus(s[i, k] - s[i, j]).mean()
    return pair if kind == "pair" else 0.5 * (pair + loss(logits, y))


def ndcg(scores, y, k):
    mask = y.isfinite()
    gain = (y - 1).nan_to_num()
    discounts = 1 / torch.arange(2, k + 2, dtype=torch.float64).log2()
    order = scores.masked_fill(~mask, -torch.inf).argsort(descending=True, stable=True)[:, :k]
    dcg = (gain.gather(1, order) * discounts).sum(1)
    ideal = (gain.sort(descending=True).values[:, :k] * discounts).sum(1)
    ok = (mask.sum(1) >= k) & (ideal > 0)
    require(ok.any())
    return (dcg[ok] / ideal[ok]).mean().item()


def metrics(scores, y):
    require(scores.isfinite().all())
    err = scores - y
    return dict(
        n5=ndcg(scores, y, 5),
        n10=ndcg(scores, y, 10),
        mae=err.abs().nanmean(1).nanmean().item(),
        rmse=err.square().nanmean(1).sqrt().nanmean().item(),
        spread=scores.std(1, correction=0).mean().item(),
        item_error=err.nanmean(0).abs().nanmean().item(),
    )


def blend(left, right, alpha, rule):
    require(0 <= alpha <= 1 and rule in ("ratings", "logits"))
    if alpha == 0:
        return expected(right())
    if alpha == 1:
        return expected(left())
    a, b = left(), right()
    if rule == "logits":
        return expected(alpha * a + (1 - alpha) * b)
    require(rule == "ratings")
    return alpha * expected(a) + (1 - alpha) * expected(b)


def scorer(model):
    """Bind a career cache to an inference snapshot, independent of later model updates."""
    from copy import deepcopy

    snapshot = deepcopy(model).eval().requires_grad_(False)
    careers = snapshot.careers()

    @torch.inference_mode()
    def score(x):
        return snapshot(x, careers)

    return score
