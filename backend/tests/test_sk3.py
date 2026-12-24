"""Public aggregate checks and small synthetic algebra fixtures only."""

import json

import pytest

torch = pytest.importorskip("torch")


def fixture():
    from ml.sk3.model import Evidence

    # j0 and j1 share a skill. Only j0 has the software example.
    return Evidence(
        3,
        torch.tensor([0, 1, 2]),
        torch.tensor([[0, 1, 0, 2], [0, 0, 1, 2]]),
        torch.tensor([0.8, 0.6, 0.0, 0.0]),
    )


def test_support_and_importance():
    ev = fixture()
    a = ev(torch.tensor([[0, 1, -1]]))[0]
    assert a[0].tolist()[:5] == [1.0, 1.0, 0.5, 0.5, 0.0]
    assert a[0, 5].item() == pytest.approx(0.4)
    assert a[1, 1] < a[1, 0] == 0.5
    assert a[0, 6] < a[0, 0]
    assert not a[2].any()
    torch.testing.assert_close(a, ev(torch.tensor([[1, 0]]))[0])


def test_evidence_ranker_roundtrip():
    from ml.sk3.model import Head, Ranker, restore, standardize
    from ml.skills.model import Ranker as Joint

    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(88)
        neural = Joint(
            torch.randn(6, 32), torch.randn(6, 32), torch.randn(3, 6, 64), torch.ones(3, 6)
        )
        model = Ranker(neural, fixture(), Head(True))
        t = {}
        x = torch.tensor([[1, 0], [0, 2]])
        scores = model(x, t)
        assert (t["bonus"] >= 0).all()
        assert t["bonus"][0, 2] == 0
        for name in ("gcn", "gmf", "student"):
            assert not torch.equal(t[name][0], t[name][1])
        scores[:, 0].sum().backward()
        for p in (
            neural.relation,
            neural.factor,
            neural.project.weight,
            model.head.raw,
            model.head.gate.weight,
        ):
            assert p.grad.norm() > 0
        assert torch.equal(scores, restore(model.state_dict())(x))
        assert torch.isfinite(standardize(torch.ones(1, 3))).all()


def test_selection_and_gates():
    from ml.sk3.data import DOC, sha
    from ml.sk3.report import gate

    lock = json.loads((DOC / "lock.json").read_bytes())
    for k, file in [
        ("profiles", "profiles.json"),
        ("protocol", "protocol.md"),
        ("audit", "audit.json"),
    ]:
        assert sha(DOC / file) == lock[k]
    arms = lock["arms"]
    selected = max(arms.values(), key=lambda a: sum(r["validation"] for r in a))
    assert max(selected, key=lambda r: r["validation"])["name"] == lock["selected"]
    results = json.loads((DOC / "results.json").read_bytes())
    assert results["checks"] == gate(results) and all(results["checks"].values())
    totals = json.loads((DOC / "cases.json").read_bytes())["totals"]
    assert all(row["SK3"] >= row["SK1"] for row in totals.values())


def test_shortlist_keeps_rare_support_and_neural():
    from ml.sk3.report import candidates

    s = torch.arange(200.0).view(1, -1)
    count = torch.ones_like(s)
    rare = torch.zeros_like(s, dtype=torch.bool)
    rare[0, 90] = True
    mask = candidates(count, rare, s, s)
    assert mask[0, 90] and mask[0, -1] and not mask[0, 91]
