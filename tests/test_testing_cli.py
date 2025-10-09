import json
import sys

import pytest

from nexus.testing_cli import (
    format_smoke_result,
    format_snapshot,
    gather_environment_snapshot,
    main,
    perform_runtime_smoke_test,
    run_pytest_suite,
    verify_dependencies,
)


def test_gather_environment_snapshot_contains_expected_keys():
    snapshot = gather_environment_snapshot(include_optional=False)
    assert "environment" in snapshot
    assert "dependencies" in snapshot
    env = snapshot["environment"]
    assert env["python_executable"] == sys.executable
    assert snapshot["configuration"]["proxy_port_count"] >= 0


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


def test_format_functions_produce_text():
    snapshot = gather_environment_snapshot(include_optional=False)
    formatted = format_snapshot(snapshot)
    assert "Environment" in formatted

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


def test_cli_main_diagnostics_json(capsys):
    exit_code = main(["diagnostics", "--json", "--ignore-missing"])
    assert exit_code == 0
    output = capsys.readouterr().out.strip()
    parsed = json.loads(output)
    assert "environment" in parsed


def test_cli_main_smoke_json(capsys):
    exit_code = main(["smoke", "--json"])
    assert exit_code == 0
    output = capsys.readouterr().out.strip()
    parsed = json.loads(output)
    assert parsed["ok"] is True


def test_cli_container_invokes_docker(monkeypatch):
    calls = []

    class Result:
        def __init__(self, returncode: int = 0) -> None:
            self.returncode = returncode

    monkeypatch.setattr("nexus.testing_cli.shutil.which", lambda name: "/usr/bin/docker")

    def fake_run(cmd, check=False):
        calls.append(cmd)
        return Result()

    monkeypatch.setattr("nexus.testing_cli.subprocess.run", fake_run)

    exit_code = main(["container", "--no-tty", "--", "-k", "unit"])

    assert exit_code == 0
    assert len(calls) == 2
    build_cmd, run_cmd = calls
    assert build_cmd[:3] == ["docker", "build", "-t"]
    assert run_cmd[0:3] == ["docker", "run", "--rm"]
    assert "pytest" in " ".join(run_cmd)
