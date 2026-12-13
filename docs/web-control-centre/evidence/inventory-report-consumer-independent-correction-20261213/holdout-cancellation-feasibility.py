"""Feasibility check: cancellation at the final publication boundary (2026-12-13).

New code under check: authority() raises asyncio.CancelledError via
caller.cancelling() (server.py:848-849, 911-912) at the final authority
check after capture published. Observation only; oracle recorded, no fix.
Repo tests untouched; temp dir only.
"""
import asyncio
import hashlib
import json
from unittest.mock import AsyncMock, Mock

import pytest
from aiohttp.test_utils import make_mocked_request

from nexus.management import inventory_review as inventory_review_module
from nexus.management.bootstrap import prepare_state
from nexus.management.server import create_app

PROFILE = (
    "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
    "<ca>\nSYNTHETIC CA\n</ca>\n"
)


class Browser:
    def __init__(self, app):
        app.freeze()
        self.app = app
        self.session = self.csrf = ""

    async def request(self, method, path, body=None, *, session=None, csrf=None):
        payload = Mock()
        payload.readany = AsyncMock(side_effect=[json.dumps(body).encode(), b""])
        hdrs = {"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
                "Content-Type": "application/json",
                "X-Nexus-Session": session if session is not None else self.session,
                "X-Nexus-CSRF": csrf if csrf is not None else self.csrf}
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


def _manager(browser):
    import inspect
    return inspect.getclosurevars(browser.app.middlewares[0]).nonlocals["manager"]


@pytest.mark.asyncio
async def test_holdout_cancellation_at_final_publication_boundary(tmp_path, monkeypatch):
    state = _state(tmp_path)
    folder = state.profiles_path / "east"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "alpha.ovpn").write_text(PROFILE, encoding="utf-8")
    browser = Browser(create_app(state))
    await browser.login(state)
    manager = _manager(browser)

    real_scan = inventory_review_module.bounded_scan

    def cancelling_scan(regions_dir):
        result = real_scan(regions_dir)
        # Request cancellation observed during scan I/O; deterministic
        # because capture/lock contain no suspending await points.
        asyncio.current_task().cancel()
        return result

    monkeypatch.setattr(inventory_review_module, "bounded_scan", cancelling_scan)
    # Dispatch in a CHILD task: cancelling the runner task directly would
    # surface CancelledError at the pytest-asyncio loop runner (authoring
    # artifact), not inside the test frame. Same handler code executes.
    dispatch = asyncio.create_task(browser.request(
        "POST", "/api/inventory/baseline", {"expected_baseline_id": None}))
    with pytest.raises(asyncio.CancelledError):
        await dispatch

    slot = manager.inventory_review.sessions.slot_of(browser.session)
    stored = slot is not None and slot.session.baseline is not None
    # Recorded observation (coordinator judgment, not an oracle failure):
    # CancelledError skips the HTTPUnauthorized-only withdrawal block
    # (server.py:867-877), so the just-published baseline REMAINS stored
    # after a cancelled request with no delivered response. CAS recovery:
    # a retried create collides 409 revealing the current opaque id.
    print(f"OBSERVATION cancellation_at_final_boundary: baseline_stored={stored}")
    assert slot is not None  # slot survives for the observation record