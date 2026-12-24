"""Inductive one-hop relation-aware graph convolution and content-generated GMF."""

import math
from dataclasses import dataclass

import torch
from torch import nn
from torch.nn import functional as F

from ml.joint.model import RELATIONS, Panel
from ml.scibs.mapping import require


def singleton(vectors):
    """Controls have a constant offset (single type and value), no graph observations."""
    ids = torch.arange(len(vectors))[:, None]
    return Panel(
        vectors,
        ids,
        torch.zeros_like(ids),
        torch.ones(ids.shape),
        torch.ones_like(ids, dtype=torch.bool),
    )


def degree_basis(counts):
    centers = torch.linspace(0, math.log(127), 384)
    distance = (counts.float().log1p()[:, None] - centers) / 0.25
    return F.normalize(torch.exp(-0.5 * distance.square()), dim=1)


def select(data, rows):
    """Compact to just the requested public features and trim local padding."""
    ids, types, values, mask = (a[rows] for a in (data.ids, data.types, data.values, data.mask))
    require(len(rows) > 0 and mask.any(1).all())
    width = int(mask.any(0).nonzero()[-1, 0]) + 1
    mask = mask[:, :width]
    ids = ids[:, :width].masked_fill(~mask, 0)
    chosen, inverse = torch.unique(ids[mask], return_inverse=True)
    local = torch.zeros_like(ids)
    local[mask] = inverse
    return Panel(data.vectors[chosen], local, types[:, :width], values[:, :width], mask)


@dataclass
class Pass:
    student: torch.Tensor
    messages: torch.Tensor
    attention: torch.Tensor
    context: torch.Tensor
    factors: torch.Tensor
    joined: torch.Tensor
    score: torch.Tensor
    cuts: torch.Tensor
    logits: torch.Tensor


class InductiveJoint(nn.Module):
    """All parameters are shared. Job count, codes and node indices are absent from state."""

    def __init__(self):
        super().__init__()
        self.student = nn.Linear(12, 32)
        self.semantic = nn.Linear(384, 32, bias=False)
        self.relations = nn.Parameter(torch.randn(len(RELATIONS), 32) * 0.2)
        self.scale = nn.Parameter(torch.randn(32) * 0.2)
        self.generator = nn.Linear(32, 32)
        self.head = nn.Linear(64, 1)
        self.gaps = nn.Parameter(torch.zeros(3))

    def components(self, x, data):
        p = self.student(x)
        m = self.semantic(data.vectors)[data.ids] + self.relations[data.types]
        m = m + data.values[:, :, None] * self.scale
        mask = data.mask
        require(mask.any(1).all(), "Cannot infer from an empty occupation neighborhood")
        pooled = m.masked_fill(~mask[:, :, None], 0).sum(1) / mask.sum(1, keepdim=True)
        factors = torch.tanh(self.generator(pooled))
        energy = (p @ m.transpose(1, 2)) / math.sqrt(32)
        a = energy.masked_fill(~mask[:, None, :], -torch.inf).softmax(-1)
        context = (a @ m).transpose(0, 1)
        joined = torch.cat((p[:, None] * context, p[:, None] * factors), dim=-1)
        score = self.head(joined).squeeze(-1)
        cuts = F.pad(F.softplus(self.gaps).cumsum(0), (1, 0))
        cuts = cuts - cuts.mean()
        return Pass(p, m, a, context, factors, joined, score, cuts, score[:, :, None] - cuts)

    def forward(self, x, data):
        return self.components(x, data).logits
