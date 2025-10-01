"""Connection tracer capturing connection lifecycle metrics."""
from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any, Callable, Deque, Dict, List, Optional

from nexus.database.db_handler import DBHandler, DBMapper
from nexus.logger import get_logger
from nexus.tracers.base_tracer import BaseTracer
from nexus.utils.async_tools import QueuePolicy


class ConnectionTracer(BaseTracer):
    queue_policy = QueuePolicy(max_size=500, concurrency=3, backpressure="block")

    def __init__(
        self,
        *,
        dry_run: bool = True,
        metric_sink: Optional[Callable[[Dict[str, Any]], None]] = None,
        db_handler: Optional[DBHandler] = None,
        db_mapper: Optional[DBMapper] = None,
        prometheus_collector: Optional[Any] = None,
    ) -> None:
        super().__init__(name=self.__class__.__name__, queue_policy=self.queue_policy, dry_run=dry_run)
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self._external_db_handler = db_handler is not None
        self.db_handler = db_handler or DBHandler()
        self.db_mapper = db_mapper or DBMapper()
        self._metrics = defaultdict(float)
        self._latency_histogram: List[float] = []
        self._recent_events: Deque[Dict[str, Any]] = deque(maxlen=256)
        self._metric_sink = metric_sink
        self._prometheus = prometheus_collector

    async def record_connection_status(self, status: Dict[str, Any]) -> bool:
        enriched = self._ensure_fields(status)
        payload = {"type": "status", "data": enriched}
        return await self.record(payload)

    async def aggregate_connection_metrics(self) -> Dict[str, Any]:
        total = int(self._metrics.get("observations", 0))
        success = int(self._metrics.get("success", 0))
        avg_latency = (sum(self._latency_histogram) / total) if total else 0.0
        drop_count = int(self._metrics.get("drops", 0))
        return {
            "observations": total,
            "success_rate": success / total if total else 0.0,
            "avg_latency_ms": avg_latency,
            "drops": drop_count,
        }

    async def diagnose_network_drop(self) -> Dict[str, Any]:
        recent_failures = [
            event
            for event in self._recent_events
            if not event.get("success")
        ]
        return {
            "recent_failures": recent_failures[-10:],
            "failure_count": len(recent_failures),
        }

    async def _process_record(self, payload: Dict[str, Any]) -> None:
        if payload.get("type") != "status":
            self.logger.warning("Unknown payload for ConnectionTracer", payload_type=payload.get("type"))
            return
        data = payload["data"]
        latency = data.get("latency_ms")
        if latency is not None:
            self._latency_histogram.append(float(latency))
        self._metrics["observations"] += 1
        if data.get("success"):
            self._metrics["success"] += 1
        else:
            self._metrics["failures"] += 1
            if data.get("error_cluster") == "connection_failure":
                self._metrics["drops"] += 1
        self._recent_events.append(data)
        await self._persist_status(data)
        self._emit_metrics(data)

    def _ensure_fields(self, status: Dict[str, Any]) -> Dict[str, Any]:
        enriched = dict(status)
        enriched.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
        enriched.setdefault("endpoint", status.get("endpoint") or status.get("endpoint_ip"))
        enriched.setdefault("endpoint_ip", enriched.get("endpoint"))
        enriched.setdefault("success", status.get("success", status.get("status") == "success"))
        enriched.setdefault("latency_ms", float(status.get("latency_ms", 0.0)))
        enriched.setdefault("error_cluster", status.get("error_cluster", "connection_failure" if not enriched["success"] else "none"))
        enriched.setdefault("attempt_id", status.get("attempt_id") or status.get("transaction_id"))
        return enriched

    async def _persist_status(self, status: Dict[str, Any]) -> None:
        if self.dry_run and not self._external_db_handler:
            return
        mapped = self.db_mapper.map_connection_event(status)
        await self.db_handler.write(mapped)

    def _emit_metrics(self, status: Dict[str, Any]) -> None:
        if self._metric_sink:
            self._metric_sink(
                {
                    "metric": "connection_latency_ms",
                    "endpoint": status.get("endpoint"),
                    "latency_ms": status.get("latency_ms"),
                    "success": status.get("success"),
                }
            )
        if self._prometheus:
            try:
                self._prometheus.observe_connection(
                    endpoint=status.get("endpoint"),
                    latency_ms=status.get("latency_ms", 0.0),
                    success=bool(status.get("success")),
                )
            except Exception as exc:  # pragma: no cover - defensive
                self.logger.warning("Prometheus observation failed", error=str(exc))

    @property
    def latency_histogram(self) -> List[float]:
        return list(self._latency_histogram)
