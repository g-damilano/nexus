"""Async queue helpers shared across Nexus components.

The JSON specification defines queue policies for controllers, executors, and
tracers. The helpers in this module provide a consistent implementation for
queue creation, concurrency limits, and backpressure behaviour.
"""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Literal, Optional

BackpressureMode = Literal["block", "drop", "retry"]


@dataclass(slots=True)
class QueuePolicy:
    """Encapsulate queue sizing and backpressure behaviour."""

    max_size: int
    concurrency: int
    backpressure: BackpressureMode = "block"


class BackpressureRetry(Exception):
    """Signal that the caller should retry submission later."""


class AsyncQueue:
    """Asynchronous queue wrapper enforcing the declared policy."""

    def __init__(self, policy: QueuePolicy, *, name: Optional[str] = None) -> None:
        self.policy = policy
        self.name = name or "queue"
        self._queue: asyncio.Queue[Any] = asyncio.Queue(maxsize=policy.max_size)
        self._semaphore = asyncio.Semaphore(policy.concurrency)

    async def put(self, item: Any) -> bool:
        """Insert an item respecting the policy.

        Returns ``True`` when the item was accepted and ``False`` if it was
        dropped due to a ``drop`` backpressure policy.
        """

        try:
            self._queue.put_nowait(item)
        except asyncio.QueueFull:
            if self.policy.backpressure == "drop":
                return False
            if self.policy.backpressure == "retry":
                raise BackpressureRetry(
                    f"Queue {self.name} at capacity, retry advised"
                )
            await self._queue.put(item)
        return True

    async def get(self) -> Any:
        """Retrieve an item, acquiring a concurrency slot."""

        await self._semaphore.acquire()
        item = await self._queue.get()
        return item

    def task_done(self) -> None:
        """Inform the underlying queue and release concurrency."""

        self._queue.task_done()
        self._semaphore.release()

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
