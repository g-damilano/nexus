"""Protected inventory-consumer HTTP tests (contract v3.1 §2, §5, §6, §7).

In-process synthetic fixtures only: no listening socket, no live VPN, no real
credentials. The existing handler fixture style (Browser/make_mocked_request,
explicit nonclosing mock transport as in test_account_change_review.py) is
reused. Core 140-test population stays retained elsewhere (tests/
test_inventory_report.py is untouched here).
"""
import hashlib
import inspect
import json
import shutil
import time
from datetime import datetime, timezone
from unittest.mock import AsyncMock, Mock

import pytest
from aiohttp import web
from aiohttp.test_utils import make_mocked_request

from nexus.management import inventory_review as inventory_review_module
from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import prepare_state
from nexus.management.inventory_review import (
    MAX_IMPACT_ROWS,
    MAX_REVIEW_SLOTS,
    MAX_RESPONSE_BYTES,
    REASON_SLOTS_FULL,
    InventoryReviewOrchestrator,
    ReviewSessionStore,
)
from nexus.management.server import create_app
from nexus.management.service_control import ControlError


PROFILE = (
    "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
    "<ca>\nSYNTHETIC CA\n</ca>\n"
)


PASSWORD = "synthetic administrator test password"


class Browser:
    """In-process authenticated HTTP dispatch; never binds a listening socket."""

    def __init__(self, app):
        self.app = app
        app.freeze()
        self.session = self.csrf = ""

    async def request(self, method, path, body=None, *, session=None, csrf=None,
                      headers=None, query=None, raw_body=None):
        payload = Mock()
        if raw_body is not None:
            payload.readany = AsyncMock(side_effect=[raw_body, b""])
        else:
            payload.readany = AsyncMock(side_effect=[json.dumps(body).encode(), b""])
        hdrs = {"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
                "Content-Type": "application/json",
                "X-Nexus-Session": session if session is not None else self.session,
                "X-Nexus-CSRF": csrf if csrf is not None else self.csrf}
        if headers:
            hdrs.update(headers)
        path_with_query = path + (f"?{query}" if query else "")
        incoming = make_mocked_request(
            method, path_with_query, app=self.app, payload=payload, headers=hdrs,
            transport=Mock(is_closing=Mock(return_value=False),
                           get_extra_info=Mock(return_value=None)),
        )
        response = await self.app._handle(incoming)
        try:
            value = json.loads(response.text)
        except ValueError:
            value = {"error": "non_json_response"}
        return response.status, value

    async def login(self, password=PASSWORD):
        # Password-first: login is repeatable with the instance password;
        # the old single-use bootstrap token is never issued.
        status, value = await self.request(
            "POST", "/api/login", {"password": password})
        assert status == 200
        self.session, self.csrf = value["session"], value["csrf"]


def _manager(browser_or_app):
    app = browser_or_app.app if isinstance(browser_or_app, Browser) else browser_or_app
    return inspect.getclosurevars(app.middlewares[0]).nonlocals["manager"]


def _state(tmp_path, *, config_services=None):
    state = prepare_state(tmp_path / "state")
    # Password-first: the fixture configures the administrator password so
    # every protected route is reachable through a real password login.
    AdminAuthentication(state.directory).set_password(PASSWORD)
    document = {
        "host": "127.0.0.1", "dry_run": False,
        "port_map": {"19080": "east"}, "port_redistribution": {},
        "services": config_services if config_services is not None else {},
    }
    state.config_path.write_text(json.dumps(document))
    return state


def _write_profile(state, region, name, content=PROFILE):
    folder = state.profiles_path / region
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.ovpn").write_text(content, encoding="utf-8")


# ---------------------------------------------------------------------------
# Capture: create-only / replace-only CAS, body bounds, auth gates
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_baseline_create_only_and_replace_only(tmp_path):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()

    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 200
    assert set(value) == {"baseline_id", "counts", "consistency"}
    assert value["consistency"] == "per_file_only"
    assert value["counts"]["endpoints"] == 1
    first_id = value["baseline_id"]
    assert isinstance(first_id, str) and 0 < len(first_id) <= 64

    # create-only against an existing baseline: conflict, baseline preserved.
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 409
    assert value["reason"] == "inventory_baseline_conflict"
    assert value["current_baseline_id"] == first_id  # same-session: current id only

    # replace-only with the current id: succeeds; replaced id ceases to resolve.
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": first_id})
    assert status == 200
    second_id = value["baseline_id"]
    assert second_id != first_id

    # stale replace-only: conflict revealing the CURRENT id only.
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": first_id})
    assert status == 409
    assert value["reason"] == "inventory_baseline_conflict"
    assert value["current_baseline_id"] == second_id


@pytest.mark.asyncio
async def test_baseline_body_bounds_and_duplicates(tmp_path):
    state = _state(tmp_path)
    browser = Browser(create_app(state))
    await browser.login()

    # Extra key: rejected.
    status, value = await browser.request(
        "POST", "/api/inventory/baseline",
        {"expected_baseline_id": None, "extra": 1})
    assert status == 400
    # Missing key: rejected.
    status, _ = await browser.request("POST", "/api/inventory/baseline", {})
    assert status == 400
    # Non-string / oversized / non-ASCII ids: rejected.
    for bad in ("x" * 65, "é", 5, [], True):
        status, _ = await browser.request(
            "POST", "/api/inventory/baseline", {"expected_baseline_id": bad})
        assert status == 400
    # Wrong content type: rejected (canonical _json gate, mapped to fixed 400).
    status, _ = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None},
        headers={"Content-Type": "text/plain"})
    assert status == 400
    # Duplicate JSON keys: rejected by the canonical _json object_pairs_hook.
    status, _ = await browser.request(
        "POST", "/api/inventory/baseline", raw_body=(
            b'{"expected_baseline_id": null, "expected_baseline_id": null}'))
    assert status == 400
    # JSON constants: rejected under strict_constants.
    status, _ = await browser.request(
        "POST", "/api/inventory/baseline", raw_body=(
            b'{"expected_baseline_id": NaN}'))
    assert status == 400


@pytest.mark.asyncio
async def test_baseline_requires_auth_and_same_origin_csrf(tmp_path):
    state = _state(tmp_path)
    browser = Browser(create_app(state))

    # No session: 401 (authentication), never 409.
    status, _ = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None},
        session="bogus", csrf="bogus")
    assert status == 401

    # Session but bad CSRF: 403.
    await browser.login()
    status, _ = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None},
        csrf="")
    assert status == 403
    # Missing Origin: 403.
    status, _ = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None},
        headers={"Origin": ""})
    assert status == 403
    # Query parameters: rejected.
    status, _ = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None},
        query="x=1")
    assert status == 400


@pytest.mark.asyncio
async def test_scan_failure_preserves_baseline(tmp_path):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 200
    baseline_id = value["baseline_id"]

    # Make the regions root vanish: capture fails closed; baseline preserved.
    shutil.rmtree(state.profiles_path)
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": baseline_id})
    assert status == 409
    assert value["reason"] == "inventory_scan_incomplete"
    # The report side also fails closed with the same fixed code, no diff.
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 409
    assert value["reason"] == "inventory_scan_incomplete"
    # Baseline still resolves for the same session once the library returns.
    _write_profile(state, "east", "alpha")
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    assert value["baseline_id"] == baseline_id


# ---------------------------------------------------------------------------
# Changes: no baseline vs invalid session, conflict disclosure, frozen report
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_changes_no_baseline_vs_invalid_session(tmp_path):
    state = _state(tmp_path)
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": "any"})
    assert status == 409
    assert value["reason"] == "inventory_baseline_required"

    # Invalid session: 401, never 409 (auth and baseline state never substitute).
    status, _ = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": "any"},
        session="bogus", csrf="bogus")
    assert status == 401


@pytest.mark.asyncio
async def test_changes_body_bounds(tmp_path):
    state = _state(tmp_path)
    browser = Browser(create_app(state))
    await browser.login()
    for bad in ({}, {"baseline_id": "x", "extra": 1}, {"baseline_id": ""},
                {"baseline_id": "x" * 65}, {"baseline_id": 5},
                {"baseline_id": "é"}):
        status, _ = await browser.request("POST", "/api/inventory/changes", bad)
        assert status == 400
    status, _ = await browser.request(
        "POST", "/api/inventory/changes", raw_body=(
            b'{"baseline_id": "a", "baseline_id": "b"}'))
    assert status == 400


@pytest.mark.asyncio
async def test_changes_conflict_reveals_current_id_only(tmp_path):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    baseline_id = value["baseline_id"]

    # Stale id: conflict reveals the CURRENT opaque id only (§2.4).
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": "stale-id"})
    assert status == 409
    assert value["reason"] == "inventory_baseline_conflict"
    assert value["current_baseline_id"] == baseline_id
    # No row content, no other fields beyond the fixed conflict disclosure.
    assert set(value) <= {"error", "reason", "current_baseline_id"}


@pytest.mark.asyncio
async def test_changes_added_missing_unchanged_and_no_auto_advance(tmp_path):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    baseline_id = value["baseline_id"]

    # Unchanged: identical library.
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    assert value["contract"] == "nexus.inventory-change-report/1"
    assert value["baseline_id"] == baseline_id
    assert set(value) == {
        "contract", "baseline_id", "captured_at", "scan_complete", "scan_reasons",
        "consistency", "changes", "counts", "impact_truncated", "detail_truncated",
    }
    assert value["changes"] == []
    assert value["counts"]["added"] == 0
    assert value["counts"]["missing"] == 0
    assert value["counts"]["unchanged"] == 1
    assert value["scan_complete"] is True
    assert value["scan_reasons"] == []
    assert value["detail_truncated"] is False
    assert value["impact_truncated"] is False

    # Add + remove: added and missing with exact ids and classifications.
    _write_profile(state, "east", "beta")
    (state.profiles_path / "east" / "alpha.ovpn").unlink()
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    ids = {row["endpoint_id"] for row in value["changes"]}
    assert ids == {"east:alpha", "east:beta"}
    classifications = {row["endpoint_id"]: row["classification"]
                       for row in value["changes"]}
    assert classifications == {"east:alpha": "missing", "east:beta": "added"}
    assert value["counts"]["added"] == 1 and value["counts"]["missing"] == 1
    assert [row["endpoint_id"] for row in value["changes"]] == sorted(ids)

    # No auto-advance: the stored baseline still resolves and is unchanged.
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    assert value["baseline_id"] == baseline_id
    assert value["changes"] != []  # same frozen baseline, same current state


@pytest.mark.asyncio
async def test_changes_profile_and_dependency_classification(tmp_path):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    baseline_id = value["baseline_id"]

    # Profile content change: changed_profile with profile_sha256 field.
    _write_profile(state, "east", "alpha", content=PROFILE.replace("1194", "1195"))
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    row = value["changes"][0]
    assert row["endpoint_id"] == "east:alpha"
    assert row["classification"] == "changed_profile"
    assert "profile_sha256" in row["changed_fields"]
    # Privacy: no content, paths or secrets in the response.
    text = json.dumps(value)
    assert "synthetic.invalid" not in text
    assert str(state.profiles_path) not in text


@pytest.mark.asyncio
async def test_complete_empty_vs_nonempty_baseline(tmp_path):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    baseline_id = value["baseline_id"]

    # Delete the region dir entirely: complete-empty enumeration, not incompleteness.
    shutil.rmtree(state.profiles_path / "east")
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    assert value["scan_complete"] is True
    assert value["counts"]["missing"] == 1
    assert value["changes"][0]["endpoint_id"] == "east:alpha"
    assert value["changes"][0]["classification"] == "missing"
    assert value["changes"][0]["current_status"] is None


# ---------------------------------------------------------------------------
# Saved impact (§7): exact explicit IDs, legacy unknown, 64-row cap
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_saved_impact_exact_ids_and_legacy_unknown(tmp_path):
    state = _state(tmp_path)
    # Legacy row: a mapped port with no service record (endpoint_ids None).
    document = {
        "host": "127.0.0.1", "dry_run": False,
        "port_map": {"19080": "east", "19081": "east"},
        "port_redistribution": {},
        "services": {"19080": {"service_id": "svc-east", "desired_revision": 1,
                               "endpoint_ids": ["east:alpha", "east:beta"]}},
    }
    state.config_path.write_text(json.dumps(document))
    before = state.config_path.read_bytes()
    _write_profile(state, "east", "alpha")
    _write_profile(state, "east", "beta")
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    baseline_id = value["baseline_id"]

    # Remove alpha: the legacy row (19081, endpoint_ids None) may cover any
    # endpoint, so impact is explicitly unknown (§7) — never silently skipped
    # into an empty exact result.
    (state.profiles_path / "east" / "alpha.ovpn").unlink()
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    row = next(r for r in value["changes"] if r["endpoint_id"] == "east:alpha")
    assert row["affected_services"] == "unknown"
    # Unchanged members are counted, never listed (§3.4 rule 5).
    assert "east:beta" not in {r["endpoint_id"] for r in value["changes"]}
    assert value["counts"]["unchanged"] == 1
    assert value["counts"]["affected_services_total"] == 0
    assert value["impact_truncated"] is False
    # Config bytes untouched: the report never mutates configuration.
    state_config = state.config_path.read_bytes()
    assert state_config == before
    assert b"east:alpha" in state_config


@pytest.mark.asyncio
async def test_saved_impact_64_row_cap_truthful(tmp_path):
    state = _state(tmp_path)
    ports = [str(20000 + i) for i in range(70)]
    services = {
        port: {"service_id": f"svc-{i}", "desired_revision": 1,
               "endpoint_ids": ["east:alpha"]}
        for i, port in enumerate(ports)
    }
    state.config_path.write_text(json.dumps({
        "host": "127.0.0.1", "dry_run": False,
        "port_map": {port: "east" for port in ports},
        "port_redistribution": {}, "services": services,
    }))
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    baseline_id = value["baseline_id"]

    (state.profiles_path / "east" / "alpha.ovpn").unlink()
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    row = value["changes"][0]
    assert len(row["affected_services"]) == MAX_IMPACT_ROWS
    assert row["affected_services"] == sorted(row["affected_services"])
    assert value["counts"]["affected_services_total"] == 70
    assert value["impact_truncated"] is True


# ---------------------------------------------------------------------------
# Response size cap (§5): 64 KiB with counts-only fallback
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_response_64kib_counts_only_fallback(tmp_path):
    state = _state(tmp_path)
    # Many long-stemmed profiles force the encoded response over 64 KiB.
    for i in range(250):
        _write_profile(state, "east", f"p{i:03d}" + "x" * 100)
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 200
    baseline_id = value["baseline_id"]

    shutil.rmtree(state.profiles_path / "east")
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    assert value["counts"]["missing"] == 250
    encoded = len(json.dumps(value).encode("utf-8"))
    assert encoded <= MAX_RESPONSE_BYTES
    if value["detail_truncated"]:
        assert value["changes"] == []
        assert value["counts"]["missing"] == 250  # truthful totals preserved
    else:
        assert len(value["changes"]) == 250


@pytest.mark.asyncio
async def test_response_size_cap_unit_fallback():
    """Direct unit check of the counts-only fallback on an oversized report."""
    from types import SimpleNamespace
    from datetime import datetime, timezone
    from nexus.management.inventory_review import _response_payload
    from nexus.management.inventory_report import ChangeEntry, ChangeReport

    baseline = SimpleNamespace(captured_at=datetime(2026, 12, 12,
                                                    tzinfo=timezone.utc))
    entries = tuple(
        ChangeEntry(f"east:profile{i:04d}" + "y" * 200, "missing", (), None, (), 0)
        for i in range(300)
    )
    report = ChangeReport(baseline_id="bid", changes=entries,
                          added=0, missing=300, unchanged=0)
    # New signature carries the explicit impact-unknown state.
    payload = _response_payload(baseline, report, {}, 0, False, False)
    assert payload["detail_truncated"] is True
    assert payload["changes"] == []
    assert payload["counts"]["missing"] == 300
    # The cap is measured against the ACTUAL encoded response: aiohttp's
    # default json.dumps separators + UTF-8, not a compact custom encoding.
    assert len(json.dumps(payload).encode("utf-8")) <= MAX_RESPONSE_BYTES


# ---------------------------------------------------------------------------
# Session lifecycle: capacity, revocation, restart, expiry, purge hooks
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_slot_capacity_refuses_and_never_evicts_live_owners():
    store = ReviewSessionStore()
    for i in range(MAX_REVIEW_SLOTS):
        store.ensure(f"token-{i}", owner=object())
    try:
        store.ensure("token-overflow", owner=object())
        raise AssertionError("capacity refusal expected")
    except ControlError as error:
        assert error.status == 409
        assert error.reason == REASON_SLOTS_FULL
    # Live slots are never evicted: all eight remain.
    assert store.capacity() == MAX_REVIEW_SLOTS
    # Re-ensuring an existing token replaces nothing and consumes no capacity.
    store.ensure("token-0", owner=object())
    assert store.capacity() == MAX_REVIEW_SLOTS


@pytest.mark.asyncio
async def test_logout_revokes_slot_and_relogin_has_no_baseline(tmp_path):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 200
    baseline_id = value["baseline_id"]

    # Logout revokes the review slot (ACR/provider hooks preserved).
    status, _ = await browser.request("POST", "/api/logout", {})
    assert status == 200
    # Re-login: password login is repeatable (no single-use verifier to
    # reissue, before); a fresh session digest still drops the review slot.
    status, value = await browser.request(
        "POST", "/api/login", {"password": PASSWORD})
    assert status == 200
    browser.session, browser.csrf = value["session"], value["csrf"]
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 409
    assert value["reason"] == "inventory_baseline_required"
    # Create-only now succeeds again (slot holds no baseline).
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 200
    assert value["baseline_id"] != baseline_id


@pytest.mark.asyncio
async def test_revoke_others_purges_other_slots(tmp_path):
    state = _state(tmp_path)
    browser = Browser(create_app(state))
    await browser.login()
    manager = _manager(browser)
    # Canonical store knows these digests (authority is digest-keyed): the
    # review slots inherit the canonical login expiry, never an own TTL.
    # The canonical store is the persisted admin session file; rows carry
    # {"expires", "csrf"} and the store validates a 43-char CSRF on reload.
    value = manager.admin.load()
    for name in ("token-a", "token-b"):
        value["sessions"][hashlib.sha256(name.encode()).hexdigest()] = {
            "expires": time.time() + 3600, "csrf": "c" * 43}
    manager.admin.save(value)
    for name in ("token-a", "token-b"):
        manager.inventory_review.ensure_slot(name, owner=object())
    assert manager.inventory_review.sessions.capacity() == 2
    manager.inventory_review.revoke_others("token-a")
    # token-b is revoked and purged; token-a survives with its live owner.
    assert manager.inventory_review.sessions.capacity() == 1
    assert manager.inventory_review.sessions.slot_of("token-b") is None
    assert manager.inventory_review.sessions.slot_of("token-a") is not None


@pytest.mark.asyncio
async def test_restart_no_baseline_409(tmp_path):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    baseline_id = value["baseline_id"]

    # A fresh app instance (restart): in-memory review slots are gone; the
    # password login capability persists in instance state (before, a reissued
    # bootstrap token stood in for a fresh capability), so 409 still applies.
    fresh = Browser(create_app(state))
    status, value = await fresh.request(
        "POST", "/api/login", {"password": PASSWORD})
    assert status == 200
    fresh.session, fresh.csrf = value["session"], value["csrf"]
    status, value = await fresh.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 409
    assert value["reason"] == "inventory_baseline_required"


@pytest.mark.asyncio
async def test_session_authority_failures_are_canonical_401_not_inventory_codes():
    """D1 remediation: the unjustified consumer codes are removed; orchestrator
    internal auth failures raise SessionAuthorityLost, which the handler maps
    to the canonical 401 (401 never substitutes 409 baseline state)."""
    import nexus.management.inventory_review as ir
    assert not hasattr(ir, "REASON_SESSION_EXPIRED")
    assert not hasattr(ir, "REASON_INVALID_SESSION")

    # Slot expiry is exactly the canonical login expiry — no separate TTL clock.
    live = time.time() + 3600
    orch = InventoryReviewOrchestrator(authority=lambda digest: live)
    session = orch.ensure_slot("secret-token", owner=object(), expires_at=live)
    assert session.expires_at == datetime.fromtimestamp(live, timezone.utc)

    # Revoked slot: canonical auth failure, never a reason-coded ControlError.
    orch.revoke("secret-token")
    with pytest.raises(ir.SessionAuthorityLost):
        orch.require_session("secret-token")

    # Already-expired login expiry at ensure time: refused, no slot created.
    orch2 = InventoryReviewOrchestrator()
    with pytest.raises(ir.SessionAuthorityLost):
        orch2.ensure_slot("expired-token", owner=object(),
                          expires_at=time.time() - 1)
    assert orch2.sessions.slot_of("expired-token") is None

    # Canonical authority says revoked/unknown mid-flight: same failure, and
    # the slot is lazily purged (external admin revoke/expiry, digest-only).
    expiries = {ir.ReviewSessionStore.digest_of("tok"): time.time() + 3600}
    orch3 = InventoryReviewOrchestrator(
        authority=lambda digest: expiries.get(digest))
    orch3.ensure_slot("tok", owner=object(), expires_at=time.time() + 3600)
    orch3.require_session("tok")  # live: resolves
    expiries.pop(ir.ReviewSessionStore.digest_of("tok"))  # external revoke
    with pytest.raises(ir.SessionAuthorityLost):
        orch3.require_session("tok")
    assert orch3.sessions.slot_of("tok") is None  # lazily purged


# ---------------------------------------------------------------------------
# D1: canonical login expiry is the only clock; mid-flight loss is canonical
# 401 with zero stored baseline (never a baseline-state 409)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_login_expiry_during_scan_stores_no_baseline(tmp_path, monkeypatch):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    manager = _manager(browser)

    real_scan = inventory_review_module.bounded_scan

    def expiring_scan(regions_dir):
        result = real_scan(regions_dir)
        # The canonical login expiry passes while the scan runs: expire the
        # persisted admin session row in place; the authority re-reads it.
        digest = hashlib.sha256(browser.session.encode()).hexdigest()
        value = manager.admin.load()
        value["sessions"][digest]["expires"] = time.time() - 1
        manager.admin.save(value)
        return result

    monkeypatch.setattr(inventory_review_module, "bounded_scan", expiring_scan)
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 401  # canonical 401, never 409 baseline state
    # Zero stored baseline: slot lazily purged, no baseline on any slot.
    assert manager.inventory_review.sessions.slot_of(browser.session) is None
    assert manager.inventory_review.sessions.capacity() == 0


@pytest.mark.asyncio
async def test_external_revoke_during_scan_lazy_purges_slot(tmp_path, monkeypatch):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    manager = _manager(browser)

    real_scan = inventory_review_module.bounded_scan

    def revoking_scan(regions_dir):
        result = real_scan(regions_dir)
        # External revoke (admin-side removal / session revocation): the
        # canonical store no longer knows this digest; raw token is never
        # retained.
        digest = hashlib.sha256(browser.session.encode()).hexdigest()
        value = manager.admin.load()
        value["sessions"].pop(digest, None)
        manager.admin.save(value)
        return result

    monkeypatch.setattr(inventory_review_module, "bounded_scan", revoking_scan)
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 401
    assert manager.inventory_review.sessions.slot_of(browser.session) is None


@pytest.mark.asyncio
async def test_login_expiry_during_changes_config_is_canonical_401(tmp_path, monkeypatch):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    manager = _manager(browser)
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 200
    baseline_id = value["baseline_id"]

    real_snapshot = manager.store.snapshot

    def expiring_snapshot():
        snapshot = real_snapshot()
        # Canonical login expiry passes during the config read: expire the
        # persisted admin session row in place.
        digest = hashlib.sha256(browser.session.encode()).hexdigest()
        value = manager.admin.load()
        value["sessions"][digest]["expires"] = time.time() - 1
        manager.admin.save(value)
        return snapshot

    monkeypatch.setattr(manager.store, "snapshot", expiring_snapshot)
    # Produce a real change so the config read (and the hook) actually runs.
    (state.profiles_path / "east" / "alpha.ovpn").unlink()
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 401  # canonical 401; no report delivered, baseline intact
    slot = manager.inventory_review.sessions.slot_of(browser.session)
    assert slot is None  # lazily purged on canonical loss


# ---------------------------------------------------------------------------
# D2: baseline identity recheck after expensive scan/config, before delivery
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_changes_concurrent_replace_is_fixed_conflict_no_diff(
        tmp_path, monkeypatch):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    manager = _manager(browser)
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 200
    baseline_id = value["baseline_id"]

    real_report = inventory_review_module.report_changes
    from nexus.management.inventory_report import InventoryBaseline

    def replacing_report(baseline, regions_dir):
        report = real_report(baseline, regions_dir)
        # Deterministic hook: a concurrent capture replaces the stored
        # baseline under the same slot while this report is in flight.
        slot = manager.inventory_review.sessions.slot_of(browser.session)
        fresh = InventoryBaseline(
            baseline_id="concurrent-replacement-baseline",
            captured_at=baseline.captured_at,
            policy=baseline.policy,
            regions_dir=baseline.regions_dir,
            rows=baseline.rows,
        )
        slot.session.baseline = fresh
        slot.session.baseline_id = fresh.baseline_id
        return report

    monkeypatch.setattr(inventory_review_module, "report_changes", replacing_report)
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 409
    assert value["reason"] == "inventory_baseline_conflict"
    assert value["current_baseline_id"] == "concurrent-replacement-baseline"
    # No diff delivered on conflict: only the fixed conflict fields.
    assert set(value) <= {"error", "reason", "current_baseline_id"}


# ---------------------------------------------------------------------------
# D3: saved-impact truthfulness — explicit unknown state, per-class counts,
# previous_status (§7 legacy rows; §6 consumer additions)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_saved_impact_legacy_row_forces_explicit_unknown(tmp_path):
    """§7: a legacy row (endpoint_ids None, incl. port-only listeners) may
    cover any endpoint — impact is explicitly unknown, never silently skipped
    into an empty exact result."""
    state = _state(tmp_path)
    document = {
        "host": "127.0.0.1", "dry_run": False,
        "port_map": {"19080": "east", "19081": "east"},
        "port_redistribution": {},
        "services": {"19080": {"service_id": "svc-east", "desired_revision": 1,
                               "endpoint_ids": ["east:alpha", "east:beta"]}},
    }
    state.config_path.write_text(json.dumps(document))
    _write_profile(state, "east", "alpha")
    _write_profile(state, "east", "beta")
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    baseline_id = value["baseline_id"]

    (state.profiles_path / "east" / "alpha.ovpn").unlink()
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    row = next(r for r in value["changes"] if r["endpoint_id"] == "east:alpha")
    # Legacy row present: explicit unknown, NOT the exact list and NOT [].
    assert row["affected_services"] == "unknown"
    assert value["counts"]["affected_services_total"] == 0
    assert value["impact_truncated"] is False


@pytest.mark.asyncio
async def test_saved_impact_exact_when_no_legacy_rows(tmp_path):
    """Without legacy rows the exact intersection is still emitted (the exact
    path is unchanged): explicit services only, truthful total."""
    state = _state(tmp_path)
    document = {
        "host": "127.0.0.1", "dry_run": False,
        "port_map": {"19080": "east"},
        "port_redistribution": {},
        "services": {"19080": {"service_id": "svc-east", "desired_revision": 1,
                               "endpoint_ids": ["east:alpha", "east:beta"]}},
    }
    state.config_path.write_text(json.dumps(document))
    _write_profile(state, "east", "alpha")
    _write_profile(state, "east", "beta")
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    baseline_id = value["baseline_id"]

    (state.profiles_path / "east" / "alpha.ovpn").unlink()
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    row = next(r for r in value["changes"] if r["endpoint_id"] == "east:alpha")
    assert row["affected_services"] == ["svc-east"]
    assert value["counts"]["affected_services_total"] == 1


@pytest.mark.asyncio
async def test_saved_impact_unavailable_config_is_unknown_not_empty_exact(
        tmp_path, monkeypatch):
    """Canonical config unavailable (store absent or snapshot raising):
    explicit unknown state — never an empty exact result."""
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    manager = _manager(browser)
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    baseline_id = value["baseline_id"]

    def raising_snapshot():
        raise OSError("config unreadable")

    monkeypatch.setattr(manager.store, "snapshot", raising_snapshot)
    (state.profiles_path / "east" / "alpha.ovpn").unlink()
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    row = value["changes"][0]
    assert row["affected_services"] == "unknown"
    assert value["counts"]["affected_services_total"] == 0


@pytest.mark.asyncio
async def test_counts_include_every_changed_class_and_previous_status(tmp_path):
    """§6 consumer additions: every changed classification carries a count,
    and every change row carries previous_status from the baseline row."""
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    baseline_id = value["baseline_id"]

    # changed_profile: same id, new content (baseline row status static_valid).
    _write_profile(state, "east", "alpha", content=PROFILE.replace("1194", "1195"))
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    row = value["changes"][0]
    assert row["classification"] == "changed_profile"
    assert row["previous_status"] == "static_valid"
    counts = value["counts"]
    assert counts["changed_profile"] == 1
    for klass in ("changed_status", "changed_dependencies", "changed_reasons"):
        assert counts[klass] == 0
    assert counts["added"] == 0 and counts["missing"] == 0

    # added/missing rows: previous_status None for added (no baseline row).
    _write_profile(state, "east", "beta")
    (state.profiles_path / "east" / "alpha.ovpn").unlink()
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    by_id = {r["endpoint_id"]: r for r in value["changes"]}
    assert by_id["east:beta"]["previous_status"] is None  # added: no baseline row
    assert by_id["east:alpha"]["previous_status"] == "static_valid"  # missing
    assert value["counts"]["missing"] == 1 and value["counts"]["added"] == 1
    assert value["counts"]["changed_profile"] == 0  # no longer changed


# ---------------------------------------------------------------------------
# Old GET /api/inventory byte-shape unchanged
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_old_inventory_get_shape_unchanged(tmp_path):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    status, value = await browser.request("GET", "/api/inventory")
    assert status == 200
    assert set(value) == {"endpoints", "live_verification"}
    assert value["live_verification"] == "not_run"
    assert len(value["endpoints"]) == 1
    row = value["endpoints"][0]
    assert set(row) == {
        "endpoint_id", "region", "status", "connectivity",
        "credential_requirement", "account_state", "reasons", "checked_at",
    }


@pytest.mark.asyncio
async def test_logout_preserves_acr_provider_semantics(tmp_path):
    state = _state(tmp_path)
    browser = Browser(create_app(state))
    await browser.login()
    manager = inspect.getclosurevars(browser.app.middlewares[0]).nonlocals["manager"]
    # Logout still cancels provider setup and account reviews (existing hooks).
    status, value = await browser.request("POST", "/api/logout", {})
    assert status == 200
    assert value == {"authenticated": False}
    # Session is gone: protected request is 401.
    status, _ = await browser.request("GET", "/api/inventory")
    assert status == 401


# ---------------------------------------------------------------------------
# Independent-review regressions C1/C2 (2026-12-12). C1: the handler's FINAL
# authority after capture yields 401 on CSRF rotation / transport close but
# must withdraw the just-published baseline (exact token+publication identity
# only; newer replacements preserved; original exception semantics kept).
# C2: changes() must bind the ORIGINAL slot+session+baseline identity across
# work and rechecks — an actual canonical sequence, not a stale object
# compared to itself. Purge/re-ensure/replacement under a canonically LIVE
# session is a fixed 409 conflict; 401 only on authority loss.
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_c1_csrf_rotation_at_final_authority_withdraws_publication(
        tmp_path, monkeypatch):
    """C1 red case: CSRF rotated mid-scan (canonical expiry stays live, so
    orchestrator rechecks pass) — the handler's final authority() fails on
    CSRF mismatch -> canonical 401 AND no stored baseline."""
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    manager = _manager(browser)

    real_scan = inventory_review_module.bounded_scan

    def csrf_rotating_scan(regions_dir):
        result = real_scan(regions_dir)
        digest = hashlib.sha256(browser.session.encode()).hexdigest()
        # CSRF rotated mid-flight in the persisted canonical store; canonical
        # expiry untouched (still live). The store requires a 43-char CSRF.
        value = manager.admin.load()
        value["sessions"][digest]["csrf"] = "r" * 43
        manager.admin.save(value)
        return result

    monkeypatch.setattr(inventory_review_module, "bounded_scan", csrf_rotating_scan)
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 401, f"expected canonical 401, got {status} {value}"
    slot = manager.inventory_review.sessions.slot_of(browser.session)
    assert slot is None or slot.session.baseline is None, (
        "C1 GAP: baseline stored in slot despite final-authority 401 "
        f"(baseline_id={getattr(slot.session, 'baseline_id', None) if slot else None})")


@pytest.mark.asyncio
async def test_c1_transport_loss_at_final_authority_withdraws_publication(
        tmp_path, monkeypatch):
    """C1 red case: transport observed closing at the final authority ->
    canonical 401 AND no stored baseline."""
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    manager = _manager(browser)

    real_scan = inventory_review_module.bounded_scan
    closing = {"flag": False}

    def transport_closing_scan(regions_dir):
        result = real_scan(regions_dir)
        closing["flag"] = True  # transport observed closing mid-flight
        return result

    monkeypatch.setattr(inventory_review_module, "bounded_scan", transport_closing_scan)
    # Route through a custom dispatch whose transport reflects the closing
    # flag; the SAME app instance carries the canonical session.
    app = browser.app
    payload = Mock(readany=AsyncMock(side_effect=[
        json.dumps({"expected_baseline_id": None}).encode(), b""]))
    incoming = make_mocked_request(
        "POST", "/api/inventory/baseline", app=app, payload=payload,
        headers={"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
                 "Content-Type": "application/json",
                 "X-Nexus-Session": browser.session,
                 "X-Nexus-CSRF": browser.csrf},
        transport=Mock(is_closing=Mock(side_effect=lambda: closing["flag"]),
                       get_extra_info=Mock(return_value=None)),
    )
    response = await app._handle(incoming)
    assert response.status == 401, f"expected canonical 401, got {response.status}"
    slot = manager.inventory_review.sessions.slot_of(browser.session)
    assert slot is None or slot.session.baseline is None, (
        "C1 GAP: baseline stored in slot despite final-authority transport-loss 401")


@pytest.mark.asyncio
async def test_c1_final_authority_failure_preserves_newer_replacement(
        tmp_path, monkeypatch):
    """C1 constraint: withdrawal uses exact token+publication identity only.
    A NEWER replacement published meanwhile is preserved — never rolled back.
    (Green before AND after the fix: it locks the no-over-rollback invariant.)"""
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    manager = _manager(browser)

    real_scan = inventory_review_module.bounded_scan

    def csrf_rotating_scan(regions_dir):
        result = real_scan(regions_dir)
        digest = hashlib.sha256(browser.session.encode()).hexdigest()
        # CSRF rotated mid-flight in the persisted canonical store; the store
        # requires a 43-char CSRF.
        value = manager.admin.load()
        value["sessions"][digest]["csrf"] = "r" * 43
        manager.admin.save(value)
        return result

    monkeypatch.setattr(inventory_review_module, "bounded_scan", csrf_rotating_scan)

    # Seam: once the first publication lands, a concurrent replacement puts
    # a NEWER baseline in the slot before the handler's final authority() runs.
    from nexus.management.inventory_report import InventoryBaseline
    real_session = manager.session
    replaced = {"done": False}

    def session_with_newer_replacement(request):
        fresh = real_session(request)
        slot = manager.inventory_review.sessions.slot_of(browser.session)
        if (fresh is not None and not replaced["done"]
                and slot is not None and slot.session.baseline_id is not None):
            replaced["done"] = True
            older = slot.session.baseline
            newer = InventoryBaseline(
                baseline_id="newer-replacement-baseline",
                captured_at=older.captured_at,
                policy=older.policy,
                regions_dir=older.regions_dir,
                rows=older.rows,
            )
            slot.session.baseline = newer
            slot.session.baseline_id = newer.baseline_id
        return fresh

    monkeypatch.setattr(manager, "session", session_with_newer_replacement)
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 401, f"expected canonical 401, got {status} {value}"
    slot = manager.inventory_review.sessions.slot_of(browser.session)
    assert slot is not None
    assert slot.session.baseline_id == "newer-replacement-baseline"  # preserved


@pytest.mark.asyncio
async def test_c2_slot_supersession_mid_flight_is_fixed_conflict(
        tmp_path, monkeypatch):
    """C2 red case: slot purged (revoked) and re-ensured with the SAME live
    canonical session mid-flight -> the recheck must see the superseding
    session (actual canonical sequence) -> fixed 409 conflict, never a stale
    diff. 401 is reserved for actual authority loss."""
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    manager = _manager(browser)
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 200
    baseline_id = value["baseline_id"]

    real_report = inventory_review_module.report_changes
    from nexus.management.inventory_report import InventoryBaseline

    def superseding_report(baseline, regions_dir):
        report = real_report(baseline, regions_dir)
        digest = hashlib.sha256(browser.session.encode()).hexdigest()
        expires = manager.admin.load()["sessions"][digest]["expires"]
        # Slot purged (revoked) and re-ensured with the SAME live canonical
        # session; the new slot carries a DIFFERENT baseline identity.
        manager.inventory_review.revoke(browser.session)
        manager.inventory_review.ensure_slot(
            browser.session, owner=object(), expires_at=expires)
        slot = manager.inventory_review.sessions.slot_of(browser.session)
        slot.session.baseline_id = "superseding-baseline-id"
        slot.session.baseline = InventoryBaseline(
            baseline_id="superseding-baseline-id",
            captured_at=baseline.captured_at,
            policy=baseline.policy,
            regions_dir=baseline.regions_dir,
            rows=baseline.rows,
        )
        return report

    monkeypatch.setattr(inventory_review_module, "report_changes", superseding_report)
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 409, (
        f"C2 GAP: stale diff delivered (200) though canonical slot was "
        f"superseded; got {status} {value}")
    assert value["reason"] == "inventory_baseline_conflict"
    assert value["current_baseline_id"] == "superseding-baseline-id"
    # No diff delivered on conflict: only the fixed conflict fields.
    assert set(value) <= {"error", "reason", "current_baseline_id"}


@pytest.mark.asyncio
async def test_c2_purge_without_reensure_is_canonical_401(tmp_path, monkeypatch):
    """C2 constraint: a purge WITHOUT re-ensure is actual authority loss ->
    canonical 401, never 409 (401 reserved for auth loss; 409 for live-session
    identity conflicts)."""
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login()
    manager = _manager(browser)
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 200
    baseline_id = value["baseline_id"]

    real_report = inventory_review_module.report_changes

    def purging_report(baseline, regions_dir):
        report = real_report(baseline, regions_dir)
        manager.inventory_review.revoke(browser.session)  # purged, no re-ensure
        return report

    monkeypatch.setattr(inventory_review_module, "report_changes", purging_report)
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 401, f"expected canonical 401, got {status} {value}"
    assert manager.inventory_review.sessions.slot_of(browser.session) is None
