"""Configuration loader for :mod:`nexus.runtime`."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional

from nexus.config import LISTENER_HOST, PROXY_PORTS, PROXY_PORT_REDISTRIBUTION


@dataclass(slots=True)
class MetricsServerConfig:
    enabled: bool = False
    host: str = "127.0.0.1"
    port: int = 8001

    def to_dict(self) -> dict:
        """Serialise the metrics server configuration into a JSON-ready dict."""

        return {
            "enabled": bool(self.enabled),
            "host": str(self.host),
            "port": int(self.port),
        }


@dataclass(slots=True)
class RuntimeConfig:
    """Strongly-typed representation of runtime settings."""

    host: str = LISTENER_HOST
    dry_run: bool = True
    metrics_interval: float = 30.0
    port_map: Dict[int, str] = field(default_factory=lambda: dict(PROXY_PORTS))
    port_redistribution: Dict[int, list[int]] = field(
        default_factory=lambda: {int(k): [int(v) for v in values] for k, values in PROXY_PORT_REDISTRIBUTION.items()}
    )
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

        raw_port_redistribution = data.get("port_redistribution", {})
        port_redistribution: Dict[int, list[int]] = {}
        for key, values in raw_port_redistribution.items():
            try:
                ingress = int(key)
            except (TypeError, ValueError):  # pragma: no cover - config error guard
                continue
            if not isinstance(values, (list, tuple)):
                continue
            converted = []
            for value in values:
                try:
                    converted.append(int(value))
                except (TypeError, ValueError):
                    continue
            if converted:
                port_redistribution[ingress] = converted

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
            port_redistribution=port_redistribution or {
                int(k): [int(v) for v in values]
                for k, values in PROXY_PORT_REDISTRIBUTION.items()
            },
            metrics_server=metrics_config,
        )

    def to_dict(self) -> dict:
        """Serialise the runtime configuration into a JSON-ready dictionary."""

        return {
            "host": str(self.host),
            "dry_run": bool(self.dry_run),
            "metrics_interval": float(self.metrics_interval),
            "port_map": {str(port): region for port, region in sorted(self.port_map.items())},
            "port_redistribution": {
                str(ingress): [int(port) for port in targets]
                for ingress, targets in sorted(self.port_redistribution.items())
            },
            "metrics_server": self.metrics_server.to_dict(),
        }

    def save(self, path: Path | str) -> None:
        """Persist the configuration to disk as JSON."""

        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as handle:
            json.dump(self.to_dict(), handle, indent=2, sort_keys=True)

