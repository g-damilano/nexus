"""Real runtime/proxy/management integration, mocked execution; no socket or VPN."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from nexus.management.bootstrap import prepare_state
from nexus.management.configuration import ConfigurationStore
from nexus.management.runtime_adapter import RuntimeServiceAdapter
from nexus.management.server import create_app
from nexus.management.service_control import ManagedServiceControl
from nexus.runtime import NexusRuntime
from nexus.runtime_config import ServiceConfig
from nexus.utilities.vpn_registry import VPNRegistry
from tests.test_management_server import Browser


@pytest.fixture
def diagnostic(tmp_path):
    state = prepare_state(tmp_path)
    folder = state.profiles_path / "north"
    folder.mkdir()
    profile = folder / "alpha.ovpn"
    profile.write_text("client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
                       "<ca>\nSYNTHETIC CA\n</ca>\n")
    document = dict(host="127.0.0.1", port_map={"19080": "north", "19081": "north"},
                    services={str(port): dict(service_id=name, desired_revision=1,
                    endpoint_ids=["north:alpha"]) for port, name in [(19080, "a"), (19081, "b")]})
    state.config_path.write_text(json.dumps(document))
    store = ConfigurationStore(state.config_path)
    revision = store.snapshot()["revision"]
    runtime = NexusRuntime(port_map={19080: "north", 19081: "north"}, dry_run=False,
        vpn_registry=VPNRegistry(regions_dir=state.profiles_path,
                                 port_region_map={19080: "north", 19081: "north"}),
        services={19080: ServiceConfig("a", ("north:alpha",)),
                  19081: ServiceConfig("b", ("north:alpha",))},
        dns_state_path=tmp_path / "dns.json")
    adapter = RuntimeServiceAdapter(runtime, revision)
    clock = SimpleNamespace(wall=1000.0, tick=100.0)
    adapter.diagnostics.clock = lambda: clock.wall
    adapter.diagnostics.monotonic = lambda: clock.tick
    # Deliberate simulated admission, not listener/privilege qualification.
    runtime._managed_active_service_ids.update({"a", "b"})
    for port in runtime.port_map:
        runtime._controllers[port] = runtime._create_proxy_controller(port)
    proxy = runtime._controllers[19080]
    result = dict(status="success", status_code=200, endpoint="north:alpha",
                  execution_scope="live", body=b"PRIVATE BODY", headers={"Authorization": "PRIVATE"})
    proxy.proxy_executor.execute_transaction = AsyncMock(return_value=result)
    app = create_app(state, control_factory=lambda canonical, profiles:
        ManagedServiceControl(canonical, profiles, adapter=adapter))
    app.freeze()
    return SimpleNamespace(runtime=runtime, adapter=adapter, proxy=proxy, state=state,
        row=store.snapshot()["services"][0], revision=revision, clock=clock,
        result=result, browser=Browser(app), profile=profile)


def snapshot(d):
    return d.adapter.diagnostics.snapshot(d.row, d.revision)


async def request(d):
    transaction = await d.proxy.wrap_transaction(dict(protocol="http", request={}, path="/"))
    return await d.proxy.execute_transaction(transaction)


@pytest.mark.asyncio
async def test_canonical_proxy_to_authenticated_http_observation(diagnostic):
    d = diagnostic
    assert snapshot(d)["availability"] == "unknown"
    await d.browser.login(d.state)
    assert (await d.browser.request("POST", "/api/status", d.result)).status in (404, 405)
    result = await request(d)
    assert result is d.result  # Observer does not alter the routed result.
    projection = json.loads((await d.browser.request("GET", "/api/status")).text)
    row = next(row for row in projection["services"] if row["service_id"] == "a")
    assert row["availability"] == "available"
    assert len(row["history"]) == 1 and row["incidents"] == []
    assert row["fresh_for_seconds"] == 60
    assert "PRIVATE" not in json.dumps(projection)
    assert projection["services"][1]["availability"] == "unknown"


@pytest.mark.asyncio
async def test_failure_is_request_incident_not_proven_outage_and_recovery(diagnostic):
    d = diagnostic
    d.proxy.proxy_executor.execute_transaction.side_effect = RuntimeError("PRIVATE ERROR")
    with pytest.raises(RuntimeError):
        await request(d)
    failed = snapshot(d)
    assert failed["availability"] == "degraded"
    assert failed["incidents"][0]["state"] == "open"
    assert "PRIVATE" not in json.dumps(failed)
    d.clock.tick += 1
    d.clock.wall += 1
    d.proxy.proxy_executor.execute_transaction.side_effect = None
    await request(d)
    recovered = snapshot(d)
    assert recovered["availability"] == "available"
    assert recovered["incidents"][0]["state"] == "resolved"
    assert recovered["incidents"][0]["resolved_at"] == 1001


@pytest.mark.asyncio
@pytest.mark.parametrize("override", [
    {"status": "dry_run"}, {"execution_scope": "dry_run"}, {"execution_scope": None},
    {"endpoint": "north:unselected"}, {"status_code": True}, {"status_code": None},
])
async def test_unbound_or_simulated_results_never_imply_availability(diagnostic, override):
    d = diagnostic
    d.result.update(override)
    await request(d)
    assert snapshot(d)["availability"] == "unknown"
    assert snapshot(d)["history"] == []


@pytest.mark.asyncio
async def test_server_error_is_degraded_not_vpn_outage(diagnostic):
    d = diagnostic
    d.result["status_code"] = 503
    await request(d)
    assert snapshot(d)["availability"] == "degraded"
    assert snapshot(d)["incidents"][0]["reason"] == "request_failed_or_upstream_error"


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["stop", "generation", "configuration", "profile", "mode", "stale", "rollback"])
async def test_invalidated_samples_never_resurrect_or_resolve_incidents(diagnostic, change):
    d = diagnostic
    await request(d)
    if change == "stop":
        d.runtime._managed_active_service_ids.clear()
    elif change == "generation":
        d.runtime._controllers[19080] = d.runtime._create_proxy_controller(19080)
    elif change == "configuration":
        d.revision = "changed"
    elif change == "profile":
        d.profile.write_text(d.profile.read_text() + "\n# changed profile\n")
    elif change == "mode":
        d.runtime.dry_run = True
    elif change == "stale":
        d.clock.tick += 60
    else:
        d.clock.wall -= 1
    row = snapshot(d)
    assert row["availability"] == "unknown"
    assert row["history"][0]["availability"] == "available"  # Actual prior sample retained.
    d.runtime._managed_active_service_ids.update({"a", "b"})
    d.runtime.dry_run = False
    d.revision = d.adapter.configuration_revision
    d.clock.wall = 1000
    assert snapshot(d)["availability"] == "unknown"


@pytest.mark.asyncio
async def test_late_completion_after_stop_is_not_health_evidence(diagnostic):
    d = diagnostic
    entered, finish = asyncio.Event(), asyncio.Event()
    async def execute(transaction):
        entered.set()
        await finish.wait()
        return d.result
    d.proxy.proxy_executor.execute_transaction.side_effect = execute
    task = asyncio.create_task(request(d))
    await entered.wait()
    d.runtime._managed_active_service_ids.discard("a")
    finish.set()
    assert await task is d.result
    assert snapshot(d)["history"] == []


@pytest.mark.asyncio
async def test_bounded_history_defensive_copy_and_gap_never_proves_recovery(diagnostic):
    d = diagnostic
    for _ in range(70):
        await request(d)
    row = snapshot(d)
    assert len(row["history"]) == 64 and row["history_truncated"]
    row["history"].clear()
    assert len(snapshot(d)["history"]) == 64
    d.result["status_code"] = 503
    await request(d)
    d.clock.tick += 61
    d.clock.wall += 61
    d.result["status_code"] = 200
    await request(d)
    assert snapshot(d)["incidents"][-1]["state"] == "coverage_lost"


@pytest.mark.asyncio
async def test_observer_failure_cannot_change_result_or_exception(diagnostic):
    d = diagnostic
    def broken(*args):
        raise RuntimeError("synthetic observer failure")
    d.proxy._outcome_observer = broken
    assert await request(d) is d.result
    d.proxy.proxy_executor.execute_transaction.side_effect = ValueError("original")
    with pytest.raises(ValueError, match="original"):
        await request(d)


@pytest.mark.asyncio
async def test_service_retention_is_bounded_and_eviction_never_becomes_green(diagnostic):
    d = diagnostic
    d.adapter.diagnostics.MAX_SERVICES = 1
    await request(d)
    d.proxy = d.runtime._controllers[19081]
    d.proxy.proxy_executor.execute_transaction = AsyncMock(return_value=d.result)
    await request(d)
    assert len(d.adapter.diagnostics._records) == 1
    assert snapshot(d)["availability"] == "unknown"
    assert snapshot(d)["history"] == []
