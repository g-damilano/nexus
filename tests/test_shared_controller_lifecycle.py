"""Shared-controller integration using fake VPN processes and request gates only."""
import asyncio
from collections import defaultdict
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from nexus.controllers.connection_controller import ConnectionController
from nexus.executors.connection_executor import ConnectionExecutor
from nexus.proxy.proxy_controller import ProxyController
from nexus.runtime import NexusRuntime
from nexus.runtime_config import ServiceConfig
from nexus.utilities.vpn_registry import EndpointInfo, VPNRegistry
from nexus.utils.async_tools import QueueClosed, QueuePolicy


async def bounded(awaitable):
    return await asyncio.wait_for(awaitable, 2)


@pytest.fixture
def rig(tmp_path, monkeypatch):
    registry = VPNRegistry(regions_dir=tmp_path, port_region_map={18080: "north", 18081: "north"})
    endpoints = [
        EndpointInfo("north:a", "north", tmp_path / "a.ovpn", "synthetic.invalid"),
        EndpointInfo("north:unselected", "north", tmp_path / "b.ovpn", "synthetic.invalid",
                     current_score=100),
    ]
    for endpoint in endpoints:
        endpoint.ovpn_path.write_text("# synthetic only\n")
    registry._endpoint_index = {e.endpoint_id: e for e in endpoints}
    registry._endpoints = defaultdict(list, north=endpoints)
    executor = ConnectionExecutor(
        dry_run=False, state_path=tmp_path / "state.json",
        credentials_store=SimpleNamespace(get_credentials=lambda _: ("synthetic", "synthetic")),
    )
    spawned, terminated = [], []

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

    monkeypatch.setattr(executor, "_spawn_openvpn", spawn)
    monkeypatch.setattr(executor, "_terminate_connection", terminate)
    monkeypatch.setattr(executor, "_execute_connection", execute)

    def controller(name):
        return ConnectionController(
            region="north", vpn_registry=registry, connection_executor=executor,
            connection_tracer=SimpleNamespace(start=AsyncMock(), record_connection_status=AsyncMock()),
            rotation_interval=0, endpoint_ids=("north:a",), service_id=name,
            config_revision=2, dry_run=False,
        )
    return SimpleNamespace(
        registry=registry, executor=executor, endpoint=endpoints[0], outside=endpoints[1],
        spawned=spawned, terminated=terminated, controller=controller,
    )


@pytest.mark.asyncio
async def test_stopping_one_controller_retains_other_inflight_owner(rig, monkeypatch):
    a, b = rig.controller("a"), rig.controller("b")
    await a.warm_endpoint(rig.endpoint)
    await b.warm_endpoint(rig.endpoint)
    entered, finish = asyncio.Event(), asyncio.Event()

    async def execute(transaction, endpoint):
        entered.set()
        await finish.wait()
        return {"status": "success"}

    monkeypatch.setattr(rig.executor, "_execute_connection", execute)
    request = asyncio.create_task(b.queue_transaction({"transaction_id": "b"}))
    await bounded(entered.wait())
    await bounded(a.shutdown())
    assert a._owner_token is None
    assert a.status()["details"]["endpoint_release"]["retained"] == ["north:a"]
    assert not request.done()
    assert not rig.terminated
    finish.set()
    assert (await bounded(request))["status"] == "success"
    await bounded(b.shutdown())
    assert len(rig.spawned) == len(rig.terminated) == 1


@pytest.mark.asyncio
async def test_stop_settles_owned_queue_and_restart_uses_fresh_capability(rig, monkeypatch):
    monkeypatch.setattr(ConnectionController, "queue_policy", QueuePolicy(1, 1, "block"))
    a, b = rig.controller("a"), rig.controller("b")
    await a.warm_endpoint(rig.endpoint)
    await b.warm_endpoint(rig.endpoint)
    token = a._owner_token
    entered, queued, blocked = asyncio.Event(), asyncio.Event(), asyncio.Event()
    original_put = a._queue.put

    async def put(item):
        if item[0]["transaction_id"] == "blocked":
            blocked.set()
        result = await original_put(item)
        if item[0]["transaction_id"] == "queued":
            queued.set()
        return result

    async def execute(transaction, endpoint):
        if transaction["transaction_id"] == "active":
            entered.set()
            await asyncio.Event().wait()
        return {"status": "success"}

    monkeypatch.setattr(a._queue, "put", put)
    monkeypatch.setattr(rig.executor, "_execute_connection", execute)
    active = asyncio.create_task(a.queue_transaction({"transaction_id": "active"}))
    await bounded(entered.wait())
    pending = asyncio.create_task(a.queue_transaction({"transaction_id": "queued"}))
    await bounded(queued.wait())
    producer = asyncio.create_task(a.queue_transaction({"transaction_id": "blocked"}))
    await bounded(blocked.wait())
    await bounded(a.shutdown(timeout=.2))
    results = await bounded(asyncio.gather(active, pending, producer, return_exceptions=True))
    assert all(isinstance(result, asyncio.CancelledError) for result in results[:2])
    assert isinstance(results[2], QueueClosed)
    assert not rig.terminated
    with pytest.raises(QueueClosed):
        await a.queue_transaction({})
    await bounded(a.restart())
    assert a._owner_token is not token
    with pytest.raises(RuntimeError, match="closing or closed"):
        await rig.executor.connect(rig.endpoint, owner=token)
    assert (await bounded(a.queue_transaction({"transaction_id": "new"})))["status"] == "success"
    assert (await bounded(b.queue_transaction({"transaction_id": "b"})))["status"] == "success"
    await bounded(a.shutdown())
    assert not rig.terminated
    await bounded(b.shutdown())
    assert len(rig.terminated) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("shared", [False, True])
async def test_scoped_recovery_never_physically_resets_another_owner(rig, shared):
    a = rig.controller("a")
    await a.warm_endpoint(rig.endpoint)
    b = rig.controller("b") if shared else None
    if b:
        await b.warm_endpoint(rig.endpoint)
    await a.restart_or_swap_endpoint(rig.endpoint)
    recovery = a.status()["details"]["endpoint_recovery"]
    assert recovery["disposition"] == ("retained" if shared else "released")
    assert len(rig.terminated) == (0 if shared else 1)
    assert (await bounded(a.queue_transaction({})))["status"] == "success"
    assert len(rig.spawned) == (1 if shared else 2)
    await bounded(a.shutdown())
    if b:
        assert not rig.terminated
        await bounded(b.shutdown())
    assert len(rig.terminated) == len(rig.spawned)


@pytest.mark.asyncio
async def test_incomplete_worker_stop_retains_claim_until_cleanup_retry(rig, monkeypatch):
    a = rig.controller("a")
    await a.warm_endpoint(rig.endpoint)
    token = a._owner_token
    entered, cancelled, finish = asyncio.Event(), asyncio.Event(), asyncio.Event()

    async def execute(transaction, endpoint):
        entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            cancelled.set()
            await finish.wait()
        return {"status": "success"}

    monkeypatch.setattr(rig.executor, "_execute_connection", execute)
    task = asyncio.create_task(a.queue_transaction({}))
    await bounded(entered.wait())
    try:
        with pytest.raises(asyncio.TimeoutError):
            await bounded(a.shutdown(timeout=.02))
        await bounded(cancelled.wait())
        assert a._owner_token is token
        assert rig.executor._owners[token].claims == {"north:a"}
        assert not rig.terminated
    finally:
        finish.set()
        await asyncio.gather(task, return_exceptions=True)
        await bounded(a.shutdown(timeout=.5))
    assert a._owner_token is None
    assert len(rig.terminated) == 1


@pytest.mark.asyncio
async def test_graceful_stop_drains_existing_work_but_rejects_new_requests(rig, monkeypatch):
    a = rig.controller("a")
    entered, finish, closed = asyncio.Event(), asyncio.Event(), asyncio.Event()

    async def execute(transaction, endpoint):
        entered.set()
        await finish.wait()
        return {"status": "success"}

    original_close = a._queue.close
    def close():
        original_close()
        closed.set()
    monkeypatch.setattr(a._queue, "close", close)
    monkeypatch.setattr(rig.executor, "_execute_connection", execute)
    request = asyncio.create_task(a.queue_transaction({}))
    await bounded(entered.wait())
    stop = asyncio.create_task(a.shutdown(graceful=True, timeout=.5))
    await bounded(closed.wait())
    with pytest.raises(QueueClosed):
        await a.queue_transaction({})
    finish.set()
    assert (await bounded(request))["status"] == "success"
    await bounded(stop)
    assert len(rig.terminated) == 1


@pytest.mark.asyncio
async def test_unselected_warmup_and_metadata_cannot_grant_ownership(rig):
    a, b = rig.controller("a"), rig.controller("b")
    with pytest.raises(ValueError, match="membership"):
        await a.warm_endpoint(rig.outside)
    await b.warm_endpoint(rig.endpoint)
    result = await bounded(a.queue_transaction({
        "service_id": "b", "config_revision": 999, "owner": b._owner_token,
    }))
    assert result["endpoint"] == "north:a"
    assert rig.executor._owners[a._owner_token].service_id == "a"
    assert rig.executor._owners[a._owner_token].config_revision == 2
    assert rig.executor._legacy_claims == set()
    await bounded(a.shutdown())
    assert not rig.terminated
    await bounded(b.shutdown())


def test_runtime_redistribution_shares_one_explicit_controller(rig):
    services = {
        18080: ServiceConfig("a", ("north:a", "north:unselected")),
        18081: ServiceConfig("b", ("north:a",)),
    }
    runtime = NexusRuntime(port_map={18080: "north", 18081: "north"},
                           port_redistribution={18080: [18081]}, services=services)
    runtime.vpn_registry = rig.registry
    runtime.connection_executor = rig.executor
    first = runtime._create_proxy_controller(18080)
    second = runtime._create_proxy_controller(18081)
    routed = first._connection_controller_for_transaction({"proxy_port_route": 18081})
    direct = second._connection_controller_for_transaction({"proxy_port_route": 18081})
    assert routed is direct
    assert routed.service_id == "b"
    assert routed.endpoint_ids == ("north:a",)


def test_shared_cache_rejects_a_stale_service_generation(rig):
    cache = {}
    first = ProxyController(vpn_registry=rig.registry, connection_executor=rig.executor,
                            services={18080: ServiceConfig("a", ("north:a",))},
                            service_controllers=cache, ingress_port=18080)
    first._connection_controller_for_transaction({"proxy_port_route": 18080})
    second = ProxyController(vpn_registry=rig.registry, connection_executor=rig.executor,
                             services={18080: ServiceConfig("a", ("north:a",), desired_revision=2)},
                             service_controllers=cache, ingress_port=18080)
    with pytest.raises(RuntimeError, match="generation"):
        second._connection_controller_for_transaction({"proxy_port_route": 18080})


@pytest.mark.asyncio
async def test_runtime_does_not_release_executor_after_failed_listener_stop(rig):
    runtime = NexusRuntime(port_map={18080: "north"})
    runtime._started = True
    runtime._listeners = {18080: SimpleNamespace(stop=AsyncMock(side_effect=RuntimeError("synthetic")))}
    runtime.connection_executor = SimpleNamespace(shutdown=AsyncMock())
    with pytest.raises(RuntimeError, match="Listener shutdown incomplete"):
        await runtime.stop()
    runtime.connection_executor.shutdown.assert_not_awaited()
    assert runtime._started


@pytest.mark.asyncio
async def test_runtime_warmup_and_dispatch_use_same_service_capabilities(rig, monkeypatch):
    runtime = NexusRuntime(
        port_map={18080: "north", 18081: "north"}, port_redistribution={},
        services={18080: ServiceConfig("a", ("north:a",)),
                  18081: ServiceConfig("b", ("north:a",))}, dry_run=False,
    )
    runtime.vpn_registry = rig.registry
    runtime.connection_executor = rig.executor
    for method in ("run_dns_diagnostics", "run_leak_test", "run_latency_test"):
        monkeypatch.setattr(rig.executor, method, AsyncMock(return_value={"success": False}))
    warmed, dispatched = [], []
    original = rig.executor.connect

    async def connect(endpoint, *, owner=None):
        warmed.append(owner)
        await original(endpoint, owner=owner)

    async def execute(transaction, endpoint):
        dispatched.append(next(
            token for token, state in rig.executor._owners.items()
            if asyncio.current_task() in state.tasks
        ))
        return {"status": "success"}

    monkeypatch.setattr(rig.executor, "connect", connect)
    monkeypatch.setattr(rig.executor, "_execute_connection", execute)
    await bounded(runtime._warm_initial_connections())
    a, b = (runtime._service_connection_controllers[name] for name in ("a", "b"))
    for controller in (a, b):
        controller.connection_tracer = SimpleNamespace(
            start=AsyncMock(), record_connection_status=AsyncMock())
        controller.rotation_interval = 0
        await bounded(controller.queue_transaction({}))
    assert warmed == dispatched == [a._owner_token, b._owner_token]
    assert len(set(warmed)) == 2
    assert rig.executor._legacy_claims == set()
    assert len(rig.spawned) == 1
    await bounded(a.shutdown())
    assert not rig.terminated
    await bounded(b.shutdown())


@pytest.mark.asyncio
async def test_runtime_stop_deduplicates_shared_controllers(rig, monkeypatch):
    runtime = NexusRuntime(port_map={18080: "north", 18081: "north"})
    a = rig.controller("a")
    await a.warm_endpoint(rig.endpoint)
    shutdown = AsyncMock(wraps=a.shutdown)
    monkeypatch.setattr(a, "shutdown", shutdown)
    runtime._started = True
    runtime.connection_executor = rig.executor
    runtime._service_connection_controllers = {"a": a}
    runtime._controllers = {
        port: SimpleNamespace(
            transaction_controller=SimpleNamespace(shutdown=AsyncMock()),
            connection_controllers={"shared": a},
        ) for port in (18080, 18081)
    }
    runtime._listeners = {
        port: SimpleNamespace(stop=AsyncMock()) for port in (18080, 18081)
    }
    await bounded(runtime.stop())
    shutdown.assert_awaited_once()
    assert len(rig.terminated) == 1
    assert not runtime._started
    assert runtime._service_connection_controllers == {}


@pytest.mark.asyncio
async def test_legacy_disconnect_retains_explicit_service_claim(rig):
    await rig.executor.connect(rig.endpoint)
    owned = rig.controller("scoped")
    await owned.warm_endpoint(rig.endpoint)
    legacy = ConnectionController(
        region="north", vpn_registry=rig.registry, connection_executor=rig.executor,
        rotation_interval=0,
    )
    await legacy.restart_or_swap_endpoint(rig.endpoint)
    assert not rig.terminated
    assert (await bounded(owned.queue_transaction({})))["status"] == "success"
    await bounded(owned.shutdown())
    await bounded(legacy.shutdown())
    assert len(rig.terminated) == 1


@pytest.mark.asyncio
async def test_failed_owner_teardown_can_be_retried_by_controller(rig, monkeypatch):
    a = rig.controller("a")
    await a.warm_endpoint(rig.endpoint)
    token = a._owner_token
    original = rig.executor._terminate_connection
    calls = 0

    async def terminate(endpoint_id, connection):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("synthetic termination failure")
        await original(endpoint_id, connection)

    monkeypatch.setattr(rig.executor, "_terminate_connection", terminate)
    with pytest.raises(RuntimeError, match="synthetic termination failure"):
        await bounded(a.shutdown())
    assert a._owner_token is token
    assert rig.executor._connections
    await bounded(a.shutdown())
    assert a._owner_token is None
    assert calls == 2
    assert rig.executor._connections == {}


@pytest.mark.asyncio
async def test_cancelled_controller_stop_finishes_owned_teardown_before_propagation(rig, monkeypatch):
    a = rig.controller("a")
    await a.warm_endpoint(rig.endpoint)
    entered, finish = asyncio.Event(), asyncio.Event()
    original = rig.executor._terminate_connection

    async def terminate(endpoint_id, connection):
        entered.set()
        await finish.wait()
        await original(endpoint_id, connection)

    monkeypatch.setattr(rig.executor, "_terminate_connection", terminate)
    stop = asyncio.create_task(a.shutdown(timeout=.5))
    await bounded(entered.wait())
    stop.cancel()
    assert a._owner_token is not None
    finish.set()
    with pytest.raises(asyncio.CancelledError):
        await bounded(stop)
    assert a._owner_token is None
    assert len(rig.terminated) == 1


@pytest.mark.asyncio
async def test_cancelled_runtime_start_rolls_back_owned_warmup_and_can_retry(rig, monkeypatch):
    listeners = []
    class Listener:
        def __init__(self, **kwargs):
            self.stopped = False
            listeners.append(self)
        async def start(self):
            pass
        async def stop(self):
            self.stopped = True

    monkeypatch.setattr("nexus.runtime.ProxyListener", Listener)
    runtime = NexusRuntime(
        port_map={18080: "north"}, port_redistribution={}, dry_run=False,
        services={18080: ServiceConfig("a", ("north:a",))},
    )
    runtime.vpn_registry = rig.registry
    runtime.connection_executor = rig.executor
    entered = asyncio.Event()

    async def diagnostics(endpoint):
        entered.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(rig.executor, "run_dns_diagnostics", diagnostics)
    for name in ("run_leak_test", "run_latency_test"):
        monkeypatch.setattr(rig.executor, name, AsyncMock(return_value={"skipped": True}))
    start = asyncio.create_task(runtime.start())
    await bounded(entered.wait())
    token = runtime._service_connection_controllers["a"]._owner_token
    start.cancel()
    with pytest.raises(asyncio.CancelledError):
        await bounded(start)
    assert all(listener.stopped for listener in listeners)
    assert runtime._controllers == runtime._listeners == {}
    assert not runtime._started
    assert rig.executor._owners[token].closed
    assert len(rig.terminated) == 1
    monkeypatch.setattr(rig.executor, "run_dns_diagnostics", AsyncMock(return_value={"success": False}))
    await bounded(runtime.start())
    assert runtime._service_connection_controllers["a"]._owner_token is not token
    assert runtime._started
    await bounded(runtime.stop())
    assert len(rig.spawned) == len(rig.terminated) == 2


@pytest.mark.asyncio
async def test_failed_start_rollback_retains_references_until_explicit_stop_retry(rig, monkeypatch):
    listeners = []
    class Listener:
        def __init__(self, **kwargs):
            self.calls = 0
            listeners.append(self)
        async def start(self):
            pass
        async def stop(self):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("synthetic stop failure")

    monkeypatch.setattr("nexus.runtime.ProxyListener", Listener)
    runtime = NexusRuntime(port_map={18080: "north"})
    monkeypatch.setattr(runtime, "_warm_initial_connections", AsyncMock(side_effect=RuntimeError("synthetic startup")))
    with pytest.raises(RuntimeError, match="Listener shutdown incomplete"):
        await bounded(runtime.start())
    assert not runtime._started
    assert runtime._listeners
    with pytest.raises(RuntimeError, match="cleanup is incomplete"):
        await bounded(runtime.start())
    assert len(listeners) == 1
    await bounded(runtime.stop())
    assert runtime._controllers == runtime._listeners == {}


@pytest.mark.asyncio
async def test_direct_and_redistributed_dispatch_share_one_generation(rig, monkeypatch):
    runtime = NexusRuntime(
        port_map={18080: "north", 18081: "north"}, port_redistribution={18080: [18081]},
        services={18080: ServiceConfig("a", ("north:a", "north:unselected")),
                  18081: ServiceConfig("b", ("north:a",))},
    )
    runtime.vpn_registry = rig.registry
    runtime.connection_executor = rig.executor
    proxies = [runtime._create_proxy_controller(port) for port in (18080, 18081)]
    controllers = [
        proxy._connection_controller_for_transaction({"proxy_port_route": 18081})
        for proxy in proxies
    ]
    controller = controllers[0]
    controller.rotation_interval = 0
    controller.connection_tracer = SimpleNamespace(start=AsyncMock(), record_connection_status=AsyncMock())
    entered, finish, admitted = asyncio.Event(), asyncio.Event(), asyncio.Event()
    calls = 0
    submissions = 0
    original_put = controller._queue.put

    async def put(item):
        nonlocal submissions
        result = await original_put(item)
        submissions += 1
        if submissions == 2:
            admitted.set()
        return result

    async def execute(transaction, endpoint):
        nonlocal calls
        calls += 1
        entered.set()
        await finish.wait()
        return {"status": "success", "endpoint": endpoint.endpoint_id}

    monkeypatch.setattr(rig.executor, "_execute_connection", execute)
    monkeypatch.setattr(controller._queue, "put", put)
    tasks = [asyncio.create_task(item.queue_transaction({})) for item in controllers]
    await bounded(entered.wait())
    await bounded(admitted.wait())
    assert controllers[0] is controllers[1]
    assert len(rig.spawned) == 1
    assert len([state for state in rig.executor._owners.values() if not state.closed]) == 1
    finish.set()
    assert all(result["endpoint"] == "north:a" for result in await bounded(asyncio.gather(*tasks)))
    await bounded(controller.shutdown())
    assert len(rig.terminated) == 1


@pytest.mark.asyncio
async def test_metrics_start_failure_and_failed_rollback_cannot_look_started(rig, monkeypatch):
    class Listener:
        def __init__(self, **kwargs):
            self.calls = 0
        async def start(self):
            pass
        async def stop(self):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("synthetic listener stop failure")

    class Metrics:
        def __init__(self, *args, **kwargs):
            pass
        async def start_http_server(self):
            raise RuntimeError("synthetic metrics startup failure")
        async def stop(self):
            pass

    monkeypatch.setattr("nexus.runtime.ProxyListener", Listener)
    monkeypatch.setattr("nexus.runtime.MetricsServer", Metrics)
    runtime = NexusRuntime(port_map={18080: "north"}, enable_metrics_server=True)
    with pytest.raises(RuntimeError, match="Listener shutdown incomplete"):
        await bounded(runtime.start())
    assert not runtime._started
    with pytest.raises(RuntimeError, match="cleanup is incomplete"):
        await bounded(runtime.start())
    await bounded(runtime.stop())
    assert not runtime._cleanup_incomplete
