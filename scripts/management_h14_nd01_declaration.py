"""Pure H14/ND-01 declaration and composition seam (count-149 slice).

Contract id: nexus.h14-nd01-declaration/1

Declares — purely and fail-closed — the disposition of the H14 config-present
runtime leg and composes the ND-01 no-login posture contract read-only, in ONE
declaration with no production behavior. Ledger basis
(docs/web-control-centre/remaining-slice-ledger-20261209.md):

  - line 62 (§1 H14 row): "Image-level `docker build/run` qualification; bash
    execution of `run-runtime.sh` | Out of authority (DEP-IMG95-style host
    unit); structural parsing only stands".
  - line 79 (§2a owner revision, H14 row): image-level build/run and
    in-container `run-runtime.sh` execution owner-authorized on this host for
    the preview; "formal qualification record pending. Not yet an H14 closure
    claim."

This slice addresses the §1 image build/run + `run-runtime.sh` sense of H14
(NOT the 2026-12-11 reproducibility sense recorded elsewhere). The leg
disposition declared here:

  - Config-present runtime leg: GATED, reason `would_attempt_vpn_operation`.
    docker/run-runtime.sh lines 23-26 export NEXUS_CONFIG_PATH/NEXUS_LOG_DIR
    and exec `python -m nexus.runtime_service "$CONFIG_PATH"`;
    src/nexus/runtime_service.py lines 11-28 build NexusRuntime.from_config
    and run_forever() — ACTUAL VPN runtime execution. The H14 leg receipt
    (docs/web-control-centre/local-docker-preview-h14-runtime-leg-receipt-
    20261220.md lines 81-83) records verbatim: "The config-present runtime leg
    (actual `nexus.runtime_service` execution) REMAINS GATED — it would
    attempt VPN operation and was explicitly out of scope; it was not run."
    Closing it needs separate live authority plus a VPN-safe config.
  - Guard legs A (missing config -> exit 1, run-runtime.sh lines 8-11) and B
    (regions-dir guard -> exit 1, run-runtime.sh lines 15-21): PASS as observed
    in the H14 leg receipt (count-124 evidence); recorded as fixed data here,
    never re-qualified.

Spec basis (docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md):

  - line 69: the qualified single-owner loopback mode opens the default web
    interface without routine account gate; host ownership + loopback/origin/
    CSRF are the boundary; no login-free remote admin.
  - line 108 (ND-01 gate): "no unintended login removal" — flipping auth is a
    protected change requiring explicit qualification, never by inference.

docs/web-control-centre/deployment-profiles-v1.md lines 73-74: installer code
must not consume `target_access` as a runtime auth switch — nothing here does.

The frozen ND-01 profile resolver
(scripts.management_deployment_preflight.deployment_profile_contract) and the
ND-04 posture contract (scripts.management_no_login_posture) are consumed
READ-ONLY: this seam never edits, wraps around or re-decides either, and their
denials are carried forward, never overridden. The bootstrap journey module is
NOT consumed: its service-stage evidence is management_deployment_lifecycle +
docker/entrypoint.sh + docker/compose.management.yaml and does not include
run-runtime.sh, so this seam claims no journey-stage evidence and never
touches MISSING_PIECES or any journey flag.

This module never inspects a host, runs a process, opens a socket or HTTP
connection, reads or mutates files, state or environment, and never touches
the live auth posture. Caller values are never echoed: outputs use fixed
vocabulary only, so hostile payloads can never appear in a projection; unknown
inputs normalize to fail-closed reason codes. Every readiness/realization/
authority flag is hardcoded False; host qualification is PENDING_AUTHORIZATION.
No leg is ever claimed closed, no-login is never claimed enabled, and H14
closure is never claimed. No config key, env var, CLI flag or installation.json
field is added by this slice; declaration only.
"""
from scripts.management_deployment_preflight import deployment_profile_contract
from scripts.management_no_login_posture import (
    FLAGS as POSTURE_FLAGS,
    HOST_QUALIFICATION as POSTURE_HOST_QUALIFICATION,
    PENDING_GATES,
    REMAINING_OBLIGATIONS,
    TRUSTED_LOCAL_PAIR,
    project_no_login_transition,
)


CONTRACT = "nexus.h14-nd01-declaration/1"

# Same profile/invocation vocabulary as the frozen ND-01 resolver; mirrored
# here only for fixed-vocabulary echoing, never re-decided.
PAIRS = (("LOCAL-DOCKER", "local"), ("DIRECT-SERVER", "direct"),
         ("DIRECT-SERVER", "ssh"))

# Fixed outcome vocabulary. DECLARATION_COMPOSED means the declaration body
# (gated leg + read-only posture composition) was composed for the trusted
# local pair; it is NOT readiness, NOT H14 closure and NOT no-login enablement.
OUTCOMES = ("DECLARATION_COMPOSED", "PROTECTED_PATH_GATE_REQUIRED", "BLOCKED")

# Bounded reason codes; anything unrecognized normalizes to a fail-closed code,
# so caller-supplied text can never enter a result (posture CODES pattern).
CODES = (
    "declaration_composed",
    "protected_path_gate_required",
    "unsupported_profile_or_invocation",
    "invalid_input",
)

# Authority/readiness flags; hardcoded False in every result (posture flag
# vocabulary inherited unchanged, plus this seam's own declaration flags).
FLAGS = (
    "no_login_ready",
    "realized",
    "transition_authorized",
    "authentication_change_authorized",
    "h14_runtime_leg_authorized",
    "h14_leg_closed",
    "deployment_authorized",
    "live_change_authorized",
)

HOST_QUALIFICATION = "PENDING_AUTHORIZATION"

# H14 fixed references (ledger rows and spec gate); declaration data only.
LEDGER_REFERENCES = (
    "docs/web-control-centre/remaining-slice-ledger-20261209.md:62",
    "docs/web-control-centre/remaining-slice-ledger-20261209.md:79",
)
SPEC_GATE_REFERENCES = ("docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md:108",)

# Guard legs A/B: PASS as observed in the H14 leg receipt (count-124). Fixed
# data recorded here; this seam never re-qualifies them and never runs them.
H14_GUARD_LEGS = (
    {
        "leg": "A",
        "name": "missing_config_guard",
        "source": "docker/run-runtime.sh:8-11",
        "status": "PASS",
        "evidence": "count-124",
        "requalified_here": False,
    },
    {
        "leg": "B",
        "name": "regions_dir_guard",
        "source": "docker/run-runtime.sh:15-21",
        "status": "PASS",
        "evidence": "count-124",
        "requalified_here": False,
    },
)

# The open H14 obligation: the config-present runtime leg, gated with reason.
# This enumeration is the only leg-disposition source; nothing here computes,
# closes or consumes closure claims.
H14_OPEN_OBLIGATIONS = (
    {
        "leg": "config_present_runtime",
        "name": "runtime_service_config_present_leg",
        "status": "GATED",
        "reason": "would_attempt_vpn_operation",
        # docker/run-runtime.sh:23-26 exports NEXUS_CONFIG_PATH/NEXUS_LOG_DIR
        # and execs `python -m nexus.runtime_service "$CONFIG_PATH"`;
        # src/nexus/runtime_service.py:11-28 builds NexusRuntime.from_config
        # and run_forever() — ACTUAL VPN runtime execution.
        "source": ("docker/run-runtime.sh:23-26",
                   "src/nexus/runtime_service.py:11-28"),
        "closure_authority": "separate_live_authority_plus_vpn_safe_config",
        "closed": False,
    },
)


def _base_result():
    """Fail-closed base: fixed vocabulary, every authority flag False.

    The live posture is never changed by this seam, no leg is ever claimed
    closed and no transition is ever authorized here — those invariants travel
    with every projection.
    """
    return {
        "contract": CONTRACT,
        "host_qualification": HOST_QUALIFICATION,
        "pending_gates": PENDING_GATES,
        "flags": {flag: False for flag in FLAGS},
        "h14_open_obligations": H14_OPEN_OBLIGATIONS,
        "h14_guard_legs": H14_GUARD_LEGS,
        "ledger_references": LEDGER_REFERENCES,
        "spec_gate_references": SPEC_GATE_REFERENCES,
        "live_posture_changed": False,
        "h14_closure_claimed": False,
        "no_login_enabled_claimed": False,
    }


def _fail(code):
    """Fail-closed result for unrecognized or hostile input."""
    result = dict(_base_result())
    result["profile"] = None
    result["invocation"] = None
    return dict(result, outcome="BLOCKED", code=code)


def declaration(profile, invocation):
    """Declare the H14 leg disposition and compose the ND-01 posture.

    The frozen resolver is consumed read-only; unsupported pairs fail closed.
    The trusted LOCAL-DOCKER/local pair carries the ND-04 posture projection
    (project_no_login_transition, read-only) with an empty declaration — the
    posture's own fail-closed BLOCKED denial stands and is never overridden:
    no-login preconditions are not declared or qualified by this seam, and
    transition_authorized stays False (spec line 108 gate: no unintended login
    removal). Server pairs keep the protected account gate
    (PROTECTED_PATH_GATE_REQUIRED); the protected server path is never dropped.
    Caller values are never echoed; unknown inputs normalize to fail-closed
    codes. This is never readiness, never an auth switch and never acceptance.
    """
    if not isinstance(profile, str) or not isinstance(invocation, str):
        return _fail("invalid_input")

    # Read-only consumption of the frozen ND-01 resolver; its denials stand.
    resolved = deployment_profile_contract(profile, invocation)
    if resolved["outcome"] != "CONTRACT_ONLY":
        return _fail("unsupported_profile_or_invocation")

    result = dict(_base_result())
    # Fixed-vocabulary echo of the resolved pair only.
    result["profile"] = resolved["profile"]
    result["invocation"] = resolved["invocation"]

    if (profile, invocation) != TRUSTED_LOCAL_PAIR:
        # Server pairs: the protected account gate stands; no posture
        # projection is composed for them (resolver adapter native_systemd).
        return dict(result, outcome="PROTECTED_PATH_GATE_REQUIRED",
                    code="protected_path_gate_required")

    # Trusted local pair: compose the ND-01 posture read-only. The empty
    # declaration makes the posture projection fail closed to BLOCKED —
    # honest: this seam declares no fixture satisfaction and never qualifies
    # the transition. The posture's denials are carried forward verbatim.
    posture_projection = project_no_login_transition(profile, invocation, {})
    result["posture_projection"] = posture_projection
    result["posture_outcome"] = posture_projection["outcome"]
    result["posture_code"] = posture_projection["code"]
    result["remaining_obligations"] = REMAINING_OBLIGATIONS
    return dict(result, outcome="DECLARATION_COMPOSED",
                code="declaration_composed")


def posture_flag_vocabulary():
    """Fixed posture flag vocabulary (read-only reference data).

    Exposed for oracle pins only: importing or calling this seam never mutates
    the posture module's flags.
    """
    return tuple(POSTURE_FLAGS)


def posture_host_qualification():
    """Fixed posture host qualification (read-only reference data)."""
    return POSTURE_HOST_QUALIFICATION
