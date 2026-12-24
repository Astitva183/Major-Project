"""Synthetic boundary tests. The separate Chrome suite checks real checkpoint parity."""

from types import SimpleNamespace

import pytest

from backend.app.services import explanations, gemini
from backend.app.services.embeddings import EmbeddingsUnavailable
from backend.app.services.ranking import learned
from backend.tests import test_accounts as accounts
from backend.tests import test_explanations as explain

settings = accounts.settings
client = accounts.client
credentials = accounts.credentials
catalogue = accounts.catalogue
records = accounts.records
URL = "/recommendations/learned"
BODY = {"strategy": "gmf", "profile": {}, "answers": [4] * 60}


@pytest.mark.parametrize(
    "answers", [None, [1] * 59, [2] * 61, [True] * 60, [0] * 60, [8] * 60, ["1"] * 60]
)
def test_complete_strict_answers_only(client, answers, monkeypatch):
    monkeypatch.setattr(learned, "infer", lambda *_: pytest.fail("should not infer"))
    r = client.post(URL, json=BODY | {"answers": answers})
    assert r.status_code == 422 and "input" not in r.json()


def test_unavailable_and_corrupt_private_bundle(client, tmp_path, monkeypatch):
    monkeypatch.setattr(learned, "PROJECT_ROOT", tmp_path)
    assert client.post(URL, json=BODY).status_code == 503
    (tmp_path / "private").mkdir()
    (tmp_path / "private/scibs-demo-v1.safetensors").write_bytes(b"not a checkpoint")
    response = client.post(URL, json=BODY)
    assert response.status_code == 503 and str(tmp_path) not in response.text
    assert client.post("/recommendations/preview", json={}).is_success


@pytest.fixture
def fixture_panel(client, monkeypatch):
    snap = client.app.state.catalogue.snapshot()
    codes = [r.occupation_id for r in snap.summaries][:3]

    def predict(answers, generation):
        assert answers == BODY["answers"] and generation == snap.generation
        return [
            dict(code=code, gcn=2 + i, gmf=4 - i, fusion=4 - i) for i, code in enumerate(codes)
        ], dict(sha256="a" * 64, demo_seed=42, gcn_weight=0)

    def context(*_):
        return {
            code: SimpleNamespace(interest_alignment=1, existing_preparation=0, reasons=[])
            for code in (codes[2], codes[1])
        }

    monkeypatch.setattr(learned, "infer", predict)
    monkeypatch.setattr(learned, "semantic_panel", context)
    return snap, codes


def test_rank_on_intersection_and_null_outside(client, fixture_panel):
    _, codes = fixture_panel

    def rows(strategy):
        response = client.post(URL, json=BODY | dict(strategy=strategy))
        assert response.headers["cache-control"] == "no-store"
        return response.json()["suggestions"]

    assert rows("gmf") == rows("fusion")
    assert rows("gmf")[0]["semantic_rank"] is None
    assert rows("gcn")[0]["occupation"]["occupation_id"] == codes[2]
    shared = rows("combined")
    assert [r["occupation"]["occupation_id"] for r in shared] == codes[1:]
    assert [r["mean_rank"] for r in shared] == [1.5, 1.5]


def test_no_semantic_substitution(client, fixture_panel, monkeypatch):
    monkeypatch.setattr(learned, "semantic_panel", lambda *_: {})
    combined = BODY | dict(strategy="combined")
    assert client.post(URL, json=combined).json()["suggestions"] == []

    def fail(*_):
        raise EmbeddingsUnavailable

    monkeypatch.setattr(learned, "semantic_panel", fail)
    assert client.post(URL, json=combined).status_code == 503
    assert client.post(URL, json=BODY).json()["semantic_available"] is False


def test_owned_history_recomputed_and_no_answers(client, fixture_panel, credentials):
    snap, codes = fixture_panel
    body = BODY | dict(generation=snap.generation, occupation_id=codes[0])
    path = "/account/recommendation"
    assert client.post(path, json=body).status_code == 401
    accounts.sign_in(client, credentials)
    assert client.post(path, json=body).status_code == 403
    accounts.enable(client)
    for update in (dict(generation="old"), dict(occupation_id=snap.summaries[-1].occupation_id)):
        assert client.post(path, json=body | update).status_code == 409
    assert client.post(path, json=body | {"rating": 5}).status_code == 422
    assert client.post(path, json=body).is_success
    data = accounts.dashboard(client)
    assert "answers" not in str(data)
    assert data["items"][0]["payload"]["rating"] == 4


def test_cited_description_without_neural_rationale(
    client, settings, fixture_panel, tmp_path, monkeypatch
):
    snap, codes = fixture_panel
    settings.llm_api_key = explain.Settings(_env_file=None, llm_api_key="fixture").llm_api_key
    settings.llm_model = "fixture"
    settings.chroma_path = tmp_path / "chroma"
    client.app.state.chroma_path = settings.chroma_path
    explain.index(client, tmp_path, monkeypatch)
    calls = []

    def select(_, context):
        calls.append(context)
        assert set(context) == {"career", "matches"}
        option = context["matches"][0].copy()
        assert option.pop("category") == "occupation"
        assert set(option) == {"reason_id", "quote", "citation"}
        return gemini.Draft(claims=[gemini.Selection(**option, focus="occupation")])

    monkeypatch.setattr(gemini, "generate", select)
    body = BODY | dict(generation=snap.generation, occupation_id=codes[0], adult_consent=True)
    assert client.post(explain.URL, json=body | dict(adult_consent=False)).status_code == 403
    unsupported = body | dict(occupation_id=snap.summaries[-1].occupation_id)
    assert client.post(explain.URL, json=unsupported).status_code == 409
    assert calls == []
    result = client.post(explain.URL, json=body)
    assert result.status_code == 200
    claim = result.json()["claims"][0]
    assert claim["citation"]["excerpt"] in claim["text"]
    assert "score" not in claim["text"] and "contributed" not in claim["text"]
    assert len(calls) == 1
    wrong = gemini.Draft(
        claims=[gemini.Selection(reason_id=0, citation="bad", quote="bad", focus="occupation")]
    )
    with pytest.raises(gemini.GenerationError):
        explanations.validate_claims(
            wrong, [(None, SimpleNamespace(text="fact"), None)], contextual=True
        )


def test_cross_origin_blocked_before_inference(client, monkeypatch):
    monkeypatch.setattr(learned, "infer", lambda *_: pytest.fail("unexpected inference"))
    assert (
        client.post(URL, json=BODY, headers={"origin": "https://untrusted.example"}).status_code
        == 403
    )


def test_missing_occupation_cannot_receive_a_prediction(client, fixture_panel, monkeypatch):
    monkeypatch.setattr(learned, "infer", lambda *_: ([{"code": "00-0000.00"}], {}))
    assert client.post(URL, json=BODY).status_code == 503


@pytest.mark.parametrize("strategy", ["joint_ordinal", "joint_combined"])
def test_joint_uses_panel_and_history_without_answers(
    client, fixture_panel, credentials, monkeypatch, strategy
):
    snap, codes = fixture_panel
    monkeypatch.setattr(learned, "infer", lambda *_: pytest.fail("legacy fallback"))

    def joint(method, answers, generation):
        assert method == strategy and answers == BODY["answers"] and generation == snap.generation
        return [{"code": c, method: 4 - i} for i, c in enumerate(codes)], dict(
            sha256="a" * 64, demo_seed=42, gcn_weight=None
        )

    monkeypatch.setattr(learned, "infer_joint", joint)
    body = BODY | dict(strategy=strategy)
    assert client.post(URL, json=body | dict(answers=None)).status_code == 422
    assert (
        client.post(URL, json=body, headers={"Origin": "https://untrusted.example"}).status_code
        == 403
    )
    result = client.post(URL, json=body)
    assert result.headers["cache-control"] == "no-store"
    assert result.json()["gcn_weight"] is None
    assert result.json()["method"] == f"scibs-{strategy}-v1"
    accounts.sign_in(client, credentials)
    saved = body | dict(generation=snap.generation, occupation_id=codes[0])
    assert client.post("/account/recommendation", json=saved).status_code == 403
    accounts.enable(client)
    unknown = saved | dict(occupation_id=snap.summaries[-1].occupation_id)
    assert client.post("/account/recommendation", json=unknown).status_code == 409
    assert client.post("/account/recommendation", json=saved).is_success
    dashboard = accounts.dashboard(client)
    assert "answers" not in str(dashboard)
    assert dashboard["items"][0]["strategy"] == strategy


def test_joint_missing_corrupt_and_warm_cache(client, monkeypatch, tmp_path):
    pytest.importorskip("torch")
    pytest.importorskip("safetensors")
    from ml.joint import frozen

    generation = client.app.state.catalogue.snapshot().generation
    path = tmp_path / "missing"
    monkeypatch.setattr(frozen, "BUNDLE", path)
    monkeypatch.setitem(frozen.LOCK, "catalogue_generation", generation)
    body = BODY | dict(strategy="joint_ordinal")
    assert client.post(URL, json=body).status_code == 503
    path.write_bytes(b"fixture")
    path.chmod(0o600)
    monkeypatch.setitem(frozen.LOCK, "sha256", frozen.digest(b"fixture"))
    index = {"codes": [f"{i:02}" for i in range(48)]}
    monkeypatch.setattr(learned, "_joint_state", lambda *_: (None, (), index))
    monkeypatch.setattr(frozen, "encode_answers", lambda *_: None)
    monkeypatch.setattr(frozen, "ratings", lambda *_: frozen.torch.ones(48))
    learned.infer_joint("joint_ordinal", body["answers"], generation)
    with pytest.raises(learned.ModelUnavailable):
        learned.infer_joint("joint_ordinal", body["answers"], "old")
    assert client.post(URL, json=body).status_code == 503  # incompatible catalogue codes
    path.write_bytes(b"changed")
    with pytest.raises(learned.ModelUnavailable):
        learned.infer_joint("joint_ordinal", body["answers"], generation)
    assert client.post("/recommendations/preview", json={}).is_success


def test_primary_is_one_weighted_ranking(client, fixture_panel, monkeypatch):
    snap, codes = fixture_panel

    def predict(strategy, answers, generation):
        assert strategy == "joint_kg_weighted"
        assert answers == BODY["answers"] and generation == snap.generation
        return [dict(code=c, joint_kg_weighted=2 + i) for i, c in enumerate(codes)], dict(
            sha256="b" * 64, demo_seed=42, gcn_weight=None
        )

    monkeypatch.setattr(learned, "infer_joint", predict)
    monkeypatch.setattr(learned, "infer", lambda *_: pytest.fail("legacy fallback"))
    monkeypatch.setattr(learned, "semantic_panel", lambda *_: pytest.fail("second ranking"))
    assert client.post(URL, json={"profile": {}}).status_code == 422
    body = dict(profile={}, answers=BODY["answers"])
    response = client.post(URL, json=body)
    assert response.status_code == 200
    data = response.json()
    assert data["strategy"] == "joint_kg_weighted"
    assert [r["occupation"]["occupation_id"] for r in data["suggestions"]] == codes[::-1]
    assert all(r["semantic_rank"] is None for r in data["suggestions"])

    def unavailable(*_):
        raise learned.ModelUnavailable

    monkeypatch.setattr(learned, "infer_joint", unavailable)
    assert client.post(URL, json=body).status_code == 503
