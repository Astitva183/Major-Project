"""No private artifacts, network or training needed."""

import pytest

from backend.app.services.context_graph import zone_reference


def test_reference_identity():
    row = {"label_row": 5}
    name = "Job Zone Five: Extensive Preparation Needed"
    ref = zone_reference(row, {"name": name})
    assert ref["training"] and ref["experience"] and ref["education"]
    with pytest.raises(ValueError):
        zone_reference(row, {"name": "Wrong group"})


def test_score_reconstruction_and_fail_closed():
    torch = pytest.importorskip("torch")
    from backend.app.services.ranking.inspection import decompose
    from backend.app.services.ranking.learned import ModelUnavailable
    from ml.sk3.model import Evidence, Head
    from ml.sk3.model import Ranker as Full
    from ml.skills.model import Ranker

    with torch.random.fork_rng():
        torch.manual_seed(12)
        neural = Ranker(
            torch.randn(6, 32), torch.randn(6, 32), torch.randn(4, 6, 64), torch.ones(4, 6)
        )
        ev = Evidence(
            4, torch.tensor([0, 1]), torch.tensor([[1, 2], [0, 1]]), torch.tensor([0.8, 0.0])
        )
        model = Full(neural, ev, Head(True))
        x = torch.tensor([[0, 1]])
        t = {}
        base = model(x, t)
        assert torch.equal(model(x), base)
        args = (model, t, [dict(uid="one"), dict(uid="two")], [0, 1], "job", 1, 4.0)
        score = base[0, 1].item() + 4.0
        row = decompose(*args, score)
        assert sum(row.attention.values()) == pytest.approx(1)
        assert len(row.student) == len(row.neighborhood) == len(row.root) == 32
        assert row.gcn + row.gmf == pytest.approx(row.raw, abs=1e-6)
        assert row.evidence == pytest.approx(t["bonus"][0, 1].item(), abs=1e-6)
        assert row.reconstructed == pytest.approx(score, abs=1e-5)
        with pytest.raises(ModelUnavailable):
            decompose(*args, score + 1)
