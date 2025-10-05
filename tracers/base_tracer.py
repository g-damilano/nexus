"""Base tracer providing structured logging + async queue management."""
from __future__ import annotations

import asyncio
import contextlib
from asyncio import Task
from typing import Any, Dict, Optional

from nexus.logger import Logger, get_logger
from nexus.utils.async_tools import AsyncQueue, BackpressureRetry, QueuePolicy
from nexus.utils.structured_error import build_structured_error


class BaseTracer:
    """Shared plumbing for connection/transaction tracers."""

    def __init__(
        self,
        *,
        name: Optional[str] = None,
        queue_policy: Optional[QueuePolicy] = None,
        dry_run: bool = True,
        logger: Optional[Logger] = None,
    ) -> None:
        self.name = name or self.__class__.__name__
        self.queue_policy = queue_policy or QueuePolicy(max_size=500, concurrency=3, backpressure="block")
        self._queue = AsyncQueue(self.queue_policy, name=self.name)
        self._dry_run = dry_run
        self.logger = logger or get_logger(self.name, dry_run=dry_run)
        self._worker: Optional[Task[Any]] = None
        self._aggregated_metrics: Dict[str, Any] = {}

    @property
    def dry_run(self) -> bool:
        return self._dry_run

    def set_dry_run(self, value: bool) -> None:
        self._dry_run = value
        self.logger.set_dry_run(value)

    async def start(self) -> None:
        if self._worker and not self._worker.done():
            return

        async def worker_loop() -> None:
            while True:
                async with self._queue.worker() as record:
                    await self._process_record(record)

        self._worker = asyncio.create_task(worker_loop(), name=f"{self.name}-worker")
        self.logger.debug("Tracer worker started")

    async def stop(self) -> None:
        if not self._worker:
            return
        await self._queue.join()
        self._worker.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._worker
        self._worker = None
        self.logger.debug("Tracer worker stopped")

    async def record(self, payload: Dict[str, Any]) -> bool:
        """Enqueue a record for processing."""

        await self.start()
        try:
            accepted = await self._queue.put(payload)
        except BackpressureRetry as exc:
            self.logger.warning(str(exc))
            return False
        if not accepted:
            self.logger.warning("Tracer queue drop", payload_type=type(payload).__name__)
            return False
        return True

    async def aggregate(self) -> Dict[str, Any]:  # pragma: no cover - to be specialised
        return dict(self._aggregated_metrics)

    async def report(self) -> Dict[str, Any]:  # pragma: no cover - to be specialised
        return {}

    async def _process_record(self, payload: Dict[str, Any]) -> None:
        """Subclasses must implement record handling."""

        raise NotImplementedError

    def build_error(
        self,
        *,
        endpoint: Optional[str],
        message: str,
        transaction_id: Optional[str] = None,
        retry_count: int = 0,
    ) -> Dict[str, Any]:
        error = build_structured_error(
            endpoint=endpoint,
            status_code=None,
            message=message,
            retry_count=retry_count,
            transaction_id=transaction_id,
            origin_module=self.name,
        )
        return error.to_dict()
