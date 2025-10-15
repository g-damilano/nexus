"""Adaptive VPN registry with scoring tuned to the Nexus specification."""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import re
from pathlib import Path
from typing import Deque, Dict, Iterable, List, Optional

from nexus.config import PROXY_PORTS, REGIONS_DIR
from .logger import get_logger


@dataclass(slots=True)
class MetricSample:
    """Single observation captured for an endpoint."""

    timestamp: datetime
    success_rate: float
    latency_ms: float
    connection_drops: float


@dataclass(slots=True)
class EndpointMetrics:
    """Track short and long term performance characteristics."""

    recent_samples: Deque[MetricSample] = field(default_factory=lambda: deque(maxlen=256))
    long_term_success: float = 0.5
    long_term_latency_ms: float = 500.0
    long_term_drops: float = 0.1
    last_updated: Optional[datetime] = None

    def add_sample(self, sample: MetricSample, window: timedelta, alpha: float) -> None:
        """Register a sample and update exponentially-smoothed aggregates."""

        self.recent_samples.append(sample)
        self.last_updated = sample.timestamp
        self._prune(window)
        # Exponential smoothing towards recent behaviour keeps system adaptive.
        self.long_term_success = self._smooth(self.long_term_success, sample.success_rate, alpha)
        self.long_term_latency_ms = self._smooth(self.long_term_latency_ms, sample.latency_ms, alpha)
        self.long_term_drops = self._smooth(self.long_term_drops, sample.connection_drops, alpha)

    def _prune(self, window: timedelta) -> None:
        cutoff = datetime.now(timezone.utc) - window
        while self.recent_samples and self.recent_samples[0].timestamp < cutoff:
            self.recent_samples.popleft()

    @staticmethod
    def _smooth(current: float, incoming: float, alpha: float) -> float:
        return (alpha * incoming) + ((1 - alpha) * current)

    def recent_metrics(self) -> Dict[str, float]:
        """Return averaged metrics over the recent window."""

        if not self.recent_samples:
            return {
                "success_rate": self.long_term_success,
                "latency_ms": self.long_term_latency_ms,
                "connection_drops": self.long_term_drops,
            }

        samples = list(self.recent_samples)
        count = len(samples)
        success = sum(sample.success_rate for sample in samples) / count
        latency = sum(sample.latency_ms for sample in samples) / count
        drops = sum(sample.connection_drops for sample in samples) / count
        return {
            "success_rate": success,
            "latency_ms": latency,
            "connection_drops": drops,
        }


@dataclass(slots=True)
class EndpointInfo:
    endpoint_id: str
    region: str
    ovpn_path: Path
    hostname: str
    current_score: float = 0.0
    metrics: EndpointMetrics = field(default_factory=EndpointMetrics)
    last_used: Optional[float] = None


class VPNRegistry:
    """Maintain canonical endpoint inventory and adaptive scoring."""

    scoring_config = {
        "recent_performance_window_days": 14,
        "weights": {"success_rate": 0.6, "latency": 0.3, "drops": 0.1},
        "latency_normalizer_ms": 1000.0,
        "max_freshness_bonus": 0.1,
        "freshness_half_life_seconds": 3600.0,
        "smoothing_alpha": 0.3,
    }

    def __init__(
        self,
        *,
        regions_dir: Optional[Path] = None,
        port_region_map: Optional[Dict[int, str]] = None,
        dry_run: bool = True,
    ) -> None:
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self.regions_dir = Path(regions_dir or REGIONS_DIR)
        self.port_region_map = {
            int(port): str(region)
            for port, region in (port_region_map or PROXY_PORTS).items()
        }
        self.dry_run = dry_run
        self._endpoints: Dict[str, List[EndpointInfo]] = defaultdict(list)
        self._endpoint_index: Dict[str, EndpointInfo] = {}
        self._region_aliases: Dict[str, str] = {}
        self._load_endpoints()
        self._normalise_port_region_map()

    # ------------------------------------------------------------------
    # Discovery helpers
    def _load_endpoints(self) -> None:
        if not self.regions_dir.exists():
            self.logger.warning("Regions directory missing", path=str(self.regions_dir))
            return
        for region_dir in sorted(self.regions_dir.iterdir()):
            if not region_dir.is_dir():
                continue
            region = region_dir.name
            endpoints: List[EndpointInfo] = []
            for ovpn_file in sorted(region_dir.glob("*.ovpn")):
                endpoint_id = f"{region}:{ovpn_file.stem}"
                info = EndpointInfo(
                    endpoint_id=endpoint_id,
                    region=region,
                    ovpn_path=ovpn_file,
                    hostname=ovpn_file.stem.replace("-", "."),
                )
                endpoints.append(info)
                self._endpoint_index[endpoint_id] = info
            if endpoints:
                self._endpoints[region] = endpoints
                self._register_region_alias(region)
        self.logger.debug(
            "Loaded VPN endpoints",
            regions=len(self._endpoints),
            endpoints=sum(len(v) for v in self._endpoints.values()),
        )

    # ------------------------------------------------------------------
    # Public API
    def list_regions(self) -> List[str]:
        return sorted(self._endpoints.keys())

    def get_endpoints(self, region: str, *, ordered: bool = True) -> List[EndpointInfo]:
        endpoints = list(self._endpoints.get(region, ()))
        if ordered:
            endpoints.sort(key=lambda endpoint: endpoint.current_score, reverse=True)
        return endpoints

    def resolve_region_for_port(self, port: int) -> Optional[str]:
        return self.port_region_map.get(port)

    # ------------------------------------------------------------------
    # Normalisation helpers
    @staticmethod
    def _canonicalise_region_name(region: str) -> str:
        cleaned = re.sub(r"[^a-z0-9]+", "-", region.strip().lower())
        return cleaned.strip("-")

    def _register_region_alias(self, region: str) -> None:
        canonical = self._canonicalise_region_name(region)
        if canonical:
            self._region_aliases.setdefault(canonical, region)

    def _normalise_port_region_map(self) -> None:
        if not self._region_aliases:
            return

        normalised: Dict[int, str] = {}
        for port, region in self.port_region_map.items():
            canonical = self._canonicalise_region_name(region)
            resolved = self._region_aliases.get(canonical)
            if resolved is None:
                resolved = next(
                    (
                        candidate
                        for candidate in self._region_aliases.values()
                        if candidate.lower() == region.lower()
                    ),
                    None,
                )
            if resolved is None:
                normalised[port] = region
                self.logger.warning(
                    "Region defined for port has no matching endpoints",
                    port=port,
                    region=region,
                )
                continue
            normalised[port] = resolved

        self.port_region_map = normalised

    def update_scoring_metrics(self, endpoint_id: str, metrics: Dict[str, float]) -> None:
        info = self._endpoint_index.get(endpoint_id)
        if not info:
            self.logger.warning("Unknown endpoint for metrics", endpoint=endpoint_id)
            return

        now = datetime.now(timezone.utc)
        weights = self.scoring_config["weights"]
        window = timedelta(days=self.scoring_config["recent_performance_window_days"])
        alpha = float(self.scoring_config["smoothing_alpha"])

        sample = MetricSample(
            timestamp=now,
            success_rate=float(metrics.get("success_rate", info.metrics.long_term_success)),
            latency_ms=float(metrics.get("latency_ms", info.metrics.long_term_latency_ms)),
            connection_drops=float(metrics.get("connection_drops", info.metrics.long_term_drops)),
        )
        info.metrics.add_sample(sample, window, alpha)

        recent = info.metrics.recent_metrics()
        normalized_success = self._clamp(recent["success_rate"], 0.0, 1.0)
        latency_norm = self._clamp(
            recent["latency_ms"] / self.scoring_config["latency_normalizer_ms"],
            0.0,
            1.0,
        )
        drop_norm = self._clamp(recent["connection_drops"], 0.0, 1.0)

        score = (
            (weights["success_rate"] * normalized_success)
            - (weights["latency"] * latency_norm)
            - (weights["drops"] * drop_norm)
            + self._freshness_bonus(info.last_used)
        )
        info.current_score = round(self._clamp(score, 0.0, 1.0), 4)

    def select_endpoint(self, region: str) -> Optional[EndpointInfo]:
        endpoints = self.get_endpoints(region, ordered=True)
        if not endpoints:
            self.logger.warning("No endpoints available", region=region)
            return None
        chosen = endpoints[0]
        chosen.last_used = datetime.now(timezone.utc).timestamp()
        self.logger.debug(
            "Selected endpoint",
            region=region,
            endpoint=chosen.endpoint_id,
            score=chosen.current_score,
        )
        return chosen

    # ------------------------------------------------------------------
    # Helper utilities
    @staticmethod
    def _clamp(value: float, lower: float, upper: float) -> float:
        return max(lower, min(upper, value))

    def _freshness_bonus(self, last_used: Optional[float]) -> float:
        if not last_used:
            return self.scoring_config["max_freshness_bonus"]
        idle_seconds = max(0.0, datetime.now(timezone.utc).timestamp() - last_used)
        half_life = self.scoring_config["freshness_half_life_seconds"]
        bonus = self.scoring_config["max_freshness_bonus"] * (1 - 0.5 ** (idle_seconds / half_life))
        return bonus

    def refresh_from_disk(self) -> None:
        """Re-scan the regions directory (primarily used by tests)."""

        self._endpoints.clear()
        self._endpoint_index.clear()
        self._load_endpoints()

    def ordered_endpoints(self, region: str) -> Iterable[EndpointInfo]:
        """Return endpoints ordered by current score for observability hooks."""

        return self.get_endpoints(region, ordered=True)
