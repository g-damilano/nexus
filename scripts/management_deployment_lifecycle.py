"""Pure deployment lifecycle contract seam (ND-03). Not an installer, adapter,
or host transaction.

Consumes the ND-01 profile/transport pair set via
scripts.management_deployment_preflight.deployment_profile_contract (single
canonical resolver; no duplication). Declares the lifecycle phases a qualified
adapter must cover, evaluates structured fixture observations fail-closed, and
compares the current manual/container path against the planned local installer
path declaratively. No process, filesystem, network or mutation; caller values
are never echoed and no secret material is accepted or reproduced.

Vocabulary aligns with already-qualified evidence, referenced not re-qualified:
restart/recreate/idle_sigkill (scripts/management_container_qualify.py),
SIGTERM/SIGINT graceful shutdown (src/nexus/management/container_transport.py),
versioned releases and rollback (src/nexus/management/service_packaging.py),
shared-tunnel-safe stop (docs/web-control-centre/round-08-shared-lifecycle.md).
"""
from scripts.management_deployment_preflight import deployment_profile_contract


CONTRACT = "nexus.deployment-lifecycle/1"
PHASES = ("fresh", "existing", "conflict", "failed", "retry", "restart", "reboot",
          "prior_workloads")
ALIGNED_EVIDENCE = ("container_qualify", "container_transport", "service_packaging",
                    "round-08-shared-lifecycle")
FLAGS = ("launch_authorized", "provisioning_authorized", "state_written",
         "authentication_change_authorized", "migration_authorized",
         "management_ready", "routing_verified")

PATH_DIMENSIONS = ("state_directory", "state_owner", "management_port",
                   "shared_state", "lifecycle_phases")


def _fail(code):
    result = {"contract": CONTRACT, "outcome": "BLOCKED", "code": code}
    for flag in FLAGS:
        result[flag] = False
    return result


def lifecycle_contract(profile, invocation):
    """Declare the lifecycle obligation for one resolved ND-01 pair only."""
    resolved = deployment_profile_contract(profile, invocation)
    if resolved["outcome"] != "CONTRACT_ONLY":
        return _fail("unsupported_profile_or_invocation")
    result = dict(_fail("explicit_profile_resolved"))
    result.update(outcome="CONTRACT_ONLY", code="explicit_profile_resolved",
                  profile=profile, invocation=invocation,
                  adapter=resolved["adapter"], phases=PHASES,
                  aligned_evidence=ALIGNED_EVIDENCE)
    return result


def _check(phase, observed):
    """Return (status, code, conflicts) for one phase; never echoes observed."""
    def unknown(code="insufficient_observation"):
        return ("UNKNOWN", code, ())

    def conflict(code):
        return ("CONFLICT", code, (code,))

    def boolean(field):
        value = observed.get(field)
        if not isinstance(value, bool):
            return None
        return value

    if phase == "fresh":
        existing = boolean("existing_nexus")
        if existing is None:
            return unknown()
        return conflict("unexpected_existing_installation") if existing \
            else ("OK", "fresh_installation_observed", ())
    if phase == "existing":
        existing, preserved = boolean("existing_nexus"), boolean("state_preserved")
        if existing is None or preserved is None:
            return unknown()
        return conflict("state_not_preserved") if not preserved else \
            ("OK", "existing_installation_state_preserved", ())
    if phase == "conflict":
        conflicts = observed.get("conflicting_workloads")
        if not isinstance(conflicts, list):
            return unknown()
        return conflict("lifecycle_conflicts_found") if conflicts else \
            ("OK", "no_lifecycle_conflicts_observed", ())
    if phase == "failed":
        failure, ready = boolean("failure_recorded"), boolean("management_ready_claimed")
        if failure is None or ready is None:
            return unknown()
        if not failure:
            return conflict("failure_not_recorded")
        return conflict("failed_installation_claims_ready") if ready else \
            ("OK", "failure_recorded_without_readiness", ())
    if phase == "retry":
        idempotent, state = boolean("retry_is_idempotent"), boolean("state_preserved")
        if idempotent is None or state is None:
            return unknown()
        if not idempotent:
            return conflict("retry_not_idempotent")
        return conflict("retry_loses_state") if not state else \
            ("OK", "idempotent_retry_preserves_state", ())
    if phase == "restart":
        signal, preserved = observed.get("shutdown_signal"), boolean("state_preserved")
        if preserved is None:
            return unknown()
        if signal not in ("SIGTERM", "SIGINT"):
            return conflict("non_graceful_shutdown_signal")
        return conflict("restart_loses_state") if not preserved else \
            ("OK", "graceful_restart_preserves_state", ())
    if phase == "reboot":
        preserved, revoked = boolean("reboot_preserves_state"), boolean("sessions_revoked")
        if preserved is None or revoked is None:
            return unknown()
        if not preserved:
            return conflict("reboot_loses_state")
        return conflict("reboot_keeps_sessions") if not revoked else \
            ("OK", "reboot_preserves_state_and_revokes_sessions", ())
    preserved = boolean("prior_workloads_preserved")
    if preserved is None:
        return unknown()
    return conflict("prior_workloads_changed") if not preserved else \
        ("OK", "prior_workloads_unchanged", ())


def evaluate_lifecycle(observed, profile, invocation, phase):
    """Deterministic phase evaluation over fixture observations; fails closed."""
    if deployment_profile_contract(profile, invocation)["outcome"] != "CONTRACT_ONLY":
        return _fail("unsupported_profile_or_invocation")
    if not isinstance(phase, str) or phase not in PHASES:
        return _fail("invalid_lifecycle_phase")
    if not isinstance(observed, dict) or not all(
            isinstance(k, str) for k in observed):
        return _fail("invalid_observation")
    status, code, conflicts = _check(phase, observed)
    result = dict(_fail(code))
    result.update(outcome=status, code=code, phase=phase, profile=profile,
                  invocation=invocation, conflicts=tuple(conflicts))
    return result


def compare_paths(observed):
    """Declarative comparison of the current manual/container path against the
    planned local installer path over fixture declarations; never a host check."""
    if not isinstance(observed, dict) or not all(
            isinstance(k, str) for k in observed):
        return _fail("invalid_observation")
    current, planned = observed.get("current_path"), observed.get("installer_path")
    if not isinstance(current, dict) or not isinstance(planned, dict):
        return _fail("invalid_observation")
    divergences, missing = [], []
    for dimension in PATH_DIMENSIONS:
        if dimension not in current or dimension not in planned:
            missing.append(dimension)
        elif current[dimension] != planned[dimension]:
            divergences.append(dimension + "_diverges")
    if missing:
        result = dict(_fail("insufficient_observation"))
        result.update(outcome="UNKNOWN", code="insufficient_observation",
                      missing_dimensions=tuple(missing))
        return result
    if divergences:
        result = dict(_fail("path_divergences_found"))
        result.update(outcome="CONFLICT", code="path_divergences_found",
                      divergences=tuple(divergences))
        return result
    result = dict(_fail("local_installer_path_matches_current_path"))
    result.update(outcome="OK", code="local_installer_path_matches_current_path",
                  dimensions=PATH_DIMENSIONS)
    return result
