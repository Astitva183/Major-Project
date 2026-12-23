"""Canonical skill names are sourced; uncertain candidates never select IDs."""

import pytest

from backend.app.repositories.catalogue import CatalogueRepository, SkillConcept
from backend.app.services.skill_normalizer import map_skill
from backend.tests import test_careers
from backend.tests.test_careers import publish

records = test_careers.records
client = test_careers.client


def test_unique_exact_name_has_canonical_id(client):
    response = client.post("/skills/normalize", json={"skills": ["  FIXTURE   ESSENTIAL SKILL  "]})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert body["source"]["release"] == "31.0"
    mapping = body["mappings"][0]
    assert mapping["status"] == "exact"
    assert mapping["canonical_element_id"] == "2.A.1.a"
    assert mapping["candidates"][0]["name"] == "Fixture essential skill"
    assert "possession" not in mapping


def test_misspelling_returns_candidate_without_inference(client):
    body = client.post(
        "/skills/normalize", json={"skills": ["fixture essentail skill", "space propulsion"]}
    ).json()
    candidate, unknown = body["mappings"]
    assert candidate["status"] == "candidates"
    assert candidate["canonical_element_id"] is None
    assert candidate["candidates"][0]["element_id"] == "2.A.1.a"
    assert unknown["status"] == "unmapped" and unknown["candidates"] == []


def test_duplicate_label_is_ambiguous():
    concepts = (
        SkillConcept("1", "Writing", None),
        SkillConcept("2", "Writing", "Different definition"),
    )
    result = map_skill("writing", concepts)
    assert result.status == "ambiguous"
    assert result.canonical_element_id is None
    assert [row.element_id for row in result.candidates] == ["1", "2"]


def test_source_index_deduplicates_observations(tmp_path, records):
    publish(tmp_path, records)
    snapshot = CatalogueRepository(tmp_path).snapshot()
    assert [item.element_id for item in snapshot.skill_concepts] == ["2.A.1.a", "2.B.1.a"]


def test_missing_catalogue(client, tmp_path):
    (tmp_path / "CURRENT.json").unlink()
    result = client.post("/skills/normalize", json={"skills": ["Writing"]})
    assert result.status_code == 503


@pytest.mark.parametrize("payload", [{"skills": [" "]}, {"skills": ["x"] * 51}, {"skills": [5]}])
def test_input_validation(client, payload):
    response = client.post("/skills/normalize", json=payload)
    assert response.status_code == 422
