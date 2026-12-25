"""Artifact and semantic graph integration tests with injected non-model fixture vectors."""

from copy import deepcopy

import pytest

from backend.app.repositories.catalogue import CatalogueRepository
from backend.app.services.embeddings import (
    DIMENSION,
    EmbeddingsUnavailable,
    build_index,
    read_index,
)
from backend.app.services.graph_service import graph_from_snapshot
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
