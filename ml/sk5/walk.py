"""Fictional probes. Exact, explicitly reviewed O*NET concepts only."""

import json

import torch

from backend.app.schemas.profiles import StudentProfile
from backend.app.services.context_graph import graph
from backend.app.services.context_rank import ROLES, strengths
from backend.app.services.ranking.skills import features
from ml.sk2.pretrain import development
from ml.sk3.report import top
from ml.sk5.prepare import DOC
from ml.sk5.train import checked


def confirmed(items, keys, nodes):
    found = {}
    for item in items:
        key = item["key"]
        role = item["role"]
        if (
            item.get("confirmed") is True
            and role in ROLES
            and key in keys
            and nodes[key]["name"] == item.get("name")
        ):
            found[(keys.index(key), int(ROLES[role] >= 2))] = None
    return tuple(torch.tensor([v]) for v in zip(*(sorted(found) or [(-1, 0)]), strict=True))


def pairs(model, d):
    keys = json.loads(checked("keys.json").read_bytes())
    nodes = graph()["nodes"]
    by_name = {nodes[k]["name"]: k for k in keys}
    lines = (DOC.parent / "sk4/protocol.md").read_text().splitlines()[-5:]
    lines[2] = (
        "3. Python, SQL, Mathematics — Develop scientific or mathematical models. / "
        "Analyze business or financial data."
    )
    lines.extend(
        [
            "6. Science, MATLAB — Create schematic drawings for electronics. / "
            "Inspect telecommunications equipment to identify problems.",
            "7. Programming, Mathematics — Program robotic equipment. / "
            "Design industrial processing systems.",
        ]
    )
    facts = {(j, i): [file, row] for j, r, i, file, row in development()[0]["train"]}
    examples = []
    for line in lines:
        names, labels = line[3:].split(" — ")
        prof = StudentProfile(
            skills=[dict(name=n, possession="has_skill") for n in names.split(", ")]
        )
        found, excluded = features(prof, d["nodes"])
        assert not excluded
        x = torch.tensor([list(found)])
        cases = []
        traces = []
        for label in labels.split(" / "):
            key = by_name[label]
            item = dict(key=key, name=label, confirmed=True, role="activity")
            c, r = confirmed([item], keys, nodes)
            t = {}
            scores = model(x, c, t, roles=r)
            traces.append(t)
            order = top(scores)[0].tolist()
            first = order[0]
            torch.testing.assert_close(t["graph"], t["gcn"] @ model.head[0])
            torch.testing.assert_close(t["mf"], t["gmf"] @ model.head[1])
            rows = []
            for j in order:
                code = d["codes"][j]
                rows.append(
                    dict(
                        code=code,
                        score=scores[0, j].item(),
                        activity=strengths()[key][code][1] if model.ctx[c.item(), j] > 0 else None,
                        skill_rows={
                            d["nodes"][i]["name"]: facts[j, i] for i in found if (j, i) in facts
                        },
                        public_hits=[
                            d["nodes"][i]["name"] for i in found if model.evidence.visible[i, j]
                        ],
                    )
                )
            case = {
                k: (
                    v[0] if k in ("student", "skill", "context", "pool", "gate") else v[0, first]
                ).tolist()
                for k, v in t.items()
            }
            case.update(
                input=item,
                ranking=rows,
                mean=(t["graph"] + t["mf"]).mean().item(),
                sd=(t["graph"] + t["mf"]).std(correction=0).item(),
                factor=model.factor[first].tolist(),
                root=model.roots[first].tolist(),
            )
            cases.append(case)
        diffs = {
            k: (traces[0][k] - traces[1][k]).abs().max().item()
            for k in ["skill", "context", "student", "weights", "gcn", "gmf"]
        }
        examples.append(
            dict(
                skills=[d["nodes"][i]["name"] for i in found],
                ids=list(found),
                cases=cases,
                maximum_change=diffs,
            )
        )
    return examples
