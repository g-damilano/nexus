"""Async queue helpers shared across Nexus components.

The JSON specification defines queue policies for controllers, executors, and
tracers. The helpers in this module provide a consistent implementation for
queue creation, concurrency limits, and backpressure behaviour.
"""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Literal, Optional

BackpressureMode = Literal["block", "drop", "retry"]


@dataclass(slots=True)
class QueuePolicy:
    """Encapsulate queue sizing and backpressure behaviour."""

    max_size: int
    concurrency: int
    backpressure: BackpressureMode = "block"


class BackpressureRetry(Exception):
    """Signal that the caller should retry submission later."""


class QueueClosed(RuntimeError):
    """Admission is closed; only an explicit owner restart may reopen it."""


def cancel_queued_call(item: tuple[Any, asyncio.Future[Any]]) -> None:
    """Settle the explicit (payload, future) envelope used by request owners.

    Not a generic AsyncQueue payload convention: generic owners must instead
    retain take_pending() results or supply their own settlement callback.
    """
    item[1].cancel()


async def serve_queued_calls(
    queue: AsyncQueue, process: Callable[[Any], Awaitable[Any]]
) -> None:
    """Serve request envelopes without detaching their cancellable processing.

    A cancelled response cancels its child operation, not the reusable worker.
    Worker shutdown waits for child cleanup: cancellation-resistant processing
    remains owned/in-flight so the owner's bounded stop can report a timeout.
    """
    try:
        while True:
            async with queue.worker() as item:
                payload, future = item
                if future.done():
                    continue

                async def execute(value=payload):
                    return await process(value)

                operation = asyncio.create_task(execute(), name=f"{queue.name}-call")

                def cancel_operation(response, child=operation):
                    if response.cancelled() and not child.done() and not child.cancelling():
                        child.cancel()

                future.add_done_callback(cancel_operation)
                try:
                    # Shield keeps worker cancellation distinct from child
                    # cancellation, and prevents repeated teardown cancellation
                    # from abandoning or repeatedly interrupting child cleanup.
                    result = await asyncio.shield(operation)
                except asyncio.CancelledError:
                    future.cancel()
                    cancel_operation(future)
                    while not operation.done():
                        try:
                            await asyncio.shield(operation)
                        except asyncio.CancelledError:
                            continue
                        except Exception:
                            break
                    if not operation.cancelled():
                        operation.exception()  # Retrieve a teardown exception.
                    if asyncio.current_task().cancelling():
                        raise
                except Exception as exc:
                    if not future.done():
                        future.set_exception(exc)
                else:
                    if not future.done():
                        future.set_result(result)
                finally:
                    future.remove_done_callback(cancel_operation)
    except QueueClosed:
        return


class AsyncQueue:
    """Asynchronous queue wrapper enforcing the declared policy."""

    def __init__(self, policy: QueuePolicy, *, name: Optional[str] = None) -> None:
        self.policy = policy
        self.name = name or "queue"
        self._queue: asyncio.Queue[Any] = asyncio.Queue(maxsize=policy.max_size)
        self._semaphore = asyncio.Semaphore(policy.concurrency)
        self._closed = False
        self._changed = asyncio.Event()
        self._outstanding = 0
        self._admission_epoch = 0

    @property
    def closed(self) -> bool:
        return self._closed

    def _notify(self) -> None:
        self._changed.set()
        self._changed = asyncio.Event()

    def close(self) -> None:
        """Reject/wake producers; consumers may still drain accepted items."""
        if not self._closed:
            self._admission_epoch += 1
        self._closed = True
        self._notify()

    def reopen(self) -> None:
        """Reopen only after all accepted work has been accounted for."""
        if self._outstanding:
            raise RuntimeError(f"Queue {self.name} still has unfinished work")
        self._closed = False
        self._notify()

    def take_pending(self) -> list[Any]:
        """Remove and account for queued items, returning them to the owner.

        Does not touch in-flight work or infer payload shape. The owner must
        retain returned generic payloads or settle their request futures.
        """
        if not self._closed:
            raise RuntimeError("Close admission before taking pending work")
        items = []
        while not self._queue.empty():
            items.append(self._queue.get_nowait())
            self._queue.task_done()
            self._outstanding -= 1
        self._notify()
        return items

    async def put(self, item: Any) -> bool:
        """Insert an item respecting the policy.

        Returns ``True`` when the item was accepted and ``False`` if it was
        dropped due to a ``drop`` backpressure policy. A blocked submission
        belongs to its entry epoch; close/reopen cannot revive that submission.
        """

        epoch = self._admission_epoch
        while True:
            if self._closed or epoch != self._admission_epoch:
                raise QueueClosed(f"Queue {self.name} is closed")
            changed = self._changed
            try:
                self._queue.put_nowait(item)
            except asyncio.QueueFull:
                if self.policy.backpressure == "drop":
                    return False
                if self.policy.backpressure == "retry":
                    raise BackpressureRetry(
                        f"Queue {self.name} at capacity, retry advised"
                    )
                await changed.wait()
            else:
                self._outstanding += 1
                self._notify()
                return True

    async def get(self) -> Any:
        """Retrieve an item, acquiring a concurrency slot."""

        await self._semaphore.acquire()
        try:
            while True:
                changed = self._changed
                try:
                    item = self._queue.get_nowait()
                except asyncio.QueueEmpty:
                    if self._closed:
                        raise QueueClosed(f"Queue {self.name} is drained")
                    await changed.wait()
                else:
                    self._notify()
                    return item
        except BaseException:
            # Cancellation while waiting for an item must not consume a slot.
            self._semaphore.release()
            raise

    def task_done(self) -> None:
        """Inform the underlying queue and release concurrency."""

        self._queue.task_done()
        self._outstanding -= 1
        self._semaphore.release()
        self._notify()

    @asynccontextmanager
    async def worker(self):
        """Context manager to operate on one queued task safely."""

        item = await self.get()
        try:
            yield item
        finally:
            self.task_done()

    def qsize(self) -> int:
        return self._queue.qsize()

    def empty(self) -> bool:
        return self._queue.empty()

    def full(self) -> bool:
        return self._queue.full()

    async def join(self) -> None:
        await self._queue.join()
