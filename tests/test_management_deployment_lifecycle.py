"""Pure deployment lifecycle contract/evaluator counterexamples. No Docker/network/process."""
from copy import deepcopy

import pytest

from scripts.management_deployment_lifecycle import (
    CONTRACT, FLAGS, PHASES, PATH_DIMENSIONS, compare_paths,
    evaluate_lifecycle, lifecycle_contract,
)

PAIRS = (("LOCAL-DOCKER", "local", "local_docker"),
         ("DIRECT-SERVER", "direct", "native_systemd"),
         ("DIRECT-SERVER", "ssh", "native_systemd"))


def observations(**overrides):
    base = {
        "existing_nexus": False,
        "state_preserved": True,
        "conflicting_workloads": [],
        "failure_recorded": False,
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


def matching_paths():
    return {
        "current_path": {dimension: "aligned" for dimension in PATH_DIMENSIONS},
        "installer_path": {dimension: "aligned" for dimension in PATH_DIMENSIONS},
    }


@pytest.mark.parametrize("profile,invocation,adapter", PAIRS)
def test_lifecycle_contract_declares_phases_without_authority(profile, invocation, adapter):
    result = lifecycle_contract(profile, invocation)
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "CONTRACT_ONLY"
    assert result["profile"] == profile
    assert result["invocation"] == invocation
    assert result["adapter"] == adapter
    assert result["phases"] == PHASES
    assert result["aligned_evidence"] == ("container_qualify", "container_transport",
                                           "service_packaging", "round-08-shared-lifecycle")
    read_only_flags(result)


@pytest.mark.parametrize("profile,invocation", [
    (None, "local"), ("LOCAL-DOCKER", None), ("LOCAL-DOCKER", "ssh"),
    ("SERVER-DOCKER", "ssh"),
])
def test_unknown_pairs_are_rejected_without_echoing_inputs(profile, invocation):
    result = lifecycle_contract(profile, invocation)
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    assert "phases" not in result
    read_only_flags(result)
    assert str(profile) not in str(result) and str(invocation) not in str(result)


@pytest.mark.parametrize("existing,expected", [
    (False, ("OK", "fresh_installation_observed")),
    (True, ("CONFLICT", "unexpected_existing_installation")),
])
def test_fresh_installation_passes_only_without_existing_instance(existing, expected):
    result = evaluate_lifecycle(observations(existing_nexus=existing),
                                "LOCAL-DOCKER", "local", "fresh")
    assert (result["outcome"], result["code"]) == expected
    read_only_flags(result)


@pytest.mark.parametrize("profile,invocation,adapter", PAIRS)
def test_existing_installation_passes_only_with_preserved_state(profile, invocation, adapter):
    result = evaluate_lifecycle(observations(existing_nexus=True), profile, invocation, "existing")
    assert result["outcome"] == "OK"
    assert result["code"] == "existing_installation_state_preserved"
    read_only_flags(result)


def test_existing_installation_without_preserved_state_conflicts():
    result = evaluate_lifecycle(observations(existing_nexus=True, state_preserved=False),
                                "DIRECT-SERVER", "ssh", "existing")
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "state_not_preserved"
    read_only_flags(result)


@pytest.mark.parametrize("conflicts,expected", [
    ([], ("OK", "no_lifecycle_conflicts_observed", ())),
    (["pihole", "ssh"], ("CONFLICT", "lifecycle_conflicts_found", ("lifecycle_conflicts_found",))),
])
def test_conflict_phase_detects_conflicting_workloads(conflicts, expected):
    result = evaluate_lifecycle(observations(conflicting_workloads=conflicts),
                                "LOCAL-DOCKER", "local", "conflict")
    assert (result["outcome"], result["code"], result["conflicts"]) == expected
    read_only_flags(result)


@pytest.mark.parametrize("failure,ready,expected", [
    (True, False, ("OK", "failure_recorded_without_readiness")),
    (True, True, ("CONFLICT", "failed_installation_claims_ready")),
    (False, False, ("CONFLICT", "failure_not_recorded")),
])
def test_failed_installation_is_ok_only_when_recorded_and_not_ready(failure, ready, expected):
    result = evaluate_lifecycle(
        observations(failure_recorded=failure, management_ready_claimed=ready),
        "LOCAL-DOCKER", "local", "failed")
    assert (result["outcome"], result["code"]) == expected
    read_only_flags(result)


def test_idempotent_retry_preserving_state_is_ok():
    result = evaluate_lifecycle(observations(), "LOCAL-DOCKER", "local", "retry")
    assert result["outcome"] == "OK"
    assert result["code"] == "idempotent_retry_preserves_state"
    read_only_flags(result)


def test_non_idempotent_retry_conflicts():
    result = evaluate_lifecycle(observations(retry_is_idempotent=False),
                                "LOCAL-DOCKER", "local", "retry")
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "retry_not_idempotent"
    read_only_flags(result)


def test_retry_losing_state_conflicts():
    result = evaluate_lifecycle(observations(state_preserved=False),
                                "DIRECT-SERVER", "ssh", "retry")
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "retry_loses_state"
    read_only_flags(result)


@pytest.mark.parametrize("signal", ["SIGTERM", "SIGINT"])
def test_graceful_restart_preserving_state_is_ok(signal):
    result = evaluate_lifecycle(observations(shutdown_signal=signal),
                                "LOCAL-DOCKER", "local", "restart")
    assert result["outcome"] == "OK"
    assert result["code"] == "graceful_restart_preserves_state"
    read_only_flags(result)


@pytest.mark.parametrize("signal", ["SIGKILL", None])
def test_non_graceful_shutdown_signal_conflicts(signal):
    result = evaluate_lifecycle(observations(shutdown_signal=signal),
                                "LOCAL-DOCKER", "local", "restart")
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "non_graceful_shutdown_signal"
    read_only_flags(result)


def test_restart_losing_state_conflicts():
    result = evaluate_lifecycle(observations(state_preserved=False),
                                "DIRECT-SERVER", "direct", "restart")
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "restart_loses_state"
    read_only_flags(result)


@pytest.mark.parametrize("preserved,revoked,expected", [
    (True, True, ("OK", "reboot_preserves_state_and_revokes_sessions")),
    (False, True, ("CONFLICT", "reboot_loses_state")),
    (True, False, ("CONFLICT", "reboot_keeps_sessions")),
])
def test_reboot_passes_only_with_preserved_state_and_revoked_sessions(
        preserved, revoked, expected):
    result = evaluate_lifecycle(
        observations(reboot_preserves_state=preserved, sessions_revoked=revoked),
        "DIRECT-SERVER", "ssh", "reboot")
    assert (result["outcome"], result["code"]) == expected
    read_only_flags(result)


def test_unchanged_prior_workloads_is_ok():
    result = evaluate_lifecycle(observations(), "LOCAL-DOCKER", "local", "prior_workloads")
    assert result["outcome"] == "OK"
    assert result["code"] == "prior_workloads_unchanged"
    read_only_flags(result)


def test_changed_prior_workloads_conflicts():
    result = evaluate_lifecycle(observations(prior_workloads_preserved=False),
                                "LOCAL-DOCKER", "local", "prior_workloads")
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "prior_workloads_changed"
    read_only_flags(result)


@pytest.mark.parametrize("phase", [None, "Fresh", 42])
def test_unknown_phases_fail_closed(phase):
    result = evaluate_lifecycle(observations(), "LOCAL-DOCKER", "local", phase)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_lifecycle_phase"
    read_only_flags(result)


@pytest.mark.parametrize("observed", [None, 42, {1: "x"}])
def test_malformed_observations_fail_closed(observed):
    result = evaluate_lifecycle(observed, "LOCAL-DOCKER", "local", "fresh")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_observation"
    read_only_flags(result)


def test_empty_and_wrong_typed_observations_are_insufficient_not_ok():
    for phase in PHASES:
        result = evaluate_lifecycle({}, "LOCAL-DOCKER", "local", phase)
        assert result["outcome"] == "UNKNOWN"
        assert result["code"] == "insufficient_observation"
        read_only_flags(result)
    for observed in ({"existing_nexus": "yes"}, {"state_preserved": 1},
                     {"conflicting_workloads": "none"}):
        result = evaluate_lifecycle(observed, "LOCAL-DOCKER", "local", "existing")
        assert result["outcome"] == "UNKNOWN"
        assert result["code"] == "insufficient_observation"
        read_only_flags(result)


def test_unqualified_profile_rejects_evaluation():
    result = evaluate_lifecycle(observations(), "DIRECT-SERVER", "local", "fresh")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    read_only_flags(result)


def test_secret_values_never_propagate_into_results():
    observed = observations(conflicting_workloads=["PRIVATE_TOKEN"],
                            prior_workloads_preserved="PRIVATE_TOKEN")
    result = evaluate_lifecycle(observed, "LOCAL-DOCKER", "local", "conflict")
    assert "PRIVATE_TOKEN" not in str(result)
    blocked = lifecycle_contract("DIRECT-SERVER", "/PRIVATE_TOKEN/command")
    assert "PRIVATE_TOKEN" not in str(blocked)


def test_every_phase_result_hardcodes_all_read_only_flags_false():
    for phase in PHASES:
        result = evaluate_lifecycle(observations(), "LOCAL-DOCKER", "local", phase)
        assert result["outcome"] in ("OK", "CONFLICT", "UNKNOWN")
        read_only_flags(result)


def test_evaluation_does_not_mutate_the_observation():
    observed = observations(conflicting_workloads=["x"])
    before = deepcopy(observed)
    evaluate_lifecycle(observed, "LOCAL-DOCKER", "local", "conflict")
    assert observed == before


def test_direct_and_ssh_evaluate_identically_apart_from_invocation():
    direct = evaluate_lifecycle(observations(existing_nexus=True),
                                "DIRECT-SERVER", "direct", "existing")
    ssh = evaluate_lifecycle(observations(existing_nexus=True),
                             "DIRECT-SERVER", "ssh", "existing")
    assert direct.pop("invocation") == "direct" and ssh.pop("invocation") == "ssh"
    assert direct == ssh


def test_compare_paths_reports_matching_declarations_as_ok():
    result = compare_paths(matching_paths())
    assert result["outcome"] == "OK"
    assert result["code"] == "local_installer_path_matches_current_path"
    assert result["dimensions"] == PATH_DIMENSIONS
    read_only_flags(result)


def test_compare_paths_reports_divergences_as_conflicts():
    observed = matching_paths()
    observed["installer_path"] = dict(observed["installer_path"], state_directory="/var/lib/nexus")
    result = compare_paths(observed)
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "path_divergences_found"
    assert result["divergences"] == ("state_directory_diverges",)
    read_only_flags(result)


def test_compare_paths_reports_missing_dimensions_as_unknown():
    observed = matching_paths()
    del observed["current_path"]["shared_state"]
    result = compare_paths(observed)
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "insufficient_observation"
    assert result["missing_dimensions"] == ("shared_state",)
    read_only_flags(result)


@pytest.mark.parametrize("observed", ["paths", {"current_path": "x", "installer_path": {}}])
def test_compare_paths_rejects_malformed_input(observed):
    result = compare_paths(observed)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_observation"
    read_only_flags(result)


def test_compare_paths_never_echoes_path_values():
    observed = {
        "current_path": {dimension: "PRIVATE_TOKEN" for dimension in PATH_DIMENSIONS},
        "installer_path": {dimension: "other" for dimension in PATH_DIMENSIONS},
    }
    result = compare_paths(observed)
    assert "PRIVATE_TOKEN" not in str(result)
    assert result["outcome"] == "CONFLICT"


def test_compare_paths_does_not_mutate_the_observation():
    observed = matching_paths()
    before = deepcopy(observed)
    compare_paths(observed)
    assert observed == before
