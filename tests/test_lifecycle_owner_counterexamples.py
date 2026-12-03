"""Independent lifecycle review; synthetic executor calls, no network/processes."""
import asyncio
from types import SimpleNamespace

import pytest

from nexus.executors.connection_executor import ConnectionExecutor
from nexus.utilities.vpn_registry import EndpointInfo


@pytest.mark.asyncio
@pytest.mark.parametrize("scoped", [True, False])
async def test_executor_shutdown_waits_for_operations_not_unrelated_caller_lifetime(
    tmp_path, monkeypatch, scoped
):
    """A caller can handle request cancellation and remain alive for other work."""
    executor = ConnectionExecutor(
        dry_run=False,
        credentials_store=SimpleNamespace(
            get_credentials=lambda _: ("synthetic", "synthetic")
        ),
        state_path=tmp_path / "synthetic-state.json",
    )
    endpoint = EndpointInfo("review:a", "review", tmp_path / "a.ovpn", "synthetic")
    endpoint.ovpn_path.write_text("# never executed\n", encoding="utf-8")
    owner = executor.register_owner("review-shutdown", 1) if scoped else None
    entered, operation_finished = asyncio.Event(), asyncio.Event()
    caller_finish = asyncio.Event()
    terminated = []

    async def spawn(endpoint, credentials):
        ready = asyncio.get_running_loop().create_future()
        ready.set_result(None)
        return SimpleNamespace(
            process=SimpleNamespace(returncode=None), ready=ready
        )

    async def terminate(endpoint_id, connection):
        connection.process.returncode = 0
        terminated.append(connection)

    async def execute(transaction, endpoint):
        entered.set()
        await asyncio.Event().wait()

    async def caller():
        try:
            await executor.perform_connection({}, endpoint, owner=owner)
        except asyncio.CancelledError:
            # The admitted operation has unwound; the caller is not owned by
            # the executor and can have a longer unrelated lifetime.
            operation_finished.set()
        await caller_finish.wait()

    monkeypatch.setattr(executor, "_spawn_openvpn", spawn)
    monkeypatch.setattr(executor, "_terminate_connection", terminate)
    monkeypatch.setattr(executor, "_execute_connection", execute)
    request = asyncio.create_task(caller())
    shutdown = None
    try:
        await asyncio.wait_for(entered.wait(), 2)
        shutdown = asyncio.create_task(executor.shutdown())
        await asyncio.wait_for(operation_finished.wait(), 2)
        assert executor._active_pins == {}
        assert executor._ownership_tasks == {}
        if scoped:
            assert executor._owners[owner].tasks == {}
        done, _ = await asyncio.wait({shutdown}, timeout=0.1)
        assert shutdown in done, (
            "shutdown is waiting for an unrelated caller after its admitted "
            "operation has unwound"
        )
        assert terminated
        assert not request.done()
    finally:
        caller_finish.set()
        tasks = [request] + ([shutdown] if shutdown is not None else [])
        await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), 2)


@pytest.mark.asyncio
async def test_retry_close_owner_retries_failed_physical_cleanup(tmp_path, monkeypatch):
    """A transient terminate failure must not erase cleanup responsibility."""
    executor = ConnectionExecutor(dry_run=True, state_path=tmp_path / "state.json")
    endpoint = EndpointInfo("review:a", "review", tmp_path / "a.ovpn", "synthetic")
    owner = executor.register_owner("review-cleanup-retry", 1)
    await executor.connect(endpoint, owner=owner)
    connection = SimpleNamespace(process=SimpleNamespace(returncode=None))
    executor._connections[endpoint.endpoint_id] = connection
    attempts = []

    async def terminate(endpoint_id, connection):
        attempts.append(endpoint_id)
        if len(attempts) == 1:
            raise OSError("synthetic transient terminate failure")
        connection.process.returncode = 0

    monkeypatch.setattr(executor, "_terminate_connection", terminate)
    try:
        with pytest.raises(OSError, match="synthetic transient terminate failure"):
            await executor.close_owner(owner, drain_timeout=0)
        assert endpoint.endpoint_id in executor._connections
        assert executor._owners[owner].claims == set()
        assert executor._owners[owner].pending_releases == {endpoint.endpoint_id}
        await executor.close_owner(owner, drain_timeout=0)
        assert attempts == [endpoint.endpoint_id, endpoint.endpoint_id], (
            "Retry marked owner closed without retrying its failed teardown"
        )
        assert executor._connections == {}
        assert executor._owners[owner].pending_releases == set()
        assert executor._owners[owner].closed
    finally:
        await asyncio.wait_for(executor.shutdown(), 2)


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", ["request", "cancelled_connect"])
@pytest.mark.parametrize("concurrent_close", [False, True])
async def test_final_unpin_cleanup_failure_remains_owned_for_close_retry(
    tmp_path, monkeypatch, operation, concurrent_close
):
    executor = ConnectionExecutor(
        dry_run=False, state_path=tmp_path / "state.json",
        credentials_store=SimpleNamespace(
            get_credentials=lambda _: ("synthetic", "synthetic")
        ),
    )
    endpoint = EndpointInfo("review:a", "review", tmp_path / "a.ovpn", "synthetic")
    endpoint.ovpn_path.write_text("# never executed\n", encoding="utf-8")
    owner = executor.register_owner("review-final-cleanup", 1)
    spawned, cleanup_entered, finish_cleanup = (
        asyncio.Event(), asyncio.Event(), asyncio.Event()
    )
    attempts, terminated = [], []

    async def spawn(endpoint, credentials):
        ready = asyncio.get_running_loop().create_future()
        if operation == "request":
            ready.set_result(None)
        spawned.set()
        return SimpleNamespace(process=SimpleNamespace(returncode=None), ready=ready)

    async def execute(transaction, endpoint):
        result = await executor.release_endpoint(owner, endpoint.endpoint_id)
        assert result.retained == (endpoint.endpoint_id,)
        assert executor._owners[owner].claims == set()
        return {"status": "success"}

    async def terminate(endpoint_id, connection):
        attempts.append(endpoint_id)
        if len(attempts) == 1:
            cleanup_entered.set()
            await finish_cleanup.wait()
            raise OSError("synthetic final-unpin teardown failure")
        connection.process.returncode = 0
        terminated.append(connection)

    monkeypatch.setattr(executor, "_spawn_openvpn", spawn)
    monkeypatch.setattr(executor, "_execute_connection", execute)
    monkeypatch.setattr(executor, "_terminate_connection", terminate)
    call = (
        executor.perform_connection({}, endpoint, owner=owner)
        if operation == "request" else executor.connect(endpoint, owner=owner)
    )
    task = asyncio.create_task(call)
    close = None
    try:
        await asyncio.wait_for(spawned.wait(), 2)
        if operation == "cancelled_connect":
            task.cancel()
        await asyncio.wait_for(cleanup_entered.wait(), 2)
        assert executor._owners[owner].idle.is_set()
        assert executor._owners[owner].claims == set()
        assert executor._active_pins == {}
        if concurrent_close:
            close = asyncio.create_task(executor.close_owner(owner, drain_timeout=0))
            await asyncio.sleep(0)  # Close must wait for the held endpoint lock.
            assert not close.done(), "Owner close skipped its in-progress final cleanup"
        finish_cleanup.set()
        with pytest.raises(OSError, match="synthetic final-unpin teardown failure"):
            await asyncio.wait_for(task, 2)
        if close is None:
            close = asyncio.create_task(executor.close_owner(owner, drain_timeout=0))
        await asyncio.wait_for(close, 2)
        assert attempts == [endpoint.endpoint_id, endpoint.endpoint_id]
        assert len(terminated) == 1
        assert executor._connections == {}
        assert executor._owners[owner].pending_releases == set()
        assert executor._owners[owner].closed
    finally:
        finish_cleanup.set()
        tasks = [task] + ([close] if close is not None else [])
        await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), 2)
        await asyncio.wait_for(executor.shutdown(), 2)


@pytest.mark.asyncio
async def test_cancelled_close_retries_cleanup_after_waiting_for_endpoint_lock(
    tmp_path, monkeypatch
):
    executor = ConnectionExecutor(dry_run=True, state_path=tmp_path / "state.json")
    endpoint = EndpointInfo("review:a", "review", tmp_path / "a.ovpn", "synthetic")
    owner = executor.register_owner("review-cancelled-cleanup", 1)
    await executor.connect(endpoint, owner=owner)
    connection = SimpleNamespace(process=SimpleNamespace(returncode=None))
    executor._connections[endpoint.endpoint_id] = connection
    entered = asyncio.Event()
    terminated = []
    original_release = executor._release_unused

    async def release(endpoint_id):
        entered.set()
        return await original_release(endpoint_id)

    async def terminate(endpoint_id, connection):
        connection.process.returncode = 0
        terminated.append(connection)

    monkeypatch.setattr(executor, "_release_unused", release)
    monkeypatch.setattr(executor, "_terminate_connection", terminate)
    lock = executor._lock_for(endpoint.endpoint_id)
    await lock.acquire()
    close = asyncio.create_task(executor.close_owner(owner, drain_timeout=0))
    try:
        await asyncio.wait_for(entered.wait(), 2)
        close.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(close, 2)
        assert executor._owners[owner].claims == set()
        assert executor._owners[owner].pending_releases == {endpoint.endpoint_id}
        assert terminated == []
        lock.release()
        await asyncio.wait_for(executor.close_owner(owner, drain_timeout=0), 2)
        assert terminated == [connection]
        assert executor._connections == {}
        assert executor._owners[owner].pending_releases == set()
        assert executor._owners[owner].closed
    finally:
        if lock.locked():
            lock.release()
        if not close.done():
            close.cancel()
        await asyncio.gather(close, return_exceptions=True)
        await asyncio.wait_for(executor.shutdown(), 2)


@pytest.mark.asyncio
async def test_retained_shared_release_clears_pending_cleanup_without_keeping_claim(
    tmp_path, monkeypatch
):
    executor = ConnectionExecutor(dry_run=True, state_path=tmp_path / "state.json")
    endpoint = EndpointInfo("review:a", "review", tmp_path / "a.ovpn", "synthetic")
    a = executor.register_owner("review-a", 1)
    b = executor.register_owner("review-b", 1)
    await executor.connect(endpoint, owner=a)
    await executor.connect(endpoint, owner=b)
    connection = SimpleNamespace(process=SimpleNamespace(returncode=None))
    executor._connections[endpoint.endpoint_id] = connection
    terminated = []

    async def terminate(endpoint_id, connection):
        connection.process.returncode = 0
        terminated.append(connection)

    monkeypatch.setattr(executor, "_terminate_connection", terminate)
    try:
        result = await executor.release_endpoint(a, endpoint.endpoint_id)
        assert result.retained == (endpoint.endpoint_id,)
        assert executor._owners[a].claims == set()
        assert executor._owners[a].pending_releases == set()
        await executor.close_owner(a, drain_timeout=0)
        assert terminated == []
        result = await executor.close_owner(b, drain_timeout=0)
        assert result.released == (endpoint.endpoint_id,)
        assert terminated == [connection]
        assert executor._connections == {}
    finally:
        await asyncio.wait_for(executor.shutdown(), 2)
