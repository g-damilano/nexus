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
class RoleCounts:
    """Role allocation counts for VPN connection pools."""

    main: int
    backup: int = 1
    discovery: int = 1

    def __post_init__(self) -> None:
        self.main = self._coerce(self.main, "main")
        self.backup = self._coerce(self.backup, "backup")
        self.discovery = self._coerce(self.discovery, "discovery")

        if self.main <= 0:
            raise ValueError("main role count must be a positive integer")
        if self.backup != 1:
            raise ValueError("backup role count must be exactly 1")
        if self.discovery != 1:
            raise ValueError("discovery role count must be exactly 1")

    @staticmethod
    def _coerce(value: Any, label: str) -> int:
        try:
            return int(value)
        except (TypeError, ValueError) as exc:  # pragma: no cover - defensive
            raise ValueError(f"{label} role count must be an integer") from exc

    @classmethod
    def from_config(cls, raw: Any, *, default_main: Optional[int] = None) -> "RoleCounts":
        if isinstance(raw, cls):
            return cls(main=raw.main, backup=raw.backup, discovery=raw.discovery)
        if isinstance(raw, (int, float)):
            return cls(main=raw)
        if isinstance(raw, Mapping):
            main_value = raw.get("main", default_main if default_main is not None else 1)
            backup_value = raw.get("backup", 1)
            discovery_value = raw.get("discovery", 1)
            return cls(main=main_value, backup=backup_value, discovery=discovery_value)
        raise ValueError("role configuration must be an integer or mapping")

    def to_dict(self) -> dict:
        return {
            "main": int(self.main),
            "backup": int(self.backup),
            "discovery": int(self.discovery),
        }


@dataclass(slots=True)
class RegionRoleSettings:
    """Configuration describing pool sizes for a region."""

    default: RoleCounts
    rotation_interval: float = 60.0

    def to_dict(self) -> dict:
        payload = self.default.to_dict()
        payload["rotation_interval"] = float(self.rotation_interval)
        return payload


def default_vpn_pool_roles() -> Dict[str, RegionRoleSettings]:
    """Return a fresh copy of the default VPN pool role configuration."""

    return _parse_vpn_pool_roles(VPN_POOL_ROLES)


def _parse_vpn_pool_roles(raw_roles: Mapping[Any, Any]) -> Dict[str, RegionRoleSettings]:
    parsed: Dict[str, RegionRoleSettings] = {}
    for region_key, region_value in raw_roles.items():
        region = str(region_key).strip() or "*"
        try:
            parsed[region] = _parse_region_role_settings(region, region_value)
        except ValueError as exc:
            raise ValueError(
                f"Invalid vpn_pool_roles entry for region '{region}': {exc}"
            ) from exc
    if "*" not in parsed:
        parsed["*"] = RegionRoleSettings(default=RoleCounts(main=1))
    return parsed


def _parse_region_role_settings(region: str, raw_region: Any) -> RegionRoleSettings:
    if isinstance(raw_region, RegionRoleSettings):
        port_overrides = getattr(raw_region, "port_overrides", {})
        special = getattr(raw_region, "special_listeners", None)
        if port_overrides or special:
            raise ValueError(
                "port-specific role overrides are no longer supported"
            )
        return RegionRoleSettings(
            default=RoleCounts.from_config(raw_region.default),
            rotation_interval=float(raw_region.rotation_interval),
        )
    if isinstance(raw_region, (int, float)):
        return RegionRoleSettings(
            default=RoleCounts.from_config(raw_region),
            rotation_interval=60.0,
        )
    if not isinstance(raw_region, Mapping):
        raise ValueError("region configuration must be a mapping or integer")

    if any(key in raw_region for key in ("ports", "port_roles")):
        ports_value = raw_region.get("ports") or raw_region.get("port_roles")
        if ports_value:
            raise ValueError("port-specific role overrides are not supported")

    try:
        default_roles = RoleCounts.from_config(raw_region, default_main=1)
    except ValueError as exc:
        raise ValueError(f"invalid role counts: {exc}") from exc

    rotation_interval = float(raw_region.get("rotation_interval", 60.0))

    return RegionRoleSettings(
        default=default_roles,
        rotation_interval=rotation_interval,
    )


@dataclass(frozen=True, slots=True)
class ServiceConfig:
    """Saved service intent; absent membership retains legacy region selection.

    An explicit empty tuple is a saved, inactive selection, never a wildcard.
    Applied revision is unknown until an application boundary records it.
    """

    service_id: str
    endpoint_ids: Optional[Tuple[str, ...]] = None
    desired_revision: int = 1
    applied_revision: Optional[int] = None

    def __post_init__(self) -> None:
        if not isinstance(self.service_id, str) or not self.service_id.strip():
            raise ValueError("service_id must be a non-empty string")
        if self.endpoint_ids is not None:
            if not isinstance(self.endpoint_ids, (list, tuple)):
                raise ValueError("endpoint_ids must be a list or tuple of endpoint IDs")
            for member_id in self.endpoint_ids:
                if not isinstance(member_id, str) or not member_id.strip():
                    raise ValueError("endpoint_ids must contain non-empty strings")
            object.__setattr__(self, "endpoint_ids", tuple(dict.fromkeys(self.endpoint_ids)))
        for label, revision in (
            ("desired_revision", self.desired_revision),
            ("applied_revision", self.applied_revision),
        ):
            if label == "applied_revision" and revision is None:
                continue
            if type(revision) is not int or revision <= 0:
                raise ValueError(f"{label} must be a positive integer")
        if self.applied_revision is not None and self.applied_revision > self.desired_revision:
            raise ValueError("applied_revision cannot exceed desired_revision")

    def validate_activation(self) -> None:
        """Reject explicit empty intent rather than activating legacy fallback."""

        if self.endpoint_ids == ():
            raise ValueError("explicit service selection is empty; activation is unsafe")

    @classmethod
    def from_config(cls, raw: Any) -> "ServiceConfig":
        if isinstance(raw, cls):
            return raw
        if not isinstance(raw, Mapping):
            raise ValueError("service configuration must be a mapping")
        allowed = {"service_id", "endpoint_ids", "desired_revision", "applied_revision"}
        if set(raw) - allowed:
            raise ValueError("unknown service configuration fields")
        if "service_id" not in raw:
            raise ValueError("service configuration requires service_id")
        return cls(**raw)

    def to_dict(self) -> dict:
        payload = {
            "service_id": self.service_id,
            "desired_revision": self.desired_revision,
            "applied_revision": self.applied_revision,
        }
        if self.endpoint_ids is not None:
            payload["endpoint_ids"] = list(self.endpoint_ids)
        return payload


def validate_services(
    services: Mapping[Any, Any],
    port_map: Mapping[int, str],
    redistribution: Mapping[int, list[int]],
) -> Dict[int, ServiceConfig]:
    """Validate and copy service intent for config and direct runtime boundaries."""

    if not isinstance(services, Mapping):
        raise ValueError("services must be a mapping keyed by listener port")
    parsed: Dict[int, ServiceConfig] = {}
    service_ids: set[str] = set()
    for raw_port, raw_service in services.items():
        if isinstance(raw_port, bool) or not isinstance(raw_port, (str, int)):
            raise ValueError("service port must be an integer listener port")
        try:
            port = int(raw_port)
        except ValueError as exc:
            raise ValueError("service port must be an integer listener port") from exc
        if port not in port_map or not 1 <= port <= 65535:
            raise ValueError("service port must exist in port_map")
        if port in parsed:
            raise ValueError("duplicate service listener port")
        service = ServiceConfig.from_config(raw_service)
        if service.service_id in service_ids:
            raise ValueError("service_id must be unique")
        service_ids.add(service.service_id)
        parsed[port] = service
    for ingress, targets in redistribution.items():
        service = parsed.get(ingress)
        if service is None or service.endpoint_ids is None:
            continue
        for target in targets:
            if target not in port_map:
                raise ValueError("redistribution destination must exist in port_map")
            destination = parsed.get(target)
            if destination is None or destination.endpoint_ids is None:
                raise ValueError("explicit ingress cannot redistribute to a legacy service")
            if not set(destination.endpoint_ids).issubset(service.endpoint_ids):
                raise ValueError("redistribution destination exceeds ingress membership")
    return parsed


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
    vpn_pool_roles: Dict[str, RegionRoleSettings] = field(default_factory=default_vpn_pool_roles)
    metrics_server: MetricsServerConfig = field(default_factory=MetricsServerConfig)
    credentials: Dict[str, Tuple[str, str]] = field(default_factory=dict)
    vpn_dns_fallback: Tuple[str, ...] = field(default_factory=tuple)
    vpn_dns_region_fallback: Dict[str, Tuple[str, ...]] = field(default_factory=dict)
    services: Dict[int, ServiceConfig] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.services = validate_services(
            self.services, self.port_map, self.port_redistribution
        )

    def service_for_port(self, port: int) -> Optional[ServiceConfig]:
        """Return saved service intent, or None for an unchanged legacy listener."""

        return self.services.get(port)

    def validate_services(self) -> None:
        """Check redistribution without widening an explicit ingress selection."""

        validate_services(self.services, self.port_map, self.port_redistribution)

    @classmethod
    def load(cls, path: Path | str) -> "RuntimeConfig":
        path = Path(path)
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: dict) -> "RuntimeConfig":
        """Parse an already-read document using the canonical legacy rules."""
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

        def _parse_dns_entries(raw_entries: Any) -> list[str]:
            entries: list[str] = []
            if raw_entries is None:
                return entries
            if isinstance(raw_entries, (str, int)):
                raw_iterable = [raw_entries]
            else:
                raw_iterable = raw_entries
            for raw_entry in raw_iterable or []:
                try:
                    candidate = str(ipaddress.ip_address(str(raw_entry).strip()))
                except ValueError:
                    continue
                if candidate not in entries:
                    entries.append(candidate)
            return entries

        fallback_dns: list[str] = []
        region_fallback_dns: Dict[str, Tuple[str, ...]] = {}
        raw_fallback = data.get("vpn_dns_fallback")
        if isinstance(raw_fallback, Mapping):
            fallback_dns = _parse_dns_entries(raw_fallback.get("default"))
            region_section = raw_fallback.get("regions")
            if isinstance(region_section, Mapping):
                region_iter = region_section.items()
            else:
                region_iter = (
                    (str(region), entries)
                    for region, entries in raw_fallback.items()
                    if region != "default"
                )
            for region, entries in region_iter:
                parsed = _parse_dns_entries(entries)
                if parsed:
                    region_fallback_dns[str(region)] = tuple(parsed)
        else:
            fallback_dns = _parse_dns_entries(raw_fallback or [])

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

        vpn_pool_roles = default_vpn_pool_roles()
        raw_vpn_roles = data.get("vpn_pool_roles")
        if isinstance(raw_vpn_roles, Mapping):
            overrides = _parse_vpn_pool_roles(raw_vpn_roles)
            vpn_pool_roles.update(overrides)

        return cls(
            host=str(data.get("host", LISTENER_HOST)),
            dry_run=bool(data.get("dry_run", True)),
            metrics_interval=float(data.get("metrics_interval", 30.0)),
            port_map=port_map or dict(PROXY_PORTS),
            port_redistribution=port_redistribution or {
                int(k): [int(v) for v in values]
                for k, values in PROXY_PORT_REDISTRIBUTION.items()
            },
            vpn_pool_roles=vpn_pool_roles,
            metrics_server=metrics_config,
            credentials=credentials,
            vpn_dns_fallback=tuple(fallback_dns),
            vpn_dns_region_fallback={region: tuple(values) for region, values in region_fallback_dns.items()},
            services=data.get("services", {}),
        )

    def to_dict(self) -> dict:
        """Serialise the runtime configuration into a JSON-ready dictionary."""

        payload = {
            "host": str(self.host),
            "dry_run": bool(self.dry_run),
            "metrics_interval": float(self.metrics_interval),
            "port_map": {str(port): region for port, region in sorted(self.port_map.items())},
            "port_redistribution": {
                str(ingress): [int(port) for port in targets]
                for ingress, targets in sorted(self.port_redistribution.items())
            },
            "vpn_pool_roles": {
                region: settings.to_dict()
                for region, settings in sorted(self.vpn_pool_roles.items())
            },
            "metrics_server": self.metrics_server.to_dict(),
        }

        if self.services:
            payload["services"] = {
                str(port): service.to_dict()
                for port, service in sorted(self.services.items())
            }

        if self.vpn_dns_region_fallback:
            payload["vpn_dns_fallback"] = {
                "default": list(self.vpn_dns_fallback),
                "regions": {
                    region: list(values)
                    for region, values in sorted(self.vpn_dns_region_fallback.items())
                },
            }
        else:
            payload["vpn_dns_fallback"] = list(self.vpn_dns_fallback)

        return payload

    def save(self, path: Path | str) -> None:
        """Persist the configuration to disk as JSON."""

        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as handle:
            json.dump(self.to_dict(), handle, indent=2, sort_keys=True)
            handle.write("\n")

