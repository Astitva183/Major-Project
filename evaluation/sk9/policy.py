"""Prospective offline policies. No fitting and no application registration."""

import numpy as np
import torch

from backend.app.services.context_graph import graph, unique
from backend.app.services.context_rank import adjustment, strengths
from ml.sk3.model import standardize


def relationships(codes):
    ids = {c: i for i, c in enumerate(codes)}
    families = np.array([c[:2] for c in codes])
    sim = 0.5 * (families[:, None] == families)
    z = graph()
    for i, c in enumerate(codes):
        for r, n in unique(z, c):
            if n["kind"] == "Occupation":
                j = ids.get(r["key"].split(":")[1])
                if j is not None:
                    sim[i, j] = sim[j, i] = 1
    return families, sim


def rank(scores, support, similarity=None, omit=None, mandatory=False):
    """Keep the raw leader's support class at each greedy step."""
    eligible = support.copy() if mandatory else np.ones(len(scores), bool)
    if omit is not None:
        eligible[omit] = False
    order = np.argsort(-scores, kind="stable")
    order = order[eligible[order]]
    picked = []
    penalty = np.zeros(len(scores))
    charged = np.zeros(len(scores))
    if similarity is not None:
        for _ in range(min(10, len(order))):
            remaining = order[eligible[order]]
            same = remaining[support[remaining] == support[remaining[0]]]
            j = same[np.argmax(scores[same] - penalty[same])]
            picked.append(j)
            charged[j] = penalty[j]
            eligible[j] = False
            penalty = np.maximum(penalty, 0.35 * similarity[j])
    return np.concatenate((np.asarray(picked, dtype=int), order[eligible[order]])), charged


def channels(choices, codes):
    prep = []
    direction = []
    for role, key in sorted(set(choices)):
        col = strengths()[key]
        v = torch.tensor([col.get(c, (0.0,))[0] for c in codes])
        (prep if role in ("field", "subject", "knowledge") else direction).append(v)
    zero = torch.zeros(len(codes))

    def mean(items):
        return torch.stack(items).mean(0) if items else zero

    weighted = [v * (1 - 0.5 * (v > 0).float().mean()) for v in direction]
    return mean(prep), mean(direction), mean(weighted)


@torch.no_grad()
def compare(model, codes, ids, choices):
    if not ids or len(set(ids)) != len(ids) or min(ids) < 0:
        raise ValueError("Need distinct confirmed preparation")
    if (model.evidence.kind[ids] > 1).any():
        raise ValueError("Only skills and tools enter the preparation encoder")
    x = torch.tensor([ids])
    t = {}
    base = model(x, t)[0]
    z = standardize(t["neural"])[0]
    ev = model.evidence
    e = t["bonus"][0]
    hits = ev.visible[ids].float()
    share = hits.mean(0)
    w = ev.idf[ids].sqrt()
    w = w / w.sum()
    im = ev.im[ids]
    rated = 8 * (w @ (hits * torch.where(im > 0, im, 1.0)))
    shrunk = rated * (len(ids) / (len(ids) + 2))
    ctx = 8 * adjustment(choices, codes)
    k, a, b = channels(choices, codes)
    calibrated = 8 * e / torch.nn.functional.softplus(model.head.raw).sum()
    arms = dict(
        direct=share,
        evidence=e,
        joint=t["neural"][0],
        SK3=base,
        SK4=base + ctx,
        direct_context=8 * share + ctx,
        evidence_context=e + ctx,
        monotone=z + calibrated + ctx,
        collapse=z + 8 * share + ctx,
        specific=z + 8 * (w @ hits) + ctx,
        rated=z + rated + ctx,
        shrink=z + shrunk + ctx,
        roles=z + shrunk + 2 * k + 8 * a,
        frequency=z + shrunk + 2 * k + 8 * b,
    )
    arms["MMR"] = arms["frequency"]
    if len(
        [key for role, key in choices if role == "activity" and key.startswith("DWA:")]
    ) == 1 and all(role in ("knowledge", "activity") for role, key in choices):
        arms["required"] = arms["frequency"]
    t.update(z=z, shrunk=shrunk, prep=2 * k, intent=8 * b, old=ctx, support=(a > 0).numpy())
    return {name: v.numpy() for name, v in arms.items()}, t


def feedback(count, has_direction, excluded):
    messages = []
    if count <= 2:
        messages.append(
            "Limited preparation evidence. Confirm another skill or a tool used in a project."
        )
    if not has_direction:
        messages.append(
            "Direction unspecified. Choose a preferred work activity to narrow exploration."
        )
    if excluded:
        messages.append("Review excluded or conflicting entries before adding them.")
    return messages
