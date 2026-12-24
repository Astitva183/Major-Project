"""Fictional SK4 diagnostics. No participant data, study partitions or fitting."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.schemas.profiles import StudentProfile
from backend.app.services.context_graph import GEN, graph, unique
from backend.app.services.graph_service import RELATIONSHIPS
from backend.app.services.ranking.graph import _graph_index
from backend.app.services.ranking.inspection import decompose
from backend.app.services.ranking.skills import bundle, features, overlaps
from backend.app.services.software import key

# Field labels are narrative only. Never score the label itself.
CASES = [
    ("Computer Science", "Programming|Python|Git|SQL|Systems Analysis", None),
    (
        "Software Engineering",
        "Python|Django|Docker|Git|PostgreSQL|Programming",
        "Design software applications.",
    ),
    (
        "Artificial Intelligence",
        "Python|PyTorch|TensorFlow|Mathematics|Programming",
        "Computers and Electronics",
    ),
    (
        "Data Science",
        "SQL|Python|NumPy|pandas|Tableau|Mathematics",
        "Analyze data to identify trends or relationships among variables.",
    ),
    (
        "Cybersecurity",
        "Wireshark|Python|Troubleshooting|Systems Analysis",
        "Implement security measures for computer or information systems.",
    ),
    (
        "Electronics and Communication",
        "LabVIEW|National Instruments Multisim|Troubleshooting|MATLAB",
        "Telecommunications",
    ),
    (
        "Electrical Engineering",
        "Science|Mathematics|MATLAB|Troubleshooting",
        "Design electrical equipment or systems.",
    ),
    (
        "Mechanical Engineering",
        "AutoCAD|MATLAB|Science|Operations Analysis|Mechanical Design",
        "Mechanical",
    ),
    ("Civil Engineering", "AutoCAD|Revit|Mathematics|Science", "Design structures or facilities."),
    (
        "Commerce and Finance",
        "Excel|QuickBooks|Management of Financial Resources|Mathematics",
        "Analyze business or financial data.",
    ),
    (
        "Healthcare and Life Sciences",
        "Science|IBM SPSS Statistics|Active Listening|Reading Comprehension",
        "Biology",
    ),
    ("Agriculture", "Science|Esri ArcGIS|Excel", "Evaluate quality of plants or crops."),
    (
        "Arts and Design",
        "Photoshop|Adobe Illustrator|Adobe InDesign",
        "Create images or other visual displays.",
    ),
    ("Humanities", "Writing|Reading Comprehension|Speaking", "Conduct historical research."),
    ("Sparse", "Writing", None),
    ("Interdisciplinary", "Python|SQL|Science|Mathematics", "Medicine and Dentistry"),
    ("Conflicting", "SQL|!Structured query language SQL|Python|?Writing", None),
    ("Tool alone", "Wireshark", None),
    (
        "Tool with general skills",
        "Wireshark|Writing|Active Listening|Critical Thinking|Speaking",
        None,
    ),
    ("General skills", "Writing|Active Listening|Critical Thinking|Speaking", None),
]


def profile(terms, label):
    rows = []
    for term in terms.split("|"):
        rows.append(
            dict(
                name=term.lstrip("!?"),
                possession={"!": "does_not_have_skill", "?": "unknown"}.get(term[0], "has_skill"),
            )
        )
    contexts = []
    if label:
        ((uid, node),) = [
            (k, n)
            for k, n in graph()["nodes"].items()
            if n["name"] == label and n["kind"] in ("Knowledge", "DWA")
        ]
        contexts.append(
            dict(
                name=label,
                key=uid,
                role="activity" if node["kind"] == "DWA" else "field",
                confirmed=True,
            )
        )
    return StudentProfile(skills=rows, contexts=contexts)


def independent(model, ids):
    # Expand both interactions explicitly in float64, without calling module forwards.
    weights = {k: v.double() for k, v in model.state_dict().items()}

    def linear(x, name):
        return x @ weights[name + ".weight"].T + weights.get(name + ".bias", 0.0)

    entity = weights["neural.entity"]
    terms = entity[920 + torch.tensor(ids)]
    pool = linear(terms, "neural.gate").flatten().softmax(0)
    student = linear(pool @ terms, "neural.project").tanh()
    forward, reverse = weights["neural.means"].chunk(2, -1)
    messages = linear((forward + linear(reverse, "neural.reverse")).tanh(), "neural.forward_map")
    attention = (
        (weights["neural.relation"] @ student)
        .expand(920, -1)
        .masked_fill(~weights["neural.present"].bool(), -torch.inf)
        .softmax(1)
    )
    neighborhood = (messages * attention[:, :, None]).sum(1)
    root = entity[:920]
    g, m = weights["neural.head.weight"][0].chunk(2)
    gcn = ((root + neighborhood) * student) @ g
    gmf = (weights["neural.factor"] * student) @ m
    raw = gcn + gmf
    mean = raw.mean()
    std = ((raw - mean).square().mean()).sqrt()
    standardized = (raw - mean) / std.clamp_min(1e-6)
    jobs, concepts = weights["evidence.links"].long()
    degree = jobs.bincount(minlength=920).double()
    freq = concepts.bincount(minlength=len(entity) - 920)[ids]
    idf = (921 / (1 + freq.double())).log() + 1
    present = (concepts[:, None] == torch.tensor(ids)).double()
    hits = torch.zeros(920, len(ids), dtype=torch.double).index_add_(0, jobs, present)
    importance = torch.zeros(920, dtype=torch.double).index_add_(
        0, jobs, present.sum(1) * weights["evidence.importance"]
    )
    share = hits.mean(1)
    by_kind = [(hits * (weights["evidence.kind"][ids] == t)).mean(1) for t in range(3)]
    evidence_features = torch.stack(
        [
            share,
            hits @ idf / idf.sum(),
            *by_kind,
            importance / len(ids),
            share * (degree.median() / degree.clamp_min(1)).sqrt().clamp_max(1),
        ],
        1,
    )
    coefficients = weights["head.raw"].exp().log1p()
    gate = linear(student, "head.gate").sigmoid().squeeze()
    evidence = gate * (evidence_features @ coefficients)
    return dict(
        pool=pool, student=student, mean=mean, std=std, coefficients=coefficients, gate=gate
    ), dict(
        root=root,
        attention=attention,
        neighborhood=neighborhood,
        gcn=gcn,
        gmf=gmf,
        raw=raw,
        standardized=standardized,
        features=evidence_features,
        evidence=evidence,
    )


def context(code, choices):
    if not choices:
        return 0.0, []
    (choice,) = choices
    for row, node in unique(graph(), code):
        if row["key"] == choice.key:
            value = 8 if node["kind"] == "DWA" else 2 * (row["value"] - 1)
            return value, [[node["name"], row["source_file"], row["source_row"], row.get("value")]]
    return 0.0, []


@torch.no_grad()
def audit(client):
    torch.set_num_threads(1)
    model, d, checkpoint = bundle(GEN)
    catalogue = client.app.state.catalogue
    snap = catalogue.snapshot()
    lookup = {s.occupation_id: s.title for s in snap.summaries}
    index = _graph_index(catalogue, GEN)
    codes = d["codes"]
    degree = model.evidence.visible.sum(0).double()
    exposure = torch.zeros(920, dtype=torch.double)
    report = dict(checkpoint=checkpoint, profiles=[])
    errors = {}
    for field, terms, label in CASES:
        p = profile(terms, label)

        def post(suffix="", p=p):
            return (
                client.post("/recommendations/skills" + suffix, json=p.model_dump(mode="json"))
                .raise_for_status()
                .json()
            )

        api = post()
        inspected = post("/inspect")
        assert api == post() and len(inspected) == 8
        found, excluded = features(p, d["nodes"])
        ids = list(found)
        assert api["excluded"] == excluded
        assert api["encoded"] == [d["nodes"][i]["name"] for i in ids]
        assert all(key(found[i][1]) == key(d["nodes"][i]["name"]) for i in ids)
        if field == "Conflicting":
            assert api["encoded"] == ["Python"]
        x = torch.tensor([ids])
        trace = {}
        score = model(x, trace)[0]
        assert torch.equal(score, model(x)[0])
        common, panel = independent(model, ids)
        ctx = [context(code, p.contexts) for code in codes]
        points = torch.tensor([row[0] for row in ctx], dtype=torch.float32)
        # Reproduce the operational float32 addition separately from scalar reconstruction.
        from backend.app.services.context_rank import adjustment

        actual = 8 * adjustment([(c.role, c.key) for c in p.contexts], codes)
        torch.testing.assert_close(points, actual, rtol=0, atol=1e-6)
        final = score + actual
        assert final.isfinite().all()
        order = final.argsort(descending=True, stable=True)
        assert torch.equal(order, (model(x)[0] + actual).argsort(descending=True, stable=True))
        exposure[order[:10]] += 1
        expected = panel["standardized"] + panel["evidence"] + points.double()
        assert (expected - final.double()).abs().max() < 1e-5
        rows = []
        for rank, j in enumerate(order.tolist(), 1):
            code = codes[j]
            r = decompose(
                model, trace, d["nodes"], ids, code, j, actual[j].item(), final[j].item()
            ).model_dump()
            if rank <= 8:
                assert r == inspected[rank - 1]
                item = api["suggestions"][rank - 1]
                assert item["score"] == r["score"] and item["occupation"]["occupation_id"] == code
            assert r["concepts"] == [d["nodes"][i]["uid"] for i in ids]
            assert list(r["attention"]) == list(RELATIONSHIPS.values())
            if rank <= 10:
                observed = [
                    [o.node_name, o.source_file, o.source_row, o.value]
                    for o in overlaps(code, index, d["nodes"], found)
                ]
                guide = client.get(f"/careers/{code}/context").raise_for_status().json()
                assert guide["generation"] == GEN
                education = max(
                    (
                        v
                        for v in guide["observations"]
                        if v["kind"] == "Education" and v["value"] > 0
                    ),
                    key=lambda v: v["value"],
                    default=None,
                )
                zone = guide["zone"]
                assert zone and all(zone[k] for k in ["education", "experience", "training"])
                available = list(unique(graph(), code))
                related = [
                    (row["key"].split(":")[1], node["name"], row["source_row"])
                    for row, node in available
                    if node["kind"] == "Occupation"
                ]
                assert related[:3] == [(a["code"], a["name"], a["row"]) for a in guide["related"]]
                assert all(lookup[other] == title for other, title, _ in related)
                if education:
                    assert any(
                        row["source_row"] == education["row"]
                        and row["source_file"] == education["file"]
                        and node["name"] == education["name"]
                        and row["value"] == education["value"]
                        for row, node in available
                    )
                rows.append(
                    dict(
                        code=code,
                        title=lookup[code],
                        degree=int(degree[j]),
                        observations=observed + ctx[j][1],
                        zone=zone and zone["name"],
                        education=education,
                        **{
                            k: r[k]
                            for k in ["gcn", "gmf", "standardized", "evidence", "context", "score"]
                        },
                    )
                )
            for k, value in {
                "score": expected[j],
                "reconstructed": expected[j],
                "context": points[j],
                **common,
                **{name: v[j] for name, v in panel.items()},
            }.items():
                displayed = list(r[k].values()) if k == "attention" else r[k]
                error = float((torch.as_tensor(displayed, dtype=torch.double) - value).abs().max())
                errors[k] = max(errors.get(k, 0), error)
        report["profiles"].append(
            dict(
                field=field,
                inputs=p.model_dump(mode="json", exclude_defaults=True),
                mapping=[[found[i][1], d["nodes"][i]["name"], i] for i in ids],
                excluded=excluded,
                gate=common["gate"].item(),
                evidence_sd=panel["evidence"].std(correction=0).item(),
                top=rows,
            )
        )
        print(field, api["encoded"], excluded, rows[0]["title"], flush=True)
    print(errors)
    assert max(errors.values()) < 1e-5
    report.update(
        errors=errors,
        degree_exposure=torch.corrcoef(torch.stack([degree, exposure]))[0, 1].item(),
        coverage=int((exposure > 0).sum()),
        median_degree=degree.median().item(),
    )
    return report


def main():
    with TemporaryDirectory() as td:
        settings = Settings(_env_file=None, profile_db_path=Path(td) / "empty.sqlite3")
        with TestClient(create_app(settings)) as c:
            result = audit(c)
    path = Path(__file__).resolve().parents[1] / "docs/skill_model/discipline_audit.json"
    if path.exists():
        assert json.loads(path.read_bytes()) == result
    else:
        path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
