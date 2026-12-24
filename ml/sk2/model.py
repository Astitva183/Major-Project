"""Development-only CC-SK2 kernels. Checkpoints contain all fixed projections."""

import torch
from torch import nn
from torch.nn import functional as F

from ml.skills.model import Ranker, projection

SCREEN = ("typed", "shuffle", "onehop", "individual", "initialized", "gated", "pair", "combined")
REF = ("reference", "sparse", "six")


def build(e, r, edges, jobs, design, arm, seed):
    means, present = projection(e, edges, jobs)
    if design in REF:
        return Ranker(e, r, means, present)
    j, t, i = edges.T
    kind = torch.zeros(len(e), dtype=torch.long)
    kind[i] = t
    assert (kind[i] == t).all()
    degree = torch.bincount(i, minlength=len(e)).float().clamp_min(1)
    if design in SCREEN[3:]:
        # Two fixed quadratures per relation, sharing the same neighbor transforms.
        back = torch.zeros_like(e).index_add_(0, i, e[j]) / degree[:, None]
        ix = j * 6 + t
        v = torch.cat([e[i], back[i]], 1) / degree[i, None]
        den = torch.zeros(jobs * 6).index_add_(0, ix, 1 / degree[i])
        weighted = torch.zeros(jobs * 6, 64).index_add_(0, ix, v) / den.clamp_min(1e-10)[:, None]
        means = torch.cat([means, weighted.view(jobs, 6, 64)], 1)
        present = present.repeat(1, 2)
    gen = torch.Generator().manual_seed(seed + 100)
    if arm == "randomized":
        perm = torch.randperm(jobs, generator=gen)
        means, present = means[perm], present[perm]
        e = torch.cat([e[perm], e[jobs:]])
    if arm == "free":

        def rand(z):
            return F.normalize(torch.randn(z.shape, generator=gen), dim=-1)

        means, present = rand(means), torch.ones_like(present)
        e = torch.cat([rand(e[:jobs]), e[jobs:]])
    return Candidate(
        e, r, means, present, kind[jobs:], torch.log1p(jobs / degree[jobs:]), design, arm
    )


class Candidate(Ranker):
    def __init__(self, e, r, means, present, kind, idf, design, arm):
        super().__init__(e, r, means, present, arm)
        self.register_buffer("kind", kind)
        self.register_buffer("idf", idf)
        self.types = nn.Parameter(torch.randn(6, 32) * 0.02)
        self.norm = nn.LayerNorm(32)
        self.dropout = nn.Dropout(0.15)
        self.mix = nn.Linear(32, 6) if means.size(1) == 12 else None
        self.fusion = nn.Linear(32, 1) if design in SCREEN[5:] else None
        if design == "onehop":
            self.reverse = None
        if design in SCREEN[4:]:
            self.factor = nn.Parameter(e[: len(means)].clone())

    def forward(self, x, trace=None):
        j = len(self.means)
        ids = x.clamp_min(0)
        e = self.entity[j + ids] + self.types[self.kind[ids]]
        a = (
            (self.gate(e).squeeze(-1) + self.idf[ids].log())
            .masked_fill(x < 0, -torch.inf)
            .softmax(1)
        )
        z = (e * a[:, :, None]).sum(1)
        p = self.dropout(self.norm(z + self.project(z)).tanh())
        g, m = self.head.weight.chunk(2, 1)
        mf = (p * m) @ self.factor.T
        if self.arm == "gmf":
            return mf
        base, back = self.means.chunk(2, -1)
        h = (
            self.forward_map(torch.tanh(base + self.reverse(back) if self.reverse else base))
            * self.present[:, :, None]
        )
        w = (p @ self.relation.T).softmax(1)
        if self.mix:
            b = self.mix(p).sigmoid()
            w = torch.cat([w * (1 - b), w * b], 1)
        den = (w @ self.present.T).clamp_min(1e-30)
        root = self.entity[:j]
        graph = (p * g) @ root.T + torch.einsum(
            "brd,jrd->bj", w[:, :, None] * (p * g)[:, None], h
        ) / den
        if self.arm == "gcn":
            return graph
        alpha = self.fusion(p).sigmoid() if self.fusion else torch.ones_like(p[:, :1])
        beta = 1 - alpha if self.fusion else alpha
        graph, mf = alpha * graph, beta * mf
        if trace is not None:
            trace.update(student=p, pool=a, graph_score=graph, gmf_score=mf, alpha=alpha, beta=beta)
            if trace.get("full"):
                weights = w[:, None] * self.present[None] / den[:, :, None]
                agg = root + torch.einsum("bjr,jrd->bjd", weights, h)
                trace.update(weights=weights, gcn=p[:, None] * agg, gmf=p[:, None] * self.factor)
        return graph + mf


def restore(state, design, arm):
    args = [state[k] for k in ("entity", "relation", "means", "present")]
    model = (
        Ranker(*args)
        if design in REF
        else Candidate(*args, state["kind"], state["idf"], design, arm)
    )
    model.load_state_dict(state)
    return model.eval()
