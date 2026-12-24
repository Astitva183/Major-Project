"""Structural tests independent of local weights."""

import pytest


def test_masked_pooling_and_graph():
    torch = pytest.importorskip("torch")
    from ml.skills.model import Ranker, projection, triples, noise

    torch.manual_seed(21)
    d = dict(
        codes=list(range(3)),
        nodes=[{}, {}],
        train=[[0, 1, 0], [1, 1, 0], [2, 2, 1]],
        reserved=[[0, 2, 1]],
    )
    edges, mask = triples(d)
    n = noise(edges.repeat(50, 1), mask)
    assert not mask[n[:, 0], n[:, 2]].any()
    entity = torch.randn(5, 32)
    model = Ranker(entity, torch.randn(6, 32), *projection(entity, edges, 3))
    trace = {}
    scores = model(torch.tensor([[0, -1], [0, 1]]), trace)
    assert trace["pool"][0, 1] == 0
    assert not trace["messages"][model.present == 0].any()
    fused = torch.cat([trace["gcn"], trace["gmf"]], -1)
    torch.testing.assert_close(model.head(fused).squeeze(-1), scores)
    torch.testing.assert_close(model(torch.tensor([[0]])), scores[:1])
    scores.sum().backward()
    assert model.factor.grad.norm() > 0 and model.reverse.weight.grad.norm() > 0
