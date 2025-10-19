"""Minimal Prometheus-compatible collector used for Nexus observability tests."""
from __future__ import annotations

from collections import defaultdict
from threading import RLock
from typing import Dict


class PrometheusCollector:
    """Collect connection and transaction metrics and render Prometheus text."""

    def __init__(self) -> None:
        self._connection_stats: Dict[str, Dict[str, float]] = defaultdict(
            lambda: {
                "success": 0.0,
                "failure": 0.0,
                "latency_sum": 0.0,
                "observations": 0.0,
            }
        )
        self._transaction_stats = {"success": 0.0, "failure": 0.0, "latency_sum": 0.0, "observations": 0.0}
        self._dns_resolution_stats = defaultdict(lambda: defaultdict(float))
        self._lock = RLock()

    def observe_connection(self, *, endpoint: str, latency_ms: float = 0.0, success: bool) -> None:
        with self._lock:
            slot = self._connection_stats[endpoint]
            slot["latency_sum"] += max(latency_ms, 0.0)
            slot["observations"] += 1.0
            key = "success" if success else "failure"
            slot[key] += 1.0

    def observe_transaction(self, *, latency_ms: float = 0.0, success: bool) -> None:
        with self._lock:
            self._transaction_stats["latency_sum"] += max(latency_ms, 0.0)
            self._transaction_stats["observations"] += 1.0
            key = "success" if success else "failure"
            self._transaction_stats[key] += 1.0

    def observe_dns_resolution(self, *, source: str, outcome: str) -> None:
        """Track DNS resolution outcomes grouped by source (vpn/fallback/etc)."""

        with self._lock:
            self._dns_resolution_stats[source][outcome] += 1.0

    def render(self) -> str:
        with self._lock:
            lines = [
                "# HELP nexus_connection_success_total Total successful connections",
                "# TYPE nexus_connection_success_total counter",
            ]
            total_success = sum(slot["success"] for slot in self._connection_stats.values())
            lines.append(f"nexus_connection_success_total {total_success:.0f}")

            lines.extend(
                [
                    "# HELP nexus_connection_failure_total Total failed connections",
                    "# TYPE nexus_connection_failure_total counter",
                    f"nexus_connection_failure_total {sum(slot['failure'] for slot in self._connection_stats.values()):.0f}",
                    "# HELP nexus_connection_latency_ms Average latency per endpoint",
                    "# TYPE nexus_connection_latency_ms gauge",
                ]
            )
            for endpoint, slot in sorted(self._connection_stats.items()):
                avg = slot["latency_sum"] / slot["observations"] if slot["observations"] else 0.0
                lines.append(
                    f'nexus_connection_latency_ms{{endpoint="{endpoint}"}} {avg:.6f}'
                )

            lines.extend(
                [
                    "# HELP nexus_transaction_success_total Total successful transactions",
                    "# TYPE nexus_transaction_success_total counter",
                    f"nexus_transaction_success_total {self._transaction_stats['success']:.0f}",
                    "# HELP nexus_transaction_failure_total Total failed transactions",
                    "# TYPE nexus_transaction_failure_total counter",
                    f"nexus_transaction_failure_total {self._transaction_stats['failure']:.0f}",
                ]
            )

            if self._dns_resolution_stats:
                lines.extend(
                    [
                        "# HELP nexus_dns_resolution_total DNS resolution attempts grouped by source/outcome",
                        "# TYPE nexus_dns_resolution_total counter",
                    ]
                )
                for source in sorted(self._dns_resolution_stats):
                    outcomes = self._dns_resolution_stats[source]
                    for outcome in sorted(outcomes):
                        value = outcomes[outcome]
                        lines.append(
                            f'nexus_dns_resolution_total{{source="{source}",outcome="{outcome}"}} {value:.0f}'
                        )
            return "\n".join(lines) + "\n"
