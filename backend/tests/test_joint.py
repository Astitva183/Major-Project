"""Public aggregate and synthetic tensor checks. No participant or checkpoint access."""

import json
from collections import Counter
from types import SimpleNamespace

import pytest


@pytest.fixture
def api():
    torch = pytest.importorskip("torch")
    pytest.importorskip("torch_geometric")
    pytest.importorskip("safetensors")
    from ml.joint import model, report, study

    with torch.random.fork_rng():
        torch.manual_seed(18)
        yield torch, model, report, study


def test_projection_uses_direction_scale_and_flags(api):
    _, m, _, _ = api
    graph = SimpleNamespace(
        nodes=[
            dict(uid="o", kind="Occupation", occupation_id="a"),
            dict(uid="c", kind="Skill", name="Writing"),
            dict(uid="i", kind="Interest", name="Social"),
        ],
        relationships=[
            dict(
                source_uid="o",
                target_uid=uid,
                type=m.RELATIONS[r],
                properties=dict(scale_id=s, value=value, recommend_suppress=blocked),
            )
            for uid, r, s, value, blocked in [
                ("c", 2, "IM", 4, False),
                ("i", 0, "OI", 4, False),
                ("i", 0, "OI", 6, True),
                ("c", 2, "LV", 5, False),
                ("c", 2, "IM", 2, False),
            ]
        ],
    )
    assert m.observations(graph, SimpleNamespace(uids=["i", "c"])) == [
        m.Edge("a", 2, 1, 0.8),
        m.Edge("a", 0, 0, 4 / 7),
    ]


def test_swaps_preserve_degree_and_relation(api):
    _, m, _, _ = api
    edges = [m.Edge(str(i), r, i + 20 * r, 0.5 + i / 50) for r in range(2) for i in range(20)]
    changed = m.swap(edges, 481)
    assert changed == m.swap(edges, 481) and set(changed) != set(edges)
    assert Counter((e.job, e.relation, e.weight) for e in edges) == Counter(
        (e.job, e.relation, e.weight) for e in changed
    )
    assert Counter((e.relation, e.concept) for e in changed) == Counter(
        (e.relation, e.concept) for e in edges
    )


def test_normalization_mask_conditioning_and_shared_gradients(api):
    t, m, _, s = api
    edges = [m.Edge("a", 2, 0, 0.6), m.Edge("a", 3, 1, 1), m.Edge("b", 2, 0, 0.8)]
    data = m.panel(edges, ["b", "a"], t.randn(2, 384))
    with pytest.raises(ValueError):
        m.panel(edges, ["unknown"], data.vectors)
    model = m.Joint(data, t.tensor([2.0, 3.0]))
    x = t.randn(3, 12)
    out, student, msg, att, h, g, f, score = model.components(x)
    assert out.shape == (3, 2, 4) and (out.diff(dim=-1) < 0).all()
    assert t.all(att[0, :, 1] == 0)
    t.testing.assert_close(att.sum(-1), t.ones(2, 3))
    assert not t.allclose(h[0, 1], h[1, 1])
    t.testing.assert_close(h[0, 0], msg[0, 0])
    t.testing.assert_close(g, student[:, None] * h)
    t.testing.assert_close(f, student[:, None] * model.factor)
    t.testing.assert_close(score, out.mean(-1))
    s.objective(out, t.tensor([[1.0, 3.0], [2.0, 4.0], [5.0, float("nan")]]), "combined").backward()
    for p in model.parameters():
        assert p.grad is not None and t.isfinite(p.grad).all() and p.grad.norm() > 0
    model.mode = "uniform"
    t.testing.assert_close(model.components(x)[4][:, 1], msg[1].mean(0).expand(3, 32))


@pytest.mark.parametrize(
    "mode,param",
    [("no_weight", "scale"), ("no_relation", "relations"), ("no_semantics", "semantic.weight")],
)
def test_ablations_zero_the_requested_gradient(api, mode, param):
    t, m, _, _ = api
    model = m.Joint(m.graph_free(48), t.ones(48), mode)
    assert sum(p.numel() for p in model.parameters()) == 14548
    model(t.randn(1, 12)).sum().backward()
    assert dict(model.named_parameters())[param].grad.norm() == 0


def test_paired_resampling_preserves_same_students(api):
    t, _, _, s = api
    scores = t.arange(43, dtype=t.float64) / 50
    inputs = {name: [scores - 0.01] * 3 for name in s.DRAWS}
    inputs["joint"] = [scores] * 3
    assert s.contrasts(inputs)["swaps"] == pytest.approx([0.01] * 3)


def test_report_matches_prespecified_arms(api):
    _, _, r, s = api
    d = json.loads((r.ROOT / "aggregate.json").read_text())
    rows = r.groups(d)
    assert len(s.ARMS) == 13
    for arm in s.ARMS:
        assert [x["seed"] for x in rows[arm]] == list(s.SEEDS)
        for x in rows[arm]:
            curve = x["curve"]
            assert len(curve) == min(140, x["epoch"] + 30)
            assert x["epoch"] == 1 + max(range(len(curve)), key=lambda i: curve[i][2])
            assert x["n10"] == pytest.approx(curve[x["epoch"] - 1][2])
    assert all(a["n10"] == b["n10"] for a, b in zip(rows["fusion"], rows["gmf"], strict=True))
    assert r.table(d) == (r.ROOT / "results.md").read_text()
    for name in ("ablations", "curves"):
        assert getattr(r, name)(d) == (r.ROOT / f"{name}.svg").read_bytes()
