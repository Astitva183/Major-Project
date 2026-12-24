"""Synthetic catalogue only. Intercept SDK transport before any network I/O."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.services import gemini, retrieval
from backend.app.services.evidence_corpus import ingest
from backend.tests import test_graph_ranking, test_recommendations
from backend.tests.test_careers import publish
from backend.tests.test_evidence import FixtureEncoder

records = test_recommendations.records
catalogue = test_recommendations.catalogue
graph_records = test_graph_ranking.graph_records
URL = "/recommendations/explain"


@pytest.fixture
def settings(tmp_path):
    return Settings(
        _env_file=None,
        llm_api_key="fixture-only",
        llm_model="fixture-model",
        catalogue_path=tmp_path / "catalogue",
        chroma_path=tmp_path / "chroma",
    )


@pytest.fixture
def client(settings, catalogue):
    publish(settings.catalogue_path, catalogue)
    with TestClient(create_app(settings)) as client:
        yield client


def request_body(client, profile=None):
    profile = profile or {"interests": ["AGRICULTURE"], "goals": ["private fixture goal"]}
    data = client.post("/recommendations/preview", json=profile).json()
    return dict(
        profile=profile,
        occupation_id=data["suggestions"][0]["occupation"]["occupation_id"],
        strategy="lexical",
        generation=data["generation"],
        adult_consent=True,
    )


def test_gates(client, monkeypatch):
    monkeypatch.setattr(gemini, "generate", lambda *_: pytest.fail("unexpected generation"))
    body = request_body(client)
    for change, status in [
        ({"adult_consent": False}, 403),
        ({"adult_consent": 1}, 422),
        ({"adult_consent": "true"}, 422),
        ({"rank": 1}, 422),
        ({"generation": "old"}, 409),
        ({"occupation_id": "00-0000.00"}, 409),
        ({}, 503),
    ]:
        response = client.post(URL, json=body | change)
        assert response.status_code == status
        assert response.headers["cache-control"] == "no-store"
    for origin in ("null", "https://untrusted.example"):
        assert client.post(URL, json=body, headers={"Origin": origin}).status_code == 403
    del body["adult_consent"]
    assert client.post(URL, json=body).status_code == 422


def test_disabled(client, settings):
    settings.llm_model = ""
    assert client.post(URL, json=request_body(client)).json()["detail"]["code"] == "unavailable"


def index(client, tmp_path, monkeypatch):
    pytest.importorskip("chromadb")
    snapshot = client.app.state.catalogue.snapshot()
    ingest(snapshot, tmp_path / "corpus")
    retrieval.build_index(
        snapshot, tmp_path / "corpus", client.app.state.chroma_path, FixtureEncoder()
    )
    monkeypatch.setattr(retrieval, "local_encoder", FixtureEncoder)


def draft(context, **changes):
    match = context["matches"][0].copy()
    field = match.pop("category")
    focus = "interest" if field in ("interests", "preferred_activities") else "preparation"
    return {"claims": [dict(match, focus=focus) | changes]}


@pytest.mark.parametrize(
    ("possession", "expected"),
    [
        (None, "unknown"),
        ("unknown", "unknown"),
        ("has_skill", "reported_skill"),
        ("does_not_have_skill", "reported_absence"),
    ],
)
def test_sdk_to_cited_result(client, tmp_path, monkeypatch, possession, expected):
    pytest.importorskip("google.genai")
    index(client, tmp_path, monkeypatch)
    body = request_body(client)
    if possession:
        body["profile"]["skills"] = [dict(name="Writing", possession=possession)]
    calls = []

    def respond(self, request):
        payload = json.loads(request.content)
        calls.append(payload)
        context = json.loads(payload["contents"][0]["parts"][0]["text"])
        part = {"text": json.dumps(draft(context))}
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"finishReason": "STOP", "content": {"role": "model", "parts": [part]}}
                ]
            },
        )

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", respond)
    before = client.post("/recommendations/preview", json=body["profile"]).json()
    response = client.post(URL, json=body)
    assert response.status_code == 200, response.text
    assert len(calls) == 1 and calls[0]["generationConfig"]["responseJsonSchema"]
    for private in ("AGRICULTURE", "private fixture goal", "does_not_have_skill", "fixture-only"):
        assert private not in json.dumps(calls)
    result = response.json()
    assert not result["persisted"] and "fixture-only" not in response.text
    reason, skill = result["claims"]
    assert "AGRICULTURE" in reason["text"]
    assert reason["citation"]["excerpt"] in reason["text"]
    assert skill["kind"] == expected and "Writing" in skill["citation"]["excerpt"]
    assert before == client.post("/recommendations/preview", json=body["profile"]).json()


def test_graph_and_invalid_claims(settings, graph_records, tmp_path, monkeypatch):
    publish(settings.catalogue_path, graph_records)
    with TestClient(create_app(settings)) as client:
        index(client, tmp_path, monkeypatch)
        profile = {"interests": ["Fixture broad interest"]}
        data = client.post("/recommendations/graph", json={"profile": profile}).json()
        body = dict(
            profile=profile,
            occupation_id=data["suggestions"][0]["occupation"]["occupation_id"],
            generation=data["graph_generation"],
            strategy="graph",
            adult_consent=True,
        )
        for changes in [
            {},
            {"citation": "wrong"},
            {"focus": "preparation"},
            {"quote": "unsupported"},
            {"reason_id": -1},
            {"reason_id": 10},
        ]:

            def generate(_, context, changes=changes):
                return gemini.Draft.model_validate(draft(context, **changes))

            monkeypatch.setattr(gemini, "generate", generate)
            response = client.post(URL, json=body)
            assert response.status_code == (502 if changes else 200)
            assert "unsupported" not in response.text
            if changes:
                assert response.json()["detail"]["diagnostic"] == next(iter(changes))


@pytest.mark.parametrize(
    ("failure", "code"),
    [
        (429, "limited"),
        (500, "unavailable"),
        (408, "timeout"),
        ("timeout", "timeout"),
        ("invalid", "invalid"),
        ("blocked", "invalid"),
    ],
)
def test_sdk_failures(settings, monkeypatch, failure, code):
    pytest.importorskip("google.genai")

    def fail(self, request):
        if failure == "timeout":
            raise httpx.ReadTimeout("sensitive")
        if isinstance(failure, int):
            return httpx.Response(
                failure, json={"error": {"code": failure, "message": "sensitive"}}
            )
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "finishReason": "SAFETY" if failure == "blocked" else "STOP",
                        "content": {"parts": [{"text": "sensitive"}]},
                    }
                ]
            },
        )

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", fail)
    with pytest.raises(gemini.GenerationError) as exc:
        gemini.generate(settings, {})
    assert str(exc.value) == code
    if isinstance(failure, int):
        assert exc.value.diagnostic == f"provider_{failure}"


def test_semantic_trace(settings, graph_records, tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    from backend.app.services import embeddings
    from backend.app.services.graph_service import graph_from_snapshot
    from backend.app.services.ranking import graph
    from backend.tests.test_embeddings import FixtureEncoder as ConceptEncoder

    settings.embedding_path = tmp_path / "concepts"
    publish(settings.catalogue_path, graph_records)
    with TestClient(create_app(settings)) as client:
        index(client, tmp_path, monkeypatch)
        snapshot = client.app.state.catalogue.snapshot()
        embeddings.build_index(
            graph_from_snapshot(snapshot), settings.embedding_path, ConceptEncoder()
        )
        monkeypatch.setattr(graph, "local_encoder", ConceptEncoder)
        body = dict(profile={"interests": ["organizing"]}, strategy="semantic_graph")
        data = client.post("/recommendations/graph", json=body).json()
        body.update(
            occupation_id=data["suggestions"][0]["occupation"]["occupation_id"],
            generation=data["graph_generation"],
            adult_consent=True,
        )

        def select(_, context):
            assert "organizing" not in json.dumps(context)
            return gemini.Draft.model_validate(draft(context))

        monkeypatch.setattr(gemini, "generate", select)
        result = client.post(URL, json=body)
        assert result.status_code == 200
        assert "linked by meaning" in result.json()["claims"][0]["text"]


def test_missing_support_never_sent(client, tmp_path, monkeypatch):
    from backend.app.services import explanations

    index(client, tmp_path, monkeypatch)

    def empty(*args):
        response = retrieval.retrieve(*args)
        return response.model_copy(update={"passages": [], "status": "insufficient_evidence"})

    monkeypatch.setattr(explanations, "retrieve", empty)
    monkeypatch.setattr(gemini, "generate", lambda *_: pytest.fail("unexpected generation"))
    response = client.post(URL, json=request_body(client))
    assert response.status_code == 422 and response.json()["detail"]["code"] == "insufficient"


@pytest.mark.parametrize("bad", [{"rank": 1}, {"reason_id": True}, {"text": "unsupported"}])
def test_draft_rejects_extra_claims_and_type_coercion(bad):
    from pydantic import ValidationError

    match = dict(reason_id=0, citation="fixture", quote="fixture", focus="interest")
    with pytest.raises(ValidationError):
        gemini.Draft.model_validate({"claims": [match | bad]})


@pytest.mark.parametrize(
    "finish,body,expected",
    [
        ("MAX_TOKENS", "private", "truncated"),
        ("SAFETY", "private", "finish"),
        ("STOP", "private", "json"),
        ("STOP", '{"claims":[]}', "schema"),
    ],
)
def test_safe_diagnostics(finish, body, expected):
    from types import SimpleNamespace

    response = SimpleNamespace(candidates=[SimpleNamespace(finish_reason=finish)], text=body)
    with pytest.raises(gemini.GenerationError) as exc:
        gemini.parse_response(response)
    assert exc.value.diagnostic == expected
    assert str(exc.value) == "invalid"


def test_schema_binds_candidates_without_cross_request_state():
    options = [{"quote": "A", "citation": "one"}, {"quote": "B", "citation": "two"}]
    schema = gemini.response_schema({"matches": options})
    fields = schema["$defs"]["Selection"]["properties"]
    assert fields["citation"]["enum"] == ["one", "two"]
    assert fields["quote"]["enum"] == ["A", "B"]
    assert fields["reason_id"]["maximum"] == 1
    assert "enum" not in gemini.response_schema({})["$defs"]["Selection"]["properties"]["quote"]
