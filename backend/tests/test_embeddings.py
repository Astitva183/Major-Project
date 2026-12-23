"""Artifact and semantic graph integration tests with injected non-model fixture vectors."""

from copy import deepcopy

import pytest

from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.schemas.profiles import StudentProfile
from backend.app.services.embeddings import (
    DIMENSION,
    EmbeddingsUnavailable,
    build_index,
    read_index,
)
from backend.app.services.graph_service import graph_from_snapshot
from backend.app.services.ranking.graph import GraphIndex, rank_graph
from backend.tests import test_careers
from backend.tests.test_careers import publish

np = pytest.importorskip("numpy")
records = test_careers.records


class FixtureEncoder:
    """Test double for numerical plumbing, not a trained semantic model."""

    def encode(self, texts, **kwargs):
        assert kwargs["normalize_embeddings"] is True
        matrix = np.zeros((len(texts), DIMENSION), dtype=np.float32)
        for i, text in enumerate(texts):
            axis = {
                "Fixture broad interest": 0,
                "organizing": 0,
                "Fixture specific interest": 1,
                "Fixture essential skill": 2,
                "Fixture transferable skill": 3,
                "Fixture activity": 4,
                "Fixture editor": 5,
            }.get(text, 6)
            matrix[i, axis] = 1
        return matrix


@pytest.fixture
def graph_snapshot(tmp_path, records):
    rows = deepcopy(records[:2])
    rows[0]["career_interest_types"][0]["value"] = 5.0
    publish(tmp_path / "catalogue", rows)
    snapshot = CatalogueRepository(tmp_path / "catalogue").snapshot()
    return snapshot, graph_from_snapshot(snapshot)


def test_embedding_artifact_round_trip(tmp_path, graph_snapshot):
    _, graph = graph_snapshot
    root = tmp_path / "embeddings"
    metadata = build_index(graph, root, FixtureEncoder())
    index = read_index(graph, root)
    assert metadata == index.metadata
    assert index.vectors.shape == (5, DIMENSION)
    assert index.metadata["graph_generation"] == graph.metadata["graph_generation"]
    assert build_index(graph, root, FixtureEncoder()) == metadata
    assert len(list(root.glob("*/manifest.json"))) == 1


def test_semantic_graph_links_query_to_actual_edge(tmp_path, graph_snapshot):
    snapshot, graph = graph_snapshot
    root = tmp_path / "embeddings"
    build_index(graph, root, FixtureEncoder())
    index = read_index(graph, root)
    profile = StudentProfile(interests=["organizing"])
    result = rank_graph(
        profile,
        snapshot,
        GraphIndex.build(graph),
        embedding_index=index,
        encoder=FixtureEncoder(),
    )
    assert result.status == "ready"
    assert result.method == "semantic-graph-exploration-v1"
    reason = result.suggestions[0].reasons[0]
    assert reason.match == "semantic" and reason.similarity == 1.0
    assert reason.contribution == round(5 / 7, 6)
    assert reason.node_name == "Fixture broad interest"
    assert reason.relationship == "HAS_CAREER_INTEREST"
    assert reason.source_row == 2
    # With no model, this unrelated text has no lexical match.
    assert rank_graph(profile, snapshot, GraphIndex.build(graph)).suggestions == []


def test_artifact_corruption_rejected(tmp_path, graph_snapshot):
    _, graph = graph_snapshot
    root = tmp_path / "embeddings"
    build_index(graph, root, FixtureEncoder())
    vectors = next(root.glob("*/vectors.npy"))
    vectors.write_bytes(vectors.read_bytes() + b"changed")
    with pytest.raises(EmbeddingsUnavailable, match="checksum"):
        read_index(graph, root)


def test_stale_index_is_rejected(tmp_path, graph_snapshot, records):
    _, graph = graph_snapshot
    root = tmp_path / "embeddings"
    build_index(graph, root, FixtureEncoder())
    publish(tmp_path / "new", records)
    new = graph_from_snapshot(CatalogueRepository(tmp_path / "new").snapshot())
    with pytest.raises(EmbeddingsUnavailable, match="incompatible"):
        read_index(new, root)


def test_invalid_encoder_does_not_replace_current(tmp_path, graph_snapshot):
    _, graph = graph_snapshot
    root = tmp_path / "embeddings"
    build_index(graph, root, FixtureEncoder())
    before = (root / "CURRENT.json").read_bytes()

    class BadEncoder:
        def encode(self, texts, **kwargs):
            return np.zeros((len(texts), DIMENSION), dtype=np.float32)

    with pytest.raises(EmbeddingsUnavailable):
        build_index(graph, root, BadEncoder())
    assert (root / "CURRENT.json").read_bytes() == before


def test_reported_skill_similarity_never_infers_possession(tmp_path, graph_snapshot):
    snapshot, graph = graph_snapshot
    root = tmp_path / "embeddings"
    build_index(graph, root, FixtureEncoder())
    index = read_index(graph, root)
    profile = StudentProfile.model_validate(
        {
            "skills": [{"name": "organizing", "possession": "has_skill"}],
        }
    )
    result = rank_graph(
        profile,
        snapshot,
        GraphIndex.build(graph),
        embedding_index=index,
        encoder=FixtureEncoder(),
    )
    assert result.suggestions == []


def test_semantic_api_returns_real_graph_trace(tmp_path, graph_snapshot, monkeypatch):
    from fastapi.testclient import TestClient

    from backend.app.core.config import Settings
    from backend.app.main import create_app
    from backend.app.services.ranking import graph as graph_ranker

    _, graph = graph_snapshot
    root = tmp_path / "embeddings"
    build_index(graph, root, FixtureEncoder())
    monkeypatch.setattr(graph_ranker, "local_encoder", FixtureEncoder)
    settings = Settings(_env_file=None, catalogue_path=tmp_path / "catalogue", embedding_path=root)
    with TestClient(create_app(settings)) as client:
        response = client.post(
            "/recommendations/graph",
            json={"strategy": "semantic_graph", "profile": {"interests": ["organizing"]}},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["method"] == "semantic-graph-exploration-v1"
    assert body["embedding_model"] == "sentence-transformers/all-MiniLM-L6-v2"
    assert body["suggestions"][0]["reasons"][0]["match"] == "semantic"


@pytest.mark.parametrize("semantic", [False, True])
def test_selected_resume_concept_only_scores_matching_skill(graph_snapshot, tmp_path, semantic):
    snapshot, graph = graph_snapshot
    options = {}
    if semantic:
        build_index(graph, tmp_path, FixtureEncoder())
        options = {"embedding_index": read_index(graph, tmp_path), "encoder": FixtureEncoder()}
    index = GraphIndex.build(graph)
    report = dict(
        name="Fixture essential skill",
        source="resume_self_reported",
        possession="has_skill",
        canonical_element_id="2.A.1.a",
    )
    profile = StudentProfile(skills=[report])
    result = rank_graph(profile, snapshot, index, **options)
    assert result.suggestions[0].reasons[0].element_id == "2.A.1.a"
    for change in ({"canonical_element_id": "2.B.1.a"}, {"possession": "unknown"}):
        profile = StudentProfile(skills=[report | change])
        assert not rank_graph(profile, snapshot, index, **options).suggestions
