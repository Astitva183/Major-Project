"""Research-only context-conditioned ranker. IDs index verified concepts, never people."""

import torch
from torch import nn
from torch.nn import functional as F

from ml.sk3.model import standardize
from ml.sk5.prepare import D, J


def pooled_graph(e, edges, relations):
    h, r, t = edges.T
    ix = h * relations + r
    sums = torch.zeros(J * relations, 32).index_add_(0, ix, e[t])
    counts = torch.bincount(ix, minlength=len(sums)).view(J, relations)
    return sums.view(J, relations, 32) / counts.clamp_min(1).unsqueeze(-1), counts > 0


def batch(rows):
    return (
        nn.utils.rnn.pad_sequence(
            [torch.tensor(x, dtype=torch.long) for _, x, *_ in rows],
            batch_first=True,
            padding_value=-1,
        ),
        torch.tensor([[k, a] for _, _, k, a in rows]),
        torch.tensor([j for j, *_ in rows]),
    )


class Joint(nn.Module):
    def __init__(self, arm, emb, graph, reference):
        super().__init__()
        self.arm = arm
        e, r = (emb["w"], emb["wr"]) if arm == "skip" else (emb["e"], emb["r"])
        edges = graph["edges"]
        if arm == "six":
            edges = edges[edges[:, 1] < 6]
        if arm == "free":
            e = F.normalize(torch.randn_like(e))
            r = F.normalize(torch.randn_like(r))
        means, present = pooled_graph(e, edges, len(r))
        roots = e[:J]
        if arm == "random":
            order = torch.randperm(J)
            roots, means, present = roots[order], means[order], present[order]
        if arm == "free":
            means = F.normalize(torch.randn_like(means), dim=-1)
            present = torch.ones_like(present)
        for name, value in dict(
            concepts=e[J:], roots=roots, means=means, present=present, ctx=graph["ctx"]
        ).items():
            self.register_buffer(name, value, persistent=False)
        self.skill_pool = nn.Linear(32, 1, bias=False)
        self.skill = nn.Linear(32, 32, bias=False)
        self.context = nn.Linear(32, 32, bias=False)
        self.role = nn.Parameter(torch.randn(2, 32) * 0.1)
        self.query = nn.Linear(32, 32, bias=False)
        self.relation = nn.Parameter(r.clone())
        self.message = nn.Linear(32, 32, bias=False)
        self.factor = nn.Parameter(roots.clone())
        self.head = nn.Parameter(torch.randn(2, 32) * 0.1)
        self.raw = nn.Parameter(torch.cat([reference.head.raw.detach(), torch.tensor([8.0])]))
        self.gate = nn.Linear(32, 1)
        self.evidence = reference.evidence

    def forward(self, x, c, trace=None, roles=None):
        # A -1 entry is padding. Empty skill channel is for masked research only.
        s = self.concepts[x.clamp_min(0)]
        att = self.skill_pool(s).squeeze(-1).masked_fill(x < 0, -1e9).softmax(1) * (x >= 0)
        skill = self.skill((att[:, :, None] * s).sum(1))
        if self.arm in ("six", "skills"):
            c = torch.full_like(c, -1)
        if self.arm in ("noK", "noA"):
            i = 6 if self.arm == "noK" else 7
            c = c.masked_fill(self.concepts.new_tensor([i == 6, i == 7], dtype=torch.bool), -1)
        if roles is None:
            roles = torch.arange(c.shape[1]).expand_as(c)
        valid = c >= 0
        values = self.concepts[D + c.clamp_min(0)]
        if self.arm != "plain":
            values = values * (1 + self.role[roles])
        context = self.context(
            (values * valid[:, :, None]).sum(1) / valid.sum(1, True).clamp_min(1)
        )
        p = torch.tanh(skill + context)
        mask = self.present.clone()
        if self.arm == "noK":
            mask[:, 6] = False
        if self.arm == "noA":
            mask[:, 7] = False
        logits = self.query(p) @ self.relation.T
        w = logits.softmax(1)
        z = (w @ mask.float().T).clamp_min(1e-12)
        messages = torch.tanh(self.message(self.means + self.relation[None])) * mask[:, :, None]
        v = p * self.head[0]
        g = v @ self.roots.T + torch.einsum("brd,jrd->bj", w[:, :, None] * v[:, None], messages) / z
        m = (p * self.head[1]) @ self.factor.T
        neural = standardize(g if self.arm == "gcn" else m if self.arm == "gmf" else g + m)
        if self.arm in ("gcn", "gmf", "joint", "six", "skills", "free", "random", "skip"):
            return neural
        parts = self.evidence(x)
        importance = (1 + roles) * valid
        alignment = (self.ctx[c.clamp_min(0)] * importance[:, :, None]).sum(1) / importance.sum(
            1, True
        ).clamp_min(1)
        coeff = F.softplus(self.raw)
        direct = parts @ coeff[:7]
        bonus = alignment * coeff[-1]
        gate = self.gate(p).sigmoid() if self.arm == "gated" else torch.ones_like(p[:, :1])
        evidence = (direct + bonus) * gate
        if trace is not None:
            weights = w[:, None] * mask / z[:, :, None]
            agg = self.roots + torch.einsum("bjr,jrd->bjd", weights, messages)
            gcn = p[:, None] * agg
            gmf = p[:, None] * self.factor
            trace.update(
                skill=skill,
                context=context,
                student=p,
                weights=weights,
                aggregate=agg,
                gcn=gcn,
                gmf=gmf,
                graph=g,
                mf=m,
                neural=neural,
                direct=direct,
                bonus=bonus,
                gate=gate,
                evidence=evidence,
                features=parts,
                pool=att,
            )
        return neural + evidence
