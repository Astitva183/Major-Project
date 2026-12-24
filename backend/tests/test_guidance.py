"""Software checks only. No participant data, frozen bundles or provider needed."""

from types import SimpleNamespace

import pytest

from backend.app.services.ranking import guidance
from backend.tests import test_graph_ranking as fixtures

records = fixtures.records
graph_records = fixtures.graph_records
client = fixtures.client
URL = "/recommendations/guidance"


@pytest.fixture
def local(client, monkeypatch):
    vectors = SimpleNamespace(
        metadata={"model_id": "fixture", "model_revision": "fixture"},
        uids=[],
        similarities=lambda encoder, terms: [[] for _ in terms],
    )
    monkeypatch.setattr(guidance, "read_index", lambda *_: vectors)
    monkeypatch.setattr(guidance, "local_encoder", lambda: None)
    return client


def test_no_ratings_until_complete(client):
    assert client.post(URL, json={"profile": {}, "answers": [1] * 59}).status_code == 422
    assert (
        client.post(
            URL, json={"profile": {}}, headers={"Origin": "https://untrusted.example"}
        ).status_code
        == 403
    )
    assert client.post(URL, json={"profile": {}}).status_code == 503


@pytest.mark.parametrize("possession", ["unknown", "does_not_have_skill", "has_skill"])
def test_profile_requires_evidence(local, possession):
    skill = dict(
        name="Fixture essential skill", possession=possession, source="resume_self_reported"
    )
    profile = dict(
        skills=[skill],
        projects=["Fixture broad interest"],
        certifications=["Fixture broad interest"],
        qualifications=["Fixture broad interest"],
    )
    response = local.post(URL, json={"profile": profile})
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert body["strategy"] == "profile"
    if possession == "has_skill":
        (row,) = body["suggestions"]
        assert row["profile_points"] == 0.6 and row["rating"] is None
        assert row["reasons"][0]["source_row"] >= 2
        skill["canonical_element_id"] = "wrong"
        assert not local.post(URL, json={"profile": profile}).json()["suggestions"]
    else:
        assert body["suggestions"] == []
        assert body["input_notices"][0]["reason"] == (
            "unknown_skill" if possession == "unknown" else "reported_absence"
        )


def test_field_is_exposure_and_duplicates_count_once(local):
    term = "Fixture broad interest"
    profile = {"education": {"field_of_study": term}, "interests": [term]}
    result = local.post(URL, json={"profile": profile}).json()
    assert result["suggestions"][0]["profile_points"] == round(5 / 7, 6)
    del profile["interests"]
    assert (
        local.post(URL, json={"profile": profile}).json()["suggestions"][0]["reasons"][0][
            "input_field"
        ]
        == "subjects"
    )


def test_intersection_and_tied_midranks(local):
    from backend.app.schemas.graph_preview import GraphSuggestion

    template = local.app.state.catalogue.snapshot().summaries[0]

    def row(i):
        occupation = template.model_copy(update={"occupation_id": f"11-000{i}.00"})
        return GraphSuggestion(
            occupation=occupation,
            rank=1,
            interest_alignment=1,
            existing_preparation=float(max(0, 8 - i)),
            reasons=[],
        )

    rows = [row(i) for i in range(10)]
    scores = {"11-0007.00": 1, "11-0008.00": 5, "11-0009.00": 4, "99-9999.00": 5}
    result, count = guidance.rank(rows, scores, 70)
    assert count == 3
    assert [r.profile_rank for r in result] == [1, 2.5, 2.5]
    assert [r.interest_rank for r in result] == [3, 1, 2]
    assert [r.fusion_index for r in result] == [0.7, 0.475, 0.325]
    assert guidance.rank(rows, {}, 70) == ([], 0)
    assert guidance.rank(rows, {"11-0008.00": 3}, 70)[0][0].fusion_index == 1
    assert guidance.rank(rows[::-1], scores, 70)[0] == result


def test_unavailable_checkpoint_does_not_block_wider_view(local, monkeypatch):
    def missing(*_):
        raise guidance.ModelUnavailable

    monkeypatch.setattr(guidance, "infer_joint", missing)
    fields = {"profile": {"interests": ["Fixture broad interest"]}}
    assert local.post(URL, json=fields | {"answers": [4] * 60}).status_code == 503
    assert local.post(URL, json=fields).json()["suggestions"][0]["rating"] is None


def test_mismatched_occupation_cannot_get_a_rating(local, monkeypatch):
    other_code = local.app.state.catalogue.snapshot().summaries[1].occupation_id

    def predict(strategy, answers, generation):
        return [{"code": other_code, strategy: 3.0}], {"sha256": "fixture", "demo_seed": 42}

    monkeypatch.setattr(guidance, "infer_joint", predict)
    result = local.post(
        URL, json={"profile": {"interests": ["Fixture broad interest"]}, "answers": [4] * 60}
    ).json()
    assert result["supported"] == 1 and result["candidates"] == 0 and result["suggestions"] == []
