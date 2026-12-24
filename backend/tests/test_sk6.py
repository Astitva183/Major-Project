"""Small algebra checks without private model dependencies."""

import json
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import pytest


def test_sk6_protocol_and_lock():
    path = Path(__file__).resolve().parents[2] / "docs/skill_model/sk6"
    for filename, key, dependency in [
        ("results.json", "lock", "lock.json"),
        ("lock.json", "split", "split.json"),
        ("split.json", "protocol", "protocol.md"),
    ]:
        record = json.loads((path / filename).read_bytes())
        assert record[key] == sha256((path / dependency).read_bytes()).hexdigest()
    lock = json.loads((path / "lock.json").read_bytes())
    assert lock["coefficients"] == [6, 8, 7, 7, 7, 0.05, 11, 8]
    assert lock["selected"] == max(lock["development"], key=lock["development"].get)
    z = json.loads((path / "results.json").read_bytes())
    assert z["checks"]["standalone"] and not z["checks"]["A"]
    assert len(z["unseen"]) == 3
    assert all(p["changes"]["skill"] == 0 for p in z["pairs"])


@pytest.mark.parametrize("arm", ["A", "B", "C", "half"])
def test_sk6_training_panel_and_factor_transfer(monkeypatch, arm):
    torch = pytest.importorskip("torch")
    from ml.sk3.model import Evidence
    from ml.sk5 import model as original
    from ml.sk6 import model
    from ml.sk6.walk import generate

    for module in (original, model):
        monkeypatch.setattr(module, "J", 5)
        monkeypatch.setattr(module, "D", 2)
    with torch.random.fork_rng():
        torch.manual_seed(19)
        ref = SimpleNamespace(
            head=SimpleNamespace(raw=torch.zeros(7)),
            evidence=Evidence(
                5, torch.tensor([0, 1]), torch.tensor([[0, 1], [0, 1]]), torch.ones(2)
            ),
        )
        g = dict(
            edges=torch.tensor([[0, 2, 5], [0, 7, 8], [1, 5, 6], [2, 6, 7], [3, 2, 5], [4, 7, 8]]),
            supervised=torch.tensor([0, 2, 4]),
            ctx=torch.rand(2, 5),
        )
        m = model.Model(arm, dict(e=torch.randn(9, 32), r=torch.randn(8, 32)), g, ref)
        assert not any(k in ("raw", "gate", "factor") for k, _ in m.named_parameters())
        x = torch.tensor([[0, 1], [0, -1]])
        c = torch.tensor([[0, 1], [-1, 1]])
        m.means.requires_grad_()
        s = m(x, c)
        assert s.shape == (2, 3)
        torch.nn.functional.cross_entropy(s, torch.tensor([0, 1])).backward()
        assert not m.means.grad[[1, 3]].any()
        assert m.means.grad[m.jobs].norm() > 0
        assert (m.head.grad.norm(dim=1) > 0).all()
        with torch.no_grad():
            m.roots[[1, 3]] += 4
            torch.testing.assert_close(m(x, c), s)
            if arm == "A":
                assert m.table.shape == (3, 32)
            else:
                assert m.generator.weight.grad.norm() > 0
                _, new = generate(m, [(5, 1)])
                if arm == "C":
                    assert m.residual.shape == (3, 32) and m.residual.grad.norm() > 0
                    m.residual.fill_(1.0)
                torch.testing.assert_close(new, m.factors(m.means)[1])
            assert m.eval()(x, c).shape == (2, 5)


@pytest.mark.parametrize("version", ["sk6", "sk7"])
def test_split_artifact_is_bound_to_study(version, tmp_path, monkeypatch):
    pytest.importorskip("torch")
    pytest.importorskip("safetensors")
    pytest.importorskip("scipy")
    from importlib import import_module

    data = import_module(f"ml.{version}.data")
    doc = tmp_path / "docs"
    doc.mkdir()
    monkeypatch.setattr(data, "DOC", doc)
    monkeypatch.setattr(data, "WORK", tmp_path)
    protocol = doc / "protocol.md"
    protocol.write_text(version)
    artifact = tmp_path / "sample.json"
    artifact.write_text("[]")
    manifest = {
        "protocol": sha256(protocol.read_bytes()).hexdigest(),
        "files": {artifact.name: sha256(artifact.read_bytes()).hexdigest()},
    }
    (doc / "split.json").write_text(json.dumps(manifest))
    assert data.artifact(artifact.name) == artifact
    protocol.write_text("changed")
    with pytest.raises(AssertionError):
        data.artifact(artifact.name)
    protocol.write_text(version)
    artifact.write_text("changed")
    with pytest.raises(AssertionError):
        data.artifact(artifact.name)
