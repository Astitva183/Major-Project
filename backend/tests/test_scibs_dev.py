"""Numerical and isolation checks only. No private files or training."""

from dataclasses import replace
from types import SimpleNamespace

import pytest


@pytest.fixture
def dev():
    torch = pytest.importorskip("torch")
    pytest.importorskip("torch_geometric")
    from ml.scibs_dev import data, experiment, network

    return torch, data, experiment, network


def test_projection_requires_unambiguous_items(dev):
    _, data, _, _ = dev
    assert data.align([1, 1, 2], [1, 2], ["a", "a", "b"]) == ["a", "b"]
    with pytest.raises(ValueError):
        data.align([1, 1, 2], [1, 2], ["a", "z", "b"])
    with pytest.raises(ValueError):
        data.align([1, 2, 3], [1, 2], ["a", "b", "c"])


def test_development_boundary(dev, monkeypatch):
    _, data, _, _ = dev
    paths = []

    def fake(path):
        paths.append(path.name)
        return b"changed"

    monkeypatch.setattr(data, "read", fake)
    with pytest.raises(ValueError):
        data.development()
    assert paths == ["development.json"]


def test_training_only_scaling(dev):
    torch, data, _, _ = dev
    t = [([n] * 6, [1]) for n in (1, 3)]
    a, _, _, _ = data.features(t, [([7] * 6, [2])], [[n] * 60 for n in (1, 3, 7)])
    assert torch.equal(a["items"][1][0, :60], torch.full((60,), 5.0))
    assert a["both"][0].shape == (2, 132)


def test_ablation_and_cache(dev):
    torch, _, exp, n = dev
    graph = SimpleNamespace(
        x=torch.eye(4),
        occupation_indices=torch.arange(2),
        edge_index=torch.tensor([[0, 2, 1, 3], [2, 0, 3, 1]]),
    )
    a = n.adjacency(graph)
    x = torch.ones(3, 12)
    base = exp.grid()["full"]
    assert replace(base, graph="self") == exp.grid()["graph_free"]
    for mode in ["public", "self", "shuffle", "rewire", "no_semantics"]:
        inp = n.public_inputs(graph, a, torch.arange(2), mode)
        model = n.Model(base, 12, inp, torch.tensor([2.0, 3.0])).eval()
        original = model(x).detach()
        cached = n.scorer(model)
        assert torch.equal(original, cached(x))
        with torch.no_grad():
            model.head.bias.add_(1)
        assert torch.equal(original, cached(x))
        assert not torch.equal(original, model(x))


def test_fusion_skips_unused_branch(dev):
    torch, _, _, n = dev

    def used():
        return torch.zeros(1, 2, 4)

    def unused():
        pytest.fail("unused branch evaluated")

    assert torch.equal(n.blend(used, unused, 1, "logits"), n.blend(unused, used, 0, "ratings"))


def test_pairwise_masks_and_ranking(dev):
    torch, _, _, n = dev
    y = torch.tensor([[5.0, 1.0, float("nan"), 1.0]])
    logits = torch.tensor([[[2.0] * 4, [-2.0] * 4, [8.0] * 4, [-2.0] * 4]])
    assert n.objective(logits, y, "pair") == n.objective(logits[:, :2], y[:, :2], "pair")
    assert n.objective(logits, y, "combined") < n.objective(-logits, y, "combined")
    assert n.ndcg(logits.mean(-1), y, 2) == 1
    assert n.ndcg(-logits.mean(-1), y, 2) == 0


def test_consistency_with_frozen_metric_definition(dev):
    torch, _, _, n = dev
    from ml.scibs.report import student

    pred = [2.0, 1.0, 1.0, 1.0, 5.0, 4.0, 2.0, 1.0, 3.0, 1.0, 1.0]
    obs = [3.0, float("nan"), 4.0, 5.0, 2.0, 3.0, 2.0, 1.0, 4.0, 1.0, 1.0]
    old = student(pred, obs)
    new = n.metrics(torch.tensor([pred]), torch.tensor([obs]))
    for key, name in [("ndcg@5", "n5"), ("ndcg@10", "n10"), ("mae", "mae"), ("rmse", "rmse")]:
        assert new[name] == pytest.approx(old[key])


def test_centered_control_is_matched(dev):
    _, _, experiment, _ = dev
    configs = experiment.grid()
    for mode in ("self", "shuffle", "no_semantics", "rewire"):
        assert configs[f"center_{mode}"] == replace(configs["combined_center"], graph=mode)
