"""ND-06 native transaction fixture-seam counterexamples. No Docker/network/process.

Oracle scope: native observation mapping, fail-closed defaults, contract
integrity and native-vs-container rejection. Lifecycle phase semantics are
owned by tests/test_management_deployment_lifecycle.py and are not re-oracled
here beyond delegation wiring.
"""
import pytest

from scripts.management_deployment_lifecycle import CONTRACT, FLAGS, PHASES
from scripts.management_deployment_native_transaction import (
    HOST_QUALIFICATION, TARGET_FORM, evaluate_native_phases,
    evaluate_native_transaction, native_transaction_contract,
)

COLLISION = "/etc/systemd/system/nexus.service.d/override.conf"


def observations(**overrides):
    base = {
        "target_form": TARGET_FORM,
        "systemd_manager_present": True,
        "existing_nexus": False,
        "state_preserved": True,
        "unit_path_collisions": [],
        "failure_recorded": True,
        "management_ready_claimed": False,
        "retry_is_idempotent": True,
        "shutdown_signal": "SIGTERM",
        "reboot_preserves_state": True,
        "sessions_revoked": True,
        "prior_workloads_preserved": True,
    }
    base.update(overrides)
    return base


def read_only_flags(result):
    for field in FLAGS:
        assert result[field] is False


def assert_no_echo(result, sensitive_values):
    rendered = repr(result)
    for value in sensitive_values:
        assert value not in rendered


@pytest.mark.parametrize("phase", ["fresh", "existing", "conflict", "failed",
                                   "retry", "restart", "reboot", "prior_workloads"])
def test_fresh_native_observation_every_phase_ok(phase):
    result = evaluate_native_transaction(observations(), phase=phase)
    assert result["outcome"] == "OK"
    assert result["phase"] == phase
    assert result["contract"] == CONTRACT
    assert result["fixture_only"] is True
    assert result["host_qualification"] == HOST_QUALIFICATION
    read_only_flags(result)


def test_phase_coverage_matches_contract():
    results = evaluate_native_phases(observations())
    assert tuple(result["phase"] for result in results) == PHASES
    assert all(result["outcome"] == "OK" for result in results)
    for result in results:
        read_only_flags(result)


def test_native_transaction_contract_declares_obligation():
    result = native_transaction_contract()
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "CONTRACT_ONLY"
    assert result["adapter"] == "native_systemd"
    assert result["phases"] == PHASES
    assert result["host_qualification"] == HOST_QUALIFICATION
    read_only_flags(result)


@pytest.mark.parametrize("override,phase,code", [
    ({"existing_nexus": True}, "fresh", "unexpected_existing_installation"),
    ({"state_preserved": False}, "existing", "state_not_preserved"),
    ({"unit_path_collisions": [COLLISION]}, "conflict", "lifecycle_conflicts_found"),
    ({"unit_path_collisions": ["-/etc/systemd/system/nexus.service"]},
     "conflict", "lifecycle_conflicts_found"),
    ({"unit_path_collisions": ["/etc/systemd/system/nexus.service.d/"]},
     "conflict", "lifecycle_conflicts_found"),
    ({"failure_recorded": False}, "failed", "failure_not_recorded"),
    ({"management_ready_claimed": True}, "failed", "failed_installation_claims_ready"),
    ({"retry_is_idempotent": False}, "retry", "retry_not_idempotent"),
    ({"state_preserved": False}, "retry", "retry_loses_state"),
    ({"shutdown_signal": "SIGKILL"}, "restart", "non_graceful_shutdown_signal"),
    ({"state_preserved": False}, "restart", "restart_loses_state"),
    ({"reboot_preserves_state": False}, "reboot", "reboot_loses_state"),
    ({"sessions_revoked": False}, "reboot", "reboot_keeps_sessions"),
    ({"prior_workloads_preserved": False}, "prior_workloads", "prior_workloads_changed"),
])
def test_native_counterexamples_conflict(override, phase, code):
    result = evaluate_native_transaction(observations(**override), phase=phase)
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == code
    assert result["conflicts"] == (code,)
    read_only_flags(result)


@pytest.mark.parametrize("drop,phase", [
    (("state_preserved",), "existing"),
    (("state_preserved",), "restart"),
    (("reboot_preserves_state", "sessions_revoked"), "reboot"),
    (("prior_workloads_preserved",), "prior_workloads"),
    (("unit_path_collisions",), "conflict"),
])
def test_missing_phase_field_fails_closed_unknown(drop, phase):
    base = observations()
    for field in drop:
        base.pop(field)
    result = evaluate_native_transaction(base, phase=phase)
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "insufficient_observation"
    read_only_flags(result)


@pytest.mark.parametrize("observed", [None, 42, {1: "x"}])
def test_malformed_observations_blocked(observed):
    result = evaluate_native_transaction(observed, phase="fresh")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_observation"
    read_only_flags(result)


def test_container_shape_rejected_not_substituted():
    result = evaluate_native_transaction(
        observations(target_form="container"), phase="fresh")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "container_target_not_native"
    assert result["contract"] == CONTRACT
    read_only_flags(result)


@pytest.mark.parametrize("override", [
    {"target_form": None}, {"target_form": "unknown"},
    {"systemd_manager_present": None}, {"systemd_manager_present": "yes"},
])
def test_unconfirmed_native_target_blocked(override):
    result = evaluate_native_transaction(observations(**override), phase="fresh")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "native_target_unconfirmed"
    read_only_flags(result)


def test_absent_systemd_manager_blocked():
    result = evaluate_native_transaction(
        observations(systemd_manager_present=False), phase="fresh")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "systemd_manager_absent"
    read_only_flags(result)


@pytest.mark.parametrize("profile,invocation,phase", [
    ("LOCAL-DOCKER", "local", "fresh"),
    ("DIRECT-SERVER", "local", "fresh"),
    (None, "direct", "fresh"),
    ("DIRECT-SERVER", "ssh", None),
    ("DIRECT-SERVER", "ssh", 42),
])
def test_unsupported_profile_invocation_or_phase_blocked(profile, invocation, phase):
    result = evaluate_native_transaction(observations(), profile=profile,
                                          invocation=invocation, phase=phase)
    assert result["outcome"] == "BLOCKED"
    read_only_flags(result)


def test_results_never_echo_observed_values():
    sensitive = [COLLISION, "/var/lib/nexus-management"]
    result = evaluate_native_transaction(
        observations(unit_path_collisions=[COLLISION]), phase="conflict")
    assert_no_echo(result, sensitive)
    for phase_result in evaluate_native_phases(observations(**{
            "unit_path_collisions": [COLLISION]})):
        assert_no_echo(phase_result, sensitive)