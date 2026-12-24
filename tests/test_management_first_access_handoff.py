"""Install-to-first-access handoff declaration seam oracle (frozen before
implementation).

Semantic oracle for the pure journey gap (c) declaration seam
(`scripts/management_first_access_handoff.py`, contract
`nexus.first-access-handoff/1`). The seam composes the install→first-access
handoff as fixed ordered declaration data only: no installer, no host access,
no runtime behavior, no flags flipped. Journey gap (c) stays open fixed data
in `scripts/management_bootstrap_journey.py` (MISSING_PIECES row (c), closed
False) and in `scripts/management_bootstrap_native_producer.py`; closure is a
separate orchestrator decision and is never claimed here.

Oracle areas (frozen):
  1. Import purity: the module imports only `copy` (AST-pinned); no
     filesystem/network/process/subprocess surface on the module.
  2. Contract and authority posture: CONTRACT fixed string; AUTHORITY
     PENDING_AUTHORIZATION; every FLAGS entry hardcoded False (same
     vocabulary as the journey module FLAGS); the not-claims
     (host_contacted/runtime_changed/gap_closed) False.
  3. Handoff shape: fixed, stable, non-empty ordered steps; each step a dict
     with step/name/action/evidence/source; the step name order is frozen
     vocabulary; evidence vocabulary is the first_access evidence only.
  4. Grounding: every step cites existing files at their cited line anchors,
     and every step's action text carries the bootstrap/spec-derived
     vocabulary pinned per step.
  5. Deepcopy isolation: mutating a returned projection never affects the
     module's fixed source data or later projections.
  6. No caller-echo surface: the projection function accepts no arguments;
     hostile canaries never appear in any projection.
  7. Journey gap (c) stays open: JOURNEY_GAP_C.closed is False; the journey
     module and the native-producer module remain untouched fixed data after
     importing/calling this seam.
"""
import ast
import inspect
import json
import pathlib

import scripts.management_bootstrap_journey as journey_module
import scripts.management_bootstrap_native_producer as producer_module
import scripts.management_first_access_handoff as handoff_module
from scripts.management_first_access_handoff import (
    AUTHORITY, BOOTSTRAP, CONTRACT, DEPLOYMENT_SPEC, EVIDENCE_VOCABULARITY,
    FLAGS, HANDOFF_STEPS, JOURNEY_GAP_C, handoff_projection,
)

MODULE_PATH = (pathlib.Path(__file__).resolve().parent.parent
               / "scripts" / "management_first_access_handoff.py")
REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent

# Canary hostile payloads: every string must be absent from any projection.
HOSTILE_CANARIES = (
    "CANARY_VPN_PROFILE_ACME_CORP_9f3a",
    "CANARY_CREDENTIAL_url_user-pass@example.invalid",
    "CANARY_PATH_C_Hidden_secrets_dir",
    "CANARY_RAW_LOG_line-with-internal-detail",
    "CANARY_ENV_NEXUS_SECRET_TOKEN",
    "CANARY_STACK_TRACE_Frame-0xdeadbeef",
)

# Frozen step vocabulary: (step number, name) in fixed order.
FROZEN_STEPS = (
    (1, "install_ends_with_service_running"),
    (2, "operator_opens_printed_loopback_url"),
    (3, "fresh_instance_browser_password_setup"),
    (4, "identity_key_created_as_private_instance_state"),
    (5, "password_and_sessions_persist_across_restarts"),
    (6, "nd01_posture_statement"),
)

# Evidence vocabulary pinned per step (must equal the journey first_access
# STAGE_EVIDENCE vocabulary, in order): FA-CHECK, FA-ISSUE95, FA-BOOT, GUI95
# and the bootstrap.py source path only.
FROZEN_EVIDENCE = (
    "FA-CHECK",
    "FA-ISSUE95",
    "FA-BOOT",
    "GUI95",
    "src/nexus/management/bootstrap.py",
)

# Bootstrap/spec-derived vocabulary pinned per step (substring of action).
GROUNDED_TOKENS = {
    1: ("qualified exposure", "no bootstrap credential", "references only"),
    2: ("printed loopback URL", "never prints a seemingly usable entry point",
        "No VPN is started"),
    3: ("browser-side", "no bootstrap token", "first-run screen",
        "No VPN is started"),
    4: ("identity/key pair", "private instance state", "never silently rotated",
        "environment-wide default"),
    5: ("persist across management restarts", "Sessions survive management "
        "restarts", "No VPN is started"),
    6: ("qualified single-owner loopback mode", "without routine account "
        "selection", "protected first access", "No login-free remote admin"),
}

# Frozen per-step source citations: tuple of "<path>:<line>" or
# "<path>:<start>-<end>" anchors into the repo.
FROZEN_SOURCES = {
    1: ("docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md:69",
        "src/nexus/management/bootstrap.py:254-255"),
    2: ("src/nexus/management/bootstrap.py:368-379",),
    3: ("src/nexus/management/bootstrap.py:1-8",
        "src/nexus/management/bootstrap.py:231-237",
        "src/nexus/management/bootstrap.py:249-292",
        "src/nexus/management/bootstrap.py:368-379"),
    4: ("src/nexus/management/bootstrap.py:1-8",
        "src/nexus/management/bootstrap.py:249-292"),
    5: ("src/nexus/management/bootstrap.py:1-8",
        "src/nexus/management/bootstrap.py:368-379"),
    6: ("docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md:69",),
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
    surface = set(dir(handoff_module))
    for forbidden in ("subprocess", "socket", "system", "popen", "requests",
                      "urlopen", "shutil", "os", "sys", "pathlib", "open"):
        assert forbidden not in surface


# --- 2. contract and authority posture ---

def test_contract_is_fixed_string():
    assert CONTRACT == "nexus.first-access-handoff/1"
    assert handoff_projection()["contract"] == CONTRACT


def test_authority_is_pending_and_all_flags_false():
    assert AUTHORITY == "PENDING_AUTHORIZATION"
    result = handoff_projection()
    assert result["authority"] == "PENDING_AUTHORIZATION"
    # Same flag vocabulary as the journey module (lines 29-37).
    assert FLAGS == tuple(journey_module.FLAGS)
    assert isinstance(FLAGS, tuple) and len(FLAGS) == 7
    for flag in FLAGS:
        assert result["flags"][flag] is False
    assert result["host_contacted"] is False
    assert result["runtime_changed"] is False
    assert result["gap_closed"] is False


def test_fixed_vocabulary_constants():
    assert BOOTSTRAP == "src/nexus/management/bootstrap.py"
    assert DEPLOYMENT_SPEC == "docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md"
    result = handoff_projection()
    assert result["bootstrap_source"] == BOOTSTRAP
    assert result["deployment_spec"] == DEPLOYMENT_SPEC
    assert result["journey_stage"] == "first_access"
    assert result["handoff"] == "install_to_first_access"
    assert tuple(result["evidence_vocabulary"]) == FROZEN_EVIDENCE


# --- 3. handoff shape: stable, non-empty, fixed order ---

def test_handoff_is_non_empty_with_frozen_step_order():
    assert len(HANDOFF_STEPS) == len(FROZEN_STEPS)
    assert tuple((s["step"], s["name"]) for s in HANDOFF_STEPS) == FROZEN_STEPS
    result = handoff_projection()
    assert tuple((s["step"], s["name"]) for s in result["steps"]) == FROZEN_STEPS


def test_every_step_has_grounded_dict_shape():
    for step in HANDOFF_STEPS:
        assert isinstance(step, dict)
        assert set(step) == {"step", "name", "action", "evidence", "source"}
        assert isinstance(step["step"], int)
        assert isinstance(step["action"], str) and step["action"]
        assert tuple(step["evidence"]) == FROZEN_EVIDENCE
        assert isinstance(step["source"], tuple) and step["source"]


# --- 4. grounding in the cited files at the cited anchors ---

def test_every_step_cites_existing_files_at_existing_line_anchors():
    for step in HANDOFF_STEPS:
        assert tuple(step["source"]) == FROZEN_SOURCES[step["step"]]
        for citation in step["source"]:
            path_s, _, suffix = citation.rpartition(":")
            path = REPO_ROOT / path_s
            assert path.is_file(), citation
            total = len(path.read_text(encoding="utf-8").splitlines())
            if "-" in suffix:
                start_s, end_s = suffix.split("-")
                start, end = int(start_s), int(end_s)
            else:
                start = end = int(suffix)
            assert 1 <= start <= end <= total, citation


def test_every_step_text_carries_grounded_vocabulary():
    for step in HANDOFF_STEPS:
        blob = step["action"]
        for token in GROUNDED_TOKENS[step["step"]]:
            assert token in blob, (step["name"], token)


# --- 5. deepcopy isolation ---

def test_mutating_projection_does_not_affect_source_data():
    first = handoff_projection()
    first["steps"][0]["action"] = "CANARY_MUTATED"
    first["steps"].append({"step": 99})
    first["flags"]["launch_authorized"] = True
    first["journey_gap"]["closed"] = True
    first["evidence_vocabulary"].append("CANARY_EVIDENCE")

    second = handoff_projection()
    assert second["steps"][0]["action"] != "CANARY_MUTATED"
    assert len(second["steps"]) == len(FROZEN_STEPS)
    for flag in FLAGS:
        assert second["flags"][flag] is False
    assert second["journey_gap"]["closed"] is False
    assert tuple(second["evidence_vocabulary"]) == FROZEN_EVIDENCE
    # Module source data unchanged.
    assert HANDOFF_STEPS[0]["action"] != "CANARY_MUTATED"
    assert JOURNEY_GAP_C["closed"] is False
    assert tuple(handoff_module.EVIDENCE_VOCABULARITY) == FROZEN_EVIDENCE


def test_two_projections_are_equal_and_independent():
    first = handoff_projection()
    second = handoff_projection()
    assert first == second
    assert first["steps"] is not second["steps"]
    assert first["steps"][0] is not second["steps"][0]
    assert first["evidence_vocabulary"] is not second["evidence_vocabulary"]


# --- 6. no caller-echo surface ---

def test_projection_accepts_no_caller_input():
    assert inspect.signature(handoff_projection).parameters == {}


def test_no_hostile_canary_in_any_projection():
    result = handoff_projection()
    _assert_no_canaries(result)
    _assert_no_canaries(HANDOFF_STEPS)
    _assert_no_canaries(JOURNEY_GAP_C)
    _assert_no_canaries(EVIDENCE_VOCABULARITY)


# --- 7. journey gap (c) stays open; journey and producer modules untouched ---

def test_journey_gap_c_is_open_fixed_data():
    assert JOURNEY_GAP_C == {
        "gap": "(c)",
        "name": "install_to_first_access_handoff_projection",
        "stage": "first_access",
        "closed": False,
        "closure_authority": "separate_orchestrator_decision",
        "journey_module": "scripts/management_bootstrap_journey.py",
    }
    result = handoff_projection()
    assert result["journey_gap"] == JOURNEY_GAP_C
    assert result["gap_closed"] is False


def test_journey_module_gap_c_unchanged_after_seam_use():
    handoff_projection()
    row = next(entry for entry in journey_module.MISSING_PIECES
               if entry["gap"] == "(c)")
    assert row["name"] == "install_to_first_access_handoff_projection"
    assert row["closed"] is False
    assert row["stage"] == "first_access"


def test_producer_module_gap_c_unchanged_after_seam_use():
    handoff_projection()
    row = next(entry for entry in producer_module.MISSING_PIECES
               if entry["gap"] == "(c)")
    assert row["name"] == "install_to_first_access_handoff_projection"
    assert row["closed"] is False