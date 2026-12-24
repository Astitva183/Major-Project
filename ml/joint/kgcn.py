"""Relation-conditioned propagation for the existing joint ordinal ranker."""

import random
from collections import defaultdict

import torch
from torch import nn
from torch.nn import functional as F

from ml.scibs.mapping import require

# mode -> aggregator, hops, weighted Eq.10, content-generated factors
MODES = {
    "sum": ("sum", 2, False, False),
    "concat": ("concat", 2, False, False),
    "neighbor": ("neighbor", 2, False, False),
    "weighted": ("sum", 2, True, False),
    "generated": ("sum", 2, False, True),
    "one": ("sum", 1, False, False),
    "standard": ("sum", 2, False, False),
    "rewired": ("sum", 2, False, False),
    "text": ("sum", 2, False, False),
}
SERVED = ("sum", "concat", "neighbor", "weighted", "generated")


def sample(triples, roots, hops=2, k=8, seed=910):
    """Signed one-based relations. A shared draw per node for every layer and student."""
    require(hops > 0 and k > 0 and len(roots) > 0 and len(set(roots)) == len(roots))
    rng = random.Random(seed)
    links = defaultdict(list)
    for src, r, dst in triples:
        links[src].append((dst, r + 1))
        links[dst].append((src, -r - 1))
    picks = {}
    for node, items in sorted(links.items()):
        choices = sorted(items)
        picks[node] = rng.sample(choices, k) if len(choices) >= k else rng.choices(choices, k=k)
    active = list(roots)
    out = {}
    for level in range(hops):
        require(all(j in picks for j in active))
        rows = [picks[j] for j in active]
        expanded = active + sorted({j for row in rows for j, _ in row} - set(active))
        ids = {node: i for i, node in enumerate(expanded)}
        out[f"idx{level}"] = torch.tensor([[ids[j] for j, _ in row] for row in rows])
        out[f"rel{level}"] = torch.tensor([[r for _, r in row] for row in rows])
        active = expanded
    return out, active


def neighborhood(weights, roots, mode):
    arm = mode if mode in ("standard", "rewired") else "word"
    triples = weights["swap" if arm == "rewired" else "train"].tolist()
    entities = weights[arm + ".entity"]
    relations = weights[arm + ".relation"]
    if mode == "text":
        entities = weights["text"]
        relations = torch.zeros_like(relations)
        triples = [(i, 0, i) for i in roots]
    graph, nodes = sample(triples, roots, MODES[mode][1])
    return dict(**graph, entities=entities[nodes]), relations


class KGJoint(nn.Module):
    def __init__(
        self,
        graph,
        relations,
        means,
        aggregator="sum",
        hops=2,
        weighted=False,
        generated=False,
        alpha=0.5,
    ):
        super().__init__()
        require(aggregator in ("sum", "concat", "neighbor") and 0 < alpha < 1 and hops > 0)
        self.aggregator = aggregator
        self.weighted = weighted
        self.alpha = alpha
        self.student = nn.Linear(12, 32)
        self.relations = nn.Parameter(relations.clone())
        self.layers = nn.ModuleList(
            nn.Linear(64 if aggregator == "concat" else 32, 32) for _ in range(hops)
        )
        self.generator = nn.Linear(32, 32) if generated else None
        self.factor = None if generated else nn.Parameter(torch.randn(len(means), 32) * 0.2)
        self.bias = (
            None if generated else nn.Parameter(torch.logit(((means - 1) / 4).clamp(0.01, 0.99)))
        )
        self.head = nn.Linear(32 if weighted else 64, 1)
        self.gaps = nn.Parameter(torch.zeros(3))
        for key, value in graph.items():
            self.register_buffer(key, value)

    def propagate(self, p, graph=None):
        # Generated models may consume a different compatible public neighborhood.
        require(graph is None or self.generator is not None)

        def get(name):
            return getattr(self, name) if graph is None else graph[name]

        raw = get("entities")
        h = raw
        importance = p @ self.relations.T
        traces = []
        for layer, i in zip(self.layers, reversed(range(len(self.layers))), strict=True):
            idx, rel = get(f"idx{i}"), get(f"rel{i}")
            scores = importance[:, rel.abs() - 1] * rel.sign()
            weights = scores.softmax(-1)
            if h.ndim == 2:
                summary = (weights.transpose(0, 1) @ h[idx]).transpose(0, 1)
                own = h[: len(idx)].expand(len(p), -1, -1)
            else:
                summary = (weights.unsqueeze(-2) @ h[:, idx]).squeeze(-2)
                own = h[:, : len(idx)]
            if self.aggregator == "sum":
                joined = own + summary
            elif self.aggregator == "concat":
                joined = torch.cat((own, summary), -1)
            else:
                joined = summary
            h = layer(joined).sigmoid()
            traces.append((scores, weights, summary, h))
        factors = self.factor
        if self.generator is not None:
            messages = raw[idx] + self.relations[rel.abs() - 1] * rel.sign().unsqueeze(-1)
            factors = self.generator(messages.mean(1)).tanh()
        return h, factors, traces

    def components(self, x, graph=None):
        p = self.student(x)
        h, f, traces = self.propagate(p, graph)
        a, b = p[:, None] * h, p[:, None] * f
        fused = self.alpha * b + (1 - self.alpha) * a if self.weighted else torch.cat([a, b], -1)
        score = self.head(fused).squeeze(-1)
        if self.bias is not None:
            score = score + self.bias
        cuts = F.pad(F.softplus(self.gaps).cumsum(0), (1, 0))
        cuts = cuts - cuts.mean()
        return score[..., None] - cuts, p, traces, a, b, fused, score, cuts

    def forward(self, x, graph=None):
        return self.components(x, graph)[0]
