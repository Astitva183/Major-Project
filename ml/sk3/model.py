"""CC-SK3. Incremental evidence head on a frozen, jointly trained skill ranker."""

import torch
from torch import nn
from torch.nn import functional as F

from ml.skills.model import restore as backbone


def standardize(s):
    return (s - s.mean(1, keepdim=True)) / s.std(1, correction=0, keepdim=True).clamp_min(1e-6)


class Evidence(nn.Module):
    def __init__(self, jobs, kind, links, importance):
        super().__init__()
        # Store sparse observations on disk, expand once for the small local panel.
        self.register_buffer("kind", kind)
        self.register_buffer("links", links)
        self.register_buffer("importance", importance)
        visible = torch.zeros(len(kind), jobs, dtype=torch.bool)
        im = torch.zeros_like(visible, dtype=torch.float)
        j, i = links
        visible[i, j] = True
        im[i, j] = importance
        df = visible.sum(1)
        degree = visible.sum(0)
        for name, value in dict(
            visible=visible,
            im=im,
            idf=torch.log((jobs + 1) / (df + 1)) + 1,
            discount=(degree.float().median() / degree.clamp_min(1)).sqrt().clamp_max(1),
        ).items():
            self.register_buffer(name, value, persistent=False)

    def forward(self, x):
        valid = x >= 0
        ids = x.clamp_min(0)
        hits = self.visible[ids] & valid[:, :, None]
        count = valid.sum(1, keepdim=True).clamp_min(1)
        freq = self.idf[ids] * valid
        share = hits.sum(1) / count

        def by_type(t):
            return (hits & (self.kind[ids] == t)[:, :, None]).sum(1) / count

        return torch.stack(
            [
                share,
                (hits * freq[:, :, None]).sum(1) / freq.sum(1, keepdim=True).clamp_min(1),
                by_type(0),
                by_type(1),
                by_type(2),
                (self.im[ids] * valid[:, :, None]).sum(1) / count,
                share * self.discount,
            ],
            -1,
        )


class Head(nn.Module):
    def __init__(self, gated):
        super().__init__()
        self.raw = nn.Parameter(torch.zeros(7))
        self.gate = nn.Linear(32, 1) if gated else None

    def forward(self, s, p, e):
        bonus = (e * F.softplus(self.raw)).sum(-1)
        if self.gate is not None:
            bonus = bonus * self.gate(p).sigmoid()
        return standardize(s) + bonus


class Ranker(nn.Module):
    def __init__(self, neural, evidence, head):
        super().__init__()
        self.neural = neural
        self.evidence = evidence
        self.head = head

    def forward(self, x, trace=None):
        t = {} if trace is None else trace
        s = self.neural(x, t)
        e = self.evidence(x)
        result = self.head(s, t["student"], e)
        if trace is not None:
            t.update(neural=s, evidence=e, bonus=result - standardize(s))
        return result


def restore(state):
    def parts(name):
        return {k.removeprefix(name + "."): v for k, v in state.items() if k.startswith(name + ".")}

    model = backbone(parts("neural"))
    ranker = Ranker(
        model, Evidence(len(model.means), **parts("evidence")), Head("head.gate.weight" in state)
    )
    ranker.load_state_dict(state)
    return ranker.eval()
