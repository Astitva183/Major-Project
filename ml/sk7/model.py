"""Dynamic typed attribute panels. C and shared never address an occupation table."""

import torch
from torch import nn
from torch.nn import functional as F

from ml.sk3.model import Evidence, standardize
from ml.sk6.model import evidence
from ml.sk7.data import eligible


def panel(data, emb, codes, training=(), fixed=False, seed=None):
    if not codes or len(set(codes)) != len(codes):
        raise ValueError("Empty or duplicate candidates")
    edges = []
    for j, code in enumerate(codes):
        rows = data["rows"].get(code, [])
        if len({row[1] for row in rows}) != len(rows) or any(
            not 0 <= r < 8 or not 0 <= i < len(data["nodes"]) or not 0 <= v <= 1
            for r, i, v, *_ in rows
        ):
            raise ValueError("Duplicate or invalid attributes")
        if not eligible(rows):
            raise ValueError("Insufficient supported observations")
        edges.extend((j, r, i, v) for r, i, v, *_ in rows)
    p = Panel()
    p.codes = list(codes)
    p.index = {c: i for i, c in enumerate(codes)}
    j, r, i, v = torch.tensor(edges).T
    j, r, i = j.long(), r.long(), i.long()
    n = len(codes)
    e = emb["concepts"]
    ix = j * 8 + r
    count = ix.bincount(minlength=n * 8)
    p.means = (torch.zeros(n * 8, 32).index_add_(0, ix, e[i]) / count[:, None].clamp_min(1)).view(
        n, 8, 32
    )
    p.mask = (count > 0).view(n, 8)
    p.ctx = torch.zeros(len(e), n)
    context = r >= 6
    p.ctx[i[context], j[context]] = v[context]
    link = ~context
    kind = torch.tensor(
        [{"Skill": 0, "Software": 1}.get(node["kind"], 2) for node in data["nodes"]]
    )
    p.evidence = Evidence(n, kind, torch.stack([j[link], i[link]]), v[link])
    if fixed:
        ids = {c: k for k, c in enumerate(data["parts"]["seen"] + data["parts"]["visible"])}
        if not set(codes) <= ids.keys():
            raise ValueError("Fixed roots unavailable")
        p.roots = emb["roots"][[ids[c] for c in codes]]
    matches = [(p.index[c], t) for t, c in enumerate(training) if c in p.index]
    p.matches = torch.tensor(matches, dtype=torch.long).reshape(-1, 2).T
    if seed is not None:
        gen = torch.Generator().manual_seed(seed)
        p.perm = torch.randperm(n, generator=gen)
        p.random = F.normalize(torch.randn(p.means.shape, generator=gen), dim=-1)
    return p


class Panel:
    """Inference cache built from attributes. No trainable parameters."""


def batch(rows, p):
    x = nn.utils.rnn.pad_sequence(
        [torch.tensor(q[1]) for q in rows], batch_first=True, padding_value=-1
    )
    return x, torch.tensor([q[2:] for q in rows]), torch.tensor([p.index[q[0]] for q in rows])


class Joint(nn.Module):
    def __init__(self, name, emb, train=None):
        super().__init__()
        self.name = name
        self.register_buffer("concepts", emb["concepts"], persistent=False)
        self.pool = nn.Linear(32, 1, bias=False)
        self.skill = nn.Linear(32, 32, bias=False)
        self.context = nn.Linear(32, 32, bias=False)
        self.role = nn.Parameter(torch.randn(2, 32) * 0.1)
        self.query = nn.Linear(32, 32, bias=False)
        self.relation = nn.Parameter(emb["relation"].clone())
        self.message = nn.Linear(32, 32, bias=False)
        self.head = nn.Parameter(torch.randn(2, 32) * 0.1)
        self.factor = nn.Linear(256, 32, bias=False)
        self.root = nn.Linear(256, 32, bias=False)
        if name == "shared":
            self.common = nn.Sequential(nn.Linear(256, 32, bias=False), nn.Tanh())
            self.factor = nn.Linear(32, 32, bias=False)
            self.root = nn.Linear(32, 32, bias=False)
        if name in ("A", "B", "gmf"):
            del self.root
        if name in ("A", "gcn", "GCN"):
            del self.factor
        if name == "A":
            self.table = nn.Parameter(train.roots.clone())
        if name == "D":
            self.residual = nn.Parameter(torch.zeros(len(train.codes), 32))
        if name == "gmf":
            for param in [self.relation, self.message.weight, self.query.weight]:
                param.requires_grad_(False)
        if name == "free":
            self.concepts = F.normalize(torch.randn_like(self.concepts))
            self.relation = nn.Parameter(F.normalize(torch.randn_like(self.relation)))

    def encode(self, x, c, roles):
        s = self.concepts[x.clamp_min(0)]
        a = self.pool(s).squeeze(-1).masked_fill(x < 0, -1e9).softmax(1) * (x >= 0)
        skill = self.skill((a[:, :, None] * s).sum(1))
        valid = c >= 0
        values = self.concepts[c.clamp_min(0)] * (1 + self.role[roles])
        ctx = self.context((values * valid[:, :, None]).sum(1) / valid.sum(1, True).clamp_min(1))
        return skill, ctx, torch.tanh(skill + ctx)

    def forward(self, x, c, p, trace=None, roles=None, drop=None):
        if roles is None:
            roles = torch.arange(c.size(1)).expand_as(c)
        h, mask = p.means, p.mask
        if self.name == "shuffle":
            h, mask = h[p.perm], mask[p.perm]
        if self.name == "free":
            h, mask = p.random, torch.ones_like(mask)
        if drop in (5, 6, 7):
            mask = mask.clone()
            mask[:, drop] = False
            h = h * mask[:, :, None]
            if drop != 5:
                c = c.clone()
                c[:, drop - 6] = -1
        skill, context, u = self.encode(x, c, roles)
        flat = h.flatten(1)
        if self.name == "shared":
            flat = self.common(flat)
        root = (
            self.root(flat)
            if hasattr(self, "root")
            else getattr(p, "roots", torch.zeros_like(h[:, 0]))
        )
        if self.name in ("A", "B") and not hasattr(p, "roots"):
            raise ValueError("Missing fixed roots")
        q = self.factor(flat) if hasattr(self, "factor") else torch.zeros_like(root)
        if self.name in ("A", "D"):
            target, source = p.matches
            if self.name == "A":
                q = root.index_copy(0, target, self.table[source])
            else:
                q = q.index_add(0, target, self.residual[source])
        if drop == "root":
            root = torch.zeros_like(root)
        if drop == "factor":
            q = torch.zeros_like(q)
        w = (self.query(u) @ self.relation.T).softmax(1)
        z = (w @ mask.float().T).clamp_min(1e-12)
        msg = torch.tanh(self.message(h + self.relation[None])) * mask[:, :, None]
        v = u * self.head[0]
        g = v @ root.T + torch.einsum("brd,jrd->bj", w[:, :, None] * v[:, None], msg) / z
        m = (u * self.head[1]) @ q.T
        raw = m if self.name == "gmf" else g + m
        neural = 0.5 * standardize(raw)
        if self.name in ("gmf", "gcn"):
            return neural
        direct, bonus = evidence(p.evidence, p.ctx, x, c, roles)
        if trace is not None:
            trace.update(
                skill=skill,
                context=context,
                student=u,
                root=root,
                factor=q,
                graph=g,
                mf=m,
                w=w,
                z=z,
                messages=msg,
                neural=neural,
                direct=direct,
                bonus=bonus,
            )
        return neural + direct + bonus
