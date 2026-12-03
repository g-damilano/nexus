"""Offline queue lifecycle tests. Event handshakes, no sockets or VPN execution."""
import asyncio

import pytest

from nexus.controllers.base_controller import BaseController
from nexus.controllers.connection_controller import ConnectionController
from nexus.controllers.transaction_controller import TransactionController
from nexus.proxy.proxy_listener import ProxyListener
from nexus.utilities.vpn_registry import VPNRegistry
from nexus.utils.async_tools import AsyncQueue, QueueClosed, QueuePolicy


async def bounded(awaitable):
    return await asyncio.wait_for(awaitable, 2)


class Tracer:
    async def start(self):
        pass


def owner_for(kind, tmp_path, monkeypatch):
    policy = QueuePolicy(max_size=1, concurrency=1, backpressure="block")
    if kind == "listener":
        owner = ProxyListener(controller=object(), dry_run=True, queue_policy=policy)
        return owner, owner.on_request_received, owner.stop, owner.start
    cls = TransactionController if kind == "transaction" else ConnectionController
    monkeypatch.setattr(cls, "queue_policy", policy)
    if kind == "transaction":
        owner = cls(transaction_executor=object(), transaction_tracer=Tracer())
        submit = owner.receive_wrapped_transaction
    else:
        owner = cls(
            region="synthetic", vpn_registry=VPNRegistry(regions_dir=tmp_path),
            connection_executor=object(), connection_tracer=Tracer(),
            rotation_interval=0, endpoint_ids=(),
        )
        submit = owner.queue_transaction
    return owner, submit, owner.shutdown, owner.restart


def observe_admission(queue, monkeypatch):
    queued, blocked = asyncio.Event(), asyncio.Event()
    original = queue.put

    async def put(item):
        if item[0]["id"] == "blocked":
            blocked.set()
        accepted = await original(item)
        if item[0]["id"] == "queued":
            queued.set()
        return accepted

    monkeypatch.setattr(queue, "put", put)
    return queued, blocked


@pytest.mark.asyncio
async def test_queue_close_wakes_blocked_put_without_accepting_it():
    queue = AsyncQueue(QueuePolicy(1, 1))
    assert await queue.put("accepted")
    entered = asyncio.Event()

    async def blocked_put():
        entered.set()
        return await queue.put("not accepted")

    producer = asyncio.create_task(blocked_put())
    await bounded(entered.wait())
    queue.close()
    with pytest.raises(QueueClosed):
        await bounded(producer)
    assert queue.take_pending() == ["accepted"]
    await bounded(queue.join())
    queue.reopen()
    assert await queue.put("new")
    assert await bounded(queue.get()) == "new"
    queue.task_done()
    await bounded(queue.join())


@pytest.mark.asyncio
@pytest.mark.parametrize("close", [False, True])
async def test_waiting_get_releases_semaphore_on_cancel_or_close(close):
    queue = AsyncQueue(QueuePolicy(1, 1))
    entered = asyncio.Event()

    async def get():
        entered.set()
        return await queue.get()

    consumer = asyncio.create_task(get())
    await bounded(entered.wait())
    if close:
        queue.close()
        with pytest.raises(QueueClosed):
            await bounded(consumer)
        queue.reopen()
    else:
        consumer.cancel()
        with pytest.raises(asyncio.CancelledError):
            await bounded(consumer)
    await queue.put("slot still usable")
    assert await bounded(queue.get()) == "slot still usable"
    queue.task_done()
    await bounded(queue.join())


@pytest.mark.asyncio
async def test_close_drains_and_refuses_reopen_with_unfinished_work():
    queue = AsyncQueue(QueuePolicy(2, 1))
    await queue.put("first")
    await queue.put("second")
    queue.close()
    with pytest.raises(RuntimeError, match="unfinished"):
        queue.reopen()
    assert await bounded(queue.get()) == "first"
    queue.task_done()
    assert await bounded(queue.get()) == "second"
    queue.task_done()
    with pytest.raises(QueueClosed):
        await bounded(queue.get())
    await bounded(queue.join())
    queue.reopen()


@pytest.mark.asyncio
async def test_cancelled_blocked_producer_never_creates_phantom_work():
    queue = AsyncQueue(QueuePolicy(1, 1))
    await queue.put("first")
    entered = asyncio.Event()

    async def put():
        entered.set()
        await queue.put("cancelled")

    producer = asyncio.create_task(put())
    await bounded(entered.wait())
    producer.cancel()
    with pytest.raises(asyncio.CancelledError):
        await bounded(producer)
    assert await queue.get() == "first"
    queue.task_done()
    await bounded(queue.join())
    assert queue.empty()


@pytest.mark.asyncio
async def test_generic_controller_retains_unknown_payloads_without_shape_assumptions():
    owner = BaseController()
    payloads = [object(), {"not": "a future"}, ("arbitrary", "tuple")]
    for payload in payloads:
        assert await owner.submit(payload)
    await bounded(owner.shutdown())
    assert owner.take_unprocessed() == payloads
    assert owner.take_unprocessed() == []
    await bounded(owner._queue.join())
    with pytest.raises(QueueClosed):
        await owner.submit(object())
    await bounded(owner.restart())
    assert await owner.submit("after restart")
    await bounded(owner.shutdown())
    assert owner.take_unprocessed() == ["after restart"]


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "connection", "listener"])
async def test_cancel_settles_inflight_queued_and_blocked_callers_and_restart(
    kind, tmp_path, monkeypatch
):
    owner, submit, stop, restart = owner_for(kind, tmp_path, monkeypatch)
    entered, never = asyncio.Event(), asyncio.Event()

    async def process(payload):
        if payload["id"] == "active":
            entered.set()
            await never.wait()
        return b"ok" if kind == "listener" else payload

    monkeypatch.setattr(owner, "_process" if kind == "listener" else "_process_transaction", process)
    queued, blocked = observe_admission(owner._queue, monkeypatch)
    await owner.start()
    active = asyncio.create_task(submit({"id": "active"}))
    await bounded(entered.wait())
    pending = asyncio.create_task(submit({"id": "queued"}))
    await bounded(queued.wait())
    producer = asyncio.create_task(submit({"id": "blocked"}))
    await bounded(blocked.wait())
    await bounded(stop(timeout=0.5))
    results = await bounded(asyncio.gather(active, pending, producer, return_exceptions=True))
    assert all(isinstance(result, asyncio.CancelledError) for result in results[:2])
    if kind == "listener":
        assert b"503" in results[2]
        assert b"503" in await bounded(submit({"id": "closed"}))
    else:
        assert isinstance(results[2], QueueClosed)
        with pytest.raises(QueueClosed):
            await bounded(submit({"id": "closed"}))
    await bounded(owner._queue.join())
    await bounded(stop(timeout=0.5))  # idempotent, no negative unfinished count
    await bounded(restart())
    assert await bounded(submit({"id": "restart"})) == (
        b"ok" if kind == "listener" else {"id": "restart"}
    )
    await bounded(stop(timeout=0.5))


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "connection", "listener"])
async def test_graceful_shutdown_finishes_accepted_calls_before_stopping(
    kind, tmp_path, monkeypatch
):
    owner, submit, stop, _ = owner_for(kind, tmp_path, monkeypatch)
    entered, release, closed = asyncio.Event(), asyncio.Event(), asyncio.Event()
    seen = []

    async def process(payload):
        seen.append(payload["id"])
        if payload["id"] == "active":
            entered.set()
            await release.wait()
        return b"ok" if kind == "listener" else payload

    monkeypatch.setattr(owner, "_process" if kind == "listener" else "_process_transaction", process)
    original_close = owner._queue.close

    def close():
        original_close()
        closed.set()

    monkeypatch.setattr(owner._queue, "close", close)
    queued, _ = observe_admission(owner._queue, monkeypatch)
    await owner.start()
    active = asyncio.create_task(submit({"id": "active"}))
    await bounded(entered.wait())
    pending = asyncio.create_task(submit({"id": "queued"}))
    await bounded(queued.wait())
    shutdown = asyncio.create_task(stop(graceful=True, timeout=0.5))
    await bounded(closed.wait())
    release.set()
    results = await bounded(asyncio.gather(active, pending))
    await bounded(shutdown)
    assert len(results) == 2
    assert seen == ["active", "queued"]
    await bounded(owner._queue.join())


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "connection", "listener"])
async def test_drain_timeout_falls_back_to_cancel(kind, tmp_path, monkeypatch):
    owner, submit, stop, _ = owner_for(kind, tmp_path, monkeypatch)
    entered, never = asyncio.Event(), asyncio.Event()

    async def process(_):
        entered.set()
        await never.wait()

    monkeypatch.setattr(owner, "_process" if kind == "listener" else "_process_transaction", process)
    await owner.start()
    caller = asyncio.create_task(submit({"id": "active"}))
    await bounded(entered.wait())
    # Include child-task cleanup scheduling in the cooperative cancellation
    # budget; 10ms is below practical Windows timer/scheduler granularity.
    await bounded(stop(graceful=True, timeout=0.1))
    with pytest.raises(asyncio.CancelledError):
        await bounded(caller)
    await bounded(owner._queue.join())
    if kind != "listener":
        assert owner.status()["details"]["drain_timed_out"]


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "connection", "listener"])
async def test_cancelled_queued_caller_is_not_executed(kind, tmp_path, monkeypatch):
    owner, submit, stop, _ = owner_for(kind, tmp_path, monkeypatch)
    entered, release = asyncio.Event(), asyncio.Event()
    seen = []

    async def process(payload):
        seen.append(payload["id"])
        entered.set()
        await release.wait()
        return b"ok" if kind == "listener" else payload

    monkeypatch.setattr(owner, "_process" if kind == "listener" else "_process_transaction", process)
    queued, _ = observe_admission(owner._queue, monkeypatch)
    await owner.start()
    active = asyncio.create_task(submit({"id": "active"}))
    await bounded(entered.wait())
    pending = asyncio.create_task(submit({"id": "queued"}))
    await bounded(queued.wait())
    pending.cancel()
    with pytest.raises(asyncio.CancelledError):
        await bounded(pending)
    release.set()
    await bounded(active)
    await bounded(stop(graceful=True, timeout=0.5))
    assert seen == ["active"]


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "connection", "listener"])
async def test_uncooperative_worker_reports_timeout_but_settles_caller(
    kind, tmp_path, monkeypatch
):
    owner, submit, stop, _ = owner_for(kind, tmp_path, monkeypatch)
    entered, release = asyncio.Event(), asyncio.Event()

    async def process(_):
        entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            await release.wait()
        return b"ok" if kind == "listener" else {}

    monkeypatch.setattr(owner, "_process" if kind == "listener" else "_process_transaction", process)
    await owner.start()
    caller = asyncio.create_task(submit({"id": "active"}))
    await bounded(entered.wait())
    workers = tuple(owner._workers if kind == "listener" else owner._tasks)
    try:
        with pytest.raises(asyncio.TimeoutError, match="workers did not stop"):
            await bounded(stop(timeout=0.01))
        with pytest.raises(asyncio.CancelledError):
            await bounded(caller)
        assert owner._queue.closed
        with pytest.raises((QueueClosed, RuntimeError)):
            await bounded(owner.start())
    finally:
        release.set()
        outcomes = await bounded(asyncio.gather(*workers, return_exceptions=True))
        assert all(isinstance(outcome, asyncio.CancelledError) for outcome in outcomes)
        await bounded(stop(timeout=0.5))


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "connection", "listener"])
async def test_cancelling_graceful_stop_still_settles_callers(kind, tmp_path, monkeypatch):
    owner, submit, stop, _ = owner_for(kind, tmp_path, monkeypatch)
    entered, closed = asyncio.Event(), asyncio.Event()

    async def process(_):
        entered.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(owner, "_process" if kind == "listener" else "_process_transaction", process)
    original_close = owner._queue.close

    def close():
        original_close()
        closed.set()

    monkeypatch.setattr(owner._queue, "close", close)
    await owner.start()
    caller = asyncio.create_task(submit({"id": "active"}))
    await bounded(entered.wait())
    shutdown = asyncio.create_task(stop(graceful=True, timeout=0.5))
    await bounded(closed.wait())
    shutdown.cancel()
    with pytest.raises(asyncio.CancelledError):
        await bounded(shutdown)
    with pytest.raises(asyncio.CancelledError):
        await bounded(caller)
    await bounded(owner._queue.join())
    await bounded(stop(timeout=0.5))


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "connection"])
async def test_concurrent_lazy_start_creates_only_one_worker(kind, tmp_path, monkeypatch):
    owner, submit, stop, _ = owner_for(kind, tmp_path, monkeypatch)
    entered, release, second_entered = asyncio.Event(), asyncio.Event(), asyncio.Event()
    starts = []

    async def tracer_start():
        starts.append(True)
        entered.set()
        await release.wait()

    tracer = owner.transaction_tracer if kind == "transaction" else owner.connection_tracer
    monkeypatch.setattr(tracer, "start", tracer_start)

    async def process(payload):
        return payload

    monkeypatch.setattr(owner, "_process_transaction", process)
    first = asyncio.create_task(submit({"id": "first"}))
    await bounded(entered.wait())

    async def second():
        second_entered.set()
        return await submit({"id": "second"})

    other = asyncio.create_task(second())
    await bounded(second_entered.wait())
    release.set()
    results = await bounded(asyncio.gather(first, other))
    assert starts == [True]
    assert len(owner._tasks) == 1
    assert [result["id"] for result in results] == ["first", "second"]
    await bounded(stop(timeout=0.5))


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "connection", "listener"])
async def test_shutdown_is_bounded_even_when_startup_holds_lifecycle_lock(
    kind, tmp_path, monkeypatch
):
    owner, _, stop, _ = owner_for(kind, tmp_path, monkeypatch)
    entered, release = asyncio.Event(), asyncio.Event()

    async def starting():
        entered.set()
        await release.wait()

    if kind == "listener":
        owner._dry_run = False
        monkeypatch.setattr(owner, "_start_http_server", starting)
    else:
        tracer = owner.transaction_tracer if kind == "transaction" else owner.connection_tracer
        monkeypatch.setattr(tracer, "start", starting)
    startup = asyncio.create_task(owner.start())
    await bounded(entered.wait())
    future = asyncio.get_running_loop().create_future()
    # Explicit envelope, accepted before workers exist.
    assert await owner._queue.put(({"id": "queued"}, future))
    try:
        with pytest.raises(asyncio.TimeoutError):
            await bounded(stop(timeout=0.01))
        assert future.cancelled()
        assert owner._queue.closed
        await bounded(owner._queue.join())
    finally:
        release.set()
        with pytest.raises(QueueClosed):
            await bounded(startup)
        await bounded(stop(timeout=0.5))


@pytest.mark.asyncio
async def test_stopped_listener_rejects_connect_before_any_network_operation():
    from aiohttp import web
    listener = ProxyListener(controller=object(), dry_run=True)
    await bounded(listener.stop())
    with pytest.raises(web.HTTPServiceUnavailable, match="stopped"):
        await bounded(listener._handle_connect(object()))


@pytest.mark.asyncio
async def test_blocked_producers_keep_admission_epoch_across_reopen():
    queue = AsyncQueue(QueuePolicy(1, 1, "block"))
    await queue.put("old accepted")
    entered = [asyncio.Event(), asyncio.Event()]

    async def put(index):
        entered[index].set()
        return await queue.put(f"old blocked {index}")

    producers = [asyncio.create_task(put(index)) for index in range(2)]
    await bounded(asyncio.gather(*(event.wait() for event in entered)))
    queue.close()
    assert queue.take_pending() == ["old accepted"]
    queue.reopen()
    queue.close()
    queue.reopen()
    # Fill the new generation before old producers get scheduled again.
    assert await queue.put("new accepted")
    outcomes = await bounded(asyncio.gather(*producers, return_exceptions=True))
    assert all(isinstance(outcome, QueueClosed) for outcome in outcomes)
    queue.close()
    assert queue.take_pending() == ["new accepted"]
    await bounded(queue.join())


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "connection", "listener"])
async def test_inflight_caller_cancellation_cleans_child_and_reuses_worker(
    kind, tmp_path, monkeypatch
):
    owner, submit, stop, _ = owner_for(kind, tmp_path, monkeypatch)
    entered, finished = asyncio.Event(), asyncio.Event()
    children, effects = [], []

    async def process(payload):
        children.append(asyncio.current_task())
        if payload["id"] == "cancel":
            entered.set()
            try:
                await asyncio.Event().wait()
                effects.append("must not run")
            finally:
                finished.set()
        return b"ok" if kind == "listener" else payload

    monkeypatch.setattr(owner, "_process" if kind == "listener" else "_process_transaction", process)
    await owner.start()
    workers = set(owner._workers if kind == "listener" else owner._tasks)
    caller = asyncio.create_task(submit({"id": "cancel"}))
    try:
        await bounded(entered.wait())
        caller.cancel()
        with pytest.raises(asyncio.CancelledError):
            await bounded(caller)
        await bounded(finished.wait())
        assert await bounded(submit({"id": "next"})) == (
            b"ok" if kind == "listener" else {"id": "next"}
        )
        assert set(owner._workers if kind == "listener" else owner._tasks) == workers
        assert effects == []
        assert all(child.done() for child in children)
        await bounded(owner._queue.join())
    finally:
        await bounded(stop(timeout=0.5))


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "connection", "listener"])
async def test_child_self_cancellation_does_not_retire_worker(kind, tmp_path, monkeypatch):
    owner, submit, stop, _ = owner_for(kind, tmp_path, monkeypatch)

    async def process(payload):
        if payload["id"] == "self-cancel":
            raise asyncio.CancelledError
        return b"ok" if kind == "listener" else payload

    monkeypatch.setattr(owner, "_process" if kind == "listener" else "_process_transaction", process)
    await owner.start()
    workers = set(owner._workers if kind == "listener" else owner._tasks)
    try:
        with pytest.raises(asyncio.CancelledError):
            await bounded(submit({"id": "self-cancel"}))
        assert await bounded(submit({"id": "next"})) == (
            b"ok" if kind == "listener" else {"id": "next"}
        )
        assert set(owner._workers if kind == "listener" else owner._tasks) == workers
        await bounded(owner._queue.join())
    finally:
        await bounded(stop(timeout=0.5))


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "connection", "listener"])
async def test_cancelled_caller_resistant_child_remains_owned_until_cleanup(
    kind, tmp_path, monkeypatch
):
    owner, submit, stop, _ = owner_for(kind, tmp_path, monkeypatch)
    entered, cleaning, release = asyncio.Event(), asyncio.Event(), asyncio.Event()
    children = []

    async def process(_):
        children.append(asyncio.current_task())
        entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            cleaning.set()
            await release.wait()
        return b"ok" if kind == "listener" else {}

    monkeypatch.setattr(owner, "_process" if kind == "listener" else "_process_transaction", process)
    await owner.start()
    workers = tuple(owner._workers if kind == "listener" else owner._tasks)
    caller = asyncio.create_task(submit({"id": "cancel"}))
    try:
        await bounded(entered.wait())
        caller.cancel()
        with pytest.raises(asyncio.CancelledError):
            await bounded(caller)
        await bounded(cleaning.wait())
        for _ in range(2):
            with pytest.raises(asyncio.TimeoutError, match="workers did not stop"):
                await bounded(stop(timeout=0.01))
            assert owner._queue.closed
            assert not children[0].done()
            assert children[0].cancelling() == 1  # Do not interrupt cleanup again.
            with pytest.raises(RuntimeError, match="unfinished"):
                owner._queue.reopen()
    finally:
        release.set()
        await bounded(asyncio.gather(*workers, return_exceptions=True))
        await bounded(stop(timeout=0.5))
    assert all(child.done() for child in children)
    await bounded(owner._queue.join())


@pytest.mark.asyncio
async def test_restart_does_not_reopen_after_a_newer_completed_shutdown():
    stopped, release = asyncio.Event(), asyncio.Event()

    class Controller(BaseController):
        async def shutdown(self, **kwargs):
            await super().shutdown(**kwargs)
            if asyncio.current_task().get_name() == "held-restart":
                stopped.set()
                await release.wait()

        async def start(self):
            # Preserve the derived-controller convention: start owns this lock.
            async with self._lifecycle_lock:
                await super().start()

    owner = Controller()
    restart = asyncio.create_task(owner.restart(), name="held-restart")
    try:
        await bounded(stopped.wait())
        await bounded(owner.shutdown())
        release.set()
        with pytest.raises(QueueClosed, match="newer shutdown"):
            await bounded(restart)
        assert owner._queue.closed
        assert not owner.status()["healthy"]
        # Dynamic shutdown dispatch and a derived start lock remain supported.
        await bounded(owner.restart())
        assert not owner._queue.closed
    finally:
        release.set()
        await bounded(asyncio.gather(restart, return_exceptions=True))
        await bounded(owner.shutdown())


@pytest.mark.asyncio
async def test_restart_cannot_overtake_a_pending_shutdown(monkeypatch):
    owner = BaseController()
    entered = [asyncio.Event(), asyncio.Event()]
    original = owner._shutdown_impl
    calls = 0

    async def teardown(**kwargs):
        nonlocal calls
        index = calls
        calls += 1
        if index < len(entered):
            entered[index].set()
        await original(**kwargs)

    monkeypatch.setattr(owner, "_shutdown_impl", teardown)
    await owner._lifecycle_lock.acquire()
    restart = asyncio.create_task(owner.restart())
    await bounded(entered[0].wait())
    stop = asyncio.create_task(owner.shutdown())
    await bounded(entered[1].wait())
    owner._lifecycle_lock.release()
    outcomes = await bounded(asyncio.gather(restart, stop, return_exceptions=True))
    assert isinstance(outcomes[0], QueueClosed), outcomes
    assert outcomes[1] is None, outcomes
    assert owner._queue.closed
    await bounded(owner.restart())
    await bounded(owner.shutdown())


@pytest.mark.asyncio
async def test_listener_start_cannot_overtake_a_pending_stop(monkeypatch):
    listener = ProxyListener(controller=object(), dry_run=True)
    entered = [asyncio.Event(), asyncio.Event()]
    starting = asyncio.Event()
    original = listener._stop_impl
    calls = 0

    async def teardown(**kwargs):
        nonlocal calls
        index = calls
        calls += 1
        if index < len(entered):
            entered[index].set()
        await original(**kwargs)

    async def start():
        starting.set()
        await listener.start()

    monkeypatch.setattr(listener, "_stop_impl", teardown)
    await listener._lifecycle_lock.acquire()
    first = asyncio.create_task(listener.stop())
    await bounded(entered[0].wait())
    startup = asyncio.create_task(start())
    await bounded(starting.wait())
    second = asyncio.create_task(listener.stop())
    await bounded(entered[1].wait())
    listener._lifecycle_lock.release()
    outcomes = await bounded(asyncio.gather(first, startup, second, return_exceptions=True))
    assert outcomes[0] is None, outcomes
    assert isinstance(outcomes[1], QueueClosed), outcomes
    assert outcomes[2] is None, outcomes
    assert listener._queue.closed
    await bounded(listener.start())
    await bounded(listener.stop())


async def cancellation_checkpoint():
    """Let an already-requested cancellation run, without timing sleeps."""
    reached = asyncio.Event()
    asyncio.get_running_loop().call_soon(reached.set)
    await reached.wait()


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "listener"])
async def test_repeated_stop_cancellation_waits_for_owned_worker_cleanup(
    kind, tmp_path, monkeypatch
):
    owner, submit, stop, _ = owner_for(kind, tmp_path, monkeypatch)
    entered, cleaning, release = asyncio.Event(), asyncio.Event(), asyncio.Event()

    async def process(_):
        entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            cleaning.set()
            await release.wait()

    monkeypatch.setattr(owner, "_process" if kind == "listener" else "_process_transaction", process)
    await owner.start()
    workers = tuple(owner._workers if kind == "listener" else owner._tasks)
    caller = asyncio.create_task(submit({"id": "active"}))
    await bounded(entered.wait())
    shutdown = asyncio.create_task(stop(timeout=0.5))
    try:
        await bounded(cleaning.wait())
        for _ in range(2):
            shutdown.cancel()
            await cancellation_checkpoint()
            assert not shutdown.done()
            assert owner._queue.closed
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await bounded(shutdown)
        assert all(worker.done() for worker in workers)
        with pytest.raises(asyncio.CancelledError):
            await bounded(caller)
        await bounded(owner._queue.join())
    finally:
        release.set()
        await bounded(asyncio.gather(shutdown, caller, *workers, return_exceptions=True))
        await bounded(stop(timeout=0.5))


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "listener"])
async def test_stop_cancellation_during_final_join_still_finishes_cleanup(
    kind, tmp_path, monkeypatch
):
    owner, _, stop, _ = owner_for(kind, tmp_path, monkeypatch)
    entered, release = asyncio.Event(), asyncio.Event()
    original = owner._queue.join

    async def join():
        entered.set()
        await release.wait()
        await original()

    monkeypatch.setattr(owner._queue, "join", join)
    shutdown = asyncio.create_task(stop(timeout=0.5))
    try:
        await bounded(entered.wait())
        shutdown.cancel()
        await cancellation_checkpoint()
        assert not shutdown.done()
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await bounded(shutdown)
        assert owner._queue.closed
    finally:
        release.set()
        await bounded(asyncio.gather(shutdown, return_exceptions=True))
        await bounded(stop(timeout=0.5))


@pytest.mark.asyncio
async def test_listener_stop_cancellation_waits_for_server_cleanup():
    listener = ProxyListener(controller=object(), dry_run=True)
    entered, release, cleaned = asyncio.Event(), asyncio.Event(), asyncio.Event()

    class Runner:
        async def cleanup(self):
            entered.set()
            await release.wait()
            cleaned.set()

    listener._runner = Runner()
    shutdown = asyncio.create_task(listener.stop(timeout=0.5))
    try:
        await bounded(entered.wait())
        shutdown.cancel()
        await cancellation_checkpoint()
        assert not shutdown.done()
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await bounded(shutdown)
        assert cleaned.is_set()
        assert listener._runner is None
        assert listener._queue.closed
        await bounded(listener.start())
    finally:
        release.set()
        await bounded(asyncio.gather(shutdown, return_exceptions=True))
        await bounded(listener.stop(timeout=0.5))


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["transaction", "listener"])
async def test_cancelled_stop_reports_worker_timeout_without_abandoning_ownership(
    kind, tmp_path, monkeypatch
):
    owner, submit, stop, _ = owner_for(kind, tmp_path, monkeypatch)
    entered, cleaning, release = asyncio.Event(), asyncio.Event(), asyncio.Event()

    async def process(_):
        entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            cleaning.set()
            await release.wait()

    monkeypatch.setattr(owner, "_process" if kind == "listener" else "_process_transaction", process)
    await owner.start()
    workers = tuple(owner._workers if kind == "listener" else owner._tasks)
    caller = asyncio.create_task(submit({"id": "active"}))
    await bounded(entered.wait())
    shutdown = asyncio.create_task(stop(timeout=0.1))
    try:
        await bounded(cleaning.wait())
        shutdown.cancel()
        with pytest.raises(asyncio.TimeoutError, match="workers did not stop"):
            await bounded(shutdown)
        assert owner._queue.closed
        assert any(not worker.done() for worker in workers)
        with pytest.raises((QueueClosed, RuntimeError)):
            await bounded(owner.start())
        with pytest.raises(asyncio.CancelledError):
            await bounded(caller)
    finally:
        release.set()
        await bounded(asyncio.gather(shutdown, caller, *workers, return_exceptions=True))
        await bounded(stop(timeout=0.5))
