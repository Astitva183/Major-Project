"""Structural tests independent of local weights."""

import pytest


def test_masked_pooling_and_graph():
    torch = pytest.importorskip("torch")
    from ml.skills.model import Ranker, noise, projection, triples

    torch.manual_seed(21)
    d = dict(
        codes=list(range(3)),
        nodes=[{}, {}],
        train=[[0, 1, 0], [1, 1, 0], [2, 2, 1]],
        reserved=[[0, 2, 1]],
    )
    edges, mask = triples(d)
    n = noise(edges.repeat(50, 1), mask)
    assert not mask[n[:, 0], n[:, 2]].any()
    entity = torch.randn(5, 32)
    model = Ranker(entity, torch.randn(6, 32), *projection(entity, edges, 3))
    trace = {}
    scores = model(torch.tensor([[0, -1], [0, 1]]), trace)
    assert trace["pool"][0, 1] == 0
    assert not trace["messages"][model.present == 0].any()
    fused = torch.cat([trace["gcn"], trace["gmf"]], -1)
    torch.testing.assert_close(model.head(fused).squeeze(-1), scores)
    torch.testing.assert_close(model(torch.tensor([[0]])), scores[:1])
    scores.sum().backward()
    assert model.factor.grad.norm() > 0 and model.reverse.weight.grad.norm() > 0


def test_ambiguous_software_and_confirmed_only():
    from backend.app.repositories.catalogue import SkillConcept
    from backend.app.schemas.profiles import StudentProfile
    from backend.app.services.ranking.skills import features
    from backend.app.services.resume_parser import proposals
    from backend.app.services.software import identifier

    labels = [
        "Python",
        "Oracle Java",
        "Sun Microsystems Java",
        "Git",
        "Structured query language SQL",
    ]
    tools = {n.casefold(): [SkillConcept(str(i), n, None)] for i, n in enumerate(labels)}
    rows = proposals("Skills: Python, Java, SQL\nNo experience with Git", [], tools)["skills"]
    assert [r["mapping"].status for r in rows] == ["exact", "ambiguous", "exact"]
    assert not rows[1]["mapping"].canonical_element_id
    nodes = [
        dict(kind="Software", name=n, uid=f"software:id:{i}", element_id="id")
        for i, n in enumerate(labels)
    ]

    def match(*skills):
        return features(StudentProfile(skills=list(skills)), nodes)[0]

    positive = dict(name="Python", possession="has_skill")
    confirmed = dict(
        **positive, source="resume_self_reported", canonical_element_id=identifier(nodes[0])
    )
    assert match(confirmed) == match(positive) == {0: ("skills", "Python")}
    assert not match(dict(name="Python"))
    assert not match(dict(confirmed, canonical_element_id=None))
    assert not match(dict(confirmed, canonical_element_id=identifier(nodes[1])))
    assert not match(positive, dict(name="Ｐython", possession="does_not_have_skill"))
    assert not match(dict(positive, name="Java"))
    assert not match(dict(positive, name="SQL"), dict(name=labels[-1], possession="unknown"))


def test_integrity_and_missing(tmp_path, monkeypatch):
    from backend.app.services.ranking import skills

    monkeypatch.setattr(skills, "ROOT", tmp_path)
    with pytest.raises(skills.ModelUnavailable):
        skills.bundle("fixture")
    p = tmp_path / "test"
    p.write_bytes(b"invalid")
    with pytest.raises(skills.ModelUnavailable):
        skills.checked(p, "0" * 64)


def test_query_audit_detects_leaks():
    from ml.skills.data import audit

    data = dict(
        generation="fixture",
        codes=["A", "B", "C", "D"],
        nodes=list(range(18)),
        train=[
            [j, 2, i, "fixture", i + 2]
            for j in range(4)
            for i in range(18)
            if not (j == 0 and i < 6 or j == 1 and 6 <= i < 12)
        ],
        reserved=[[i // 6, 2, i, "fixture", i + 2] for i in range(12)],
        queries={
            "train": [[2, list(range(12, 18))]],
            "test": [[0, list(range(6))]],
            "validation": [[1, list(range(6, 12))]],
        },
    )
    audit(data)
    with pytest.raises(AssertionError):
        audit(dict(data, train=data["train"] + data["reserved"]))
    data["queries"]["train"] = [[2, [0, 1, 2, 3, 4, 11]]]
    with pytest.raises(AssertionError):
        audit(data)


def test_cross_split_near_duplicate_rules():
    pytest.importorskip("numpy")
    from ml.sk2.split import Block

    b = Block()
    b.extend([(0, [1, 2, 3]), (1, [4, 5, 6, 7, 8, 9])])
    assert not b.accepts([1, 2, 4])
    assert not b.accepts([1, 2, 3, 4, 5, 6])
    assert not b.accepts([4, 5, 6, 7, 8, 10, 11, 12, 13])
    assert b.accepts([1, 2, 4, 5, 6, 7])
