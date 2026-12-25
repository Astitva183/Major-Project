"""Invariants for the retained representation code."""

import pytest

torch = pytest.importorskip("torch")
tr = pytest.importorskip("ml.representations")


def test_private_output_never_overwrites(tmp_path):
    path = tmp_path / "output"
    tr.private_write(path, b"check")
    with pytest.raises(FileExistsError):
        tr.private_write(path, b"other")
    assert path.read_bytes() == b"check"


def test_transe_active_margin_subgradient():
    entities = torch.tensor([[0.0, 0.0], [2.0, 2.0], [0.5, 0.5]], requires_grad=True)
    relations = torch.tensor([[1.0, 1.0]], requires_grad=True)
    positive, negative = tr.distance(entities, relations, torch.tensor([[0, 0, 1], [0, 0, 2]]))
    loss = (1 + positive - negative).relu()
    assert loss.item() == 2.0
    loss.backward()
    torch.testing.assert_close(relations.grad, torch.tensor([[-2.0, -2.0]]))
    torch.testing.assert_close(entities.grad, torch.tensor([[-2.0, -2.0], [1.0, 1.0], [1.0, 1.0]]))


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
