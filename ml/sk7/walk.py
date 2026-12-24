"""Attribute-only forward traces and counterfactual probes."""

import torch

from backend.app.schemas.profiles import StudentProfile
from backend.app.services.ranking.skills import features
from ml.sk5.walk import confirmed
from ml.sk6.walk import PAIRS
from ml.sk7.data import eligible
from ml.sk7.model import batch, panel


def reviewed(profile, data):
    """Convert already reviewed profile entries into frozen concept indices."""
    ids, excluded = features(profile, data["nodes"])
    if not ids:
        raise ValueError("No confirmed supported skills or interests")
    nodes = dict(zip(data["keys"], data["nodes"], strict=True))
    items = [
        item.model_dump()
        for item in profile.contexts
        if item.key.startswith(("DWA:", "Knowledge:"))
    ]
    c, roles = confirmed(items, data["keys"], nodes)
    return torch.tensor([list(ids)]), c, roles, excluded


def interactions(t, p):
    weights = t["w"][:, None] * p.mask / t["z"][:, :, None]
    agg = t["root"] + torch.einsum("bjr,jrd->bjd", weights, t["messages"])
    return dict(
        weights=weights,
        aggregate=agg,
        gcn=t["student"][:, None] * agg,
        gmf=t["student"][:, None] * t["factor"],
    )


def trace(m, d, p, code, x, c, roles=None):
    t = {}
    scores = m(x, c, p, t, roles)
    j = p.index[code]
    it = interactions(t, p)
    fused = torch.cat([it["gcn"][0, j], it["gmf"][0, j]])
    torch.testing.assert_close(fused @ m.head.flatten(), t["graph"][0, j] + t["mf"][0, j])
    raw = t["graph"] + t["mf"]
    obs = d["rows"][code]
    return dict(
        code=code,
        title=d["titles"][code],
        candidates=len(p.codes),
        query=[[d["keys"][i] for i in channel[0] if i >= 0] for channel in (x, c)],
        observations=[[r, d["keys"][i], d["nodes"][i]["name"], v, f, n] for r, i, v, f, n in obs],
        means=p.means[j].tolist(),
        messages=t["messages"][j].tolist(),
        fused=fused.tolist(),
        mean=raw.mean().item(),
        sd=raw.std(correction=0).item(),
        score=scores[0, j].item(),
        rank=int((scores[0].argsort(descending=True, stable=True) == j).nonzero().item() + 1),
        **{k: t[k][0].tolist() for k in ["student", "skill", "context"]},
        **{k: t[k][j].tolist() for k in ["root", "factor"]},
        **{k: t[k][0, j].item() for k in ["graph", "mf", "direct", "bonus", "neural"]},
        **{k: v[0, j].tolist() for k, v in it.items()},
    )


def probes(m, d, emb, train, strict, examples):
    outside = [
        j
        for j in d["parts"]["outside"]
        if d["rows"][j] and j not in strict.index and eligible(d["rows"][j])
    ]
    expanded = panel(d, emb, sorted(strict.codes + outside), train.codes)
    nodes = dict(zip(d["keys"], d["nodes"], strict=True))
    lookup = {n["name"]: k for k, n in nodes.items() if k.startswith("DWA:")}
    records = [trace(m, d, strict, q[0], *batch([q], strict)[:2]) for q in examples[:3]]
    pairs = []
    for field, names, a, b in PAIRS:
        prof = StudentProfile(
            skills=[dict(name=s, possession="has_skill") for s in names.split(", ")]
        )
        ids, excluded = features(prof, d["nodes"])
        x = torch.tensor([list(ids)])
        cases = []
        traces = []
        for label in [a, b]:
            key = lookup[label]
            c, r = confirmed(
                [dict(key=key, role="activity", confirmed=True, name=label)], d["keys"], nodes
            )
            t = {}
            s = m(x, c, expanded, t, r)
            traces.append(dict(**interactions(t, expanded), student=t["student"], skill=t["skill"]))
            small = m(x, c, strict, roles=r)
            ranking = []
            order = s[0].argsort(descending=True, stable=True).tolist()
            for j in order[:5]:
                code = expanded.codes[j]
                ranking.append(
                    dict(
                        code=code,
                        title=d["titles"][code],
                        score=s[0, j].item(),
                        matched=[
                            d["nodes"][i]["name"] for i in ids if expanded.evidence.visible[i, j]
                        ],
                        activity=next(
                            (row[3:] for row in d["rows"][code] if row[1] == c.item()), None
                        ),
                    )
                )
            cases.append(
                dict(
                    activity=label,
                    ranking=ranking,
                    external={code: order.index(expanded.index[code]) + 1 for code in outside},
                    original=[
                        strict.codes[j] for j in small[0].argsort(descending=True, stable=True)[:5]
                    ],
                )
            )
            if field == "Computing" and label == a:
                records.extend(trace(m, d, expanded, code, x, c, r) for code in outside)
        changes = {k: (v - traces[1][k]).abs().max().item() for k, v in traces[0].items()}
        pairs.append(
            dict(field=field, skills=names, excluded=excluded, cases=cases, changes=changes)
        )
    keys = {v[1] for rec in records for v in rec["observations"]}
    keys.update(u for rec in records for ch in rec["query"] for u in ch)
    return dict(
        records=records,
        pairs=pairs,
        head=m.head.tolist(),
        embeddings={u: m.concepts[d["keys"].index(u)].tolist() for u in sorted(keys)},
    )
