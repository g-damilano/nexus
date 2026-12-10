"""Slice R2 obligation oracles for provider setup gates (frozen, synthetic only).

One oracle group per scoped obligation from
docs/web-control-centre/provider-setup-state-v1.md (default-unavailable
admission; distinct typed sample failures; proof freshness/forgery resistance;
owner/provider isolation; cancellation/late-response fencing; uncertain
cleanup/completion holds). Library-level oracles only; HTTP integration is a
separate slice. No network, no live verifier, no PIA data.
"""
import asyncio

import pytest

from nexus.management.accounts import AccountStore
from nexus.management.bootstrap import prepare_state
from nexus.management.configuration import ConfigurationStore
from nexus.management.provider_setup import (
    ProviderSetup, ProviderSetupError, SampleResult, SetupCompletion,
)
from tests.provider_setup_fixtures import SyntheticLibrary
from tests.test_provider_setup import OWNER, PASSWORD, USER, fixture, row, stage


# --- Obligation 1: default-unavailable admission ----------------------------

def test_obligation_1_default_construction_is_unavailable(tmp_path):
    state = prepare_state(tmp_path)
    accounts = AccountStore(ConfigurationStore(state.config_path), state.key_path)
    setup = ProviderSetup(SyntheticLibrary(), accounts)

    snap = setup.snapshot(OWNER)
    assert snap["verification_scope"] == "unavailable"
    assert snap["durable_provider_accounts"] is False
    assert snap["runtime_applied"] is False
    for entry in snap["providers"]:
        assert entry["phase"] == "unavailable"
        assert entry["can_stage"] is False
        assert entry["can_test"] is False
        assert entry["can_complete"] is False
        assert entry["revision"] == "none"
        assert entry["credentials_staged"] is False

    with pytest.raises(ProviderSetupError) as err:
        setup.stage(OWNER, "alpha", "none", USER, PASSWORD)
    assert err.value.reason == "sample_verifier_unavailable"
    assert err.value.status == 503

    async def scenario():
        with pytest.raises(ProviderSetupError) as err:
            await setup.verify(OWNER, "alpha", "none", consent=True,
                               authorized=lambda: True)
        assert err.value.reason == "sample_test_not_available"
    asyncio.run(scenario())

    with pytest.raises(ProviderSetupError) as err:
        setup.complete(OWNER, "alpha", "none", authorized=lambda: True)
    assert err.value.reason == "verified_sample_required"
    assert not setup._drafts


def test_obligation_1_verifier_requires_explicit_synthetic_scope(tmp_path):
    state = prepare_state(tmp_path)
    accounts = AccountStore(ConfigurationStore(state.config_path), state.key_path)

    async def verifier(context):
        return SampleResult(context.attempt_id, "success", True)

    with pytest.raises(ValueError):
        ProviderSetup(SyntheticLibrary(), accounts, verifier=verifier)  # scope defaults to unavailable
    with pytest.raises(ValueError):
        ProviderSetup(SyntheticLibrary(), accounts, verifier=verifier, scope="live")
    with pytest.raises(ValueError):
        ProviderSetup(SyntheticLibrary(), accounts, verifier="not-callable", scope="synthetic")
    with pytest.raises(ValueError):
        ProviderSetup(SyntheticLibrary(), accounts, finish=lambda context: None)  # finish without verifier

    setup = ProviderSetup(SyntheticLibrary(), accounts, verifier=verifier, scope="synthetic")
    snap = setup.snapshot(OWNER)
    assert snap["verification_scope"] == "synthetic"
    entry = snap["providers"][0]
    assert entry["phase"] == "credentials_required"
    assert entry["can_complete"] is False  # no finish adapter: completion stays closed


# --- Obligation 2: distinct typed sample failures ---------------------------

@pytest.mark.parametrize("outcome", ["credentials_rejected", "network_error",
                                     "tunnel_error", "unsupported_profile"])
def test_obligation_2_each_failure_outcome_is_typed_and_distinct(tmp_path, outcome):
    async def verifier(context):
        return SampleResult(context.attempt_id, outcome, True)

    _, setup = fixture(tmp_path, verifier=verifier)

    async def scenario():
        stage(setup)
        await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True,
                           authorized=lambda: True)
        entry = row(setup)
        assert entry["phase"] == outcome
        assert entry["phase"] not in {"success", "sample_verified", "sample_testing"}
        assert entry["can_complete"] is False
        assert entry["can_test"] is True  # a typed failure may be re-tested, never completed

        with pytest.raises(ProviderSetupError) as err:
            setup.complete(OWNER, "alpha", entry["revision"], authorized=lambda: True)
        assert err.value.reason == "verified_sample_required"
    asyncio.run(scenario())


def test_obligation_2_unknown_outcome_is_never_promoted(tmp_path):
    async def verifier(context):
        return SampleResult(context.attempt_id, "mystery_failure", True)

    _, setup = fixture(tmp_path, verifier=verifier)

    async def scenario():
        stage(setup)
        snap = await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True,
                                  authorized=lambda: True)
        assert snap["cleanup_hold"] is True
        entry = next(p for p in snap["providers"] if p["id"] == "alpha")
        assert entry["phase"] == "cleanup_unconfirmed"
        assert entry["can_complete"] is False
        with pytest.raises(ProviderSetupError):
            setup.complete(OWNER, "alpha", entry["revision"], authorized=lambda: True)
    asyncio.run(scenario())


# --- Obligation 3: proof freshness and forgery resistance -------------------

def test_obligation_3_proof_expires_at_exact_boundary(tmp_path):
    now = [1000.0]
    _, setup = fixture(tmp_path, clock=lambda: now[0])

    async def scenario():
        stage(setup)
        await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True,
                           authorized=lambda: True)
        assert row(setup)["phase"] == "sample_verified"
        verified = row(setup)

        now[0] += ProviderSetup.PROOF_SECONDS - 1  # still inside the proof window
        setup.complete(OWNER, "alpha", verified["revision"], authorized=lambda: True)
        assert row(setup)["phase"] == "setup_simulated"

        stage(setup)
        await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True,
                           authorized=lambda: True)
        stale = row(setup)
        assert stale["phase"] == "sample_verified"

        # The second verify stamped verified_until from the current clock
        # (1299 + PROOF_SECONDS); the advance must clear that fresh window.
        now[0] += ProviderSetup.PROOF_SECONDS + 1  # now past verified_until
        with pytest.raises(ProviderSetupError) as err:
            setup.complete(OWNER, "alpha", stale["revision"], authorized=lambda: True)
        assert err.value.reason == "provider_setup_changed"  # expiry re-revisions the row
        assert row(setup)["phase"] == "sample_required"
        assert row(setup)["can_complete"] is False
    asyncio.run(scenario())


@pytest.mark.parametrize("kind", ["forged_attempt", "wrong_type", "unclean",
                                  "subclass", "attempt_not_text"])
def test_obligation_3_forged_or_untyped_results_fail_closed(tmp_path, kind):
    class ForgedSampleResult(SampleResult):
        pass

    async def verifier(context):
        if kind == "forged_attempt":
            return SampleResult("forged-attempt-id", "success", True)
        if kind == "wrong_type":
            return {"outcome": "success", "cleanup_confirmed": True}
        if kind == "unclean":
            return SampleResult(context.attempt_id, "success", False)
        if kind == "subclass":
            return ForgedSampleResult(context.attempt_id, "success", True)
        return SampleResult(12345, "success", True)

    _, setup = fixture(tmp_path, verifier=verifier)

    async def scenario():
        stage(setup)
        snap = await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True,
                                  authorized=lambda: True)
        assert snap["cleanup_hold"] is True, kind
        entry = next(p for p in snap["providers"] if p["id"] == "alpha")
        assert entry["phase"] == "cleanup_unconfirmed"
        assert entry["can_complete"] is False
        assert entry["credentials_staged"] is False
        with pytest.raises(ProviderSetupError) as err:
            setup.complete(OWNER, "alpha", entry["revision"], authorized=lambda: True)
        assert err.value.reason == "verified_sample_required"
    asyncio.run(scenario())


def test_obligation_3_account_change_invalidates_verified_proof(tmp_path):
    state, setup = fixture(tmp_path)

    async def scenario():
        stage(setup)
        await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True,
                           authorized=lambda: True)
        assert row(setup)["phase"] == "sample_verified"
        verified = row(setup)

        state.config_path.write_bytes(state.config_path.read_bytes() + b"\n")
        with pytest.raises(ProviderSetupError) as err:
            setup.complete(OWNER, "alpha", verified["revision"], authorized=lambda: True)
        assert err.value.reason == "provider_setup_changed"
        assert row(setup)["phase"] == "account_state_changed"
        assert row(setup)["can_complete"] is False
    asyncio.run(scenario())


# --- Obligation 4: owner and provider isolation -----------------------------

def test_obligation_4_other_owner_cannot_use_this_draft(tmp_path):
    _, setup = fixture(tmp_path)

    async def scenario():
        stage(setup)
        revision = row(setup)["revision"]
        for operation in ("verify", "complete"):
            with pytest.raises(ProviderSetupError) as err:
                if operation == "verify":
                    await setup.verify("intruder", "alpha", revision, consent=True,
                                       authorized=lambda: True)
                else:
                    setup.complete("intruder", "alpha", revision, authorized=lambda: True)
            assert err.value.reason == "provider_setup_changed"  # intruder sees revision "none"

        snap = setup.snapshot("intruder")
        intruder = next(p for p in snap["providers"] if p["id"] == "alpha")
        assert intruder["credentials_staged"] is False
        assert intruder["revision"] == "none"
        assert intruder["phase"] == "credentials_required"
        assert row(setup)["credentials_staged"] is True  # owner draft untouched
    asyncio.run(scenario())


def test_obligation_4_others_sweep_spares_the_named_owner(tmp_path):
    _, setup = fixture(tmp_path)
    stage(setup, "alpha")                    # OWNER draft
    stage(setup, "beta", owner="other")      # other-owner draft
    before = row(setup, "alpha")

    setup.cancel_owner("other", others=True)  # cancel everyone except "other"

    after = row(setup, "alpha")
    assert after["phase"] == "cancelled"
    assert after["credentials_staged"] is False
    assert after["revision"] != before["revision"]
    other = next(p for p in setup.snapshot("other")["providers"] if p["id"] == "beta")
    assert other["phase"] == "sample_required"
    assert other["credentials_staged"] is True
    assert other["revision"] == row(setup, "beta", owner="other")["revision"]


def test_obligation_4_provider_drafts_are_independent(tmp_path):
    _, setup = fixture(tmp_path)

    async def scenario():
        stage(setup, "alpha")
        stage(setup, "beta")
        await setup.verify(OWNER, "alpha", row(setup, "alpha")["revision"], consent=True,
                           authorized=lambda: True)
        beta = row(setup, "beta")
        # A staged row sits in "sample_required"; "credentials_required" is the
        # no-row phase shown only when a verifier exists but nothing was staged.
        assert beta["phase"] == "sample_required"
        assert beta["can_complete"] is False
        assert beta["credentials_staged"] is True  # staging survives the sibling's verification
        assert row(setup, "alpha")["phase"] == "sample_verified"
    asyncio.run(scenario())


# --- Obligation 5: cancellation and late-response fencing -------------------

def test_obligation_5_cancel_during_sample_fences_late_success(tmp_path):
    started, release = asyncio.Event(), asyncio.Event()

    async def slow_verifier(context):
        started.set()
        await release.wait()
        return SampleResult(context.attempt_id, "success", True)

    _, setup = fixture(tmp_path, verifier=slow_verifier)

    async def scenario():
        stage(setup)
        task = asyncio.create_task(setup.verify(
            OWNER, "alpha", row(setup)["revision"], consent=True,
            authorized=lambda: True))
        await started.wait()
        setup.cancel(OWNER, "alpha", row(setup)["revision"])
        release.set()
        await task
        entry = row(setup)
        assert entry["phase"] == "cancelled"
        assert entry["can_complete"] is False
        assert entry["credentials_staged"] is False
    asyncio.run(scenario())


def test_obligation_5_cancel_owner_during_sample_fences_late_success(tmp_path):
    started, release = asyncio.Event(), asyncio.Event()

    async def slow_verifier(context):
        started.set()
        await release.wait()
        return SampleResult(context.attempt_id, "success", True)

    _, setup = fixture(tmp_path, verifier=slow_verifier)

    async def scenario():
        stage(setup)
        task = asyncio.create_task(setup.verify(
            OWNER, "alpha", row(setup)["revision"], consent=True,
            authorized=lambda: True))
        await started.wait()
        setup.cancel_owner(OWNER)
        release.set()
        await task
        entry = row(setup)
        assert entry["phase"] == "cancelled"
        assert entry["can_complete"] is False
    asyncio.run(scenario())


def test_obligation_5_completed_setup_is_terminal_against_cancel(tmp_path):
    _, setup = fixture(tmp_path)

    async def scenario():
        stage(setup)
        await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True,
                           authorized=lambda: True)
        setup.complete(OWNER, "alpha", row(setup)["revision"], authorized=lambda: True)
        entry = row(setup)
        assert entry["phase"] == "setup_simulated"
        assert entry["can_cancel"] is False

        # Targeted cancel is fenced against a completed setup (cancel() guard,
        # can_cancel False). The owner sweep is the administrative logout/init
        # path and erases all session drafts, including completed markers;
        # the obligations fence late responses, not the sweep's reach.
        setup.cancel(OWNER, "alpha", entry["revision"])
        assert row(setup)["phase"] == "setup_simulated"
        assert row(setup)["credentials_staged"] is False

        setup.cancel_owner(OWNER)  # sweep: the draft is invalidated, secrets cleared
        assert row(setup)["phase"] == "cancelled"
        assert row(setup)["credentials_staged"] is False
        assert row(setup)["can_complete"] is False
    asyncio.run(scenario())


# --- Obligation 6: uncertain-cleanup and completion holds -------------------

def test_obligation_6_unclean_sample_holds_every_provider(tmp_path):
    async def unclean_verifier(context):
        return SampleResult(context.attempt_id, "success", False)

    _, setup = fixture(tmp_path, verifier=unclean_verifier)

    async def scenario():
        stage(setup)
        snap = await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True,
                                  authorized=lambda: True)
        assert snap["cleanup_hold"] is True

        with pytest.raises(ProviderSetupError) as err:
            setup.stage(OWNER, "beta", row(setup, "beta")["revision"], USER, PASSWORD)
        assert err.value.reason == "sample_cleanup_or_test_pending"

        snap = setup.snapshot(OWNER)
        for entry in snap["providers"]:
            assert entry["can_stage"] is False
        assert snap["cleanup_hold"] is True
    asyncio.run(scenario())


def test_obligation_6_unconfirmed_completion_holds_provider_for_every_owner(tmp_path):
    def unconfirmed_finish(context):
        return SetupCompletion(context.attempt_id, False)

    _, setup = fixture(tmp_path, finish=unconfirmed_finish)

    async def scenario():
        stage(setup)
        await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True,
                           authorized=lambda: True)
        snap = setup.complete(OWNER, "alpha", row(setup)["revision"],
                              authorized=lambda: True)
        entry = next(p for p in snap["providers"] if p["id"] == "alpha")
        assert entry["phase"] == "setup_unconfirmed"
        assert entry["setup_hold"] is True

        with pytest.raises(ProviderSetupError) as err:
            setup.stage("other-owner", "alpha", "none", USER, PASSWORD)
        assert err.value.reason == "provider_setup_unconfirmed"

        other = next(p for p in setup.snapshot("other-owner")["providers"]
                     if p["id"] == "alpha")
        assert other["setup_hold"] is True
        assert other["can_stage"] is False
    asyncio.run(scenario())


def test_obligation_6_finish_exception_keeps_hold_and_clears_secrets(tmp_path):
    def raising_finish(context):
        raise RuntimeError("synthetic handoff failure")

    _, setup = fixture(tmp_path, finish=raising_finish)

    async def scenario():
        stage(setup)
        await setup.verify(OWNER, "alpha", row(setup)["revision"], consent=True,
                           authorized=lambda: True)
        snap = setup.complete(OWNER, "alpha", row(setup)["revision"],
                              authorized=lambda: True)
        entry = next(p for p in snap["providers"] if p["id"] == "alpha")
        assert entry["phase"] == "setup_unconfirmed"
        assert entry["setup_hold"] is True
        assert entry["credentials_staged"] is False
        assert USER not in repr(snap) and PASSWORD not in repr(snap)

        setup.cancel(OWNER, "alpha", entry["revision"])  # cancel cannot release the hold
        with pytest.raises(ProviderSetupError):
            setup.stage(OWNER, "alpha", row(setup)["revision"], USER, PASSWORD)
    asyncio.run(scenario())
