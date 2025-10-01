"""Transaction tracer implementing structured attempt logging."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, Optional

from nexus.logger import get_logger
from nexus.tracers.base_tracer import BaseTracer
from nexus.utils.async_tools import QueuePolicy


class TransactionTracer(BaseTracer):
    queue_policy = QueuePolicy(max_size=500, concurrency=3, backpressure="block")

    def __init__(
        self,
        *,
        dry_run: bool = True,
        db_mapper: Optional[Any] = None,
        db_handler: Optional[Any] = None,
    ) -> None:
        super().__init__(name=self.__class__.__name__, queue_policy=self.queue_policy, dry_run=dry_run)
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self.db_mapper = db_mapper
        self.db_handler = db_handler
        self._metrics = defaultdict(int)
        self._latency_totals: Dict[str, float] = defaultdict(float)

    async def record_transaction_attempt(self, attempt: Dict[str, Any]) -> bool:
        payload = {"type": "attempt", "data": attempt}
        return await self.record(payload)

    async def record_transaction_result(self, transaction_id: str, result: Dict[str, Any]) -> bool:
        payload = {
            "type": "result",
            "transaction_id": transaction_id,
            "data": result,
        }
        return await self.record(payload)

    async def aggregate_transaction_metrics(self) -> Dict[str, Any]:
        total = self._metrics.get("attempts", 0)
        successes = self._metrics.get("success", 0)
        avg_latency = 0.0
        if total:
            avg_latency = self._latency_totals.get("latency", 0.0) / total
        return {
            "attempts": total,
            "success_rate": successes / total if total else 0.0,
            "avg_latency_ms": avg_latency,
        }

    async def _process_record(self, payload: Dict[str, Any]) -> None:
        record_type = payload.get("type")
        if record_type == "attempt":
            attempt = payload["data"]
            self._metrics["attempts"] += 1
            latency = attempt.get("latency_ms")
            if latency is not None:
                self._latency_totals["latency"] += float(latency)
            await self._persist_attempt(attempt)
        elif record_type == "result":
            result = payload["data"]
            status = result.get("status")
            if status == "success":
                self._metrics["success"] += 1
            elif status == "error":
                self._metrics["errors"] += 1
            await self._persist_result(result)
        else:  # pragma: no cover - defensive
            self.logger.warning("Unknown tracer payload", payload_type=record_type)

    async def _persist_attempt(self, attempt: Dict[str, Any]) -> None:
        if not self.db_mapper or not self.db_handler:
            return
        mapped = self.db_mapper.map_transaction_attempt(attempt)
        await self.db_handler.write(mapped)

    async def _persist_result(self, result: Dict[str, Any]) -> None:
        if not self.db_mapper or not self.db_handler:
            return
        mapped = self.db_mapper.map_metrics(result)
        await self.db_handler.write(mapped)
