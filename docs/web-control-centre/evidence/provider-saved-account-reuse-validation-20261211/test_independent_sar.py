"""Four synthetic consumed saved-stage seams; no sockets or real credentials."""
from dataclasses import replace
import asyncio
import json
import os
from unittest.mock import Mock

import pytest

from tests.test_provider_saved_account_reuse import (
    env, body, draft, values, poison_writes, ROUTE,
)


def facts(control, **values):
    print("SAR_FACT " + json.dumps(dict(control=control, **values), sort_keys=True))


@pytest.mark.asyncio
async def test_successful_saved_stage_clears_actual_manual_predecessor_only(env, monkeypatch):
    e = env
    await e.browser.login(e.state)
    response = await e.browser.request("POST", ROUTE, {
        "operation": "credentials", "provider_id": "alpha",
        "expected_revision": "none", "username": "heldout-manual-user",
        "password": "heldout-manual-password",
    })
    assert response.status == 200
    old = draft(e)
    revision = old.revision
    before = values(e.state.directory), values(e.root)
    forbidden = poison_writes(e, monkeypatch)
    response = await e.browser.request("POST", ROUTE, body(e, revision))
    new = draft(e)
    cleared = not old.username and not old.password and old.cancelled.is_set() and old.verified_until == 0
    unchanged = (values(e.state.directory), values(e.root)) == before
    facts("SAR-MANUAL-PREDECESSOR", status=response.status, old_cleared=cleared,
          new_distinct=new is not old, new_proof_deadline=new.verified_until,
          original_revision=new.config_revision == e.revision,
          durable_unchanged=unchanged, verifier_calls=len(e.calls))
    assert response.status == 200 and cleared and new is not old
    assert new.phase == "sample_required" and new.verified_until == 0
    assert new.config_revision == e.revision and not new.cancelled.is_set()
    assert unchanged and not e.calls
    for mock in forbidden:
        mock.assert_not_called()


@pytest.mark.asyncio
async def test_response_failure_clears_captured_candidate_not_newer_row(env, monkeypatch):
    import nexus.management.server as server
    e = env
    await e.browser.login(e.state)
    before = values(e.state.directory), values(e.root)
    response = server.web.json_response
    captured = {}

    def fail_after_newer_row(data, **kwargs):
        if "providers" in data:
            old = draft(e)
            new = replace(old, revision="heldout-newer-attempt", cancelled=asyncio.Event())
            owner_key = next(k for k, v in e.setup._drafts.items() if v is old)
            e.setup._drafts[owner_key] = new
            marker = object()
            e.setup._acquisition_proofs[owner_key] = marker
            captured.update(old=old, new=new, key=owner_key, marker=marker)
            raise ValueError("HELDOUT PRIVATE RESPONSE FAILURE")
        return response(data, **kwargs)

    monkeypatch.setattr(server.web, "json_response", fail_after_newer_row)
    result = await e.browser.request("POST", ROUTE, body(e))
    old, new = captured["old"], captured["new"]
    old_cleared = not old.username and not old.password and old.cancelled.is_set()
    new_preserved = (draft(e) is new and bool(new.username and new.password)
                     and not new.cancelled.is_set()
                     and e.setup._acquisition_proofs[captured["key"]] is captured["marker"])
    unchanged = (values(e.state.directory), values(e.root)) == before
    facts("SAR-DELIVERY-CAPTURED-ONLY", status=result.status, old_cleared=old_cleared,
          newer_and_its_marker_preserved=new_preserved, durable_unchanged=unchanged,
          new_cleanup_hold=e.setup._cleanup_hold)
    assert result.status == 503 and json.loads(result.text)["reason"] == "provider_saved_account_unconfirmed"
    assert "HELDOUT PRIVATE" not in result.text
    assert old_cleared and old.verified_until == 0 and new_preserved
    assert unchanged and not e.setup._cleanup_hold and not e.calls


@pytest.mark.asyncio
async def test_control_lock_wait_then_replaced_draft_refuses_before_secret_read(env, monkeypatch):
    e = env
    await e.browser.login(e.state)
    assert (await e.browser.request("POST", ROUTE, body(e))).status == 200
    old = draft(e)
    revision = old.revision
    read = Mock(side_effect=AssertionError("HELDOUT SECRET READ"))
    monkeypatch.setattr(e.setup.accounts, "load_provider_sample", read)
    lock = e.browser.control.lock
    await lock.acquire()
    job = asyncio.create_task(e.browser.request("POST", ROUTE, body(e, revision)))
    try:
        await asyncio.sleep(0)
        assert not job.done() and len(lock._waiters) == 1
        key = next(k for k, v in e.setup._drafts.items() if v is old)
        new = replace(old, revision="heldout-current-attempt", cancelled=asyncio.Event())
        e.setup._drafts[key] = new
    finally:
        lock.release()
    response = await job
    preserved = draft(e) is new and bool(new.username) and not new.cancelled.is_set()
    facts("SAR-POST-WAIT-DRAFT-CAS", status=response.status,
          secret_reads=read.call_count, newer_preserved=preserved,
          predecessor_not_selected_for_cleanup=bool(old.username) and not old.cancelled.is_set())
    assert response.status == 409 and json.loads(response.text)["reason"] == "provider_setup_changed"
    read.assert_not_called()
    assert preserved and old.username and not old.cancelled.is_set()


@pytest.mark.asyncio
async def test_linked_key_refusal_clears_only_matching_manual_draft(env, tmp_path):
    e = env
    await e.browser.login(e.state)
    assert (await e.browser.request("POST", ROUTE, {
        "operation": "credentials", "provider_id": "alpha", "expected_revision": "none",
        "username": "heldout-manual-user", "password": "heldout-manual-password",
    })).status == 200
    old = draft(e)
    revision = old.revision
    alias = tmp_path / "heldout-key-hardlink"
    os.link(e.state.key_path, alias)
    assert e.state.key_path.stat().st_nlink == 2
    before = values(e.state.directory), values(e.root), alias.read_bytes()
    response = await e.browser.request("POST", ROUTE, body(e, revision))
    cleared = not old.username and not old.password and old.cancelled.is_set()
    unchanged = (values(e.state.directory), values(e.root), alias.read_bytes()) == before
    facts("SAR-LINKED-KEY", status=response.status, affected_cleared=cleared,
          durable_unchanged=unchanged, new_cleanup_hold=e.setup._cleanup_hold)
    assert response.status == 503 and json.loads(response.text)["reason"] == "provider_saved_account_unavailable"
    assert cleared and old.phase == "saved_account_unavailable" and old.verified_until == 0
    assert unchanged and not e.setup._cleanup_hold and not e.calls
