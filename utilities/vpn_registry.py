"""VPNRegistry implementation with adaptive scoring as per specification."""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Deque, Dict, List, Optional

from nexus.config import REGIONS_DIR, PROXY_PORTS
from nexus.logger import get_logger


@dataclass
class EndpointMetrics:
    success_rate: float = 0.0
    latency_ms: float = 0.0
    connection_drops: float = 0.0
    samples: int = 0
    history: Deque[Dict[str, float]] = field(default_factory=lambda: deque(maxlen=100))


@dataclass
class EndpointInfo:
    endpoint_id: str
    region: str
    ovpn_path: Path
    hostname: str
    current_score: float = 0.0
    metrics: EndpointMetrics = field(default_factory=EndpointMetrics)
    last_used: Optional[float] = None


class VPNRegistry:
    """Maintain endpoints and adaptive scoring for selection decisions."""

    def __init__(
        self,
        *,
        regions_dir: Optional[Path] = None,
        port_region_map: Optional[Dict[int, str]] = None,
        dry_run: bool = True,
    ) -> None:
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self.regions_dir = Path(regions_dir or REGIONS_DIR)
        self.port_region_map = {int(port): region for port, region in (port_region_map or PROXY_PORTS).items()}
        self.dry_run = dry_run
        self._endpoints: Dict[str, List[EndpointInfo]] = defaultdict(list)
        self._endpoint_index: Dict[str, EndpointInfo] = {}
        self._load_endpoints()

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
        self.logger.debug(
            "Loaded VPN endpoints",
            regions=len(self._endpoints),
            endpoints=sum(len(v) for v in self._endpoints.values()),
        )

    # ------------------------------------------------------------------
    # Public API
    def list_regions(self) -> List[str]:
        return sorted(self._endpoints.keys())

    def get_endpoints(self, region: str) -> List[EndpointInfo]:
        return list(self._endpoints.get(region, ()))

    def resolve_region_for_port(self, port: int) -> Optional[str]:
        return self.port_region_map.get(port)

    def update_scoring_metrics(self, endpoint_id: str, metrics: Dict[str, float]) -> None:
        info = self._endpoint_index.get(endpoint_id)
        if not info:
            self.logger.warning("Unknown endpoint for metrics", endpoint=endpoint_id)
            return
        data = info.metrics
        data.history.append(metrics)
        samples = len(data.history)
        success_rate = metrics.get("success_rate")
        latency = metrics.get("latency_ms")
        drops = metrics.get("connection_drops")
        if success_rate is not None:
            data.success_rate = self._smooth(data.success_rate, success_rate, samples)
        if latency is not None:
            data.latency_ms = self._smooth(data.latency_ms, latency, samples)
        if drops is not None:
            data.connection_drops = self._smooth(data.connection_drops, drops, samples)
        data.samples = samples
        info.current_score = self._calculate_score(info)

    def select_endpoint(self, region: str) -> Optional[EndpointInfo]:
        endpoints = self._endpoints.get(region)
        if not endpoints:
            self.logger.warning("No endpoints available", region=region)
            return None
        # Sort by current score descending, fallback to alphabetical
        ranked = sorted(
            endpoints,
            key=lambda e: (e.current_score, -len(e.metrics.history)),
            reverse=True,
        )
        chosen = ranked[0]
        self.logger.debug(
            "Selected endpoint",
            region=region,
            endpoint=chosen.endpoint_id,
            score=round(chosen.current_score, 3),
        )
        return chosen

    # ------------------------------------------------------------------
    # Internal scoring helpers
    def _smooth(self, current: float, incoming: float, samples: int) -> float:
        if samples <= 1:
            return incoming
        alpha = 2 / (1 + samples)
        return (incoming * alpha) + (current * (1 - alpha))

    def _calculate_score(self, endpoint: EndpointInfo) -> float:
        metrics = endpoint.metrics
        success_component = metrics.success_rate or 0.5
        latency_penalty = (metrics.latency_ms / 1000.0) if metrics.latency_ms else 0.1
        drop_penalty = metrics.connection_drops * 0.1
        freshness_bonus = 0.05 if metrics.history else 0.0
        score = max(0.0, success_component - latency_penalty - drop_penalty + freshness_bonus)
        return round(score, 4)
