"""Regression oracle for the F2 loguru-shadow bootstrap repair (rec-0018).

``tests/__init__.py`` previously installed a dummy non-package ``loguru``
module via ``sys.modules.setdefault`` unconditionally at tests-package import.
The dummy shadowed the real installed loguru, so
``src/nexus/observability/runtime_logs.py`` (private ``from loguru._datetime
import ...``) failed at collection with ``ModuleNotFoundError: No module named
'loguru._datetime'; 'loguru' is not a package`` in eight test modules
(attestation-header-product-fix-20261219.md;
preview-h10-container-variants-20261220/99-q01-summary.txt).

The repaired initializer imports the real loguru first and installs the dummy
surface only when loguru is genuinely absent (``ModuleNotFoundError`` with
``exc.name == "loguru"``), re-raising any other failure. This oracle pins:

1. the real package is discoverable on ``sys.path`` without importing it and
   its origin resolves to site-packages outside the repository;
2. a fresh-state ``tests`` package import (no loguru preimport) leaves the
   real package in ``sys.modules`` with ``__path__`` at the discovered
   origin, and the private submodules that broke under the shadow import;
3. each of the eight explicitly-named affected modules imports cleanly;
4. a ``--collect-only`` over the eight explicit files (no recursion into the
   rest of the population) exits 0 with real nodes for every file;
5. the absent-loguru fallback surface is preserved in the initializer source
   and its dummy logger keeps the documented no-op shape.

Everything runs under ``scripts/safe_pytest.py``; the offline audit guard
stays active for the whole run (no subprocess is spawned; the collection
check runs pytest in-process).
"""
import importlib
import importlib.machinery
from pathlib import Path
import sys

import pytest

REPO = Path(__file__).resolve().parents[1]
TESTS_DIR = REPO / "tests"
INIT_SOURCE = (TESTS_DIR / "__init__.py").read_text(encoding="utf-8")

# The eight modules that failed collection under the dummy-shadow condition.
# Explicit files only — never the tests/ directory: no recursion.
AFFECTED_MODULES = (
    "test_account_change_review.py",
    "test_independent_preformat.py",
    "test_runtime_log_api.py",
    "test_runtime_log_export.py",
    "test_runtime_log_owner.py",
    "test_runtime_log_prefilter.py",
    "test_runtime_log_query.py",
    "test_runtime_log_source.py",
)

# Private loguru submodules required by src/nexus/observability/runtime_logs.py.
PRIVATE_LOGURU_SUBMODULES = (
    "loguru._datetime",
    "loguru._handler",
    "loguru._logger",
    "loguru._recattrs",
)


def _discover_real_loguru_spec():
    """Locate the real loguru package on sys.path without importing it.

    ``importlib.util.find_spec`` consults ``sys.modules`` first and would
    return the registered (possibly dummy) module's spec; ``PathFinder``
    walks ``sys.path`` directly and never imports the candidate.
    """
    return importlib.machinery.PathFinder.find_spec("loguru", sys.path)


def _pop_loguru_state():
    return {name: sys.modules.pop(name)
            for name in list(sys.modules)
            if name == "loguru" or name.startswith("loguru.")}


def test_real_loguru_discoverable_without_import():
    spec = _discover_real_loguru_spec()
    assert spec is not None, "real loguru package not discoverable on sys.path"
    origin = Path(spec.origin)
    assert origin.is_file() and origin.name == "__init__.py"
    # Resolved origin is the installed site-packages package, never the repo:
    # the in-repo dummy has no loguru/ directory, so anything under REPO would
    # mean discovery picked up a shadow.
    assert not origin.is_relative_to(REPO), f"discovered loguru inside repo: {origin}"
    assert "site-packages" in origin.parts, f"loguru origin not site-packages: {origin}"


def test_fresh_tests_import_yields_real_loguru_package():
    saved = _pop_loguru_state()
    saved_tests = sys.modules.pop("tests", None)
    try:
        # Fresh-interpreter state w.r.t. loguru: nothing preimported.
        assert "loguru" not in sys.modules
        import tests  # re-runs the tests/__init__.py bootstrap
        module = sys.modules.get("loguru")
        assert module is not None, "tests bootstrap left no loguru in sys.modules"
        # The dummy surface is a spec-less types.ModuleType; the real package
        # is a package with __path__.
        assert hasattr(module, "__path__"), (
            "sys.modules['loguru'] is not a package; the dummy shadow was "
            "installed over the real loguru")
        origin = Path(module.__file__)
        assert origin.is_file()
        assert list(module.__path__) == [str(origin.parent)]
        # Resolved origin matches independent discovery (site-packages).
        spec = _discover_real_loguru_spec()
        assert spec is not None and Path(spec.origin) == origin
        # The private submodules that broke under the shadow now import.
        for name in PRIVATE_LOGURU_SUBMODULES:
            submodule = importlib.import_module(name)
            assert Path(submodule.__file__).parent == origin.parent
    finally:
        for name in [n for n in sys.modules
                     if n == "loguru" or n.startswith("loguru.")]:
            del sys.modules[name]
        sys.modules.update(saved)
        if saved_tests is not None:
            sys.modules["tests"] = saved_tests


@pytest.mark.parametrize("filename", AFFECTED_MODULES)
def test_affected_module_imports_cleanly(filename):
    path = TESTS_DIR / filename
    assert path.is_file() and not path.is_dir(), f"explicit file required: {path}"
    module = importlib.import_module(f"tests.{filename[:-3]}")
    assert Path(module.__file__).resolve() == path.resolve()


def test_collect_only_over_eight_explicit_files_exits_zero_with_nodes():
    import io
    import contextlib
    # Exactly one -q with the pyproject addopts="-q" cleared ("-o addopts=")
    # makes --collect-only emit flat node ids (one per line); the default
    # verbosity emits a tree report and doubled -q emits per-file counts.
    args = ["--collect-only", "-q", "-o", "addopts=", "--capture=no",
            "-p", "no:cacheprovider"]
    args += [str(TESTS_DIR / name) for name in AFFECTED_MODULES]
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        exit_code = pytest.main(args)
    output = buffer.getvalue()
    assert exit_code == 0, f"collect-only exit {exit_code}\n{output[-4000:]}"
    lines = [line for line in output.splitlines() if "::" in line]
    assert lines, (
        "collect-only produced no node ids; buffer_len="
        f"{len(output)} tail={output[-2000:]!r}")
    for filename in AFFECTED_MODULES:
        # Node ids use the path as passed; match on the file stem.
        stem = filename[:-3]
        matching = [line for line in lines if stem in line]
        assert matching, f"no collected nodes for {filename}"
    # No recursion: only the eight explicit files appear, never other modules.
    seen = {line.split("::")[0] for line in lines}
    assert len(seen) == len(AFFECTED_MODULES), (
        f"collected files {sorted(seen)} differ from the eight explicit files")


def test_absent_loguru_fallback_surface_preserved():
    # The initializer must keep the dummy surface for hosts without loguru:
    # the dummy logger class, the ModuleType construction, the guarded
    # ModuleNotFoundError branch and the setdefault registration.
    assert "_DummyLoguruLogger" in INIT_SOURCE
    assert "types.ModuleType(\"loguru\")" in INIT_SOURCE
    assert "ModuleNotFoundError" in INIT_SOURCE
    assert 'exc.name != "loguru"' in INIT_SOURCE
    assert "raise" in INIT_SOURCE
    assert "setdefault" in INIT_SOURCE

    # Execute the initializer's dummy-logger definition in an isolated
    # namespace (no sys.modules or global logger state is touched) and pin
    # the documented no-op shape.
    namespace: dict = {}
    start = INIT_SOURCE.index("class _DummyLoguruLogger")
    end = INIT_SOURCE.index("import types")
    exec(compile(INIT_SOURCE[start:end], "<tests/__init__.py dummy>", "exec"), namespace)
    dummy = namespace["_DummyLoguruLogger"]()
    assert dummy.add() == 0
    assert dummy.remove() is None
    assert dummy.bind() is dummy
    assert dummy.log() is None
    for level in ("debug", "info", "warning", "error"):
        assert getattr(dummy, level)() is None
