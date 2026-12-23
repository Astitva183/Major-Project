"""Typed observations, controlled endpoint permutations and a joint ordinal predictor."""

import random
from collections import Counter
from dataclasses import dataclass

import torch
from torch import nn
from torch.nn import functional as F

from backend.app.services.ranking.graph import GraphIndex
from ml.scibs.mapping import require

RELATIONS = (
    "HAS_CAREER_INTEREST",
    "HAS_SPECIFIC_INTEREST",
    "HAS_ESSENTIAL_SKILL",
    "HAS_TRANSFERABLE_SKILL",
    "HAS_WORK_ACTIVITY",
)


@dataclass(frozen=True)
class Edge:
    job: str
    relation: int
    concept: int
    weight: float


def observations(graph, labels):
    index = GraphIndex.build(graph)
    rows = {uid: i for i, uid in enumerate(labels.uids)}
    result = []
    for uid, edges in index.incoming.items():
        for e in edges:
            if e["type"] == "USES_SOFTWARE":
                continue
            r = RELATIONS.index(e["type"])
            props = e["properties"]
            maximum = 7 if r < 2 else 5
            require(props["scale_id"] == ("OI" if r < 2 else "IM"))
            job = index.nodes[e["source_uid"]]["occupation_id"]
            result.append(Edge(job, r, rows[uid], props["value"] / maximum))
    require(len({(e.job, e.concept) for e in result}) == len(result))
    return result


def swap(edges, seed):
    """Switch targets within relation across the full catalogue before panel selection."""
    rng = random.Random(seed)
    result = []
    for r in range(len(RELATIONS)):
        pool = [e for e in edges if e.relation == r]
        pairs = {(e.job, e.concept) for e in pool}
        require(len(pool) == len(pairs))
        for _ in range(10 * len(pool) if len(pool) > 1 else 0):
            i, j = rng.sample(range(len(pool)), 2)
            a, b = pool[i], pool[j]
            if (a.job, b.concept) in pairs or (b.job, a.concept) in pairs:
                continue
            pairs.remove((a.job, a.concept))
            pairs.remove((b.job, b.concept))
            pairs.update(((a.job, b.concept), (b.job, a.concept)))
            pool[i] = Edge(a.job, r, b.concept, a.weight)
            pool[j] = Edge(b.job, r, a.concept, b.weight)
        result.extend(pool)
    require(
        Counter((e.job, e.relation, e.weight) for e in result)
        == Counter((e.job, e.relation, e.weight) for e in edges)
    )
    require(
        Counter((e.concept, e.relation) for e in result)
        == Counter((e.concept, e.relation) for e in edges)
    )
    return result


@dataclass
class Panel:
    vectors: torch.Tensor
    ids: torch.Tensor
    types: torch.Tensor
    values: torch.Tensor
    mask: torch.Tensor


def panel(edges, codes, vectors):
    groups = {code: [] for code in codes}
    for e in edges:
        if e.job in groups:
            groups[e.job].append(e)
    require(len(groups) == len(codes) and all(groups.values()))
    shape = (len(codes), max(map(len, groups.values())))
    ids = torch.zeros(shape, dtype=torch.long)
    types = torch.zeros_like(ids)
    values = torch.zeros(shape)
    for j, group in enumerate(groups.values()):
        for i, e in enumerate(sorted(group, key=lambda e: (e.relation, e.concept))):
            require(0 < e.weight <= 1)
            ids[j, i], types[j, i], values[j, i] = e.concept, e.relation, e.weight
    return Panel(vectors, ids, types, values, values > 0)


def graph_free(jobs):
    # Fixed job-specific noise, independent of degree, label semantics and student outcomes.
    rng = torch.Generator().manual_seed(481)
    shape = (jobs, 40)
    return Panel(
        F.normalize(torch.randn(jobs * 40, 384, generator=rng)),
        torch.arange(jobs * 40).reshape(shape),
        torch.randint(5, shape, generator=rng),
        torch.rand(shape, generator=rng),
        torch.ones(shape, dtype=torch.bool),
    )


class Joint(nn.Module):
    def __init__(self, data, means, mode="joint"):
        super().__init__()
        self.data = data
        self.mode = mode
        self.student = nn.Linear(12, 32)
        self.factor = nn.Parameter(0.2 * torch.randn(len(means), 32))
        self.semantic = nn.Linear(384, 32, bias=False)
        self.relations = nn.Parameter(0.2 * torch.randn(len(RELATIONS), 32))
        self.scale = nn.Parameter(0.2 * torch.randn(32))
        self.head = nn.Linear(64, 1)
        self.bias = nn.Parameter(torch.logit(((means - 1) / 4).clamp(0.01, 0.99)))
        self.gaps = nn.Parameter(torch.zeros(3))

    def components(self, x):
        d = self.data
        student = self.student(x)
        msg = self.semantic(d.vectors)[d.ids] * (self.mode != "no_semantics")
        msg = msg + self.relations[d.types] * (self.mode != "no_relation")
        msg = msg + d.values.unsqueeze(-1) * self.scale * (self.mode != "no_weight")
        # [jobs,batch,slots] avoids materializing [batch,jobs,slots,width].
        energy = (student @ msg.transpose(1, 2)) / (32**0.5)
        if self.mode == "uniform":
            energy = torch.zeros_like(energy)
        att = energy.masked_fill(~d.mask[:, None, :], -torch.inf).softmax(-1)
        context = (att @ msg).transpose(0, 1)
        g = student[:, None, :] * context
        f = student[:, None, :] * self.factor
        score = self.head(torch.cat([g, f], dim=-1)).squeeze(-1) + self.bias
        cuts = F.pad(F.softplus(self.gaps).cumsum(0), (1, 0))
        logits = score.unsqueeze(-1) - (cuts - cuts.mean())
        return logits, student, msg, att, context, g, f, score

    def forward(self, x):
        return self.components(x)[0]
