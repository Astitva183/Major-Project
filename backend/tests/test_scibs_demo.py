"""Fictional inputs and aggregate records only. Does not require checkpoints."""

import csv
import json
from dataclasses import asdict

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import PROJECT_ROOT
from ml.scibs_dev.local import create_demo


def test_freeze_matches_selected_development_runs():
    pytest.importorskip("torch_geometric")
    from ml.scibs_dev.experiment import grid

    freeze = json.loads((PROJECT_ROOT / "ml/scibs_dev/freeze.json").read_text())
    with (PROJECT_ROOT / "docs/scibs_dev/parameters.csv").open() as stream:
        table = list(csv.DictReader(stream))
    assert set(freeze["models"]) == {"combined_center", "center_self", "gmf_both"}
    for name, spec in freeze["models"].items():
        assert spec["config"] == asdict(grid()[name])
        assert [(r["seed"], r["epochs"]) for r in spec["runs"]] == [
            (int(row["seed"]), int(row["epoch"])) for row in table if row["variant"] == name
        ]
    assert freeze["gcn_weight"] == 0 and freeze["demo_seed"] == 42


@pytest.fixture
def demo():
    pytest.importorskip("torch_geometric")
    pytest.importorskip("safetensors")
    from ml.scibs_dev import demo

    return demo


def test_keying_and_domain_permutation(demo):
    raw = [v for v in range(1, 7) for _ in range(10)]
    six, items = demo.score_answers(raw)
    assert items[0, :10].tolist() == [1, 1, 1, 7, 1, 1, 7, 1, 1, 1]
    assert six[0].tolist() == pytest.approx([5.2, 4.6, 2.2, 4, 2.8, 3.4])
    assert raw[3] == 1


def test_bad_checkpoint_fails_before_graph_access(tmp_path, demo, monkeypatch):
    bundle = tmp_path / "different"
    bundle.write_bytes(b"bad")
    monkeypatch.setattr(demo, "BUNDLE", bundle)
    monkeypatch.setattr(demo, "graph", lambda: pytest.fail("should not load graph"))
    with pytest.raises(ValueError):
        demo.predictor()


@pytest.fixture
def client():
    calls = []
    with TestClient(
        create_demo(calls.append),
        base_url="http://127.0.0.1:8011",
        headers={"Origin": "http://127.0.0.1:5173"},
    ) as api:
        yield api, calls


def test_local_boundary(client):
    api, calls = client
    body = dict(answers=[4] * 60)
    for headers in ({"Origin": "https://example.org"}, {"Host": "other.example"}):
        assert api.post("/simulate", json=body, headers=headers).status_code in (400, 403)
    assert api.post("/simulate", json=dict(**body, id="sensitive")).json() == {}
    assert api.post("/simulate", content="x" * 1100).status_code == 413
    assert api.post("/simulate", content="text").status_code == 415
    assert not calls
    result = api.post("/simulate", json=body)
    assert result.status_code == 200 and result.headers["cache-control"] == "no-store"
    assert calls == [body["answers"]]


@pytest.mark.parametrize(
    "values", [[1] * 59, [7] * 61, [0] * 60, [8] * 60, [True] * 60, ["5"] * 60]
)
def test_invalid_answers(client, values):
    api, calls = client
    response = api.post("/simulate", json={"answers": values})
    assert response.status_code == 422 and response.json() == {} and not calls
