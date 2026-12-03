"""Offline guard tests for the expert Docker runner; never contact Docker."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest


SPEC = importlib.util.spec_from_file_location(
    "docker_qualification_runner",
    Path(__file__).resolve().parents[1] / "scripts/management_container_qualify.py",
)
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


def test_cli_capture_is_explicit_utf8_and_private(monkeypatch, tmp_path):
    calls = []

    def run(command, **kwargs):
        calls.append((command, kwargs))
        return SimpleNamespace(returncode=0, stdout="ok", stderr="")

    monkeypatch.setattr(runner.subprocess, "run", run)
    docker = object.__new__(runner.Docker)
    docker.prefix, docker.directory, docker.env = ["docker"], tmp_path, {}
    assert docker.call(["inspect", "owned"]) == "ok"
    assert calls[0][1]["encoding"] == "utf-8"
    assert calls[0][1]["errors"] == "replace"


@pytest.mark.parametrize("stderr,absent", [
    ("Error: No such object: owned", True),
    ("Error: No such container: owned", True),
    ("error: no such object: owned", True),
    ("error: no such container: owned", True),
    ("error during connect: engine unreachable", False),
])
def test_optional_inspection_does_not_confuse_engine_failure_with_absence(
        monkeypatch, tmp_path, stderr, absent):
    monkeypatch.setattr(runner.subprocess, "run", lambda *a, **k:
                        SimpleNamespace(returncode=1, stdout="", stderr=stderr))
    docker = object.__new__(runner.Docker)
    docker.prefix, docker.directory, docker.env = ["docker"], tmp_path, {}
    if absent:
        assert docker.inspect_optional("owned") is None
    else:
        with pytest.raises(RuntimeError, match="cleanup status unknown"):
            docker.inspect_optional("owned")


@pytest.mark.parametrize("cleanup", ["owned", "unowned", "unreachable"])
def test_ambiguous_run_failure_checks_ownership_before_cleanup(monkeypatch, tmp_path, cleanup):
    nonce = "0123456789ab"
    monkeypatch.setattr(runner.uuid, "uuid4", lambda: SimpleNamespace(hex=nonce))
    monkeypatch.setattr(runner, "storage_preflight", lambda _: None)
    calls = []

    class Docker:
        def __init__(self, *args):
            pass

        def json(self, args):
            if args[:2] == ["image", "inspect"]:
                return {"Os": "linux", "Config": {
                    "User": "10001:10001", "Entrypoint": ["nexus-management"]}}
            return False

        def call(self, args):
            calls.append(args)
            if args[0] == "run":
                raise TimeoutError("ambiguous daemon completion")

        def inspect_optional(self, name):
            if cleanup == "unreachable":
                raise RuntimeError("engine unavailable")
            return {"Config": {"Labels": {"nexus.qualification.session":
                    nonce if cleanup == "owned" else "someone-else"}},
                    "State": {"Running": True}}

    monkeypatch.setattr(runner, "Docker", Docker)
    args = SimpleNamespace(workspace=tmp_path, image="sha256:" + "a" * 64,
                           port=18765, docker=Path("docker"), context="local",
                           source=tmp_path, keep_running=False)
    with pytest.raises(TimeoutError):
        runner.qualify(args)
    report = json.loads((tmp_path / ("container-" + nonce) / "report.json").read_text())
    stops = [call for call in calls if call[0] == "stop"]
    assert bool(stops) == (cleanup == "owned")
    assert report["cleanup"] == {
        "owned": "owned_container_stopped",
        "unowned": "refused_unowned_container",
        "unreachable": "UNKNOWN_REQUIRES_ENGINE_RECHECK",
    }[cleanup]
    assert report["outcome"].startswith("FAIL")
