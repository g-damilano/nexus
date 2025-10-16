"""TransactionController managing transaction retries and dispatch."""
from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from nexus.controllers.base_controller import BaseController
from nexus.executors.transaction_executor import TransactionExecutor
from nexus.logger import get_logger
from nexus.tracers.transaction_tracer import TransactionTracer
from nexus.utils.async_tools import QueuePolicy
from nexus.utils.structured_error import StructuredError, build_structured_error


class TransactionController(BaseController):
    queue_policy = QueuePolicy(max_size=100, concurrency=5, backpressure="block")

    def __init__(
        self,
        *,
        transaction_executor: Optional[TransactionExecutor] = None,
        transaction_tracer: Optional[TransactionTracer] = None,
        dry_run: bool = True,
    ) -> None:
        super().__init__(queue_policy=self.queue_policy, dry_run=dry_run)
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self.transaction_executor = transaction_executor or TransactionExecutor(dry_run=dry_run)
        self.transaction_tracer = transaction_tracer or TransactionTracer(dry_run=dry_run)
        self._latest_metrics: Dict[str, Any] = {}
        self._workers_started = False

    async def start(self) -> None:
        if self._workers_started:
            return
        await self.transaction_tracer.start()

        async def worker() -> None:
            while True:
                async with self._queue.worker() as item:
                    transaction, future = item
                    try:
                        result = await self._process_transaction(transaction)
                    except Exception as exc:  # pragma: no cover - escalated upstream
                        if not future.done():
                            future.set_exception(exc)
                    else:
                        if not future.done():
                            future.set_result(result)

        task = asyncio.create_task(worker(), name="TransactionController-worker")
        self.track_task(task)
        self._workers_started = True

    async def receive_wrapped_transaction(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        await self.start()
        loop = asyncio.get_running_loop()
        future: asyncio.Future[Dict[str, Any]] = loop.create_future()
        accepted = await self.submit((transaction, future))
        if not accepted:
            error = build_structured_error(
                endpoint=None,
                status_code=429,
                message="Transaction queue drop",
                retry_count=0,
                transaction_id=transaction.get("transaction_id"),
                origin_module=self.__class__.__name__,
            )
            future.set_exception(RuntimeError(error.message))
        return await future

    async def _process_transaction(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        metadata = transaction.get("wrap_metadata", {})
        per_vpn_retry = int(metadata.get("per_vpn_retry", 2))
        retry_delay = float(metadata.get("retry_delay", 0.0) or 0.0)
        raw_retries = int(metadata.get("transaction_retries", metadata.get("max_retries", 3)))
        request_method = transaction.get("request", {}).get("method", "GET").upper()
        is_idempotent = bool(metadata.get("idempotency", True)) and request_method not in {"POST", "PATCH"}
        if not is_idempotent:
            raw_retries = 0
        max_attempts = max(1, raw_retries + 1)
        timeout_ms = metadata.get("timeout_ms")
        timeout = (timeout_ms / 1000.0) if timeout_ms else None
        transaction_id = transaction.get("transaction_id", "-")

        attempt = 0
        last_error: Optional[StructuredError] = None
        while attempt < max_attempts:
            attempt += 1
            attempt_id = f"{transaction_id}-attempt-{attempt}"
            start_perf = time.perf_counter()
            start_wall = datetime.now(timezone.utc)
            try:
                result = await self.dispatch_to_executor(transaction, timeout)
            except StructuredError as structured:
                latency_ms = round((time.perf_counter() - start_perf) * 1000, 3)
                last_error = structured
                await self.trace_and_persist(
                    transaction,
                    transaction_id,
                    attempt_id,
                    start_wall,
                    latency_ms,
                    status="failure",
                    endpoint=transaction.get("vpn_endpoint"),
                    error_obj=structured.to_dict(),
                )
                self.logger.warning(
                    "Transaction attempt failed",
                    transaction_id=transaction_id,
                    attempt=attempt,
                    error=structured.message,
                )
                if not await self.apply_retry_logic(attempt, max_attempts, retry_delay, per_vpn_retry):
                    break
                continue
            except Exception as exc:
                latency_ms = round((time.perf_counter() - start_perf) * 1000, 3)
                error_message = "transaction timeout" if isinstance(exc, asyncio.TimeoutError) else str(exc)
                last_error = build_structured_error(
                    endpoint=transaction.get("vpn_endpoint"),
                    status_code=None,
                    message=error_message,
                    retry_count=attempt,
                    transaction_id=transaction_id,
                    origin_module=self.__class__.__name__,
                )
                await self.trace_and_persist(
                    transaction,
                    transaction_id,
                    attempt_id,
                    start_wall,
                    latency_ms,
                    status="failure",
                    endpoint=transaction.get("vpn_endpoint"),
                    error_obj=last_error.to_dict(),
                )
                self.logger.warning(
                    "Transaction attempt failed",
                    transaction_id=transaction_id,
                    attempt=attempt,
                    error=error_message,
                )
                if not await self.apply_retry_logic(attempt, max_attempts, retry_delay, per_vpn_retry):
                    break
                continue

            latency_ms = round((time.perf_counter() - start_perf) * 1000, 3)
            return await self.receive_execution_result(
                transaction,
                result,
                attempt_id,
                start_wall,
                latency_ms,
            )

        assert last_error is not None
        await self.transaction_tracer.record_transaction_result(
            transaction_id,
            {
                "status": "error",
                "error": last_error.to_dict(),
            },
        )
        raise last_error

    async def dispatch_to_executor(self, transaction: Dict[str, Any], timeout: Optional[float]) -> Dict[str, Any]:
        """Forward the transaction to the executor with optional timeout handling."""
        coro = self.transaction_executor.execute_transaction(transaction)
        if timeout:
            return await asyncio.wait_for(coro, timeout=timeout)
        return await coro

    async def receive_execution_result(
        self,
        transaction: Dict[str, Any],
        result: Dict[str, Any],
        attempt_id: str,
        start_wall: datetime,
        latency_ms: float,
    ) -> Dict[str, Any]:
        """Persist the execution outcome and return the executor response."""
        transaction_id = transaction.get("transaction_id", "-")
        await self.trace_and_persist(
            transaction,
            transaction_id,
            attempt_id,
            start_wall,
            latency_ms,
            status=result.get("status", "success"),
            endpoint=result.get("endpoint"),
            http_status=result.get("status_code"),
            result=result,
        )
        return result

    async def trace_and_persist(
        self,
        transaction: Dict[str, Any],
        transaction_id: str,
        attempt_id: str,
        start_wall: datetime,
        latency_ms: float,
        *,
        status: str,
        endpoint: Optional[str] = None,
        http_status: Optional[int] = None,
        error_obj: Optional[Dict[str, Any]] = None,
        result: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Record attempt metadata, update history, and forward to the tracer."""
        self._append_history_entry(
            transaction,
            attempt_id,
            start_wall,
            latency_ms,
            status,
            error_obj,
        )
        await self.transaction_tracer.record_transaction_attempt(
            {
                "attempt_id": attempt_id,
                "transaction_id": transaction_id,
                "vpn_endpoint": endpoint,
                "attempt_start": start_wall.isoformat(),
                "attempt_end": datetime.now(timezone.utc).isoformat(),
                "status": status,
                "http_status": http_status,
                "latency_ms": latency_ms,
                "error_obj": error_obj or {},
            }
        )
        if result is not None:
            await self.transaction_tracer.record_transaction_result(transaction_id, result)

    async def apply_retry_logic(
        self,
        attempt: int,
        max_attempts: int,
        retry_delay: float,
        per_vpn_retry: int,
    ) -> bool:
        """Apply retry back-off according to policy; return False when exhausted."""
        if attempt >= max_attempts:
            return False
        delay = retry_delay * min(attempt, per_vpn_retry)
        if delay:
            await asyncio.sleep(delay)
        return True

    def _append_history_entry(
        self,
        transaction: Dict[str, Any],
        attempt_id: str,
        start_wall: datetime,
        latency_ms: float,
        status: str,
        error_obj: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Store a structured attempt entry in the transaction history."""
        entry = {
            "stage": "transaction.attempt",
            "attempt_id": attempt_id,
            "timestamp": start_wall.isoformat(),
            "latency_ms": latency_ms,
            "status": status,
        }
        if error_obj:
            entry["error"] = error_obj
        transaction.setdefault("history", []).append(entry)

    def set_dry_run(self, value: bool) -> None:
        super().set_dry_run(value)
        self.transaction_executor.set_dry_run(value)
        self.transaction_tracer.set_dry_run(value)

    async def transaction_metrics(self) -> Dict[str, Any]:
        """Expose aggregated transaction metrics for feedback loops."""
        metrics = await self.transaction_tracer.aggregate_transaction_metrics()
        self._latest_metrics = metrics
        return metrics

    def latest_transaction_metrics(self) -> Dict[str, Any]:
        """Return the most recently aggregated metrics snapshot."""
        return dict(self._latest_metrics)
