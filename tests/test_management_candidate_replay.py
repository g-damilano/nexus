"""Replay custody/oracle controls; no child process or browser runs."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import zipfile

import pytest


SPEC = importlib.util.spec_from_file_location(
    "candidate_replay", Path(__file__).parents[1] / "scripts/replay_management_candidate.py")
replay = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(replay)


def test_installed_wheel_mismatch_fails(tmp_path):
    wheel = tmp_path / "example.whl"
    target = tmp_path / "installed"
    (target / "nexus").mkdir(parents=True)
    source = target / "nexus/__init__.py"
    source.write_bytes(b"current")
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("nexus/__init__.py", b"current")
    replay.verify_installation(wheel, target)
    source.write_bytes(b"stale")
    with pytest.raises(RuntimeError, match="bytes differ"):
        replay.verify_installation(wheel, target)


def test_capture_oracle_checks_recorded_defects():
    report = {"captures": [
        {"pageOverflow": False, "unnamedControls": 0, "smallTargets": 0}
        for _ in range(16)], "blocked_page_requests": 0}
    replay.qualify_capture(report)
    for key in ("pageOverflow", "unnamedControls", "smallTargets"):
        report["captures"][0][key] = 1
        with pytest.raises(RuntimeError, match="heuristic"):
            replay.qualify_capture(report)
        report["captures"][0][key] = 0
    report["blocked_page_requests"] = 1
    with pytest.raises(RuntimeError, match="heuristic"):
        replay.qualify_capture(report)


def test_expanded_import_capture_population_is_explicit():
    report = {"captures": [
        {"pageOverflow": False, "unnamedControls": 0, "smallTargets": 0}
        for _ in range(20)], "blocked_page_requests": 0}
    replay.qualify_capture(report, expected_captures=20)
    with pytest.raises(RuntimeError, match="heuristic"):
        replay.qualify_capture(report)


def test_readiness_requires_owned_child_and_current_log(tmp_path, monkeypatch):
    log = tmp_path / "process.log"
    log.write_text("Local management: http://127.0.0.1:19765/")
    with pytest.raises(RuntimeError, match="startup failed"):
        replay.wait_ready(SimpleNamespace(poll=lambda: 1), log, 19765)
    replay.wait_ready(SimpleNamespace(poll=lambda: None), log, 19765)
    log.write_text("")
    monkeypatch.setattr(replay.time, "sleep", lambda _: None)
    with pytest.raises(RuntimeError, match="timed out"):
        replay.wait_ready(SimpleNamespace(poll=lambda: None), log, 19765)
