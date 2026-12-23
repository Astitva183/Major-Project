"""Synthetic source assertions verify ranking traces, not career suitability."""

import copy

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.repositories.occupation_facts import tokens
from backend.tests import test_careers as catalogue_fixtures
from backend.tests.test_careers import publish

records = catalogue_fixtures.records


@pytest.fixture
def catalogue(records):
    result = []
    for group, word in [("19", "agriculture"), ("27", "illustration"), ("29", "nurse")]:
        for number in range(6):
            row = copy.deepcopy(records[1])
            row.update(
                occupation_id=f"{group}-{number:04}.00",
                title=f"Synthetic {word} {number}",
                description="Synthetic biology exposure.",
            )
            # Authored variations of reviewed fixture; not real occupational claims.
            skill = copy.deepcopy(records[0]["essential_skills"][0])
            skill.update(name="Writing", description="Synthetic writing skill definition.")
            row["essential_skills"] = [skill]
            result.append(row)
    return result


@pytest.fixture
def client(tmp_path, catalogue):
    publish(tmp_path, catalogue)
    with TestClient(create_app(Settings(_env_file=None, catalogue_path=tmp_path))) as client:
        yield client


def post(client, payload):
    response = client.post("/recommendations/preview", json=payload)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["persisted"] is False
    return response.json()


@pytest.mark.parametrize(
    "interest,prefix", [("agriculture", "19"), ("illustration", "27"), ("nursing", "29")]
)
def test_disciplines_no_skills_and_deterministic_traces(client, catalogue, interest, prefix):
    payload = {"interests": [interest]}
    body = post(client, payload)
    assert body == post(client, payload)
    assert body["status"] == "ready" and len(body["suggestions"]) == 6
    original = {row["occupation_id"]: row for row in catalogue}
    for rank, suggestion in enumerate(body["suggestions"], 1):
        code = suggestion["occupation"]["occupation_id"]
        assert code.startswith(prefix) and suggestion["rank"] == rank
        assert suggestion["existing_preparation"] == []
        reasons = suggestion["interest_alignment"]
        assert suggestion["ranking_factors"]["interest_alignment"] == sum(
            reason["contribution"] for reason in reasons
        )
        for reason in reasons:
            assert reason["occupation_id"] == code and reason["input_text"] == interest
            assert reason["fact_text"] == original[code][reason["source_field"]]
            assert set(reason["matched_tokens"]) <= tokens(reason["fact_text"])


def test_axes_preparation_and_absence_do_not_exclude(client):
    baseline = post(client, {"interests": ["agriculture"]})
    for possession in ["unknown", "does_not_have_skill"]:
        body = post(
            client,
            {
                "interests": ["agriculture"],
                "skills": [{"name": "Writing", "possession": possession}],
            },
        )
        assert [s["occupation"] for s in body["suggestions"]] == [
            s["occupation"] for s in baseline["suggestions"]
        ]
        assert [s["ranking_factors"] for s in body["suggestions"]] == [
            s["ranking_factors"] for s in baseline["suggestions"]
        ]
        context = body["suggestions"][0]["reported_absence_context"]
        assert bool(context) == (possession == "does_not_have_skill")
        assert all(reason["contribution"] == 0 for reason in context)
    ready = post(
        client,
        {
            "interests": ["agriculture"],
            "subjects": ["biology"],
            "skills": [{"name": "Writing", "possession": "has_skill"}],
        },
    )
    assert len(ready["suggestions"]) == 8
    for suggestion in ready["suggestions"]:
        reasons = suggestion["existing_preparation"]
        assert {reason["input_field"] for reason in reasons} == {"subjects", "skills"}
        assert suggestion["ranking_factors"]["existing_preparation"] == sum(
            reason["contribution"] for reason in reasons
        )
        skill = next(reason for reason in reasons if reason["input_field"] == "skills")
        assert skill["source_field"] == "essential_skills.name"
        assert skill["source_row"] == 2 and skill["value"] == 3.0


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"education": {"field_of_study": "biology"}},
        {"goals": ["get a career"]},
        {"interests": ["I want work"]},
        {"interests": ["not agriculture"]},
        {"interests": ["quantum-fixture-unmatched"]},
        {"skills": [{"name": "Writing", "possession": "does_not_have_skill"}]},
    ],
)
def test_sparse_unmatched_or_negated_input_is_not_personalized(client, payload):
    body = post(client, payload)
    assert body["status"] == "insufficient_information" and body["suggestions"] == []
    assert body["browse_url"] == "/#career"


def test_activities_aliases_and_duplicate_terms(client):
    body = post(client, {"preferred_activities": ["sustainable farming"]})
    assert body["status"] == "ready"
    assert body["suggestions"][0]["interest_alignment"][0]["match_method"] == "explicit_alias"
    simple = post(client, {"interests": ["nurse"]})
    duplicate = post(
        client, {"interests": ["nurse", "NURSES"], "preferred_activities": ["nursing"]}
    )
    assert duplicate["suggestions"] == simple["suggestions"]
    assert len(duplicate["input_notices"]) == 2


def test_validation_uses_same_semantics_and_private_errors(client):
    invalid = {"skills": [{"name": "Writing", "proficiency": "advanced"}]}
    validation = client.post("/profiles/validate", json=invalid)
    preview = client.post("/recommendations/preview", json=invalid)
    assert preview.status_code == validation.status_code == 422
    assert preview.json() == validation.json()
    assert "input" not in preview.json()["detail"][0]
    assert (
        client.post("/recommendations/preview", json={"interests": ["x"], "score": 4}).status_code
        == 422
    )


def test_missing_corrupt_catalogue_and_no_storage(tmp_path, catalogue):
    app = create_app(Settings(_env_file=None, catalogue_path=tmp_path))
    with TestClient(app) as client:
        assert post(client, {})["source"] is None
        response = client.post("/recommendations/preview", json={"interests": ["nurse"]})
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "catalogue_missing"
        assert list(tmp_path.iterdir()) == []
        folder = publish(tmp_path, catalogue)
        assert post(client, {"interests": ["nurse"]})["status"] == "ready"
        (folder / "catalogue.jsonl").write_text("broken")
        response = client.post("/recommendations/preview", json={"interests": ["nurse"]})
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "catalogue_corrupt"
        assert client.get("/health").status_code == 200
        assert client.post("/profiles/validate", json={}).status_code == 200


def test_low_suppressed_or_missing_relationships_do_not_support_matches(tmp_path, catalogue):
    for index, row in enumerate(catalogue):
        if index % 3 == 0:
            row["essential_skills"] = None
        elif index % 3 == 1:
            row["essential_skills"][0]["value"] = 2.99
        else:
            row["essential_skills"][0]["recommend_suppress"] = True
    publish(tmp_path, catalogue)
    with TestClient(create_app(Settings(_env_file=None, catalogue_path=tmp_path))) as client:
        body = post(client, {"skills": [{"name": "Writing", "possession": "has_skill"}]})
        assert body["status"] == "insufficient_information"
        assert body["matched_occupation_count"] == 0


def test_fewer_than_five_matches_are_not_padded_and_unrelated_inputs_do_not_rank(client):
    body = post(client, {"interests": ["agriculture 0"]})
    assert body["matched_occupation_count"] == 1 and body["suggestions"] == []
    payload = {"interests": ["nurse"]}
    first = post(client, payload)
    payload.update(
        education={"level": "Undergraduate", "field_of_study": "Law"},
        goals=["art"],
        preferences={"target_jurisdiction": "India"},
    )
    assert post(client, payload) == first


def test_word_boundaries_and_no_invented_fuzzy_match(client):
    assert post(client, {"interests": ["illustrationish"]})["suggestions"] == []
    assert post(client, {"interests": ["art"]})["suggestions"] == []


def test_generic_shared_skill_alone_cannot_start_personalization(client):
    body = post(client, {"skills": [{"name": "Writing", "possession": "has_skill"}]})
    assert body["status"] == "insufficient_information" and body["suggestions"] == []
    assert body["matched_occupation_count"] == 18
    assert body["input_notices"][0]["reason"] == "broad_match"


def test_preparation_breaks_alignment_ties_but_does_not_override_alignment(tmp_path, catalogue):
    for row in catalogue:
        row["essential_skills"] = None
        row["description"] = "No matching topic here."
    catalogue[1]["description"] = "Synthetic specialist exposure."
    catalogue[-1]["description"] = "Synthetic specialist exposure."
    publish(tmp_path, catalogue)
    with TestClient(create_app(Settings(_env_file=None, catalogue_path=tmp_path))) as client:
        body = post(client, {"interests": ["agriculture"], "subjects": ["specialist"]})
        assert body["suggestions"][0]["occupation"]["occupation_id"] == "19-0001.00"
        assert body["suggestions"][-1]["occupation"]["occupation_id"] == "29-0005.00"


def test_generic_dictionary_definitions_are_not_interest_evidence(tmp_path, catalogue):
    for row in catalogue:
        row["essential_skills"][0]["description"] = "Synthetic plants and art examples."
    publish(tmp_path, catalogue)
    with TestClient(create_app(Settings(_env_file=None, catalogue_path=tmp_path))) as client:
        body = post(client, {"interests": ["plants"]})
        assert body["matched_occupation_count"] == 0


def test_declared_skill_cannot_match_title_or_unrelated_interest_element(tmp_path, catalogue):
    for row in catalogue:
        row["title"] += " Writing"
        row["essential_skills"] = None
    publish(tmp_path, catalogue)
    with TestClient(create_app(Settings(_env_file=None, catalogue_path=tmp_path))) as client:
        body = post(client, {"skills": [{"name": "Writing", "possession": "has_skill"}]})
        assert body["matched_occupation_count"] == 0


def test_base_occupation_diversity_prefers_general_only_on_equal_factors(tmp_path, catalogue):
    extra = copy.deepcopy(catalogue[0])
    extra.update(occupation_id="19-0000.01", title="AAA synthetic agriculture specialist")
    catalogue.append(extra)
    publish(tmp_path, catalogue)
    with TestClient(create_app(Settings(_env_file=None, catalogue_path=tmp_path))) as client:
        body = post(client, {"interests": ["agriculture"]})
        ids = [item["occupation"]["occupation_id"] for item in body["suggestions"]]
        assert "19-0000.00" in ids and "19-0000.01" not in ids
        assert len(ids) == 6
        body = post(client, {"interests": ["agriculture", "specialist"]})
        ids = [item["occupation"]["occupation_id"] for item in body["suggestions"]]
        assert ids[0] == "19-0000.01" and "19-0000.00" not in ids


def test_fewer_than_five_base_occupations_are_not_padded(tmp_path, catalogue):
    for index, row in enumerate(catalogue[:6]):
        row["occupation_id"] = f"19-0000.{index:02}"
    publish(tmp_path, catalogue)
    with TestClient(create_app(Settings(_env_file=None, catalogue_path=tmp_path))) as client:
        body = post(client, {"interests": ["agriculture"]})
        assert body["matched_occupation_count"] == 6
        assert body["status"] == "insufficient_information" and body["suggestions"] == []


def test_teaching_and_mathematics_variants_are_symmetric():
    assert tokens("teaching mathematics") == tokens("mathematical teachers")


def test_resume_selection_and_context_are_not_extra_ranking_signals(client):
    base = {"interests": ["agriculture"]}
    context = dict(
        projects=["illustration"], qualifications=["Nursing"], certifications=["Writing"]
    )
    assert post(client, base) == post(client, base | context)
    skill = dict(
        name="Writing",
        possession="has_skill",
        source="resume_self_reported",
        canonical_element_id="2.A.1.a",
    )
    first = post(client, base | {"skills": [skill]})["suggestions"][0]
    assert first["existing_preparation"][0]["element_id"] == "2.A.1.a"
    skill["canonical_element_id"] = "stale"
    assert not post(client, base | {"skills": [skill]})["suggestions"][0]["existing_preparation"]


def test_selected_skill_matches_normalized_label_but_still_requires_id(client, catalogue):
    skill = {
        "name": "Ｗｒｉｔｉｎｇ",
        "possession": "has_skill",
        "canonical_element_id": catalogue[0]["essential_skills"][0]["element_id"],
    }
    profile = {"interests": ["illustration"], "skills": [skill]}
    first = post(client, profile)["suggestions"][0]
    assert first["existing_preparation"][0]["fact_text"] == "Writing"
    skill["canonical_element_id"] = "stale"
    assert not post(client, profile)["suggestions"][0]["existing_preparation"]
