"""Pure ND-04 local vertical journey projection (fixture-only seam).

Contract id: nexus.local-journey/1

Projects, over normalized fixture observations only:
  (a) the trusted-local access-gate decision — a loopback-qualified LOCAL
      origin under the trusted LOCAL-DOCKER/local profile projects no routine
      account gate; qualified remote origins keep the account gate; unknown,
      ambiguous or malformed origins fail closed to BLOCKED (negative
      remote/origin tests per DEPLOYMENT-SPECIFICATION.md section 0.8, ND-04
      row, line 111);
  (b) Simple/Expert progressive-disclosure eligibility — expert disclosure is
      projected only when explicitly requested against an eligible journey;
      simple is the default posture and unknown modes fail closed to it;
  (c) stable local startup/launch posture — idempotent start (already_running),
      fresh start (started) and failed_start are distinct fixed states; a
      failed start never claims running.

The protected server path is never dropped by this seam: only the trusted
LOCAL-DOCKER/local profile can project gate_not_required. Flow-level
comparison (actual task flows, not only static screenshots, per the section
0.8 comparison directive, line 118) is deferred to qualified runs; this seam
projects gate/disclosure decisions only.

This module never inspects a host, runs a process, opens a socket or HTTP
connection, reads or mutates files, state or environment. Every authority and
readiness flag is hardcoded False and host qualification is
PENDING_AUTHORIZATION. Output is sanitized by fixed vocabulary: observed
values are never echoed, so hostile payloads (paths, credential-bearing URLs,
arbitrary strings, raw logs) can never appear in a projection. Actual browser
qualification, host-reboot qualification, live loopback qualification and the
gates G06/G07/G09/G13/G14 remain PENDING AUTHORIZATION and are owned by
qualified runs.
"""

CONTRACT = "nexus.local-journey/1"

# Same profile/invocation pairs as the ND-02/ND-05 seams.
PAIRS = (("LOCAL-DOCKER", "local"), ("DIRECT-SERVER", "direct"), ("DIRECT-SERVER", "ssh"))

# The trusted-local journey pair: the only pair that can drop the routine gate.
TRUSTED_LOCAL_PAIR = ("LOCAL-DOCKER", "local")

# Fixed vocabulary.
ORIGIN_CLASSES = ("loopback", "remote", "unknown")
GATE_OUTCOMES = ("gate_not_required", "gate_required", "blocked")
GATE_POSTURES = ("local_loopback_no_routine_gate", "account_gate_required", "fail_closed_blocked")
DISCLOSURE_MODES = ("simple", "expert")
DISCLOSURE_POSTURES = ("simple_default", "expert_disclosure_eligible", "fail_closed_default")
STARTUP_STATES = ("started", "already_running", "failed_start", "unknown")

# Bounded reason/state codes; anything unrecognized normalizes to a fail-closed
# code, so caller-supplied text can never enter a result.
CODES = (
    "local_loopback_no_routine_gate",
    "account_gate_required",
    "invalid_input",
    "unsupported_profile_or_invocation",
    "simple_default",
    "expert_disclosure_eligible",
    "fail_closed_default",
    "started",
    "already_running",
    "startup_failed",
    "unknown_state",
)

# All authority/readiness flags are hardcoded False.
FLAGS = (
    "browser_flow_qualified",
    "startup_replay_qualified",
    "host_reboot_qualified",
    "loopback_live_qualified",
    "deployment_authorized",
    "live_change_authorized",
)

HOST_QUALIFICATION = "PENDING_AUTHORIZATION"

# ND-04 release gates that remain open for qualified runs.
PENDING_GATES = ("G06", "G07", "G09", "G13", "G14")


def _is_bool(value):
    return isinstance(value, bool)


def _base_result():
    """Fail-closed base: fixed vocabulary, every authority flag hardcoded False."""
    return {
        "contract": CONTRACT,
        "host_qualification": HOST_QUALIFICATION,
        "pending_gates": PENDING_GATES,
        "flags": {flag: False for flag in FLAGS},
    }


def project_access_gate(observed, profile, invocation):
    """Project the trusted-local access-gate decision purely; never grant access.

    Fail closed: unknown/ambiguous origins, malformed input and unsupported
    pairs project BLOCKED. Only the trusted LOCAL-DOCKER/local profile with a
    loopback-qualified origin drops the routine gate; the protected server
    path always keeps the account gate here. Observed values are never echoed.
    """
    result = dict(_base_result())
    # Emit profile/invocation only from the known-pair vocabulary; arbitrary
    # caller-supplied strings are never echoed into a result.
    pair_supported = (isinstance(profile, str) and isinstance(invocation, str)
                      and (profile, invocation) in PAIRS)
    result["profile"] = profile if pair_supported else None
    result["invocation"] = invocation if pair_supported else None
    if not pair_supported:
        return dict(result, outcome="blocked", posture="fail_closed_blocked",
                    code="unsupported_profile_or_invocation")
    if not isinstance(observed, dict):
        return dict(result, outcome="blocked", posture="fail_closed_blocked", code="invalid_input")

    origin = observed.get("origin")
    if not isinstance(origin, dict):
        return dict(result, outcome="blocked", posture="fail_closed_blocked", code="invalid_input")

    origin_class = origin.get("class")
    verified = origin.get("verified_loopback")
    if not isinstance(origin_class, str) or origin_class not in ORIGIN_CLASSES or not _is_bool(verified):
        # Unknown class or ambiguous verification: fail closed.
        return dict(result, outcome="blocked", posture="fail_closed_blocked", code="invalid_input")

    if origin_class == "loopback" and verified:
        if (profile, invocation) == TRUSTED_LOCAL_PAIR:
            return dict(result, outcome="gate_not_required",
                        posture="local_loopback_no_routine_gate",
                        code="local_loopback_no_routine_gate")
        # Protected server path: the routine account gate always stays, even
        # for a loopback-qualified origin under a non-trusted profile.
        return dict(result, outcome="gate_required",
                    posture="account_gate_required", code="account_gate_required")
    if origin_class == "remote" and not verified:
        # Qualified remote origin: the routine account gate stays.
        return dict(result, outcome="gate_required",
                    posture="account_gate_required", code="account_gate_required")
    # Unknown origin, or a class/verification combination that is ambiguous
    # (e.g. remote claiming verified loopback): fail closed.
    return dict(result, outcome="blocked", posture="fail_closed_blocked", code="invalid_input")


def project_disclosure(observed):
    """Project Simple/Expert progressive-disclosure eligibility purely.

    Simple is the default posture. Expert disclosure is projected only when
    explicitly requested; unknown or missing modes fail closed to the simple
    default. Observed values are never echoed.
    """
    result = dict(_base_result())
    if not isinstance(observed, dict):
        return dict(result, mode="simple", posture="fail_closed_default",
                    expert_disclosure_eligible=False, code="fail_closed_default")

    disclosure = observed.get("disclosure")
    if disclosure is None:
        return dict(result, mode="simple", posture="simple_default",
                    expert_disclosure_eligible=False, code="simple_default")
    if not isinstance(disclosure, dict):
        return dict(result, mode="simple", posture="fail_closed_default",
                    expert_disclosure_eligible=False, code="fail_closed_default")

    mode = disclosure.get("mode")
    if mode == "expert":
        if disclosure.get("explicit_request") is True:
            return dict(result, mode="expert", posture="expert_disclosure_eligible",
                        expert_disclosure_eligible=True, code="expert_disclosure_eligible")
        # Not explicitly requested: fall back to the simple default posture.
        return dict(result, mode="simple", posture="simple_default",
                    expert_disclosure_eligible=False, code="simple_default")
    if mode == "simple":
        return dict(result, mode="simple", posture="simple_default",
                    expert_disclosure_eligible=False, code="simple_default")
    # Unknown or missing mode: fail closed to the simple default.
    return dict(result, mode="simple", posture="fail_closed_default",
                expert_disclosure_eligible=False, code="fail_closed_default")


def project_startup(observed):
    """Project stable local startup/launch posture purely.

    started and already_running (idempotent retry) are distinct fixed states;
    failed_start never claims running. Unknown or missing states fail closed
    to unknown. Observed values are never echoed.
    """
    result = dict(_base_result())
    startup = observed.get("startup") if isinstance(observed, dict) else None
    if not isinstance(startup, dict):
        return dict(result, state="unknown", running=False, code="unknown_state")

    state = startup.get("state")
    if state == "started":
        return dict(result, state="started", running=True, code="started")
    if state == "already_running":
        return dict(result, state="already_running", running=True, code="already_running")
    if state == "failed":
        return dict(result, state="failed_start", running=False, code="startup_failed")
    return dict(result, state="unknown", running=False, code="unknown_state")


def project_local_journey(observed, profile, invocation):
    """Combine the three ND-04 sub-postures into one fixture-only projection.

    Pure and deterministic: the same observation always yields an identical
    result, and the observation is never mutated. Every sub-projection
    carries the contract id, PENDING_AUTHORIZATION host qualification and
    all-False authority flags.
    """
    result = dict(_base_result())
    # Same fixed-vocabulary restriction as project_access_gate: arbitrary
    # caller-supplied profile/invocation strings are never echoed.
    pair_supported = (isinstance(profile, str) and isinstance(invocation, str)
                      and (profile, invocation) in PAIRS)
    result["profile"] = profile if pair_supported else None
    result["invocation"] = invocation if pair_supported else None
    result["access_gate"] = project_access_gate(observed, profile, invocation)
    result["disclosure"] = project_disclosure(observed)
    result["startup"] = project_startup(observed)
    return result
