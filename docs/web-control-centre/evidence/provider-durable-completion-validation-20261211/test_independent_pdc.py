"""Held-out completion controls over actual protected handler/canonical save.

Only generated synthetic fixture state; no sockets, network, subprocess or VPN.
"""
import asyncio
import json
from dataclasses import replace

import pytest

from nexus.management.provider_setup import ProviderSetup, ProviderSetupError
from nexus.management.server import Management
from nexus.providers.library import ProviderLibrary
from tests.test_provider_durable_completion import (
    ROUTE, environment, no_secrets, operation, row, verified,
)


@pytest.mark.parametrize("fault", ["after_commit", "readback", "serialization"])
def test_consumed_uncertainty_cannot_retry_after_cancel_or_another_owner(
    tmp_path, monkeypatch, fault,
):
    state, root, _, _, _, setup, browser = environment(tmp_path)
    save = setup.accounts.save
    calls = []

    async def scenario():
        revision = await verified(browser, state)
        owner = next(iter(setup._drafts))[0]
        staged = next(iter(setup._drafts.values())).config_revision
        before = state.config_path.read_bytes()
        original_snapshot = setup.accounts._snapshot
        from nexus.management import server
        json_response = server.web.json_response
        serialize_pending = [False]

        def serialize(data, *args, **kwargs):
            if serialize_pending[0]:
                serialize_pending[0] = False
                raise ValueError("independent-secret-exception")
            return json_response(data, *args, **kwargs)

        def fail_snapshot(*args, **kwargs):
            raise RuntimeError("independent-secret-exception")

        def observed_save(**kwargs):
            calls.append(kwargs["expected_revision"])  # Never retain secret kwargs.
            if fault == "readback":
                # Real AccountStore.save replaces bytes, then its own final
                # account snapshot fails. Configuration transaction is untouched.
                monkeypatch.setattr(setup.accounts, "_snapshot", fail_snapshot)
            result = save(**kwargs)
            if fault == "after_commit":
                raise RuntimeError("independent-secret-exception")
            if fault == "serialization":
                serialize_pending[0] = True
            return result

        monkeypatch.setattr(server.web, "json_response", serialize)
        monkeypatch.setattr(setup.accounts, "save", observed_save)
        response = await operation(browser, "complete", revision)
        assert response.status == (503 if fault == "serialization" else 200)
        assert "independent-secret-exception" not in response.text
        assert calls == [staged]
        assert state.config_path.read_bytes() != before
        committed = state.config_path.read_bytes()
        monkeypatch.setattr(setup.accounts, "_snapshot", original_snapshot)
        value = json.loads((await browser.request("GET", ROUTE)).text)
        no_secrets(value, state)
        assert row(value)["phase"] == "binding_unconfirmed"
        assert row(value)["setup_hold"] and not row(value)["can_complete"]
        assert not row(value)["credentials_staged"]
        assert len(value["persisted_bindings"]) == 2
        current = row(value)["revision"]
        for consumed in (revision, current):
            assert (await operation(browser, "complete", consumed)).status == 409
        assert (await operation(browser, "cancel", current)).status == 200
        value = json.loads((await browser.request("GET", ROUTE)).text)
        assert row(value)["setup_hold"] and not row(value)["can_stage"]
        with pytest.raises(ProviderSetupError):
            setup.stage("another-owner", "alpha", "none", "other-canary", "other-canary")
        setup._drafts.clear()
        assert len(setup.snapshot(owner)["persisted_bindings"]) == 2
        fresh = ProviderSetup(
            ProviderLibrary(root), setup.accounts, verifier=setup.verifier,
            scope="synthetic", durable=True,
        )
        assert len(fresh.snapshot("another-owner")["persisted_bindings"]) == 2
        assert state.config_path.read_bytes() == committed and calls == [staged]
        await browser.app.cleanup()

    asyncio.run(scenario())


@pytest.mark.parametrize("fault", ["case_alias", "duplicate", "wrong_region"])
def test_final_internal_mapping_must_still_be_unambiguous(tmp_path, monkeypatch, fault):
    state, _, _, _, _, setup, browser = environment(tmp_path)
    inventory = Management.provider_inventory
    inventory_calls, saves = [], []

    def changed_inventory(manager):
        records = list(inventory(manager))
        inventory_calls.append(True)
        if len(inventory_calls) == 2:
            target = records[-1]
            if fault == "case_alias":
                records.append(replace(target, endpoint_id=target.endpoint_id.upper()))
            elif fault == "duplicate":
                records.append(target)
            else:
                records[-1] = replace(target, region="ForeignFixture")
        return tuple(records)

    monkeypatch.setattr(Management, "provider_inventory", changed_inventory)
    monkeypatch.setattr(setup.accounts, "save", lambda **kwargs: saves.append(True))

    async def scenario():
        revision = await verified(browser, state)
        before = state.config_path.read_bytes()
        response = await operation(browser, "complete", revision)
        assert response.status == 200
        assert len(inventory_calls) == 2
        assert saves == [] and state.config_path.read_bytes() == before
        value = json.loads(response.text)
        assert row(value)["phase"] == "binding_rejected"
        assert not row(value)["credentials_staged"] and not row(value)["can_complete"]
        await browser.app.cleanup()

    asyncio.run(scenario())


@pytest.mark.parametrize("fault", ["authorization", "proof", "draft"])
def test_authority_and_time_revalidated_after_second_mapping(tmp_path, monkeypatch, fault):
    state, _, _, _, now, setup, browser = environment(tmp_path)
    inventory = Management.provider_inventory
    session = Management.session
    revoked = [False]
    inventory_calls, saves = [], []

    def changed_inventory(manager):
        records = inventory(manager)
        inventory_calls.append(True)
        if len(inventory_calls) == 2:
            if fault == "authorization":
                revoked[0] = True
            else:
                now[0] += (setup.PROOF_SECONDS if fault == "proof" else setup.DRAFT_SECONDS) + 1
        return records

    monkeypatch.setattr(Management, "provider_inventory", changed_inventory)
    monkeypatch.setattr(
        Management, "session",
        lambda manager, request: None if revoked[0] else session(manager, request),
    )
    monkeypatch.setattr(setup.accounts, "save", lambda **kwargs: saves.append(True))

    async def scenario():
        revision = await verified(browser, state)
        before = state.config_path.read_bytes()
        response = await operation(browser, "complete", revision)
        assert response.status in {200, 503}
        assert len(inventory_calls) == 2
        assert saves == [] and state.config_path.read_bytes() == before
        assert all(not draft.username and not draft.password for draft in setup._drafts.values())
        await browser.app.cleanup()

    asyncio.run(scenario())


def test_cleanup_hold_arising_during_final_mapping_prevents_commit(tmp_path, monkeypatch):
    state, _, _, _, _, setup, browser = environment(tmp_path)
    inventory = Management.provider_inventory
    real_save = setup.accounts.save
    inventory_calls, saves = [], []

    def changed_inventory(manager):
        records = inventory(manager)
        inventory_calls.append(True)
        if len(inventory_calls) == 2:
            # Model the independently critical cleanup-hold authority changing
            # while final mapping executes, as the frozen PDC-05 requires.
            setup._cleanup_hold = True
        return records

    def observed_save(**kwargs):
        saves.append(True)
        return real_save(**kwargs)

    monkeypatch.setattr(Management, "provider_inventory", changed_inventory)
    monkeypatch.setattr(setup.accounts, "save", observed_save)

    async def scenario():
        revision = await verified(browser, state)
        before = state.config_path.read_bytes()
        response = await operation(browser, "complete", revision)
        assert response.status == 200
        assert len(inventory_calls) == 2 and setup._cleanup_hold is True
        # Independent non-compensatory oracle: cleanup uncertainty forbids save.
        assert saves == []
        assert state.config_path.read_bytes() == before
        assert not row(json.loads(response.text))["can_complete"]
        await browser.app.cleanup()

    asyncio.run(scenario())
