"""Managed runtime integration: synthetic processes/listeners, no diagnostics."""
import asyncio
from collections import defaultdict
from dataclasses import dataclass, replace
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from nexus.executors.connection_executor import ConnectionExecutor, ReleaseResult
from nexus.management.runtime_adapter import RuntimeServiceAdapter
from nexus.runtime import NexusRuntime
from nexus.runtime_config import ServiceConfig
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import EndpointInfo, VPNRegistry


@dataclass(frozen=True)
class Intent:
    service_id: str
    configuration_revision: str
    desired_revision: int
    port: int
    endpoint_ids: tuple[str, ...]
    region: str


async def bounded(awaitable):
    return await asyncio.wait_for(awaitable, 2)


@pytest.fixture
def managed(tmp_path, monkeypatch):
    registry = VPNRegistry(regions_dir=tmp_path, port_region_map={18080: "north", 18081: "north"})
    endpoint = EndpointInfo("north:a", "north", tmp_path / "a.ovpn", "synthetic.invalid")
    endpoint.ovpn_path.write_text("# synthetic only\n")
    registry._endpoint_index = {endpoint.endpoint_id: endpoint}
    registry._endpoints = defaultdict(list, north=[endpoint])
    executor = ConnectionExecutor(
        dry_run=False, state_path=tmp_path / "state.json",
        credentials_store=SimpleNamespace(get_credentials=lambda _: ("synthetic", "synthetic")),
    )
    spawned, terminated, listeners = [], [], []

    async def spawn(endpoint, credentials):
        ready = asyncio.get_running_loop().create_future()
        ready.set_result(None)
        connection = SimpleNamespace(process=SimpleNamespace(returncode=None), ready=ready)
        spawned.append(connection)
        return connection

    async def terminate(endpoint_id, connection):
        connection.process.returncode = 0
        terminated.append(connection)

    async def execute(transaction, endpoint):
        return {"status": "success", "endpoint": endpoint.endpoint_id}

    class Listener:
        def __init__(self, **kwargs):
            self.port = kwargs["port"]
            self.controller = kwargs["controller"]
            self.fail_start = self.fail_stop = False
            self.started = self.stopped = False
            listeners.append(self)

        async def start(self):
            # Listener is constructed only after its owner was warmed; no admission yet.
            assert self.port in runtime._controllers
            name = runtime.services[self.port].service_id
            assert name not in runtime.active_service_ids
            assert runtime._service_connection_controllers[name]._owner_token is not None
            if self.fail_start:
                raise RuntimeError("synthetic listener startup")
            self.started = True

        async def stop(self):
            if self.fail_stop:
                raise RuntimeError("synthetic listener cleanup")
            self.stopped = True

    monkeypatch.setattr(executor, "_spawn_openvpn", spawn)
    monkeypatch.setattr(executor, "_terminate_connection", terminate)
    monkeypatch.setattr(executor, "_execute_connection", execute)
    for method in ("run_dns_diagnostics", "run_leak_test", "run_latency_test"):
        monkeypatch.setattr(executor, method, AsyncMock(side_effect=AssertionError("no diagnostics")))
    monkeypatch.setattr("nexus.runtime.ProxyListener", Listener)
    runtime = NexusRuntime(
        port_map={18080: "north", 18081: "north"},
        port_redistribution={18080: [18081]}, dry_run=False,
        services={18080: ServiceConfig("a", ("north:a",), desired_revision=2),
                  18081: ServiceConfig("b", ("north:a",), desired_revision=2)},
    )
    runtime.vpn_registry = registry
    runtime.connection_executor = executor
    runtime._connection_tracer_for_region = lambda _: SimpleNamespace(
        start=AsyncMock(), record_connection_status=AsyncMock()
    )
    intents = [Intent(name, "bound-file-hash", 2, port, ("north:a",), "north")
               for name, port in (("a", 18080), ("b", 18081))]
    return SimpleNamespace(
        runtime=runtime, adapter=RuntimeServiceAdapter(runtime, "bound-file-hash"),
        a=intents[0], b=intents[1], executor=executor, endpoint=endpoint,
        spawned=spawned, terminated=terminated, listeners=listeners,
    )


@pytest.mark.parametrize("field,value", [
    ("service_id", "other"), ("configuration_revision", "new"), ("desired_revision", 3),
    ("port", 19000), ("endpoint_ids", ()), ("endpoint_ids", ("north:other",)),
    ("region", "south"),
])
def test_adapter_rejects_each_mismatched_bound_field(managed, field, value):
    assert managed.adapter.validate(managed.a)
    assert not managed.adapter.validate(replace(managed.a, **{field: value}))
    assert managed.adapter.scope == "live"
    managed.runtime.dry_run = True
    assert managed.adapter.scope == "dry_run"


@pytest.mark.parametrize("dry_run", [None, 0])
def test_unknown_runtime_dry_run_scope_is_unverified(managed, dry_run):
    managed.runtime.dry_run = dry_run
    assert managed.adapter.scope == "unverified"


@pytest.mark.parametrize("runtime_mode,executor_mode,scope", [
    (False, False, "live"),
    (False, True, "dry_run"),
    (True, False, "dry_run"),
    (False, None, "unverified"),
    (False, 0, "unverified"),
    (None, False, "unverified"),
    (0, False, "unverified"),
    (None, True, "dry_run"),
    (True, None, "dry_run"),
])
def test_scope_requires_both_runtime_and_canonical_executor_live(
    managed, runtime_mode, executor_mode, scope
):
    managed.runtime.dry_run = runtime_mode
    managed.executor.set_dry_run(executor_mode)
    assert managed.adapter.scope == scope


@pytest.mark.asyncio
async def test_invalid_binding_never_calls_runtime(managed, monkeypatch):
    start, stop = AsyncMock(), AsyncMock()
    monkeypatch.setattr(managed.runtime, "start_service", start)
    monkeypatch.setattr(managed.runtime, "stop_service", stop)
    invalid = replace(managed.a, configuration_revision="other")
    for operation in (managed.adapter.start, managed.adapter.stop):
        with pytest.raises(ValueError, match="bound runtime"):
            await operation(invalid)
    start.assert_not_awaited()
    stop.assert_not_awaited()


@pytest.mark.asyncio
async def test_stop_a_preserves_b_inflight_request_and_shared_tunnel(managed, monkeypatch):
    m = managed
    await bounded(m.adapter.start(m.a))
    await bounded(m.adapter.start(m.b))
    assert not m.runtime._started
    assert m.adapter.routing_dependents("b") == ("a",)
    assert len(m.spawned) == 1
    b = m.runtime._service_connection_controllers["b"]
    entered, finish = asyncio.Event(), asyncio.Event()

    async def execute(transaction, endpoint):
        entered.set()
        await finish.wait()
        return {"status": "success"}

    monkeypatch.setattr(m.executor, "_execute_connection", execute)
    request = asyncio.create_task(b.queue_transaction({}))
    await bounded(entered.wait())
    await bounded(m.adapter.stop(m.a))
    assert m.runtime.active_service_ids == {"b"}
    assert not m.terminated and not request.done()
    finish.set()
    assert (await bounded(request))["status"] == "success"
    assert m.adapter.routing_dependents("b") == ()
    await bounded(m.runtime.stop())
    assert len(m.terminated) == 1
    assert not m.runtime.active_service_ids


@pytest.mark.asyncio
async def test_routed_cache_refreshes_and_inactive_target_fails_closed(managed):
    m = managed
    await bounded(m.adapter.start(m.a))
    proxy = m.runtime._controllers[18080]
    with pytest.raises(RuntimeError, match="inactive"):
        proxy._connection_controller_for_transaction({"proxy_port_route": 18081})
    assert "b" not in m.runtime._service_connection_controllers
    await bounded(m.adapter.start(m.b))
    old = proxy._connection_controller_for_transaction({"proxy_port_route": 18081})
    token = old._owner_token
    await bounded(m.adapter.stop(m.b))
    with pytest.raises(RuntimeError, match="inactive"):
        proxy._connection_controller_for_transaction({"proxy_port_route": 18081})
    await bounded(m.adapter.start(m.b))
    fresh = proxy._connection_controller_for_transaction({"proxy_port_route": 18081})
    assert fresh is m.runtime._service_connection_controllers["b"]
    assert fresh is not old and fresh._owner_token is not token
    assert (await bounded(fresh.queue_transaction({})))["status"] == "success"
    await bounded(m.adapter.stop(m.a))
    # A cached routed B controller must not be closed as part of A's teardown.
    assert fresh._owner_token is not None
    assert (await bounded(fresh.queue_transaction({})))["status"] == "success"
    with pytest.raises(RuntimeError, match="inactive"):
        proxy._connection_controller_for_transaction({"proxy_port_route": 18081})
    await bounded(m.runtime.stop())


@pytest.mark.asyncio
async def test_listener_start_failure_rolls_back_only_target(managed, monkeypatch):
    m = managed
    await bounded(m.adapter.start(m.b))
    b = m.runtime._service_connection_controllers["b"]
    original = type(m.listeners[0]).start

    async def fail_a(listener):
        if listener.port == 18080:
            raise RuntimeError("synthetic startup")
        await original(listener)

    monkeypatch.setattr(type(m.listeners[0]), "start", fail_a)
    with pytest.raises(RuntimeError, match="synthetic startup"):
        await bounded(m.adapter.start(m.a))
    assert m.runtime.active_service_ids == {"b"}
    assert set(m.runtime._service_connection_controllers) == {"b"}
    assert not m.terminated
    assert (await bounded(b.queue_transaction({})))["status"] == "success"
    await bounded(m.runtime.stop())


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["listener", "owner"])
async def test_failed_stop_retains_references_and_supports_retry(managed, monkeypatch, failure):
    m = managed
    await bounded(m.adapter.start(m.a))
    proxy = m.runtime._controllers[18080]
    owner = m.runtime._service_connection_controllers["a"]
    token = owner._owner_token
    if failure == "listener":
        m.listeners[0].fail_stop = True
    else:
        original = m.executor._terminate_connection
        monkeypatch.setattr(m.executor, "_terminate_connection", AsyncMock(side_effect=RuntimeError("synthetic cleanup")))
    with pytest.raises(RuntimeError, match="synthetic"):
        await bounded(m.adapter.stop(m.a))
    assert m.runtime.service_cleanup_incomplete == {"a"}
    assert m.runtime._controllers[18080] is proxy
    assert m.runtime._service_connection_controllers["a"] is owner
    assert owner._owner_token is token
    with pytest.raises(RuntimeError, match="inactive"):
        proxy._connection_controller_for_transaction({"proxy_port_route": 18080})
    with pytest.raises(RuntimeError, match="cleanup is incomplete"):
        await bounded(m.adapter.start(m.a))
    if failure == "listener":
        m.listeners[0].fail_stop = False
    else:
        monkeypatch.setattr(m.executor, "_terminate_connection", original)
    await bounded(m.adapter.stop(m.a))
    assert not m.runtime.service_cleanup_incomplete
    assert not m.runtime._controllers
    await bounded(m.adapter.start(m.a))
    assert m.runtime._service_connection_controllers["a"]._owner_token is not token
    await bounded(m.runtime.stop())


@pytest.mark.asyncio
async def test_cancelled_held_start_rolls_back_target_only(managed, monkeypatch):
    m = managed
    await bounded(m.adapter.start(m.b))
    entered = asyncio.Event()
    original = m.executor.connect

    async def connect(endpoint, *, owner=None):
        await original(endpoint, owner=owner)
        if m.executor._owners[owner].service_id == "a":
            entered.set()
            await asyncio.Event().wait()

    monkeypatch.setattr(m.executor, "connect", connect)
    start = asyncio.create_task(m.adapter.start(m.a))
    await bounded(entered.wait())
    assert m.runtime.active_service_ids == {"b"}
    start.cancel()
    with pytest.raises(asyncio.CancelledError):
        await bounded(start)
    assert set(m.runtime._controllers) == {18081}
    assert set(m.runtime._service_connection_controllers) == {"b"}
    assert not m.terminated
    await bounded(m.runtime.stop())


@pytest.mark.asyncio
async def test_managed_and_fullruntime_modes_cannot_mix(managed, monkeypatch):
    m = managed
    await bounded(m.adapter.start(m.a))
    with pytest.raises(RuntimeError, match="mix"):
        await bounded(m.runtime.start())
    await bounded(m.runtime.stop())
    with pytest.raises(RuntimeError, match="bound"):
        await bounded(m.runtime.start())
    # Legacy full startup retains unguarded routing and global readiness.
    legacy = NexusRuntime(port_map=m.runtime.port_map, services=m.runtime.services)
    monkeypatch.setattr(legacy, "_warm_initial_connections", AsyncMock())
    # The managed fixture's listener expects prewarm; replace it for this legacy phase.
    monkeypatch.setattr("nexus.runtime.ProxyListener", lambda **_: SimpleNamespace(
        start=AsyncMock(), stop=AsyncMock()))
    await bounded(legacy.start())
    assert legacy._started
    with pytest.raises(RuntimeError, match="mix"):
        await bounded(legacy.start_service("a"))
    with pytest.raises(RuntimeError, match="full-runtime"):
        await bounded(legacy.stop_service("a"))
    await bounded(legacy.stop())


@pytest.mark.asyncio
async def test_managed_rejects_legacy_and_empty_membership(managed):
    m = managed
    for ids in (None, ()):
        m.runtime.services[18080] = ServiceConfig("a", ids)
        with pytest.raises(ValueError, match="bound runtime"):
            await bounded(m.adapter.start(m.a))
    assert not m.listeners and not m.spawned


@pytest.mark.asyncio
async def test_stop_pending_during_start_fences_generation(managed, monkeypatch):
    m = managed
    entered, finish = asyncio.Event(), asyncio.Event()
    original = m.executor.connect

    async def connect(endpoint, *, owner=None):
        await original(endpoint, owner=owner)
        entered.set()
        await finish.wait()

    monkeypatch.setattr(m.executor, "connect", connect)
    start = asyncio.create_task(m.adapter.start(m.a))
    await bounded(entered.wait())
    stop = asyncio.create_task(m.adapter.stop(m.a))
    await asyncio.sleep(0)
    finish.set()
    with pytest.raises(RuntimeError, match="stop is pending"):
        await bounded(start)
    await bounded(stop)
    assert not m.runtime.active_service_ids
    assert not m.runtime._controllers and not m.runtime.service_cleanup_incomplete
    assert len(m.spawned) == len(m.terminated) == 1
    await bounded(m.runtime.stop())


@pytest.mark.asyncio
async def test_failed_start_rollback_retains_only_target_for_retry(managed, monkeypatch):
    m = managed
    await bounded(m.adapter.start(m.b))
    cls = type(m.listeners[0])
    original = cls.start

    async def fail(listener):
        if listener.port == 18080:
            listener.fail_stop = True
            raise RuntimeError("synthetic startup")
        await original(listener)

    monkeypatch.setattr(cls, "start", fail)
    with pytest.raises(RuntimeError, match="synthetic listener cleanup"):
        await bounded(m.adapter.start(m.a))
    assert m.runtime.service_cleanup_incomplete == {"a"}
    assert m.runtime.active_service_ids == {"b"}
    assert set(m.runtime._service_connection_controllers) == {"a", "b"}
    with pytest.raises(RuntimeError, match="cleanup is incomplete"):
        await bounded(m.adapter.start(m.a))
    m.listeners[-1].fail_stop = False
    await bounded(m.adapter.stop(m.a))
    assert set(m.runtime._service_connection_controllers) == {"b"}
    assert not m.terminated
    await bounded(m.runtime.stop())


@pytest.mark.asyncio
async def test_cancelled_stop_finishes_cleanup_before_unlocking(managed, monkeypatch):
    m = managed
    await bounded(m.adapter.start(m.a))
    entered, finish = asyncio.Event(), asyncio.Event()
    original = m.executor._terminate_connection

    async def terminate(endpoint_id, connection):
        entered.set()
        await finish.wait()
        await original(endpoint_id, connection)

    monkeypatch.setattr(m.executor, "_terminate_connection", terminate)
    stop = asyncio.create_task(m.adapter.stop(m.a))
    await bounded(entered.wait())
    stop.cancel()
    await asyncio.sleep(0)
    stop.cancel()
    assert m.runtime.service_cleanup_incomplete == {"a"}
    assert m.runtime._service_connection_controllers["a"]._owner_token is not None
    finish.set()
    with pytest.raises(asyncio.CancelledError):
        await bounded(stop)
    assert not m.runtime._controllers
    assert not m.runtime.service_cleanup_incomplete
    assert len(m.terminated) == 1
    await bounded(m.runtime.stop())


@pytest.mark.asyncio
async def test_cancelled_stop_waiting_for_lock_leaves_retry_fence(managed):
    m = managed
    await bounded(m.adapter.start(m.a))
    owner = m.runtime._service_connection_controllers["a"]
    async with m.runtime._runtime_lifecycle_lock:
        stop = asyncio.create_task(m.adapter.stop(m.a))
        await asyncio.sleep(0)
        assert m.runtime.service_cleanup_incomplete == {"a"}
        stop.cancel()
        with pytest.raises(asyncio.CancelledError):
            await bounded(stop)
    with pytest.raises(RuntimeError, match="cleanup is incomplete"):
        await bounded(m.adapter.start(m.a))
    assert m.runtime._service_connection_controllers["a"] is owner
    await bounded(m.adapter.stop(m.a))
    assert not m.runtime.service_cleanup_incomplete
    await bounded(m.runtime.stop())


@pytest.mark.asyncio
async def test_cancelled_global_stop_waiter_cannot_reopen_managed_services(managed):
    m = managed
    await bounded(m.adapter.start(m.a))
    async with m.runtime._runtime_lifecycle_lock:
        stop = asyncio.create_task(m.runtime.stop())
        await asyncio.sleep(0)
        stop.cancel()
        with pytest.raises(asyncio.CancelledError):
            await bounded(stop)
    assert m.runtime.service_cleanup_incomplete == {"a"}
    with pytest.raises(RuntimeError, match="cleanup is incomplete"):
        await bounded(m.adapter.start(m.a))
    await bounded(m.runtime.stop())
    assert not m.runtime.service_cleanup_incomplete


@pytest.mark.asyncio
async def test_legacy_claim_blocks_reconnect_and_stop_reports_retention(managed):
    m = managed
    await bounded(m.adapter.start(m.a))
    assert m.adapter.reconnect_blocked(m.a) is False
    await bounded(m.executor.connect(m.endpoint))
    assert m.adapter.reconnect_blocked(m.a) is True
    result = await bounded(m.adapter.stop(m.a))
    assert result == ReleaseResult((), ("north:a",))
    assert not m.terminated
    # Global stop still owns complete executor cleanup after all managed
    # controllers were individually removed, including retained legacy claims.
    await bounded(m.runtime.stop())
    assert len(m.terminated) == 1


@pytest.mark.asyncio
async def test_exclusive_owner_stop_returns_actual_release_disposition(managed):
    m = managed
    await bounded(m.adapter.start(m.a))
    assert m.adapter.reconnect_blocked(m.a) is False
    result = await bounded(m.adapter.stop(m.a))
    assert isinstance(result, ReleaseResult)
    assert result == ReleaseResult(("north:a",), ())
    assert len(m.terminated) == 1
    assert m.adapter.reconnect_blocked(m.a) is True
    assert await bounded(m.adapter.stop(m.a)) is None
    await bounded(m.runtime.stop())


@pytest.mark.asyncio
async def test_late_external_owner_claim_is_reported_not_promoted_to_reconnect(managed):
    m = managed
    await bounded(m.adapter.start(m.a))
    assert m.adapter.reconnect_blocked(m.a) is False
    external = m.executor.register_owner("external", 7)
    await bounded(m.executor.connect(m.endpoint, owner=external))
    assert m.adapter.reconnect_blocked(m.a) is True
    result = await bounded(m.adapter.stop(m.a))
    assert result == ReleaseResult((), ("north:a",))
    assert not m.terminated
    await bounded(m.executor.close_owner(external, drain_timeout=0))
    assert len(m.terminated) == 1
    await bounded(m.runtime.stop())


@pytest.mark.asyncio
@pytest.mark.parametrize("operation_owner", ["legacy", "external", "self"])
async def test_reconnect_checks_pending_pins_before_claim_installation(managed, monkeypatch, operation_owner):
    m = managed
    await bounded(m.adapter.start(m.a))
    own = m.runtime._service_connection_controllers["a"]._owner_token
    token = (None if operation_owner == "legacy" else
             m.executor.register_owner("external", 7) if operation_owner == "external" else own)
    entered, finish = asyncio.Event(), asyncio.Event()
    original = m.executor._connect

    async def connect(endpoint):
        entered.set()
        await finish.wait()
        await original(endpoint)

    monkeypatch.setattr(m.executor, "_connect", connect)
    pending = asyncio.create_task(m.executor.connect(m.endpoint, owner=token))
    try:
        await bounded(entered.wait())
        assert not m.executor._legacy_claims
        if operation_owner == "external":
            assert not m.executor._owners[token].claims
        assert m.adapter.reconnect_blocked(m.a) is (operation_owner != "self")
    finally:
        finish.set()
        await bounded(pending)
        await bounded(m.runtime.stop())


@pytest.mark.asyncio
async def test_missing_or_closed_own_capability_blocks_reconnect(managed):
    m = managed
    assert m.adapter.reconnect_blocked(m.a) is True
    await bounded(m.adapter.start(m.a))
    owner = m.runtime._service_connection_controllers["a"]
    assert m.adapter.reconnect_blocked(replace(m.a, desired_revision=3)) is True
    await bounded(owner.shutdown())
    assert m.adapter.reconnect_blocked(m.a) is True
    # Do not reuse a historic endpoint_release status when no capability was
    # held by the owner at the start of this stop operation.
    assert await bounded(m.adapter.stop(m.a)) is None
    await bounded(m.runtime.stop())


@pytest.mark.asyncio
async def test_confirmed_owner_without_endpoint_claim_returns_observed_empty_release(managed):
    m = managed
    await bounded(m.adapter.start(m.a))
    token = m.runtime._service_connection_controllers["a"]._owner_token
    await bounded(m.executor.release_endpoint(token, m.endpoint.endpoint_id))
    assert m.adapter.reconnect_blocked(m.a) is False
    assert await bounded(m.adapter.stop(m.a)) == ReleaseResult((), ())
    await bounded(m.runtime.stop())


@pytest.mark.asyncio
async def test_active_runtime_peer_without_claim_still_blocks_reconnect(managed):
    m = managed
    await bounded(m.adapter.start(m.a))
    await bounded(m.adapter.start(m.b))
    peer = m.runtime._service_connection_controllers["b"]._owner_token
    await bounded(m.executor.release_endpoint(peer, m.endpoint.endpoint_id))
    assert not m.executor._owners[peer].claims
    assert m.adapter.reconnect_blocked(m.a) is True
    await bounded(m.adapter.stop(m.b))
    assert m.adapter.reconnect_blocked(m.a) is False
    await bounded(m.runtime.stop())


def test_highlevel_peer_check_does_not_require_private_executor_attributes(managed):
    m = managed
    runtime = SimpleNamespace(
        services=m.runtime.services, port_map=m.runtime.port_map, active_service_ids={"b"},
        bind_service_control=lambda authority: None,
    )
    adapter = RuntimeServiceAdapter(runtime, "bound-file-hash")
    assert adapter.reconnect_blocked(m.a) is True
    # Unknown capability also fails closed when the high-level peer disappears.
    runtime.active_service_ids = set()
    assert adapter.reconnect_blocked(m.a) is True


@pytest.mark.parametrize("changed", ["profile", "dependency"])
def test_fingerprints_bind_actual_runtime_library_not_same_endpoint_identity(managed, tmp_path, changed):
    m = managed
    text = "client\ndev tun\nremote synthetic.invalid 1194\nca ca.pem\n"
    m.endpoint.ovpn_path.write_text(text)
    (tmp_path / "ca.pem").write_text("SYNTHETIC CA ONE")
    approved = tmp_path / "approved"
    approved.mkdir()
    approved_profile = approved / "a.ovpn"
    approved_profile.write_text(text)
    (approved / "ca.pem").write_text("SYNTHETIC CA ONE")
    approved_registry = VPNRegistry(regions_dir=approved, dry_run=True)
    approved_endpoint = EndpointInfo("north:a", "north", approved_profile, "synthetic.invalid")
    record = ProfileInventory(approved_registry).inspect(approved_endpoint)
    assert record.status == "static_valid"
    approved_fingerprints = ((record.endpoint_id, record.evidence_sha256),)
    assert m.adapter.profile_fingerprints(m.a) == approved_fingerprints
    if changed == "profile":
        m.endpoint.ovpn_path.write_text(text.replace("synthetic.invalid", "different.invalid"))
    else:
        (tmp_path / "ca.pem").write_text("SYNTHETIC CA TWO")
    # IDs, desired generation and intent still match; bytes do not.
    assert m.adapter.validate(m.a)
    assert m.adapter.profile_fingerprints(m.a) != approved_fingerprints
    assert m.adapter.profile_fingerprints(m.a) is not None


@pytest.mark.parametrize("unqualified", ["blocked", "missing", "unresolved", "partial", "binding"])
def test_runtime_fingerprints_fail_closed_for_unqualified_selection(managed, unqualified):
    m = managed
    if unqualified == "missing":
        m.endpoint.ovpn_path.unlink()
    elif unqualified == "unresolved":
        m.runtime.vpn_registry._endpoint_index.clear()
    elif unqualified == "partial":
        ids = ("north:a", "north:missing")
        m.runtime.services[18080] = ServiceConfig("a", ids, desired_revision=2)
        m.a = replace(m.a, endpoint_ids=ids)
    elif unqualified == "binding":
        m.a = replace(m.a, configuration_revision="other")
    # Fixture's comment-only profile is intentionally blocked by static policy.
    assert m.adapter.profile_fingerprints(m.a) is None


def test_runtime_fingerprints_sorted_and_refreshed_without_inventory_cache(managed, tmp_path):
    m = managed
    text = "client\ndev tun\nremote synthetic.invalid 1194\n<ca>\nSYNTHETIC\n</ca>\n"
    m.endpoint.ovpn_path.write_text(text)
    second = EndpointInfo("north:b", "north", tmp_path / "b.ovpn", "synthetic.invalid")
    second.ovpn_path.write_text(text)
    m.runtime.vpn_registry._endpoint_index[second.endpoint_id] = second
    ids = ("north:b", "north:a")
    m.runtime.services[18080] = ServiceConfig("a", ids, desired_revision=2)
    intent = replace(m.a, endpoint_ids=ids)
    result = m.adapter.profile_fingerprints(intent)
    assert result is not None
    assert [endpoint_id for endpoint_id, _ in result] == ["north:a", "north:b"]
    # Deliberately absent from _endpoints: resolved canonical selections, not a
    # separate inventory listing, are inspected. Every call rereads dependency bytes.
    second.ovpn_path.write_text(text.replace("SYNTHETIC", "CHANGED"))
    changed = m.adapter.profile_fingerprints(intent)
    assert changed != result and changed[0] == result[0]


@pytest.mark.asyncio
@pytest.mark.parametrize("authority", [None, object()])
async def test_bound_runtime_rejects_direct_calls_without_mutating_admission(managed, authority):
    m = managed
    with pytest.raises(RuntimeError, match="authority"):
        await bounded(m.runtime.start_service("a", authority=authority))
    assert not m.listeners and not m.spawned
    await bounded(m.adapter.start(m.a))
    owner = m.runtime._service_connection_controllers["a"]
    with pytest.raises(RuntimeError, match="authority"):
        await bounded(m.runtime.stop_service("a", authority=authority))
    assert m.runtime.active_service_ids == {"a"}
    assert not m.runtime.service_cleanup_incomplete
    assert not m.runtime._managed_stop_requests
    assert m.runtime._service_connection_controllers["a"] is owner
    assert not m.listeners[0].stopped
    assert m.adapter.validate(m.a)
    await bounded(m.runtime.stop())
    # Emergency cleanup does not relinquish process-lifetime control authority.
    with pytest.raises(RuntimeError, match="authority"):
        await bounded(m.runtime.start_service("a", authority=authority))


def test_second_adapter_binding_is_rejected(managed):
    with pytest.raises(RuntimeError, match="already bound"):
        RuntimeServiceAdapter(managed.runtime, "bound-file-hash")


@pytest.mark.asyncio
async def test_unbound_expert_calls_and_binding_preexisting_managed_peer(managed, monkeypatch):
    m = managed
    runtime = NexusRuntime(
        port_map=m.runtime.port_map, port_redistribution=m.runtime.port_redistribution,
        services=m.runtime.services, dry_run=False,
    )
    runtime.vpn_registry = m.runtime.vpn_registry
    runtime.connection_executor = m.executor
    runtime._connection_tracer_for_region = m.runtime._connection_tracer_for_region
    monkeypatch.setattr("nexus.runtime.ProxyListener", lambda **_: SimpleNamespace(
        start=AsyncMock(), stop=AsyncMock()))
    # Expert managed calls stay compatible when no adapter has claimed authority.
    await bounded(runtime.start_service("a"))
    assert await bounded(runtime.stop_service("a")) == ReleaseResult(("north:a",), ())
    await bounded(runtime.start_service("b"))
    adapter = RuntimeServiceAdapter(runtime, "bound-file-hash")
    assert adapter.active_service_ids == {"b"}
    assert adapter.routing_dependents("b") == ()
    with pytest.raises(RuntimeError, match="authority"):
        await bounded(runtime.start_service("a"))
    # Existing peer is discoverable; binding does not adopt it into another ledger.
    assert adapter.reconnect_blocked(m.a) is True
    await bounded(adapter.start(m.a))
    assert adapter.routing_dependents("b") == ("a",)
    assert adapter.validate(m.a)
    await bounded(runtime.stop())


@pytest.mark.parametrize("flag", ["_started", "_cleanup_incomplete"])
def test_adapter_cannot_bind_global_runtime_or_failed_global_cleanup(flag):
    runtime = NexusRuntime(port_map={18080: "north"})
    setattr(runtime, flag, True)
    with pytest.raises(RuntimeError, match="full-runtime|global cleanup"):
        RuntimeServiceAdapter(runtime, "bound-file-hash")
    assert runtime._managed_control_authority is None


@pytest.mark.asyncio
async def test_binding_during_lifecycle_operation_is_rejected():
    runtime = NexusRuntime(port_map={18080: "north"})
    async with runtime._runtime_lifecycle_lock:
        with pytest.raises(RuntimeError, match="lifecycle operation"):
            RuntimeServiceAdapter(runtime, "bound-file-hash")
    assert runtime._managed_control_authority is None


@pytest.mark.asyncio
async def test_binding_cannot_overtake_inflight_expert_start(managed, monkeypatch):
    m = managed
    runtime = NexusRuntime(
        port_map=m.runtime.port_map, port_redistribution=m.runtime.port_redistribution,
        services=m.runtime.services, dry_run=False,
    )
    runtime.vpn_registry = m.runtime.vpn_registry
    runtime.connection_executor = m.executor
    runtime._connection_tracer_for_region = m.runtime._connection_tracer_for_region
    monkeypatch.setattr("nexus.runtime.ProxyListener", lambda **_: SimpleNamespace(
        start=AsyncMock(), stop=AsyncMock()))
    entered, finish = asyncio.Event(), asyncio.Event()
    original = m.executor.connect

    async def connect(endpoint, *, owner=None):
        await original(endpoint, owner=owner)
        entered.set()
        await finish.wait()

    monkeypatch.setattr(m.executor, "connect", connect)
    start = asyncio.create_task(runtime.start_service("a"))
    try:
        await bounded(entered.wait())
        with pytest.raises(RuntimeError, match="lifecycle operation"):
            RuntimeServiceAdapter(runtime, "bound-file-hash")
        assert runtime._managed_control_authority is None
        assert not runtime.active_service_ids
    finally:
        finish.set()
        await bounded(start)
    adapter = RuntimeServiceAdapter(runtime, "bound-file-hash")
    assert adapter.active_service_ids == {"a"}
    await bounded(runtime.stop())
