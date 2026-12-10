"""F2: deterministic preformat replay provisioning (2026-12-10).

Composes the canonical replay invocation record for the frozen preformat
node tests/test_independent_preformat.py::test_foreign_exception_no_additional_format_callbacks
so future full-suite/targeted replays are deterministic and observed rather
than implicit (docs/web-control-centre/full-suite-replay-post-l22-20261209.md
§5.2 two-layer diagnosis and §10 item 2 follow-up).

The record pins:
  * the interpreter path,
  * the scripts/safe_pytest.py wrapper (offline audit guard),
  * the pytest argument baseline (-q -o addopts= -p pytest_asyncio.plugin),
  * the real-loguru plugin pin: module name, file path and SHA-256 recorded
    as OBSERVED (computed read-only from the file), never inferred,
  * LOGR_FACTS provisioned to a fresh temp-file path per run (the call-phase
    dependency the frozen test reads at <frozen os>:714).

Pure composition only: stdlib-only, no subprocess execution, no network, no
secret or credential literals, deterministic record composition. Plugin
files are read read-only; nothing here modifies, moves or executes them.
Scope note: this closes only the determinism-provisioning obligation. It
disposes none of the 7 AMBIGUOUS pin-drift HOLD tests, touches no ND-06
live gate, and makes no equivalence or acceptance claim.
"""
from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

CANONICAL_PYTEST_ARGS = ("-q", "-o", "addopts=", "-p", "pytest_asyncio.plugin")
PLUGIN_MODULE_NAME = "zt_real_loguru"
PLUGIN_OBSERVATION = "observed"
REQUIRED_RECORD_KEYS = frozenset(
    {"interpreter", "repo_root", "wrapper", "pytest_args", "plugin_pin"}
)
PLUGIN_PIN_KEYS = frozenset({"module", "path", "sha256", "observation"})


def sha256_of_file(path) -> str:
    """Read-only SHA-256 custody of a file; lowercase hex, never modified."""
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def _require_text(name: str, value) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"invocation record field {name!r} must be a non-empty string")
    return value


def _validate_plugin_sha256(value) -> str:
    if not isinstance(value, str) or len(value) != 64:
        raise ValueError("plugin_sha256 must be a 64-character hex digest")
    if value != value.lower():
        raise ValueError("plugin_sha256 must be lowercase hex")
    try:
        int(value, 16)
    except ValueError:
        raise ValueError("plugin_sha256 must be a 64-character hex digest") from None
    return value


def build_invocation_record(
    *,
    interpreter,
    repo_root,
    wrapper,
    plugin_path,
    plugin_sha256,
    pytest_args=CANONICAL_PYTEST_ARGS,
    observation=PLUGIN_OBSERVATION,
) -> dict:
    """Compose the canonical replay invocation record; rejects incompletes."""
    _require_text("interpreter", interpreter)
    _require_text("repo_root", repo_root)
    _require_text("wrapper", wrapper)
    _require_text("plugin_path", plugin_path)
    sha = _validate_plugin_sha256(plugin_sha256)
    if tuple(pytest_args) != CANONICAL_PYTEST_ARGS:
        raise ValueError("pytest_args must equal the canonical pinned baseline")
    if observation != PLUGIN_OBSERVATION:
        raise ValueError(
            f"plugin observation must be {PLUGIN_OBSERVATION!r}; "
            "inferred plugin use is not acceptable for F2 custody"
        )
    return {
        "interpreter": interpreter,
        "repo_root": repo_root,
        "wrapper": wrapper,
        "pytest_args": list(pytest_args),
        "plugin_pin": {
            "module": PLUGIN_MODULE_NAME,
            "path": plugin_path,
            "sha256": sha,
            "observation": observation,
        },
    }


def provision_logr_facts(base_env=None) -> dict:
    """Return a copy of base_env with LOGR_FACTS at a fresh temp-file path.

    Fresh per run: every call creates an isolated temp directory, so concurrent
    or repeated replays never share or overwrite the facts file. The input
    mapping is never mutated.
    """
    env = dict(base_env or {})
    facts_dir = tempfile.mkdtemp(prefix="nexus-logr-facts-")
    env["LOGR_FACTS"] = str(Path(facts_dir) / "logr-facts.json")
    return env


def build_replay_invocation(record, node_ids, base_env=None):
    """Compose (argv, env) for the provisioned replay; never executes it.

    argv pins the interpreter, -B -P, the safe_pytest wrapper, the canonical
    pytest baseline, the plugin pin (-p zt_real_loguru, importable via a
    prepended PYTHONPATH entry) and the target node ids. env carries the
    fresh per-run LOGR_FACTS path; base_env is copied, never mutated.
    """
    if not isinstance(record, dict):
        raise ValueError("invocation record must be a dict")
    missing = REQUIRED_RECORD_KEYS - set(record)
    if missing:
        raise ValueError(f"invocation record is missing fields: {sorted(missing)}")
    plugin_pin = record["plugin_pin"]
    if not isinstance(plugin_pin, dict) or PLUGIN_PIN_KEYS - set(plugin_pin):
        raise ValueError("plugin_pin is missing custody fields")
    build_invocation_record(
        interpreter=record["interpreter"],
        repo_root=record["repo_root"],
        wrapper=record["wrapper"],
        plugin_path=plugin_pin["path"],
        plugin_sha256=plugin_pin["sha256"],
        pytest_args=tuple(record["pytest_args"]),
        observation=plugin_pin["observation"],
    )
    if not isinstance(node_ids, (list, tuple)) or not node_ids:
        raise ValueError("node_ids must be a non-empty sequence")
    for node in node_ids:
        if not isinstance(node, str) or not node:
            raise ValueError("node_ids entries must be non-empty strings")

    env = provision_logr_facts(base_env)
    plugin_dir = str(Path(plugin_pin["path"]).parent)
    existing = env.get("PYTHONPATH", "")
    entries = [entry for entry in existing.split(os.pathsep) if entry and entry != plugin_dir]
    env["PYTHONPATH"] = os.pathsep.join([plugin_dir, *entries])

    argv = [
        record["interpreter"],
        "-B",
        "-P",
        record["wrapper"],
        *record["pytest_args"],
        "-p",
        PLUGIN_MODULE_NAME,
        *node_ids,
    ]
    return argv, env