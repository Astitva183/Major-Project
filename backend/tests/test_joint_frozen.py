"""Freeze consistency, inference isolation and numerical derivatives. No private inputs."""

import json

import pytest


@pytest.fixture
def frozen():
    torch = pytest.importorskip("torch")
    pytest.importorskip("safetensors")
    from ml.joint import frozen

    with torch.random.fork_rng():
        torch.manual_seed(42)
        yield frozen


def test_freeze_matches_preselected_only(frozen):
    raw = (frozen.DIR / "aggregate.json").read_bytes()
    assert frozen.digest(raw) == frozen.LOCK["aggregate"]
    record = json.loads(raw)
    report = json.loads((frozen.DIR / "gradients.json").read_text())
    assert len(report) == len(frozen.LOCK["runs"]) == 6
    for run in frozen.LOCK["runs"]:
        kind = run["objective"]
        arm = "joint" if kind == "ordinal" else kind
        (row,) = [r for r in record["runs"] if r["name"] == arm and r["seed"] == run["seed"]]
        assert row["epoch"] == run["epochs"]
        assert row["parameters"] == frozen.LOCK["parameters"]
        diagnostic = report[f"{kind}.{run['seed']}"]
        assert min(diagnostic["norms"].values()) > 0
        assert diagnostic["loss"] == pytest.approx(
            diagnostic["ordinal"]
            if kind == "ordinal"
            else (diagnostic["ordinal"] + diagnostic["pair"]) / 2
        )


def test_inference_does_not_build(frozen, tmp_path, monkeypatch):
    from ml.joint.model import Joint, graph_free
    from ml.joint.trace import trace

    t = frozen.torch
    data = graph_free(48)
    data.vectors = data.vectors[:126].clone()
    data.ids.remainder_(126)
    model = Joint(data, t.ones(48))
    idx = dict(
        codes=["15-2021.00"] + [str(i) for i in range(47)],
        names=["test"] * 1920,
        titles=["test"] * 48,
    )
    state = {**vars(data), "mu": t.zeros(6), "sd": t.ones(6), "index": frozen.pack_text(idx)}
    state.update({f"ordinal.42.{k}": v for k, v in model.state_dict().items()})
    payload = frozen.save(state)
    bundle = tmp_path / "bundle"
    bundle.write_bytes(payload)
    bundle.chmod(0o600)
    monkeypatch.setattr(frozen, "BUNDLE", bundle)
    monkeypatch.setitem(frozen.LOCK, "sha256", frozen.digest(payload))
    monkeypatch.setattr(frozen, "build", lambda: pytest.fail("unexpected training"))
    for preset in frozen.PRESETS:
        restored, x, index = frozen.restore("ordinal", 42, preset)
        assert x.shape == (1, 12)
        if preset == "spatial":
            assert x[0, :6].tolist() == [6, 7, 4, 6, 3, 4]
        with t.no_grad():
            rating = 1 + restored(x)[0, 0].sigmoid().sum()
        row = trace(restored, x, index)
        assert row["rating"] == pytest.approx(float(rating), abs=1e-6)
        assert len(row["conditional_losses_no_observed_response"]) == 5
        assert sum(e["attention"] for e in row["neighbors"]) == pytest.approx(1)
        assert not restored.data.values.requires_grad
        assert all(p.grad is None for p in restored.parameters())
    with pytest.raises(ValueError):
        frozen.replay(False)


def test_bad_bundle_is_rejected(frozen, tmp_path, monkeypatch):
    bundle = tmp_path / "bundle"
    bundle.write_bytes(b"corrupt")
    monkeypatch.setattr(frozen, "BUNDLE", bundle)
    bundle.chmod(0o600)
    with pytest.raises(ValueError, match="digest"):
        frozen.read_bundle()
    bundle.chmod(0o644)
    with pytest.raises(ValueError, match="owner-only"):
        frozen.read_bundle()
    alias = tmp_path / "symlink"
    alias.symlink_to(bundle)
    monkeypatch.setattr(frozen, "BUNDLE", alias)
    with pytest.raises(ValueError):
        frozen.read_bundle()


def test_trace_matches_previous_development_example(frozen):
    old = json.loads((frozen.DIR / "aggregate.json").read_bytes())["info"]["fictional"]
    trace = json.loads((frozen.DIR / "spatial.json").read_bytes())
    assert trace["rating"] == old["rating"]
    assert trace["score"] == old["score"]
    assert trace["attention"] == old["attention"]
    assert sum(trace["head_blocks_of_eight"]) + trace["offset"] == pytest.approx(
        trace["score"], abs=1e-6
    )
