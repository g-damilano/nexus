"""Base controller implementation providing shared async utilities."""
from __future__ import annotations

import asyncio
import contextlib
from asyncio import Task
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, Optional

from nexus.logger import Logger, get_logger
from nexus.utils.async_tools import AsyncQueue, BackpressureRetry, QueuePolicy
from nexus.utils.policies import RetryPolicy
from nexus.utils.structured_error import StructuredError, build_structured_error

Retryable = Callable[[], Awaitable[Any]]


@dataclass(slots=True)
class ControllerState:
    name: str
    healthy: bool = True
    details: Dict[str, Any] = field(default_factory=dict)


class BaseController:
    """Provides shared async utilities and lifecycle helpers."""

    queue_policy: QueuePolicy

    def __init__(
        self,
        *,
        name: Optional[str] = None,
        queue_policy: Optional[QueuePolicy] = None,
        retry_policy: Optional[RetryPolicy] = None,
        dry_run: bool = True,
        logger: Optional[Logger] = None,
    ) -> None:
        self.name = name or self.__class__.__name__
        self.queue_policy = queue_policy or QueuePolicy(max_size=100, concurrency=5)
        self.retry_policy = retry_policy or RetryPolicy()
        self._queue = AsyncQueue(self.queue_policy, name=self.name)
        self._tasks: set[Task[Any]] = set()
        self._state = ControllerState(name=self.name)
        self._status_lock = asyncio.Lock()
        self._dry_run = dry_run
        self.logger = logger or get_logger(self.name, dry_run=dry_run)

    @property
    def dry_run(self) -> bool:
        return self._dry_run

    def set_dry_run(self, value: bool) -> None:
        self._dry_run = value
        self.logger.set_dry_run(value)

    async def start(self) -> None:
        """Derived controllers should spawn background tasks here."""

    async def shutdown(self) -> None:
        """Cancel background tasks and drain the queue."""

        for task in list(self._tasks):
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self._tasks.clear()
        await self._queue.join()
        async with self._status_lock:
            self._state.healthy = False
            self._state.details["shutdown"] = True
        self.logger.info("Controller shutdown complete")

    async def restart(self) -> None:
        """Default restart implementation: shutdown then start."""

        await self.shutdown()
        async with self._status_lock:
            self._state.healthy = True
            self._state.details.pop("shutdown", None)
        await self.start()
        self.logger.info("Controller restarted")

    def status(self) -> Dict[str, Any]:
        """Return the most recent controller status snapshot."""

        return {
            "name": self._state.name,
            "healthy": self._state.healthy,
            "details": dict(self._state.details),
            "queue_depth": self._queue.qsize(),
            "dry_run": self._dry_run,
        }

    async def submit(self, payload: Any) -> bool:
        """Submit payload respecting the queue's backpressure policy."""

        try:
            accepted = await self._queue.put(payload)
            if not accepted:
                self.logger.warning(
                    "Payload dropped due to queue capacity",
                    queue=self.name,
                    queue_depth=self._queue.qsize(),
                )
            return accepted
        except BackpressureRetry as exc:
            self.logger.warning(str(exc), queue=self.name)
            return False

    def track_task(self, task: Task[Any]) -> None:
        """Register a background task for lifecycle management."""

        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def attempt_with_retry(
        self,
        func: Retryable,
        *,
        retry_policy: Optional[RetryPolicy] = None,
        on_error: Optional[Callable[[StructuredError], None]] = None,
        transaction_id: Optional[str] = None,
        endpoint: Optional[str] = None,
    ) -> Any:
        """Execute a coroutine factory with retry semantics."""

        policy = retry_policy or self.retry_policy
        attempt = 0
        delay = policy.delay_seconds
        while True:
            try:
                return await func()
            except asyncio.CancelledError:
                raise
            except StructuredError as exc:
                attempt += 1
                if on_error:
                    on_error(exc)
                self.logger.error(
                    "Controller attempt failed",
                    transaction_id=transaction_id or "-",
                    endpoint=endpoint or "-",
                    attempt=attempt,
                    error=exc.message,
                )
                if attempt >= policy.attempts:
                    raise
                if delay:
                    await asyncio.sleep(delay)
                    delay = min(delay * policy.backoff_factor, policy.max_delay)
            except Exception as exc:  # broad for structured error propagation
                attempt += 1
                error_obj = build_structured_error(
                    endpoint=endpoint,
                    status_code=None,
                    message=str(exc),
                    retry_count=attempt,
                    transaction_id=transaction_id,
                    origin_module=self.name,
                )
                if on_error:
                    on_error(error_obj)
                self.logger.error(
                    "Controller attempt failed",
                    transaction_id=transaction_id or "-",
                    endpoint=endpoint or "-",
                    attempt=attempt,
                    error=str(exc),
                )
                if attempt >= policy.attempts:
                    raise
                if delay:
                    await asyncio.sleep(delay)
                    delay = min(delay * policy.backoff_factor, policy.max_delay)
