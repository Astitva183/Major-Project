"""Public lock and local tensor fixtures. No study files or model downloads."""

import json
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.app.schemas.profiles import StudentProfile


def test_sk7_records():
    path = Path(__file__).resolve().parents[2] / "docs/skill_model/sk7"
    for f, k, g in [
        ("results.json", "lock", "lock.json"),
        ("lock.json", "split", "split.json"),
        ("split.json", "protocol", "protocol.md"),
    ]:
        assert json.loads((path / f).read_bytes())[k] == sha256((path / g).read_bytes()).hexdigest()
    z = json.loads((path / "results.json").read_bytes())
    assert not z["checks"]["GCN"] and z["checks"]["participation"]
    assert {"A", "B"}.isdisjoint(z["strict"]["full"]["metrics"])
    assert z["strict"]["strictSupported"] == 1


@pytest.fixture()
def tiny():
    torch = pytest.importorskip("torch")
    with torch.random.fork_rng():
        torch.manual_seed(33)
        nodes = [dict(kind="Skill", name=f"Name {i}", element_id=str(i)) for i in range(20)]
        nodes[-1].update(kind="Knowledge", name="Domain")
        data = dict(
            nodes=nodes,
            keys=[str(i) for i in range(19)] + ["Knowledge:x"],
            rows={
                j: [[2 + i % 2, i, 0.7] for i in range(j, j + 12)] + [[6, 19, 0.5]]
                for j in range(5)
            },
        )
        yield torch, data, dict(concepts=torch.randn(20, 32), relation=torch.randn(8, 32))


@pytest.mark.parametrize("arm", ["C", "shared"])
def test_new_job_without_roots_or_optimizer(tiny, arm):
    torch, d, e = tiny
    from ml.sk7.model import Joint, panel
    from ml.sk7.walk import interactions

    m = Joint(arm, e)
    x = torch.tensor([[0, 2], [1, 2], [0, 2]])
    c = torch.tensor([[-1], [-1], [19]])
    p = panel(d, e, [0, 1, 2])
    t = {}
    pred = m(x, c, p, t)
    torch.testing.assert_close(pred, m(x, c, panel(d, e, [2, 1, 0])).flip(1))
    assert m(x, c, panel(d, e, [0, 1, 2, 3, 4])).shape == (3, 5)
    assert m(x, c, panel(d, e, [4])).isfinite().all()
    it = interactions(t, p)
    assert not it["weights"][:, ~p.mask].any()
    for key in ["gcn", "gmf", "weights"]:
        assert not torch.equal(it[key][0], it[key][1])
        assert not torch.equal(it[key][0], it[key][2])
    torch.nn.functional.cross_entropy(pred, torch.arange(3)).backward()
    for layer in [m.root, m.factor, m.message, m.query, m.context, m.skill]:
        assert layer.weight.grad.norm() > 0


def test_bad_panel(tiny):
    _, d, e = tiny
    from ml.sk7.model import panel

    d["rows"][5] = d["rows"][0][:3]
    d["rows"][6] = d["rows"][0] * 2
    for candidates in [[], [1, 1], [5], [6], [7]]:
        with pytest.raises(ValueError):
            panel(d, e, candidates)


def test_confirmation(tiny):
    torch, d, _ = tiny
    from ml.sk7.walk import reviewed

    s = dict(name="Name 0", possession="has_skill")
    resume = dict(s, source="resume_self_reported", canonical_element_id="0")

    def encode(*skills, **kwargs):
        return reviewed(StudentProfile(skills=list(skills), **kwargs), d)

    base = encode(s)
    for other in [
        encode(resume),
        encode(s, dict(name="Ambiguous", possession="has_skill")),
        encode(s, dict(name="Name 1")),
        encode(s, subjects=["Domain"]),
    ]:
        for i in range(3):
            assert torch.equal(base[i], other[i])
    choice = dict(key="Knowledge:x", role="knowledge", confirmed=True, name="Domain")
    assert encode(s, contexts=[choice])[1].item() == 19
    assert encode(s, contexts=[dict(choice, name="Other")])[1].item() == -1
    with pytest.raises(ValidationError):
        encode(s, contexts=[dict(choice, confirmed=False)])
    with pytest.raises(ValidationError):
        encode(s, dict(s, possession="does_not_have_skill"))
    with pytest.raises(ValueError):
        encode(dict(resume, canonical_element_id=None))
    with pytest.raises(ValueError):
        encode(dict(s, name="ambiguous"))
