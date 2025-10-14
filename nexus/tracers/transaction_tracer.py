"""Transaction tracer implementing structured attempt logging."""
from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, Optional

from nexus.database.db_handler import DBHandler, DBMapper
from nexus.logger import get_logger
from nexus.tracers.base_tracer import BaseTracer
from nexus.utils.async_tools import QueuePolicy
from nexus.observability.prometheus import PrometheusCollector


class TransactionTracer(BaseTracer):
    queue_policy = QueuePolicy(max_size=500, concurrency=3, backpressure="block")

    def __init__(
        self,
        *,
        dry_run: bool = True,
        db_mapper: Optional[DBMapper] = None,
        db_handler: Optional[DBHandler] = None,
        prometheus_collector: Optional[PrometheusCollector] = None,
    ) -> None:
        super().__init__(name=self.__class__.__name__, queue_policy=self.queue_policy, dry_run=dry_run)
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self.db_mapper = db_mapper or DBMapper()
        self._external_db_handler = db_handler is not None
        self.db_handler = db_handler or DBHandler()
        self._metrics = defaultdict(int)
        self._latency_total: float = 0.0
        self._recent_results: Deque[Dict[str, Any]] = deque(maxlen=256)
        self._prometheus = prometheus_collector

    async def record_transaction_attempt(self, attempt: Dict[str, Any]) -> bool:
        attempt.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
        payload = {"type": "attempt", "data": attempt}
        return await self.record(payload)

    async def record_transaction_result(self, transaction_id: str, result: Dict[str, Any]) -> bool:
        result.setdefault("transaction_id", transaction_id)
        result.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
        payload = {
            "type": "result",
            "transaction_id": transaction_id,
            "data": result,
        }
        return await self.record(payload)

    async def aggregate_transaction_metrics(self) -> Dict[str, Any]:
        total = self._metrics.get("attempts", 0)
        successes = self._metrics.get("success", 0)
        errors = self._metrics.get("errors", 0)
        avg_latency = (self._latency_total / total) if total else 0.0
        return {
            "attempts": total,
            "success_rate": successes / total if total else 0.0,
            "error_rate": errors / total if total else 0.0,
            "avg_latency_ms": avg_latency,
        }

    async def _process_record(self, payload: Dict[str, Any]) -> None:
        record_type = payload.get("type")
        if record_type == "attempt":
            await self._handle_attempt(payload["data"])
        elif record_type == "result":
            await self._handle_result(payload["data"])
        else:  # pragma: no cover - defensive guard
            self.logger.warning("Unknown tracer payload", payload_type=record_type)

    async def _handle_attempt(self, attempt: Dict[str, Any]) -> None:
        self._metrics["attempts"] += 1
        latency = attempt.get("latency_ms")
        if latency is not None:
            self._latency_total += float(latency)
        await self._persist_attempt(attempt)

    async def _handle_result(self, result: Dict[str, Any]) -> None:
        status = result.get("status")
        if status == "success":
            self._metrics["success"] += 1
        else:
            self._metrics["errors"] += 1
        self._recent_results.append(result)
        if self._prometheus:
            latency = result.get("latency_ms", 0.0)
            success = status == "success"
            self._prometheus.observe_transaction(latency_ms=float(latency or 0.0), success=success)
        await self._persist_result(result)

    async def _persist_attempt(self, attempt: Dict[str, Any]) -> None:
        if self.dry_run and not self._external_db_handler:
            return
        mapped = self.db_mapper.map_transaction_attempt(attempt)
        await self.db_handler.write(mapped)

    async def _persist_result(self, result: Dict[str, Any]) -> None:
        if self.dry_run and not self._external_db_handler:
            return
        mapped = self.db_mapper.map_metrics(result)
        await self.db_handler.write(mapped)

    def recent_results(self) -> Deque[Dict[str, Any]]:
        """Expose recent results for feedback loops and diagnostics."""

        return self._recent_results
