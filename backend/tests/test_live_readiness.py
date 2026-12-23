"""Guard tests only. Never open a real service."""

import sys

import pytest

from evaluation import gemini_check
from scripts import neo4j_lab


@pytest.mark.parametrize("flag", ["--live", "--approved-adult-test-and-cost"])
def test_live_check_requires_explicit_pair(flag, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["check", flag])
    monkeypatch.setattr(gemini_check, "check", lambda live: pytest.fail("unexpected call"))
    with pytest.raises(SystemExit) as caught:
        gemini_check.main()
    assert caught.value.code == 2


def test_fixture_change_blocks_check(tmp_path, monkeypatch):
    assert gemini_check.reviewed_profile().interests
    path = tmp_path / "changed"
    path.write_text("{}")
    monkeypatch.setattr(gemini_check, "FIXTURE", path)
    with pytest.raises(ValueError, match="Fixture changed"):
        gemini_check.reviewed_profile()


def test_lab_rejects_existing_database_and_remote_target(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    config = tmp_path / "lab.env"
    monkeypatch.setattr(neo4j_lab, "HOME", home)
    monkeypatch.setattr(neo4j_lab, "CONFIG", config)
    monkeypatch.setattr(neo4j_lab, "ROOT", tmp_path)
    monkeypatch.setattr(neo4j_lab.os, "umask", lambda _: None)
    monkeypatch.setattr(
        neo4j_lab.subprocess, "run", lambda *a, **k: pytest.fail("unexpected command")
    )
    with pytest.raises(ValueError):
        neo4j_lab.initialize()
    config.write_text(
        "NEO4J_URI=bolt://outside.invalid\nNEO4J_USERNAME=neo4j\nNEO4J_PASSWORD=" + "x" * 64
    )
    monkeypatch.setattr(sys, "argv", ["lab", "import"])
    with pytest.raises(SystemExit) as caught:
        neo4j_lab.main()
    assert caught.value.code == 2
