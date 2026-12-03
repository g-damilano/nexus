"""Base controller implementation providing shared async utilities."""
from __future__ import annotations

import asyncio
from asyncio import Task
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, Optional

from nexus.logger import Logger, get_logger
from nexus.utils.async_tools import AsyncQueue, BackpressureRetry, QueueClosed, QueuePolicy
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
        cancel_payload: Optional[Callable[[Any], None]] = None,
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
        self._lifecycle_lock = asyncio.Lock()
        self._cancel_payload = cancel_payload
        self._unprocessed_payloads: list[Any] = []
        self._pending_futures: set[asyncio.Future[Any]] = set()
        self._shutdown_requests = 0
        self._shutdown_generation = 0

    @property
    def dry_run(self) -> bool:
        return self._dry_run

    def set_dry_run(self, value: bool) -> None:
        self._dry_run = value
        self.logger.set_dry_run(value)

    async def start(self) -> None:
        """Derived controllers should spawn background tasks here."""
        if self._queue.closed:
            raise QueueClosed(f"Controller {self.name} is shut down; restart required")

    async def shutdown(self, *, graceful: bool = False, timeout: float = 5.0) -> None:
        """Close admission, optionally drain, then cancel remaining work.

        ``timeout`` bounds each drain/cancellation phase. Cancellation remains
        cooperative: a task that suppresses it causes TimeoutError, not a false
        successful shutdown/restart. Generic pending payloads are recoverable
        through take_unprocessed(); request owners provide cancel_payload.
        Caller cancellation is deferred until owned cleanup finishes; cleanup
        failures (including timeouts) take precedence over that cancellation.
        """
        if timeout <= 0:
            raise ValueError("shutdown timeout must be positive")
        self._shutdown_generation += 1
        self._shutdown_requests += 1
        self._queue.close()
        self._state.healthy = False
        self._state.details["shutdown"] = True
        # Cancellation belongs to the caller, not to the cleanup operation.
        # Keep cleanup owned and bounded even if the caller is cancelled again.
        cleanup = asyncio.create_task(
            self._shutdown_impl(graceful=graceful, timeout=timeout),
            name=f"{self.name}-shutdown",
        )
        cancelled = False
        try:
            while not cleanup.done():
                try:
                    await asyncio.shield(cleanup)
                except asyncio.CancelledError:
                    cancelled = True
                except Exception:
                    break
            cleanup.result()  # Never hide a cleanup failure behind cancellation.
            if cancelled:
                raise asyncio.CancelledError
        finally:
            self._shutdown_requests -= 1

    async def _shutdown_impl(self, *, graceful: bool, timeout: float) -> None:
        """Owned teardown; public shutdown closes admission before scheduling it."""

        def cancel_pending() -> None:
            for payload in self._queue.take_pending():
                if self._cancel_payload is None:
                    self._unprocessed_payloads.append(payload)
                else:
                    self._cancel_payload(payload)
            for future in tuple(self._pending_futures):
                future.cancel()

        try:
            await asyncio.wait_for(self._lifecycle_lock.acquire(), timeout)
        except BaseException:
            cancel_pending()
            for task in tuple(self._tasks):
                task.cancel()
            raise
        try:
            cancelled = False
            if graceful:
                try:
                    await asyncio.wait_for(self._queue.join(), timeout)
                except asyncio.TimeoutError:
                    self._state.details["drain_timed_out"] = True
                except asyncio.CancelledError:
                    # Cancellation of a graceful stop must still settle callers.
                    cancelled = True
            cancel_pending()
            tasks = tuple(self._tasks)
            for task in tasks:
                task.cancel()
            if tasks:
                done, pending = await asyncio.wait(tasks, timeout=timeout)
                await asyncio.gather(*done, return_exceptions=True)
                if pending:
                    raise asyncio.TimeoutError("Controller workers did not stop")
            self._tasks.clear()
            await asyncio.wait_for(self._queue.join(), timeout)
            self._workers_started = False
            self.logger.info("Controller shutdown complete")
            if cancelled:
                raise asyncio.CancelledError
        finally:
            self._lifecycle_lock.release()

    def take_unprocessed(self) -> list[Any]:
        """Transfer generic, unprocessed shutdown payloads back to the owner."""
        payloads, self._unprocessed_payloads = self._unprocessed_payloads, []
        return payloads

    def track_future(self, future: asyncio.Future[Any]) -> None:
        """Register a request future, including while its producer is blocked."""
        self._pending_futures.add(future)
        future.add_done_callback(self._pending_futures.discard)

    async def restart(self) -> None:
        """Shutdown then start, refusing to overtake another shutdown request."""

        generation = self._shutdown_generation + 1
        # Retain dynamic dispatch for subclasses with additional shutdown work.
        await self.shutdown()
        async with self._status_lock:
            if self._shutdown_requests or self._shutdown_generation != generation:
                raise QueueClosed(f"Controller {self.name} has a newer shutdown request")
            self._queue.reopen()
            self._state.healthy = True
            self._state.details.pop("shutdown", None)
            self._state.details.pop("drain_timed_out", None)
        await self.start()
        if self._shutdown_generation != generation or self._queue.closed:
            raise QueueClosed(f"Controller {self.name} stopped during restart")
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
