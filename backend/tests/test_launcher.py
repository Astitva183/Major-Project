"""Local release lifecycle checks without opening listeners."""

from unittest.mock import Mock

import pytest

from scripts import start


def test_frontend_isolated_and_offline_default(tmp_path, monkeypatch):
    monkeypatch.setattr(start, "ROOT", tmp_path)
    monkeypatch.setattr(start.shutil, "which", lambda _: "node")
    vite = tmp_path / "frontend/node_modules/vite/bin/vite.js"
    vite.parent.mkdir(parents=True)
    vite.touch()
    monkeypatch.setenv("LLM_API_KEY", "fake-configuration")
    monkeypatch.setenv("VITE_API_BASE_URL", "https://other.example")
    assert 8011 not in start.commands(None, False)
    services = start.commands(False, False)
    assert services[8000][2]["LLM_API_KEY"] == ""
    assert "LLM_API_KEY" not in services[5173][2]
    assert services[5173][2]["VITE_API_BASE_URL"] == "http://127.0.0.1:8000"
    with pytest.raises(SystemExit, match="private research bundle"):
        start.commands(True, False)
    path = tmp_path / "private/scibs-demo-v1.safetensors"
    path.parent.mkdir()
    path.touch()
    assert set(start.commands(None, False)) == {5173, 8000}
    assert 8011 not in start.commands(False, False)
    enabled = start.commands(True, True)
    assert enabled[8000][2]["LLM_API_KEY"] == "fake-configuration"
    assert enabled[8011][2]["LLM_API_KEY"] == ""
    path.rename(path.with_suffix(".backup"))
    path.symlink_to(path.with_suffix(".backup"))
    with pytest.raises(SystemExit, match="unsafe private research bundle"):
        start.commands(True, False)


def test_startup_failure_stops_earlier_child(monkeypatch):
    child = Mock()
    child.poll.return_value = None
    monkeypatch.setattr(start, "check_ports", lambda _: None)
    monkeypatch.setattr(start.signal, "signal", lambda *_: None)
    monkeypatch.setattr(start.subprocess, "Popen", Mock(side_effect=[child, OSError()]))
    with pytest.raises(OSError):
        start.run({8000: (".", [], {}), 5173: (".", [], {})})
    child.terminate.assert_called_once()
    child.wait.assert_called_once()
