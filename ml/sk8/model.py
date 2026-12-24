"""Sampled graded objective over an explicit support mask."""

import torch
from torch import nn
from torch.nn import functional as F

from ml.sk6.model import evidence
from ml.sk7.model import Joint


def standard(s, mask):
    if mask is None:
        mask = torch.ones_like(s, dtype=torch.bool)
    count = mask.sum(1, True).clamp_min(1)
    centered = s - (s * mask).sum(1, True) / count
    return centered / ((centered.square() * mask).sum(1, True) / count).clamp_min(1e-12).sqrt()


def proxy(x, c, p):
    parts = p.evidence(x)
    prep = (parts[:, :, 0] + parts[:, :, 1] + parts[:, :, 5] + parts[:, :, 3]) / 3
    ctx = p.ctx[c.clamp_min(0)] * (c >= 0)[:, :, None]
    role = x.new_tensor([1, 2])
    alignment = (ctx * role[None, :, None]).sum(1) / ((c >= 0) * role).sum(1, True).clamp_min(1)
    score = torch.where((c >= 0).any(1, True), 0.6 * prep + 0.4 * alignment, prep)
    grade = (score[:, :, None] >= score.new_tensor([0.35, 0.55, 0.75])).sum(2)
    low = (score <= 0.15) & (parts[:, :, 3] == 0) & (ctx[:, 0] < 0.625) & (ctx[:, 1] == 0)
    return grade, low, score


def objective(scores, grades, neg, method):
    pos = grades > 0
    mask = pos | neg
    gains = 2.0**grades - 1
    logp = F.log_softmax(scores.masked_fill(~mask, -1e9), 1)
    listwise = -(logp * gains).sum(1) / gains.sum(1).clamp_min(1)
    if method == "list":
        return listwise.mean()
    if method == "contrast":
        return (-(logp * pos).sum(1) / pos.sum(1).clamp_min(1)).mean()
    n = neg.sum(1)
    assert n.max() <= 16 and n.min() > 0 and pos.any(1).all()
    ids = neg.float().topk(min(16, neg.shape[1]), 1).indices
    negative = scores.gather(1, ids)
    b, j = pos.nonzero(as_tuple=True)
    diff = negative[b] - scores[b, j, None]
    loss = (F.softplus(diff) * neg.gather(1, ids)[b]).sum(1) / n[b]
    pair = (loss * gains[b, j] / gains.sum(1)[b]).sum() / len(grades)
    return pair if method == "pair" else (listwise.mean() + pair) / 2


class Graded(Joint):
    def __init__(self, name, emb):
        super().__init__(name if name in ("free", "shuffle", "GCN", "gcn", "gmf") else "C", emb)
        self.variant = name
        if name not in ("original", "gcn", "gmf"):
            self.raw_gate = nn.Parameter(torch.tensor(0.0))

    def forward(self, x, c, p, mask=None, trace=None, roles=None):
        if roles is None:
            roles = torch.arange(c.shape[1]).expand_as(c)
        skill, ctx, u = self.encode(x, c, roles)
        h, present = p.means, p.mask
        if self.name == "shuffle":
            h, present = h[p.perm], present[p.perm]
        if self.name == "free":
            h, present = p.random, torch.ones_like(p.mask)
        flat = h.flatten(1)
        root = self.root(flat) if hasattr(self, "root") else torch.zeros_like(h[:, 0])
        q = self.factor(flat) if hasattr(self, "factor") else torch.zeros_like(root)
        w = (self.query(u) @ self.relation.T).softmax(1)
        z = (w @ present.float().T).clamp_min(1e-12)
        msg = torch.tanh(self.message(h + self.relation[None])) * present[:, :, None]
        if self.variant == "original":
            student = u
        else:
            student = F.normalize(u)
            root = F.normalize(root)
            q = F.normalize(q)
            msg = F.normalize(msg, dim=-1)
        v = student * self.head[0]
        g = v @ root.T + torch.einsum("brd,jrd->bj", w[:, :, None] * v[:, None], msg) / z
        m = (student * self.head[1]) @ q.T
        if self.variant == "gmf":
            g = torch.zeros_like(m)
        neural = standard(g + m, mask)
        if self.variant in ("gmf", "gcn"):
            return neural
        direct, bonus = evidence(p.evidence, p.ctx, x, c, roles)
        if self.variant == "original":
            scale = 1.0
            neural = 0.5 * neural
        else:
            scale = 0.25 + 0.75 * self.raw_gate.sigmoid()
        if trace is not None:
            trace.update(
                skill=skill,
                context=ctx,
                student=u,
                unit=student,
                root=root,
                factor=q,
                graph=g,
                mf=m,
                neural=neural,
                direct=direct,
                bonus=bonus,
                w=w,
                z=z,
                messages=msg,
                scale=scale,
            )
        return neural + scale * (direct + bonus)
