"""CC-SK1 inference algebra. No target metadata in the set encoder."""

import torch
from torch import nn


class Ranker(nn.Module):
    def __init__(self, entity, relation, means, present, arm="joint"):
        super().__init__()
        self.arm = arm
        self.register_buffer("entity", entity)
        self.register_buffer("means", means)
        self.register_buffer("present", present)
        self.gate = nn.Linear(32, 1, bias=False)
        self.project = nn.Linear(32, 32)
        self.relation = nn.Parameter(relation.clone())
        self.reverse = nn.Linear(32, 32)
        self.forward_map = nn.Linear(32, 32)
        self.factor = nn.Parameter(torch.randn(len(means), 32) * 0.1)
        self.head = nn.Linear(64, 1, bias=False)

    def forward(self, x, trace=None):
        jobs = len(self.means)
        e = self.entity[jobs + x.clamp_min(0)]
        a = self.gate(e).squeeze(-1).masked_fill(x < 0, -torch.inf).softmax(1)
        p = torch.tanh(self.project((e * a[:, :, None]).sum(1)))
        # Linearity allows averaging reverse messages before applying W.
        base, back = self.means.chunk(2, -1)
        h = self.forward_map(torch.tanh(base + self.reverse(back))) * self.present[:, :, None]
        w = (p @ self.relation.T).softmax(1)
        z = w @ self.present.T
        root = self.entity[:jobs]
        # Equivalent to materializing B x J x D interactions, without that allocation.
        g, m = self.head.weight.chunk(2, 1)
        graph = (p * g) @ root.T + torch.einsum(
            "brd,jrd->bj", w[:, :, None] * (p * g)[:, None], h
        ) / z
        gmf = (p * m) @ self.factor.T
        if trace is not None:
            weights = w[:, None] * self.present[None] / z[:, :, None]
            agg = root + torch.einsum("bjr,jrd->bjd", weights, h)
            trace.update(
                pool=a,
                student=p,
                messages=h,
                weights=weights,
                aggregate=agg,
                gcn=p[:, None] * agg,
                gmf=p[:, None] * self.factor,
                graph_score=graph,
                gmf_score=gmf,
            )
        if self.arm == "gcn":
            return graph
        if self.arm == "gmf":
            return gmf
        return graph + gmf


def restore(state):
    model = Ranker(*(state[k] for k in ("entity", "relation", "means", "present")))
    model.load_state_dict(state)
    return model.eval()


def projection(entity, edges, j):
    head, r, t = edges.T

    def mean(x, i, n):
        return (
            torch.zeros(n, x.size(1)).index_add_(0, i, x)
            / torch.bincount(i, minlength=n).clamp_min(1)[:, None]
        )

    back = mean(entity[head], t, len(entity))
    ix = head * 6 + r
    means = mean(torch.cat([entity[t], back[t]], 1), ix, j * 6).view(j, 6, 64)
    present = (torch.bincount(ix, minlength=j * 6) > 0).view(j, 6).float()
    return means, present


def triples(data):
    jobs = len(data["codes"])

    def rows(part):
        return torch.tensor([[j, r, jobs + i] for j, r, i, *_ in data[part]])

    edges = rows("train")
    mask = torch.zeros(jobs, jobs + len(data["nodes"]), dtype=torch.bool)
    for part in (edges, rows("reserved")):
        mask[part[:, 0], part[:, 2]] = True
    return edges, mask


def noise(edges, mask):
    out = edges.clone()
    pending = torch.arange(len(edges))
    for _ in range(5000):
        out[pending, 0] = torch.randint(len(mask), (len(pending),))
        pending = pending[mask[out[pending, 0], out[pending, 2]]]
        if not len(pending):
            return out
    raise ValueError("Unable to sample an unobserved job")
