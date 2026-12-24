"""Fictional documents and isolated source fixtures only."""

from types import SimpleNamespace

import pytest

from backend.app.repositories.catalogue import SkillConcept
from backend.app.services import concept_review as concepts
from backend.app.services.resume_parser import parse, proposals
from backend.tests import test_careers
from backend.tests.test_resumes import docx, pdf

client = test_careers.client
records = test_careers.records
BASE = "/careers/11-0000.00"


@pytest.mark.parametrize("kind,build", [("pdf", pdf), ("docx", docx)])
def test_technical_sections(kind, build):
    names = [
        "Python",
        "PostgreSQL",
        "Django",
        "Git",
        "Docker",
        "Microsoft Excel",
        "Oracle Java",
        "Sun Microsystems Java",
        "C++",
        "React",
    ]
    lookup = {n.lower(): [SkillConcept(str(i), n, "fixture")] for i, n in enumerate(names)}
    lines = [
        "Projects",
        "Built with Django and PostgreSQL.",
        "Didn't use Excel",
        "No Java",
        "Experience",
        "Packaged Python with Docker",
        "We react to changes",
        "Certifications",
        "Git and C++",
        "Java",
        "References",
        "React",
    ]
    result = proposals(parse(build(lines), kind), [], lookup)
    assert [(r["line"], r["mapping"].input) for r in result["skills"]] == [
        (2, "Django"),
        (2, "PostgreSQL"),
        (6, "Python"),
        (6, "Docker"),
        (9, "Git"),
        (9, "C++"),
        (10, "Java"),
    ]
    assert result["skills"][-1]["mapping"].status == "ambiguous"
    assert result["skills"][-1]["mapping"].canonical_element_id is None
    assert "experience" not in result


def test_tool_claims_and_roadmap(client):
    def check(*skills):
        response = client.post(BASE + "/skill-gaps", json={"profile": {"skills": skills}})
        assert response.status_code == 200
        data = response.json()
        assert not data["learning_need_ids"]
        return data["technical"][0]

    tool = check()
    assert tool["basis"] == "unreported" and tool["status"] == "unknown"
    assert "importance" not in tool["evidence"]
    assert tool["evidence"]["source_file"] == "Software Skills.txt"
    uid = tool["element_id"]
    positive = dict(
        name=tool["name"],
        possession="has_skill",
        source="resume_self_reported",
        canonical_element_id=uid,
    )
    negative = dict(name="Ｆ" + tool["name"][1:], possession="does_not_have_skill")
    assert check(positive)["sources"] == ["resume_self_reported"]
    assert check(negative)["status"] == "does_not_have_skill"
    assert check(positive, negative)["basis"] == "conflicting_reports"
    assert check(positive, negative)["status"] == "unknown"
    assert check(dict(positive, canonical_element_id="stale"))["status"] == "unknown"
    assert not client.post(BASE + "/roadmap", json={"profile": {"skills": [negative]}}).json()[
        "objectives"
    ]
    plan = client.post(BASE + "/roadmap", json={"objective_ids": [uid]}).json()
    assert plan["objectives"][0]["basis"] == "student_choice"
    assert not plan["steps"]
    assert client.post(BASE + "/roadmap", json={"objective_ids": ["sw:invalid"]}).status_code == 422


def test_semantic_review_only(monkeypatch):
    np = pytest.importorskip("numpy")
    nodes = [
        dict(kind="Skill", name="Writing", element_id="id"),
        dict(kind="Activity", name="Unrelated"),
    ]
    from backend.app.schemas.careers import OccupationSource

    snapshot = SimpleNamespace(
        generation="fixture",
        source=OccupationSource.model_construct(),
        attribution="fixture",
        software_concepts={},
    )
    monkeypatch.setattr(concepts, "bundle", lambda *_: (None, dict(nodes=nodes), "fixture"))
    monkeypatch.setattr(concepts, "vectors", lambda *_: np.array([[1.0, 0.0]]))
    monkeypatch.setattr(concepts, "encode", lambda *_: np.array([[1.0, 0.0]]))
    monkeypatch.setattr(concepts, "local_encoder", lambda: None)
    response = concepts.review("written communication", snapshot)
    match = response.mappings[0]
    assert match.status == "candidates" and match.canonical_element_id is None
    assert [(row.name, row.match) for row in match.candidates] == [("Writing", "semantic")]
    assert not concepts.review("without writing", snapshot).mappings[0].candidates
