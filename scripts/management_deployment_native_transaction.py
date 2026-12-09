"""ND-06 native target-side transaction evaluation seam (fixture-only).

Maps structured native Debian/systemd fixture observations into per-phase
OK/CONFLICT/UNKNOWN/BLOCKED results under the frozen
``nexus.deployment-lifecycle/1`` contract imported from
scripts.management_deployment_lifecycle (single canonical source; phase logic,
FLAGS and fail-closed defaults are never duplicated here).

Scope boundaries:
- Pure: no process, filesystem, network, apt/systemd/docker execution or
  mutation. Every observation is supplied by the caller as fixture data.
- Fixture evidence only. This seam does NOT qualify a real native server;
  actual APT/systemd host install, remote browser access, client routing and
  reboot remain PENDING AUTHORIZATION (G06/G08/G09/G13/G14 unqualified on
  real hosts).
- Native only. Container-shaped observations are rejected, never substituted:
  a Docker replay does not qualify a native host target (direct-server
  command-v1 clause). No Docker substitution is offered here.
- Fail-closed: missing or invalid observations yield BLOCKED/UNKNOWN with all
  seven authority flags False; unsupported profile/invocation yields BLOCKED.
- No echo: observed values are consumed, never reproduced in any result.
"""
from scripts.management_deployment_lifecycle import (
    CONTRACT, FLAGS, PHASES, _fail, evaluate_lifecycle, lifecycle_contract,
)

PROFILE = "DIRECT-SERVER"
INVOCATIONS = ("direct", "ssh")
TARGET_FORM = "native_systemd_host"
HOST_QUALIFICATION = "PENDING_AUTHORIZATION"


def native_transaction_contract(profile=PROFILE, invocation="direct"):
    """Declare the lifecycle obligation for one resolved native ND-01 pair,
    with the fixture-only/native-qualification status stated alongside."""
    result = lifecycle_contract(profile, invocation)
    result["target_form"] = TARGET_FORM
    result["host_qualification"] = HOST_QUALIFICATION
    return result


def _map_phase_fields(phase, observed):
    """Project native fixture vocabulary onto canonical lifecycle fields.

    Declared native constants only; no observed value is copied into the
    returned projection beyond the canonical per-phase keys.
    """
    def flag(field):
        value = observed.get(field)
        return value if isinstance(value, bool) else None

    if phase == "fresh":
        return {"existing_nexus": flag("existing_nexus")}
    if phase == "existing":
        return {"existing_nexus": flag("existing_nexus"),
                "state_preserved": flag("state_preserved")}
    if phase == "conflict":
        collisions = observed.get("unit_path_collisions")
        canonical = {"conflicting_workloads": collisions}
        if not isinstance(collisions, list):
            canonical["conflicting_workloads"] = None
        return canonical
    if phase == "failed":
        return {"failure_recorded": flag("failure_recorded"),
                "management_ready_claimed": flag("management_ready_claimed")}
    if phase == "retry":
        return {"retry_is_idempotent": flag("retry_is_idempotent"),
                "state_preserved": flag("state_preserved")}
    if phase == "restart":
        signal = observed.get("shutdown_signal")
        return {"shutdown_signal": signal if isinstance(signal, str) else None,
                "state_preserved": flag("state_preserved")}
    if phase == "reboot":
        return {"reboot_preserves_state": flag("reboot_preserves_state"),
                "sessions_revoked": flag("sessions_revoked")}
    return {"prior_workloads_preserved": flag("prior_workloads_preserved")}


def evaluate_native_transaction(observed, profile=PROFILE, invocation="direct",
                                phase=None):
    """Evaluate one lifecycle phase over native fixture observations.

    Fails closed before any phase logic when the observation is malformed, the
    target is not confirmed native, the systemd manager is absent, or the
    profile/invocation pair does not resolve to the native adapter. Delegates
    all phase semantics to evaluate_lifecycle (frozen contract).
    """
    if not isinstance(observed, dict) or not all(
            isinstance(k, str) for k in observed):
        return _fail("invalid_observation")
    if profile != PROFILE or invocation not in INVOCATIONS:
        return _fail("unsupported_profile_or_invocation")
    if not isinstance(phase, str) or phase not in PHASES:
        return _fail("invalid_lifecycle_phase")

    form = observed.get("target_form")
    if form == "container":
        return _fail("container_target_not_native")
    if form != TARGET_FORM:
        return _fail("native_target_unconfirmed")

    manager = observed.get("systemd_manager_present")
    if not isinstance(manager, bool):
        return _fail("native_target_unconfirmed")
    if not manager:
        return _fail("systemd_manager_absent")

    result = evaluate_lifecycle(_map_phase_fields(phase, observed),
                                profile, invocation, phase)
    result["fixture_only"] = True
    result["host_qualification"] = HOST_QUALIFICATION
    return result


def evaluate_native_phases(observed, profile=PROFILE, invocation="direct"):
    """Evaluate every lifecycle phase over one native fixture observation set;
    returns an ordered tuple of per-phase results. No aggregation, no flags."""
    return tuple(evaluate_native_transaction(observed, profile, invocation, phase)
                 for phase in PHASES)


__all__ = ["CONTRACT", "FLAGS", "HOST_QUALIFICATION", "INVOCATIONS", "PHASES",
           "PROFILE", "TARGET_FORM", "evaluate_native_phases",
           "evaluate_native_transaction", "native_transaction_contract"]