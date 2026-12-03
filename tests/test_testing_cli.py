import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from nexus import testing_cli

from nexus.testing_cli import (
    format_smoke_result,
    format_snapshot,
    gather_environment_snapshot,
    main,
    perform_runtime_smoke_test,
    run_pytest_suite,
    verify_dependencies,
)


@pytest.fixture
def platform_metadata(monkeypatch):
    """Unit-test the metadata consumer, not stdlib's external uname fallback."""
    provider = Mock(return_value="synthetic-platform")
    monkeypatch.setattr(testing_cli.platform, "platform", provider)
    return provider


def test_gather_environment_snapshot_contains_expected_keys(platform_metadata):
    snapshot = gather_environment_snapshot(include_optional=False)
    assert "environment" in snapshot
    assert "dependencies" in snapshot
    env = snapshot["environment"]
    assert env["python_executable"] == sys.executable
    assert snapshot["configuration"]["proxy_port_count"] >= 0
    assert env["platform"] == "synthetic-platform"
    platform_metadata.assert_called_once_with()


def test_verify_dependencies_handles_missing_module():
    results = verify_dependencies(["math", "module_that_does_not_exist"])
    assert results["math"]["available"] is True
    assert results["module_that_does_not_exist"]["available"] is False


def test_run_pytest_suite_uses_custom_runner():
    captured_args = {}

    def runner(args):
        captured_args["args"] = list(args)
        return 5

    exit_code = run_pytest_suite(["-k", "nothing"], runner=runner)
    assert exit_code == 5
    assert captured_args["args"] == ["-k", "nothing"]


@pytest.mark.asyncio
async def test_perform_runtime_smoke_test_runs_in_dry_run_mode():
    result = await perform_runtime_smoke_test(dry_run=True, wait=0.0)
    assert result["started"] is True
    assert result["ok"] is True
    assert result["configured_ports"]


def test_format_functions_produce_text(platform_metadata):
    snapshot = gather_environment_snapshot(include_optional=False)
    formatted = format_snapshot(snapshot)
    assert "Environment" in formatted
    assert "synthetic-platform" in formatted
    platform_metadata.assert_called_once_with()

    smoke_result = {
        "dry_run": True,
        "host": "127.0.0.1",
        "configured_ports": [8000],
        "duration": 0.1,
        "metrics_task": True,
        "ok": True,
        "started": True,
    }
    rendered = format_smoke_result(smoke_result)
    assert "Runtime smoke test" in rendered


def test_cli_main_diagnostics_json(capsys, platform_metadata):
    exit_code = main(["diagnostics", "--json", "--ignore-missing"])
    assert exit_code == 0
    output = capsys.readouterr().out.strip()
    parsed = json.loads(output)
    assert "environment" in parsed
    assert parsed["environment"]["platform"] == "synthetic-platform"
    platform_metadata.assert_called_once_with()


def test_cli_main_smoke_json(capsys):
    exit_code = main(["smoke", "--json"])
    assert exit_code == 0
    output = capsys.readouterr().out.strip()
    parsed = json.loads(output)
    assert parsed["ok"] is True


@pytest.fixture
def developer_checkout(monkeypatch, tmp_path):
    """The expert container command requires an explicit developer checkout."""
    dockerfile = tmp_path / "docker/Dockerfile.debian"
    dockerfile.parent.mkdir()
    canonical = Path(__file__).resolve().parents[1] / "docker/Dockerfile.debian"
    dockerfile.write_bytes(canonical.read_bytes())
    monkeypatch.setattr(testing_cli, "ROOT_DIR", tmp_path)
    return tmp_path, dockerfile


def test_cli_container_invokes_docker(monkeypatch, developer_checkout):
    calls = []

    class Result:
        def __init__(self, returncode: int = 0) -> None:
            self.returncode = returncode

    monkeypatch.setattr("nexus.testing_cli.shutil.which", lambda name: "/usr/bin/docker")

    def fake_run(cmd, check=False):
        calls.append(cmd)
        return Result()

    monkeypatch.setattr("nexus.testing_cli.subprocess.run", fake_run)

    root, dockerfile = developer_checkout
    exit_code = main(["container", "--dockerfile", str(dockerfile),
                     "--no-tty", "--", "-k", "unit"])

    assert exit_code == 0
    assert len(calls) == 2
    build_cmd, run_cmd = calls
    assert build_cmd[:3] == ["docker", "build", "-t"]
    assert run_cmd[0:3] == ["docker", "run", "--rm"]
    assert "pytest" in " ".join(run_cmd)
    args = testing_cli.build_parser().parse_args(["container"])
    assert build_cmd == ["docker", "build", "-t", args.tag,
                         "-f", str(dockerfile), str(root)]
    assert run_cmd == ["docker", "run", "--rm", "-v",
                       f"{root}:{args.mount_path}", "-w", args.workdir,
                       args.tag, "bash", "-lc",
                       "pip install -e .[test] && pytest -k unit"]


@pytest.mark.parametrize("build_code,run_code,expected_calls", [
    (7, 0, 1), (0, 9, 2),
])
def test_cli_container_propagates_command_failure(
        monkeypatch, developer_checkout, build_code, run_code, expected_calls):
    _, dockerfile = developer_checkout
    monkeypatch.setattr(testing_cli.shutil, "which", lambda _: "/usr/bin/docker")
    calls = []

    def fake_run(command, check=False):
        calls.append(command)
        return type("Result", (), {"returncode":
                    build_code if len(calls) == 1 else run_code})()

    monkeypatch.setattr(testing_cli.subprocess, "run", fake_run)
    assert main(["container", "--dockerfile", str(dockerfile),
                 "--no-tty"]) == (build_code or run_code)
    assert len(calls) == expected_calls


def test_cli_container_missing_dockerfile_rejects_before_commands(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(testing_cli.shutil, "which", lambda _: "/usr/bin/docker")
    run = Mock(side_effect=AssertionError("Missing developer asset must fail closed"))
    monkeypatch.setattr(testing_cli.subprocess, "run", run)
    missing = tmp_path / "absent/Dockerfile.debian"
    assert main(["container", "--dockerfile", str(missing), "--no-tty"]) == 1
    assert "Dockerfile not found:" in capsys.readouterr().err
    run.assert_not_called()
