"""Configuration loader for :mod:`nexus.runtime`."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional

from nexus.config import LISTENER_HOST, PROXY_PORTS


@dataclass(slots=True)
class MetricsServerConfig:
    enabled: bool = False
    host: str = "127.0.0.1"
    port: int = 8001


@dataclass(slots=True)
class RuntimeConfig:
    """Strongly-typed representation of runtime settings."""

    host: str = LISTENER_HOST
    dry_run: bool = True
    metrics_interval: float = 30.0
    port_map: Dict[int, str] = field(default_factory=lambda: dict(PROXY_PORTS))
    metrics_server: MetricsServerConfig = field(default_factory=MetricsServerConfig)

    @classmethod
    def load(cls, path: Path | str) -> "RuntimeConfig":
        path = Path(path)
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)

        raw_port_map = data.get("port_map") or data.get("ports") or {}
        port_map: Dict[int, str] = {}
        for key, value in raw_port_map.items():
            port_map[int(key)] = str(value)

        metrics_data = data.get("metrics_server", {})
        metrics_config = MetricsServerConfig(
            enabled=bool(metrics_data.get("enabled", False)),
            host=str(metrics_data.get("host", "127.0.0.1")),
            port=int(metrics_data.get("port", 8001)),
        )

        return cls(
            host=str(data.get("host", LISTENER_HOST)),
            dry_run=bool(data.get("dry_run", True)),
            metrics_interval=float(data.get("metrics_interval", 30.0)),
            port_map=port_map or dict(PROXY_PORTS),
            metrics_server=metrics_config,
        )

