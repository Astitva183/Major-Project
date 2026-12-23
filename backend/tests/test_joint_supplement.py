"""Synthetic and public aggregate checks only."""

import json

import pytest


@pytest.fixture
def api():
    torch = pytest.importorskip("torch")
    pytest.importorskip("torch_geometric")
    pytest.importorskip("safetensors")
    from ml.joint import supplement

    with torch.random.fork_rng():
        yield torch, supplement


def test_degree_message_is_only_standardized_log_degree(api):
    t, s = api
    panel = s.graph_free(48)
    panel.mask[0, 10:] = False
    net = s.degree_model(panel, t.ones(48) * 3)
    assert sum(p.numel() for p in net.parameters() if p.requires_grad) == 2068
    _, _, msg, att, h, *_ = net.components(t.randn(2, 12))
    d = panel.mask.sum(1).float().log1p()
    t.testing.assert_close(h[:, :, 0], ((d - d.mean()) / d.std(correction=0)).expand(2, -1))
    assert not msg[:, :, 1:].any()
    assert not att[0, :, 10:].any()
    assert t.equal(att[:, 0], att[:, 1])


def test_randomization_acceptance_audit(api):
    t, s = api
    from ml.joint.model import Edge

    edges = [Edge(str(i), r, i + 6 * r, 0.5) for r in range(5) for i in range(6)]
    codes = list("012345")
    vectors = t.eye(30)
    real = s.panel(edges, codes, vectors)
    other, record = s.randomized(edges, 481, codes, vectors, real)
    assert record["accepted"] == 300
    assert record["overlap"] < 1
    assert t.equal(real.values, other.values)


def test_paired_summary_preserves_students_and_averages_seeds(api):
    t, s = api
    z = t.arange(1, 6).repeat(3, 3).float()
    z[1, 0] = t.nan
    scores = z.nan_to_num(5)
    row = s.student_metrics(scores, z)
    t.testing.assert_close(row, t.tensor([[1, 1, 0, 0]] * 3, dtype=t.float64))
    base = t.randn(3, 3, 4, dtype=t.float64)
    contrast = base + t.arange(3)[:, None, None]
    result = s.summarize(dict(real=base, control=contrast), z.isfinite().all(1))
    assert result["students"] == 2
    t.testing.assert_close(t.tensor(result["paired"]["control"]), -t.ones(3, 4))


def test_archived_supplement_and_figures(api):
    t, s = api
    from ml.joint import supplement_report as report

    root = s.frozen.DIR
    data = json.loads((root / "supplement.json").read_text())
    assert data["checkpoint"] == s.frozen.LOCK["sha256"]
    assert [d["draw"] for d in data["draws"]] == list(range(481, 501))
    assert data["schedule"] == [[42, 61], [73, 60], [101, 62]]
    assert data["validation"]["students"] == 43
    draws = t.tensor([d["by_seed"] for d in data["draws"]])
    t.testing.assert_close(draws.mean(0), t.tensor(data["by_seed"]["randomized"]))
    for arm, values in data["by_seed"].items():
        t.testing.assert_close(
            t.tensor(values).mean(0), t.tensor(data["validation"]["estimates"][arm][0])
        )
    for path, content in report.render(data).items():
        assert (root / path).read_bytes() == content
