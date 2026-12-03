"""Recovery availability of actual authenticated event routes; no sockets."""
import asyncio
from contextlib import nullcontext
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from nexus.management.configuration import ConfigurationStore
from nexus.management.server import SESSION_HEADER
from tests.test_management_events_http import setup


UNAVAILABLE = "Management event service filter context unavailable."


def files(state):
    return {p.relative_to(state.directory): p.read_bytes()
            for p in state.directory.rglob("*") if p.is_file()}


@pytest.mark.parametrize("route", ["/api/events", "/api/events/export"])
@pytest.mark.parametrize("fault", ["missing", "corrupt", "read_denied"])
@pytest.mark.parametrize("rows", [0, 1])
def test_unfiltered_retained_evidence_survives_config_fault_without_actions_or_writes(
        tmp_path, route, fault, rows):
    state, browser, ring = setup(tmp_path)
    read_bytes = Path.read_bytes

    def denied(path):
        if path == state.config_path:
            raise PermissionError("PRIVATE_CONFIG_PATH_ERROR_CANARY")
        return read_bytes(path)

    async def scenario():
        await browser.login(state)
        if rows:
            rejected = await browser.request("POST", "/api/services", {"unexpected": "PRIVATE_BODY_CANARY"})
            assert rejected.status == 400 and ring.sequence == 1
        original = await browser.request("GET", route)
        assert original.status == 200
        original_page = json.loads(original.text)
        assert len(original_page["events"]) == rows
        if fault == "missing":
            state.config_path.unlink()  # Only the test-owned synthetic config.
        elif fault == "corrupt":
            state.config_path.write_bytes(b'{"PRIVATE_CONFIG_CONTENT_CANARY":')
        before = files(state)
        context = patch.object(Path, "read_bytes", denied) if fault == "read_denied" else nullcontext()
        with context:
            response = await browser.request("GET", route)
            assert response.status == 200
            page = json.loads(response.text)
            assert page == original_page
            filtered_metadata = await browser.request("GET", route, headers={
                "X-Nexus-Events-Severity": "warning", "X-Nexus-Events-Limit": "1",
                "X-Nexus-Events-Cursor": original_page["cursor"],
                "X-Nexus-Events-Since": "2020-01-01T00:00:00.000000Z",
            })
            assert filtered_metadata.status == 200
            assert json.loads(filtered_metadata.text)["events"] == []
            rejected_auth = await browser.request("GET", route, headers={SESSION_HEADER: "PRIVATE_FALSE_TOKEN"})
            assert rejected_auth.status == 401
            unavailable = await browser.request("GET", route, headers={"X-Nexus-Events-Service": "service-a"})
            assert unavailable.status == 503 and unavailable.text == UNAVAILABLE
            assert unavailable.headers["Cache-Control"] == "no-store"
            assert unavailable.headers["X-Content-Type-Options"] == "nosniff"
            assert "Content-Disposition" not in unavailable.headers
            assert response.headers["Cache-Control"] == "no-store"
            assert response.headers["X-Content-Type-Options"] == "nosniff"
            if route.endswith("/export"):
                assert response.headers["Content-Disposition"] == 'attachment; filename="nexus-management-events.json"'
            for output in (response.text, filtered_metadata.text, rejected_auth.text, unavailable.text):
                for secret in ("PRIVATE_", "service-a", browser.session, browser.csrf):
                    assert secret not in output
            assert ring.sequence == rows and ring.delivery_failures == 0
            browser.control.act.assert_not_called()
            browser.control.plan.assert_not_called()
        assert files(state) == before
    asyncio.run(scenario())


@pytest.mark.parametrize("route", ["/api/events", "/api/events/export"])
@pytest.mark.parametrize("label", ["../PRIVATE_ALIAS", "PRIVATE_ALIAS", "x" * 49, ""])
def test_malformed_service_filter_400_before_unavailable_context_no_echo(tmp_path, route, label):
    state, browser, ring = setup(tmp_path)
    async def scenario():
        await browser.login(state)
        state.config_path.write_bytes(b'{"PRIVATE_CONFIG_CANARY":')
        before = files(state)
        with patch.object(ConfigurationStore, "snapshot", side_effect=AssertionError("must not read")) as snapshot:
            response = await browser.request("GET", route, headers={"X-Nexus-Events-Service": label})
            assert response.status == 400 and response.text == "Invalid management event filters."
            snapshot.assert_not_called()
        assert files(state) == before and ring.sequence == 0
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()
    asyncio.run(scenario())


@pytest.mark.parametrize("route", ["/api/events", "/api/events/export"])
def test_unfiltered_and_auth_reject_never_read_config_service_filter_reads_once(tmp_path, route):
    state, browser, ring = setup(tmp_path)
    async def scenario():
        await browser.login(state)
        with patch.object(ConfigurationStore, "snapshot", side_effect=AssertionError("must not read")) as snapshot:
            assert (await browser.request("GET", route)).status == 200
            assert (await browser.request("GET", route, headers={SESSION_HEADER: "wrong"})).status == 401
            assert (await browser.request("GET", route, headers={"Origin": "https://evil.invalid"})).status == 403
            assert (await browser.request("GET", route + "?service=PRIVATE_ALIAS")).status == 400
            snapshot.assert_not_called()
        with patch.object(ConfigurationStore, "snapshot", side_effect=PermissionError("PRIVATE_ERROR")) as snapshot:
            response = await browser.request("GET", route, headers={"X-Nexus-Events-Service": "service-a"})
            assert response.status == 503 and response.text == UNAVAILABLE
            assert snapshot.call_count == 1
        # A readable empty configuration is NOT unavailable and does not approve
        # an unknown/previously seen label as a canonical service.
        response = await browser.request("GET", route, headers={"X-Nexus-Events-Service": "service-a"})
        assert response.status == 400 and response.text == "Invalid management event filters."
        assert ring.sequence == 0
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()
    asyncio.run(scenario())
