"""Configuration loader for :mod:`nexus.runtime`."""
from __future__ import annotations

import json
import os
import ipaddress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Tuple

from nexus.config import (
    LISTENER_HOST,
    PROXY_PORTS,
    PROXY_PORT_REDISTRIBUTION,
    VPN_POOL_ROLES,
)
from nexus.utilities.secrets import SecretDecryptionError, decrypt_secret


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
    vpn_pool_roles: Dict[str, Dict[str, int]] = field(
        default_factory=lambda: {region: dict(counts) for region, counts in VPN_POOL_ROLES.items()}
    )
    port_roles: Dict[int, Dict[str, int]] = field(default_factory=dict)
    metrics_server: MetricsServerConfig = field(default_factory=MetricsServerConfig)
    credentials: Dict[str, Tuple[str, str]] = field(default_factory=dict)
    vpn_dns_fallback: Tuple[str, ...] = field(default_factory=tuple)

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

        default_role_templates: Dict[str, Dict[str, int]] = {}

        def _normalise_role_counts(
            location: str,
            raw_counts: Mapping[str, Any] | None,
            *,
            defaults: Mapping[str, Any] | None,
        ) -> Dict[str, int]:
            counts: Dict[str, int] = {}
            if defaults:
                for role, value in defaults.items():
                    if role not in {"main", "backup", "discovery"}:
                        continue
                    try:
                        counts[role] = int(value)
                    except (TypeError, ValueError) as exc:  # pragma: no cover - defensive
                        raise ValueError(
                            f"{location} default for role '{role}' must be an integer"
                        ) from exc
            if raw_counts:
                for role, value in raw_counts.items():
                    if role not in {"main", "backup", "discovery"}:
                        continue
                    try:
                        counts[role] = int(value)
                    except (TypeError, ValueError) as exc:
                        raise ValueError(
                            f"{location} value for role '{role}' must be an integer"
                        ) from exc
            for fixed in ("backup", "discovery"):
                value = counts.get(fixed)
                if value is None:
                    counts[fixed] = 1
                    continue
                if value != 1:
                    raise ValueError(f"{location} '{fixed}' role count must be exactly 1")
            main_count = counts.get("main")
            if main_count is None:
                raise ValueError(f"{location} must define a 'main' role count")
            if main_count <= 0:
                raise ValueError(f"{location} 'main' role count must be positive")
            counts["main"] = main_count
            counts.setdefault("backup", 1)
            counts.setdefault("discovery", 1)
            return counts

        for region, template in VPN_POOL_ROLES.items():
            default_role_templates[region] = _normalise_role_counts(
                f"default vpn_pool_roles[{region}]",
                template,
                defaults=None,
            )

        raw_region_roles = data.get("vpn_pool_roles") or {}
        vpn_pool_roles: Dict[str, Dict[str, int]] = {}
        for region, template in default_role_templates.items():
            vpn_pool_roles[region] = dict(template)
        for region, raw_counts in raw_region_roles.items():
            if not isinstance(raw_counts, Mapping):
                raise ValueError(f"vpn_pool_roles[{region}] must be an object")
            defaults = default_role_templates.get(region) or default_role_templates.get("*")
            vpn_pool_roles[region] = _normalise_role_counts(
                f"vpn_pool_roles[{region}]",
                raw_counts,
                defaults=defaults,
            )

        raw_port_roles = data.get("port_roles") or {}
        port_roles: Dict[int, Dict[str, int]] = {}
        for key, raw_counts in raw_port_roles.items():
            try:
                port = int(key)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Port role key '{key}' is not a valid integer") from exc
            if not isinstance(raw_counts, Mapping):
                raise ValueError(f"port_roles[{port}] must be an object")
            region_defaults: Mapping[str, int] | None = None
            region = port_map.get(port)
            if region and region in vpn_pool_roles:
                region_defaults = vpn_pool_roles[region]
            elif "*" in vpn_pool_roles:
                region_defaults = vpn_pool_roles["*"]
            port_roles[port] = _normalise_role_counts(
                f"port_roles[{port}]",
                raw_counts,
                defaults=region_defaults,
            )

        fallback_dns: list[str] = []
        for raw_entry in data.get("vpn_dns_fallback", []) or []:
            try:
                candidate = str(ipaddress.ip_address(str(raw_entry).strip()))
            except ValueError:
                continue
            if candidate not in fallback_dns:
                fallback_dns.append(candidate)

        credentials_section = data.get("credentials") or {}
        credential_entries = credentials_section.get("entries") or []
        credentials: Dict[str, Tuple[str, str]] = {}
        if credential_entries:
            decrypt_key: Optional[str] = None
            requires_decryption = any(
                "username_encrypted" in entry or "password_encrypted" in entry
                for entry in credential_entries
            )
            if requires_decryption:
                decrypt_key = credentials_section.get("fernet_key")
                if decrypt_key is None:
                    key_path_value = credentials_section.get("fernet_key_file")
                    if key_path_value:
                        key_path = Path(str(key_path_value))
                        try:
                            decrypt_key = key_path.read_text(encoding="utf-8").strip()
                        except OSError as exc:  # pragma: no cover - configuration error path
                            raise ValueError(
                                f"Unable to read Fernet key from '{key_path}'."
                            ) from exc
                if decrypt_key is None:
                    env_name = credentials_section.get("fernet_key_env", "NEXUS_CREDENTIAL_KEY")
                    decrypt_key = os.getenv(env_name)
                    if decrypt_key is None:
                        raise ValueError(
                            "Encrypted credentials provided but Fernet key was not found. "
                            "Set 'fernet_key' or expose the environment variable configured via "
                            "'fernet_key_env'."
                        )

            for entry in credential_entries:
                endpoint = entry.get("endpoint") or entry.get("vpn_endpoint") or entry.get("id")
                if not endpoint:
                    raise ValueError("Each credential entry must define an 'endpoint' identifier")

                username = entry.get("username")
                password = entry.get("password")

                encrypted_username = entry.get("username_encrypted")
                encrypted_password = entry.get("password_encrypted")

                if encrypted_username:
                    if decrypt_key is None:
                        raise ValueError("Encrypted username provided without configuring a Fernet key")
                    try:
                        username = decrypt_secret(str(encrypted_username), decrypt_key)
                    except SecretDecryptionError as exc:
                        raise ValueError("Failed to decrypt username for endpoint '%s'" % endpoint) from exc

                if encrypted_password:
                    if decrypt_key is None:
                        raise ValueError("Encrypted password provided without configuring a Fernet key")
                    try:
                        password = decrypt_secret(str(encrypted_password), decrypt_key)
                    except SecretDecryptionError as exc:
                        raise ValueError("Failed to decrypt password for endpoint '%s'" % endpoint) from exc

                if username is None or password is None:
                    raise ValueError(
                        "Credential entry for endpoint '%s' must define a username and password" % endpoint
                    )

                credentials[str(endpoint)] = (str(username), str(password))

        return cls(
            host=str(data.get("host", LISTENER_HOST)),
            dry_run=bool(data.get("dry_run", True)),
            metrics_interval=float(data.get("metrics_interval", 30.0)),
            port_map=port_map or dict(PROXY_PORTS),
            port_redistribution=port_redistribution or {
                int(k): [int(v) for v in values]
                for k, values in PROXY_PORT_REDISTRIBUTION.items()
            },
            vpn_pool_roles=vpn_pool_roles or {
                region: dict(counts) for region, counts in default_role_templates.items()
            },
            port_roles=port_roles,
            metrics_server=metrics_config,
            credentials=credentials,
            vpn_dns_fallback=tuple(fallback_dns),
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
            "vpn_pool_roles": {
                region: dict(counts) for region, counts in sorted(self.vpn_pool_roles.items())
            },
            "port_roles": {
                str(port): dict(counts) for port, counts in sorted(self.port_roles.items())
            },
            "metrics_server": self.metrics_server.to_dict(),
            "vpn_dns_fallback": list(self.vpn_dns_fallback),
        }

    def save(self, path: Path | str) -> None:
        """Persist the configuration to disk as JSON."""

        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as handle:
            json.dump(self.to_dict(), handle, indent=2, sort_keys=True)

