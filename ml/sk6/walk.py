"""Read-only arithmetic traces. Out-of-panel generation never uses a job root."""

import json
from collections import defaultdict

import torch

from backend.app.schemas.profiles import StudentProfile
from backend.app.services.context_rank import graph, strengths
from backend.app.services.ranking.skills import features
from ml.sk2.pretrain import development
from ml.sk3.data import CatalogueRepository, get_settings, graph_from_snapshot
from ml.sk3.report import top
from ml.sk5.model import batch
from ml.sk5.prepare import D, J
from ml.sk5.train import checked
from ml.sk5.walk import confirmed
from ml.skills.data import REL
from ml.skills.study import ranks

PAIRS = [
    (
        "Computing",
        "Python, Programming, Linux",
        "Design software applications.",
        "Implement security measures for computer or information systems.",
    ),
    (
        "Engineering",
        "Programming, Mathematics, MATLAB",
        "Design electrical equipment or systems.",
        "Program robotic equipment.",
    ),
    (
        "Commerce",
        "Python, SQL, Mathematics",
        "Analyze business or financial data.",
        "Analyze budgetary or accounting data.",
    ),
    (
        "Healthcare",
        "Programming, Python, SQL",
        "Design healthcare-related software applications.",
        "Collect medical information from patients, family members, or other "
        "medical professionals.",
    ),
    (
        "Creative",
        "Mathematics, Programming",
        "Create images or other visual displays.",
        "Draw detailed or technical illustrations.",
    ),
]


def generate(model, attributes):
    # attributes contain only relation and concept IDs in the fixed vocabulary.
    r, t = torch.tensor(sorted(set(attributes))).T
    assert ((r >= 0) & (r < 8)).all() and ((t >= 0) & (t < len(model.concepts))).all()
    h = (
        torch.zeros(8, 32).index_add_(0, r, model.concepts[t])
        / r.bincount(minlength=8).clamp_min(1)[:, None]
    )
    return h, model.generator(h.flatten())


def unseen(m, d, keys):
    g = graph_from_snapshot(CatalogueRepository(get_settings().catalogue_path).snapshot())
    titles = {n["occupation_id"]: n["title"] for n in g.nodes if n.get("occupation_id")}
    outside = {
        n["uid"]: n["occupation_id"]
        for n in g.nodes
        if n.get("occupation_id") and n["occupation_id"] not in d["codes"]
    }
    concepts = {n["uid"]: i for i, n in enumerate(d["nodes"])}
    attrs = defaultdict(dict)
    for e in g.relationships:
        if e["source_uid"] in outside and e["target_uid"] in concepts:
            p = e["properties"]
            attrs[outside[e["source_uid"]]][REL.index(e["type"]), concepts[e["target_uid"]]] = [
                p["source_file"],
                p["source_row"],
            ]
    for i, key in enumerate(keys):
        for code, (v, r) in strengths()[key].items():
            if code not in d["codes"] and v > 0:
                attrs[code][6 + int(key.startswith("DWA:")), D + i] = [
                    r["source_file"],
                    r["source_row"],
                ]
    out = {}
    for code, a in sorted(attrs.items()):
        h, q = generate(m, a)
        out[code] = dict(
            title=titles[code],
            edges=[[r, t, *row] for (r, t), row in sorted(a.items())],
            factor=q.tolist(),
            norm=q.norm().item(),
        )
    return titles, out


def interactions(m, t):
    weights = t["w"][:, None] * m.present / t["z"][:, :, None]
    agg = m.roots + torch.einsum("bjr,jrd->bjd", weights, t["messages"])
    gcn = t["student"][:, None] * agg
    gmf = t["student"][:, None] * t["factors"]
    torch.testing.assert_close(gcn @ m.head[0], t["graph"])
    torch.testing.assert_close(gmf @ m.head[1], t["mf"])
    return dict(weights=weights, gcn=gcn, gmf=gmf, aggregate=agg)


def walkthrough(m, d, g, first):
    keys = json.loads(checked("keys.json").read_bytes())
    titles, out = unseen(m, d, keys)
    x, c, y = batch([first])
    j = y.item()
    assert j not in m.jobs
    t = {}
    s = m(x, c, t)
    it = interactions(m, t)
    attrs = [(r, i - J) for job, r, i in g["edges"].tolist() if job == j]
    h, q = generate(m, attrs)
    torch.testing.assert_close(h, m.means[j])
    torch.testing.assert_close(q, t["factors"][j])
    facts = {(job, i): [file, row] for job, _, i, file, row in development()[0]["train"]}

    def fact(r, i):
        if r < 6:
            return [d["nodes"][i]["name"], facts[j, i]]
        key = keys[i - D]
        return [key, strengths()[key][d["codes"][j]][1]]

    raw = t["graph"] + t["mf"]
    case = dict(
        code=d["codes"][j],
        title=titles[d["codes"][j]],
        query=first,
        skills=[d["nodes"][i]["name"] for i in first[1]],
        contexts=[graph()["nodes"][keys[i]]["name"] for i in first[2:]],
        observations=[[r, i, *fact(r, i)] for r, i in sorted(attrs)],
        means=h.tolist(),
        factor=q.tolist(),
        head=m.head.tolist(),
        fused=torch.cat([it["gcn"][0, j], it["gmf"][0, j]]).tolist(),
        mean=raw.mean().item(),
        sd=raw.std(correction=0).item(),
        score=s[0, j].item(),
        rank=ranks(s, y).item(),
        **{k: t[k][0].tolist() for k in ["student", "skill", "context"]},
        **{k: t[k][0, j].item() for k in ["graph", "mf", "direct", "bonus", "neural"]},
        **{k: v[0, j].tolist() for k, v in it.items()},
    )
    lookup = {graph()["nodes"][key]["name"]: key for key in keys}
    pairs = []
    for field, names, a, b in PAIRS:
        profile = StudentProfile(
            skills=[dict(name=n, possession="has_skill") for n in names.split(", ")]
        )
        found, excluded = features(profile, d["nodes"])
        assert not excluded
        traces = []
        cases = []
        for label in [a, b]:
            key = lookup[label]
            c, r = confirmed(
                [dict(key=key, role="activity", confirmed=True, name=label)], keys, graph()["nodes"]
            )
            t = {}
            scores = m(torch.tensor([list(found)]), c, t, roles=r)
            tr = interactions(m, t)
            traces.append(dict(**tr, student=t["student"], skill=t["skill"]))
            ranked = []
            for i in top(scores)[0].tolist():
                code = d["codes"][i]
                ranked.append(
                    dict(
                        code=code,
                        title=titles[code],
                        score=scores[0, i].item(),
                        hits=[d["nodes"][f]["name"] for f in found if m.evidence.visible[f, i]],
                        source=strengths()[key][code][1] if m.ctx[c.item(), i] > 0 else None,
                    )
                )
            cases.append(dict(label=label, key=key, ranking=ranked))
        diffs = {k: (v - traces[1][k]).abs().max().item() for k, v in traces[0].items()}
        pairs.append(dict(field=field, skills=names, changes=diffs, cases=cases))
    return dict(unseen=out, example=case, pairs=pairs)
