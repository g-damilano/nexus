"""Ordinary-install declaration seam oracle (frozen before implementation).

Semantic oracle for the pure journey gap (b) declaration seam
(`scripts/management_ordinary_install.py`, contract
`nexus.ordinary-install-procedure/1`). The seam composes the QUALIFIED
ordinary install procedure for the direct/native server route
(`docs/web-control-centre/LIVE-UPGRADE-RUNBOOK.md`, QUALIFIED 2026-12-22) as
fixed declaration data only: no installer, no host access, no runtime
behavior, no flags flipped. Journey gap (b) is recorded closed solely under
the product-owner approval rec-0015 (direct/native server route composed;
local Docker route composition open as rec-0016) in
`scripts/management_bootstrap_journey.py` (MISSING_PIECES row (b)); this seam
mirrors that recorded state and claims no closure authority itself.

Oracle areas (frozen):
  1. Import purity: the module imports only `copy` (AST-pinned); no
     filesystem/network/process/subprocess surface on the module.
  2. Contract and authority posture: CONTRACT fixed string; AUTHORITY
     PENDING_AUTHORIZATION; every FLAGS entry hardcoded False; the
     not-claims (host_contacted/runtime_changed/gap_closed) False.
  3. Procedure shape: fixed, stable, non-empty ordered steps; each step a
     dict with step/phase/name/action/verification/source; the step name
     order is frozen vocabulary.
  4. Grounding: every step cites the runbook by path with a line range that
     exists in the runbook file, and every step's action/verification text
     carries the runbook-derived vocabulary pinned per step.
  5. Deepcopy isolation: mutating a returned projection never affects the
     module's fixed source data or later projections.
  6. No caller-echo surface: the projection function accepts no arguments;
     hostile canaries never appear in any projection.
  7. Journey module untouched: MISSING_PIECES gap (b) remains the recorded
     rec-0015 closed fixed data (closed True, direct/native server route
     composed; local Docker route composition open as rec-0016) after
     importing/calling this seam.
"""
import ast
import inspect
import json
import pathlib

import scripts.management_bootstrap_journey as journey_module
import scripts.management_ordinary_install as install_module
from scripts.management_ordinary_install import (
    AUTHORITY, CONTRACT, FLAGS, FAILURE_RULES, JOURNEY_GAP_B, PROCEDURE_STEPS,
    RUNBOOK, procedure_projection,
)

MODULE_PATH = (pathlib.Path(__file__).resolve().parent.parent
               / "scripts" / "management_ordinary_install.py")
RUNBOOK_PATH = pathlib.Path(__file__).resolve().parent.parent / RUNBOOK

# Canary hostile payloads: every string must be absent from any projection.
HOSTILE_CANARIES = (
    "CANARY_VPN_PROFILE_ACME_CORP_9f3a",
    "CANARY_CREDENTIAL_url_user-pass@example.invalid",
    "CANARY_PATH_C_Hidden_secrets_dir",
    "CANARY_RAW_LOG_line-with-internal-detail",
    "CANARY_ENV_NEXUS_SECRET_TOKEN",
    "CANARY_STACK_TRACE_Frame-0xdeadbeef",
)

# Frozen step vocabulary: (step number, phase, name) in fixed order.
FROZEN_STEPS = (
    (1, "preflight", "preflight_environment_checks"),
    (2, "transaction", "build_wheel_from_pinned_commit"),
    (3, "transaction", "verify_wheel_hash"),
    (4, "transaction", "stage_release_directory"),
    (5, "transaction", "create_fresh_venv"),
    (6, "transaction", "write_installation_manifest"),
    (7, "transaction", "lockstep_unit_dropin_switch"),
    (8, "transaction", "daemon_reload_and_restart"),
    (9, "transaction", "health_check"),
    (10, "transaction", "api_smoke_check"),
    (11, "transaction", "state_dir_hash_comparison"),
    (12, "transaction", "grep_readback"),
    (13, "transaction", "release_inventory_readback"),
    (14, "rollback", "rollback_transaction"),
)

# Runbook-derived vocabulary pinned per step (substring of action+verification).
GROUNDED_TOKENS = {
    1: ("Nonmutating preflight", "HTTP 200", "SHA-256", "pinned source commit"),
    2: ("pinned commit", "pip wheel"),
    3: ("SHA-256", "MATCH"),
    4: ("/opt/nexus/releases/", "collision"),
    5: ("venv", "bin/python"),
    6: ("installation.json", "upgrades_qualified", "publisher_authenticated"),
    7: (".bak", "lockstep"),
    8: ("daemon-reload", "restart", "MainPID"),
    9: ("/health", "200"),
    10: ("read-only", "H13", "200"),
    11: ("Byte-identical", "/var/lib/nexus-management/"),
    12: ("Grep", "hashes"),
    13: ("/opt/nexus/releases/", "previous releases"),
    14: ("previous_release", ".bak", "byte-identical"),
}


def _serialized(value):
    return json.dumps(value, sort_keys=True, default=str)


def _assert_no_canaries(value):
    blob = _serialized(value)
    for canary in HOSTILE_CANARIES:
        assert canary not in blob


# --- 1. import purity and surface ---

def test_module_imports_only_copy():
    tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imported.add(node.module.split(".")[0])
    assert imported == {"copy"}


def test_module_exposes_no_host_or_process_surface():
    surface = set(dir(install_module))
    for forbidden in ("subprocess", "socket", "system", "popen", "requests",
                      "urlopen", "shutil", "os", "sys", "pathlib", "open"):
        assert forbidden not in surface


# --- 2. contract and authority posture ---

def test_contract_is_fixed_string():
    assert CONTRACT == "nexus.ordinary-install-procedure/1"
    assert procedure_projection()["contract"] == CONTRACT


def test_authority_is_pending_and_all_flags_false():
    assert AUTHORITY == "PENDING_AUTHORIZATION"
    result = procedure_projection()
    assert result["authority"] == "PENDING_AUTHORIZATION"
    assert isinstance(FLAGS, tuple) and len(FLAGS) == 6
    for flag in FLAGS:
        assert result["flags"][flag] is False
    assert result["host_contacted"] is False
    assert result["runtime_changed"] is False
    assert result["gap_closed"] is False


def test_fixed_vocabulary_constants():
    assert RUNBOOK == "docs/web-control-centre/LIVE-UPGRADE-RUNBOOK.md"
    assert install_module.ROUTE == "direct_native_server"
    assert install_module.JOURNEY_STAGE == "install"
    assert install_module.QUALIFICATION == "runbook_qualified_2026_12_22"
    result = procedure_projection()
    assert result["route"] == "direct_native_server"
    assert result["journey_stage"] == "install"
    assert result["qualification"] == "runbook_qualified_2026_12_22"


# --- 3. procedure shape: stable, non-empty, fixed order ---

def test_procedure_is_non_empty_with_frozen_step_order():
    assert len(PROCEDURE_STEPS) == len(FROZEN_STEPS)
    assert tuple((s["step"], s["phase"], s["name"])
                 for s in PROCEDURE_STEPS) == FROZEN_STEPS
    result = procedure_projection()
    assert tuple((s["step"], s["phase"], s["name"])
                 for s in result["steps"]) == FROZEN_STEPS


def test_every_step_has_grounded_dict_shape():
    for step in PROCEDURE_STEPS:
        assert isinstance(step, dict)
        assert set(step) == {"step", "phase", "name", "action",
                             "verification", "source"}
        assert isinstance(step["step"], int)
        assert step["phase"] in ("preflight", "transaction", "rollback")
        assert isinstance(step["action"], str) and step["action"]
        assert isinstance(step["verification"], str) and step["verification"]
        assert step["source"].startswith(RUNBOOK + ":")


def test_failure_rules_are_fixed_and_grounded():
    assert tuple(rule["rule"] for rule in FAILURE_RULES) == (
        "global_failure_rule", "idempotent_retry")
    for rule in FAILURE_RULES:
        assert rule["source"].startswith(RUNBOOK + ":")
        assert rule["text"]
    result = procedure_projection()
    assert tuple(result["failure_rules"]) == FAILURE_RULES


# --- 4. grounding in the runbook text ---

def test_every_step_cites_an_existing_runbook_line_range():
    runbook_lines = RUNBOOK_PATH.read_text(encoding="utf-8").splitlines()
    for step in PROCEDURE_STEPS:
        suffix = step["source"][len(RUNBOOK) + 1:]
        start_s, end_s = suffix.split("-")
        start, end = int(start_s), int(end_s)
        assert 1 <= start <= end <= len(runbook_lines)


def test_every_step_text_carries_runbook_vocabulary():
    for step in PROCEDURE_STEPS:
        blob = step["action"] + " " + step["verification"]
        for token in GROUNDED_TOKENS[step["step"]]:
            assert token in blob, (step["name"], token)


# --- 5. deepcopy isolation ---

def test_mutating_projection_does_not_affect_source_data():
    first = procedure_projection()
    first["steps"][0]["action"] = "CANARY_MUTATED"
    first["steps"].append({"step": 99})
    first["failure_rules"].clear()
    first["flags"]["install_authorized"] = True
    first["journey_gap"]["closed"] = False

    second = procedure_projection()
    assert second["steps"][0]["action"] != "CANARY_MUTATED"
    assert len(second["steps"]) == len(FROZEN_STEPS)
    assert tuple(second["failure_rules"]) == FAILURE_RULES
    for flag in FLAGS:
        assert second["flags"][flag] is False
    assert second["journey_gap"]["closed"] is True
    # Module source data unchanged.
    assert PROCEDURE_STEPS[0]["action"] != "CANARY_MUTATED"
    assert JOURNEY_GAP_B["closed"] is True


def test_two_projections_are_equal_and_independent():
    first = procedure_projection()
    second = procedure_projection()
    assert first == second
    assert first["steps"] is not second["steps"]
    assert first["steps"][0] is not second["steps"][0]


# --- 6. no caller-echo surface ---

def test_projection_accepts_no_caller_input():
    assert inspect.signature(procedure_projection).parameters == {}


def test_no_hostile_canary_in_any_projection():
    result = procedure_projection()
    _assert_no_canaries(result)
    _assert_no_canaries(PROCEDURE_STEPS)
    _assert_no_canaries(FAILURE_RULES)
    _assert_no_canaries(JOURNEY_GAP_B)


# --- 7. journey gap (b) recorded closed under rec-0015; journey module untouched ---

def test_journey_gap_b_is_recorded_closed_fixed_data():
    assert JOURNEY_GAP_B == {
        "gap": "(b)",
        "name": "ordinary_install_procedure_composition",
        "stage": "install",
        "closed": True,
        "closure_authority": "rec-0015",
        "route_scope": {
            "direct_native_server": "composed",
            "local_docker": {"status": "open", "gap": "rec-0016"},
        },
        "journey_module": "scripts/management_bootstrap_journey.py",
    }
    result = procedure_projection()
    assert result["journey_gap"] == JOURNEY_GAP_B
    assert result["gap_closed"] is False


def test_journey_module_gap_b_unchanged_after_seam_use():
    procedure_projection()
    row = next(entry for entry in journey_module.MISSING_PIECES
               if entry["gap"] == "(b)")
    assert row["name"] == "ordinary_install_procedure_composition"
    assert row["closed"] is True
    assert row["closure_authority"] == "rec-0015"
    assert row["route_scope"] == {
        "direct_native_server": "composed",
        "local_docker": {"status": "open", "gap": "rec-0016"},
    }
    assert row["stage"] == "install"
