"""Settings-surface integration oracle (R1): frozen before any integration source.

Composes the qualified ProviderSetup snapshots only. Synthetic fixtures, no
network, no live provider, no credential literals beyond the owned synthetic
constants. Mirrors the Settings-surface gating semantics of app.js (phase-label
precedence, disabled computation, four-case Continue entry flow, proof currency).
"""
import asyncio
import json

import pytest

from nexus.management.provider_setup import ProviderSetupError
from nexus.management.provider_settings_integration import (
    CONTINUE_GATES,
    ContinueBlocked,
    DIRTY_LABEL,
    PENDING_LABEL,
    PHASE_LABELS,
    UNCERTAIN_LABEL,
    UNKNOWN_LABEL,
    activation_revision,
    continue_gate,
    map_error,
    phase_label,
    provider_decision,
    settings_decisions,
)
from tests.test_provider_setup import OWNER, PASSWORD, USER, fixture, row, stage


def decision_json_asserts(decisions):
    text = json.dumps(decisions)
    assert USER not in text and PASSWORD not in text
    assert "username_encrypted" not in text and "password_encrypted" not in text


def test_phase_transitions_compose_into_settings_decisions(tmp_path):
    state, setup = fixture(tmp_path)

    async def scenario():
        initial = settings_decisions(setup, OWNER)
        assert [d["phase"] for d in initial] == ["credentials_required"] * 2

        staged_row = stage(setup)
        staged = {d["id"]: d for d in settings_decisions(setup, OWNER)}["alpha"]
        assert staged["phase"] == "sample_required"
        assert staged["phase_label"] == PHASE_LABELS["sample_required"]
        assert staged["gate"]["allowed"] is False
        assert "sample_verified" in staged["gate"]["blocked_by"]

        verified_snapshot = await setup.verify(OWNER, "alpha", staged_row["revision"],
                                               consent=True, authorized=lambda: True)
        verified_row = next(p for p in verified_snapshot["providers"] if p["id"] == "alpha")
        assert verified_row["phase"] == "sample_verified"

        verified = {d["id"]: d for d in settings_decisions(setup, OWNER)}["alpha"]
        assert verified["gate"]["allowed"] is True
        assert verified["gate"]["blocked_by"] == ()
        assert verified["primary_action"] == "complete"
        decision_json_asserts([verified])

        done = setup.complete(OWNER, "alpha", verified_row["revision"], authorized=lambda: True)
        final = next(p for p in done["providers"] if p["id"] == "alpha")
        assert final["phase"] == "setup_simulated"
        assert final["can_cancel"] is False
    asyncio.run(scenario())


@pytest.mark.parametrize("case, reason", [
    ("focus", "focus"),
    ("enabled", "enabled"),
    ("dirty", "no_dirty_fields"),
    ("pending", "no_pending_operation"),
])
def test_continue_gate_blocks_each_of_the_four_entry_cases(tmp_path, case, reason):
    state, setup = fixture(tmp_path)

    async def scenario():
        setup.stage(OWNER, "alpha", row(setup)["revision"], USER, PASSWORD)
        await setup.verify(OWNER, "alpha", row(setup)["revision"],
                           consent=True, authorized=lambda: True)
        fresh = row(setup)
        assert fresh["phase"] == "sample_verified" and fresh["can_complete"] is True

        kwargs = {"focus": True, "enabled": True, "dirty": False, "pending": False}
        kwargs.update({"focus": {"focus": False}, "enabled": {"enabled": False},
                       "dirty": {"dirty": True}, "pending": {"pending": True}}[case])
        gate = continue_gate(fresh, **kwargs)
        assert gate["allowed"] is False
        assert gate["blocked_by"] == (reason,)
    asyncio.run(scenario())


def test_clean_entry_cases_alone_do_not_enable_continue_without_verified_sample(tmp_path):
    state, setup = fixture(tmp_path)
    fresh = row(setup)  # No draft yet: credentials_required, nothing verified.
    gate = continue_gate(fresh, focus=True, enabled=True, dirty=False, pending=False)
    assert gate["allowed"] is False
    assert gate["blocked_by"] == ("sample_verified", "proof_current")
    assert set(CONTINUE_GATES) == {"focus", "enabled", "no_dirty_fields",
                                   "no_pending_operation", "sample_verified", "proof_current"}


def test_continue_gate_requires_proof_currency_within_proof_window(tmp_path):
    state, setup = fixture(tmp_path)
    now = [0.0]
    setup.clock = lambda: now[0]

    async def scenario():
        setup.stage(OWNER, "alpha", row(setup)["revision"], USER, PASSWORD)
        await setup.verify(OWNER, "alpha", row(setup)["revision"],
                           consent=True, authorized=lambda: True)
        assert row(setup)["phase"] == "sample_verified"

        now[0] += setup.PROOF_SECONDS - 1
        assert continue_gate(row(setup), focus=True, enabled=True,
                             dirty=False, pending=False)["allowed"] is True

        now[0] += 1  # Exactly PROOF_SECONDS after verification: proof is stale.
        stale = row(setup)
        assert stale["phase"] == "sample_required"
        gate = continue_gate(stale, focus=True, enabled=True, dirty=False, pending=False)
        assert gate["allowed"] is False
        assert gate["blocked_by"] == ("sample_verified", "proof_current")
        with pytest.raises(ProviderSetupError) as refused:
            setup.complete(OWNER, "alpha", stale["revision"], authorized=lambda: True)
        assert refused.value.reason == "verified_sample_required"

        decision_json_asserts(settings_decisions(setup, OWNER))
    asyncio.run(scenario())


def test_pending_operation_leaves_the_surface_unchanged(tmp_path):
    state, setup = fixture(tmp_path)

    async def scenario():
        staged = stage(setup)
        await setup.verify(OWNER, "alpha", staged["revision"],
                           consent=True, authorized=lambda: True)
        settled = row(setup)
        before = provider_decision(settled, focus=True, enabled=True,
                                   dirty=False, pending=False)

        during = provider_decision(settled, focus=True, enabled=True,
                                   dirty=False, pending=True)
        assert during["gate"]["allowed"] is False
        assert during["gate"]["blocked_by"] == ("no_pending_operation",)
        assert during["phase_label"] == PENDING_LABEL
        assert during["phase"] == before["phase"]
        assert during["revision"] == before["revision"]
        assert during["primary_action"] == before["primary_action"]
        for action in ("test_enabled", "complete_enabled", "credential_fields_enabled"):
            assert during["actions"][action] is False
        assert during["actions"]["cancel_enabled"] is True  # Cancel stays available while pending.
        decision_json_asserts([during])

        # Unchanged-pending: resolving without backend drift reproduces the settled decision.
        after = provider_decision(row(setup), focus=True, enabled=True,
                                  dirty=False, pending=False)
        assert after == before
    asyncio.run(scenario())


def test_stale_revision_is_reported_as_conflict_and_refreshes_surface(tmp_path):
    state, setup = fixture(tmp_path)

    async def scenario():
        staged = stage(setup)
        stale_revision = staged["revision"]  # Valid at verify time; proof rotation invalidates it.
        await setup.verify(OWNER, "alpha", stale_revision,
                           consent=True, authorized=lambda: True)
        current = row(setup)["revision"]
        assert current != stale_revision

        with pytest.raises(ProviderSetupError) as refused:
            setup.complete(OWNER, "alpha", stale_revision, authorized=lambda: True)
        assert refused.value.reason == "provider_setup_changed"
        assert refused.value.status == 409

        mapped = map_error(refused.value)
        assert mapped == {"error": "provider_setup_changed", "status": 409,
                          "conflict": True, "outcome_unconfirmed": False}

        refreshed = provider_decision(row(setup), focus=True, enabled=True,
                                      dirty=False, pending=False)
        assert refreshed["revision"] == current
        decision_json_asserts([refreshed])
    asyncio.run(scenario())


def test_map_error_never_echoes_exception_text_for_unknown_failures():
    mapped = map_error(RuntimeError("synthetic internal detail"))
    assert mapped == {"error": None, "status": None, "conflict": False,
                      "outcome_unconfirmed": True}


def test_phase_label_precedence_mirrors_settings_surface():
    plain = {"phase": "sample_verified", "setup_hold": False}
    hold = {"phase": "sample_verified", "setup_hold": True}
    assert phase_label(plain, uncertain=True) == UNCERTAIN_LABEL
    assert phase_label(hold, cleanup_hold=True, dirty=True, pending=True,
                       uncertain=True) == UNCERTAIN_LABEL
    assert phase_label(hold, cleanup_hold=True, dirty=True, pending=True) \
        == PHASE_LABELS["setup_unconfirmed"]
    assert phase_label(plain, cleanup_hold=True, dirty=True, pending=True) \
        == PHASE_LABELS["cleanup_unconfirmed"]
    assert phase_label(plain, dirty=True, pending=True) == DIRTY_LABEL
    assert phase_label(plain, pending=True) == PENDING_LABEL
    assert phase_label(plain) == PHASE_LABELS["sample_verified"]
    assert phase_label({"phase": "not_a_phase"}) == UNKNOWN_LABEL


def test_four_case_entry_flow_activates_continue_only_when_all_gates_pass(tmp_path):
    state, setup = fixture(tmp_path)

    async def scenario():
        # Entry case 1: no page focus. Nothing may activate, even before proof exists.
        with pytest.raises(ContinueBlocked) as blocked:
            activation_revision(setup, OWNER, "alpha",
                                focus=False, enabled=True, dirty=False, pending=False)
        assert blocked.value.blocked_by == ("focus", "sample_verified", "proof_current")

        staged = stage(setup)
        await setup.verify(OWNER, "alpha", staged["revision"],
                           consent=True, authorized=lambda: True)
        verified = row(setup)

        # Entry cases 2-4 with proof present: each still blocks on its own gate.
        with pytest.raises(ContinueBlocked) as blocked:
            activation_revision(setup, OWNER, "alpha",
                                focus=True, enabled=False, dirty=False, pending=False)
        assert blocked.value.blocked_by == ("enabled",)
        with pytest.raises(ContinueBlocked) as blocked:
            activation_revision(setup, OWNER, "alpha",
                                focus=True, enabled=True, dirty=True, pending=False)
        assert blocked.value.blocked_by == ("no_dirty_fields",)
        with pytest.raises(ContinueBlocked) as blocked:
            activation_revision(setup, OWNER, "alpha",
                                focus=True, enabled=True, dirty=False, pending=True)
        assert blocked.value.blocked_by == ("no_pending_operation",)

        unchanged = row(setup)
        assert unchanged["phase"] == "sample_verified"
        assert unchanged["revision"] == verified["revision"]  # Blocked activation sent nothing.

        # All gates pass: activation hands the current revision to the caller; nothing was sent yet.
        revision = activation_revision(setup, OWNER, "alpha",
                                       focus=True, enabled=True, dirty=False, pending=False)
        assert revision == verified["revision"]
        done = setup.complete(OWNER, "alpha", revision, authorized=lambda: True)
        final = next(p for p in done["providers"] if p["id"] == "alpha")
        assert final["phase"] == "setup_simulated"

        decisions = settings_decisions(setup, OWNER)
        decision_json_asserts(decisions)
        assert {d["id"]: d["phase"] for d in decisions} == {
            "alpha": "setup_simulated", "beta": "credentials_required"}
    asyncio.run(scenario())


def test_settings_decisions_compose_faithfully_from_snapshot_rows(tmp_path):
    state, setup = fixture(tmp_path)

    async def scenario():
        staged = stage(setup)
        await setup.verify(OWNER, "alpha", staged["revision"],
                           consent=True, authorized=lambda: True)
        snapshot = setup.snapshot(OWNER)
        decisions = settings_decisions(setup, OWNER)
        assert [d["id"] for d in decisions] == [p["id"] for p in snapshot["providers"]]
        for decision, provider in zip(decisions, snapshot["providers"]):
            assert decision["revision"] == provider["revision"]
            assert decision["phase"] == provider["phase"]
            assert decision["credentials_staged"] == provider["credentials_staged"]
            assert decision["setup_hold"] == provider["setup_hold"]
        alpha = next(d for d in decisions if d["id"] == "alpha")
        assert alpha["actions"]["complete_enabled"] is True
        assert alpha["actions"]["cancel_enabled"] is True
        decision_json_asserts(decisions)
    asyncio.run(scenario())