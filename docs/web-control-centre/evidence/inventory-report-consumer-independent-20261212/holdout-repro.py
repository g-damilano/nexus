"""Independent held-out critical cases — inventory consumer D1–D4 (2026-12-12).

Temp dir only; repo source and existing tests untouched. Runtime monkeypatch
seams follow the producer's own accepted pattern (bounded_scan / report_changes
hooks). Each test ties to a specific integrator question or defect seam.
Failures are recorded as findings, never fixed here.
"""
import hashlib
import json
import time
from unittest.mock import AsyncMock, Mock

import pytest
from aiohttp.test_utils import make_mocked_request

from nexus.management import inventory_review as inventory_review_module
from nexus.management.bootstrap import prepare_state
from nexus.management.inventory_review import (
    InventoryReviewOrchestrator, ReviewSessionStore,
)
from nexus.management.inventory_report import InventoryBaseline
from nexus.management.server import create_app

PROFILE = (
    "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
    "<ca>\nSYNTHETIC CA\n</ca>\n"
)


class Browser:
    """In-process authenticated dispatch; never binds a listening socket."""

    def __init__(self, app):
        app.freeze()
        self.app = app
        self.session = self.csrf = ""

    async def request(self, method, path, body=None, *, session=None, csrf=None,
                      headers=None, raw_body=None):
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
        incoming = make_mocked_request(
            method, path, app=self.app, payload=payload, headers=hdrs,
            transport=Mock(is_closing=Mock(return_value=False),
                           get_extra_info=Mock(return_value=None)),
        )
        response = await self.app._handle(incoming)
        try:
            value = json.loads(response.text)
        except ValueError:
            value = {"error": "non_json"}
        return response.status, value

    async def login(self, state):
        status, value = await self.request(
            "POST", "/api/login", {"token": state.token_path.read_text().strip()})
        assert status == 200
        self.session, self.csrf = value["session"], value["csrf"]


def _state(tmp_path):
    state = prepare_state(tmp_path / "state")
    state.config_path.write_text(json.dumps({
        "host": "127.0.0.1", "dry_run": False,
        "port_map": {"19080": "east"}, "port_redistribution": {},
        "services": {},
    }))
    return state


def _write_profile(state, region, name, content=PROFILE):
    folder = state.profiles_path / region
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.ovpn").write_text(content, encoding="utf-8")


def _manager(browser):
    import inspect
    return inspect.getclosurevars(browser.app.middlewares[0]).nonlocals["manager"]


# ---------------------------------------------------------------------------
# Integrator Q1 (D1): final handler authority() runs AFTER capture published.
# CSRF rotation / transport loss at that boundary must still leave NO stored
# baseline. Seam: rotate CSRF during the scan (canonical expiry stays live, so
# the orchestrator's digest-keyed recheck passes; the handler's authority()
# re-reads manager.session and compares CSRF).
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_holdout_csrf_rotation_at_final_authority_stores_no_baseline(
        tmp_path, monkeypatch):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login(state)
    manager = _manager(browser)

    real_scan = inventory_review_module.bounded_scan

    def csrf_rotating_scan(regions_dir):
        result = real_scan(regions_dir)
        digest = hashlib.sha256(browser.session.encode()).hexdigest()
        expires, _csrf = manager.sessions[digest]
        # CSRF rotated mid-flight; canonical expiry untouched (still live).
        manager.sessions[digest] = (expires, "rotated-csrf-value")
        return result

    monkeypatch.setattr(inventory_review_module, "bounded_scan", csrf_rotating_scan)
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    # Final authority must fail (CSRF mismatch at server.py:853) -> 401.
    assert status == 401, f"expected canonical 401, got {status} {value}"
    # D1: a final-authority failure must NOT leave a stored baseline.
    slot = manager.inventory_review.sessions.slot_of(browser.session)
    assert slot is None or slot.session.baseline is None, (
        "D1 GAP: baseline stored in slot despite final-authority 401 "
        f"(baseline_id={getattr(slot.session, 'baseline_id', None) if slot else None})")


@pytest.mark.asyncio
async def test_holdout_transport_loss_at_final_authority_stores_no_baseline(
        tmp_path, monkeypatch):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login(state)
    manager = _manager(browser)

    real_scan = inventory_review_module.bounded_scan
    closing = {"flag": False}

    def transport_closing_scan(regions_dir):
        result = real_scan(regions_dir)
        closing["flag"] = True  # transport observed closing mid-flight
        return result

    monkeypatch.setattr(inventory_review_module, "bounded_scan", transport_closing_scan)
    # Route through a custom dispatch whose transport reflects the closing flag;
    # the SAME app instance carries the canonical session.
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
        "D1 GAP: baseline stored in slot despite final-authority transport-loss 401")


# ---------------------------------------------------------------------------
# Integrator Q2 (D2): changes() holds the ORIGINAL session object; require_session
# could resolve a superseding slot. Supersession seam (canonical live throughout):
# revoke_others-equivalent purge + re-ensure same token -> new ReviewSession.
# Oracle: same-baseline-identity recheck must see the superseding slot's state.
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_holdout_slot_supersession_mid_flight_detected(
        tmp_path, monkeypatch):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login(state)
    manager = _manager(browser)
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 200
    baseline_id = value["baseline_id"]

    real_report = inventory_review_module.report_changes

    def superseding_report(baseline, regions_dir):
        report = real_report(baseline, regions_dir)
        digest = hashlib.sha256(browser.session.encode()).hexdigest()
        expires, _csrf = manager.sessions[digest]
        # Slot purged (revoked) and re-ensured with the SAME live canonical
        # session; the new slot carries a DIFFERENT baseline id.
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
    # D2: the superseding slot holds a different baseline identity -> fixed
    # conflict, never a stale diff.
    assert status == 409, (
        f"D2 GAP: stale diff delivered (200) though canonical slot was superseded; "
        f"got {status} {value}")
    assert value["reason"] == "inventory_baseline_conflict"
    assert value["current_baseline_id"] == "superseding-baseline-id"


# ---------------------------------------------------------------------------
# Integrator Q3: withdraw_if_exact rolls back ONLY the captured publication;
# a newer publication is preserved.
# ---------------------------------------------------------------------------

def test_holdout_withdraw_rolls_back_only_exact_publication():
    store = ReviewSessionStore()
    session = store.ensure("tok", owner=object())
    slot = store.slot_of("tok")

    # No publication recorded: withdraw is a no-op.
    base = InventoryBaseline(baseline_id="old", captured_at=None,
                             policy=None, regions_dir=None, rows=())
    session.baseline, session.baseline_id = base, "old"
    store_slot = store.slot_of("tok")
    store_slot.published = None
    # Simulate capture publication of "new" over "old".
    store_slot.published = ("new", base, "old")
    session.baseline, session.baseline_id = None, "new"
    # A newer publication lands before rollback: withdraw("new") must NOT roll.
    newer = InventoryBaseline(baseline_id="newer", captured_at=None,
                              policy=None, regions_dir=None, rows=())
    session.baseline, session.baseline_id = newer, "newer"
    orchestrator = InventoryReviewOrchestrator(sessions=store)
    orchestrator.withdraw_if_exact("tok", "new")
    assert session.baseline_id == "newer"  # newer preserved
    # Exact-match rollback: recorded publication "new" while slot holds "new".
    store_slot.published = ("new", base, "old")
    session.baseline, session.baseline_id = None, "new"
    orchestrator.withdraw_if_exact("tok", "new")
    assert session.baseline_id == "old"  # rolled back to previous
    assert session.baseline is base


# ---------------------------------------------------------------------------
# Integrator Q4: mixed explicit/legacy impact — per-entry unknown must not
# fabricate an empty-exact result; known explicit lower bound is subsumed.
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_holdout_mixed_legacy_explicit_impact_per_entry_unknown(
        tmp_path):
    state = _state(tmp_path)
    state.config_path.write_text(json.dumps({
        "host": "127.0.0.1", "dry_run": False,
        "port_map": {"19080": "east", "19081": "east"},
        "port_redistribution": {},
        "services": {"19080": {"service_id": "svc-east", "desired_revision": 1,
                               "endpoint_ids": ["east:alpha"]}},
    }))
    _write_profile(state, "east", "alpha")
    _write_profile(state, "east", "beta")
    browser = Browser(create_app(state))
    await browser.login(state)
    status, value = await browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None})
    assert status == 200
    baseline_id = value["baseline_id"]

    (state.profiles_path / "east" / "beta.ovpn").unlink()
    status, value = await browser.request(
        "POST", "/api/inventory/changes", {"baseline_id": baseline_id})
    assert status == 200
    row = next(r for r in value["changes"] if r["endpoint_id"] == "east:beta")
    # Legacy row present: per-entry explicit unknown (never empty-exact []).
    assert row["affected_services"] == "unknown"
    assert value["impact_truncated"] is False
    # Truthfulness note (recorded, not a fix): the known explicit pair
    # (svc-east -> east:alpha) is a LOWER BOUND subsumed by unknown; total=0
    # must not be read as "no saved service references anything".
    assert value["counts"]["affected_services_total"] == 0


# ---------------------------------------------------------------------------
# Digest-only live callback: external admin revoke seen without raw tokens.
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_holdout_authority_callback_digest_only_external_revoke(tmp_path):
    state = _state(tmp_path)
    _write_profile(state, "east", "alpha")
    browser = Browser(create_app(state))
    await browser.login(state)
    manager = _manager(browser)
    digest = hashlib.sha256(browser.session.encode()).hexdigest()
    # Canonical callback reads the digest-keyed store: live now.
    assert manager.session_expiry_by_digest(digest) is not None
    # External revoke (digest removed from canonical store): callback None.
    manager.sessions.pop(digest, None)
    assert manager.session_expiry_by_digest(digest) is None
    # Orchestrator recheck fails closed -> SessionAuthorityLost (never a
    # consumer reason code); slot lazily purged.
    with pytest.raises(inventory_review_module.SessionAuthorityLost):
        manager.inventory_review.require_session(browser.session)
    assert manager.inventory_review.sessions.slot_of(browser.session) is None