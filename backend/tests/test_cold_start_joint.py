"""Public shapes and fictional invariants. No study input or trained artifact access."""

import pytest


@pytest.fixture
def api():
    torch = pytest.importorskip("torch")
    pytest.importorskip("torch_geometric")
    from ml.cold_start import study

    with torch.random.fork_rng():
        torch.manual_seed(53)
        yield torch, study


def test_partition_and_no_label_access(api):
    t, s = api
    codes = [f"code{i:02}" for i in range(48)]
    counts = [0] * 48
    for seen, held in s.folds(codes):
        assert len(seen) == 40 and len(held) == 8 and set(seen).isdisjoint(held)
        for i in held:
            counts[i] += 1

        class Exclusive:
            def __getitem__(self, i, allowed=seen):
                if i not in allowed:
                    raise AssertionError("Excluded rating was accessed")
                return i

        rows = [([1.0] * 6, Exclusive())]
        assert s.columns(rows, seen).tolist() == [seen]
        assert s.features(rows).shape == (1, 6)
    assert counts == [1] * 48


def test_variable_jobs_mask_and_gradients(api):
    t, s = api
    from ml.joint.model import Edge

    edges = [
        Edge("a", 0, 0, 0.3),
        Edge("b", 1, 1, 0.7),
        Edge("b", 2, 2, 0.8),
        Edge("new", 3, 3, 0.9),
    ]
    data = s.panel(edges, ["a", "b", "new"], t.randn(4, 384))
    train = s.select(data, [0, 1])
    assert train.vectors.shape == (3, 384)
    model = s.InductiveJoint()
    x = t.randn(3, 12)
    p = model.components(x, train)
    assert p.joined.shape == (3, 2, 64)
    assert p.attention.shape == (2, 3, 2)
    assert p.attention[0, :, 1].eq(0).all()
    assert (p.cuts.diff() > 0).all()
    t.testing.assert_close(p.attention.sum(-1), t.ones(2, 3))
    assert not t.equal(p.attention[1, 0], p.attention[1, 1])
    assert sum(v.numel() for v in model.parameters()) == 14020
    y = t.tensor([[2.0, 4.0], [1.0, 2.0], [4.0, 3.0]])
    s.objective(p.logits, y, "combined").backward()
    for param in model.parameters():
        assert param.grad.isfinite().all() and param.grad.norm() > 0
    assert model.relations.grad[3].eq(0).all()
    new = model(x, s.select(data, [2]))
    assert new.shape == (3, 1, 4)
    t.testing.assert_close(new, model(x, s.select(data, [2, 0]))[:, :1])
    train.mask[0] = False
    with pytest.raises(ValueError):
        model(x, train)


def test_excluded_ratings_do_not_change_loss_or_gradient(api):
    t, s = api
    model = s.InductiveJoint()
    x = t.randn(4, 12)
    data = s.singleton(t.randn(40, 384))

    def backward(value):
        rows = [(None, [1, 2, 3, 4, 5] * 8 + [value] * 8)] * 4
        y = s.columns(rows, list(range(40)))
        model.zero_grad()
        loss = s.objective(model(x, data), y, "combined")
        loss.backward()
        return [loss.detach(), *(p.grad.clone() for p in model.parameters())]

    assert all(t.equal(a, b) for a, b in zip(backward(1), backward(5), strict=True))


def test_scoring_missingness_ties_and_paired_resampling(api):
    _, s = api
    import numpy as np

    truth = np.array(
        [[5.0, 4.0, 3.0, 2.0, 1.0, np.nan, 1.0, 1.0], [1.0] * 8, [3.0] * 4 + [np.nan] * 4]
    )
    scores = s.student(np.ones_like(truth), truth)
    assert np.allclose(scores[0], [1, 1, 10 / 7, (30 / 7) ** 0.5])
    assert np.isnan(scores[1:, :2]).all() and scores[2, 2] == 2
    block = np.broadcast_to(scores, (6, 3, 4))
    results = s.summarize({"graph": block, "control": block - 0.01})
    assert results["omitted"] > 0
    assert np.allclose(results["paired"]["control"]["student"], 0.01)
    assert np.allclose(results["paired"]["control"]["crossed"], 0.01)


def test_recorded_design_and_metrics(api):
    import json
    from itertools import product

    import numpy as np

    from ml.cold_start.report import ROOT

    _, s = api
    a = json.loads((ROOT / "aggregate.json").read_text())
    assert a["plan"] == "9c25ac7" and a["development"] == s.DEVELOPMENT
    assert a["meta"]["generation"] == s.GENERATION
    assert a["meta"]["vector_digest"] == s.VECTOR_HASH
    codes = sorted(c for row in a["assignments"] for c in row["held"])
    for (_, held), row in zip(s.folds(codes), a["assignments"], strict=True):
        assert [codes[i] for i in held] == row["held"]
    assert sum(row["observed"] for row in a["assignments"]) == 2056
    assert sum(row["train_ratings"] for row in a["assignments"]) == 9763 * 5
    assert len(a["records"]) == 126
    assert {(r["fold"], r["arm"], r["seed"]) for r in a["records"]} == set(
        product(range(1, 7), s.ARMS, (17, 29, 53))
    )
    for r in a["records"]:
        assert len(r["curve"]) == 50 and np.isfinite(r["curve"]).all()
        assert all(0 < x < float("inf") for x in r["gradient"].values())
    summary = a["summary"]
    assert summary["omitted"] == 0
    folds = summary["fold_means"]
    np.testing.assert_allclose(
        folds["randomized"], np.mean([folds[f"swap{i}"] for i in s.DRAWS], axis=0)
    )
    for arm, rows in folds.items():
        for mode in ("student", "crossed"):
            np.testing.assert_allclose(
                np.mean(rows, axis=0), np.array(summary["estimates"][arm][mode])[:, 0]
            )
            if arm != "graph":
                np.testing.assert_allclose(
                    np.mean(np.array(folds["graph"]) - rows, axis=0),
                    np.array(summary["paired"][arm][mode])[:, 0],
                )


def test_fictional_arithmetic_and_reports():
    import json
    import math
    import xml.etree.ElementTree as et

    from ml.cold_start.report import ROOT, figure, tables

    a = json.loads((ROOT / "aggregate.json").read_text())
    t = a["trace"]
    assert t["message"] == pytest.approx(t["projected"] + t["relation_offset"] + t["scaled"])
    assert t["products"] == pytest.approx([t["student"][0] * t[k] for k in ("context", "factor")])
    assert t["score"] == pytest.approx(sum(t["terms"]) + t["bias"])
    tails = [1 / (1 + math.exp(c - t["score"])) for c in t["cuts"]]
    assert t["tails"] == pytest.approx(tails)
    assert next(y for code, _, y in t["ranking"] if code == t["code"]) == pytest.approx(
        1 + sum(tails)
    )
    assert t["supported"] + t["empty"] == 1016 and t["supported"] - t["outside"] == 48
    assert tables(a) == (ROOT / "results.md").read_text()
    assert figure(a) == (ROOT / "comparison.svg").read_text()
    et.fromstring(figure(a))


def test_inductive_combined_gradient_by_finite_difference(api):
    """Fictional directional derivative for every parameter block, no optimizer."""
    t, s = api
    from ml.joint.model import Edge

    data = s.panel(
        [Edge("a", 0, 0, 0.6), Edge("a", 1, 1, 0.9), Edge("b", 2, 2, 0.7)],
        ["a", "b"],
        t.randn(3, 384, dtype=t.double),
    )
    data.values = data.values.double()
    x = t.randn(2, 12, dtype=t.double)
    y = t.tensor([[5.0, 2.0], [1.0, 3.0]])
    net = s.InductiveJoint().double()
    params = dict(net.named_parameters())

    def reference(state):
        # Production BCE uses float32 targets. Evaluate the equivalent likelihood
        # independently in float64 so subtraction retains the small perturbations.
        logits = t.func.functional_call(net, state, (x, data))
        positive = y[..., None] > t.arange(1, 5)
        ordinal = t.logaddexp(t.zeros_like(logits), t.where(positive, -logits, logits)).mean()
        margin = logits[:, 0, 0] - logits[:, 1, 0]
        pair = t.logaddexp(t.zeros_like(margin), t.stack([-margin[0], margin[1]])).mean()
        return (ordinal + pair) / 2

    actual = s.objective(net(x, data), y, "combined")
    t.testing.assert_close(actual, reference(params), rtol=1e-7, atol=1e-8)
    actual.backward()
    with t.no_grad():
        for name, p in params.items():
            direction = t.randn_like(p)
            direction /= direction.norm()
            step = 1e-5 * direction
            positive = reference({**params, name: p + step})
            negative = reference({**params, name: p - step})
            numeric = (positive - negative) / 2e-5
            t.testing.assert_close(numeric, (p.grad * direction).sum(), rtol=1e-5, atol=1e-8)
