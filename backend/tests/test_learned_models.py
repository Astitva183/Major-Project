"""Numerical plumbing only; no student study or recommendation-quality benchmark."""

import json
from types import SimpleNamespace

import pytest

from backend.app.schemas.profiles import StudentProfile
from backend.tests.test_embeddings import graph_snapshot, records  # noqa: F401
from ml.prepare_dataset import DataError, load_dataset, sha256

A, B, C = "15-1252.00", "17-2051.00", "13-2011.00"
GENERATION = "a" * 64


def dataset(tmp_path, modify=None, **manifest_changes):
    rows = [
        {
            "student_id": f"testonly_{i}",
            "split": split,
            "profile": {"interests": ["organizing"]},
            "judgments": [{"occupation_id": A, "relevant": 1}, {"occupation_id": B, "relevant": 0}],
        }
        for i, split in enumerate(("train", "validation", "test"))
    ]
    if modify:
        modify(rows)
    payload = "\n".join(json.dumps(r) for r in rows).encode()
    data, manifest = tmp_path / "fixture.jsonl", tmp_path / "study.json"
    data.write_bytes(payload)
    manifest.write_text(
        json.dumps(
            {
                "schema_version": "student-career-judgment-v1",
                "dataset_sha256": sha256(payload),
                "catalogue_generation": GENERATION,
                "source": "Unit test fixture only",
                "label_protocol": "Test-only contract fixture values",
                "permissions_confirmed": True,
                "deidentified_confirmed": True,
                "independent_splits_confirmed": True,
                **manifest_changes,
            }
        )
    )
    return data, manifest


def test_dataset_gate(tmp_path):
    study, groups, seen = load_dataset(*dataset(tmp_path), GENERATION, [A, B, C])
    assert len(groups["train"]) == 1
    assert set(seen) == {A, B}
    assert study.permissions_confirmed


@pytest.mark.parametrize(
    "modify",
    [
        lambda rows: rows[1].update(student_id=rows[0]["student_id"]),
        lambda rows: rows[1]["judgments"][1].update(relevant=1),
        lambda rows: rows[1]["judgments"][1].update(occupation_id=C),
        lambda rows: rows[1]["judgments"][1].update(occupation_id=A),
        lambda rows: rows[1]["judgments"][1].update(relevant=False),
        lambda rows: rows.pop(),
    ],
)
def test_dataset_gate_rejects_bad_inputs(tmp_path, modify):
    with pytest.raises(DataError):
        load_dataset(*dataset(tmp_path, modify), GENERATION, [A, B, C])


@pytest.mark.parametrize(
    "changes",
    [
        {"permissions_confirmed": False},
        {"permissions_confirmed": 1},
        {"dataset_sha256": "b" * 64},
        {"independent_splits_confirmed": False},
        {"deidentified_confirmed": False},
    ],
)
def test_dataset_gate_requires_attestations(tmp_path, changes):
    with pytest.raises(DataError):
        load_dataset(*dataset(tmp_path, **changes), GENERATION, [A, B, C])


def test_model_shapes_gradients_and_fusion():
    torch = pytest.importorskip("torch")
    pytest.importorskip("torch_geometric")
    from ml.models.fusion import FusionRanker
    from ml.models.gcn_ranker import GCNRanker
    from ml.models.gmf import GMF

    torch.manual_seed(3)
    graph = SimpleNamespace(
        x=torch.eye(3),
        edge_index=torch.tensor([[0, 2, 1, 2], [2, 0, 2, 1]]),
        occupation_indices=torch.tensor([0, 1]),
    )
    profiles, items = torch.randn(2, 4), torch.tensor([0, 1])
    gcn, gmf = GCNRanker(3, 4, 8, 4, 0), GMF(4, 2, 4)
    a, b = gcn(profiles, items, graph), gmf(profiles, items)
    assert a.shape == b.shape == (2,)
    assert torch.isfinite(a).all() and torch.isfinite(b).all()
    fusion = FusionRanker(gcn, gmf, 0.25)
    result = fusion(profiles, items, graph)
    assert torch.allclose(result, 0.25 * a + 0.75 * b)
    result.sum().backward()
    assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in fusion.parameters())
    with pytest.raises(ValueError):
        FusionRanker(gcn, gmf, 1.1)


def test_profile_features_use_explicit_inputs_only():
    pytest.importorskip("torch")
    pytest.importorskip("numpy")
    from backend.tests.test_embeddings import FixtureEncoder
    from ml.features import PROFILE_DIM, profile_features

    profile = StudentProfile(
        interests=["organizing"], skills=[{"name": "Fixture editor", "possession": "unknown"}]
    )
    features = profile_features(profile, FixtureEncoder())
    assert features.shape == (PROFILE_DIM,)
    assert features[-3:].tolist() == [1.0, 0.0, 0.0]


def test_ranking_metrics_math():
    torch = pytest.importorskip("torch")
    pytest.importorskip("torch_geometric")
    from ml.experiment import Pairs, ranking_metrics

    pairs = Pairs(torch.zeros(6, 2), torch.arange(6), torch.tensor([1.0, 0, 0, 0, 0, 1]), ((0, 6),))
    result = ranking_metrics(torch.arange(6, dtype=torch.float32), pairs)
    assert result["metrics"]["recall@5"]["mean"] == 0.5
    assert result["metrics"]["recall@10"]["mean"] == 1.0
    assert result["metrics"]["ndcg@5"]["ci95"] is None


def test_export_excludes_software_and_symmetrizes(tmp_path, graph_snapshot):  # noqa: F811
    torch = pytest.importorskip("torch")
    from backend.app.services.embeddings import build_index, read_index
    from backend.tests.test_embeddings import FixtureEncoder
    from ml.export_graph import NODE_DIM, export_graph

    _, graph = graph_snapshot
    build_index(graph, tmp_path / "index", FixtureEncoder())
    tensors = export_graph(graph, read_index(graph, tmp_path / "index"))
    assert tensors.x.shape == (sum(n["kind"] != "Software" for n in graph.nodes), NODE_DIM)
    assert tensors.x[tensors.occupation_indices, -4].eq(1).all()
    pairs = set(map(tuple, tensors.edge_index.T.tolist()))
    assert pairs == {(b, a) for a, b in pairs}
    assert torch.isfinite(tensors.career_centroids).all()
