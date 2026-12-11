"""ND-03 install-transaction counterexamples: idempotent retry, resumability
by exact identity and step, fresh/existing/conflict/failed matrix, fail-closed.
No Docker/network/process. Mirrors the lifecycle fixture patterns in
tests/test_management_deployment_lifecycle.py; that frozen suite is untouched.
"""
from copy import deepcopy

import pytest

from scripts.management_deployment_lifecycle import FLAGS, PHASES
from scripts.management_deployment_transaction import (
    CODE_PATTERN, CONTRACT, IDENTITY_PATTERN, INSTALL_STEPS, LEDGER_STATES,
    LIFECYCLE_CONTRACT, MATRIX_KINDS, STEP_OUTCOMES, classify_install,
    install_transaction_contract, open_transaction, record_step,
    resume_transaction, retry_step,
)

PAIRS = (("LOCAL-DOCKER", "local", "local_docker"),
         ("DIRECT-SERVER", "direct", "native_systemd"),
         ("DIRECT-SERVER", "ssh", "native_systemd"))

IDENTITY = "install-fixture-0001"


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


def ok(step="discover", code="step_completed"):
    return {"outcome": "OK", "code": code}


def open_fresh(identity=IDENTITY, profile="LOCAL-DOCKER", invocation="local"):
    ledger = open_transaction(observations(), profile, invocation, identity)
    assert isinstance(ledger, dict)
    return ledger


def record_all(ledger, outcome="OK", code="step_completed"):
    for step in INSTALL_STEPS:
        result = record_step(ledger, step, {"outcome": outcome, "code": code})
        assert result["outcome"] == outcome
    return ledger


# ---------------------------------------------------------------- contract


@pytest.mark.parametrize("profile,invocation,adapter", PAIRS)
def test_install_transaction_contract_declares_steps_matrix_and_semantics(
        profile, invocation, adapter):
    result = install_transaction_contract(profile, invocation)
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "CONTRACT_ONLY"
    assert result["code"] == "explicit_profile_resolved"
    assert result["profile"] == profile
    assert result["invocation"] == invocation
    assert result["adapter"] == adapter
    assert result["lifecycle_contract"] == LIFECYCLE_CONTRACT
    assert LIFECYCLE_CONTRACT == "nexus.deployment-lifecycle/1"
    assert result["install_steps"] == INSTALL_STEPS
    assert result["matrix_kinds"] == MATRIX_KINDS
    assert MATRIX_KINDS == ("fresh", "existing", "conflict", "failed")
    # L76 finding #2: the declaration must name BOTH retry behaviors — replay
    # of completed steps AND re-evaluation (recovery) of recorded non-OK entries.
    assert result["retry_semantics"] == ("idempotent_replay_of_completed_steps "
                                         "plus re-evaluation_of_recorded_non_ok_entries")
    assert result["resume_semantics"] == "exact_identity_and_first_incomplete_step"
    read_only_flags(result)


@pytest.mark.parametrize("profile,invocation", [
    (None, "local"), ("LOCAL-DOCKER", None), ("LOCAL-DOCKER", "ssh"),
])
def test_unknown_pairs_are_rejected_without_echoing_inputs(profile, invocation):
    result = install_transaction_contract(profile, invocation)
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    read_only_flags(result)
    assert str(profile) not in str(result) and str(invocation) not in str(result)


def test_frozen_lifecycle_vocabulary_is_consumed_not_redefined():
    # The frozen lifecycle tuple must be untouched by this additive seam.
    assert PHASES == ("fresh", "existing", "conflict", "failed", "retry",
                      "restart", "reboot", "prior_workloads")
    assert "nexus.deployment-transaction/1" != "nexus.deployment-lifecycle/1"


# ---------------------------------------------------------------- matrix


def test_fresh_host_classifies_as_fresh():
    result = classify_install(observations(), "LOCAL-DOCKER", "local")
    assert result["outcome"] == "OK"
    assert result["kind"] == "fresh"
    assert result["code"] == "fresh_installation_observed"
    read_only_flags(result)


def test_existing_host_with_preserved_state_classifies_as_existing():
    result = classify_install(observations(existing_nexus=True),
                              "DIRECT-SERVER", "ssh")
    assert result["outcome"] == "OK"
    assert result["kind"] == "existing"
    assert result["code"] == "existing_installation_state_preserved"
    read_only_flags(result)


def test_existing_host_without_preserved_state_is_a_conflict():
    result = classify_install(observations(existing_nexus=True,
                                           state_preserved=False),
                              "LOCAL-DOCKER", "local")
    assert result["outcome"] == "CONFLICT"
    assert result["kind"] == "conflict"
    assert result["code"] == "state_not_preserved"
    read_only_flags(result)


def test_conflicting_workloads_are_a_conflict():
    result = classify_install(observations(conflicting_workloads=["pihole", "ssh"]),
                              "LOCAL-DOCKER", "local")
    assert result["outcome"] == "CONFLICT"
    assert result["kind"] == "conflict"
    assert result["code"] == "lifecycle_conflicts_found"
    read_only_flags(result)


def test_recorded_failure_is_a_retryable_failed_entry():
    result = classify_install(observations(failure_recorded=True),
                              "DIRECT-SERVER", "direct")
    assert result["outcome"] == "OK"
    assert result["kind"] == "failed"
    assert result["code"] == "failure_recorded_without_readiness"
    read_only_flags(result)


def test_failed_install_claiming_readiness_is_a_conflict():
    result = classify_install(observations(failure_recorded=True,
                                           management_ready_claimed=True),
                              "LOCAL-DOCKER", "local")
    assert result["outcome"] == "CONFLICT"
    assert result["kind"] == "conflict"
    assert result["code"] == "failed_installation_claims_ready"
    read_only_flags(result)


@pytest.mark.parametrize("observed", [None, 42, {1: "x"}])
def test_malformed_observations_fail_closed(observed):
    result = classify_install(observed, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_observation"
    read_only_flags(result)


def test_unqualified_pair_rejects_classification():
    result = classify_install(observations(), "DIRECT-SERVER", "local")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    read_only_flags(result)


def test_missing_observation_fields_are_unknown_not_ok():
    result = classify_install({}, "LOCAL-DOCKER", "local")
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "insufficient_observation"
    read_only_flags(result)


def test_classification_never_echoes_observation_values():
    result = classify_install(observations(conflicting_workloads=["PRIVATE_TOKEN"]),
                              "LOCAL-DOCKER", "local")
    assert "PRIVATE_TOKEN" not in str(result)
    assert result["outcome"] == "CONFLICT"


# ---------------------------------------------------------------- opening


def test_open_fresh_transaction_starts_planned():
    ledger = open_transaction(observations(), "LOCAL-DOCKER", "local", IDENTITY)
    assert ledger["contract"] == CONTRACT
    assert ledger["state"] == "planned"
    assert ledger["entry_kind"] == "fresh"
    assert ledger["steps"] == []
    assert ledger["effects"] == []
    assert ledger["installation_identity"] == IDENTITY


def test_open_existing_transaction_records_entry_kind():
    ledger = open_transaction(observations(existing_nexus=True),
                              "DIRECT-SERVER", "direct", IDENTITY)
    assert ledger["entry_kind"] == "existing"
    assert ledger["state"] == "planned"


def test_open_failed_transaction_is_retryable():
    ledger = open_transaction(observations(failure_recorded=True),
                              "LOCAL-DOCKER", "local", IDENTITY)
    assert ledger["entry_kind"] == "failed"
    assert ledger["state"] == "planned"


@pytest.mark.parametrize("observed", [
    observations(conflicting_workloads=["pihole"]),
    observations(existing_nexus=True, state_preserved=False),
    observations(failure_recorded=True, management_ready_claimed=True),
])
def test_conflict_entries_never_open_a_transaction(observed):
    result = open_transaction(observed, "LOCAL-DOCKER", "local", IDENTITY)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "install_entry_conflict"
    assert "steps" not in result
    read_only_flags(result)


@pytest.mark.parametrize("identity", [
    None, "", "has space", "../escape",
])
def test_invalid_identities_fail_closed(identity):
    result = open_transaction(observations(), "LOCAL-DOCKER", "local", identity)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_installation_identity"
    read_only_flags(result)


def test_opening_an_unqualified_pair_is_rejected():
    result = open_transaction(observations(), "DIRECT-SERVER", "local", IDENTITY)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "unsupported_profile_or_invocation"
    read_only_flags(result)


def test_opening_on_unknown_observation_fails_closed():
    result = open_transaction({}, "LOCAL-DOCKER", "local", IDENTITY)
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "insufficient_observation"
    read_only_flags(result)


def test_identity_is_never_reproduced_in_operation_results():
    ledger = open_transaction(observations(), "LOCAL-DOCKER", "local", IDENTITY)
    recorded = record_step(ledger, "discover", ok())
    resumed = resume_transaction(ledger, IDENTITY)
    for result in (recorded, resumed):
        assert IDENTITY not in str(result)


# ---------------------------------------------------------------- recording


def test_recording_steps_advances_state_and_effects_once():
    ledger = open_fresh()
    result = record_step(ledger, "discover", ok())
    assert result["outcome"] == "OK"
    assert result["step"] == "discover"
    assert result["replayed"] is False
    assert result["ledger_state"] == "in_progress"
    assert ledger["effects"] == ["discover"]
    read_only_flags(result)


def test_recording_every_step_completes_the_ledger():
    ledger = open_fresh()
    for step in INSTALL_STEPS:
        record_step(ledger, step, ok())
    assert ledger["state"] == "completed"
    assert ledger["effects"] == list(INSTALL_STEPS)
    assert len(ledger["steps"]) == len(INSTALL_STEPS)


def test_recording_a_conflict_marks_the_ledger_failed():
    ledger = open_fresh()
    result = record_step(ledger, "discover",
                         {"outcome": "CONFLICT", "code": "host_probe_failed"})
    assert result["outcome"] == "CONFLICT"
    assert result["ledger_state"] == "failed"
    assert ledger["effects"] == []
    read_only_flags(result)


def test_recording_unknown_produces_no_effect_and_no_completion():
    ledger = open_fresh()
    record_step(ledger, "discover",
                {"outcome": "UNKNOWN", "code": "insufficient_observation"})
    assert ledger["state"] == "in_progress"
    assert ledger["effects"] == []


def test_duplicate_record_is_blocked_without_duplicate_effect():
    ledger = open_fresh()
    record_step(ledger, "discover", ok())
    before = deepcopy(ledger)
    result = record_step(ledger, "discover", ok())
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "step_already_recorded"
    assert ledger == before
    assert ledger["effects"].count("discover") == 1


def test_completed_ledger_never_accepts_new_records():
    ledger = open_fresh()
    for step in INSTALL_STEPS:
        record_step(ledger, step, ok())
    before = deepcopy(ledger)
    result = record_step(ledger, "discover", ok())
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "transaction_completed"
    assert ledger == before


@pytest.mark.parametrize("step", ["fresh", None, 42])
def test_invalid_steps_fail_closed(step):
    ledger = open_fresh()
    result = record_step(ledger, step, ok())
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_install_step"
    assert ledger["steps"] == []


@pytest.mark.parametrize("evaluation", [
    None, {"outcome": "OK"}, {"outcome": "MAYBE", "code": "x"},
    {"outcome": "OK", "code": "PRIVATE_TOKEN"},
])
def test_invalid_evaluations_fail_closed(evaluation):
    ledger = open_fresh()
    result = record_step(ledger, "discover", evaluation)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_step_evaluation"
    assert ledger["steps"] == []


@pytest.mark.parametrize("corruption", [
    "contract", "profile", "identity", "state", "duplicate_step",
    "ok_without_effect",
])
def test_malformed_ledgers_fail_closed(corruption):
    ledger = open_fresh()
    record_step(ledger, "discover", ok())
    if corruption == "contract":
        ledger["contract"] = "nexus.deployment-lifecycle/1"
    elif corruption == "profile":
        ledger["profile"] = "SERVER-DOCKER"
    elif corruption == "identity":
        ledger["installation_identity"] = "has space"
    elif corruption == "state":
        ledger["state"] = "exploded"
    elif corruption == "duplicate_step":
        ledger["steps"].append(dict(ledger["steps"][0]))
    elif corruption == "ok_without_effect":
        ledger["effects"] = []
    for operation in (
            lambda: record_step(ledger, "plan", ok()),
            lambda: retry_step(ledger, "discover", ok()),
            lambda: resume_transaction(ledger, IDENTITY)):
        result = operation()
        assert result["outcome"] == "BLOCKED"
        assert result["code"] == "invalid_transaction_ledger"
        read_only_flags(result)


# ---------------------------------------------------------------- retry


def test_retry_of_a_completed_step_replays_the_same_outcome():
    ledger = open_fresh()
    recorded = record_step(ledger, "discover", ok(code="host_discovered"))
    before = deepcopy(ledger)
    replayed = retry_step(ledger, "discover",
                          {"outcome": "CONFLICT", "code": "anything_else"})
    assert replayed["outcome"] == recorded["outcome"] == "OK"
    assert replayed["code"] == recorded["code"] == "host_discovered"
    assert replayed["replayed"] is True
    assert ledger == before
    assert ledger["effects"].count("discover") == 1


def test_repeated_retries_never_duplicate_effects():
    ledger = open_fresh()
    record_step(ledger, "discover", ok())
    for _ in range(3):
        retry_step(ledger, "discover", ok())
    assert ledger["effects"].count("discover") == 1
    assert len(ledger["steps"]) == 1


def test_retry_of_an_unrecorded_step_runs_it_once_then_replays():
    ledger = open_fresh()
    first = retry_step(ledger, "discover", ok())
    assert first["replayed"] is False
    second = retry_step(ledger, "discover", ok())
    assert second["replayed"] is True
    assert ledger["effects"] == ["discover"]


def test_retry_of_a_failed_step_with_the_same_evaluation_is_deterministic():
    ledger = open_fresh()
    recorded = record_step(ledger, "discover",
                           {"outcome": "CONFLICT", "code": "host_probe_failed"})
    replayed = retry_step(ledger, "discover",
                          {"outcome": "CONFLICT", "code": "host_probe_failed"})
    assert (replayed["outcome"], replayed["code"]) == \
           (recorded["outcome"], recorded["code"])
    assert replayed["replayed"] is False
    assert ledger["effects"] == []


def test_retry_of_a_failed_step_recovers_with_at_most_one_effect():
    ledger = open_fresh()
    record_step(ledger, "discover",
                {"outcome": "CONFLICT", "code": "host_probe_failed"})
    recovered = retry_step(ledger, "discover", ok(code="host_discovered"))
    assert recovered["outcome"] == "OK"
    assert recovered["replayed"] is False
    assert ledger["effects"] == ["discover"]
    retry_step(ledger, "discover", ok())
    assert ledger["effects"].count("discover") == 1


def test_retry_after_completion_replays_without_reviving():
    ledger = open_fresh()
    for step in INSTALL_STEPS:
        record_step(ledger, step, ok())
    before = deepcopy(ledger)
    replayed = retry_step(ledger, "verify", ok())
    assert replayed["replayed"] is True
    assert replayed["ledger_state"] == "completed"
    assert ledger == before


def test_retry_rejects_invalid_steps_and_evaluations():
    ledger = open_fresh()
    bad_step = retry_step(ledger, "reboot", ok())
    assert bad_step["code"] == "invalid_install_step"
    bad_eval = retry_step(ledger, "discover", {"outcome": "OK"})
    assert bad_eval["code"] == "invalid_step_evaluation"
    assert ledger["steps"] == []


def test_retry_never_echoes_caller_evaluation_material():
    ledger = open_fresh()
    record_step(ledger, "discover", ok(code="host_discovered"))
    replayed = retry_step(ledger, "discover",
                          {"outcome": "CONFLICT", "code": "caller_material"})
    assert replayed["code"] == "host_discovered"
    assert "caller_material" not in str(replayed)
    assert replayed["outcome"] == "OK"


# ---------------------------------------------------------------- resume


def test_resume_after_interruption_continues_at_the_next_step():
    ledger = open_fresh()
    for step in INSTALL_STEPS[:4]:
        record_step(ledger, step, ok())
    result = resume_transaction(ledger, IDENTITY)
    assert result["outcome"] == "OK"
    assert result["code"] == "resume_point_identified"
    assert result["resume_step"] == INSTALL_STEPS[4]
    assert result["completed_steps"] == INSTALL_STEPS[:4]
    assert result["ledger_state"] == "in_progress"
    read_only_flags(result)


def test_resume_never_restarts_at_zero():
    ledger = open_fresh()
    for step in INSTALL_STEPS[:6]:
        record_step(ledger, step, ok())
    result = resume_transaction(ledger, IDENTITY)
    assert result["resume_step"] == INSTALL_STEPS[6]
    assert result["completed_steps"] == INSTALL_STEPS[:6]


def test_resume_returns_the_first_recorded_non_ok_step():
    ledger = open_fresh()
    record_step(ledger, "discover", ok())
    record_step(ledger, "plan",
                {"outcome": "UNKNOWN", "code": "insufficient_observation"})
    result = resume_transaction(ledger, IDENTITY)
    assert result["resume_step"] == "plan"
    assert result["completed_steps"] == ("discover",)


def test_resume_of_a_planned_ledger_starts_at_discover():
    ledger = open_fresh()
    result = resume_transaction(ledger, IDENTITY)
    assert result["resume_step"] == INSTALL_STEPS[0]
    assert result["completed_steps"] == ()
    assert result["ledger_state"] == "planned"


def test_resume_of_a_completed_ledger_is_idempotent():
    ledger = open_fresh()
    record_all(ledger)
    first = resume_transaction(ledger, IDENTITY)
    second = resume_transaction(ledger, IDENTITY)
    assert first == second
    assert first["code"] == "transaction_completed"
    assert first["resume_step"] is None
    assert first["completed_steps"] == INSTALL_STEPS
    assert first["ledger_state"] == "completed"
    read_only_flags(first)


def test_resume_requires_the_exact_installation_identity():
    ledger = open_fresh()
    record_step(ledger, "discover", ok())
    mismatched = resume_transaction(ledger, "install-fixture-999")
    assert mismatched["outcome"] == "BLOCKED"
    assert mismatched["code"] == "installation_identity_mismatch"
    assert "install-fixture-999" not in str(mismatched)
    read_only_flags(mismatched)


@pytest.mark.parametrize("identity", [None, "", "has space"])
def test_resume_rejects_invalid_identities(identity):
    ledger = open_fresh()
    result = resume_transaction(ledger, identity)
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_installation_identity"
    read_only_flags(result)


def test_resume_does_not_mutate_the_ledger():
    ledger = open_fresh()
    record_step(ledger, "discover", ok())
    before = deepcopy(ledger)
    resume_transaction(ledger, IDENTITY)
    assert ledger == before


# ---------------------------------------------------------------- vocabulary


def test_vocabulary_shapes_are_stable_and_disjoint_from_frozen_phases():
    assert len(INSTALL_STEPS) == 8
    assert len(set(INSTALL_STEPS)) == 8
    assert not set(INSTALL_STEPS) & set(PHASES)
    assert LEDGER_STATES == ("planned", "in_progress", "failed", "completed")
    assert STEP_OUTCOMES == ("OK", "CONFLICT", "UNKNOWN", "BLOCKED")
    assert IDENTITY_PATTERN.fullmatch("install-2026_01.1") is not None
    assert IDENTITY_PATTERN.fullmatch("has space") is None
    assert CODE_PATTERN.fullmatch("host_discovered") is not None
    assert CODE_PATTERN.fullmatch("PRIVATE_TOKEN") is None


def test_every_result_hardcodes_all_read_only_flags_false():
    ledger = open_fresh()
    record_step(ledger, "discover", ok())
    results = [
        install_transaction_contract("LOCAL-DOCKER", "local"),
        classify_install(observations(), "LOCAL-DOCKER", "local"),
        record_step(ledger, "plan", ok()),
        retry_step(ledger, "discover", ok()),
        resume_transaction(ledger, IDENTITY),
        record_step(ledger, "fresh", ok()),
        resume_transaction(ledger, "no-match"),
    ]
    for result in results:
        read_only_flags(result)


# ------------------------------------------------- retry conflict-overwrite
# Review-derived oracle (independent-review-l67-receipt-20261211.md, finding
# #1 [Low, ND-03]): retry_step on a recorded CONFLICT/failed entry replaces the
# entry with the caller's new evaluation (producer lines 336-341), so a recorded
# CONFLICT can be recovered to OK and the ledger state can move failed ->
# in_progress. The L67 reviewer judged this safe at the fixture/contract level
# (caller owns the ledger; nothing real consumes this seam yet) and advised
# re-qualification before the seam drives a real installer. The tests below pin
# the CURRENT observed behavior deliberately: they FAIL if the overwrite path
# is ever refused (semantics tightened) and FAIL if the open-time conflict guard
# is ever weakened (semantics loosened). Module semantics unchanged by this
# slice; the recovery path remains fixture-level only and is NOT qualified for
# real installers.


def test_retry_overwrite_of_recorded_conflict_pins_failed_to_in_progress():
    # (a) The overwrite path, pinned end-to-end: a recorded CONFLICT entry is
    # replaced in place (not appended), the ledger moves failed -> in_progress,
    # the effect records at most once, and a subsequent record_step proceeds
    # normally. The entry kind chosen at open time is never rewritten by retry.
    ledger = open_fresh()
    recorded = record_step(ledger, "discover",
                           {"outcome": "CONFLICT", "code": "host_probe_failed"})
    assert recorded["outcome"] == "CONFLICT"
    assert recorded["ledger_state"] == "failed"
    assert ledger["effects"] == []

    recovered = retry_step(ledger, "discover", ok(code="host_discovered"))
    assert recovered["outcome"] == "OK"
    assert recovered["code"] == "host_discovered"
    assert recovered["step"] == "discover"
    assert recovered["replayed"] is False
    assert recovered["ledger_state"] == "in_progress"
    # Entry overwritten in place: exactly one discover entry, outcome and code
    # replaced by the caller's recovery evaluation.
    assert ledger["steps"] == [
        {"step": "discover", "outcome": "OK", "code": "host_discovered"},
    ]
    assert ledger["effects"] == ["discover"]
    assert ledger["entry_kind"] == "fresh"
    read_only_flags(recovered)

    # The ledger continues normally after the overwrite.
    subsequent = record_step(ledger, "plan", ok(code="plan_ready"))
    assert subsequent["outcome"] == "OK"
    assert subsequent["ledger_state"] == "in_progress"
    assert ledger["effects"] == ["discover", "plan"]
    read_only_flags(subsequent)


def test_retry_overwrite_window_closes_once_entry_is_ok():
    # The overwrite applies only to recorded non-OK entries. Once a CONFLICT
    # entry is recovered to OK by retry, the overwrite window closes: further
    # retries — even with hostile CONFLICT evaluations — replay the recorded OK
    # with zero ledger change, and the effect is never duplicated or removed.
    ledger = open_fresh()
    record_step(ledger, "discover",
                {"outcome": "CONFLICT", "code": "host_probe_failed"})
    recovered = retry_step(ledger, "discover", ok(code="host_discovered"))
    assert recovered["outcome"] == "OK"
    assert recovered["ledger_state"] == "in_progress"
    assert ledger["effects"] == ["discover"]
    before = deepcopy(ledger)

    hostile = retry_step(ledger, "discover",
                         {"outcome": "CONFLICT", "code": "still_blocked"})
    assert hostile["outcome"] == "OK"
    assert hostile["code"] == "host_discovered"
    assert hostile["replayed"] is True
    assert hostile["ledger_state"] == "in_progress"
    assert ledger == before
    read_only_flags(hostile)

    for _ in range(3):
        retry_step(ledger, "discover", ok())
    assert ledger["effects"].count("discover") == 1
    assert len(ledger["steps"]) == 1


def test_open_guard_still_refuses_conflict_entries_despite_retry_overwrite():
    # (b) Negative companion: the recovery path above is reachable only INSIDE
    # an already-opened ledger. It must never become a way to OPEN a conflicting
    # entry: all three conflict observations still refuse with BLOCKED
    # install_entry_conflict and no steps key. This invariant must not weaken.
    for observed in (
        observations(conflicting_workloads=["pihole"]),
        observations(existing_nexus=True, state_preserved=False),
        observations(failure_recorded=True, management_ready_claimed=True),
    ):
        result = open_transaction(observed, "LOCAL-DOCKER", "local", IDENTITY)
        assert result["outcome"] == "BLOCKED"
        assert result["code"] == "install_entry_conflict"
        assert "steps" not in result
        read_only_flags(result)
