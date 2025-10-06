"""Tests for the testing CLI utilities."""
from __future__ import annotations

import argparse

import nexus.testing_cli as testing_cli


class DummyCompletedProcess:
    def __init__(self, returncode: int = 0) -> None:
        self.returncode = returncode


def test_perform_installation_checks_reports_python_and_modules(monkeypatch):
    def fake_find_spec(name: str):
        return object()

    monkeypatch.setattr(testing_cli.importlib.util, "find_spec", fake_find_spec)

    results = testing_cli.perform_installation_checks(["math"])
    names = {result.name for result in results}
    assert "python-version" in names
    math_result = next(result for result in results if result.name == "math")
    assert math_result.ok is True


def test_perform_installation_checks_flags_missing_modules(monkeypatch):
    def fake_find_spec(name: str):
        if name == "missing":
            return None
        return object()

    monkeypatch.setattr(testing_cli.importlib.util, "find_spec", fake_find_spec)

    results = testing_cli.perform_installation_checks(["missing"])
    missing = next(result for result in results if result.name == "missing")
    assert missing.ok is False


def test_pytest_command_invokes_subprocess(monkeypatch):
    captured = {}

    def fake_run(command, check):
        captured["command"] = command
        captured["check"] = check
        return DummyCompletedProcess(0)

    monkeypatch.setattr(testing_cli.subprocess, "run", fake_run)

    args = argparse.Namespace(path="tests", pytest_args=["-k", "proxy"])
    code = testing_cli.pytest_command(args)
    assert code == 0
    assert captured["command"][:4] == [testing_cli.sys.executable, "-m", "pytest", "tests"]
    assert captured["check"] is False


def test_collect_command_invokes_pytest_collect(monkeypatch):
    captured = {}

    def fake_run(command, check):
        captured["command"] = command
        return DummyCompletedProcess(0)

    monkeypatch.setattr(testing_cli.subprocess, "run", fake_run)

    args = argparse.Namespace(path=None, pytest_args=["-k", "fast"])
    code = testing_cli.collect_command(args)
    assert code == 0
    assert captured["command"][2:4] == ["pytest", "--collect-only"]
    assert captured["command"][4] == "-q"


def test_integration_command_uses_runtime(monkeypatch):
    calls: list[str] = []

    class DummyRuntime:
        def __init__(self, **kwargs):
            calls.append("init")
            self.kwargs = kwargs

        async def start(self):
            calls.append("start")

        async def stop(self):
            calls.append("stop")

    monkeypatch.setattr(testing_cli, "NexusRuntime", DummyRuntime)

    args = argparse.Namespace(
        host="127.0.0.1",
        port=9000,
        live=False,
        duration=0.0,
        http_probe=False,
        http_path="/",
        timeout=5.0,
    )

    code = testing_cli.integration_command(args)
    assert code == 0
    assert calls == ["init", "start", "stop"]


def test_check_command_returns_failure(monkeypatch, capsys):
    fake_results = [
        testing_cli.CheckResult("python-version", True, "ok"),
        testing_cli.CheckResult("missing", False, "not found"),
    ]

    monkeypatch.setattr(testing_cli, "perform_installation_checks", lambda requirements: fake_results)

    args = argparse.Namespace(requirements=[])
    code = testing_cli.check_command(args)
    captured = capsys.readouterr()

    assert code == 1
    assert "missing" in captured.out
    assert "Some checks failed" in captured.err
