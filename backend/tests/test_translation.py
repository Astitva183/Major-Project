"""Synthetic link ranking, propagation and training invariants. No SCIBS files."""

import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("torch_geometric")
tr = pytest.importorskip("ml.joint.translation")


def test_link_isolation_and_corruption():
    rows = [(a, 0, b) for a in range(4) for b in range(4, 7)]
    parts = tr.split(rows, 2)
    assert parts == tr.split(rows[::-1], 2)
    assert len(set(parts["train"])) == 8
    assert sorted(sum(parts.values(), [])) == rows
    assert {h for h, r, t in parts["train"]} == set(range(4))
    subset = [(0, 0, 4), (1, 0, 5), (2, 1, 5)]
    neg = tr.corrupt(torch.tensor(subset * 20), tr.known(subset, 4, 7))
    assert all(tuple(r) not in subset for r in neg.tolist())


def test_filtered_two_directions():
    # A second true head and tail outrank the query but must be removed.
    e = torch.tensor([[0.0], [1.0], [11.0], [10.0], [30.0]])
    rel = torch.tensor([[10.0]])
    rows = [(0, 0, 2), (1, 0, 2), (0, 0, 3)]
    result = tr.filtered(rows[:1], e, rel, tr.known(rows, 2, 5))
    assert result["both"] == dict(queries=2, hits1=1.0, hits10=1.0, mrr=1.0)
    result = tr.filtered(rows[:1], e, rel, tr.known(rows[:1], 2, 5))
    assert result["both"]["mrr"] == 0.5
    result = tr.filtered(
        rows[:1], torch.zeros_like(e), torch.zeros_like(rel), tr.known(rows[:1], 2, 5)
    )
    assert result["both"]["mrr"] == pytest.approx(1 / 3)


def test_private_output_never_overwrites(tmp_path):
    path = tmp_path / "output"
    tr.private_write(path, b"check")
    with pytest.raises(FileExistsError):
        tr.private_write(path, b"other")
    assert path.read_bytes() == b"check"


@pytest.mark.parametrize("mode", ["sum", "concat", "neighbor", "weighted", "generated", "one"])
def test_equations(mode):
    from ml.joint.kgcn import MODES, KGJoint, sample
    from ml.scibs_dev.network import objective

    torch.manual_seed(404)
    triples = [(0, 0, 2), (0, 1, 3), (1, 1, 2), (1, 2, 4)]
    opts = MODES[mode]
    g, nodes = sample(triples, [0, 1], opts[1], k=2)
    e = torch.randn(5, 32)
    g["entities"] = e[nodes]
    net = KGJoint(g, torch.randn(5, 32), torch.tensor([2.0, 3.0]), *opts)
    x = torch.randn(3, 12)
    logits, p, trace, a, b, joined, score, cuts = net.components(x)
    assert logits.shape == (3, 2, 4) and (cuts.diff() > 0).all()
    for _, alpha, _, _ in trace:
        torch.testing.assert_close(alpha.sum(-1), torch.ones_like(alpha[..., 0]))
    weights = (net.relations[g["rel0"][0] - 1] @ p[0]).softmax(0)
    torch.testing.assert_close(weights, trace[-1][1][0, 0])
    first = trace[0][3][0] if len(trace) == 2 else g["entities"]
    mean = weights @ first[g["idx0"][0]]
    torch.testing.assert_close(mean, trace[-1][2][0, 0])
    combine = {"sum": first[0] + mean, "neighbor": mean, "concat": torch.cat([first[0], mean])}
    torch.testing.assert_close(a[0, 0], p[0] * net.layers[-1](combine[opts[0]]).sigmoid())
    torch.testing.assert_close(joined, (a + b) / 2 if mode == "weighted" else torch.cat([a, b], -1))
    objective(logits, torch.tensor([[1.0, 3.0], [4.0, 2.0], [3.0, 5.0]]), "combined").backward()
    for v in net.parameters():
        assert torch.isfinite(v.grad).all() and v.grad.norm() > 0
    if mode == "generated":
        assert net.factor is net.bias is None
        other, nodes = sample(triples + [(5, 2, 3)], [5], k=2)
        other["entities"] = torch.randn(6, 32)[nodes]
        assert net(x, other).shape == (3, 1, 4)


def test_locked_comparison():
    import json
    import xml.etree.ElementTree as et

    from ml.joint import kg_report
    from ml.joint.kgcn import MODES, SERVED

    d = json.loads((tr.DOC / "results.json").read_bytes())
    links = json.loads((tr.DOC / "links.json").read_bytes())
    assert len(d["records"]) == 36 and d["summary"]["students"] == 43
    for arm in ["joint", "gcn", "gmf", *MODES]:
        runs = [r for r in d["records"] if r["arm"] == arm]
        assert [r["seed"] for r in runs] == [42, 73, 101]
        assert all(len(r["curve"]) == 50 for r in runs)
        scores = torch.tensor([r["metrics"] for r in runs], dtype=torch.double)
        assert scores.mean(0).tolist() == pytest.approx(d["summary"]["estimates"][arm][0])
    for arm in SERVED:
        sample = d["examples"][arm]
        for layer in sample["layers"]:
            assert torch.tensor(layer["energy"]).softmax(0).tolist() == pytest.approx(
                layer["alpha"]
            )
        assert sample["linear"] + sample["offset"] == pytest.approx(sample["score"], abs=1e-6)
        assert 1 + sum(sample["tails"]) == pytest.approx(sample["rating"])
    svg = kg_report.curves(links, d["records"])
    et.fromstring(svg)
    assert svg == (tr.DOC / "loss.svg").read_text()
    assert kg_report.tables(links, d) == (tr.DOC / "results.md").read_text()


def test_kg_checkpoint_failure(tmp_path, monkeypatch):
    from backend.app.services.ranking.learned import ModelUnavailable, infer_joint
    from ml.joint import kg_frozen

    bundle = tmp_path / "bundle"
    monkeypatch.setattr(kg_frozen, "BUNDLE", bundle)
    for corrupt in [False, True]:
        if corrupt:
            tr.private_write(bundle, b"bad")
        with pytest.raises(ModelUnavailable):
            infer_joint("joint_kg_sum", [4] * 60, kg_frozen.LOCK["catalogue_generation"])


def test_transe_active_margin_subgradient():
    entities = torch.tensor([[0.0, 0.0], [2.0, 2.0], [0.5, 0.5]], requires_grad=True)
    relations = torch.tensor([[1.0, 1.0]], requires_grad=True)
    positive, negative = tr.distance(entities, relations, torch.tensor([[0, 0, 1], [0, 0, 2]]))
    loss = (1 + positive - negative).relu()
    assert loss.item() == 2.0
    loss.backward()
    torch.testing.assert_close(relations.grad, torch.tensor([[-2.0, -2.0]]))
    torch.testing.assert_close(entities.grad, torch.tensor([[-2.0, -2.0], [1.0, 1.0], [1.0, 1.0]]))
