"""Entry registration/boundary regressions; actual generated launchers run separately."""
import ast
import builtins
from pathlib import Path
import sys
import tomllib

import pytest

from nexus.management import bootstrap, container_transport


ROOT = Path(__file__).resolve().parents[1]


def test_registered_console_boundary_is_bootstrap_topology_and_other_commands_unchanged():
    # Admitted exact-set extension 2026-12-14: the sixth entry is the installed
    # topology preflight command; the other five registrations stay unchanged.
    scripts = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["scripts"]
    assert scripts == {
        "nexus-runtime": "nexus.runtime_service:main",
        "nexus-config": "nexus.utilities.config_tools:main",
        "nexus-secrets": "nexus.utilities.secret_tools:main",
        "nexus-diagnostics": "nexus.testing_cli:main",
        "nexus-management": "nexus.management.bootstrap:main",
        "nexus-topology-preflight": "nexus.management.topology_collector:main",
    }


def reject_server_import(monkeypatch):
    original = builtins.__import__
    def guarded(name, *args, **kwargs):
        assert name not in {"server", "nexus.management.server"}, "Premature server import"
        return original(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", guarded)


def test_container_validation_before_server_import_or_state(monkeypatch, tmp_path, capsys):
    reject_server_import(monkeypatch)
    monkeypatch.setattr(container_transport.sys, "platform", "linux")
    monkeypatch.setattr(container_transport.os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(container_transport.Path, "is_file", lambda _: True)
    state = tmp_path / "must-not-exist"
    assert bootstrap.main(["--container-gateway", "--state-dir", str(state)]) == 1
    assert not state.exists()
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Container transport requires a non-root Docker Linux container.\n"


@pytest.mark.parametrize("secret", ["PRIVATE_PATH_TOKEN", "/secret/credential.key"])
def test_oserror_caught_before_server_import_without_disclosure(monkeypatch, capsys, secret):
    reject_server_import(monkeypatch)
    def fail(*args, **kwargs):
        raise OSError(30, secret)
    monkeypatch.setattr(container_transport, "serve", fail)
    assert bootstrap.main(["--container-gateway"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "Cannot start local management. Check private storage permissions and whether "
        "the port is occupied; retry with --port <unused-port>.\n")
    assert secret not in captured.err and "Traceback" not in captured.err


@pytest.mark.parametrize("argv", [
    ["--container-gateway", "--state-dir", "synthetic", "--port", "18769"],
    ["--port", "12345", "--data-dir", "synthetic", "--container-gateway"],
    ["--container-gateway", "--container-first-setup", "--state-dir", "synthetic", "--port", "18770"],
])
def test_container_arguments_forwarded_exactly(monkeypatch, argv):
    calls = []
    monkeypatch.setattr(container_transport, "serve", lambda *args, **kwargs: calls.append((args, kwargs)) or 17)
    assert bootstrap.main(argv) == 17
    assert calls == [((Path("synthetic"), int(argv[argv.index("--port") + 1])),
                      {"local_owner_setup": "--container-first-setup" in argv})]


@pytest.mark.parametrize("argv,exitcode", [(["--help"], 0), (["--unknown"], 2), (["--port", "0"], 2)])
def test_parser_precedes_server_import_or_state(monkeypatch, capsys, argv, exitcode):
    reject_server_import(monkeypatch)
    with pytest.raises(SystemExit) as error:
        bootstrap.main(argv)
    assert error.value.code == exitcode
    output = capsys.readouterr()
    assert "Local management:" not in output.out
    assert "Container listener ready" not in output.out
    assert "Traceback" not in output.err


@pytest.mark.parametrize("argv", [None, [], ["--data-dir", "synthetic", "--port", "18769"]])
def test_legacy_server_main_delegates_same_argument_object(monkeypatch, argv):
    # Execute only the unchanged wrapper AST: importing server here would itself
    # configure logging. Installed launcher behavior is separately replayed.
    tree = ast.parse((ROOT / "src/nexus/management/server.py").read_text())
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
    calls = []
    monkeypatch.setattr(bootstrap, "main", lambda value: calls.append(value) or 23)
    namespace = {"__name__": "nexus.management.server", "__package__": "nexus.management"}
    exec(compile(ast.Module(body=[function], type_ignores=[]), "<legacy-main>", "exec"), namespace)
    assert namespace["main"](argv) == 23
    assert calls == [argv] and calls[0] is argv
