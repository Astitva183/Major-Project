"""Synthetic observations exercise source links and self-report semantics only."""

import pytest

from backend.app.services.graph_service import graph_from_snapshot
from backend.tests import test_careers
from backend.tests.test_careers import publish

records = test_careers.records
client = test_careers.client
URL = "/careers/11-0000.00/skill-gaps"
ESSENTIAL = "Fixture essential skill"
TRANSFER = "Fixture transferable skill"


def report(name=ESSENTIAL, possession="does_not_have_skill"):
    return {"name": name, "possession": possession}


def analyze(client, *skills):
    response = client.post(URL, json={"profile": {"skills": list(skills)}})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    data = response.json()
    assert data["persisted"] is False
    return data


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"profile": {}},
        {"profile": {"subjects": [ESSENTIAL], "interests": [ESSENTIAL], "skills": []}},
    ],
)
def test_unreported_is_unknown(client, body):
    result = client.post(URL, json=body).json()
    assert result["status"] == "ready"
    assert result["learning_need_ids"] == []
    assert [(r["status"], r["basis"]) for r in result["comparisons"]] == [("unknown", "unreported")]


@pytest.mark.parametrize("answer", ["has_skill", "does_not_have_skill", "unknown"])
def test_exact_reports_citations_and_generation(client, answer):
    data = analyze(client, report("  FIXTURE   essential SKILL  ", answer))
    (row,) = data["comparisons"]
    assert row["status"] == answer and row["basis"] == "self_reported"
    assert data["learning_need_ids"] == (["2.A.1.a"] if answer == "does_not_have_skill" else [])
    snapshot = client.app.state.catalogue.snapshot()
    graph = graph_from_snapshot(snapshot)
    assert data["generation"] == snapshot.generation
    assert data["graph_generation"] == graph.metadata["graph_generation"]
    assert data["source"]["jurisdiction"] == "US" and data["attribution"] == snapshot.attribution
    evidence = row["evidence"]
    edge = next(e for e in graph.relationships if e["uid"] == evidence["edge_id"])
    assert edge["source_uid"].endswith("occupation:11-0000.00")
    assert edge["target_uid"].endswith(row["element_id"])
    assert evidence["relationship"] == edge["type"]
    for key in ("source_row", "source_file", "date", "scale_id"):
        assert evidence[key] == edge["properties"][key]
    assert evidence["importance"] == edge["properties"]["value"]
    for key in ("generation", "graph_generation"):
        assert client.post(URL, json={"generation": data[key]}).status_code == 200


def test_priority_is_importance_only(client, tmp_path, records):
    item = records[0]["transferable_skills"][0]
    item.update(scale_id="IM", scale_name="Importance", value=4.5)
    publish(tmp_path, records)
    skills = [report(), report(TRANSFER)]
    data = analyze(client, *skills)
    assert data["learning_need_ids"] == ["2.B.1.a", "2.A.1.a"]
    assert analyze(client, *reversed(skills)) == data
    assert analyze(client, report(), report(TRANSFER, "has_skill"))["learning_need_ids"] == [
        "2.A.1.a"
    ]
    item.update(value=3.0)
    publish(tmp_path, records)
    assert analyze(client, *skills)["learning_need_ids"] == ["2.A.1.a", "2.B.1.a"]
    item.update(value=2.99)
    publish(tmp_path, records)
    data = analyze(client, *skills)
    assert len(data["comparisons"]) == 2 and data["learning_need_ids"] == ["2.A.1.a"]


@pytest.mark.parametrize(
    "change", [{"recommend_suppress": True}, {"not_relevant": True}, {"scale_id": "LV"}]
)
def test_no_usable_importance(client, tmp_path, records, change):
    records[0]["essential_skills"][0].update(change)
    publish(tmp_path, records)
    data = analyze(client, report())
    assert data["status"] == "insufficient_evidence"
    assert data["outside_evidence"] == [ESSENTIAL]
    assert data["comparisons"] == data["learning_need_ids"] == []


def test_missing_families(client, records):
    url = f"/careers/{records[1]['occupation_id']}/skill-gaps"
    body = client.post(url, json={}).json()
    assert body["status"] == "insufficient_evidence" and not body["learning_need_ids"]


def test_ambiguous_label_even_when_only_one_rated(client, records, tmp_path):
    records[0]["transferable_skills"][0]["name"] = ESSENTIAL
    publish(tmp_path, records)
    data = analyze(client, report())
    assert data["unresolved"][0]["status"] == "ambiguous"
    assert data["comparisons"][0]["status"] == "unknown"
    assert not data["learning_need_ids"]


def test_unresolved_never_assigned(client):
    data = analyze(
        client, report("fixture essentail skill"), report("space propulsion"), report(TRANSFER)
    )
    assert [r["status"] for r in data["unresolved"]] == ["candidates", "unmapped"]
    assert data["outside_evidence"] == [TRANSFER]
    assert data["comparisons"][0]["status"] == "unknown"
    assert not data["learning_need_ids"]


def test_canonical_collisions_stay_unknown(client):
    data = analyze(client, report(), report("Ｆixture essential skill", "has_skill"))
    assert data["comparisons"][0]["basis"] == "conflicting_reports"
    assert data["comparisons"][0]["status"] == "unknown"
    assert not data["learning_need_ids"]


@pytest.mark.parametrize(
    "skills",
    [
        [report("")],
        [report(possession="confirmed")],
        [report() | {"source": "assessed"}],
        [report() | {"proficiency": "advanced"}],
        [report(), report(possession="has_skill")],
        [report()] * 51,
        ["private fixture text"],
        None,
    ],
)
def test_invalid_reports_are_private(client, skills):
    response = client.post(URL, json={"profile": {"skills": skills}})
    assert response.status_code == 422 and "private fixture text" not in response.text


def test_failed_requests(client, tmp_path):
    assert client.post(URL, json={"rank": 1}).status_code == 422
    assert client.post(URL, json={"generation": "stale"}).status_code == 409
    assert client.post("/careers/00-0000.00/skill-gaps", json={}).status_code == 404
    (tmp_path / "CURRENT.json").unlink()
    assert client.post(URL, json={}).status_code == 503
