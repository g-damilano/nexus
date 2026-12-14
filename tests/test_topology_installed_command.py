"""Installed-command reachability for ``nexus-topology-preflight``.

Every check here is offline and in-process: the pyproject entry map is parsed,
the packaged module is imported and its CLI ``main`` is called with captured
output. No subprocess is spawned, no host is inspected, no socket is opened and
no authority is granted. The scripts/ modules under test are the compatibility
reexport wrappers; identity (not copies) is what is asserted.
"""
import ast
import hashlib
import json
import runpy
import sys
import tomllib
from pathlib import Path

import pytest

from nexus.management import topology_collector as packaged_collector
from nexus.management import topology_preflight as packaged_preflight

ROOT = Path(__file__).resolve().parents[1]
SRC_NEXUS = ROOT / "src" / "nexus"

# Frozen byte pin of the canonical evaluator carried into the packaged module.
EVALUATOR_PIN_SHA256 = "4B63F53513CFD207FA33C108686BE3FE13AF159016B3A111686500ACD2E04435"

TOPOLOGY_ENTRY = "nexus-topology-preflight = nexus.management.topology_collector:main"

COLLECTOR_PUBLIC_NAMES = (
    "CONTRACT", "EXIT_CODES", "PROC_ROOT", "SOCKET_FILES", "TCP_STATE_LISTEN",
    "RTF_UP", "ROUTE_FILE", "IPV6_ROUTE_FILE", "INIT_COMM_FILE",
    "MAX_SOCKET_BYTES", "MAX_ROUTE_BYTES", "MAX_INIT_COMM_BYTES", "MAX_ROWS",
    "SOCKET_HEADER_LABELS", "SOCKET_REMOTE_LABEL_V4", "SOCKET_REMOTE_LABEL_V6",
    "ROUTE_HEADER_LABELS", "OBSERVED_DOMAINS", "UNOBSERVED_DOMAINS",
    "NOTE_SOURCES", "DISCLAIMERS", "SourceError", "ProcReader",
    "collect_listening_ports", "collect_default_route", "collect_systemd_presence",
    "collect_observation", "collect_preflight", "main", "_reject",
)

PREFLIGHT_PUBLIC_NAMES = (
    "CONTRACT", "DIAGNOSTICS", "DNS_PORT", "DOMAINS", "FIREWALL_BACKENDS",
    "MANAGEMENT_PORT", "PAIRS", "PROTECTED_PATHS", "evaluate_topology",
    "topology_contract",
)


def entry_map():
    return tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["scripts"]


def test_pyproject_console_map_is_exactly_six_including_topology():
    assert entry_map() == {
        "nexus-runtime": "nexus.runtime_service:main",
        "nexus-config": "nexus.utilities.config_tools:main",
        "nexus-secrets": "nexus.utilities.secret_tools:main",
        "nexus-diagnostics": "nexus.testing_cli:main",
        "nexus-management": "nexus.management.bootstrap:main",
        "nexus-topology-preflight": "nexus.management.topology_collector:main",
    }


def test_entry_target_resolves_to_callable_packaged_main():
    module_name, _, attribute = entry_map()["nexus-topology-preflight"].partition(":")
    module = __import__(module_name, fromlist=[attribute])
    target = getattr(module, attribute)
    assert callable(target)
    assert Path(module.__file__).resolve().is_relative_to(SRC_NEXUS)
    assert module is packaged_collector


def test_packaged_collector_is_stdlib_only_and_import_side_effect_free():
    tree = ast.parse(Path(packaged_collector.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                imported.add((node.module or "").split(".")[0])
            else:
                # In-package relative import of the canonical evaluator only.
                assert node.module == "topology_preflight" and node.level == 1
    assert imported == {"__future__", "json", "re", "sys", "pathlib"}
    # No repo-path injection, no __package__ execution seam, no dynamic import.
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == "path":
            assert not (isinstance(node.value, ast.Name) and node.value.id == "sys")
        if isinstance(node, ast.Compare):
            for operand in [node.left, *node.comparators]:
                assert not (isinstance(operand, ast.Name) and operand.id == "__package__")
        if isinstance(node, ast.Call):
            func = node.func
            name = getattr(func, "id", None) or getattr(func, "attr", None)
            assert name not in {"__import__", "exec", "eval"}


def test_packaged_evaluator_keeps_the_frozen_byte_pin():
    raw = Path(packaged_preflight.__file__).read_bytes()
    assert hashlib.sha256(raw).hexdigest().upper() == EVALUATOR_PIN_SHA256


def test_mirror_copies_of_both_modules_are_byte_equal():
    for name in ("topology_collector.py", "topology_preflight.py"):
        packaged = (SRC_NEXUS / "management" / name).read_bytes()
        mirror = (ROOT / "nexus" / "management" / name).read_bytes()
        assert packaged == mirror


def test_cli_no_arguments_prints_installed_usage_and_reads_nothing(capsys, monkeypatch):
    # Even on linux, the no-argument path must not construct a reader.
    monkeypatch.setattr(sys, "platform", "linux")
    assert packaged_collector.main([]) == 0
    out = capsys.readouterr().out
    assert "usage" in out
    assert "nexus-topology-preflight" in out
    assert "scripts.management_topology_collector" not in out


def test_cli_help_exits_zero_with_installed_usage(capsys):
    assert packaged_collector.main(["--help"]) == 0
    out = capsys.readouterr().out
    assert "usage" in out
    assert "nexus-topology-preflight" in out


def test_cli_collect_on_non_linux_is_blocked_exit_2_with_no_authority(capsys, monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    assert packaged_collector.main(
        ["--collect", "--profile", "DIRECT-SERVER", "--invocation", "direct"]) == 2
    report = json.loads(capsys.readouterr().out.strip())
    assert report["outcome"] == "BLOCKED"
    assert report["code"] == "non_linux_platform_unsupported"
    assert report["collected"] is False
    assert report["launch_authorized"] is False
    assert report["authentication_change_authorized"] is False
    assert report["migration_authorized"] is False
    assert report["management_ready"] is False
    assert report["routing_verified"] is False
    assert report["actual_host_inspection_authorized"] is False


def test_exit_contract_values_are_unchanged():
    assert packaged_collector.EXIT_CODES == {
        "CONFLICT": 1, "UNKNOWN": 3, "PASS_SCOPED": 0, "BLOCKED": 2,
    }


def test_compat_collector_wrapper_reexports_identity_not_copies():
    import scripts.management_topology_collector as wrapper
    for name in COLLECTOR_PUBLIC_NAMES:
        assert getattr(wrapper, name) is getattr(packaged_collector, name), name
    tree = ast.parse((ROOT / "scripts" / "management_topology_collector.py")
                     .read_text(encoding="utf-8"))
    # The wrapper carries no logic of its own: only imports and path setup.
    assert not [node for node in ast.walk(tree)
                if isinstance(node, (ast.FunctionDef, ast.ClassDef))]


def test_compat_preflight_wrapper_reexports_identity_not_copies():
    import scripts.management_topology_preflight as wrapper
    for name in PREFLIGHT_PUBLIC_NAMES:
        assert getattr(wrapper, name) is getattr(packaged_preflight, name), name
    tree = ast.parse((ROOT / "scripts" / "management_topology_preflight.py")
                     .read_text(encoding="utf-8"))
    assert not [node for node in ast.walk(tree)
                if isinstance(node, (ast.FunctionDef, ast.ClassDef))]


def test_wrapper_cli_still_rejects_without_reading(capsys, monkeypatch):
    import scripts.management_topology_collector as wrapper
    monkeypatch.setattr(sys, "platform", "win32")
    assert wrapper.main(["--collect", "--profile", "DIRECT-SERVER",
                         "--invocation", "direct"]) == 2
    report = json.loads(capsys.readouterr().out.strip())
    assert report["code"] == "non_linux_platform_unsupported"


WRAPPER_SCRIPT = ROOT / "scripts" / "management_topology_collector.py"


def test_wrapper_entry_dispatch_help_exits_zero_via_runpy(capsys, monkeypatch):
    """Regression: direct script execution must preserve the pre-packaging CLI.

    The wrapper ends with the canonical two-line entry dispatch; exercising it
    through ``runpy`` (no subprocess) proves ``python scripts/...py --help``
    still prints the installed usage and exits 0.
    """
    monkeypatch.setattr(sys, "argv", ["management_topology_collector.py", "--help"])
    with pytest.raises(SystemExit) as excinfo:
        runpy.run_path(str(WRAPPER_SCRIPT), run_name="__main__")
    assert excinfo.value.code == 0
    out = capsys.readouterr().out
    assert "usage" in out
    assert "nexus-topology-preflight" in out


def test_wrapper_entry_dispatch_collect_win32_exits_two_without_inspection(capsys, monkeypatch):
    """The dispatched ``--collect`` path on win32 exits 2 with BLOCKED JSON.

    A throwing ``ProcReader`` stub proves the BLOCKED path constructs no reader
    and reads no host data; no subprocess, proc or socket is involved.
    """
    def no_reader(*args, **kwargs):
        raise AssertionError("ProcReader must not be constructed on the BLOCKED path")

    monkeypatch.setattr(packaged_collector, "ProcReader", no_reader)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(sys, "argv", ["management_topology_collector.py",
                                     "--collect", "--profile", "DIRECT-SERVER",
                                     "--invocation", "direct"])
    with pytest.raises(SystemExit) as excinfo:
        runpy.run_path(str(WRAPPER_SCRIPT), run_name="__main__")
    assert excinfo.value.code == 2
    report = json.loads(capsys.readouterr().out.strip())
    assert report["outcome"] == "BLOCKED"
    assert report["code"] == "non_linux_platform_unsupported"
    assert report["actual_host_inspection_authorized"] is False
    assert report["management_ready"] is False
    assert report["routing_verified"] is False


@pytest.mark.parametrize("module", [packaged_collector, packaged_preflight])
def test_import_leaves_sys_path_and_argv_untouched(module):
    # Re-import under observation: the module must not mutate sys.path/argv.
    before_path = list(sys.path)
    before_argv = list(sys.argv)
    import importlib
    importlib.reload(module)
    assert sys.path == before_path
    assert sys.argv == before_argv