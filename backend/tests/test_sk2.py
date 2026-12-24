"""Synthetic kernel checks and aggregate-only decision checks. No corpus or model access."""

import json

import pytest
import torch

from ml.sk2.evaluate import decision, metrics
from ml.sk2.fit import objective, verify, xy
from ml.sk2.model import SCREEN, build, restore
from ml.sk2.source import DOC, sha
from ml.sk2.split import Block


def test_cross_split_near_duplicate_rules():
    b = Block()
    b.extend([(0, [1, 2, 3]), (1, [4, 5, 6, 7, 8, 9])])
    assert not b.accepts([1, 2, 4])
    assert not b.accepts([1, 2, 3, 4, 5, 6])
    assert not b.accepts([4, 5, 6, 7, 8, 10, 11, 12, 13])
    assert b.accepts([1, 2, 4, 5, 6, 7])


@pytest.mark.parametrize("name", SCREEN)
def test_kernel(name):
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(125)
        edges = torch.tensor([[j, t, 18 + t] for j in range(18) for t in range(j % 5 + 2)])
        model = build(torch.randn(24, 32), torch.randn(6, 32), edges, 18, name, "joint", 42)
        x, y = xy([(0, [0, 1]), (1, [1, 2, 3])])
        objective(model(x), y, name).backward()
        for p in [model.project.weight, model.relation, model.factor, model.forward_map.weight]:
            assert p.grad.norm() > 0
        with torch.no_grad():
            model.eval()
            t = {"full": True}
            scores = model(x, t)
            torch.testing.assert_close(t["weights"].sum(2), torch.ones(2, 18))
            assert t["pool"][0, 2] == 0
            torch.testing.assert_close(model(torch.tensor([[1, 0]]))[0], scores[0])
            assert torch.equal(restore(model.state_dict(), name, "joint")(x), scores)
            verify(model, x)


def test_locked_decision():
    lock = json.loads((DOC / "lock.json").read_bytes())
    assert sha(DOC / "protocol.md") == lock["protocol"] and sha(DOC / "audit.json") == lock["split"]
    report = json.loads((DOC / "results.json").read_bytes())
    assert decision(report, lock) == report["checks"]
    assert not report["checks"]["paired"]
    assert not report["checks"]["standalone"]
    assert not report["checks"]["groups"]
    assert metrics(torch.zeros(1, 12), torch.tensor([5]))[0, [1, 4, 6]].tolist() == [
        0.0,
        1.0,
        1 / 6,
    ]
