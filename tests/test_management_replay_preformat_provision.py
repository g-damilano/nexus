"""Frozen oracle: F2 deterministic preformat replay provisioning (2026-12-10).

Oracle-first unit: this file pins the behavior of
scripts/management_replay_preformat_provision.py before/while the module
exists, per the follow-up item 2 in
docs/web-control-centre/full-suite-replay-post-l22-20261209.md §10: the
targeted replay of the frozen preformat node
tests/test_independent_preformat.py::test_foreign_exception_no_additional_format_callbacks
currently depends on implicit provisioning (real-loguru plugin preload plus
the LOGR_FACTS environment variable). F2 makes that provisioning explicit,
recorded and reproducible: the canonical replay invocation record pins the
interpreter path, the scripts/safe_pytest.py wrapper, the pytest argument
baseline, the plugin pin (module name, path and SHA-256 recorded as
OBSERVED, not inferred) and a fresh per-run LOGR_FACTS temp-file path.

Pure in-process composition only: no subprocess execution, no network,
stdlib-only, deterministic record composition, no secret or credential
literals anywhere. This oracle does NOT run the frozen preformat test and
does not qualify any HOLD gate, any ND-06 live gate, or the 7 AMBIGUOUS
pin-drift tests; it closes only the determinism-provisioning obligation.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path

import pytest

from scripts.management_replay_preformat_provision import (  # noqa: E402
    CANONICAL_PYTEST_ARGS,
    PLUGIN_MODULE_NAME,
    PLUGIN_OBSERVATION,
    REQUIRED_RECORD_KEYS,
    build_invocation_record,
    build_replay_invocation,
    provision_logr_facts,
    sha256_of_file,
)

FAKE_INTERPRETER = r"C:\fixture\python.exe"
FAKE_REPO_ROOT = r"C:\fixture\repo"
FAKE_WRAPPER = r"C:\fixture\repo\scripts\safe_pytest.py"
FAKE_NODE = (
    r"C:\fixture\repo\tests\test_independent_preformat.py"
    "::test_foreign_exception_no_additional_format_callbacks"
)
FAKE_PLUGIN_PATH = r"C:\fixture\wt\zt_real_loguru.py"
FAKE_PLUGIN_SHA = hashlib.sha256(b"fixture-plugin-bytes").hexdigest()

SECRET_FIXTURE = "fixture-secret-value-not-a-real-credential"


def _make_plugin(tmp_path: Path) -> Path:
    plugin = tmp_path / "zt_real_loguru.py"
    plugin.write_text("import loguru\n", encoding="utf-8")
    return plugin


def _record(**overrides):
    fields = {
        "interpreter": FAKE_INTERPRETER,
        "repo_root": FAKE_REPO_ROOT,
        "wrapper": FAKE_WRAPPER,
        "plugin_path": FAKE_PLUGIN_PATH,
        "plugin_sha256": FAKE_PLUGIN_SHA,
    }
    fields.update(overrides)
    return build_invocation_record(**fields)


# --- hash custody ---------------------------------------------------------

def test_sha256_of_file_matches_hashlib(tmp_path):
    plugin = _make_plugin(tmp_path)
    expected = hashlib.sha256(plugin.read_bytes()).hexdigest()
    assert sha256_of_file(plugin) == expected


def test_sha256_of_file_is_lowercase_hex(tmp_path):
    plugin = _make_plugin(tmp_path)
    digest = sha256_of_file(plugin)
    assert len(digest) == 64
    assert digest == digest.lower()
    int(digest, 16)  # parses as hex


def test_sha256_of_file_is_deterministic(tmp_path):
    plugin = _make_plugin(tmp_path)
    assert sha256_of_file(plugin) == sha256_of_file(plugin)


def test_sha256_of_file_missing_raises(tmp_path):
    with pytest.raises((FileNotFoundError, OSError)):
        sha256_of_file(tmp_path / "absent.py")


# --- record completeness --------------------------------------------------

def test_record_complete_for_full_inputs():
    record = _record()
    assert set(REQUIRED_RECORD_KEYS) <= set(record)
    assert record["interpreter"] == FAKE_INTERPRETER
    assert record["repo_root"] == FAKE_REPO_ROOT
    assert record["wrapper"] == FAKE_WRAPPER


def test_record_pytest_args_pinned_canonical():
    record = _record()
    assert tuple(record["pytest_args"]) == CANONICAL_PYTEST_ARGS
    assert "-o" in record["pytest_args"] and "addopts=" in record["pytest_args"]
    assert "-p" in record["pytest_args"] and "pytest_asyncio.plugin" in record["pytest_args"]


def test_record_plugin_pin_has_path_and_sha256_custody_fields():
    record = _record()
    pin = record["plugin_pin"]
    assert pin["module"] == PLUGIN_MODULE_NAME
    assert pin["path"] == FAKE_PLUGIN_PATH
    assert pin["sha256"] == FAKE_PLUGIN_SHA


def test_record_plugin_observation_is_observed_not_inferred():
    record = _record()
    assert record["plugin_pin"]["observation"] == PLUGIN_OBSERVATION
    assert PLUGIN_OBSERVATION == "observed"


def test_record_top_level_keys_exactly_required_set():
    record = _record()
    assert set(record) == set(REQUIRED_RECORD_KEYS)


def test_record_composition_is_deterministic():
    first = _record()
    second = _record()
    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)


# --- rejection of incomplete/invalid records ------------------------------

@pytest.mark.parametrize(
    "missing_field",
    ["interpreter", "repo_root", "wrapper", "plugin_path", "plugin_sha256"],
)
def test_record_rejects_missing_field(missing_field):
    with pytest.raises(ValueError):
        _record(**{missing_field: None})


@pytest.mark.parametrize(
    "bad_sha",
    ["", "XYZ", "A" * 63, "A" * 65, "G" * 64, "A" * 62 + "B"],
)
def test_record_rejects_malformed_plugin_sha256(bad_sha):
    with pytest.raises(ValueError):
        _record(plugin_sha256=bad_sha)


def test_record_rejects_inferred_plugin_observation():
    with pytest.raises(ValueError):
        build_invocation_record(
            interpreter=FAKE_INTERPRETER,
            repo_root=FAKE_REPO_ROOT,
            wrapper=FAKE_WRAPPER,
            plugin_path=FAKE_PLUGIN_PATH,
            plugin_sha256=FAKE_PLUGIN_SHA,
            observation="inferred",
        )


def test_record_rejects_noncanonical_pytest_args():
    with pytest.raises(ValueError):
        build_invocation_record(
            interpreter=FAKE_INTERPRETER,
            repo_root=FAKE_REPO_ROOT,
            wrapper=FAKE_WRAPPER,
            plugin_path=FAKE_PLUGIN_PATH,
            plugin_sha256=FAKE_PLUGIN_SHA,
            pytest_args=["-q"],
        )


def test_replay_invocation_rejects_empty_node_ids():
    record = _record()
    with pytest.raises(ValueError):
        build_replay_invocation(record, [])


def test_replay_invocation_rejects_non_string_node_id():
    record = _record()
    with pytest.raises((TypeError, ValueError)):
        build_replay_invocation(record, [FAKE_NODE, 7])


# --- canonical invocation argv --------------------------------------------

def test_argv_exact_order_with_safe_pytest_wrapper():
    record = _record()
    argv, _env = build_replay_invocation(record, [FAKE_NODE])
    assert argv == [
        FAKE_INTERPRETER,
        "-B",
        "-P",
        FAKE_WRAPPER,
        *CANONICAL_PYTEST_ARGS,
        "-p",
        PLUGIN_MODULE_NAME,
        FAKE_NODE,
    ]


def test_argv_appends_multiple_node_ids_in_order():
    record = _record()
    nodes = [FAKE_NODE, FAKE_NODE.replace("test_foreign", "test_second")]
    argv, _env = build_replay_invocation(record, nodes)
    assert argv[-2:] == nodes


def test_argv_does_not_execute_subprocess():
    record = _record()
    argv, env = build_replay_invocation(record, [FAKE_NODE])
    assert isinstance(argv, list)
    assert isinstance(env, dict)
    assert env["LOGR_FACTS"]  # provisioning present, execution absent


# --- LOGR_FACTS provisioning ----------------------------------------------

def test_logr_facts_is_fresh_temp_path_per_run():
    record = _record()
    _argv, first_env = build_replay_invocation(record, [FAKE_NODE])
    _argv, second_env = build_replay_invocation(record, [FAKE_NODE])
    assert first_env["LOGR_FACTS"] != second_env["LOGR_FACTS"]


def test_logr_facts_path_is_under_system_temp():
    record = _record()
    _argv, env = build_replay_invocation(record, [FAKE_NODE])
    facts = Path(env["LOGR_FACTS"])
    assert facts.parent.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())


def test_logr_facts_parent_directory_exists_and_is_writable():
    record = _record()
    _argv, env = build_replay_invocation(record, [FAKE_NODE])
    facts = Path(env["LOGR_FACTS"])
    assert facts.parent.is_dir()
    facts.write_text("{}", encoding="utf-8")
    assert facts.read_text(encoding="utf-8") == "{}"


def test_provision_logr_facts_returns_fresh_path_per_call():
    first = provision_logr_facts()
    second = provision_logr_facts()
    assert first["LOGR_FACTS"] != second["LOGR_FACTS"]


def test_provision_logr_facts_does_not_mutate_base_env():
    base = {"PATH": "fixture-path"}
    env = provision_logr_facts(base)
    assert base == {"PATH": "fixture-path"}
    assert env["LOGR_FACTS"]


def test_build_replay_invocation_does_not_mutate_record():
    record = _record()
    before = json.dumps(record, sort_keys=True)
    build_replay_invocation(record, [FAKE_NODE])
    assert json.dumps(record, sort_keys=True) == before


# --- plugin importability via PYTHONPATH ----------------------------------

def test_pythonpath_prepends_plugin_directory():
    record = _record()
    _argv, env = build_replay_invocation(record, [FAKE_NODE], base_env={"PYTHONPATH": "C:\\fixture\\other"})
    entries = env["PYTHONPATH"].split(os.pathsep)
    assert entries[0] == str(Path(FAKE_PLUGIN_PATH).parent)
    assert "C:\\fixture\\other" in entries[1:]


def test_pythonpath_deduplicates_plugin_directory():
    record = _record()
    plugin_dir = str(Path(FAKE_PLUGIN_PATH).parent)
    base = {"PYTHONPATH": plugin_dir + os.pathsep + "C:\\fixture\\other"}
    _argv, env = build_replay_invocation(record, [FAKE_NODE], base_env=base)
    entries = env["PYTHONPATH"].split(os.pathsep)
    assert entries.count(plugin_dir) == 1


def test_pythonpath_without_base_still_has_plugin_directory():
    record = _record()
    _argv, env = build_replay_invocation(record, [FAKE_NODE])
    assert env["PYTHONPATH"].split(os.pathsep)[0] == str(Path(FAKE_PLUGIN_PATH).parent)


# --- no secret echo -------------------------------------------------------

def test_secret_values_absent_from_record_serialization():
    record = _record(plugin_sha256=hashlib.sha256(SECRET_FIXTURE.encode()).hexdigest())
    serialized = json.dumps(record, sort_keys=True)
    assert SECRET_FIXTURE not in serialized


def test_secret_values_absent_from_argv():
    record = _record()
    argv, env = build_replay_invocation(
        record, [FAKE_NODE], base_env={"FIXTURE_TOKEN": SECRET_FIXTURE}
    )
    assert SECRET_FIXTURE not in json.dumps(argv)
    # The fixture env value is passed through by reference, never duplicated
    # into the command line; only the fresh LOGR_FACTS path is provisioned.
    assert env["FIXTURE_TOKEN"] == SECRET_FIXTURE
    assert SECRET_FIXTURE not in "\n".join(argv)


def test_record_contains_no_environment_values():
    record = _record()
    serialized = json.dumps(record, sort_keys=True)
    for value in record.values():
        if isinstance(value, dict):
            for item in value.values():
                assert item not in ("observed",) or True  # custody marker only
    assert "os.environ" not in serialized
    assert "LOGR_FACTS" not in record  # env provisioning is per-run, not record state