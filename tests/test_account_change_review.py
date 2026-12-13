"""Reviewed desired credentials, real protected requests/store, generated files.

Canonical Requests streaming dispatcher, explicit nonclosing mock transport.
No listeners/runtime/probes; old tests and preview workflows remain unchanged.
"""
import asyncio
from copy import copy
from dataclasses import FrozenInstanceError, replace
from datetime import timedelta
import hashlib
import inspect
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from nexus.management.accounts import AccountStore
from nexus.management.server import SESSION_HEADER
from tests.test_management_service_control_http import Requests
from tests.test_provider_durable_completion import environment
from tests.test_runtime_log_api import assert_protected


BASE = "/api/accounts/"
TARGETS = ["Synthetic:endpoint-1", "Synthetic:endpoint-0"]
USER, PASSWORD = "review-synthetic-user", "review-synthetic-password"


@pytest.fixture
def env(tmp_path, monkeypatch):
    import tests.test_management_service_control_http as canonical
    state, _, _, _, _, initial, _ = environment(tmp_path, count=3)
    document = {
        "host": "127.0.0.1",
        "port_map": {str(port): "Synthetic" for port in range(19080, 19084)},
        "services": {
            "19080": {"service_id": "one", "desired_revision": 1,
                      "endpoint_ids": ["Synthetic:endpoint-0", "Synthetic:endpoint-1"]},
            "19081": {"service_id": "two", "desired_revision": 1,
                      "endpoint_ids": ["Synthetic:endpoint-1", "Synthetic:endpoint-2"]},
            "19082": {"service_id": "three", "desired_revision": 1,
                      "endpoint_ids": ["Synthetic:endpoint-2"]},
        },
    }
    state.config_path.write_text(json.dumps(document))
    for number in range(3):
        extra = {} if number == 2 else {"provider_binding": {
            "provider_id": "alpha" if number == 0 else "beta",
            "library_version": "2026.12.11.1", "manifest_sha256": str(number + 1) * 64}}
        initial.accounts.save(expected_revision=initial.accounts.snapshot()["configuration_revision"],
            endpoint_ids=[f"Synthetic:endpoint-{number}"],
            username=f"old-synthetic-{number}", password=f"old-private-{number}", **extra)
    browser = Requests(state)
    manager = inspect.getclosurevars(browser.app.middlewares[0]).nonlocals["manager"]
    now = [100.0]
    manager.accounts._review_clock = lambda: now[0]
    e = SimpleNamespace(state=state, browser=browser, manager=manager, accounts=manager.accounts,
                        now=now, hook=None, request=None)
    original = canonical.make_mocked_request
    def request(*args, **kwargs):
        kwargs["transport"] = Mock(is_closing=Mock(return_value=False),
                                   get_extra_info=Mock(return_value=None))
        req = original(*args, **kwargs)
        e.request = req
        if e.hook is not None:
            e.hook(req)
        return req
    monkeypatch.setattr(canonical, "make_mocked_request", request)
    scope_read = AccountStore._review_path
    def diagnosed_scope(path, **kwargs):
        try:
            return scope_read(path, **kwargs)
        except Exception as exc:
            import os
            detail = {"type": type(exc).__name__, "errno": getattr(exc, "errno", None)}
            if kwargs.get("maximum") is not None:
                try:
                    before = path.lstat()
                    with path.open("rb") as stream:
                        opened = os.fstat(stream.fileno())
                    detail["different_stat_fields"] = [
                        name for name in ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
                        if getattr(before, name) != getattr(opened, name)]
                except Exception as read_error:
                    detail["diagnosis_type"] = type(read_error).__name__
            print("ACR_SCOPE_DIAGNOSIS=" + json.dumps(detail))
            raise
    monkeypatch.setattr(AccountStore, "_review_path", staticmethod(diagnosed_scope))
    return e


def revision(e):
    return hashlib.sha256(e.state.config_path.read_bytes()).hexdigest()


def facts(e):
    return {str(p.relative_to(e.state.directory)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in e.state.directory.rglob("*") if p.is_file()}


async def preview(e, browser=None, **changes):
    return await (browser or e.browser).request("POST", BASE + "preview",
        dict({"expected_revision": revision(e), "endpoint_ids": list(TARGETS)}, **changes))


async def confirm(e, token, browser=None, **changes):
    return await (browser or e.browser).request("POST", BASE + "confirm", dict({
        "preview_token": token, "acknowledge": True, "username": USER, "password": PASSWORD}, **changes))


def safe(response, e):
    assert_protected(response)
    for value in (USER, PASSWORD, e.browser.session, e.browser.csrf, str(e.state.key_path),
                  "username_encrypted", "password_encrypted", "PRIVATE-CANARY", "rollback_token"):
        assert value not in response.text
    assert "Set-Cookie" not in response.headers


async def start(e):
    await e.browser.login()
    response = await preview(e)
    assert response.status == 200
    return json.loads(response.text)["preview_token"]


def other_session(e):
    other = copy(e.browser)
    # Password-first: a second canonical session issues through the admin store,
    # the only authority the managed session check consults.
    other.session, other.csrf = e.manager.admin.issue()
    return other


@pytest.mark.asyncio
async def test_actual_review_exact_impact_confirm_canonical_save_and_bindings(env, monkeypatch):
    e = env
    await e.browser.login()
    before, original = facts(e), revision(e)
    key_before = e.state.key_path.read_bytes()
    prior = json.loads(e.state.config_path.read_bytes())
    original_save, calls = e.accounts.save, []
    def save(**kwargs):
        assert e.browser.control.lock.locked() and e.accounts.store._lock._is_owned()
        calls.append({k: v for k, v in kwargs.items() if k not in {"username", "password"}})
        return original_save(**kwargs)
    monkeypatch.setattr(e.accounts, "save", save)
    response = await preview(e)
    assert response.status == 200 and calls == [] and facts(e) == before
    payload = json.loads(response.text)
    token = payload["preview_token"]
    assert payload == {
        "contract": "nexus.account-change-review/1", "preview_token": token,
        "expires_in": 60, "configuration_revision": original, "endpoint_ids": sorted(TARGETS),
        "affected_saved_services": [
            {"service_id": "one", "port": 19080, "selected_endpoint_ids": sorted(TARGETS)},
            {"service_id": "two", "port": 19081, "selected_endpoint_ids": ["Synthetic:endpoint-1"]}],
        "impact_scope": "saved_explicit_membership_only", "legacy_region_impact": "unknown",
        "runtime_impact": "unknown", "credential_use": "not_inferred_from_membership",
        "effect": "replace_selected_saved_credentials_only",
        "provider_binding_effect": "preserve_metadata_without_reverification",
        "live_verification": "not_run", "runtime_applied": False,
    }
    plan = e.accounts._review
    assert token not in repr(plan) and USER not in repr(plan)
    with pytest.raises(FrozenInstanceError):
        plan.revision = "replacement"
    payload["endpoint_ids"].clear()
    assert plan.endpoints == tuple(sorted(TARGETS))
    response = await confirm(e, token)
    assert response.status == 200 and calls == [{"expected_revision": original,
                                               "endpoint_ids": tuple(sorted(TARGETS))}]
    page = json.loads(response.text)
    assert page == {"contract": "nexus.account-change-review/1", "outcome": "saved_desired_only",
                    "account_state": json.loads((await e.browser.request("GET", "/api/accounts")).text),
                    "runtime_applied": False, "live_verification": "not_run"}
    safe(response, e)
    current = json.loads(e.state.config_path.read_bytes())
    assert current["services"] == prior["services"] and current["port_map"] == prior["port_map"]
    old = {row["endpoint"]: row for row in prior["credentials"]["entries"]}
    new = {row["endpoint"]: row for row in current["credentials"]["entries"]}
    for endpoint in TARGETS:
        assert new[endpoint]["provider_binding"] == old[endpoint]["provider_binding"]
    assert new["Synthetic:endpoint-2"] == old["Synthetic:endpoint-2"]
    trusted = e.accounts.load_credentials(expected_revision=revision(e)).list_credentials()
    assert all(trusted[key].username == USER and trusted[key].password == PASSWORD for key in TARGETS)
    assert e.state.key_path.read_bytes() == key_before
    assert e.accounts._review is None
    assert (await confirm(e, token)).status == 409 and len(calls) == 1


@pytest.mark.asyncio
async def test_zero_saved_matches_unbound_selection_and_same_plaintext_reencrypt(env):
    e = env
    await e.browser.login()
    # An imported endpoint with no explicit saved membership is not "no impact".
    extra = e.state.profiles_path / "Synthetic" / "extra.ovpn"
    extra.write_bytes((e.state.profiles_path / "Synthetic" / "endpoint-0.ovpn").read_bytes())
    response = await preview(e, endpoint_ids=["Synthetic:extra"])
    page = json.loads(response.text)
    assert response.status == 200 and page["affected_saved_services"] == []
    assert page["legacy_region_impact"] == page["runtime_impact"] == "unknown"
    response = await confirm(e, page["preview_token"])
    assert response.status == 200
    entry = next(row for row in json.loads(e.state.config_path.read_bytes())["credentials"]["entries"]
                 if row["endpoint"] == "Synthetic:extra")
    assert "provider_binding" not in entry
    old_revision = revision(e)
    page = json.loads((await preview(e, endpoint_ids=["Synthetic:extra"])).text)
    assert (await confirm(e, page["preview_token"])).status == 200
    assert revision(e) != old_revision


@pytest.mark.asyncio
async def test_same_owner_replace_failed_preview_foreign_busy_and_wrong_token(env):
    e = env
    token = await start(e)
    first = e.accounts._review
    assert (await preview(e, endpoint_ids=["Missing:entry"])).status == 409
    assert e.accounts._review is first
    other = other_session(e)
    assert (await preview(e, browser=other)).status == 409 and e.accounts._review is first
    assert (await confirm(e, token, browser=other)).status == 409 and e.accounts._review is first
    assert (await confirm(e, "a" * 43)).status == 409 and e.accounts._review is first
    response = await preview(e)
    assert response.status == 200
    assert e.accounts._review is not first
    assert (await confirm(e, token)).status == 409
    second = e.accounts._review
    key = hashlib.sha256(e.browser.session.encode()).hexdigest()
    value = e.manager.admin.load()
    # The canonical store admits only 43-character CSRF values, so rotate to
    # a valid-length value; the plan's captured CSRF digest then mismatches.
    value["sessions"][key]["csrf"] = "rotated-csrf" + "x" * 31
    e.manager.admin.save(value)
    e.browser.csrf = "rotated-csrf" + "x" * 31
    assert (await confirm(e, second.token)).status == 409
    assert e.accounts._review is second


@pytest.mark.asyncio
@pytest.mark.parametrize("change", [
    {"acknowledge": False}, {"acknowledge": 1}, {"acknowledge": "true"}, {"username": ""},
    {"password": None}, {"password": "bad\nvalue"}, {"username": []}, {"password": "x" * 1025},
])
async def test_matching_confirmation_takes_before_ack_and_secret_validation(env, monkeypatch, change):
    e = env
    token = await start(e)
    spy = Mock(side_effect=AssertionError("save forbidden"))
    monkeypatch.setattr(e.accounts, "save", spy)
    response = await confirm(e, token, **change)
    assert response.status == 400 and json.loads(response.text)["reason"] == "account_review_confirmation_rejected"
    assert e.accounts._review is None and (await confirm(e, token)).status == 409
    spy.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("age,allowed", [
    (59.999, True), (60, False), (-1, False), (float("nan"), False),
    (float("inf"), False), (None, False), (True, False),
])
async def test_exact_expiry_and_matching_invalid_clock_consumed(env, age, allowed):
    e = env
    token = await start(e)
    tick = 100 + age if type(age) in (int, float) else age
    e.accounts._review_clock = lambda: tick
    response = await confirm(e, token)
    assert response.status == (200 if allowed else 409)
    assert e.accounts._review is None
    if not allowed:
        assert json.loads(response.text)["reason"] == "account_review_expired"


@pytest.mark.asyncio
@pytest.mark.parametrize("tick", [None, True, float("nan"), float("inf"), "100"])
async def test_invalid_creation_clock_never_installs_plan(env, tick):
    e = env
    await e.browser.login()
    e.accounts._review_clock = lambda: tick
    response = await preview(e)
    assert response.status == 503 and e.accounts._review is None


@pytest.mark.asyncio
@pytest.mark.parametrize("drift", ["config", "ciphertext", "key", "key_path", "config_path", "root", "instance"])
async def test_taken_plan_scope_or_original_revision_drift_cannot_replay(env, monkeypatch, drift):
    e = env
    token = await start(e)
    if drift == "config":
        document = json.loads(e.state.config_path.read_bytes())
        document["unrelated"] = "edit"
        e.state.config_path.write_text(json.dumps(document))
    elif drift == "ciphertext":
        from nexus.utilities.secrets import encrypt_secret
        document = json.loads(e.state.config_path.read_bytes())
        document["credentials"]["entries"][0]["username_encrypted"] = encrypt_secret("old-synthetic-0", e.accounts._key())
        e.state.config_path.write_text(json.dumps(document))
    elif drift == "key":
        from cryptography.fernet import Fernet
        e.state.key_path.write_bytes(Fernet.generate_key())
    elif drift == "key_path":
        alternate = e.state.directory / "key-copy"
        alternate.write_bytes(e.state.key_path.read_bytes())
        e.accounts.key_path = alternate
    elif drift == "config_path":
        alternate = e.state.directory / "config-copy"
        alternate.write_bytes(e.state.config_path.read_bytes())
        e.accounts.store.path = alternate
    elif drift == "root":
        root = e.state.profiles_path
        root.rename(e.state.directory / "old-profiles")
        root.mkdir()
    else:
        e.state.identity_path.write_text("changed-instance")
    before = facts(e)
    spy = Mock(side_effect=AssertionError("save forbidden"))
    monkeypatch.setattr(e.accounts, "save", spy)
    response = await confirm(e, token)
    assert response.status == 409 and json.loads(response.text)["reason"] == "account_review_changed"
    assert e.accounts._review is None and facts(e) == before
    assert (await confirm(e, token)).status == 409
    spy.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("drift", ["selected_missing", "selected_blocked", "selected_hash", "unselected_add",
                                  "unselected_remove", "unselected_hash", "alias", "timestamp_only"])
async def test_complete_static_inventory_is_bound_and_timestamps_excluded(env, monkeypatch, drift):
    e = env
    token = await start(e)
    if drift == "selected_missing":
        (e.state.profiles_path / "Synthetic" / "endpoint-0.ovpn").unlink()
    elif drift == "selected_blocked":
        (e.state.profiles_path / "Synthetic" / "endpoint-0.ovpn").write_bytes(b"client\nup unsafe\n")
    elif drift in ("selected_hash", "unselected_hash"):
        path = e.state.profiles_path / "Synthetic" / ("endpoint-0.ovpn" if drift == "selected_hash" else "endpoint-2.ovpn")
        path.write_bytes(path.read_bytes() + b"# changed\n")
    elif drift == "unselected_add":
        path = e.state.profiles_path / "Synthetic" / "extra.ovpn"
        path.write_bytes((e.state.profiles_path / "Synthetic" / "endpoint-0.ovpn").read_bytes())
    elif drift == "alias":
        # Windows cannot create a second case-only filename. Inject a detached
        # typed inventory alias at the trusted seam; not a positive-source proof.
        original = e.manager.provider_inventory
        def aliased():
            rows = original()
            return tuple(rows) + (replace(rows[0], endpoint_id="synthetic:ENDPOINT-0"),)
        monkeypatch.setattr(e.manager, "provider_inventory", aliased)
    elif drift == "unselected_remove":
        (e.state.profiles_path / "Synthetic" / "endpoint-2.ovpn").unlink()
    else:
        original = e.manager.provider_inventory
        monkeypatch.setattr(e.manager, "provider_inventory", lambda: tuple(
            replace(row, checked_at=row.checked_at + timedelta(days=1)) for row in original()))
    response = await confirm(e, token)
    assert response.status == (200 if drift == "timestamp_only" else 409)
    assert e.accounts._review is None


@pytest.mark.asyncio
@pytest.mark.parametrize("when", ["body", "lock", "first_inventory", "final_inventory", "expiry_final", "scope_final"])
async def test_authority_rechecked_after_await_and_costly_validation(env, monkeypatch, when):
    e = env
    token = await start(e)
    original = e.manager.provider_inventory
    calls = []
    if when in ("first_inventory", "final_inventory", "expiry_final", "scope_final"):
        def inventory():
            rows = original()
            calls.append(None)
            if len(calls) == (1 if when == "first_inventory" else 2):
                if when == "expiry_final":
                    e.now[0] += 60
                elif when == "scope_final":
                    e.state.identity_path.write_text("changed-instance")
                else:
                    e.manager.admin.revoke(e.browser.session)
            return rows
        monkeypatch.setattr(e.manager, "provider_inventory", inventory)
    elif when == "body":
        def hook(req):
            chunks = iter(e.browser.payload.readany.side_effect)
            async def read():
                e.manager.admin.revoke(e.browser.session)
                return next(chunks)
            e.browser.payload.readany.side_effect = read
        e.hook = hook
    spy = Mock(side_effect=AssertionError("save forbidden"))
    monkeypatch.setattr(e.accounts, "save", spy)
    if when == "lock":
        await e.browser.control.lock.acquire()
        task = asyncio.create_task(confirm(e, token))
        await asyncio.sleep(0)
        assert not task.done()
        e.manager.admin.revoke(e.browser.session)
        e.browser.control.lock.release()
        response = await task
    else:
        response = await confirm(e, token)
    assert response.status == (409 if when in ("expiry_final", "scope_final") else 401)
    spy.assert_not_called()
    if when in ("first_inventory", "final_inventory", "expiry_final", "scope_final"):
        assert e.accounts._review is None


@pytest.mark.asyncio
async def test_final_config_read_wall_expiry_prevents_save_and_consumes_plan(env, monkeypatch):
    import nexus.management.admin_auth as admin_auth
    e = env
    token = await start(e)
    assert e.accounts._review is not None
    key = hashlib.sha256(e.browser.session.encode()).hexdigest()
    # Password-first: the canonical session clock lives in the admin store and
    # the managed session check reads it there, so age the admin auth clock.
    expiry = e.manager.admin.load()["sessions"][key]["expires"]
    wall = [expiry - 1.0]
    monkeypatch.setattr(admin_auth, "time", SimpleNamespace(time=lambda: wall[0]))
    original_review_read, reads = e.accounts._review_read, []
    def review_read(revision):
        result = original_review_read(revision)
        reads.append(None)
        if len(reads) == 3:
            # The session remains expired through final delivery; no real sleep.
            wall[0] = expiry + 1.0
        return result
    monkeypatch.setattr(e.accounts, "_review_read", review_read)
    original_save, calls = e.accounts.save, []
    def save(**kwargs):
        calls.append(kwargs["expected_revision"])
        return original_save(**kwargs)
    monkeypatch.setattr(e.accounts, "save", save)
    before = facts(e)
    response = await confirm(e, token)
    assert_protected(response)
    assert len(reads) == 3 and wall[0] > expiry
    assert (response.status, len(calls), facts(e) == before,
            e.accounts._review is None, "account_change_unconfirmed" in response.text) == (
        401, 0, True, True, False)


@pytest.mark.asyncio
async def test_admin_load_crossing_review_age_during_final_authorization_prevents_save(env, monkeypatch):
    from nexus.management.admin_auth import AdminAuthentication
    e = env
    auth = AdminAuthentication(e.state.directory)
    auth.set_password("admin-synthetic-password")
    raw, csrf = auth.issue()
    e.manager.admin = auth
    e.browser.session, e.browser.csrf = raw, csrf
    response = await preview(e)
    assert response.status == 200
    token = json.loads(response.text)["preview_token"]
    assert e.accounts._review is not None
    plan_tick = e.accounts._review.tick
    original_review_read, review_reads = e.accounts._review_read, []
    def review_read(revision):
        result = original_review_read(revision)
        review_reads.append(None)
        return result
    monkeypatch.setattr(e.accounts, "_review_read", review_read)
    original_load, loads, pending, crossed = auth.load, [], False, False
    def load():
        nonlocal pending, crossed
        result = original_load()
        loads.append(None)
        if len(review_reads) >= 3:
            pending = True
        if pending and not crossed:
            # Deterministic monotonic crossing exactly at age60 during the
            # final successful authorization's synchronous admin load I/O;
            # the managed login remains valid. No real sleep, no clock-function
            # side effect outside the canonical session seam.
            e.now[0] = plan_tick + 60.0
            crossed = True
        return result
    monkeypatch.setattr(auth, "load", load)
    original_save, calls = e.accounts.save, []
    def save(**kwargs):
        calls.append(kwargs["expected_revision"])
        return original_save(**kwargs)
    monkeypatch.setattr(e.accounts, "save", save)
    before = facts(e)
    response = await confirm(e, token)
    assert_protected(response)
    assert len(review_reads) == 3 and len(loads) >= 5 and crossed and e.now[0] == plan_tick + 60.0
    assert (response.status, len(calls), facts(e) == before,
            e.accounts._review is None, "account_review_expired" in response.text) == (
        409, 0, True, True, True)


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["before_save_work", "replace", "readback", "after_save", "serialize", "auth", "cancel"])
async def test_invoked_save_uncertainty_consumes_no_retry_and_records_actual_commit(env, monkeypatch, failure):
    import nexus.management.server as server
    e = env
    token = await start(e)
    before = facts(e)
    original, calls = e.accounts.save, []
    if failure == "replace":
        monkeypatch.setattr(e.accounts.store, "_replace", Mock(side_effect=OSError("PRIVATE-CANARY")))
    if failure == "readback":
        transact = e.accounts.store._transact
        def committed(*args, **kwargs):
            result = transact(*args, **kwargs)
            monkeypatch.setattr(e.accounts, "_snapshot", Mock(side_effect=OSError("PRIVATE-CANARY")))
            return result
        monkeypatch.setattr(e.accounts.store, "_transact", committed)
    def save(**kwargs):
        calls.append(kwargs["expected_revision"])
        if failure == "before_save_work":
            raise ValueError("PRIVATE-CANARY")
        result = original(**kwargs)
        if failure == "after_save":
            raise ValueError("PRIVATE-CANARY")
        if failure == "auth":
            e.manager.admin.revoke(e.browser.session)
        elif failure == "cancel":
            asyncio.current_task().cancel()
        return result
    monkeypatch.setattr(e.accounts, "save", save)
    if failure == "serialize":
        original_response = server.web.json_response
        def response(data, **kwargs):
            if data.get("outcome") == "saved_desired_only":
                raise ValueError("PRIVATE-CANARY")
            return original_response(data, **kwargs)
        monkeypatch.setattr(server.web, "json_response", response)
    if failure == "cancel":
        task = asyncio.create_task(confirm(e, token))
        with pytest.raises(asyncio.CancelledError):
            await task
    else:
        response = await confirm(e, token)
        assert response.status == 503 and json.loads(response.text)["reason"] == "account_change_unconfirmed"
        safe(response, e)
    assert len(calls) == 1 and e.accounts._review is None
    if failure in ("before_save_work", "replace"):
        assert facts(e) == before
    else:
        assert revision(e) != calls[0]  # Observed actual persisted change, not a rollback assertion.


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["serialize", "auth", "newer"])
async def test_preview_delivery_cleanup_captured_plan_only(env, monkeypatch, failure):
    import nexus.management.server as server
    e = env
    await e.browser.login()
    original, newer = server.web.json_response, []
    def response(data, **kwargs):
        if "preview_token" in data:
            if failure == "auth":
                result = original(data, **kwargs)
                e.manager.admin.revoke(e.browser.session)
                return result
            if failure == "newer":
                plan = replace(e.accounts._review, token="a" * 43)
                e.accounts._review = plan
                newer.append(plan)
            raise ValueError("PRIVATE-CANARY")
        return original(data, **kwargs)
    monkeypatch.setattr(server.web, "json_response", response)
    response = await preview(e)
    assert response.status == (401 if failure == "auth" else 503)
    assert e.accounts._review is (newer[0] if newer else None)


@pytest.mark.asyncio
async def test_double_confirmation_cancel_and_owned_logout(env, monkeypatch):
    e = env
    token = await start(e)
    original, calls = e.accounts.save, []
    def save(**kwargs):
        calls.append(None)
        return original(**kwargs)
    monkeypatch.setattr(e.accounts, "save", save)
    first, second = await asyncio.gather(confirm(e, token), confirm(e, token))
    assert sorted([first.status, second.status]) == [200, 409] and len(calls) == 1
    token = json.loads((await preview(e)).text)["preview_token"]
    other = other_session(e)
    assert (await other.request("POST", BASE + "cancel", {"preview_token": token})).status == 409
    assert (await other.request("POST", "/api/logout", {})).status == 200 and e.accounts._review is not None
    assert (await e.browser.request("POST", "/api/logout", {})).status == 200 and e.accounts._review is None


@pytest.mark.asyncio
async def test_cancel_no_profile_config_read_even_expired_and_no_undo(env, monkeypatch):
    e = env
    token = await start(e)
    e.now[0] += 60
    poison = Mock(side_effect=AssertionError("PRIVATE-CANARY"))
    monkeypatch.setattr(e.manager, "provider_inventory", poison)
    monkeypatch.setattr(e.accounts.store, "_read", poison)
    monkeypatch.setattr(e.accounts, "review_scope", poison)
    response = await e.browser.request("POST", BASE + "cancel", {"preview_token": token})
    assert response.status == 200 and json.loads(response.text) == {"cancelled": True, "runtime_applied": False}
    assert (await confirm(e, token)).status == 409
    poison.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("changes", [
    {"username": USER}, {"password": PASSWORD}, {"expected_revision": None},
    {"expected_revision": "A" * 64}, {"endpoint_ids": []}, {"endpoint_ids": None},
    {"endpoint_ids": ["Synthetic:endpoint-0"] * 2}, {"endpoint_ids": ["*"]},
    {"endpoint_ids": [True]}, {"endpoint_ids": [" Synthetic:endpoint-0"]},
])
async def test_preview_strict_no_secret_admission_preserves_existing_plan(env, monkeypatch, changes):
    e = env
    await start(e)
    plan = e.accounts._review
    poison = Mock(side_effect=AssertionError("PRIVATE-CANARY"))
    monkeypatch.setattr(e.manager, "provider_inventory", poison)
    response = await preview(e, **changes)
    assert response.status == 400 and json.loads(response.text)["reason"] == "invalid_account_review_fields"
    assert e.accounts._review is plan
    safe(response, e)
    poison.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("changes", [
    {"preview_token": None}, {"preview_token": "short"}, {"preview_token": "!" * 43},
    {"endpoint_ids": TARGETS}, {"provider_binding": {}}, {"expected_revision": "a" * 64},
])
async def test_confirm_shape_failure_does_not_consume(env, changes):
    e = env
    token = await start(e)
    plan = e.accounts._review
    response = await confirm(e, token, **changes)
    assert response.status == 400 and e.accounts._review is plan


@pytest.mark.asyncio
async def test_json_media_encoding_and_post_security_before_review(env, monkeypatch):
    e = env
    await e.browser.login()
    poison = Mock(side_effect=AssertionError("PRIVATE-CANARY"))
    monkeypatch.setattr(e.accounts, "preview_change", poison)
    path = BASE + "preview"
    for raw in (b'[]', b'{"x":NaN}', b'{"x":1,"x":2}', b'{"x":{"a":1,"a":2}}', b'bad'):
        response = await e.browser.request("POST", path, raw=raw)
        assert response.status == 400 and json.loads(response.text)["reason"] == "invalid_account_review_fields"
    assert (await e.browser.request("POST", path, {}, headers={"Content-Encoding": "gzip"})).status == 415
    assert (await e.browser.request("POST", path, {}, headers={"Content-Type": "text/plain"})).status == 415
    assert (await e.browser.request("POST", path, raw=b" " * 17000)).status == 413
    for headers, status in [
        ({SESSION_HEADER: ""}, 401), ({"Origin": "http://foreign.invalid"}, 403),
        ({"X-Nexus-CSRF": "bad"}, 403), ({"Host": "foreign.invalid"}, 403),
        ({"Sec-Fetch-Site": "cross-site"}, 403), ({"Forwarded": "bad"}, 403),
    ]:
        response = await e.browser.request("POST", path, {}, headers=headers)
        assert response.status == status
    assert (await e.browser.request("POST", path + "?token=bad", {})).status == 400
    poison.assert_not_called()


@pytest.mark.asyncio
async def test_privacy_no_runtime_effects_mirrors_and_unbound_selection(env, monkeypatch):
    e = env
    await e.browser.login()
    poison = Mock(side_effect=AssertionError("PRIVATE-CANARY"))
    with monkeypatch.context() as scoped:
        for obj, names in [(e.browser.control, ["act", "plan", "snapshot"]),
                           (e.manager, ["service_status", "record_event"]),
                           (e.manager.provider_setup, ["stage", "verify", "complete", "acquire"]),
                           (asyncio, ["create_task", "ensure_future"])]:
            for name in names:
                scoped.setattr(obj, name, poison)
        response = await preview(e, endpoint_ids=["Synthetic:endpoint-2", "Synthetic:endpoint-0"])
        assert response.status == 200
        plan = e.accounts._review
        assert all(name not in vars(plan) for name in ("username", "password", "ciphertext", "key"))
        assert all(value not in repr(plan) for value in (USER, PASSWORD, plan.token, str(e.state.key_path)))
        safe(response, e)
        response = await confirm(e, json.loads(response.text)["preview_token"])
        assert response.status == 200
        poison.assert_not_called()
    entries = json.loads(e.state.config_path.read_bytes())["credentials"]["entries"]
    assert "provider_binding" not in next(row for row in entries if row["endpoint"] == "Synthetic:endpoint-2")
    assert e.manager.events.sequence == 0
    root = Path(__file__).resolve().parents[1]
    for name in ("accounts.py", "server.py"):
        assert (root / "src/nexus/management" / name).read_bytes() == (root / "nexus/management" / name).read_bytes()
    assert Path(inspect.getfile(AccountStore)).resolve() == root / "src/nexus/management/accounts.py"


@pytest.mark.parametrize("changed_during_read", [False, True])
def test_stable_owned_scope_read_diagnosis(env, monkeypatch, changed_during_read):
    import os
    e = env
    real, calls = os.fstat, []
    def descriptor_stat(fd):
        row = real(fd)
        calls.append(None)
        values = {name: getattr(row, name) for name in dir(row) if name.startswith("st_")}
        # A stable API representation offset is not a file change. A change
        # between the two descriptor observations must still be rejected.
        values["st_ctime_ns"] += 1_000_000 + (len(calls) if changed_during_read else 0)
        return SimpleNamespace(**values)
    monkeypatch.setattr(os, "fstat", descriptor_stat)
    if changed_during_read:
        with pytest.raises(ValueError):
            AccountStore._review_path(e.state.key_path, maximum=4096)
    else:
        result = AccountStore._review_path(e.state.key_path, maximum=4096)
        assert result[-1] == hashlib.sha256(e.state.key_path.read_bytes()).hexdigest()
