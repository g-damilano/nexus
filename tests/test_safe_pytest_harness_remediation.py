"""Oracle tests for the L22 harness remediation of scripts/safe_pytest.py.

Defects under test (per docs/web-control-centre/integration-campaign-20261209-v1.md,
independently replayed by the orchestrator):

1. Tempdir cleanup raises PermissionError [WinError 32] on a lingering
   ``nexus_debug.log`` handle AFTER the pytest summary, forcing exit 1 even
   when all tests passed. Exit code must reflect pytest's actual result;
   cleanup must be best-effort.
2. Relative ``path::nodeid`` arguments do not work: pytest runs inside an
   isolated temp cwd, so relative test specs resolve wrongly. They must be
   resolved to absolute (against the harness invocation cwd / repo root)
   before pytest is invoked.

Execution modes:

* Bare mode (this file run by plain pytest, outside the harness): the full
  subprocess-based oracle runs against trivial temp test projects.
* Harness mode (this file run THROUGH scripts/safe_pytest.py): the harness
  audit guard blocks ``subprocess.Popen`` in-process, and triggering a blocked
  event would poison the harness's own blocked-events exit-code rule. The
  subprocess checks therefore skip, and the remediated helper APIs are
  verified in-process instead (no spawns, no guard probing, no bypass).

No credential literals appear in this file or in the temp projects it creates.
"""
import importlib.util
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HARNESS = ROOT / "scripts" / "safe_pytest.py"
# Same passthrough the integration campaign replays use (addopts neutralised
# so pyproject's "-q" does not double up; plugin loaded explicitly because the
# harness sets PYTEST_DISABLE_PLUGIN_AUTOLOAD=1).
PASSTHROUGH = ["-o", "addopts=", "-p", "pytest_asyncio.plugin"]

_SPEC = importlib.util.spec_from_file_location("safe_pytest_under_test", HARNESS)
harness = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(harness)

# Trivial temp projects. test_pass.py intentionally keeps a file handle open
# for the lifetime of the pytest process: on Windows that locks the file and
# makes the harness tempdir cleanup raise PermissionError (defect 1 negative
# control, exactly the nexus_debug.log failure mode from the campaign receipt).
PASS_PROJECT_TEST = (
    '_linger = open("nexus_debug_oracle.log", "a")\n'
    "\n"
    "\n"
    "def test_pass():\n"
    "    assert True\n"
)
FAIL_PROJECT_TEST = (
    "def test_intentional_failure():\n"
    '    assert False, "oracle intentional failure"\n'
)
NODE_PROJECT_TEST = (
    "def test_target():\n"
    "    assert True\n"
    "\n"
    "\n"
    "def test_other():\n"
    "    assert False\n"
)


def _under_harness() -> bool:
    """True when this process was started by scripts/safe_pytest.py itself."""
    return (os.environ.get("NEXUS_REGIONS_DIR") is not None
            and os.environ.get("PYTEST_DISABLE_PLUGIN_AUTOLOAD") == "1")


def _run_harness(args, cwd=ROOT):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, "-B", "-P", str(HARNESS), *args],
        cwd=str(cwd), capture_output=True, text=True, env=env,
    )


def _make_project(tmp: Path, name: str, body: str) -> Path:
    tests = tmp / "tests"
    tests.mkdir()
    target = tests / name
    target.write_text(body, encoding="utf-8")
    return target


# ---------------------------------------------------------------------------
# Defect 1: cleanup PermissionError must not change the exit code.
# ---------------------------------------------------------------------------

def test_passing_run_exit_code_survives_cleanup_failure():
    """Fully passing run exits 0 with summary line, even with a locked file
    in the isolated tempdir (old behaviour: traceback + exit 1)."""
    if _under_harness():
        pytest.skip("subprocess oracle blocked by in-process harness guard")
    with tempfile.TemporaryDirectory(prefix="oracle-pass-") as tmp:
        target = _make_project(Path(tmp), "test_pass.py", PASS_PROJECT_TEST)
        proc = _run_harness(PASSTHROUGH + [str(target)])
    output = proc.stdout + proc.stderr
    assert proc.returncode == 0, output
    assert "1 passed" in proc.stdout
    assert "offline guard active" in proc.stdout
    assert "Offline guard blocked events: []" in proc.stdout
    assert "Traceback" not in output
    if os.name == "nt":
        # The lingering handle must still defeat cleanup; the harness must
        # report that best-effort instead of raising.
        assert "cleanup incomplete" in proc.stdout


def test_failing_run_exit_code_matches_pytest():
    """Negative control: a deliberately failing trivial test exits non-zero
    matching pytest's real result; cleanup handling never masks failures."""
    if _under_harness():
        pytest.skip("subprocess oracle blocked by in-process harness guard")
    with tempfile.TemporaryDirectory(prefix="oracle-fail-") as tmp:
        target = _make_project(Path(tmp), "test_fail.py", FAIL_PROJECT_TEST)
        proc = _run_harness(PASSTHROUGH + [str(target)])
    output = proc.stdout + proc.stderr
    assert proc.returncode == 1, output
    assert "1 failed" in proc.stdout
    assert "Traceback" not in output


# ---------------------------------------------------------------------------
# Defect 2: relative path::nodeid arguments must resolve.
# ---------------------------------------------------------------------------

def test_relative_nodeid_argument_resolves_to_intended_test():
    """A relative ``tests/test_case.py::test_target`` argument given from a
    cwd other than the repo root runs exactly the intended test (old
    behaviour: 'file or directory not found', exit 4)."""
    if _under_harness():
        pytest.skip("subprocess oracle blocked by in-process harness guard")
    with tempfile.TemporaryDirectory(prefix="oracle-nodeid-") as tmp:
        _make_project(Path(tmp), "test_case.py", NODE_PROJECT_TEST)
        proc = _run_harness(PASSTHROUGH + ["-v", "tests/test_case.py::test_target"],
                            cwd=Path(tmp))
    output = proc.stdout + proc.stderr
    assert proc.returncode == 0, output
    assert "1 passed" in proc.stdout
    assert "::test_target PASSED" in proc.stdout
    assert "test_other" not in proc.stdout


# ---------------------------------------------------------------------------
# In-process checks (valid in BOTH modes; harness-mode substitutes for the
# blocked subprocess oracle above). These reference the remediated helper
# APIs, so they fail on the pre-fix harness.
# ---------------------------------------------------------------------------

def test_relative_path_resolution_helper():
    """resolve_test_path_args: repo-root-relative args keep working exactly as
    before; relative nodeids and cwd-relative paths resolve to absolute;
    flags and unknown args pass through untouched."""
    resolve = getattr(harness, "resolve_test_path_args", None)
    assert callable(resolve), "harness must expose resolve_test_path_args"

    # Existing behaviour preserved: repo-root-relative existing path.
    assert resolve(["tests"], ROOT) == [str(ROOT / "tests")]
    # Existing behaviour preserved: repo-root-relative nodeid.
    network_node = "tests/test_runtime.py::test_runtime_proxies_upstream_response"
    assert resolve([network_node], ROOT) == [str(ROOT / "tests/test_runtime.py")
                                             + "::test_runtime_proxies_upstream_response"]
    # New behaviour: nodeid relative to the invocation cwd resolves.
    with tempfile.TemporaryDirectory(prefix="oracle-resolve-") as tmp:
        target = _make_project(Path(tmp), "test_case.py", NODE_PROJECT_TEST)
        assert resolve(["tests/test_case.py::test_target"], Path(tmp)) == [
            str(target) + "::test_target"]
    # Flags and option values pass through unchanged.
    assert resolve(["-q", "-o", "addopts=", "-p", "pytest_asyncio.plugin"], ROOT) == [
        "-q", "-o", "addopts=", "-p", "pytest_asyncio.plugin"]
    # Unresolvable relative args pass through unchanged (pytest reports them).
    assert resolve(["no/such/test.py::x"], ROOT) == ["no/such/test.py::x"]
    # Absolute args untouched.
    assert resolve([str(HARNESS)], ROOT) == [str(HARNESS)]


def test_cleanup_helper_is_best_effort():
    """best_effort_cleanup must not raise when a locked file defeats removal,
    and the harness source must not let tempdir cleanup escape main()."""
    cleanup_fn = getattr(harness, "best_effort_cleanup", None)
    assert callable(cleanup_fn), "harness must expose best_effort_cleanup"
    temp_base = (Path(os.environ["LOCALAPPDATA"]) / "Temp" / "opencode"
                 if os.name == "nt" else None)
    tempdir = tempfile.TemporaryDirectory(prefix="nexus-offline-oracle-",
                                          dir=temp_base)
    try:
        locked = Path(tempdir.name) / "nexus_debug_oracle.log"
        handle = open(locked, "a")  # lingering handle: defeats rmtree on Windows
        try:
            cleanup_fn(tempdir)  # must not raise, whatever the platform does
        finally:
            handle.close()
    finally:
        # If cleanup was best-effort and failed, remove manually.
        try:
            tempdir.cleanup()
        except OSError:
            pass
    source = HARNESS.read_text(encoding="utf-8")
    # The tempdir context manager must no longer wrap the pytest run itself.
    assert "with tempfile.TemporaryDirectory" not in source


def test_guard_self_check_still_passes():
    """--check-guard behaviour unchanged (subprocess in bare mode; in harness
    mode this is already proven by the run itself, since the guard is active)."""
    if _under_harness():
        return  # the harness is running this file under its own audit guard
    proc = _run_harness(["--check-guard"])
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "Guard self-check" in proc.stdout
