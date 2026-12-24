"""CC-SK6. Shared factors use typed concept means, never occupation roots."""

import torch
from torch import nn
from torch.nn import functional as F

from ml.sk3.model import standardize
from ml.sk5.model import Joint
from ml.sk5.prepare import D, J
from ml.skills.model import Ranker, projection

COEFF = [6.0, 8.0, 7.0, 7.0, 7.0, 0.05, 11.0, 8.0]
GMF_ONLY = {"id", "generated"}


def evidence(ref, ctx, x, c, roles=None):
    if roles is None:
        roles = torch.arange(c.size(1)).expand_as(c)
    weight = (1 + roles) * (c >= 0)
    match = (ctx[c.clamp_min(0)] * weight[:, :, None]).sum(1) / weight.sum(1, True).clamp_min(1)
    parts = ref(x)
    return parts @ parts.new_tensor(COEFF[:-1]), 8 * match


def apply_residual(shared, jobs, table):
    return shared.index_add(0, jobs, table)


class Model(Joint):
    def __init__(self, name, emb, graph, reference):
        super().__init__("evidence", emb, graph, reference)
        self.name = name
        del self.factor, self.gate, self.raw
        self.register_buffer("jobs", graph["supervised"], persistent=False)
        if name == "shuffle":
            perm = torch.randperm(J)
            self.roots, self.means, self.present = (
                self.roots[perm],
                self.means[perm],
                self.present[perm],
            )
        if name == "free":
            self.roots = F.normalize(torch.randn_like(self.roots))
            self.means = F.normalize(torch.randn_like(self.means), dim=-1)
            self.present = torch.ones_like(self.present)
            self.concepts = F.normalize(torch.randn_like(self.concepts))
            self.relation = nn.Parameter(F.normalize(torch.randn_like(self.relation)))
        if name in ("A", "id"):
            self.table = nn.Parameter(self.roots[self.jobs].clone())
        elif name not in ("GCN", "graph", "matched"):
            self.generator = nn.Linear(256, 32, bias=False)
            if name == "C":
                self.residual = nn.Parameter(torch.zeros(len(self.jobs), 32))
        if name == "matched":
            edges = graph["edges"]
            self.base = Ranker(
                emb["e"], emb["r"][:6], *projection(emb["e"], edges[edges[:, 1] < 6], J)
            )
            self.table = nn.Parameter(self.roots[self.jobs].clone())
            del self.base.factor
            self.base.register_buffer("factor", self.roots, persistent=False)
            for n, p in self.named_parameters():
                if n != "table" and not n.startswith("base."):
                    p.requires_grad_(False)
        if name in GMF_ONLY:
            for p in [self.relation, self.message.weight, self.query.weight]:
                p.requires_grad_(False)

    def factors(self, means):
        if hasattr(self, "table"):
            return self.roots.index_copy(0, self.jobs, self.table)
        if not hasattr(self, "generator"):
            return torch.zeros_like(self.roots)
        q = self.generator(means.flatten(1))
        if self.name == "C":
            q = apply_residual(q, self.jobs, self.residual)
        return q

    def encode(self, x, c, roles):
        s = self.concepts[x.clamp_min(0)]
        att = self.skill_pool(s).squeeze(-1).masked_fill(x < 0, -1e9).softmax(1) * (x >= 0)
        skill = self.skill((att[:, :, None] * s).sum(1))
        values = self.concepts[D + c.clamp_min(0)] * (1 + self.role[roles])
        valid = c >= 0
        context = self.context(
            (values * valid[:, :, None]).sum(1) / valid.sum(1, True).clamp_min(1)
        )
        return skill, context, torch.tanh(skill + context)

    def forward(self, x, c, trace=None, roles=None, drop=None):
        if roles is None:
            roles = torch.arange(c.shape[1]).expand_as(c)
        means, mask = self.means, self.present
        if drop in (6, 7):
            mask = mask.clone()
            mask[:, drop] = False
            means = means * mask[:, :, None]
            c = c.clone()
            c[:, drop - 6] = -1
        ids = self.jobs if self.training else slice(None)
        q = self.factors(means)
        if self.name == "matched":
            logits = torch.func.functional_call(self.base, {"factor": q}, (x,))
        else:
            skill, context, p = self.encode(x, c, roles)
            w = (self.query(p) @ self.relation.T).softmax(1)
            z = (w @ mask.float().T).clamp_min(1e-12)
            messages = torch.tanh(self.message(means + self.relation[None])) * mask[:, :, None]
            v = p * self.head[0]
            g = (
                v @ self.roots.T
                + torch.einsum("brd,jrd->bj", w[:, :, None] * v[:, None], messages) / z
            )
            m = (p * self.head[1]) @ q.T
            logits = m if self.name in GMF_ONLY else g if self.name in ("GCN", "graph") else g + m
        neural = standardize(logits[:, ids]) * (0.5 if self.name == "half" else 1.0)
        if self.name in GMF_ONLY or self.name == "graph":
            return neural
        direct, bonus = evidence(self.evidence, self.ctx, x, c, roles)
        if trace is not None:
            assert not self.training and self.name != "matched"
            trace.update(
                skill=skill,
                context=context,
                student=p,
                w=w,
                z=z,
                messages=messages,
                factors=q,
                graph=g,
                mf=m,
                neural=neural,
                direct=direct,
                bonus=bonus,
            )
        return neural + (direct + bonus)[:, ids]
