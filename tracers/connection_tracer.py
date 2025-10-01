"""Connection tracer capturing connection lifecycle metrics."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable, Dict, Optional

from nexus.logger import get_logger
from nexus.tracers.base_tracer import BaseTracer
from nexus.utils.async_tools import QueuePolicy


class ConnectionTracer(BaseTracer):
    queue_policy = QueuePolicy(max_size=500, concurrency=3, backpressure="block")

    def __init__(self, *, dry_run: bool = True, metric_sink: Optional[Callable[[Dict[str, Any]], None]] = None) -> None:
        super().__init__(name=self.__class__.__name__, queue_policy=self.queue_policy, dry_run=dry_run)
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self._metrics = defaultdict(int)
        self._latency_histogram = []
        self._metric_sink = metric_sink

    async def record_connection_status(self, status: Dict[str, Any]) -> bool:
        payload = {"type": "status", "data": status}
        return await self.record(payload)

    async def aggregate_connection_metrics(self) -> Dict[str, Any]:
        total = self._metrics.get("observations", 0)
        avg_latency = (sum(self._latency_histogram) / total) if total else 0.0
        success = self._metrics.get("success", 0)
        return {
            "observations": total,
            "success_rate": success / total if total else 0.0,
            "avg_latency_ms": avg_latency,
        }

    async def diagnose_network_drop(self) -> Dict[str, Any]:  # pragma: no cover - stub
        return {"drops": self._metrics.get("failures", 0)}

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
        if self._metric_sink:
            self._metric_sink(
                {
                    "metric": "connection_latency_ms",
                    "endpoint": data.get("endpoint"),
                    "latency_ms": data.get("latency_ms"),
                    "success": data.get("success"),
                }
            )
