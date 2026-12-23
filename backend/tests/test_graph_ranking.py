"""Graph ranking tests use synthetic observations, never quality labels."""

from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.tests import test_careers
from backend.tests.test_careers import publish

records = test_careers.records


@pytest.fixture
def graph_records(records):
    result = deepcopy(records[:2])
    result[0]["career_interest_types"][0]["value"] = 5.0
    result[0]["work_activities"][0]["value"] = 4.0
    return result


@pytest.fixture
def client(tmp_path, graph_records):
    publish(tmp_path / "catalogue", graph_records)
    settings = Settings(
        _env_file=None,
        catalogue_path=tmp_path / "catalogue",
        embedding_path=tmp_path / "embeddings",
    )
    with TestClient(create_app(settings)) as client:
        yield client


def test_graph_recommendations_traverse_real_edges(client):
    profile = {"interests": ["Fixture broad interest"]}
    response = client.post("/recommendations/graph", json={"profile": profile})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert body["method"] == "graph-exploration-v1"
    assert body["persisted"] is False and body["embedding_model"] is None
    assert len(body["suggestions"]) == 1
    suggestion = body["suggestions"][0]
    assert suggestion["occupation"]["occupation_id"] == "11-0000.00"
    assert suggestion["interest_alignment"] == round(5 / 7, 6)
    reason = suggestion["reasons"][0]
    assert reason["relationship"] == "HAS_CAREER_INTEREST"
    assert reason["source_row"] == 2 and reason["value"] == 5.0
    assert reason["source_file"] == "Career Interest Types.txt"
    assert reason["node_uid"].startswith(body["graph_generation"])
    assert (
        response.json() == client.post("/recommendations/graph", json={"profile": profile}).json()
    )


@pytest.mark.parametrize("possession", ["unknown", "does_not_have_skill"])
def test_absent_or_unknown_skill_never_scores(client, possession):
    response = client.post(
        "/recommendations/graph",
        json={
            "profile": {"skills": [{"name": "Fixture essential skill", "possession": possession}]}
        },
    )
    assert response.status_code == 200
    assert response.json()["status"] == "insufficient_information"


def test_exact_reported_skill_contributes_preparation_only(client):
    payload = {
        "profile": {"skills": [{"name": "Fixture essential skill", "possession": "has_skill"}]}
    }
    response = client.post("/recommendations/graph", json=payload)
    suggestion = response.json()["suggestions"][0]
    assert suggestion["interest_alignment"] == 0.0
    assert suggestion["existing_preparation"] == 0.6
    assert suggestion["reasons"][0]["relationship"] == "HAS_ESSENTIAL_SKILL"


def test_semantic_mode_no_silent_fallback(client):
    response = client.post(
        "/recommendations/graph",
        json={"strategy": "semantic_graph", "profile": {"interests": ["design"]}},
    )
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "embeddings_unavailable"


def test_graph_rejects_unverified_strategy(client):
    assert (
        client.post("/recommendations/graph", json={"strategy": "gcn", "profile": {}}).status_code
        == 422
    )


def test_graph_ignores_low_or_suppressed_observations(tmp_path, graph_records):
    graph_records[0]["career_interest_types"][0]["value"] = 3.0
    graph_records[0]["essential_skills"][0]["recommend_suppress"] = True
    publish(tmp_path, graph_records)
    client = TestClient(create_app(Settings(_env_file=None, catalogue_path=tmp_path)))
    response = client.post(
        "/recommendations/graph",
        json={
            "profile": {
                "interests": ["Fixture broad interest"],
                "skills": [{"name": "Fixture essential skill", "possession": "has_skill"}],
            },
        },
    )
    assert response.status_code == 200
    assert response.json()["suggestions"] == []


def test_graph_negated_interest_is_not_used(client):
    body = client.post(
        "/recommendations/graph",
        json={
            "profile": {"interests": ["I do not like fixture broad interest"]},
        },
    ).json()
    assert body["suggestions"] == []
    assert body["input_notices"][0]["reason"] == "negated_or_ambiguous"


def test_partial_software_name_is_not_concept_match(client):
    response = client.post("/recommendations/graph", json={"profile": {"interests": ["editor"]}})
    assert response.status_code == 200
    assert response.json()["suggestions"] == []
