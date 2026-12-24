"""CC-SK5 regression checks with public records and tensor fixtures only."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest


def test_recorded_decision_and_lock():
    from ml.sk2.source import sha

    base = Path(__file__).resolve().parents[2] / "docs/skill_model/sk5"
    z = json.loads((base / "results.json").read_bytes())
    lock = json.loads((base / "lock.json").read_bytes())
    meta = json.loads((base / "projection.json").read_bytes())
    assert sha(base / "lock.json") == z["lock"]
    assert sha(base / "projection.json") == lock["projection"]
    assert sha(base / "protocol.md") == meta["protocol"]
    assert max(range(4), key=lambda i: lock["runs"][i]["mrr"]) == lock["selected"]
    chosen = lock["runs"][lock["selected"]]
    assert chosen["file"] == z["selected"] + ".safetensors"
    assert len(lock["runs"]) == 15 and len(z["pairs"]) == 7
    assert not z["checks"]["mrr"] and z["checks"]["branches"]
    assert z["full"][z["selected"]]["delta"]["ci"][0][1] < 0


def test_explicit_roles():
    pytest.importorskip("torch")
    from ml.sk5.walk import confirmed

    item = dict(key="K", name="Physics", role="field", confirmed=True)
    items = [item, item, dict(item, role="career"), dict(item, role="unknown")]
    nodes = {"K": dict(name="Physics")}
    assert [x.tolist() for x in confirmed(items, ["K"], nodes)] == [[[0, 0]], [[0, 1]]]
    for bad in [dict(item, confirmed=False), dict(item, name="Other"), dict(item, key="X")]:
        assert confirmed([bad], ["K"], nodes)[0].item() == -1


def test_filtered_contrasts(monkeypatch):
    torch = pytest.importorskip("torch")
    from ml.sk5 import prepare

    monkeypatch.setattr(prepare, "J", 3)
    mask = torch.tensor([[True, False], [True, True], [False, True]])
    edges = torch.tensor([[0, 1, 0], [2, 2, 1]])
    assert prepare.corrupt(edges, mask, 4).tolist() == [[2] * 4, [0] * 4]


def test_shared_neural_path(monkeypatch):
    torch = pytest.importorskip("torch")
    from ml.sk3.model import Evidence
    from ml.sk5 import model

    monkeypatch.setattr(model, "J", 3)
    monkeypatch.setattr(model, "D", 2)
    with torch.random.fork_rng():
        torch.manual_seed(13)
        ev = Evidence(3, torch.tensor([0, 1]), torch.tensor([[0, 1], [0, 1]]), torch.ones(2))
        graph = dict(
            edges=torch.tensor([[0, 2, 3], [0, 6, 5], [1, 7, 6], [2, 5, 4]]), ctx=torch.eye(2, 3)
        )
        m = model.Joint(
            "evidence",
            dict(e=torch.randn(7, 32), r=torch.randn(8, 32)),
            graph,
            SimpleNamespace(head=SimpleNamespace(raw=torch.zeros(7)), evidence=ev),
        )
        x = torch.tensor([[0, -1], [0, -1], [1, -1]])
        c = torch.tensor([[0, -1], [-1, 1], [0, -1]])
        t = {}
        s = m(x, c, t)
        torch.testing.assert_close(m(x[:, :1], c), s)
        torch.testing.assert_close(t["weights"].sum(-1), torch.ones_like(s))
        assert not t["weights"][:, ~m.present].any()
        for key in ["gcn", "gmf", "student", "weights"]:
            assert not torch.equal(t[key][0], t[key][1])
            assert not torch.equal(t[key][0], t[key][2])
        torch.testing.assert_close(t["graph"], t["gcn"] @ m.head[0])
        torch.testing.assert_close(t["mf"], t["gmf"] @ m.head[1])
        torch.nn.functional.cross_entropy(s, torch.arange(3)).backward()
        for p in (m.factor, m.relation, m.message.weight, m.context.weight, m.skill.weight, m.raw):
            assert p.grad.norm() > 0
        assert (m.head.grad.norm(dim=1) > 0).all()
