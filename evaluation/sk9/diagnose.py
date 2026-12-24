"""Reviewed fictional examples. Never load submitted profiles."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import torch
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.services.context_graph import GEN, graph, unique
from backend.app.services.ranking.graph import _graph_index
from backend.app.services.ranking.skills import bundle, features, overlaps
from evaluation.discipline_audit import CASES, independent, profile

from .policy import compare, feedback, rank, relationships
from .study import OUT, write

EXTRA = [
    ("Computer Science", "Programming|Systems Analysis", None),
    ("Software Engineering", "Git|PostgreSQL", "Develop software or computer applications."),
    (
        "AI and Data Science",
        "Python|Mathematics|Writing",
        "Analyze data to identify trends or relationships among variables.",
    ),
    (
        "Cybersecurity",
        "Wireshark|Troubleshooting",
        "Implement security measures for computer or information systems.",
    ),
    ("Electronics", "Repairing|Equipment Maintenance", "Computers and Electronics"),
    (
        "Electrical Engineering",
        "Troubleshooting|Technology Design",
        "Design electrical equipment or systems.",
    ),
    (
        "Mechanical Engineering",
        "AutoCAD|Equipment Selection",
        "Analyze design or requirements information for mechanical equipment or systems.",
    ),
    ("Civil Engineering", "AutoCAD|Critical Thinking", "Design structures or facilities."),
    ("Commerce and Finance", "Excel|Writing", "Analyze business or financial data."),
    ("Healthcare", "Service Orientation|Social Perceptiveness", "Medicine and Dentistry"),
    (
        "Agriculture",
        "Operations Monitoring|Quality Control Analysis",
        "Evaluate quality of plants or crops.",
    ),
    ("Arts and Design", "Writing|Photoshop", "Create images or other visual displays."),
    ("Humanities", "Reading Comprehension|Critical Thinking", "Conduct historical research."),
    (
        "Competing directions",
        "QuickBooks|Management of Financial Resources",
        "Design software applications.",
    ),
    (
        "Alias conflict",
        "SQL|!Structured query language SQL|Writing",
        "Design structures or facilities.",
    ),
    ("Project tool and academic subject", "Python|SQL", "Biology"),
]


def reference(model, ids, codes, choices, panel):
    """Compute a separate double precision score directly from the sparse edges."""
    e = model.evidence
    jobs, concepts = e.links.numpy()
    weights = []
    matches = []
    for i in ids:
        mask = concepts == i
        values = e.importance.numpy()[mask]
        v = np.zeros(len(codes))
        v[jobs[mask]] = np.where(values > 0, values, 1.0)
        matches.append(v)
        weights.append(np.sqrt(1 + np.log((1 + len(codes)) / (1 + mask.sum()))))
    total = panel["standardized"].numpy() + 8 * len(ids) / (len(ids) + 2) * np.average(
        matches, axis=0, weights=weights
    )
    z = graph()
    for role, key in choices:
        col = np.zeros(len(codes))
        for j, c in enumerate(codes):
            for row, node in unique(z, c):
                if row["key"] == key:
                    col[j] = 1 if node["kind"] == "DWA" else (row["value"] - 1) / 4
        total += col * (2 if role == "field" else 8 * (1 - 0.5 * (col > 0).mean()))
    return total


def observe(client, index, d, found, p, j):
    code = d["codes"][j]
    obs = [
        [r.node_name, r.source_file, r.source_row, r.value]
        for r in overlaps(code, index, d["nodes"], found)
    ]
    for row, node in unique(graph(), code):
        if any(row["key"] == c.key for c in p.contexts):
            obs.append([node["name"], row["source_file"], row["source_row"], row.get("value")])
    guide = client.get(f"/careers/{code}/context").raise_for_status().json()
    return dict(
        observations=obs,
        zone=guide["zone"],
        education=max(
            (v for v in guide["observations"] if v["kind"] == "Education" and v["value"] > 0),
            key=lambda v: v["value"],
            default=None,
        ),
    )


@torch.no_grad()
def audit(client):
    torch.set_num_threads(1)
    model, d, digest = bundle(GEN)
    codes = d["codes"]
    _, sim = relationships(codes)
    catalogue = client.app.state.catalogue
    titles = {s.occupation_id: s.title for s in catalogue.snapshot().summaries}
    index = _graph_index(catalogue, GEN)
    old = json.loads((OUT.parent / "discipline_audit.json").read_bytes())["profiles"]
    records = []
    matrices = []
    maximum = 0
    students = []
    attention = []
    for pos, (field, terms, label) in enumerate(CASES + EXTRA):
        p = profile(terms, label)
        found, excluded = features(p, d["nodes"])
        ids = list(found)
        choices = [(c.role, c.key) for c in p.contexts]
        arms, t = compare(model, codes, ids, choices)
        common, panel = independent(model, ids)
        if pos < len(old):
            assert old[pos]["inputs"] == p.model_dump(mode="json", exclude_defaults=True)
            matrices.append(panel["features"])
        students.append(t["student"][0])
        attention.append(t["weights"][0])
        ref = reference(model, ids, codes, choices, panel)
        maximum = max(maximum, float(abs(ref - arms["MMR"]).max()))
        assert maximum < 1e-5
        out = dict(
            field=field,
            inputs=p.model_dump(mode="json", exclude_defaults=True),
            mapping=[[i, d["nodes"][i]["name"]] for i in ids],
            excluded=excluded,
            feedback=feedback(len(ids), any(r == "activity" for r, k in choices), excluded),
            gate=common["gate"].item(),
            supported=int(t["support"].sum()),
        )
        for method in ("SK4", "MMR"):
            candidate = method == "MMR"
            order, penalty = rank(arms[method], t["support"], sim if candidate else None)
            if not candidate and pos < len(old):
                assert [codes[i] for i in order[:10]] == [x["code"] for x in old[pos]["top"]]
            out[method] = []
            out[method + "_first_support"] = next(
                (i for i, j in enumerate(order, 1) if t["support"][j]), None
            )
            for j in order[:5]:
                ev = t["shrunk"][j] if candidate else t["bonus"][0, j]
                row = dict(
                    code=codes[j],
                    title=titles[codes[j]],
                    gcn=float(t["graph_score"][0, j]),
                    gmf=float(t["gmf_score"][0, j]),
                    z=float(t["z"][j]),
                    evidence=float(ev),
                    context=float(t["intent"][j] + t["prep"][j] if candidate else t["old"][j]),
                    direction_match=bool(t["support"][j]),
                    penalty=float(penalty[j]),
                    score=float(arms[method][j] - penalty[j]),
                    **observe(client, index, d, found, p, j),
                )
                assert (
                    abs(row["z"] + row["evidence"] + row["context"] - row["penalty"] - row["score"])
                    < 1e-5
                )
                out[method].append(row)
        records.append(out)
    assert not torch.equal(students[0], students[1]) and not torch.equal(attention[0], attention[1])
    features_all = torch.cat(matrices)
    # Interest type coverage is a vocabulary check, never an inferred intent signal.
    interests = {
        node["name"]: int(model.evidence.visible[i].sum())
        for i, node in enumerate(d["nodes"])
        if node["kind"] == "Interest"
    }
    probes = {}
    for role in ("knowledge", "career"):
        p = profile("Python|SQL", "Biology")
        ids = list(features(p, d["nodes"])[0])
        arms, t = compare(model, codes, ids, [(role, p.contexts[0].key)])
        for method in ("SK4", "MMR"):
            order, _ = rank(arms[method], t["support"], sim if method == "MMR" else None)
            probes[role + "_" + method] = [titles[codes[i]] for i in order[:5]]
    return dict(
        role_probe=probes,
        checkpoint=digest,
        max_error=maximum,
        correlation=[
            [v if np.isfinite(v) else None for v in row]
            for row in torch.corrcoef(features_all.T).tolist()
        ],
        coefficients=common["coefficients"].tolist(),
        interest_coverage=interests,
        cases=records,
    )


if __name__ == "__main__":
    with TemporaryDirectory() as td:
        with TestClient(
            create_app(Settings(_env_file=None, profile_db_path=Path(td) / "empty.sqlite3"))
        ) as client:
            write("diagnostics", audit(client))
