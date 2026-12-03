"""Executor ownership only: fake processes/requests, no sockets or subprocesses."""
import asyncio
from types import SimpleNamespace

import pytest

from nexus.executors.connection_executor import ConnectionExecutor, OwnerToken
from nexus.utilities.vpn_registry import EndpointInfo
from nexus.utils.policies import RetryPolicy


@pytest.fixture
def rig(tmp_path, monkeypatch):
    endpoint = EndpointInfo("north:a", "north", tmp_path / "a.ovpn", "synthetic")
    endpoint.ovpn_path.write_text("# never executed\n")
    executor = ConnectionExecutor(
        dry_run=False,
        credentials_store=SimpleNamespace(get_credentials=lambda _: ("synthetic", "synthetic")),
        state_path=tmp_path / "state.json",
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
    return executor, endpoint, spawned, terminated


@pytest.mark.asyncio
async def test_overlapping_owners_share_spawn_and_close_independently(rig, monkeypatch):
    executor, endpoint, spawned, terminated = rig
    a = executor.register_owner("a", 1)
    b = executor.register_owner("b", 1)
    await asyncio.gather(executor.connect(endpoint, owner=a), executor.connect(endpoint, owner=b))
    entered, finish = asyncio.Event(), asyncio.Event()

    async def request(transaction, endpoint):
        entered.set()
        await finish.wait()
        return {"status": "success"}

    monkeypatch.setattr(executor, "_execute_connection", request)
    task = asyncio.create_task(executor.perform_connection({}, endpoint, owner=b))
    await entered.wait()
    result = await executor.close_owner(a, drain_timeout=1)
    assert result.retained == (endpoint.endpoint_id,)
    assert len(spawned) == 1
    assert terminated == []
    with pytest.raises(RuntimeError, match="closing or closed"):
        await executor.connect(endpoint, owner=a)
    with pytest.raises(RuntimeError, match="closing or closed"):
        await executor.perform_connection({}, endpoint, owner=a)
    finish.set()
    assert (await task)["status"] == "success"
    assert terminated == []
    result = await executor.close_owner(b, drain_timeout=1)
    assert result.released == (endpoint.endpoint_id,)
    assert terminated == spawned
    assert executor._active_pins == {}
    assert executor._ownership_tasks == {}


@pytest.mark.asyncio
async def test_release_claim_does_not_terminate_inflight_request(rig, monkeypatch):
    executor, endpoint, spawned, terminated = rig
    owner = executor.register_owner("a", 1)
    entered, finish = asyncio.Event(), asyncio.Event()

    async def request(transaction, endpoint):
        entered.set()
        await finish.wait()
        return {"status": "success"}

    monkeypatch.setattr(executor, "_execute_connection", request)
    task = asyncio.create_task(executor.perform_connection({}, endpoint, owner=owner))
    await entered.wait()
    assert (await executor.release_endpoint(owner, endpoint.endpoint_id)).retained
    assert terminated == []
    finish.set()
    await task
    assert terminated == spawned
    assert executor._active_pins == {}


@pytest.mark.asyncio
async def test_pins_span_all_executor_retries(rig, monkeypatch):
    executor, endpoint, spawned, terminated = rig
    owner = executor.register_owner("a", 1)
    executor.retry_policy = RetryPolicy(attempts=2)
    calls = 0

    async def request(transaction, endpoint):
        nonlocal calls
        calls += 1
        assert executor._active_pins[endpoint.endpoint_id] >= 1
        await executor.release_endpoint(owner, endpoint.endpoint_id)
        assert terminated == []
        if calls == 1:
            raise RuntimeError("synthetic upstream failure")
        return {"status": "success"}

    monkeypatch.setattr(executor, "_execute_connection", request)
    await executor.perform_connection({}, endpoint, owner=owner)
    assert calls == 2
    assert len(spawned) == 1
    assert terminated == spawned
    assert executor._active_pins == {}


@pytest.mark.asyncio
async def test_failed_request_retains_claim_but_unwinds_pin(rig, monkeypatch):
    executor, endpoint, spawned, terminated = rig
    owner = executor.register_owner("a", 1)

    async def fail(transaction, endpoint):
        raise RuntimeError("synthetic upstream failure")

    monkeypatch.setattr(executor, "_execute_connection", fail)
    with pytest.raises(Exception):
        await executor.perform_connection({}, endpoint, owner=owner)
    assert executor._active_pins == {}
    assert terminated == []
    await executor.release_endpoint(owner, endpoint.endpoint_id)
    assert terminated == spawned


@pytest.mark.asyncio
async def test_cancelled_request_unwinds_pins_without_harming_other_owner(rig, monkeypatch):
    executor, endpoint, _, terminated = rig
    a, b = executor.register_owner("a", 1), executor.register_owner("b", 1)
    await executor.connect(endpoint, owner=b)
    entered = asyncio.Event()

    async def request(transaction, endpoint):
        entered.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(executor, "_execute_connection", request)
    task = asyncio.create_task(executor.perform_connection({}, endpoint, owner=a))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert executor._active_pins == {}
    assert executor._owners[a].tasks == {}
    await executor.close_owner(a, drain_timeout=0)
    assert terminated == []
    await executor.close_owner(b, drain_timeout=0)
    assert len(terminated) == 1


@pytest.mark.asyncio
async def test_close_timeout_cancels_only_its_own_requests(rig, monkeypatch):
    executor, endpoint, _, terminated = rig
    a, b = executor.register_owner("a", 1), executor.register_owner("b", 1)
    entered = {a: asyncio.Event(), b: asyncio.Event()}
    finish = asyncio.Event()

    async def request(transaction, endpoint):
        entered[transaction["trusted_test_owner"]].set()
        await finish.wait()
        return {"status": "success"}

    monkeypatch.setattr(executor, "_execute_connection", request)
    tasks = {
        owner: asyncio.create_task(executor.perform_connection(
            {"trusted_test_owner": owner}, endpoint, owner=owner
        )) for owner in (a, b)
    }
    await asyncio.gather(*(event.wait() for event in entered.values()))
    await executor.close_owner(a, drain_timeout=0)
    with pytest.raises(asyncio.CancelledError):
        await tasks[a]
    assert not tasks[b].done()
    assert terminated == []
    finish.set()
    await tasks[b]
    await executor.close_owner(b, drain_timeout=0)
    assert len(terminated) == 1


@pytest.mark.asyncio
async def test_close_waits_for_operation_not_unrelated_caller_lifetime(rig, monkeypatch):
    executor, endpoint, _, terminated = rig
    owner = executor.register_owner("a", 1)
    entered, finish, caller_finish = asyncio.Event(), asyncio.Event(), asyncio.Event()

    async def request(transaction, endpoint):
        entered.set()
        await finish.wait()
        return {"status": "success"}

    async def caller():
        await executor.perform_connection({}, endpoint, owner=owner)
        await caller_finish.wait()

    monkeypatch.setattr(executor, "_execute_connection", request)
    task = asyncio.create_task(caller())
    await entered.wait()
    close = asyncio.create_task(executor.close_owner(owner, drain_timeout=1))
    finish.set()
    await close
    assert not task.done()
    assert len(terminated) == 1
    caller_finish.set()
    await task


@pytest.mark.asyncio
async def test_cancelled_startup_releases_unclaimed_process(rig, monkeypatch):
    executor, endpoint, spawned, terminated = rig
    owner = executor.register_owner("a", 1)
    entered = asyncio.Event()
    original = executor._spawn_openvpn

    async def spawn(endpoint, credentials):
        connection = await original(endpoint, credentials)
        connection.ready = asyncio.get_running_loop().create_future()
        entered.set()
        return connection

    monkeypatch.setattr(executor, "_spawn_openvpn", spawn)
    task = asyncio.create_task(executor.connect(endpoint, owner=owner))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert terminated == spawned
    assert executor._connections == {}
    assert executor._active_pins == {}
    assert executor._owners[owner].claims == set()


@pytest.mark.asyncio
async def test_failed_startup_unwinds_ownership(rig, monkeypatch):
    executor, endpoint, _, _ = rig
    owner = executor.register_owner("a", 1)

    async def fail(endpoint, credentials):
        raise RuntimeError("synthetic spawn failure")

    monkeypatch.setattr(executor, "_spawn_openvpn", fail)
    with pytest.raises(RuntimeError, match="synthetic spawn failure"):
        await executor.connect(endpoint, owner=owner)
    assert executor._owners[owner].claims == set()
    assert executor._active_pins == {}
    await executor.close_owner(owner, drain_timeout=0)


@pytest.mark.asyncio
async def test_generation_tokens_are_executor_local_and_never_resurrect(rig):
    executor, endpoint, spawned, terminated = rig
    old = executor.register_owner("a", 1)
    with pytest.raises(RuntimeError, match="previous service generation"):
        executor.register_owner("a", 2)
    await executor.connect(endpoint, owner=old)
    await executor.close_owner(old, drain_timeout=0)
    current = executor.register_owner("a", 2)
    await executor.connect(endpoint, owner=current)
    await executor.close_owner(old, drain_timeout=0)
    assert len(terminated) == 1
    with pytest.raises(RuntimeError):
        await executor.connect(endpoint, owner=old)
    with pytest.raises(ValueError, match="Unknown owner"):
        await executor.connect(endpoint, owner=OwnerToken())
    await executor.close_owner(current, drain_timeout=0)
    assert terminated == spawned


@pytest.mark.asyncio
async def test_transaction_metadata_does_not_supply_owner(rig):
    executor, endpoint, _, terminated = rig
    owner = executor.register_owner("a", 1)
    await executor.close_owner(owner, drain_timeout=0)
    await executor.perform_connection(
        {"owner": owner, "wrap_metadata": {"owner": owner}}, endpoint
    )
    assert endpoint.endpoint_id in executor._legacy_claims
    assert terminated == []
    await executor.disconnect(endpoint)
    assert len(terminated) == 1


@pytest.mark.asyncio
async def test_legacy_connect_disconnect_behavior_and_mixed_protection(rig):
    executor, endpoint, spawned, terminated = rig
    await executor.connect(endpoint)
    await executor.connect(endpoint)
    assert len(spawned) == 1
    await executor.disconnect(endpoint)
    assert terminated == spawned
    owner = executor.register_owner("a", 1)
    await executor.connect(endpoint)
    await executor.connect(endpoint, owner=owner)
    await executor.disconnect(endpoint)
    assert len(terminated) == 1
    await executor.close_owner(owner, drain_timeout=0)
    assert terminated == spawned


@pytest.mark.asyncio
async def test_scoped_release_preserves_legacy_claim(rig):
    executor, endpoint, _, terminated = rig
    owner = executor.register_owner("a", 1)
    await executor.connect(endpoint)
    await executor.connect(endpoint, owner=owner)
    assert (await executor.close_owner(owner, drain_timeout=0)).retained
    assert terminated == []
    await executor.disconnect(endpoint)
    assert len(terminated) == 1


@pytest.mark.asyncio
async def test_legacy_disconnect_preserves_scoped_pin_without_claim(rig, monkeypatch):
    executor, endpoint, _, terminated = rig
    owner = executor.register_owner("a", 1)
    entered, finish = asyncio.Event(), asyncio.Event()

    async def request(transaction, endpoint):
        await executor.release_endpoint(owner, endpoint.endpoint_id)
        entered.set()
        await finish.wait()
        return {"status": "success"}

    monkeypatch.setattr(executor, "_execute_connection", request)
    task = asyncio.create_task(executor.perform_connection({}, endpoint, owner=owner))
    await entered.wait()
    await executor.disconnect(endpoint)
    assert terminated == []
    finish.set()
    await task
    assert len(terminated) == 1


@pytest.mark.asyncio
async def test_dry_run_still_validates_owner_without_spawning(rig):
    executor, endpoint, spawned, terminated = rig
    executor.set_dry_run(True)
    owner = executor.register_owner("a", 1)
    await executor.connect(endpoint, owner=owner)
    await executor.perform_connection({}, endpoint, owner=owner)
    await executor.close_owner(owner, drain_timeout=0)
    with pytest.raises(RuntimeError):
        await executor.perform_connection({}, endpoint, owner=owner)
    assert spawned == terminated == []
    assert executor._active_pins == {}


@pytest.mark.asyncio
async def test_shutdown_closes_owners_and_resources(rig, monkeypatch):
    executor, endpoint, spawned, terminated = rig
    owner = executor.register_owner("a", 1)
    entered = asyncio.Event()

    async def request(transaction, endpoint):
        entered.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(executor, "_execute_connection", request)
    task = asyncio.create_task(executor.perform_connection({}, endpoint, owner=owner))
    await entered.wait()
    await executor.shutdown()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert terminated == spawned
    assert executor._connections == {}
    assert executor._active_pins == {}
    with pytest.raises(RuntimeError):
        await executor.connect(endpoint, owner=owner)
    restarted = executor.register_owner("a", 2)
    await executor.connect(endpoint)
    await executor.connect(endpoint, owner=restarted)
    await executor.disconnect(endpoint)
    await executor.close_owner(restarted, drain_timeout=0)
    assert terminated == spawned


@pytest.mark.asyncio
async def test_closing_gate_rejects_new_work_while_existing_request_drains(rig, monkeypatch):
    executor, endpoint, _, _ = rig
    owner = executor.register_owner("a", 1)
    entered, finish = asyncio.Event(), asyncio.Event()

    async def request(transaction, endpoint):
        entered.set()
        await finish.wait()
        return {"status": "success"}

    monkeypatch.setattr(executor, "_execute_connection", request)
    task = asyncio.create_task(executor.perform_connection({}, endpoint, owner=owner))
    await entered.wait()
    close = asyncio.create_task(executor.close_owner(owner, drain_timeout=1))
    await asyncio.sleep(0)  # Yield once so close reaches its drain wait.
    with pytest.raises(RuntimeError, match="closing or closed"):
        await executor.perform_connection({}, endpoint, owner=owner)
    finish.set()
    await task
    await close


@pytest.mark.asyncio
async def test_startup_cancellation_preserves_other_waiting_owner(rig, monkeypatch):
    executor, endpoint, spawned, terminated = rig
    a, b = executor.register_owner("a", 1), executor.register_owner("b", 1)
    entered = asyncio.Event()
    original = executor._spawn_openvpn

    async def spawn(endpoint, credentials):
        connection = await original(endpoint, credentials)
        connection.ready = asyncio.get_running_loop().create_future()
        entered.set()
        return connection

    monkeypatch.setattr(executor, "_spawn_openvpn", spawn)
    first = asyncio.create_task(executor.connect(endpoint, owner=a))
    await entered.wait()
    second = asyncio.create_task(executor.connect(endpoint, owner=b))
    await asyncio.sleep(0)  # B has pinned the endpoint before waiting for its lock.
    first.cancel()
    spawned[0].ready.set_result(None)
    with pytest.raises(asyncio.CancelledError):
        await first
    await second
    assert len(spawned) == 1
    assert terminated == []
    await executor.close_owner(a, drain_timeout=0)
    assert terminated == []
    await executor.close_owner(b, drain_timeout=0)
    assert terminated == spawned


@pytest.mark.asyncio
async def test_cancellation_during_final_teardown_does_not_orphan_process(rig, monkeypatch):
    executor, endpoint, spawned, terminated = rig
    owner = executor.register_owner("a", 1)
    await executor.connect(endpoint, owner=owner)
    entered, finish = asyncio.Event(), asyncio.Event()
    original = executor._terminate_connection

    async def terminate(endpoint_id, connection):
        entered.set()
        await finish.wait()
        await original(endpoint_id, connection)

    monkeypatch.setattr(executor, "_terminate_connection", terminate)
    task = asyncio.create_task(executor.close_owner(owner, drain_timeout=0))
    await entered.wait()
    task.cancel()
    finish.set()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert terminated == spawned
    assert executor._connections == {}
    await executor.close_owner(owner, drain_timeout=0)
    assert executor._owners[owner].closed


@pytest.mark.asyncio
async def test_exclusive_release_is_idempotent_and_allows_later_reacquisition(rig):
    executor, endpoint, spawned, terminated = rig
    owner = executor.register_owner("a", 1)
    await executor.connect(endpoint, owner=owner)
    result = await executor.release_endpoint(owner, endpoint.endpoint_id)
    assert result.released == (endpoint.endpoint_id,)
    await executor.release_endpoint(owner, endpoint.endpoint_id)
    assert len(terminated) == 1
    await executor.connect(endpoint, owner=owner)
    assert len(spawned) == 2
    await executor.close_owner(owner, drain_timeout=0)
    assert terminated == spawned


@pytest.mark.asyncio
@pytest.mark.parametrize("finish_retry", [True, False])
async def test_admitted_retry_drains_without_reopening_public_admission(
    rig, monkeypatch, finish_retry
):
    executor, endpoint, spawned, terminated = rig
    executor.retry_policy = RetryPolicy(attempts=2)
    owner = executor.register_owner("retry-drain", 1)
    entered, retry, draining = asyncio.Event(), asyncio.Event(), asyncio.Event()
    retried, finish = asyncio.Event(), asyncio.Event()
    calls = 0
    original_wait = executor._owners[owner].idle.wait

    async def observe_drain():
        draining.set()
        return await original_wait()

    async def request(transaction, endpoint):
        nonlocal calls
        calls += 1
        if calls == 1:
            entered.set()
            await retry.wait()
            raise RuntimeError("synthetic transient failure")
        # Internal retries reuse the outer pin rather than opening admission.
        assert executor._active_pins == {endpoint.endpoint_id: 1}
        assert executor._owners[owner].tasks[asyncio.current_task()] == 1
        # Even this already-admitted task cannot start another public operation.
        with pytest.raises(RuntimeError, match="closing or closed"):
            await executor.connect(endpoint, owner=owner)
        with pytest.raises(RuntimeError, match="closing or closed"):
            await executor.perform_connection({}, endpoint, owner=owner)
        assert executor._active_pins == {endpoint.endpoint_id: 1}
        retried.set()
        await finish.wait()
        return {"status": "success"}

    monkeypatch.setattr(executor._owners[owner].idle, "wait", observe_drain)
    monkeypatch.setattr(executor, "_execute_connection", request)
    task = asyncio.create_task(executor.perform_connection({}, endpoint, owner=owner))
    close = None
    try:
        await asyncio.wait_for(entered.wait(), 2)
        close = asyncio.create_task(executor.close_owner(owner, drain_timeout=1))
        await asyncio.wait_for(draining.wait(), 2)
        retry.set()
        await asyncio.wait_for(retried.wait(), 2)
        assert terminated == []
        if finish_retry:
            finish.set()
            assert (await asyncio.wait_for(task, 2))["status"] == "success"
        else:
            with pytest.raises(asyncio.CancelledError):
                await asyncio.wait_for(task, 2)
        await asyncio.wait_for(close, 2)
        assert calls == 2
        assert terminated == spawned
        assert executor._active_pins == {}
        assert executor._owners[owner].tasks == {}
    finally:
        finish.set()
        retry.set()
        tasks = [task] + ([close] if close is not None else [])
        for pending in tasks:
            if not pending.done():
                pending.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
