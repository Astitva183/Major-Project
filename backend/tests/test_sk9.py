"""Offline decision and ranking checks without private assets."""

import json

import pytest

pytest.importorskip("torch")
np = pytest.importorskip("numpy")

policy = pytest.importorskip("evaluation.sk9.policy")
study = pytest.importorskip("evaluation.sk9.study")


def test_redundancy_cannot_demote_supported_leader_below_unsupported():
    scores = np.array([5.0, 4.0, 3.99, 3.9])
    support = np.array([True, True, False, True])
    sim = np.zeros((4, 4))
    sim[0, 1] = 1.0
    order, cost = policy.rank(scores, support, sim)
    assert order.tolist() == [0, 3, 1, 2]
    assert cost.tolist() == [0, 0.35, 0, 0]
    assert policy.rank(scores, support, sim, 0, True)[0].tolist() == [1, 3]
    assert policy.rank(scores, ~support, sim, 2, True)[0].size == 0
    assert policy.rank(scores, support)[0].tolist() == [0, 1, 2, 3]


def test_confirmed_role_controls_mean_and_frequency(monkeypatch):
    monkeypatch.setattr(policy, "strengths", lambda: {"k": {"a": (0.5, {})}, "d": {"b": (1.0, {})}})
    prep, direction, weighted = policy.channels(
        [("knowledge", "k"), ("career", "d"), ("career", "d")], ["a", "b"]
    )
    assert prep.tolist() == [0.5, 0]
    assert direction.tolist() == [0, 1]
    assert weighted.tolist() == [0, 0.75]
    assert all(v.sum() == 0 for v in policy.channels([], ["a", "b"]))
    assert len(policy.feedback(1, False, ["SQL"])) == 3
    assert policy.feedback(4, True, []) == []


def test_short_constraint_lists_do_not_change_relevance_denominators():
    target = np.array([True, True, False])
    scores = study.metrics(
        np.array([2, 0]), target, np.ones(3), target, np.arange(3), np.eye(3), np.ones(3)
    )
    assert scores[0] == pytest.approx(1 / (1 + np.log2(3)))
    assert scores[2:6] == [0.2, 0.5, 0.5, 1.0]


def test_aggregate_freeze():
    r = json.loads((study.OUT / "results.json").read_text())
    assert study.decision(r["tasks"], r["p95_ms"]) == r["checks"]
    assert {k for k, v in r["checks"].items() if not v} == {"skills", "families"}
    for task, arms in r["tasks"].items():
        for name in ("MMR", "SK4"):
            for key in ("soc", "fold"):
                assert sum(x["n"] for x in arms[name][key].values()) == r["n"]
        assert ("required" in arms) == (not task.startswith("none_"))
