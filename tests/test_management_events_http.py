"""Real aiohttp parsing/dispatch and management results, no listening sockets."""
import asyncio
from dataclasses import replace
import json
import shutil
from unittest.mock import AsyncMock, patch

import pytest

from nexus.management.bootstrap import prepare_state
from nexus.management.events import ManagementEvents
from nexus.management.server import SESSION_HEADER, Management
from nexus.management.service_control import ControlError, ManagedServiceControl
from tests.test_management_service_control_http import Requests, BASE
from tests.test_managed_service_control import rig  # noqa: F401


def setup(tmp_path, factory=None):
    state = prepare_state(tmp_path)
    ring = ManagementEvents()
    with patch("nexus.management.server.ManagementEvents", return_value=ring):
        browser = Requests(state, factory)
    return state, browser, ring


async def history(browser, *, headers=None, export=False):
    response = await browser.request("GET", "/api/events/export" if export else "/api/events", headers=headers)
    assert response.status == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    return response, json.loads(response.text)


@pytest.mark.parametrize("path", ["/api/events", "/api/events/export"])
@pytest.mark.parametrize("headers,status", [
    ({SESSION_HEADER: ""}, 401), ({SESSION_HEADER: "false-secret-token"}, 401),
    ({"Origin": "https://evil.invalid"}, 403),
    ({"Origin": "null"}, 403), ({"Host": "localhost:8765"}, 403),
    ({"Sec-Fetch-Site": "cross-site"}, 403), ({"Forwarded": "secret"}, 403),
])
def test_protected_GET_no_auth_or_origin_exception_and_no_events(tmp_path, path, headers, status):
    state, browser, ring = setup(tmp_path)
    async def scenario():
        await browser.login()
        response = await browser.request("GET", path, headers=headers)
        assert response.status == status and ring.sequence == 0
        assert "false-secret-token" not in response.text
        assert "secret" not in response.text
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()
        assert response.headers["Cache-Control"] == "no-store"
    asyncio.run(scenario())


def test_no_query_credentials_no_mutation_CSRF_regression_no_poll_feedback(tmp_path):
    state, browser, ring = setup(tmp_path)
    async def scenario():
        await browser.login()
        assert (await browser.request("GET", "/api/events?token=secret-canary")).status == 400
        for route in ("/api/services", "/api/service-control/plan", "/api/service-control/action"):
            response = await browser.request("POST", route, BASE, headers={"X-Nexus-CSRF": "false-secret"})
            assert response.status == 403 and ring.sequence == 0
        for _ in range(5):
            _, page = await history(browser)
            response, export = await history(browser, export=True)
            assert page == export and page["events"] == []
            assert response.headers["Content-Disposition"] == 'attachment; filename="nexus-management-events.json"'
            assert response.content_type == "application/json"
        assert ring.sequence == 0
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()
    asyncio.run(scenario())


@pytest.mark.parametrize("headers", [
    {"X-Nexus-Events-Limit": "129"}, {"X-Nexus-Events-Limit": "true"},
    {"X-Nexus-Events-Cursor": "secret-canary"}, {"X-Nexus-Events-Path": "/secret/file"},
    {"X-Nexus-Events-Service": "unknown-secret-alias"}, {"X-Nexus-Events-Service": "../secret"},
    {"X-Nexus-Events-Severity": "trace"}, {"X-Nexus-Events-Since": "secret"},
    {"X-Nexus-Events-Until": "x" * 81},
])
def test_actual_GET_filters_fail400_safely_without_echo(tmp_path, headers):
    state, browser, ring = setup(tmp_path)
    async def scenario():
        await browser.login()
        for export in (False, True):
            response = await browser.request("GET", "/api/events/export" if export else "/api/events", headers=headers)
            assert response.status == 400 and response.text == "Invalid management event filters."
        assert ring.sequence == 0
    asyncio.run(scenario())


def test_real_create_edit_rejected_conflict_profile_and_secret_canaries(tmp_path):
    state, browser, ring = setup(tmp_path)
    folder = state.profiles_path / "eu"
    folder.mkdir()
    canary = "BODY_CANARY_PRIVATE"
    (folder / "private-filename.ovpn").write_text(
        "client\ndev tun\nproto udp\nremote secret-host.invalid 1194\n<ca>\nPROFILE_CANARY_PRIVATE\n</ca>\n")
    async def scenario():
        await browser.login()
        csrf, session = browser.csrf, browser.session
        revision = json.loads((await browser.request("GET", "/api/configuration")).text)["revision"]
        body = {"expected_revision": revision, "service_id": "service-a", "port": 19080,
                "endpoint_ids": ["eu:private-filename"], "region": "*"}
        response = await browser.request("POST", "/api/services", body)
        assert response.status == 200
        body.update(expected_revision=json.loads(response.text)["revision"], port=19081)
        response = await browser.request("PUT", "/api/services", body)
        assert response.status == 200
        assert (await browser.request("PUT", "/api/services", body)).status == 409
        assert (await browser.request("POST", "/api/services",
            {**body, "service_id": canary, "password": canary, "username": canary})).status == 400
        # Successful import/account boundaries are deliberately not instrumented.
        await browser.request("PUT", "/api/accounts", {"password": canary, "username": canary})
        await browser.request("POST", "/api/profiles", {"filename": canary, "content_base64": canary})
        response, page = await history(browser, export=True)
        assert [row["outcome"] for row in page["events"]] == ["saved", "saved", "rejected", "rejected"]
        assert [row["service_id"] for row in page["events"]] == ["service-a", "service-a", "service-a", None]
        assert all(row["runtime_applied"] is False for row in page["events"])
        for secret in (canary, "PROFILE_CANARY_PRIVATE", "private-filename",
                       "secret-host", csrf, session, revision):
            assert secret not in response.text
        filtered, subset = await history(browser, headers={"X-Nexus-Events-Service": "service-a",
            "X-Nexus-Events-Severity": "warning", "X-Nexus-Events-Limit": "1"})
        assert len(subset["events"]) == 1 and subset["events"][0]["http_status"] == 409
        assert ring.sequence == 4
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()
    asyncio.run(scenario())


@pytest.mark.parametrize("exception", [
    RuntimeError("ERROR_CANARY_PRIVATE /host/private key=ciphertext"),
    ValueError("ERROR_CANARY_PRIVATE"),
])
def test_exception_body_never_becomes_event_message(tmp_path, exception):
    state, browser, ring = setup(tmp_path)
    browser.control.act.side_effect = exception
    async def scenario():
        await browser.login()
        response = await browser.request("POST", "/api/service-control/action",
            {**BASE, "service_id": "unknown-secret-alias"})
        assert response.status in {400, 500}
        response, page = await history(browser, export=True)
        assert len(page["events"]) == 1 and page["events"][0]["service_id"] is None
        assert "ERROR_CANARY_PRIVATE" not in response.text
        assert "unknown-secret-alias" not in response.text
        assert "ciphertext" not in response.text
        browser.control.act.assert_awaited_once()
    asyncio.run(scenario())


def test_delivery_failure_preserves_exact_result_no_operation_retry(tmp_path, monkeypatch):
    state, browser, ring = setup(tmp_path)
    async def scenario():
        await browser.login()
        monkeypatch.setattr(ring, "append", lambda *a, **kw: (_ for _ in ()).throw(OSError("SECRET")))
        response = await browser.request("POST", "/api/service-control/action", BASE)
        assert response.status == 200 and json.loads(response.text) == {"stub_action": True}
        browser.control.act.assert_awaited_once_with(**BASE)
        _, page = await history(browser)
        assert page["delivery_failures"] == 1 and page["events"] == []
        assert ring.sequence == 0
    asyncio.run(scenario())


def test_record_wrapper_failure_also_cannot_change_operation_response(tmp_path, monkeypatch):
    state, browser, ring = setup(tmp_path)
    async def scenario():
        await browser.login()
        monkeypatch.setattr(ring, "record", lambda *a, **kw: (_ for _ in ()).throw(OSError("PRIVATE")))
        response = await browser.request("POST", "/api/service-control/action", BASE)
        assert response.status == 200 and json.loads(response.text) == {"stub_action": True}
        browser.control.act.assert_awaited_once_with(**BASE)
        _, page = await history(browser)
        assert page["delivery_failures"] == 1 and page["events"] == []
    asyncio.run(scenario())


def test_cancellation_is_uncertain_no_invented_HTTP_result_or_retry(tmp_path):
    state, browser, ring = setup(tmp_path)
    browser.control.act.side_effect = asyncio.CancelledError
    async def scenario():
        await browser.login()
        with pytest.raises(asyncio.CancelledError):
            await browser.request("POST", "/api/service-control/action", BASE)
        _, page = await history(browser)
        assert len(page["events"]) == 1
        assert page["events"][0]["outcome"] == "uncertain"
        assert page["events"][0]["http_status"] is None
        assert page["events"][0]["runtime_applied"] is False
        browser.control.act.assert_awaited_once()
    asyncio.run(scenario())


def test_duplicate_filter_headers_and_authenticated_empty_origin_still_rejected(tmp_path):
    state, browser, ring = setup(tmp_path)
    async def scenario():
        await browser.login()
        duplicate = await browser.request("GET", "/api/events",
            headers={"X-Nexus-Events-Limit": "1", "x-nexus-events-limit": "2"})
        assert duplicate.status == 400
        assert (await browser.request("GET", "/api/events", headers={"Origin": ""})).status == 403
        assert ring.sequence == 0
    asyncio.run(scenario())


@pytest.mark.parametrize("source", ["error_details", "raw_duplicate", "oversize_body", "malicious_id",
                                  "secret_alias", "body_fields"])
def test_all_untrusted_canary_sources_excluded_from_export(tmp_path, source):
    state, browser, ring = setup(tmp_path)
    canary = "private-secret-alias"
    async def scenario():
        await browser.login()
        body = {**BASE, "service_id": canary}
        raw = None
        if source == "error_details":
            browser.control.act.side_effect = ControlError(503, canary,
                error_body={"filename": canary, "password": canary, "ciphertext": canary})
        elif source == "raw_duplicate":
            raw = ('{"service_id":"' + canary + '","service_id":"' + canary + '"}').encode()
        elif source == "oversize_body":
            raw = (canary * 2000).encode()
        elif source == "malicious_id":
            body["service_id"] = "../" + canary + "/https://private.invalid"
        elif source == "body_fields":
            body.update(profile=canary, token=canary, csrf=canary, session=canary, key=canary,
                        username=canary, password=canary, ciphertext=canary, url=canary, error=canary)
        # Accepted unknown service under stub control still cannot become canonical.
        await browser.request("POST", "/api/service-control/action", body, raw=raw)
        response, page = await history(browser, export=True)
        assert len(page["events"]) == 1 and page["events"][0]["service_id"] is None
        assert canary not in response.text
        assert browser.csrf not in response.text and browser.session not in response.text
        assert len(response.body) < 4096
    asyncio.run(scenario())


def test_HTTP_generation_restart_expiry_and_filter_page_cursor_metadata(tmp_path):
    state, browser, ring = setup(tmp_path)
    async def scenario():
        await browser.login()
        for _ in range(3):
            await browser.request("POST", "/api/service-control/plan", BASE)
        first_response, first = await history(browser, headers={"X-Nexus-Events-Limit": "1"})
        stamp = first["events"][0]["timestamp"]
        assert first["has_more"] is True
        _, page = await history(browser, headers={"X-Nexus-Events-Cursor": first["cursor"],
            "X-Nexus-Events-Since": stamp, "X-Nexus-Events-Severity": "warning"})
        assert [r["sequence"] for r in page["events"]] == [2, 3]
        # Password-era sessions persist in instance state, so the same cookie
        # is still accepted across a generation change. Before, bootstrap-token
        # logins held in-memory sessions and a restart refused the old cookie.
        next_state, restarted, new_ring = setup(tmp_path)
        restarted.session = browser.session
        assert (await restarted.request("GET", "/api/events")).status == 200
        await restarted.login()
        _, fresh = await history(restarted, headers={"X-Nexus-Events-Cursor": page["cursor"]})
        assert fresh["gap"] == "generation_changed" and fresh["events"] == []
        assert new_ring.sequence == 0
        with patch("nexus.management.server.time.time", return_value=10**12):
            assert (await restarted.request("GET", "/api/events")).status == 401
    asyncio.run(scenario())


def test_bounded_export_eviction_filters_and_GET_do_not_touch_state_or_control(tmp_path):
    state, browser, ring = setup(tmp_path)
    async def scenario():
        await browser.login()
        # Populate capacity at its trusted append seam; actual operation production
        # is tested separately above, not fabricated by a production poll route.
        ticks = iter(range(1796299200, 1796299714))
        ring.clock = lambda: next(ticks)
        for _ in range(514):
            ring.append("plan", "blocked", 200)
        before = {p.relative_to(state.directory): p.read_bytes()
                  for p in state.directory.rglob("*") if p.is_file()}
        response, page = await history(browser, export=True, headers={"X-Nexus-Events-Limit": "128"})
        assert len(page["events"]) == 128 and page["gap"] == "evicted"
        assert page["oldest_sequence"] == 3 and page["evicted"] == 2 and page["has_more"]
        assert len(response.body) < 100_000
        _, next_page = await history(browser, headers={"X-Nexus-Events-Limit": "128",
            "X-Nexus-Events-Cursor": page["cursor"],
            "X-Nexus-Events-Since": page["events"][0]["timestamp"],
            "X-Nexus-Events-Until": page["events"][-1]["timestamp"]})
        assert next_page["events"] == []  # Time filtering is inclusive, not ignored.
        assert ring.sequence == 514
        assert before == {p.relative_to(state.directory): p.read_bytes()
                          for p in state.directory.rglob("*") if p.is_file()}
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()
        browser.control.snapshot.assert_not_called()
    asyncio.run(scenario())


@pytest.mark.parametrize("identity", ["SECRET_ALIAS_CANARY", "../private-secret-alias",
                                   "private-secret-alias" * 4])
def test_canonical_but_unsafe_legacy_identity_is_omitted_not_echoed(tmp_path, identity):
    state, browser, ring = setup(tmp_path)
    # An authorized existing configuration can contain legacy IDs broader than
    # this event contract. Do not widen logging syntax or change that policy.
    state.config_path.write_text(json.dumps({"port_map": {"19080": "*"}, "services": {
        "19080": {"service_id": identity, "endpoint_ids": ["eu:private-profile"],
                  "desired_revision": 1}}}))
    async def scenario():
        await browser.login()
        response = await browser.request("POST", "/api/service-control/plan", {**BASE, "service_id": identity})
        assert response.status == 200
        response, page = await history(browser, export=True)
        assert page["events"][0]["service_id"] is None and identity not in response.text
        rejected = await browser.request("GET", "/api/events", headers={"X-Nexus-Events-Service": identity})
        assert rejected.status == 400 and identity not in rejected.text
    asyncio.run(scenario())


@pytest.mark.parametrize("result", [
    {"outcome": "completed", "services": [{"runtime_applied": True}]},
    {"outcome": "completed", "services": None},
    {"outcome": "completed", "services": ["secret"]},
])
def test_unproven_or_malformed_applied_projection_never_becomes_success_or_changes_HTTP(tmp_path, result):
    state, browser, ring = setup(tmp_path)
    browser.control.act.return_value = result
    async def scenario():
        await browser.login()
        response = await browser.request("POST", "/api/service-control/action", BASE)
        assert response.status == 200 and json.loads(response.text) == result
        _, page = await history(browser)
        assert page["events"][0]["outcome"] == "uncertain"
        assert page["events"][0]["runtime_applied"] is False
    asyncio.run(scenario())


@pytest.mark.parametrize("case", ["allowed", "denied", "failed"])
def test_actual_control_manager_plan_and_action_results_once(rig, tmp_path, case):
    # Existing supported test adapter/proofs are synthetic claims, not live VPN.
    state = prepare_state(tmp_path / "http")
    state.config_path.write_bytes(rig.store.path.read_bytes())
    shutil.copytree(rig.profiles, state.profiles_path, dirs_exist_ok=True)
    controls = []
    def factory(store, profiles):
        control = ManagedServiceControl(store, profiles, adapter=rig.adapter,
            qualification_provider=rig.control.qualification_provider,
            context_provider=rig.control.context_provider, clock=rig.control.clock)
        controls.append(control)
        return control
    ring = ManagementEvents()
    with patch("nexus.management.server.ManagementEvents", return_value=ring):
        browser = Requests(state, factory)
    if case == "denied":
        rig.context[0] = replace(rig.context[0], authorized=False)
    elif case == "failed":
        async def failed(intent):
            rig.adapter.calls.append(("start", intent.service_id))
            raise RuntimeError("PRIVATE_RUNTIME_ERROR /profile secret")
        rig.adapter.start = failed
    async def scenario():
        await browser.login()
        control = controls[0]
        snapshot = control.snapshot()
        body = {"service_id": "a", "action": "start",
            "expected_configuration_revision": snapshot["configuration_revision"],
            "expected_control_revision": snapshot["control_revision"]}
        plan = await browser.request("POST", "/api/service-control/plan", body)
        assert plan.status == 200 and not rig.adapter.calls
        action = await browser.request("POST", "/api/service-control/action", body)
        assert action.status == {"allowed": 200, "denied": 409, "failed": 503}[case]
        calls = list(rig.adapter.calls)
        response, page = await history(browser, export=True)
        assert len(page["events"]) == 2 and rig.adapter.calls == calls
        assert [row["outcome"] for row in page["events"]] == {
            "allowed": ["allowed", "applied"], "denied": ["blocked", "rejected"],
            "failed": ["allowed", "failed"]}[case]
        assert [row["service_id"] for row in page["events"]] == ["a", "a"]
        assert page["events"][-1]["runtime_applied"] is (case == "allowed")
        assert "PRIVATE_RUNTIME_ERROR" not in response.text
        assert calls == ([] if case == "denied" else
                         [("start", "a")] if case == "allowed" else [("start", "a"), ("stop", "a")])
        # Same stale action is rejected by the original ledger, never replayed.
        if case != "denied":
            assert (await browser.request("POST", "/api/service-control/action", body)).status == 409
            assert rig.adapter.calls == calls
    asyncio.run(scenario())
