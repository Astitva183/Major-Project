"""SK8 public audit chain and objective fixtures."""

import json
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import pytest


def test_sk8_decision():
    d = Path(__file__).resolve().parents[2] / "docs/skill_model/sk8"
    for name, key, source in [
        ("results", "lock", "typed-lock.json"),
        ("typed-lock", "split", "typed-split.json"),
        ("typed-split", "protocol", "protocol.md"),
    ]:
        assert (
            json.loads((d / f"{name}.json").read_bytes())[key]
            == sha256((d / source).read_bytes()).hexdigest()
        )
    pytest.importorskip("torch")
    from ml.sk8.report import gates

    z = json.loads((d / "results.json").read_bytes())
    assert gates(z) == z["checks"] and not gates(z)["sk7"]


@pytest.mark.parametrize("method", ["list", "pair", "contrast", "sk8"])
def test_unjudged_gradient(method):
    torch = pytest.importorskip("torch")
    from ml.sk8.model import objective, standard

    grades = torch.tensor([[3, 1, 0, 0]])
    neg = torch.tensor([[False, False, True, False]])
    s = torch.tensor([[1.0, 2.0, 3.0, 50.0]], requires_grad=True)
    mask = neg | (grades > 0)
    loss = objective(standard(s, mask), grades, neg, method)
    loss.backward()
    assert s.grad[0, -1] == 0 and s.grad.abs().sum() > 0
    torch.testing.assert_close(
        loss, objective(standard(s[:, :3], None), grades[:, :3], neg[:, :3], method)
    )


def test_graded_and_context():
    torch = pytest.importorskip("torch")
    from ml.sk8.model import proxy

    parts = torch.zeros(1, 5, 6)
    parts[0, :, :2] = torch.tensor([0.0, 0.2, 0.6, 0.9, 1.0])[:, None]
    parts[0, :, 5] = parts[0, :, 0]
    p = SimpleNamespace(evidence=lambda x: parts, ctx=torch.ones(2, 5))
    x = torch.tensor([[0.0]])
    grades, low, _ = proxy(x, torch.tensor([[-1, -1]]), p)
    assert grades.tolist() == [[0, 0, 2, 3, 3]]
    assert low.tolist() == [[True, False, False, False, False]]
    grades, low, _ = proxy(x, torch.tensor([[-1, 1]]), p)
    assert not low.any() and grades[0, 0] == 1


def test_masked_excludes_source():
    torch = pytest.importorskip("torch")
    from ml.sk8.report import metrics, outcomes

    p = SimpleNamespace(codes=list(range(12)))
    y = torch.tensor([0])
    h = outcomes(p, {j: list(range(5)) if j < 2 else [] for j in p.codes}, y)
    assert h.sum() == h[0, 1] == 3
    s = -torch.arange(12).float()[None]
    m = metrics(s, y, h, h, s, s, torch.arange(12))
    assert m["masked"][0, 4] == 1 and m["visible"][0, 4] == 0.5
