"""Diagnostic history should survive failed configuration reads; no sockets."""
import asyncio
import json

import pytest

from tests.test_management_events_http import setup


@pytest.mark.parametrize("route", ["/api/events", "/api/events/export"])
def test_authenticated_unfiltered_events_remain_readable_when_configuration_is_corrupt(tmp_path, route):
    state, browser, ring = setup(tmp_path)

    async def scenario():
        await browser.login(state)
        rejected = await browser.request("POST", "/api/services", {"unexpected": "SYNTHETIC_CANARY"})
        assert rejected.status == 400 and ring.sequence == 1
        before = await browser.request("GET", route)
        assert before.status == 200 and len(json.loads(before.text)["events"]) == 1
        broken = b'{"invalid synthetic configuration":'
        state.config_path.write_bytes(broken)
        after = await browser.request("GET", route)
        assert after.status == 200
        assert json.loads(after.text)["events"] == json.loads(before.text)["events"]
        assert state.config_path.read_bytes() == broken and ring.sequence == 1
        browser.control.act.assert_not_called()
        browser.control.plan.assert_not_called()

    asyncio.run(scenario())
