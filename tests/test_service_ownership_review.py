"""Additional-agent lifecycle counterexamples; event-driven, fake VPN processes."""
import asyncio
from types import SimpleNamespace

import pytest

from nexus.controllers.connection_controller import ConnectionController
from nexus.controllers.transaction_controller import TransactionController
from nexus.executors.connection_executor import ConnectionExecutor
from nexus.proxy.proxy_listener import ProxyListener
from nexus.utilities.vpn_registry import EndpointInfo
from nexus.utils.async_tools import AsyncQueue, QueueClosed, QueuePolicy
from nexus.utils.policies import RetryPolicy


async def bounded(awaitable):
    return await asyncio.wait_for(awaitable, 2)


@pytest.mark.asyncio
async def test_blocked_old_producer_cannot_cross_immediate_close_reopen():
    queue = AsyncQueue(QueuePolicy(1, 1, "block"))
    await queue.put("old accepted")
    entered = asyncio.Event()

    async def producer():
        entered.set()
        return await queue.put("old blocked")

    task = asyncio.create_task(producer())
    await bounded(entered.wait())
    # No scheduling opportunity is required by the public close/reopen API.
    queue.close()
    assert queue.take_pending() == ["old accepted"]
    queue.reopen()
    outcome = (await bounded(asyncio.gather(task, return_exceptions=True)))[0]
    queue.close()
    remaining = queue.take_pending()
    await bounded(queue.join())
    assert isinstance(outcome, QueueClosed), (
        "A producer from the closed generation was accepted after reopening",
        outcome, remaining,
    )


@pytest.fixture
def executor_rig(tmp_path, monkeypatch):
    endpoint = EndpointInfo("east:a", "east", tmp_path / "a.ovpn", "synthetic")
    endpoint.ovpn_path.write_text("# fake; never executed\n", encoding="utf-8")
    executor = ConnectionExecutor(
        dry_run=False,
        credentials_store=SimpleNamespace(get_credentials=lambda _: ("synthetic", "synthetic")),
        state_path=tmp_path / "executor-state.json",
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

    monkeypatch.setattr(executor, "_spawn_openvpn", spawn)
    monkeypatch.setattr(executor, "_terminate_connection", terminate)
    return executor, endpoint, spawned, terminated


@pytest.mark.asyncio
async def test_graceful_owner_close_allows_admitted_request_retry(executor_rig, monkeypatch):
    executor, endpoint, spawned, terminated = executor_rig
    executor.retry_policy = RetryPolicy(attempts=2, delay_seconds=0)
    owner = executor.register_owner("review", 1)
    entered, retry, draining = asyncio.Event(), asyncio.Event(), asyncio.Event()
    calls = []

    async def execute(transaction, endpoint):
        calls.append(endpoint.endpoint_id)
        if len(calls) == 1:
            entered.set()
            await retry.wait()
            raise RuntimeError("synthetic transient failure")
        return {"status": "success", "endpoint": endpoint.endpoint_id}

    idle = executor._owners[owner].idle
    original_wait = idle.wait

    async def observe_drain():
        draining.set()
        return await original_wait()

    monkeypatch.setattr(executor, "_execute_connection", execute)
    monkeypatch.setattr(idle, "wait", observe_drain)
    request = asyncio.create_task(executor.perform_connection({}, endpoint, owner=owner))
    await bounded(entered.wait())
    close = asyncio.create_task(executor.close_owner(owner, drain_timeout=1))
    await bounded(draining.wait())
    try:
        # New operations must still be rejected while this admitted request drains.
        with pytest.raises(RuntimeError, match="closing or closed"):
            await executor.connect(endpoint, owner=owner)
        retry.set()
        result = (await bounded(asyncio.gather(request, return_exceptions=True)))[0]
        await bounded(close)
        # Preserve the executor's established response normalization, including
        # headers; admission repair must not remove that legacy contract.
        assert result == {
            "status": "success", "endpoint": endpoint.endpoint_id, "headers": {},
        }, result
        assert calls == [endpoint.endpoint_id, endpoint.endpoint_id]
        assert terminated == spawned
        assert executor._active_pins == {}
    finally:
        retry.set()
        for task in (request, close):
            if not task.done():
                task.cancel()
        await bounded(asyncio.gather(request, close, return_exceptions=True))
        await bounded(executor.shutdown())


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["connection", "transaction", "listener"])
async def test_cancelled_inflight_caller_does_not_continue_processing(kind, monkeypatch):
    class Tracer:
        async def start(self):
            pass

    if kind == "connection":
        controller = ConnectionController(
            region="synthetic", vpn_registry=SimpleNamespace(get_endpoints=lambda _: []),
            connection_executor=object(), connection_tracer=Tracer(), rotation_interval=0,
        )
        submit, stop = controller.queue_transaction, controller.shutdown
    elif kind == "transaction":
        controller = TransactionController(
            transaction_executor=object(), transaction_tracer=Tracer(),
        )
        submit, stop = controller.receive_wrapped_transaction, controller.shutdown
    else:
        controller = ProxyListener(controller=object(), dry_run=True)
        submit, stop = controller.on_request_received, controller.stop
    entered, release, finished = asyncio.Event(), asyncio.Event(), asyncio.Event()
    side_effects = []

    async def process(payload):
        try:
            entered.set()
            await release.wait()
            side_effects.append("continued after caller cancellation")
            return b"ok" if kind == "listener" else {}
        finally:
            finished.set()

    monkeypatch.setattr(
        controller, "_process" if kind == "listener" else "_process_transaction", process,
    )
    await controller.start()
    caller = asyncio.create_task(submit({"transaction_id": "cancelled-review"}))
    try:
        await bounded(entered.wait())
        caller.cancel()
        with pytest.raises(asyncio.CancelledError):
            await bounded(caller)
        release.set()
        await bounded(finished.wait())
    finally:
        release.set()
        await bounded(stop(timeout=0.5))
        await bounded(asyncio.gather(caller, return_exceptions=True))
    assert side_effects == [], side_effects
