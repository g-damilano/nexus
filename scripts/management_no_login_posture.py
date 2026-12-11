"""Pure protected no-login posture contract (fixture-only seam, ND-04).

Contract id: nexus.no-login-posture/1

Defines — purely and fail-closed — the PROTECTED transition into a loopback
no-login posture inside the existing ND-01 profile vocabulary, without any
live auth change. Spec basis (DEPLOYMENT-SPECIFICATION.md):

  - lines 69-71: the qualified single-owner loopback mode opens the default
    web interface without routine account selection, password entry or
    bootstrap-token retrieval; host ownership + loopback/origin/CSRF protection
    are the access boundary; unauthorized LAN/remote and cross-origin requests
    (including malicious websites accessing localhost) are denied; there is no
    login-free remote admin; Simple/Expert disclosure changes disclosure only,
    never OS privilege or destructive-operation permission.
  - line 108 (ND-01 gate): no unintended login removal — flipping auth is a
    protected change requiring explicit qualification, never by inference
    (CURRENT-STATUS: "Target local no-login is not a current auth switch").
  - line 111 (ND-04): trusted-profile loopback page with no routine account
    gate, Simple/Expert guarded interactions, stable local launch; negative
    remote/origin tests and the unchanged protected server path are required.

The frozen ND-01 profile resolver
(scripts.management_deployment_preflight.deployment_profile_contract) is
consumed READ-ONLY: this seam never edits, wraps around or re-decides it. The
resolver's own denials (launch/authentication-change/migration/readiness/routing
all False) are carried forward, never overridden.

This module never inspects a host, runs a process, opens a socket or HTTP
connection, reads or mutates files, state or environment, and never touches the
live server auth posture (no route change, no session-gate change). Caller
values are never echoed: outputs use fixed vocabulary only, so hostile payloads
(paths, credential-bearing URLs, internal hostnames, raw logs) can never appear
in a projection. Every readiness/realization/authority flag is hardcoded False;
host qualification is PENDING_AUTHORIZATION and gates G06/G07/G09/G13/G14 remain
open for qualified runs. This seam projects preconditions, negatives and binding
expectations only; it is not readiness, not an auth switch, and not acceptance.
"""
from scripts.management_deployment_preflight import deployment_profile_contract


CONTRACT = "nexus.no-login-posture/1"

# Same profile/invocation vocabulary as the frozen ND-01 resolver; the pair set
# is mirrored here only for fixed-vocabulary echoing, never re-decided.
PAIRS = (("LOCAL-DOCKER", "local"), ("DIRECT-SERVER", "direct"),
         ("DIRECT-SERVER", "ssh"))

# The only pair for which a no-login transition can be projected: the trusted
# single-owner loopback profile. Server pairs keep the protected account gate.
TRUSTED_LOCAL_PAIR = ("LOCAL-DOCKER", "local")

# Fixed vocabulary.
BINDING_CLASSES = ("loopback_only", "non_loopback", "unknown")
TRUSTED_PROFILE_DECLARATIONS = ("trusted_single_owner_loopback",)
ORIGIN_PROTECTION_FIELDS = ("host", "origin", "csrf")
CHECKS = ("profile_contract_resolved", "loopback_only_binding",
          "verified_loopback", "single_owner_declared",
          "origin_protection_declared", "trusted_profile_declaration")
CHECK_STATUSES = ("satisfied", "denied", "unknown")
NEGATIVE_CASES = ("remote_origin", "cross_origin", "non_loopback_binding",
                  "unknown_origin")
DISCLOSURE_MODES = ("simple", "expert")
DISCLOSURE_POSTURES = ("simple_default", "expert_disclosure_eligible",
                       "fail_closed_default")
OUTCOMES = ("PRECONDITIONS_PROJECTED", "PROTECTED_PATH_GATE_REQUIRED",
            "BLOCKED", "NOT_NEGATIVE_CASE")

# Bounded reason codes; anything unrecognized normalizes to a fail-closed code,
# so caller-supplied text can never enter a result.
CODES = (
    "preconditions_projected",
    "protected_path_gate_required",
    "unsupported_profile_or_invocation",
    "invalid_declaration",
    "binding_not_loopback_only",
    "loopback_binding_not_verified",
    "single_owner_not_declared",
    "origin_protection_not_declared",
    "trusted_profile_declaration_mismatch",
    "cross_origin_denied",
    "non_loopback_binding_denied",
    "remote_origin_denied",
    "invalid_input",
    "no_negative_case_matched",
    "simple_default",
    "expert_disclosure_eligible",
    "fail_closed_default",
)

# All readiness/realization/authority flags are hardcoded False.
FLAGS = (
    "no_login_ready",
    "realized",
    "transition_authorized",
    "authentication_change_authorized",
    "browser_flow_qualified",
    "live_loopback_qualified",
    "host_reboot_qualified",
    "deployment_authorized",
    "live_change_authorized",
)

HOST_QUALIFICATION = "PENDING_AUTHORIZATION"

# ND-04 release gates that remain open for qualified runs.
PENDING_GATES = ("G06", "G07", "G09", "G13", "G14")

# What still stands between a projected precondition set and any real change.
REMAINING_OBLIGATIONS = (
    "explicit_qualification_authorization",
    "actual_browser_and_task_flow",
    "negative_remote_origin_exposure",
    "host_reboot_stable_launch",
    "unchanged_protected_server_path",
)


def _base_result():
    """Fail-closed base: fixed vocabulary, every authority flag False.

    The live posture is never changed by this seam, and no transition is ever
    authorized here — those invariants travel with every projection.
    """
    return {
        "contract": CONTRACT,
        "host_qualification": HOST_QUALIFICATION,
        "pending_gates": PENDING_GATES,
        "live_posture_changed": False,
        "transition_authorized": False,
        "remaining_obligations": REMAINING_OBLIGATIONS,
        "flags": {flag: False for flag in FLAGS},
    }


def _pair_fields(profile, invocation):
    """Fixed-vocabulary echo of the requested pair; arbitrary strings -> None."""
    supported = (isinstance(profile, str) and isinstance(invocation, str)
                 and (profile, invocation) in PAIRS)
    return supported, (profile if supported else None), \
        (invocation if supported else None)


def _check_binding(declared):
    """Return (status, code) for the loopback-only binding declaration."""
    binding = declared.get("binding")
    if not isinstance(binding, dict):
        return "denied", "invalid_declaration"
    cls = binding.get("class")
    if cls == "non_loopback":
        return "denied", "binding_not_loopback_only"
    if cls != "loopback_only":
        # Unknown, missing or hostile class: fail closed.
        return "denied", "invalid_declaration"
    return "satisfied", "preconditions_projected"


def _check_verified(binding):
    """Return (status, code) for the verified-loopback declaration."""
    if not isinstance(binding, dict):
        return "denied", "invalid_declaration"
    verified = binding.get("verified")
    if not isinstance(verified, bool):
        # Missing or non-bool: ambiguous, fail closed.
        return "denied", "invalid_declaration"
    if not verified:
        return "denied", "loopback_binding_not_verified"
    return "satisfied", "preconditions_projected"


def _check_single_owner(declared):
    owner = declared.get("single_owner")
    if not isinstance(owner, bool):
        return "denied", "invalid_declaration"
    if not owner:
        return "denied", "single_owner_not_declared"
    return "satisfied", "preconditions_projected"


def _check_origin_protection(declared):
    protection = declared.get("origin_protection")
    if not isinstance(protection, dict):
        return "denied", "invalid_declaration"
    if not all(protection.get(field) is True for field in ORIGIN_PROTECTION_FIELDS):
        return "denied", "origin_protection_not_declared"
    return "satisfied", "preconditions_projected"


def _check_trusted_declaration(declared):
    declaration = declared.get("trusted_profile_declaration")
    if not isinstance(declaration, str):
        return "denied", "invalid_declaration"
    if declaration not in TRUSTED_PROFILE_DECLARATIONS:
        return "denied", "trusted_profile_declaration_mismatch"
    return "satisfied", "preconditions_projected"


def _checks_for(declared):
    """Evaluate every precondition check in fixed order; never echo inputs."""
    binding = declared.get("binding")
    return {
        "profile_contract_resolved": "satisfied",
        "loopback_only_binding": _check_binding(declared)[0],
        "verified_loopback": _check_verified(binding)[0],
        "single_owner_declared": _check_single_owner(declared)[0],
        "origin_protection_declared": _check_origin_protection(declared)[0],
        "trusted_profile_declaration": _check_trusted_declaration(declared)[0],
    }


def _first_denied_code(declared):
    """First denied/unknown check's code in fixed CHECKS order (deterministic)."""
    binding = declared.get("binding")
    candidates = (
        ("loopback_only_binding", _check_binding(declared)[1]),
        ("verified_loopback", _check_verified(binding)[1]),
        ("single_owner_declared", _check_single_owner(declared)[1]),
        ("origin_protection_declared", _check_origin_protection(declared)[1]),
        ("trusted_profile_declaration",
         _check_trusted_declaration(declared)[1]),
    )
    for name, code in candidates:
        if code != "preconditions_projected":
            return code
    return "preconditions_projected"


def evaluate_preconditions(profile, invocation, declared):
    """Project the no-login preconditions for one declared pair; never grant.

    Only the trusted LOCAL-DOCKER/local pair can project a transition, and only
    when the frozen profile resolver declares the qualified single-owner
    loopback target with the local_no_login gate. Server pairs keep the
    protected account gate (PROTECTED_PATH_GATE_REQUIRED): the protected server
    path is never dropped by this seam. Missing, denied or ambiguous
    declarations fail closed to BLOCKED. Fixture declarations only — this is
    not a host observation and never readiness.
    """
    result = dict(_base_result())
    supported, profile_field, invocation_field = _pair_fields(profile, invocation)
    result["profile"] = profile_field
    result["invocation"] = invocation_field
    if not supported:
        return dict(result, outcome="BLOCKED",
                    code="unsupported_profile_or_invocation",
                    checks={check: "unknown" for check in CHECKS})

    # Read-only consumption of the frozen ND-01 resolver; its denials stand.
    resolved = deployment_profile_contract(profile, invocation)
    trusted_target = (
        resolved["outcome"] == "CONTRACT_ONLY"
        and resolved.get("target_access") == "qualified_single_owner_loopback"
        and "local_no_login" in resolved.get("required_gates", ())
    )
    if not trusted_target:
        return dict(result, outcome="PROTECTED_PATH_GATE_REQUIRED",
                    code="protected_path_gate_required",
                    checks={check: "denied" for check in CHECKS})

    if not isinstance(declared, dict):
        return dict(result, outcome="BLOCKED", code="invalid_declaration",
                    checks={check: "unknown" for check in CHECKS})

    checks = _checks_for(declared)
    if any(status != "satisfied" for status in checks.values()):
        return dict(result, outcome="BLOCKED",
                    code=_first_denied_code(declared), checks=checks)

    # Precondition satisfaction is a fixture projection only: readiness,
    # realization, transition and auth-change flags all remain False, and the
    # remaining obligations (explicit qualification, browser/task flow, negative
    # exposure, reboot, protected path) are always listed.
    return dict(result, outcome="PRECONDITIONS_PROJECTED",
                code="preconditions_projected", checks=checks)


def evaluate_access_attempt(observed):
    """Project negative access-attempt outcomes fail-closed; never grants access.

    Remote origins, cross-origin requests (including malicious websites
    reaching the loopback port), non-loopback bindings, unknown origins and
    ambiguous verification are always denied or blocked. This seam never
    projects gate_not_required: granting the gate decision belongs to the
    qualified access-gate projection, and no negative case can slip through it.
    Observed values are never echoed.
    """
    result = dict(_base_result())
    if not isinstance(observed, dict):
        return dict(result, outcome="BLOCKED", code="invalid_input")
    origin = observed.get("origin")
    cross_origin = observed.get("cross_origin")
    binding_class = observed.get("binding_class")
    if not isinstance(origin, dict) or not isinstance(cross_origin, bool) \
            or not isinstance(binding_class, str):
        return dict(result, outcome="BLOCKED", code="invalid_input")

    if cross_origin:
        return dict(result, outcome="BLOCKED", code="cross_origin_denied")
    if binding_class != "loopback_only":
        return dict(result, outcome="BLOCKED", code="non_loopback_binding_denied")
    if origin.get("class") != "loopback" or origin.get("verified_loopback") is not True:
        # Remote, unknown, or ambiguous loopback claims: fail closed.
        return dict(result, outcome="BLOCKED", code="remote_origin_denied")
    return dict(result, outcome="NOT_NEGATIVE_CASE",
                code="no_negative_case_matched")


def project_disclosure_binding(observed):
    """Project Simple/Expert binding expectations under the no-login posture.

    Simple is the default posture. Expert disclosure is projected only when
    explicitly requested, and an Expert toggle alone grants neither system
    privileges nor permission for destructive operations (spec line 71):
    privileges_granted is hardcoded False in every projection. Unknown or
    missing modes fail closed to the simple default. Observed values are never
    echoed.
    """
    result = dict(_base_result())
    if not isinstance(observed, dict):
        return dict(result, mode="simple", posture="fail_closed_default",
                    expert_disclosure_eligible=False, privileges_granted=False,
                    code="fail_closed_default")

    disclosure = observed.get("disclosure")
    if disclosure is None:
        return dict(result, mode="simple", posture="simple_default",
                    expert_disclosure_eligible=False, privileges_granted=False,
                    code="simple_default")
    if not isinstance(disclosure, dict):
        return dict(result, mode="simple", posture="fail_closed_default",
                    expert_disclosure_eligible=False, privileges_granted=False,
                    code="fail_closed_default")

    mode = disclosure.get("mode")
    if mode == "expert" and disclosure.get("explicit_request") is True:
        return dict(result, mode="expert", posture="expert_disclosure_eligible",
                    expert_disclosure_eligible=True, privileges_granted=False,
                    code="expert_disclosure_eligible")
    # Expert without explicit request falls back to the simple default posture
    # (same semantics as nexus.local-journey/1); simple mode stays simple;
    # unknown or missing modes fail closed explicitly.
    if mode in ("simple", "expert"):
        return dict(result, mode="simple", posture="simple_default",
                    expert_disclosure_eligible=False, privileges_granted=False,
                    code="simple_default")
    return dict(result, mode="simple", posture="fail_closed_default",
                expert_disclosure_eligible=False, privileges_granted=False,
                code="fail_closed_default")


def project_no_login_transition(profile, invocation, declared):
    """Combine preconditions, the negative matrix and binding into one projection.

    Pure and deterministic: the same inputs always yield an identical result,
    and inputs are never mutated. Every projection carries the contract id,
    PENDING_AUTHORIZATION host qualification, all-False authority flags,
    live_posture_changed False and transition_authorized False: the protected
    transition into loopback no-login remains an explicitly qualified change
    (spec line 108), never a live auth switch performed by this seam.
    """
    preconditions = evaluate_preconditions(profile, invocation, declared)
    result = dict(_base_result())
    result["profile"] = preconditions["profile"]
    result["invocation"] = preconditions["invocation"]
    result["outcome"] = preconditions["outcome"]
    result["code"] = preconditions["code"]
    result["checks"] = preconditions["checks"]
    result["negative_cases"] = tuple((case, "denied_by_contract")
                                     for case in NEGATIVE_CASES)
    result["disclosure"] = project_disclosure_binding(
        declared if isinstance(declared, dict) else {})
    return result