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
        history = transaction.setdefault("history", [])

        attempt = 0
        last_error: Optional[StructuredError] = None
        while attempt < max_attempts:
            attempt += 1
            attempt_id = f"{transaction_id}-attempt-{attempt}"
            start_perf = time.perf_counter()
            start_wall = datetime.now(timezone.utc)
            try:
                exec_coro = self.transaction_executor.execute_transaction(transaction)
                if timeout:
                    result = await asyncio.wait_for(exec_coro, timeout=timeout)
                else:
                    result = await exec_coro
            except Exception as exc:
                latency_ms = round((time.perf_counter() - start_perf) * 1000, 3)
                error_message = "transaction timeout" if isinstance(exc, asyncio.TimeoutError) else str(exc)
                last_error = build_structured_error(
                    endpoint=None,
                    status_code=None,
                    message=error_message,
                    retry_count=attempt,
                    transaction_id=transaction_id,
                    origin_module=self.__class__.__name__,
                )
                history.append(
                    {
                        "stage": "transaction.attempt",
                        "attempt_id": attempt_id,
                        "timestamp": start_wall.isoformat(),
                        "latency_ms": latency_ms,
                        "status": "failure",
                        "error": last_error.to_dict(),
                    }
                )
                await self.transaction_tracer.record_transaction_attempt(
                    {
                        "attempt_id": attempt_id,
                        "transaction_id": transaction_id,
                        "vpn_endpoint": transaction.get("vpn_endpoint"),
                        "attempt_start": start_wall.isoformat(),
                        "attempt_end": datetime.now(timezone.utc).isoformat(),
                        "status": "failure",
                        "http_status": None,
                        "latency_ms": latency_ms,
                        "error_obj": last_error.to_dict(),
                    }
                )
                self.logger.warning(
                    "Transaction attempt failed",
                    transaction_id=transaction_id,
                    attempt=attempt,
                    error=error_message,
                )
                if attempt >= max_attempts:
                    break
                # simple back-off respecting per_vpn_retry
                delay = retry_delay * min(attempt, per_vpn_retry)
                if delay:
                    await asyncio.sleep(delay)
                continue

            latency_ms = round((time.perf_counter() - start_perf) * 1000, 3)
            history.append(
                {
                    "stage": "transaction.attempt",
                    "attempt_id": attempt_id,
                    "timestamp": start_wall.isoformat(),
                    "latency_ms": latency_ms,
                    "status": result.get("status", "success"),
                }
            )
            await self.transaction_tracer.record_transaction_attempt(
                {
                    "attempt_id": attempt_id,
                    "transaction_id": transaction_id,
                    "vpn_endpoint": result.get("endpoint"),
                    "attempt_start": start_wall.isoformat(),
                    "attempt_end": datetime.now(timezone.utc).isoformat(),
                    "status": result.get("status", "success"),
                    "http_status": result.get("status_code"),
                    "latency_ms": latency_ms,
                    "error_obj": {},
                }
            )
            await self.transaction_tracer.record_transaction_result(transaction_id, result)
            return result

        assert last_error is not None
        await self.transaction_tracer.record_transaction_result(
            transaction_id,
            {
                "status": "error",
                "error": last_error.to_dict(),
            },
        )
        raise RuntimeError(last_error.message)
