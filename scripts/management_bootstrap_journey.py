"""Pure bootstrap journey projection seam (slice S2, obligations map 2026-12-09
§3 item 2): the clean-host install→first-access→browser→service journey as ONE
ordered projection composed from existing landed declarations only.

No installer, adapter, host access or production behavior. The projection
references (never re-qualifies) the canonical profile resolver, the lifecycle
seam, the local-journey and status-projection declarations, and the separately
PASS_SCOPED first-access rows (FA-CHECK, FA-ISSUE95, FA-BOOT, GUI95). Every
authority/readiness flag is hardcoded False; PENDING_AUTHORIZATION is
preserved. The four §2 missing pieces are enumerated as fixed data: row
(a) stays open; row (b) is closed solely under the recorded product-owner
approval rec-0015 with the recorded route scope (direct/native server
route composed; local Docker route composition open as rec-0016); row
(c) is closed solely under the recorded product-owner approval rec-0008
and row (d) solely under the recorded product-owner approval rec-0011
(per-gap decisions, 2026-12-26), with the rec-0007 web-only first-access
requirement documented by the handoff projection seam. A fixture or caller
can never close a piece — not even (b), (c) or (d): evaluate_journey refuses
every closure claim. No process, filesystem, network or mutation; caller
values are never echoed.
"""
from copy import deepcopy

from scripts.management_deployment_preflight import deployment_profile_contract


CONTRACT = "nexus.bootstrap-journey/1"

# One ordered journey; order is fixed vocabulary, never caller-supplied.
STAGES = ("install", "first_access", "browser", "service")

# The projection never qualifies a host; it composes declarations only.
HOST_QUALIFICATION = "not_host_qualified"

# Authority/readiness vocabulary inherited from the lifecycle seam
# (scripts/management_deployment_lifecycle.FLAGS); False in every result.
FLAGS = (
    "launch_authorized",
    "provisioning_authorized",
    "state_written",
    "authentication_change_authorized",
    "migration_authorized",
    "management_ready",
    "routing_verified",
)

# Fixed per-stage evidence vocabulary: references to landed declarations and
# receipts only. Module names are declaration identifiers (same style as
# lifecycle ALIGNED_EVIDENCE); row ids are separately PASS_SCOPED receipts;
# paths name the source/entrypoint files the stages bind to.
STAGE_EVIDENCE = {
    "install": (
        "management_deployment_preflight",
        "management_deployment_lifecycle",
        "DEP-CHECK",
        "DEP-ART",
        "DEP-IMG95",
        "DEP-START95",
    ),
    "first_access": (
        "FA-CHECK",
        "FA-ISSUE95",
        "FA-BOOT",
        "GUI95",
        "src/nexus/management/bootstrap.py",
    ),
    "browser": (
        "management_local_journey",
        "management_status_projection",
    ),
    "service": (
        "management_deployment_lifecycle",
        "docker/entrypoint.sh",
        "docker/compose.management.yaml",
    ),
}

# The four §2 missing pieces, enumerated as fixed data (map 2026-12-09
# §2 rows Install/First-access/Service). Gap lettering follows the map.
# Row (a) stays open; row (b) is closed solely under the recorded
# product-owner approval rec-0015 (direct/native server route composed;
# local Docker route composition open as rec-0016); row (c) is closed
# solely under the recorded product-owner approval rec-0008 and row (d)
# solely under the recorded product-owner approval rec-0011. This
# enumeration is the only missing-piece source; nothing here computes
# closure and no fixture or caller claim is ever consumed (evaluate_journey
# refuses closure claims).
MISSING_PIECES = (
    {
        "gap": "(a)",
        "name": "release_build_context_allowlist_audit",
        "stage": "install",
        "closed": False,
    },
    {
        "gap": "(b)",
        "name": "ordinary_install_procedure_composition",
        "stage": "install",
        "closed": True,
        "closure_authority": "rec-0015",
        "route_scope": {
            "direct_native_server": "composed",
            "local_docker": {"status": "open", "gap": "rec-0016"},
        },
    },
    {
        "gap": "(c)",
        "name": "install_to_first_access_handoff_projection",
        "stage": "first_access",
        "closed": True,
        "closure_authority": "rec-0008",
    },
    {
        "gap": "(d)",
        "name": "legacy_path_separation_declaration",
        "stage": "service",
        "closed": True,
        "closure_authority": "rec-0011",
    },
)


def _fail(code):
    result = {"contract": CONTRACT, "outcome": "BLOCKED", "code": code}
    for flag in FLAGS:
        result[flag] = False
    return result


def _projected(resolved, outcome, code):
    """Declaration body; evidence/gaps come from fixed vocabulary only."""
    result = dict(_fail(code))
    result.update(
        outcome=outcome,
        code=code,
        profile=resolved["profile"],
        invocation=resolved["invocation"],
        adapter=resolved["adapter"],
        stages=STAGES,
        stage_evidence={stage: STAGE_EVIDENCE[stage] for stage in STAGES},
        missing_pieces=deepcopy(list(MISSING_PIECES)),
        host_qualification=HOST_QUALIFICATION,
    )
    return result


def journey_contract(profile, invocation):
    """Declare the ordered bootstrap journey for one resolved ND-01 pair only.

    Never inspects or authorizes a host; it declares the recorded rec-0015
    closure of row (b) (native route only), the recorded rec-0008 closure of
    row (c) and the recorded rec-0011 closure of row (d) as fixed data and
    claims no other closure.
    """
    resolved = deployment_profile_contract(profile, invocation)
    if resolved["outcome"] != "CONTRACT_ONLY":
        return _fail("unsupported_profile_or_invocation")
    return _projected(resolved, "CONTRACT_ONLY", "explicit_profile_resolved")


def evaluate_journey(observed, profile, invocation):
    """Fail-closed composition over fixture observations.

    Accepts only the fixed stage vocabulary, requires each stage's evidence to
    match the landed declarations exactly, and refuses any closure claim: a
    fixture cannot turn a missing piece into a closed one (BLOCKED
    gap_closure_unauthorized). Observed values are never echoed into results.
    """
    resolved = deployment_profile_contract(profile, invocation)
    if resolved["outcome"] != "CONTRACT_ONLY":
        return _fail("unsupported_profile_or_invocation")
    if not isinstance(observed, dict) or not all(
            isinstance(key, str) for key in observed):
        return _fail("invalid_observation")
    if any(key not in STAGES for key in observed):
        return _fail("unknown_journey_stage")
    missing = tuple(stage for stage in STAGES if stage not in observed)
    if missing:
        result = dict(_fail("insufficient_observation"))
        result["missing_stages"] = missing
        return result
    for stage in STAGES:
        entry = observed[stage]
        if not isinstance(entry, dict):
            return _fail("invalid_observation")
        if entry.get("missing_piece_closed"):
            return _fail("gap_closure_unauthorized")
        evidence = entry.get("evidence")
        if not isinstance(evidence, list) or not all(
                isinstance(item, str) for item in evidence):
            return _fail("invalid_observation")
        if tuple(evidence) != STAGE_EVIDENCE[stage]:
            return _fail("stage_evidence_mismatch")
    return _projected(resolved, "OK", "journey_projection_composed")
