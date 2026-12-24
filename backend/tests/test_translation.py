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


def test_reject_sorted_but_substituted_occupation(monkeypatch):
    from ml.joint import kg_frozen

    codes = ["11-1011.00", *kg_frozen.LOCK["codes"][1:]]
    assert len(codes) == 48 and codes == sorted(set(codes))
    monkeypatch.setitem(kg_frozen.LOCK, "codes", codes)
    with pytest.raises(ValueError, match="Panel mismatch"):
        kg_frozen.read_bundle()


def test_skipgram_scalar_likelihood_and_repeated_noise_gradient():
    import math

    w = torch.tensor([[2.0], [-3.0]], dtype=torch.double, requires_grad=True)
    ctx = torch.tensor([[0.25], [-0.5]], dtype=torch.double, requires_grad=True)
    batch = torch.tensor([[0, 1], [1, 0]])
    negatives = torch.tensor([[0] * 5, [1] * 5])
    loss = tr.skipgram_loss(w, ctx, batch, negatives)
    reference = sum(math.log1p(math.exp(v)) for v in [1.0, 0.75] + [0.5] * 5 + [1.5] * 5) / 2
    assert loss.item() == pytest.approx(reference)
    loss.backward()
    assert w.grad[0, 0].item() == pytest.approx(
        (0.5 / (1 + math.exp(-1)) + 1.25 / (1 + math.exp(-0.5))) / 2
    )
    assert ctx.grad[0, 0].item() == pytest.approx(
        (3 / (1 + math.exp(-0.75)) + 10 / (1 + math.exp(-0.5))) / 2
    )


@pytest.mark.parametrize("arm", ["joint", "weighted", "generated"])
def test_joint_end_to_end_loss_jacobian(arm):
    """Contrast production autograd with an independent double-precision scalar objective."""
    from ml.joint.kgcn import MODES, KGJoint, sample
    from ml.joint.model import Edge, Joint, panel
    from ml.scibs_dev.network import objective

    with torch.random.fork_rng():
        torch.manual_seed(386)
        edges = [(0, 0, 2), (0, 1, 3), (1, 1, 2), (1, 2, 4)]
        means = torch.tensor([3.0, 3.0])
        if arm == "joint":
            graph = panel(
                [Edge(str(i), r, j, 0.8) for i, r, j in edges],
                ["0", "1"],
                torch.randn(5, 384, dtype=torch.double),
            )
            net = Joint(graph, means).double()
        else:
            g, nodes = sample(edges, [0, 1], k=2)
            g["entities"] = torch.randn(len(nodes), 32)
            net = KGJoint(g, torch.randn(5, 32), means, *MODES[arm]).double()
        x = torch.randn(3, 12, dtype=torch.double)
        y = torch.tensor([[5.0, 2.0], [1.0, 3.0], [float("nan"), 4.0]])
        state = dict(net.named_parameters())

        def reference(params):
            z = torch.func.functional_call(net, params, (x,))
            obs = y.isfinite()
            sign = torch.where(y[obs][:, None] > torch.arange(1, 5), -1, 1)
            ordinal = torch.logaddexp(torch.zeros_like(z[obs]), sign * z[obs]).mean()
            margins = torch.stack([z[0, 1, 0] - z[0, 0, 0], z[1, 0, 0] - z[1, 1, 0]])
            pair = torch.logaddexp(torch.zeros_like(margins), margins).mean()
            return (ordinal + pair) / 2

        loss = objective(net(x), y, "combined")
        torch.testing.assert_close(loss, reference(state), atol=1e-7, rtol=0)
        loss.backward()
        with torch.no_grad():
            for name, p in state.items():
                direction = torch.randn_like(p)
                direction /= direction.norm()
                step = 1e-5 * direction
                difference = reference({**state, name: p + step}) - reference(
                    {**state, name: p - step}
                )
                torch.testing.assert_close(
                    difference / 2e-5, (direction * p.grad).sum(), atol=1e-8, rtol=1e-5
                )
