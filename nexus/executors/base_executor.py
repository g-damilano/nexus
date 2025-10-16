"""Base executor abstraction implementing retry/backpressure helpers."""
from __future__ import annotations

import asyncio
import contextlib
from asyncio import Task
from typing import Any, Awaitable, Callable, Dict, Optional

from nexus.logger import Logger, get_logger
from nexus.utils.async_tools import AsyncQueue, BackpressureRetry, QueuePolicy
from nexus.utils.policies import RetryPolicy
from nexus.utils.structured_error import StructuredError, build_structured_error

WorkFunction = Callable[[Any], Awaitable[Any]]


class BaseExecutor:
    """Shared executor functionality for connection/transaction layers."""

    def __init__(
        self,
        *,
        name: Optional[str] = None,
        queue_policy: Optional[QueuePolicy] = None,
        retry_policy: Optional[RetryPolicy] = None,
        dry_run: bool = True,
        logger: Optional[Logger] = None,
        default_timeout: float = 30.0,
    ) -> None:
        self.name = name or self.__class__.__name__
        self.queue_policy = queue_policy or QueuePolicy(max_size=50, concurrency=5)
        self.retry_policy = retry_policy or RetryPolicy()
        self._queue = AsyncQueue(self.queue_policy, name=self.name)
        self._dry_run = dry_run
        self.logger = logger or get_logger(self.name, dry_run=dry_run)
        self.default_timeout = default_timeout
        self._workers_started = False
        self._worker_tasks: set[Task[Any]] = set()
        self._inflight: Dict[str, Task[Any]] = {}

    @property
    def dry_run(self) -> bool:
        return self._dry_run

    def set_dry_run(self, value: bool) -> None:
        self._dry_run = value
        self.logger.set_dry_run(value)

    async def start_workers(self, handler: WorkFunction) -> None:
        """Spawn worker tasks that drain the internal queue."""

        if self._workers_started:
            return
        self._workers_started = True

        async def worker_loop() -> None:
            while True:
                async with self._queue.worker() as payload:
                    await handler(payload)

        for _ in range(self.queue_policy.concurrency):
            task = asyncio.create_task(worker_loop(), name=f"{self.name}-worker")
            self._worker_tasks.add(task)
            task.add_done_callback(self._worker_tasks.discard)

    async def stop_workers(self) -> None:
        """Gracefully stop all worker tasks."""

        for task in list(self._worker_tasks):
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self._worker_tasks.clear()
        self._workers_started = False

    async def submit(self, payload: Any, *, transaction_id: Optional[str] = None) -> bool:
        """Submit a payload to the executor queue respecting backpressure."""

        try:
            accepted = await self._queue.put(payload)
        except BackpressureRetry as exc:
            self.logger.warning(
                str(exc),
                transaction_id=transaction_id or "-",
            )
            return False
        if not accepted:
            self.logger.warning(
                "Executor queue drop", transaction_id=transaction_id or "-"
            )
        return accepted

    async def execute(self, *args: Any, **kwargs: Any) -> Any:  # pragma: no cover - abstract
        raise NotImplementedError

    async def abort(self, transaction_id: str) -> None:
        """Cancel an in-flight task if tracked."""

        task = self._inflight.pop(transaction_id, None)
        if task:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
            self.logger.info(
                "Aborted in-flight task",
                transaction_id=transaction_id,
            )

    async def status_check(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "queue_depth": self._queue.qsize(),
            "inflight": len(self._inflight),
            "dry_run": self._dry_run,
        }

    async def _with_timeout(
        self,
        coro: Awaitable[Any],
        *,
        timeout: Optional[float] = None,
        transaction_id: Optional[str] = None,
        endpoint: Optional[str] = None,
    ) -> Any:
        """Wrap an awaitable with timeout handling and structured errors."""

        try:
            return await asyncio.wait_for(coro, timeout=timeout or self.default_timeout)
        except asyncio.TimeoutError as exc:
            error_obj = build_structured_error(
                endpoint=endpoint,
                status_code=None,
                message="Executor timeout",
                retry_count=0,
                transaction_id=transaction_id,
                origin_module=self.name,
                extra={"timeout": timeout or self.default_timeout},
            )
            self.logger.error(
                "Executor timed out",
                transaction_id=transaction_id or "-",
                endpoint=endpoint or "-",
                timeout=timeout or self.default_timeout,
            )
            raise TimeoutError("Executor timeout") from exc

    async def attempt_with_retry(
        self,
        func: Callable[[], Awaitable[Any]],
        *,
        transaction_id: Optional[str] = None,
        endpoint: Optional[str] = None,
        retry_policy: Optional[RetryPolicy] = None,
    ) -> Any:
        policy = retry_policy or self.retry_policy
        attempt = 0
        delay = policy.delay_seconds
        while True:
            try:
                result = await func()
                if attempt:
                    self.logger.info(
                        "Executor succeeded after retries",
                        transaction_id=transaction_id or "-",
                        endpoint=endpoint or "-",
                        attempts=attempt + 1,
                    )
                return result
            except asyncio.CancelledError:
                raise
            except StructuredError as exc:
                attempt += 1
                self.logger.error(
                    "Executor attempt failed",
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
            except Exception as exc:
                attempt += 1
                error_obj = build_structured_error(
                    endpoint=endpoint,
                    status_code=None,
                    message=str(exc),
                    retry_count=attempt,
                    transaction_id=transaction_id,
                    origin_module=self.name,
                )
                self.logger.error(
                    "Executor attempt failed",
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

    def track_inflight(self, transaction_id: str, task: Task[Any]) -> None:
        """Keep track of in-flight tasks for cancellation support."""

        self._inflight[transaction_id] = task
        task.add_done_callback(lambda _: self._inflight.pop(transaction_id, None))
