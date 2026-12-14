"""ConnectionExecutor handling per-endpoint VPN lifecycle (dry-run aware)."""
from __future__ import annotations

import asyncio
import contextlib
import json
from asyncio import subprocess as aio_subprocess
import ipaddress
import os
import random
import re
import socket
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Tuple

import aiohttp
from aiohttp import (
    BasicAuth,
    ClientError,
    ClientTimeout,
    client_exceptions,
)
from aiohttp.abc import AbstractResolver
from yarl import URL

from nexus.executors.base_executor import BaseExecutor
from nexus.logger import get_logger
from nexus.utilities.credentials_store import CredentialsStore, default_credentials_store
from nexus.utilities.vpn_registry import EndpointInfo
from nexus.utils.async_tools import QueuePolicy

_EMERGENCY_FALLBACK_DNS = (
    "1.1.1.1",
    "8.8.8.8",
    "9.9.9.9",
)

_DNS_OPTION_PATTERN = re.compile(
    r"dhcp-option\s+DNS6?\s+([0-9a-fA-F:.]+)", re.IGNORECASE
)
_TUN_DEVICE_PATTERN = re.compile(r"TUN/TAP device\s+([^\s]+)\s+opened", re.IGNORECASE)
_NET_IFACE_PATTERN = re.compile(r"net_iface\s*=\s*['\"]?([A-Za-z0-9_.:-]+)", re.IGNORECASE)
_DATA_CIPHERS_DIRECTIVE = re.compile(r"^\s*data-ciphers\b", re.IGNORECASE | re.MULTILINE)
_LEGACY_CIPHER_DIRECTIVE = re.compile(
    r"^\s*cipher\s+([^\s#;]+)", re.IGNORECASE | re.MULTILINE
)
_PING_AVG_LATENCY = re.compile(r"=\s*[^/=]+/([^/]+)/", re.IGNORECASE)
# P6: definitive authentication failure — a COMPLETE AUTH_FAILED token only.
# Bounded so embedded fragments (XAUTH_FAILEDY, MYAUTH_FAILED_TOKEN) never
# classify; the loose AUTH ... FAILED branch stays the legacy RuntimeError.
_AUTH_FAILED_TOKEN = re.compile(
    r"(?<![A-Za-z0-9_-])AUTH_FAILED(?![A-Za-z0-9_-])"
)
_DEFAULT_DATA_CIPHERS: tuple[str, ...] = ("AES-256-GCM", "AES-128-GCM")
_CAP_NET_ADMIN_BIT = 1 << 12


class OpenVPNAuthenticationRejected(RuntimeError):
    """OpenVPN server authoritatively rejected the supplied credentials.

    Raised ONLY at the definitive AUTH_FAILED token branch of stream
    consumption. Callers (including the provider-sample verifier child) may
    translate this typed failure into the ``auth_rejected`` classification;
    embedded/loose matches keep raising the generic RuntimeError.
    """


@dataclass(frozen=True, eq=False, slots=True)
class OwnerToken:
    """Opaque capability; only tokens registered by this executor are accepted."""


@dataclass(frozen=True, slots=True)
class ReleaseResult:
    """Physical endpoint disposition after releasing this owner's claims."""

    released: tuple[str, ...]
    retained: tuple[str, ...]


@dataclass(slots=True)
class _ServiceOwner:
    service_id: str
    config_revision: int
    closing: bool = False
    closed: bool = False
    claims: set[str] = field(default_factory=set)
    pending_releases: set[str] = field(default_factory=set)
    tasks: Dict[asyncio.Task, int] = field(default_factory=dict)
    pins: Dict[str, int] = field(default_factory=dict)
    idle: asyncio.Event = field(default_factory=asyncio.Event)


@dataclass(slots=True)
class _VPNConnection:
    """Track state for an OpenVPN subprocess bound to an endpoint."""

    process: aio_subprocess.Process
    ready: asyncio.Future[None]
    readers: Tuple[asyncio.Task[None], ...]
    monitor: Optional[asyncio.Task[None]]
    work_dir: Path
    auth_file: Path
    dns_servers: Tuple[str, ...] = ()
    interface_name: Optional[str] = None


class _InterfaceBindingUnsupported(RuntimeError):
    """Raised when socket binding to a device is not supported on this host."""


class InterfaceBindingError(RuntimeError):
    """Raised when a socket cannot be bound to the requested interface."""

    def __init__(self, interface: str, cause: BaseException) -> None:
        message = f"Unable to bind socket to interface {interface!r}: {cause}"
        super().__init__(message)
        self.interface = interface
        self.__cause__ = cause  # Preserve underlying reason for introspection.


@dataclass(slots=True)
class _DNSStrategy:
    source: str
    servers: Tuple[str, ...]
    persist: bool = False


@dataclass(slots=True)
class _CachedResolutionEntry:
    addresses: Tuple[str, ...]
    expires_at: float
    stale_expires_at: float


class _ResolutionCache:
    """In-memory cache for resolved upstream host addresses."""

    def __init__(self, *, ttl: float = 300.0, stale_ttl: float = 300.0) -> None:
        self._entries: Dict[Tuple[str, int], _CachedResolutionEntry] = {}
        self._ttl = float(ttl)
        self._stale_ttl = float(stale_ttl)

    def store(self, host: str, port: int, addresses: Iterable[str]) -> None:
        values = [str(addr).strip() for addr in addresses if str(addr).strip()]
        if not values:
            return
        now = time.monotonic()
        entry = _CachedResolutionEntry(
            addresses=tuple(values),
            expires_at=now + self._ttl,
            stale_expires_at=now + self._ttl + self._stale_ttl,
        )
        self._entries[(host, port)] = entry

    def lookup(self, host: str, port: int) -> Optional[Tuple[str, ...]]:
        entry = self._entries.get((host, port))
        if not entry:
            return None
        now = time.monotonic()
        if now <= entry.expires_at:
            return entry.addresses
        if now > entry.stale_expires_at:
            self._entries.pop((host, port), None)
        return None

    def lookup_stale(self, host: str, port: int) -> Optional[Tuple[str, ...]]:
        entry = self._entries.get((host, port))
        if not entry:
            return None
        now = time.monotonic()
        if now <= entry.stale_expires_at and now > entry.expires_at:
            return entry.addresses
        if now > entry.stale_expires_at:
            self._entries.pop((host, port), None)
        return None

    def invalidate(self, host: str, port: int) -> None:
        self._entries.pop((host, port), None)


def _serialise_payload(payload: Any) -> str:
    try:
        return json.dumps(payload, sort_keys=True, default=str)
    except TypeError:
        return repr(payload)


def _records_from_addresses(hostname: str, port: int, addresses: Iterable[str]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for addr in addresses:
        try:
            ip_obj = ipaddress.ip_address(addr)
        except ValueError:
            continue
        family = socket.AF_INET6 if ip_obj.version == 6 else socket.AF_INET
        records.append(
            {
                "hostname": hostname,
                "host": ip_obj.compressed,
                "port": port,
                "family": family,
                "proto": socket.IPPROTO_TCP,
                "flags": socket.AI_NUMERICHOST,
            }
        )
    return records


class _CachedResolver(AbstractResolver):
    """Resolver that prefers cached responses but falls back to another resolver."""

    def __init__(
        self,
        *,
        base: AbstractResolver,
        cache: _ResolutionCache,
        source: str,
        event_callback,
        logger,
    ) -> None:
        self._base = base
        self._cache = cache
        self._source = source
        self._event_callback = event_callback
        self._logger = logger

    async def resolve(self, host: str, port: int = 0, family: int = socket.AF_UNSPEC) -> list[dict[str, Any]]:  # type: ignore[override]
        cached = self._cache.lookup(host, port)
        if cached:
            self._event_callback(self._source, "cache_hit")
            return _records_from_addresses(host, port, cached)

        try:
            result = await self._base.resolve(host, port, family=family)
        except OSError as exc:
            stale = self._cache.lookup_stale(host, port)
            if stale:
                self._logger.warning(
                    "DNS resolver unavailable, using stale cache entry",
                    host=host,
                    port=port,
                    source=self._source,
                    error=str(exc),
                )
                self._event_callback(self._source, "cache_stale")
                return _records_from_addresses(host, port, stale)
            self._event_callback(self._source, "failure")
            raise

        addresses = tuple(entry.get("host") for entry in result if entry.get("host"))
        if addresses:
            self._cache.store(host, port, addresses)
        self._event_callback(self._source, "success")
        return result

    async def close(self) -> None:
        await self._base.close()


class _ConnectorSetupError(RuntimeError):
    """Raised when a DNS strategy cannot produce a usable connector."""

class ConnectionExecutor(BaseExecutor):
    queue_policy = QueuePolicy(max_size=200, concurrency=8, backpressure="drop")

    def _log_payload(
        self,
        log_method: Callable[..., None],
        message: str,
        payload: Any,
        **fields: Any,
    ) -> None:
        payload_repr = _serialise_payload(payload)
        log_method(f"{message} – payload: {payload_repr}", payload=payload, **fields)

    def __init__(
        self,
        *,
        credentials_store: Optional[CredentialsStore] = None,
        dry_run: bool = True,
        fallback_dns_servers: Optional[Iterable[str]] = None,
        region_fallback_dns: Optional[Mapping[str, Iterable[str]]] = None,
        prometheus_collector: Optional[Any] = None,
        state_path: Optional[Path] = None,
        egress_probe_urls: Optional[Iterable[str]] = None,
        egress_probe_timeout: float | None = None,
        ignore_redirect_gateway: bool = True,
        suppress_redirect_gateway: Optional[bool] = None,
    ) -> None:
        super().__init__(
            name=self.__class__.__name__,
            queue_policy=self.queue_policy,
            dry_run=dry_run,
        )
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self.credentials_store = credentials_store or default_credentials_store
        self._connections: Dict[str, _VPNConnection] = {}
        self._connection_locks: Dict[str, asyncio.Lock] = {}
        # Event-loop-local bookkeeping: no await occurs while modifying records.
        self._owners: Dict[OwnerToken, _ServiceOwner] = {}
        self._legacy_claims: set[str] = set()
        self._active_pins: Dict[str, int] = {}
        self._ownership_tasks: Dict[asyncio.Task, int] = {}
        self._ownership_idle = asyncio.Event()
        self._ownership_idle.set()
        self._ownership_shutdown = False
        self._connection_start_timeout = 45.0
        self._fallback_dns_servers: Tuple[str, ...] = ()
        self._region_fallback_dns: Dict[str, Tuple[str, ...]] = {}
        self._logged_fallback_dns = False
        self._openvpn_data_cipher_support: bool | None = None
        self._persisted_dns_servers: Dict[str, Tuple[str, ...]] = {}
        self._prometheus = prometheus_collector
        self._ipv6_available = self._detect_ipv6_support()
        if suppress_redirect_gateway is not None:
            ignore_redirect_gateway = bool(suppress_redirect_gateway)
            self.logger.debug(
                "Deprecated suppress_redirect_gateway parameter provided – treating as ignore_redirect_gateway",
            )
        if not self._ipv6_available:
            self.logger.info(
                "IPv6 support unavailable – suppressing IPv6 routes",
            )
        self._emergency_dns_servers = self._normalise_dns_servers(
            _EMERGENCY_FALLBACK_DNS,
            label="emergency_fallback",
        )
        self._logged_emergency_dns = False
        if not self._has_net_admin_capability():
            self.logger.warning(
                "Process lacks NET_ADMIN capability; OpenVPN may fail to configure routes",
            )
        self._host_resolution_cache = _ResolutionCache(ttl=300.0, stale_ttl=300.0)
        self._latency_probe_count = 3
        self._latency_probe_timeout = 10.0
        self._dns_probe_timeout = 5.0
        default_egress_urls: Tuple[str, ...] = (
            "https://api.ipify.org?format=json",
            "https://ifconfig.me/ip",
            "https://icanhazip.com",
            "http://api.ipify.org?format=json",
            "http://ifconfig.me/ip",
            "http://icanhazip.com",
        )
        configured_urls = [
            str(url).strip()
            for url in (egress_probe_urls or default_egress_urls)
            if str(url).strip()
        ]
        self._egress_probe_urls: Tuple[str, ...] = tuple(dict.fromkeys(configured_urls))
        self._egress_probe_timeout = (
            float(egress_probe_timeout)
            if egress_probe_timeout is not None
            else 5.0
        )
        self._ignore_redirect_gateway = bool(ignore_redirect_gateway)
        if state_path:
            self._dns_state_path = Path(state_path)
        else:
            env_path = os.getenv("NEXUS_DNS_STATE")
            if env_path:
                self._dns_state_path = Path(env_path).expanduser()
            else:
                self._dns_state_path = Path(tempfile.gettempdir()) / "nexus_dns_servers.json"
        self._load_persisted_dns_servers()
        self.set_fallback_dns_servers(
            fallback_dns_servers,
            region_map=region_fallback_dns,
        )

    def _detect_ipv6_support(self) -> bool:
        if not socket.has_ipv6:
            self.logger.debug("Python runtime reports IPv6 unavailable")
            return False

        disable_flags = (
            Path("/proc/sys/net/ipv6/conf/all/disable_ipv6"),
            Path("/proc/sys/net/ipv6/conf/default/disable_ipv6"),
        )
        for flag_path in disable_flags:
            try:
                contents = flag_path.read_text(encoding="utf-8").strip()
            except FileNotFoundError:
                continue
            except OSError as exc:
                self.logger.debug(
                    "Unable to inspect IPv6 disable flag",
                    path=str(flag_path),
                    error=str(exc),
                )
                continue
            if contents and contents[0] == "1":
                self.logger.debug(
                    "Detected IPv6 disable flag",
                    path=str(flag_path),
                    value=contents,
                )
                return False

        return True

    def _has_net_admin_capability(self) -> bool:
        status_path = Path("/proc/self/status")
        try:
            data = status_path.read_text(encoding="utf-8")
        except OSError as exc:
            self.logger.debug(
                "Unable to read process capability status",
                path=str(status_path),
                error=str(exc),
            )
            return False

        for line in data.splitlines():
            if line.startswith("CapEff:"):
                parts = line.split()
                if len(parts) < 2:
                    return False
                try:
                    effective_caps = int(parts[1], 16)
                except ValueError:
                    return False
                return bool(effective_caps & _CAP_NET_ADMIN_BIT)

        return False

    def _log_connection_result(
        self,
        transaction_id: str,
        endpoint_id: str,
        result: Dict[str, Any],
    ) -> None:
        """Emit a structured log entry for completed VPN transactions."""

        status = result.get("status", "unknown")
        status_code = result.get("status_code")
        latency = result.get("latency_ms")
        extra: Dict[str, Any] = {
            "transaction_id": transaction_id,
            "endpoint": endpoint_id,
            "status": status,
        }
        if status_code is not None:
            extra["status_code"] = status_code
        if latency is not None:
            extra["latency_ms"] = latency

        self.logger.info("Connection attempt finished", **extra)

    def _emit_connection_result_log(
        self,
        transaction_id: str,
        endpoint_id: str,
        result: Dict[str, Any],
    ) -> None:
        """Invoke the connection-result logger if present.

        Older runtime builds invoked ``perform_connection`` without bundling the
        logging helper.  Using ``getattr`` with a default keeps the new
        diagnostics compatible with those deployments while still logging when
        the helper exists (the common case for the source tree).
        """

        log_method = getattr(self, "_log_connection_result", None)
        if callable(log_method):
            log_method(transaction_id, endpoint_id, result)

    def _normalise_dns_servers(self, servers: Iterable[str] | None, *, label: str = "dns") -> Tuple[str, ...]:
        normalised: list[str] = []
        seen: set[str] = set()
        if not servers:
            return tuple()
        for entry in servers:
            raw = str(entry).strip()
            if not raw:
                continue
            try:
                ip_obj = ipaddress.ip_address(raw)
            except ValueError:
                self.logger.debug(
                    "Skipping invalid DNS server entry",
                    entry=raw,
                    context=label,
                )
                continue
            if ip_obj.version == 6 and not self._ipv6_available:
                self.logger.debug(
                    "Omitting IPv6 DNS server due to missing IPv6 support",
                    server=ip_obj.compressed,
                    context=label,
                )
                continue
            candidate = ip_obj.compressed
            if candidate in seen:
                continue
            seen.add(candidate)
            normalised.append(candidate)
        return tuple(normalised)

    def set_fallback_dns_servers(
        self,
        servers: Optional[Iterable[str] | Mapping[str, Iterable[str]]] = None,
        *,
        region_map: Optional[Mapping[str, Iterable[str]]] = None,
    ) -> None:
        """Configure resolver fallbacks used when VPN connections provide no DNS."""

        default_entries: Iterable[str] = ()
        aggregated_region_map: Dict[str, Iterable[str]] = {}

        if isinstance(servers, Mapping):
            default_entries = servers.get("default", ())
            raw_regions = servers.get("regions")
            if isinstance(raw_regions, Mapping):
                aggregated_region_map.update({str(k): v for k, v in raw_regions.items()})
            else:
                aggregated_region_map.update(
                    {str(k): v for k, v in servers.items() if k != "default"}
                )
        elif servers is not None:
            default_entries = servers

        if region_map:
            aggregated_region_map.update({str(k): v for k, v in region_map.items()})

        configured_default = self._normalise_dns_servers(
            default_entries,
            label="fallback[default]",
        )
        if configured_default:
            self._fallback_dns_servers = configured_default
            self._logged_emergency_dns = False
        elif self._emergency_dns_servers:
            if not self._logged_emergency_dns:
                self.logger.warning(
                    "No fallback DNS configured – applying emergency defaults",
                    emergency_dns=list(self._emergency_dns_servers),
                )
                self._logged_emergency_dns = True
            self._fallback_dns_servers = self._emergency_dns_servers
        else:
            self._fallback_dns_servers = tuple()
            self._logged_emergency_dns = False
        self._region_fallback_dns = {}
        for region, values in aggregated_region_map.items():
            normalised = self._normalise_dns_servers(values, label=f"fallback[{region}]")
            if normalised:
                self._region_fallback_dns[region] = normalised
        self._logged_fallback_dns = False

    def _load_persisted_dns_servers(self) -> None:
        if not getattr(self, "_dns_state_path", None):
            return
        try:
            if not self._dns_state_path.exists():
                return
            with self._dns_state_path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
        except Exception as exc:  # pragma: no cover - best-effort persistence
            self.logger.warning(
                "Failed to load persisted DNS servers",
                path=str(self._dns_state_path),
                error=str(exc),
            )
            return

        if not isinstance(data, dict):
            return

        for endpoint_id, values in data.items():
            normalised = self._normalise_dns_servers(
                values,
                label=f"persisted[{endpoint_id}]",
            )
            if normalised:
                self._persisted_dns_servers[str(endpoint_id)] = normalised

    def _persist_dns_servers(self, endpoint_id: str, servers: Tuple[str, ...]) -> None:
        if not getattr(self, "_dns_state_path", None):
            return
        if servers:
            self._persisted_dns_servers[endpoint_id] = servers
        else:
            self._persisted_dns_servers.pop(endpoint_id, None)

        payload = {
            key: list(values)
            for key, values in sorted(self._persisted_dns_servers.items())
            if values
        }

        try:  # pragma: no cover - filesystem errors depend on runtime env
            self._dns_state_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self._dns_state_path.with_suffix(".tmp")
            with tmp_path.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, sort_keys=True)
            tmp_path.replace(self._dns_state_path)
        except Exception as exc:
            self.logger.warning(
                "Failed to persist DNS servers",
                endpoint=endpoint_id,
                path=str(self._dns_state_path),
                error=str(exc),
            )

    def _record_dns_event(self, source: str, outcome: str) -> None:
        if self._prometheus:
            try:
                self._prometheus.observe_dns_resolution(source=source, outcome=outcome)
            except Exception:  # pragma: no cover - observability is best effort
                self.logger.debug(
                    "Prometheus collector rejected DNS metric",
                    source=source,
                    outcome=outcome,
                )

    def _build_dns_strategies(
        self,
        endpoint: EndpointInfo,
        connection_state: Optional[_VPNConnection],
    ) -> list[_DNSStrategy]:
        strategies: list[_DNSStrategy] = []
        seen: set[Tuple[str, Tuple[str, ...]]] = set()

        def add_strategy(source: str, servers: Tuple[str, ...], *, persist: bool = False) -> None:
            key = (source, servers)
            if key in seen:
                return
            seen.add(key)
            if not servers and source != "system":
                return
            strategies.append(_DNSStrategy(source=source, servers=servers, persist=persist))

        has_active_dns = bool(connection_state and connection_state.dns_servers)

        if has_active_dns:
            add_strategy("vpn", connection_state.dns_servers, persist=True)  # type: ignore[arg-type]

        persisted = self._persisted_dns_servers.get(endpoint.endpoint_id)
        region_servers = self._region_fallback_dns.get(endpoint.region)
        if (
            persisted
            and not has_active_dns
            and not self._fallback_dns_servers
            and not region_servers
        ):
            add_strategy("vpn_persisted", persisted, persist=True)

        if region_servers:
            add_strategy(f"region:{endpoint.region}", region_servers)

        if self._fallback_dns_servers:
            add_strategy("fallback", self._fallback_dns_servers, persist=True)

        add_strategy("system", tuple())
        return strategies

    def _create_connector(self, strategy: _DNSStrategy) -> aiohttp.TCPConnector:
        nameservers = list(strategy.servers)
        try:
            base_resolver = aiohttp.AsyncResolver(
                nameservers=nameservers or None
            )
        except Exception as exc:
            self.logger.warning(
                "Failed to configure DNS resolver",
                source=strategy.source,
                dns_servers=nameservers,
                error=str(exc),
            )
            self._record_dns_event(strategy.source, "init_failure")
            raise _ConnectorSetupError(str(exc)) from exc

        resolver = _CachedResolver(
            base=base_resolver,
            cache=self._host_resolution_cache,
            source=strategy.source,
            event_callback=self._record_dns_event,
            logger=self.logger,
        )
        return aiohttp.TCPConnector(resolver=resolver, ttl_dns_cache=0)

    def _lock_for(self, endpoint_id: str) -> asyncio.Lock:
        lock = self._connection_locks.get(endpoint_id)
        if lock is None:
            lock = asyncio.Lock()
            self._connection_locks[endpoint_id] = lock
        return lock

    async def perform_connection(
        self,
        transaction: Dict[str, Any],
        endpoint: EndpointInfo,
        *,
        owner: Optional[OwnerToken] = None,
    ) -> Dict[str, Any]:
        task = self._pin(endpoint.endpoint_id, owner)
        if owner is None:
            self._legacy_claims.add(endpoint.endpoint_id)
        try:
            return await self._perform_connection(transaction, endpoint, owner=owner)
        finally:
            await self._finish_operation(endpoint.endpoint_id, owner, task)

    async def _perform_connection(
        self,
        transaction: Dict[str, Any],
        endpoint: EndpointInfo,
        *,
        owner: Optional[OwnerToken],
    ) -> Dict[str, Any]:
        transaction_id = transaction.get("transaction_id", "-")
        if self.dry_run:
            await asyncio.sleep(0.01)
            latency = random.uniform(30, 80)
            self.logger.debug(
                "Dry-run perform_connection",
                transaction_id=transaction_id,
                endpoint=endpoint.endpoint_id,
            )
            result = {
                "transaction_id": transaction_id,
                "status": "success",
                "status_code": 200,
                "endpoint": endpoint.endpoint_id,
                "latency_ms": latency,
                "body": transaction.get("request", {}).get("body", b""),
                "headers": {},
            }
            self._emit_connection_result_log(
                transaction_id, endpoint.endpoint_id, result
            )
            return result

        async def _run() -> Dict[str, Any]:
            if owner is None:
                await self._ensure_connection(endpoint)
            else:
                # The outer request owns admission and its pin across retries.
                # Graceful close blocks new calls, not this admitted operation.
                await self._connect_admitted(endpoint, owner)
            result = await self._execute_connection(transaction, endpoint)
            result.setdefault("headers", {})
            return result

        result = await self.attempt_with_retry(
            _run,
            transaction_id=transaction_id,
            endpoint=endpoint.endpoint_id,
        )
        self._emit_connection_result_log(
            transaction_id, endpoint.endpoint_id, result
        )
        return result

    async def _ensure_connection(self, endpoint: EndpointInfo) -> None:
        if self.dry_run:
            return
        await self.connect(endpoint)

    async def _execute_connection(self, transaction: Dict[str, Any], endpoint: EndpointInfo) -> Dict[str, Any]:
        transaction_id = transaction.get("transaction_id", "-")
        request = transaction.get("request", {})
        method = str(request.get("method", "GET")).upper()
        path = str(request.get("path", "/"))
        headers: Dict[str, str] = {
            str(key): str(value)
            for key, value in request.get("headers", {}).items()
        }
        body = request.get("body", b"")
        if isinstance(body, str):
            body_bytes = body.encode("utf-8")
        elif isinstance(body, (bytes, bytearray)):
            body_bytes = bytes(body)
        else:
            body_bytes = str(body).encode("utf-8")

        metadata = transaction.get("wrap_metadata", {})
        follow_redirect = bool(metadata.get("follow_redirect", True))

        creds = self.credentials_store.get_credentials(endpoint.endpoint_id)
        if not creds:
            self.logger.debug(
                "No credentials cached for endpoint",
                endpoint=endpoint.endpoint_id,
            )

        url, outbound_host = self._build_target_url(path, headers, metadata, endpoint)

        timeout_total_ms = metadata.get("timeout_ms")
        timeout_connect_ms = metadata.get("connection_timeout_ms")
        timeout = ClientTimeout(
            total=(timeout_total_ms / 1000.0) if timeout_total_ms else None,
            connect=(timeout_connect_ms / 1000.0) if timeout_connect_ms else None,
        )

        verify_ssl = metadata.get("verify_ssl")
        ssl: Optional[bool]
        if verify_ssl is None:
            ssl = None
        else:
            ssl = bool(verify_ssl)

        auth = BasicAuth(*creds) if creds else None

        request_headers = {
            key: value
            for key, value in headers.items()
            if key.lower() != "host"
        }
        if outbound_host:
            request_headers["Host"] = outbound_host

        request_snapshot = {
            "method": method,
            "path": path,
            "url": str(url),
            "headers": request_headers,
            "follow_redirect": follow_redirect,
            "verify_ssl": verify_ssl,
            "timeout_total_ms": timeout_total_ms,
            "timeout_connect_ms": timeout_connect_ms,
            "body_length": len(body_bytes) if body_bytes else 0,
        }

        start = time.perf_counter()
        url_obj = URL(str(url))
        target_host = url_obj.host
        if not target_host:
            raise RuntimeError("Unable to determine upstream host for transaction")
        target_port = url_obj.port or (443 if url_obj.scheme == "https" else 80)

        connection_state = self._connections.get(endpoint.endpoint_id)

        strategies = self._build_dns_strategies(endpoint, connection_state)
        last_dns_exc: Optional[client_exceptions.ClientConnectorDNSError] = None
        chosen_strategy: Optional[_DNSStrategy] = None
        result_payload: Optional[Dict[str, Any]] = None

        async def _issue_request(
            connector_override: aiohttp.BaseConnector,
            *,
            allow_redirects_override: Optional[bool] = None,
        ) -> Dict[str, Any]:
            session_kwargs = {"timeout": timeout, "connector": connector_override}

            async with aiohttp.ClientSession(**session_kwargs) as session:
                async with session.request(
                    method,
                    url,
                    data=body_bytes if body_bytes else None,
                    headers=request_headers,
                    allow_redirects=(
                        follow_redirect
                        if allow_redirects_override is None
                        else allow_redirects_override
                    ),
                    auth=auth,
                    ssl=ssl,
                ) as response:
                    response_body = await response.read()
                    latency_ms = round((time.perf_counter() - start) * 1000, 3)
                    response_headers = dict(response.headers)
                    self.logger.debug(
                        "Connection executed",
                        transaction_id=transaction_id,
                        endpoint=endpoint.endpoint_id,
                        status=response.status,
                        latency_ms=latency_ms,
                    )
                    return {
                        "transaction_id": transaction_id,
                        "status": "success",
                        "status_code": response.status,
                        "execution_scope": "live",
                        "endpoint": endpoint.endpoint_id,
                        "latency_ms": latency_ms,
                        "body": response_body,
                        "headers": response_headers,
                    }

        async def _attempt_strategy(strategy: _DNSStrategy) -> Dict[str, Any]:
            allow_redirects_override: Optional[bool] = None
            while True:
                connector: Optional[aiohttp.BaseConnector] = None
                try:
                    if strategy.servers:
                        connector = self._create_connector(strategy)
                except _ConnectorSetupError as setup_exc:
                    raise setup_exc
                try:
                    return await _issue_request(
                        connector,
                        allow_redirects_override=allow_redirects_override,
                    )
                except client_exceptions.TooManyRedirects as redirect_exc:
                    redirect_history = [
                        {
                            "status": entry.status,
                            "location": entry.headers.get("Location"),
                            "url": str(entry.url),
                        }
                        for entry in getattr(redirect_exc, "history", []) or []
                    ]
                    self.logger.warning(
                        "Too many redirects encountered",
                        transaction_id=transaction_id,
                        endpoint=endpoint.endpoint_id,
                        strategy=strategy.source,
                        redirect_count=len(redirect_history),
                        redirect_history=redirect_history,
                    )
                    if follow_redirect and allow_redirects_override is None:
                        request_snapshot["follow_redirect"] = False
                        allow_redirects_override = False
                        continue
                    raise
                finally:
                    if connector is not None:
                        await connector.close()

        try:
            for attempt_index, strategy in enumerate(strategies, start=1):
                self.logger.debug(
                    "Attempting outbound request with DNS strategy",
                    transaction_id=transaction_id,
                    endpoint=endpoint.endpoint_id,
                    strategy=strategy.source,
                    dns_servers=list(strategy.servers),
                    attempt=attempt_index,
                )
                try:
                    result_payload = await _attempt_strategy(strategy)
                except _ConnectorSetupError as connector_exc:
                    self.logger.warning(
                        "Skipping DNS strategy due to resolver setup failure",
                        transaction_id=transaction_id,
                        endpoint=endpoint.endpoint_id,
                        strategy=strategy.source,
                        dns_servers=list(strategy.servers),
                        error=str(connector_exc),
                    )
                    continue
                except client_exceptions.ClientConnectorDNSError as dns_exc:
                    last_dns_exc = dns_exc
                    self.logger.warning(
                        "DNS lookup failed",
                        transaction_id=transaction_id,
                        endpoint=endpoint.endpoint_id,
                        strategy=strategy.source,
                        dns_servers=list(strategy.servers),
                        error=str(dns_exc),
                    )
                    self._host_resolution_cache.invalidate(target_host, target_port)
                    if strategy.source in {"vpn", "vpn_persisted"}:
                        raise
                    continue

                chosen_strategy = strategy
                break

            if result_payload is None or chosen_strategy is None:
                if last_dns_exc:
                    raise last_dns_exc
                raise RuntimeError("DNS resolution exhausted all strategies")

            if chosen_strategy.persist:
                if connection_state:
                    connection_state.dns_servers = chosen_strategy.servers
                self._persist_dns_servers(endpoint.endpoint_id, chosen_strategy.servers)

            if chosen_strategy.source not in {"vpn", "vpn_persisted"}:
                self.logger.info(
                    "DNS fallback strategy applied",
                    transaction_id=transaction_id,
                    endpoint=endpoint.endpoint_id,
                    strategy=chosen_strategy.source,
                    dns_servers=list(chosen_strategy.servers),
                )
                if chosen_strategy.source == "fallback" and not self._logged_fallback_dns:
                    self._logged_fallback_dns = True

            return result_payload
        except (asyncio.TimeoutError, ClientError) as exc:
            latency_ms = round((time.perf_counter() - start) * 1000, 3)
            request_summary = json.dumps(request_snapshot, sort_keys=True)
            self.logger.error(
                f"Connection attempt failed after {latency_ms:.3f}ms for {method} {url}: {exc} | request={request_summary}",
                transaction_id=transaction_id,
                endpoint=endpoint.endpoint_id,
                error=str(exc),
                latency_ms=latency_ms,
                request=request_snapshot,
                exception=exc,
            )
            raise RuntimeError(
                f"connection failure after {latency_ms:.3f}ms for {method} {url}: {exc}"
            ) from exc

    def _build_target_url(
        self,
        path: str,
        headers: Dict[str, str],
        metadata: Dict[str, Any],
        endpoint: EndpointInfo,
    ) -> Tuple[str, str]:
        """Resolve the upstream URL and host header for the outbound request."""

        raw_path = path or "/"
        host_header = headers.get("Host") or headers.get("host")

        def _normalise_authority(candidate: str) -> Optional[str]:
            candidate = candidate.strip()
            if not candidate:
                return None
            try:
                parsed = URL(candidate)
            except ValueError:
                try:
                    parsed = URL(f"http://{candidate}")
                except ValueError:
                    return candidate
            authority = parsed.raw_authority
            if authority:
                return authority
            if parsed.host:
                if parsed.port:
                    return f"{parsed.host}:{parsed.port}"
                return parsed.host
            return candidate

        if raw_path.startswith("http://") or raw_path.startswith("https://"):
            url_obj = URL(raw_path)
            if not url_obj.host:
                raise RuntimeError("Unable to parse upstream host from absolute URL")
            outbound_host = url_obj.raw_authority or url_obj.host
            return str(url_obj), outbound_host

        authority_sources = (
            host_header,
            metadata.get("upstream_host"),
            endpoint.hostname,
        )
        authority = next(
            (value for value in authority_sources if value),
            None,
        )
        if not authority:
            raise RuntimeError("Unable to resolve upstream host for transaction")

        normalised_authority = _normalise_authority(str(authority))
        if not normalised_authority:
            raise RuntimeError("Unable to resolve upstream host for transaction")

        scheme = metadata.get("upstream_scheme")
        if scheme:
            scheme = str(scheme)
        else:
            upstream_port = metadata.get("upstream_port")
            parsed_authority = None
            try:
                parsed_authority = URL(f"http://{normalised_authority}")
            except ValueError:
                parsed_authority = None
            if upstream_port:
                try:
                    if int(upstream_port) == 443:
                        scheme = "https"
                except (TypeError, ValueError):
                    scheme = None
            if not scheme and parsed_authority and parsed_authority.port == 443:
                scheme = "https"
            scheme = scheme or "http"

        normalised_path = raw_path if raw_path.startswith("/") else f"/{raw_path}"
        url_obj = URL(f"{scheme}://{normalised_authority}{normalised_path}")
        outbound_host = url_obj.raw_authority or normalised_authority
        return str(url_obj), outbound_host

    async def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:  # pragma: no cover
        return await self.perform_connection(payload["transaction"], payload["endpoint"])

    async def inject_credentials(self, endpoint: EndpointInfo, username: str, password: str) -> None:
        self.credentials_store.set_credentials(endpoint.endpoint_id, username, password)

    def register_owner(self, service_id: str, config_revision: int) -> OwnerToken:
        """Register one applied generation; close it before replacing it."""
        if self._ownership_shutdown:
            raise RuntimeError("Executor is shut down")
        if not isinstance(service_id, str) or not service_id.strip():
            raise ValueError("service_id must be non-empty")
        if type(config_revision) is not int or config_revision < 0:
            raise ValueError("config_revision must be a non-negative integer")
        if any(
            state.service_id == service_id and not state.closed
            for state in self._owners.values()
        ):
            raise RuntimeError("Close the previous service generation before registering another")
        token = OwnerToken()
        self._owners[token] = _ServiceOwner(service_id, config_revision)
        self._owners[token].idle.set()
        return token

    def _owner(self, owner: OwnerToken, *, require_open: bool = False) -> _ServiceOwner:
        state = self._owners.get(owner)
        if state is None:
            raise ValueError("Unknown owner token")
        if require_open and (state.closing or self._ownership_shutdown):
            raise RuntimeError("Service owner is closing or closed")
        return state

    def _pin(self, endpoint_id: str, owner: Optional[OwnerToken]) -> asyncio.Task:
        if self._ownership_shutdown:
            raise RuntimeError("Executor is shut down")
        state = self._owner(owner, require_open=True) if owner is not None else None
        task = asyncio.current_task()
        assert task is not None
        self._active_pins[endpoint_id] = self._active_pins.get(endpoint_id, 0) + 1
        self._ownership_tasks[task] = self._ownership_tasks.get(task, 0) + 1
        self._ownership_idle.clear()
        if state is not None:
            state.tasks[task] = state.tasks.get(task, 0) + 1
            state.pins[endpoint_id] = state.pins.get(endpoint_id, 0) + 1
            state.idle.clear()
        return task

    def _unpin(self, endpoint_id: str, owner: Optional[OwnerToken], task: asyncio.Task) -> None:
        mappings = [(self._active_pins, endpoint_id), (self._ownership_tasks, task)]
        if owner is not None:
            state = self._owner(owner)
            mappings.extend(((state.tasks, task), (state.pins, endpoint_id)))
        for mapping, key in mappings:
            mapping[key] -= 1
            if not mapping[key]:
                del mapping[key]
        if owner is not None and not state.tasks:
            state.idle.set()
        if not self._ownership_tasks:
            self._ownership_idle.set()

    async def _finish_operation(
        self, endpoint_id: str, owner: Optional[OwnerToken], task: asyncio.Task
    ) -> None:
        state = self._owner(owner) if owner is not None else None
        if state is not None:
            # Publish responsibility before signalling idle: a concurrent close
            # must find this endpoint even when its claim was already released.
            state.pending_releases.add(endpoint_id)
        self._unpin(endpoint_id, owner, task)
        await self._release_unused(endpoint_id)
        if state is not None:
            state.pending_releases.discard(endpoint_id)

    def _endpoint_in_use(self, endpoint_id: str) -> bool:
        return (
            endpoint_id in self._legacy_claims
            or bool(self._active_pins.get(endpoint_id))
            or any(endpoint_id in state.claims for state in self._owners.values())
        )

    async def _release_unused(self, endpoint_id: str) -> bool:
        async with self._lock_for(endpoint_id):
            if self._endpoint_in_use(endpoint_id):
                return False
            existing = self._connections.get(endpoint_id)
            if existing is not None:
                await self._terminate_tracked_connection(endpoint_id, existing)
            return True

    async def _terminate_tracked_connection(self, endpoint_id: str, connection: _VPNConnection) -> None:
        """Caller holds the endpoint lock; cancellation must not orphan a process."""
        cleanup = asyncio.create_task(self._terminate_connection(endpoint_id, connection))
        cancelled = False
        while not cleanup.done():
            try:
                await asyncio.shield(cleanup)
            except asyncio.CancelledError:
                cancelled = True
        cleanup.result()
        if self._connections.get(endpoint_id) is connection:
            self._connections.pop(endpoint_id, None)
        if cancelled:
            raise asyncio.CancelledError

    async def release_endpoint(self, owner: OwnerToken, endpoint_id: str) -> ReleaseResult:
        """Drop only this claim; active operations and other claims retain it."""
        state = self._owner(owner)
        # Cleanup responsibility is not a claim: it must not retain a shared
        # tunnel, but must survive a failed/cancelled teardown for close retry.
        state.pending_releases.add(endpoint_id)
        state.claims.discard(endpoint_id)
        released = await self._release_unused(endpoint_id)
        state.pending_releases.discard(endpoint_id)
        return ReleaseResult((endpoint_id,) if released else (), () if released else (endpoint_id,))

    async def close_owner(self, owner: OwnerToken, *, drain_timeout: float) -> ReleaseResult:
        """Reject new work, drain, cancel overdue work, then release claims.

        drain_timeout is the grace period, not a hard cleanup deadline. A task
        suppressing cancellation must finish before its tunnel can be released.
        """
        if drain_timeout < 0:
            raise ValueError("drain_timeout must be non-negative")
        state = self._owner(owner)
        if asyncio.current_task() in state.tasks:
            raise RuntimeError("Cannot close an owner from its active operation")
        state.closing = True
        endpoints = set(state.claims) | set(state.pins) | set(state.pending_releases)
        if state.tasks:
            try:
                await asyncio.wait_for(state.idle.wait(), timeout=drain_timeout)
            except asyncio.TimeoutError:
                pending = set(state.tasks)
                for task in pending:
                    task.cancel()
                # Wait for operation cleanup, not completion of callers which
                # may continue doing unrelated work after their request returns.
                await state.idle.wait()
        released, retained = [], []
        for endpoint_id in sorted(endpoints | state.claims | state.pending_releases):
            result = await self.release_endpoint(owner, endpoint_id)
            released.extend(result.released)
            retained.extend(result.retained)
        state.closed = True
        return ReleaseResult(tuple(released), tuple(retained))

    async def connect(
        self, endpoint: EndpointInfo, *, owner: Optional[OwnerToken] = None
    ) -> None:
        task = self._pin(endpoint.endpoint_id, owner)
        try:
            await self._connect_admitted(endpoint, owner)
        finally:
            await self._finish_operation(endpoint.endpoint_id, owner, task)

    async def _connect_admitted(self, endpoint: EndpointInfo, owner: Optional[OwnerToken]) -> None:
        """Reuse existing admission; never infer permission for a new public call."""
        if self._ownership_shutdown:
            raise RuntimeError("Executor is shut down")
        state = self._owner(owner) if owner is not None else None
        if state is not None and (
            not state.tasks.get(asyncio.current_task())
            or not state.pins.get(endpoint.endpoint_id)
        ):
            raise RuntimeError("Connection requires an admitted owner operation")
        await self._connect(endpoint)
        if state is None:
            self._legacy_claims.add(endpoint.endpoint_id)
        else:
            state.claims.add(endpoint.endpoint_id)

    async def _connect(self, endpoint: EndpointInfo) -> None:
        if self.dry_run:
            self.logger.debug("Dry-run connect skipped", endpoint=endpoint.endpoint_id)
            return

        lock = self._lock_for(endpoint.endpoint_id)
        async with lock:
            existing = self._connections.get(endpoint.endpoint_id)
            if existing and existing.process.returncode is None:
                try:
                    await asyncio.wait_for(asyncio.shield(existing.ready), timeout=self._connection_start_timeout)
                except asyncio.TimeoutError:
                    self.logger.warning(
                        "Existing VPN connection did not finish initialising in time",
                        endpoint=endpoint.endpoint_id,
                    )
                return

            if existing:
                self._connections.pop(endpoint.endpoint_id, None)
                await self._cleanup_connection(endpoint.endpoint_id, existing)

            credentials = self.credentials_store.get_credentials(endpoint.endpoint_id)
            if not credentials:
                raise RuntimeError(f"No credentials configured for endpoint '{endpoint.endpoint_id}'")

            if not endpoint.ovpn_path.exists():
                raise RuntimeError(
                    f"OVPN configuration missing for endpoint '{endpoint.endpoint_id}': {endpoint.ovpn_path}"
                )

            self.logger.info(
                "Starting VPN connection",
                endpoint=endpoint.endpoint_id,
                config=str(endpoint.ovpn_path),
            )

            connection = await self._spawn_openvpn(endpoint, credentials)
            self._connections[endpoint.endpoint_id] = connection

            try:
                await asyncio.wait_for(asyncio.shield(connection.ready), timeout=self._connection_start_timeout)
            except Exception:
                await self._terminate_connection(endpoint.endpoint_id, connection)
                self._connections.pop(endpoint.endpoint_id, None)
                raise

            if connection.ready.done() and not connection.ready.cancelled():
                exc = connection.ready.exception()
                if exc:
                    await self._terminate_connection(endpoint.endpoint_id, connection)
                    self._connections.pop(endpoint.endpoint_id, None)
                    raise exc

            self.logger.info("VPN connection established", endpoint=endpoint.endpoint_id)

    async def disconnect(self, endpoint: EndpointInfo) -> None:
        self._legacy_claims.discard(endpoint.endpoint_id)
        lock = self._lock_for(endpoint.endpoint_id)
        async with lock:
            # Legacy-only calls retain their destructive behavior. In mixed mode
            # legacy callers cannot destroy another service's claim/request.
            if any(
                endpoint.endpoint_id in state.claims
                or state.pins.get(endpoint.endpoint_id)
                for state in self._owners.values()
            ):
                return
            existing = self._connections.get(endpoint.endpoint_id)
            if not existing:
                return
            await self._terminate_tracked_connection(endpoint.endpoint_id, existing)
            self.logger.info("VPN connection terminated", endpoint=endpoint.endpoint_id)

    def _hydrate_connection_state(
        self, endpoint: EndpointInfo, connection: _VPNConnection
    ) -> None:
        if connection.dns_servers:
            return
        persisted = self._persisted_dns_servers.get(endpoint.endpoint_id)
        if not persisted:
            return
        connection.dns_servers = persisted
        self.logger.debug(
            "Restored persisted DNS servers for connection",
            endpoint=endpoint.endpoint_id,
            dns_servers=connection.dns_servers,
        )

    @staticmethod
    def _expected_egress_ip(endpoint: EndpointInfo) -> Optional[str]:
        host = (endpoint.hostname or "").strip()
        if not host:
            return None
        try:
            return ipaddress.ip_address(host).compressed
        except ValueError:
            return None

    @staticmethod
    def _normalise_ip_candidate(value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        candidate = value.strip()
        if not candidate:
            return None
        try:
            return ipaddress.ip_address(candidate).compressed
        except ValueError:
            return None

    def _extract_ip_from_payload(self, payload: str) -> Optional[str]:
        text = (payload or "").strip()
        if not text:
            return None

        direct = self._normalise_ip_candidate(text)
        if direct:
            return direct

        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            data = None

        if data is not None:
            stack: list[Any] = [data]
            while stack:
                item = stack.pop()
                if isinstance(item, (list, tuple, set)):
                    stack.extend(item)
                    continue
                if isinstance(item, dict):
                    stack.extend(item.values())
                    continue
                if isinstance(item, (int, float)):
                    candidate = self._normalise_ip_candidate(str(item))
                else:
                    candidate = self._normalise_ip_candidate(str(item))
                if candidate:
                    return candidate

        for fragment in re.split(r"[^0-9A-Fa-f:.]+", text):
            candidate = self._normalise_ip_candidate(fragment)
            if candidate:
                return candidate

        return None

    def _create_interface_bound_connector(
        self, interface_name: str, *, binding_evidence: Optional[Dict[str, int]] = None
    ) -> aiohttp.BaseConnector:
        if not interface_name:
            raise ValueError("Interface name must be a non-empty string")
        bind_option = getattr(socket, "SO_BINDTODEVICE", None)
        if bind_option is None:
            raise _InterfaceBindingUnsupported(
                "SO_BINDTODEVICE is not available on this platform"
            )

        encoded = interface_name.encode("utf-8", "ignore")
        if b"\x00" not in encoded:
            encoded += b"\x00"

        def socket_factory(address_info: Tuple[Any, ...]) -> socket.socket:
            family = address_info[0]
            socktype = address_info[1]
            proto = address_info[2]
            sock = socket.socket(family=family, type=socktype, proto=proto)
            try:
                sock.setsockopt(socket.SOL_SOCKET, bind_option, encoded)
            except OSError as exc:
                if binding_evidence is not None:
                    binding_evidence["failed_sockets"] += 1
                sock.close()
                raise InterfaceBindingError(interface_name, exc) from exc
            if binding_evidence is not None:
                binding_evidence["bound_sockets"] += 1
            return sock

        return aiohttp.TCPConnector(socket_factory=socket_factory, force_close=True)

    @staticmethod
    def _is_interface_binding_error(exc: BaseException) -> bool:
        seen: set[int] = set()
        current: Optional[BaseException] = exc
        while current and id(current) not in seen:
            seen.add(id(current))
            if isinstance(current, InterfaceBindingError):
                return True
            current = current.__cause__ or current.__context__
        return False

    async def _probe_egress_identity(
        self, endpoint: EndpointInfo, connection: _VPNConnection
    ) -> Tuple[Optional[str], List[Dict[str, Any]]]:
        diagnostics: List[Dict[str, Any]] = []
        if not self._egress_probe_urls:
            return None, diagnostics

        timeout = ClientTimeout(total=self._egress_probe_timeout)
        interface_name = connection.interface_name
        binding_enabled = bool(interface_name) and hasattr(socket, "SO_BINDTODEVICE")
        unbound_reason = "missing_interface" if not interface_name else "binding_option_unavailable"
        binding_warning_emitted = False
        if not interface_name:
            self.logger.warning(
                "Cannot enforce egress leak test reliability; probes cannot bind to a tunnel interface",
                endpoint=endpoint.endpoint_id,
            )
        elif not hasattr(socket, "SO_BINDTODEVICE"):
            self.logger.warning(
                "SO_BINDTODEVICE unavailable; leak probes will use default routing",
                endpoint=endpoint.endpoint_id,
                interface=interface_name,
            )

        observed_ip: Optional[str] = None
        stop_after_success = False
        for url in self._egress_probe_urls:
            if stop_after_success:
                break

            url_obj = URL(url)
            binding_attempts: List[Dict[str, Any]] = []
            while True:
                connector: Optional[aiohttp.BaseConnector] = None
                binding_evidence = {"bound_sockets": 0, "failed_sockets": 0}
                session_kwargs: Dict[str, Any] = {"timeout": timeout}
                if binding_enabled and interface_name:
                    try:
                        connector = self._create_interface_bound_connector(
                            interface_name, binding_evidence=binding_evidence
                        )
                    except InterfaceBindingError as exc:
                        binding_enabled = False
                        unbound_reason = "interface_binding_failed"
                        binding_attempts.append({"binding_status": "failed", "reason": unbound_reason,
                                                 **binding_evidence})
                        if not binding_warning_emitted:
                            self.logger.warning(
                                "Failed to bind leak probe to interface; falling back to default routing",
                                endpoint=endpoint.endpoint_id,
                                interface=interface_name,
                                error=str(exc),
                            )
                            binding_warning_emitted = True
                        continue
                    except _InterfaceBindingUnsupported as exc:
                        binding_enabled = False
                        unbound_reason = "binding_unsupported"
                        binding_attempts.append({"binding_status": "unbound", "reason": unbound_reason,
                                                 **binding_evidence})
                        if not binding_warning_emitted:
                            self.logger.warning(
                                "Interface binding unsupported; leak probes will use default routing",
                                endpoint=endpoint.endpoint_id,
                                interface=interface_name,
                                error=str(exc),
                            )
                            binding_warning_emitted = True
                        continue
                    else:
                        session_kwargs["connector"] = connector

                start = time.perf_counter()
                probe_result: Dict[str, Any] = {"url": url}
                def record_binding(*, failed: bool = False) -> None:
                    # Connector creation and interface presence are not evidence
                    # that its socket factory actually bound this request.
                    status = ("failed" if failed or binding_evidence["failed_sockets"]
                              else "bound" if connector is not None and binding_evidence["bound_sockets"]
                              else "unknown" if connector is not None else "unbound")
                    reason = ("interface_binding_failed" if status == "failed"
                              else "binding_not_observed" if status == "unknown"
                              else unbound_reason if status == "unbound" else None)
                    binding_attempts.append({"binding_status": status, "reason": reason, **binding_evidence})
                    probe_result.update(binding_status=status, binding_attempts=list(binding_attempts))

                session = aiohttp.ClientSession(**session_kwargs)
                try:
                    async with session.get(url, allow_redirects=False) as response:
                        body = await response.text()
                        probe_result["status"] = getattr(response, "status", None)
                        status = probe_result["status"]
                        probe_result["http_success"] = type(status) is int and 200 <= status < 300
                        reason = getattr(response, "reason", None)
                        if reason:
                            probe_result["reason"] = reason
                        headers = getattr(response, "headers", None)
                        if headers and isinstance(headers, Mapping):
                            content_type = headers.get("Content-Type")
                        else:
                            content_type = None
                        if content_type:
                            probe_result["content_type"] = content_type
                        probe_result["latency_ms"] = round(
                            (time.perf_counter() - start) * 1000,
                            3,
                        )
                except Exception as exc:
                    elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
                    message = str(exc) or repr(exc)
                    probe_result.update(
                        {
                            "success": False,
                            "error": message,
                            "error_type": type(exc).__name__,
                            "latency_ms": elapsed_ms,
                        }
                    )
                    record_binding(failed=self._is_interface_binding_error(exc))
                    if binding_enabled and connector and self._is_interface_binding_error(exc):
                        binding_enabled = False
                        unbound_reason = "interface_binding_failed"
                        if not binding_warning_emitted:
                            self.logger.warning(
                                "Encountered interface binding error; leak probes will use default routing",
                                endpoint=endpoint.endpoint_id,
                                interface=interface_name,
                                error=str(exc),
                            )
                            binding_warning_emitted = True
                        await self._close_session(session)
                        await connector.close()
                        continue
                    diagnostics.append(probe_result)
                    await self._close_session(session)
                    if connector:
                        await connector.close()
                    break

                record_binding()
                candidate = self._extract_ip_from_payload(body)
                if candidate:
                    probe_result["success"] = True
                    probe_result["ip"] = candidate
                    if observed_ip is None:
                        observed_ip = candidate
                    diagnostics.append(probe_result)
                    await self._close_session(session)
                    if connector:
                        await connector.close()
                    if url_obj.scheme.lower() == "https":
                        stop_after_success = True
                    break

                probe_result["success"] = False
                if probe_result.get("status", 0) >= 400:
                    probe_result["error"] = f"http_error_{probe_result['status']}"
                else:
                    probe_result["error"] = "ip_not_detected"
                snippet = body.strip()
                if snippet:
                    probe_result["body_sample"] = snippet[:200]
                diagnostics.append(probe_result)
                await self._close_session(session)
                if connector:
                    await connector.close()
                break

        return observed_ip, diagnostics

    @staticmethod
    def _egress_verification(
        expected_ip: Optional[str], observed_ip: Optional[str], probes: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Diagnostic evidence only, never runtime admission or routing policy."""
        attempts = [attempt for probe in probes
                    for attempt in (probe.get("binding_attempts") or [])]
        statuses = [attempt.get("binding_status") for attempt in attempts]
        complete_binding = bool(probes) and all(
            probe.get("binding_attempts") and probe.get("binding_status") == "bound"
            and all(attempt.get("binding_status") == "bound"
                    and type(attempt.get("bound_sockets")) is int and attempt["bound_sockets"] > 0
                    and type(attempt.get("failed_sockets")) is int and attempt["failed_sockets"] == 0
                    for attempt in probe["binding_attempts"]) for probe in probes)
        binding = ("not_attempted" if not probes else "unknown" if not statuses
                   else "unbound" if "unbound" in statuses else "failed" if "failed" in statuses
                   else "bound" if complete_binding else "unknown")
        if not isinstance(expected_ip, str) or not expected_ip:
            reason = "expected_ip_unknown"
        elif observed_ip is None:
            reason = "egress_unverified"
        elif observed_ip != expected_ip:
            reason = "ip_mismatch"
        elif any(probe.get("ip") and probe["ip"] != observed_ip for probe in probes):
            reason = "conflicting_observations"
        elif binding != "bound":
            reason = next((attempt["reason"] for attempt in attempts if attempt.get("reason")),
                          "binding_not_observed")
        elif not any(probe.get("ip") == observed_ip and probe.get("success") is True
                     and probe.get("http_success") is True and type(probe.get("status")) is int
                     and 200 <= probe["status"] < 300 for probe in probes):
            reason = "http_success_unverified"
        else:
            reason = None
        return {"identity_verified": reason is None, "binding_status": binding,
                "verification_scope": "interface_bound_identity" if reason is None else "unverified_diagnostic",
                "unverified_reason": reason}

    async def _close_session(self, session: aiohttp.ClientSession) -> None:
        closer = getattr(session, "close", None)
        if closer is None:
            return
        try:
            result = closer()
        except TypeError:
            result = closer  # type: ignore[assignment]
        if asyncio.iscoroutine(result) or isinstance(result, asyncio.Future):
            await result  # type: ignore[awaitable-required]

    def _build_interface_bound_connector(
        self, interface_name: str
    ) -> Optional[aiohttp.BaseConnector]:
        interface = interface_name.strip()
        if not interface:
            return None

        option = getattr(socket, "SO_BINDTODEVICE", None)
        if option is None:
            self.logger.warning(
                "Platform does not support SO_BINDTODEVICE; cannot bind egress probe",
                interface=interface,
            )
            return None

        try:
            encoded_interface = interface.encode("utf-8")
        except UnicodeEncodeError as exc:
            self.logger.warning(
                "Unable to encode interface name for egress probe binding",
                interface=interface,
                error=str(exc),
            )
            return None

        if not encoded_interface.endswith(b"\0"):
            encoded_interface += b"\0"

        def _socket_factory(addr_info: Tuple[Any, ...]) -> socket.socket:
            family, sock_type, proto = addr_info[:3]
            sock = socket.socket(family, sock_type, proto)
            try:
                sock.setsockopt(socket.SOL_SOCKET, option, encoded_interface)
            except OSError as exc:
                self.logger.warning(
                    "Failed to bind egress probe socket to interface",
                    interface=interface,
                    error=str(exc),
                )
            return sock

        try:
            return aiohttp.TCPConnector(socket_factory=_socket_factory)
        except Exception as exc:
            self.logger.warning(
                "Unable to create egress probe connector",
                interface=interface,
                error=str(exc),
            )
            return None

    async def run_leak_test(self, endpoint: EndpointInfo) -> Dict[str, Any]:
        """Inspect the live tunnel for obvious leak indicators."""

        if self.dry_run:
            self.logger.debug("Skipping VPN leak test in dry-run mode", endpoint=endpoint.endpoint_id)
            return {
                "leak_detected": False,
                "indicators": [],
                "warnings": [],
                "observed_ip": None,
                "detected_ip": None,
                "skipped": True,
                "reason": "dry_run",
                "identity_verified": False,
                "binding_status": "not_attempted",
                "verification_scope": "unverified_diagnostic",
                "unverified_reason": "dry_run",
            }

        connection_state = self._connections.get(endpoint.endpoint_id)
        if not connection_state or connection_state.process.returncode is not None:
            self.logger.error(
                "Unable to run VPN leak test without an active connection",
                endpoint=endpoint.endpoint_id,
            )
            return {
                "leak_detected": True,
                "indicators": ["no_active_connection"],
                "warnings": [],
                "dns_servers": (),
                "interface": None,
                "expected_ip": self._expected_egress_ip(endpoint),
                "observed_ip": None,
                "detected_ip": None,
                "probe_results": [],
                "observed_ip_candidates": [],
                "skipped": False,
                "identity_verified": False,
                "binding_status": "not_attempted",
                "verification_scope": "unverified_diagnostic",
                "unverified_reason": "no_active_connection",
            }

        self._hydrate_connection_state(endpoint, connection_state)

        warnings: list[str] = []
        if not connection_state.dns_servers:
            warnings.append("missing_dns_servers")
        if not connection_state.interface_name:
            warnings.append("missing_interface")

        expected_ip = self._expected_egress_ip(endpoint)
        if expected_ip is None:
            warnings.append("expected_ip_unknown")

        if not self._egress_probe_urls:
            warnings.append("missing_egress_probes")
            observed_ip = None
            probe_results = []
        else:
            try:
                observed_ip, probe_results = await self._probe_egress_identity(
                    endpoint, connection_state
                )
            except Exception as exc:  # pragma: no cover - defensive guard
                self.logger.error(
                    "VPN leak test encountered an unexpected error",
                    endpoint=endpoint.endpoint_id,
                    exception=exc,
                )
                return {
                    "leak_detected": True,
                    "indicators": ["unexpected_exception"],
                    "warnings": warnings,
                    "dns_servers": connection_state.dns_servers,
                    "interface": connection_state.interface_name,
                    "expected_ip": expected_ip,
                    "observed_ip": None,
                    "detected_ip": None,
                    "probe_results": [],
                    "observed_ip_candidates": [],
                    "skipped": False,
                    "error": str(exc),
                    "identity_verified": False,
                    "binding_status": "unknown",
                    "verification_scope": "unverified_diagnostic",
                    "unverified_reason": "probe_error",
                }

        observed_ip_candidates = [
            result["ip"]
            for result in probe_results
            if result.get("ip")
        ]

        leak_indicators: list[str] = []
        leak_detected = False
        if observed_ip is None:
            leak_detected = True
            leak_indicators.append("egress_unverified")
        elif expected_ip and observed_ip != expected_ip:
            leak_detected = True
            leak_indicators.append("ip_mismatch")

        verification = self._egress_verification(expected_ip, observed_ip, probe_results)
        log_payload = {
            "endpoint": endpoint.endpoint_id,
            "leak_detected": leak_detected,
            "indicators": leak_indicators or None,
            "warnings": warnings or None,
            "expected_ip": expected_ip,
            "observed_ip": observed_ip,
            "detected_ip": observed_ip,
            "observed_ip_candidates": observed_ip_candidates or None,
            "probe_results": probe_results or None,
            "dns_servers": connection_state.dns_servers or None,
            "interface": connection_state.interface_name,
            **verification,
        }

        if verification["identity_verified"]:
            self.logger.info("VPN leak test verified tunnel egress", **log_payload)
        elif leak_detected:
            summary = self._summarize_leak_failure(log_payload)
            self.logger.error(
                f"VPN egress diagnostic unverified – details: {summary}",
                **log_payload,
            )
        else:
            self.logger.warning("VPN egress diagnostic unverified; IP observation is best effort", **log_payload)

        return {
            "leak_detected": leak_detected,
            "indicators": leak_indicators,
            "warnings": warnings,
            "dns_servers": connection_state.dns_servers,
            "interface": connection_state.interface_name,
            "expected_ip": expected_ip,
            "observed_ip": observed_ip,
            "detected_ip": observed_ip,
            "observed_ip_candidates": observed_ip_candidates,
            "probe_results": probe_results,
            "skipped": False,
            **verification,
        }

    @staticmethod
    def _summarize_leak_failure(payload: Dict[str, Any]) -> str:
        """Render a compact JSON summary for leak-test failures."""

        filtered: Dict[str, Any] = {}
        for key, value in payload.items():
            if value is None:
                continue
            if isinstance(value, (list, tuple, dict)) and not value:
                continue
            filtered[key] = value
        try:
            return json.dumps(filtered, sort_keys=True)
        except (TypeError, ValueError):
            return ", ".join(f"{key}={value!r}" for key, value in filtered.items()) or "{}"

    async def _probe_dns_server(self, server: str) -> Dict[str, Any]:
        """Attempt to establish a TCP connection to a DNS server."""

        start = time.perf_counter()
        try:
            _reader, writer = await asyncio.wait_for(
                asyncio.open_connection(server, 53),
                timeout=self._dns_probe_timeout,
            )
            writer.close()
            with contextlib.suppress(Exception):
                await writer.wait_closed()
            latency_ms = round((time.perf_counter() - start) * 1000, 3)
            return {
                "success": True,
                "server": server,
                "latency_ms": latency_ms,
            }
        except Exception as exc:
            return {
                "success": False,
                "server": server,
                "error": str(exc),
            }

    @staticmethod
    def _summarise_dns_failures(failure_reasons: Iterable[Dict[str, Any]]) -> str:
        parts: List[str] = []
        for reason in failure_reasons:
            code = str(reason.get("code", "unknown"))
            if code == "dns_server_unreachable":
                server = reason.get("server") or "unknown"
                source = reason.get("source") or "unknown"
                detail = reason.get("error")
                fragment = f"{server} via {source}"
                if detail:
                    fragment += f" ({detail})"
                parts.append(f"unreachable resolver {fragment}")
            elif code == "missing_dhcp_dns":
                parts.append("DHCP did not advertise DNS servers")
            elif code == "no_active_connection":
                parts.append("no active VPN connection")
            elif code == "no_dns_servers_validated":
                parts.append("no resolvers passed validation")
            elif code == "dry_run":
                parts.append("dry-run mode")
            else:
                parts.append(code)
        return "; ".join(parts)

    @staticmethod
    def _summarise_validated_servers(
        validated_servers: Iterable[Dict[str, Any]], *, used_fallback: bool
    ) -> str:
        parts: List[str] = []
        for entry in validated_servers:
            server = entry.get("server", "unknown")
            source = entry.get("source", "unknown")
            latency = entry.get("latency_ms")
            latency_text = f" {latency} ms" if latency is not None else ""
            parts.append(f"{server} via {source}{latency_text}")
        summary = ", ".join(parts)
        if used_fallback:
            if summary:
                summary += "; "
            summary += "fallback resolvers applied"
        return summary

    async def run_dns_diagnostics(self, endpoint: EndpointInfo) -> Dict[str, Any]:
        """Validate VPN-provided DNS settings and fall back when required."""

        if self.dry_run:
            self.logger.debug(
                "Skipping DNS diagnostics in dry-run mode",
                endpoint=endpoint.endpoint_id,
            )
            return {
                "success": False,
                "dhcp_dns_present": False,
                "validated_servers": [],
                "failure_reasons": [{"code": "dry_run"}],
                "used_fallback": False,
                "skipped": True,
            }

        connection_state = self._connections.get(endpoint.endpoint_id)
        if not connection_state:
            self.logger.warning(
                "Unable to run DNS diagnostics without an active connection",
                endpoint=endpoint.endpoint_id,
            )
            return {
                "success": False,
                "dhcp_dns_present": False,
                "validated_servers": [],
                "failure_reasons": [
                    {"code": "no_active_connection", "endpoint": endpoint.endpoint_id}
                ],
                "used_fallback": False,
                "skipped": False,
            }

        failure_reasons: List[Dict[str, Any]] = []
        steps: List[str] = []

        dhcp_dns = tuple(connection_state.dns_servers)
        self.logger.info(
            "Starting VPN DNS diagnostics",
            endpoint=endpoint.endpoint_id,
            dhcp_dns_present=bool(dhcp_dns),
            dhcp_dns=list(dhcp_dns) or None,
        )

        if not dhcp_dns:
            failure_reasons.append({"code": "missing_dhcp_dns"})
            steps.append("dhcp_dns_missing")
        else:
            steps.append("dhcp_dns_detected")

        validated_servers: List[Dict[str, Any]] = []
        used_fallback = False
        success = False

        try:
            async def _validate_servers(
                servers: Iterable[str],
                *,
                source: str,
            ) -> List[Dict[str, Any]]:
                results: List[Dict[str, Any]] = []
                for server in servers:
                    probe = await self._probe_dns_server(server)
                    if probe["success"]:
                        entry = {
                            "server": server,
                            "latency_ms": probe.get("latency_ms"),
                            "source": source,
                        }
                        results.append(entry)
                        self.logger.info(
                            "Validated DNS server",
                            endpoint=endpoint.endpoint_id,
                            dns_server=server,
                            latency_ms=entry.get("latency_ms"),
                            source=source,
                        )
                    else:
                        failure_reasons.append(
                            {
                                "code": "dns_server_unreachable",
                                "server": server,
                                "source": source,
                                "error": probe.get("error"),
                            }
                        )
                        self.logger.warning(
                            "DNS server validation failed",
                            endpoint=endpoint.endpoint_id,
                            dns_server=server,
                            source=source,
                            error=probe.get("error"),
                        )
                return results

            if dhcp_dns:
                validated_servers = await _validate_servers(dhcp_dns, source="dhcp")
                if validated_servers:
                    steps.append("dhcp_dns_validated")

            if not validated_servers:
                if dhcp_dns:
                    steps.append("dhcp_dns_failed_validation")
                if self._fallback_dns_servers:
                    steps.append("attempting_fallback_dns")
                    self.logger.info(
                        "Attempting fallback DNS servers",
                        endpoint=endpoint.endpoint_id,
                        fallback_dns=list(self._fallback_dns_servers),
                    )
                    validated_servers = await _validate_servers(
                        self._fallback_dns_servers,
                        source="fallback",
                    )
                    if validated_servers:
                        steps.append("fallback_dns_validated")
                        used_fallback = True
                        connection_state.dns_servers = tuple(
                            server_info["server"] for server_info in validated_servers
                        )
                        fallback_reason = (
                            "dhcp_dns_missing" if not dhcp_dns else "dhcp_dns_failed_validation"
                        )
                        self.logger.warning(
                            "Using fallback DNS servers",
                            endpoint=endpoint.endpoint_id,
                            dns_servers=list(connection_state.dns_servers),
                            reason=fallback_reason,
                        )
                else:
                    steps.append("no_fallback_dns_configured")

            if validated_servers and not used_fallback:
                connection_state.dns_servers = tuple(
                    server_info["server"] for server_info in validated_servers
                )

            success = bool(validated_servers)
            if not success:
                failure_reasons.append({"code": "no_dns_servers_validated"})
                summary = self._summarise_dns_failures(failure_reasons)
                message = "DNS diagnostics failed"
                if summary:
                    message = f"{message}: {summary}"
                self.logger.error(
                    message,
                    endpoint=endpoint.endpoint_id,
                    failure_reasons=failure_reasons,
                    steps=steps or None,
                    used_fallback=used_fallback,
                )
            else:
                summary = self._summarise_validated_servers(
                    validated_servers, used_fallback=used_fallback
                )
                message = "DNS diagnostics completed"
                if summary:
                    message = f"{message}: {summary}"
                self.logger.info(
                    message,
                    endpoint=endpoint.endpoint_id,
                    validated_servers=validated_servers,
                    used_fallback=used_fallback,
                    steps=steps or None,
                )
        except Exception as exc:  # pragma: no cover - defensive guard
            failure_reasons.append(
                {"code": "unexpected_exception", "error": str(exc)}
            )
            steps.append("unexpected_exception")
            self.logger.error(
                "DNS diagnostics encountered an unexpected error",
                endpoint=endpoint.endpoint_id,
                failure_reasons=failure_reasons,
                steps=steps or None,
                used_fallback=used_fallback,
                exception=exc,
            )
            return {
                "success": False,
                "dhcp_dns_present": bool(dhcp_dns),
                "validated_servers": [],
                "failure_reasons": failure_reasons,
                "used_fallback": used_fallback,
                "steps": steps,
                "skipped": False,
            }

        return {
            "success": success,
            "dhcp_dns_present": bool(dhcp_dns),
            "validated_servers": validated_servers,
            "failure_reasons": failure_reasons,
            "used_fallback": used_fallback,
            "steps": steps,
            "skipped": False,
        }

    async def run_latency_test(self, endpoint: EndpointInfo) -> Dict[str, Any]:
        """Measure round-trip latency to the endpoint host."""

        host_hint = (endpoint.hostname or "").strip() or None
        if self.dry_run:
            self.logger.debug(
                "Skipping latency probe in dry-run mode",
                endpoint=endpoint.endpoint_id,
            )
            return {
                "latency_ms": 0.0,
                "success": False,
                "error": "dry_run",
                "error_detail": None,
                "duration_ms": 0.0,
                "skipped": True,
                "host": host_hint,
            }

        connection_state = self._connections.get(endpoint.endpoint_id)
        if not connection_state or connection_state.process.returncode is not None:
            result = {
                "latency_ms": None,
                "success": False,
                "error": "no_active_connection",
                "error_detail": None,
                "duration_ms": None,
                "skipped": False,
                "host": None,
            }
            self._log_payload(
                self.logger.warning,
                "Latency probe requested without an active connection",
                result,
                endpoint=endpoint.endpoint_id,
            )
            return result

        host_for_ping = self._select_latency_target(endpoint, connection_state).strip()
        if not host_for_ping:
            result = {
                "latency_ms": None,
                "success": False,
                "error": "missing_hostname",
                "error_detail": None,
                "duration_ms": None,
                "skipped": False,
                "host": None,
            }
            self._log_payload(
                self.logger.warning,
                "Cannot derive latency target host",
                result,
                endpoint=endpoint.endpoint_id,
            )
            return result

        cmd = ["ping", "-c", str(self._latency_probe_count), "-n", host_for_ping]
        if connection_state.interface_name:
            cmd.extend(["-I", connection_state.interface_name])

        try:
            process = await aio_subprocess.create_subprocess_exec(
                *cmd,
                stdout=aio_subprocess.PIPE,
                stderr=aio_subprocess.PIPE,
            )
        except FileNotFoundError:
            result = {
                "latency_ms": None,
                "success": False,
                "error": "ping_unavailable",
                "error_detail": "ping binary not found",
                "duration_ms": None,
                "skipped": False,
                "host": host_for_ping,
            }
            self._log_payload(
                self.logger.warning,
                "Ping command not available",
                result,
                command=" ".join(cmd),
            )
            return result
        except Exception as exc:  # pragma: no cover - defensive guard
            result = {
                "latency_ms": None,
                "success": False,
                "error": "unexpected_exception",
                "error_detail": str(exc),
                "duration_ms": None,
                "skipped": False,
                "host": host_for_ping,
            }
            self._log_payload(
                self.logger.error,
                "Failed to launch latency probe",
                result,
                endpoint=endpoint.endpoint_id,
                host=host_for_ping,
                command=" ".join(cmd),
                exception=exc,
            )
            return result

        start = time.perf_counter()
        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self._latency_probe_timeout,
            )
        except asyncio.TimeoutError:
            process.kill()
            await process.communicate()
            result = {
                "latency_ms": None,
                "success": False,
                "error": "timeout",
                "error_detail": f"exceeded {self._latency_probe_timeout}s timeout",
                "duration_ms": round((time.perf_counter() - start) * 1000, 3),
                "skipped": False,
                "host": host_for_ping,
            }
            self._log_payload(
                self.logger.warning,
                "Latency probe timed out",
                result,
                endpoint=endpoint.endpoint_id,
                host=host_for_ping,
                timeout_s=self._latency_probe_timeout,
            )
            return result
        except Exception as exc:  # pragma: no cover - defensive guard
            process.kill()
            await process.communicate()
            result = {
                "latency_ms": None,
                "success": False,
                "error": "unexpected_exception",
                "error_detail": str(exc),
                "duration_ms": round((time.perf_counter() - start) * 1000, 3),
                "skipped": False,
                "host": host_for_ping,
            }
            self._log_payload(
                self.logger.error,
                "Latency probe encountered an unexpected error",
                result,
                endpoint=endpoint.endpoint_id,
                host=host_for_ping,
                exception=exc,
            )
            return result

        duration_ms = round((time.perf_counter() - start) * 1000, 3)
        combined_output = ((stdout or b"") + (stderr or b"")).decode(
            "utf-8", "replace"
        )
        latency_ms = self._parse_latency(combined_output)

        success = process.returncode == 0
        if success and latency_ms is None:
            divisor = self._latency_probe_count or 1
            latency_ms = round(duration_ms / divisor, 3)

        error_detail = None
        error_code = None
        if not success:
            error_code = "probe_failed"
            lines = [line.strip() for line in combined_output.splitlines() if line.strip()]
            error_detail = lines[-1] if lines else None

        log_kwargs = {
            "endpoint": endpoint.endpoint_id,
            "host": host_for_ping,
            "latency_ms": latency_ms,
            "duration_ms": duration_ms,
            "returncode": process.returncode,
        }

        result = {
            "latency_ms": latency_ms,
            "success": success,
            "error": error_code,
            "error_detail": error_detail,
            "duration_ms": duration_ms,
            "skipped": False,
            "host": host_for_ping,
        }

        if success:
            self._log_payload(
                self.logger.info,
                "Latency probe completed",
                result,
                **log_kwargs,
            )
        else:
            self._log_payload(
                self.logger.warning,
                "Latency probe failed",
                result,
                error_detail=error_detail,
                **log_kwargs,
            )

        return result

    async def shutdown(self) -> None:
        if asyncio.current_task() in self._ownership_tasks:
            raise RuntimeError("Cannot shut down executor from its active operation")
        self._ownership_shutdown = True
        for state in self._owners.values():
            state.closing = True
        tasks = set(self._ownership_tasks) - {asyncio.current_task()}
        for task in tasks:
            task.cancel()
        # Callers may handle operation cancellation and continue unrelated work.
        # Only admitted operations, not their caller lifetimes, belong to us.
        await self._ownership_idle.wait()
        self._legacy_claims.clear()
        for state in self._owners.values():
            state.claims.clear()
            state.closed = True
        endpoints = list(self._connections.keys())
        for endpoint_id in endpoints:
            endpoint_info = EndpointInfo(
                endpoint_id=endpoint_id,
                region="",
                ovpn_path=Path("."),
                hostname="",
            )
            # Reuse disconnect logic with existing handle.
            await self.disconnect(endpoint_info)
        for state in self._owners.values():
            state.pending_releases.clear()
        # Preserve the legacy executor's reuse after runtime shutdown. Existing
        # scoped tokens remain closed; a restarted service needs a fresh token.
        self._ownership_shutdown = False

    async def _spawn_openvpn(
        self,
        endpoint: EndpointInfo,
        credentials: Tuple[str, str],
    ) -> _VPNConnection:
        loop = asyncio.get_running_loop()
        username, password = credentials
        work_dir = Path(tempfile.mkdtemp(prefix="nexus-vpn-"))
        auth_file = work_dir / "auth.txt"
        auth_file.write_text(f"{username}\n{password}\n", encoding="utf-8")
        auth_file.chmod(0o600)

        command = [
            "openvpn",
            "--config",
            str(endpoint.ovpn_path),
            "--auth-user-pass",
            str(auth_file),
            "--auth-nocache",
        ]

        if self._ignore_redirect_gateway:
            # Ensure pushed configuration does not override the host default route.
            # Without this guard a ``redirect-gateway`` directive forces every proxy
            # listener through the same tunnel, defeating per-port isolation.
            command.extend(("--pull-filter", "ignore", "redirect-gateway"))

        if not self._ipv6_available:
            ipv6_directives = (
                "route-ipv6",
                "ifconfig-ipv6",
                "ifconfig-ipv6-pool",
                "redirect-gateway ipv6",
                "tun-ipv6",
                "dhcp-option DNS6",
            )
            for directive in ipv6_directives:
                command.extend(("--pull-filter", "ignore", directive))

        command.extend(self._build_data_cipher_args(endpoint))

        process = await aio_subprocess.create_subprocess_exec(
            *command,
            stdout=aio_subprocess.PIPE,
            stderr=aio_subprocess.PIPE,
        )

        ready: asyncio.Future[None] = loop.create_future()

        connection = _VPNConnection(
            process=process,
            ready=ready,
            readers=tuple(),
            monitor=None,
            work_dir=work_dir,
            auth_file=auth_file,
        )

        readers: list[asyncio.Task[None]] = []
        for stream_name, stream in ("stdout", process.stdout), ("stderr", process.stderr):
            if stream is None:
                continue
            readers.append(
                asyncio.create_task(
                    self._consume_vpn_stream(stream, endpoint, ready, stream_name, connection),
                    name=f"openvpn-{endpoint.endpoint_id}-{stream_name}",
                )
            )

        connection.readers = tuple(readers)
        connection.monitor = asyncio.create_task(
            self._monitor_vpn_process(process, endpoint, ready),
            name=f"openvpn-{endpoint.endpoint_id}-monitor",
        )

        return connection

    def _build_data_cipher_args(self, endpoint: EndpointInfo) -> list[str]:
        """Determine additional OpenVPN cipher negotiation flags.

        If the supplied profile already specifies modern ``data-ciphers``
        directives, we defer to it. Otherwise we provide a sane default list and
        fall back to the legacy ``cipher`` directive so existing endpoints keep
        working without warnings.
        """

        if not self._openvpn_supports_data_cipher_negotiation():
            return []

        try:
            config_text = endpoint.ovpn_path.read_text(encoding="utf-8")
        except OSError as exc:
            self.logger.debug(
                "Unable to inspect OVPN profile for data-ciphers",
                endpoint=endpoint.endpoint_id,
                error=str(exc),
            )
            return []

        if _DATA_CIPHERS_DIRECTIVE.search(config_text):
            return []

        legacy_cipher: str | None = None
        match = _LEGACY_CIPHER_DIRECTIVE.search(config_text)
        if match:
            legacy_cipher = match.group(1).strip()

        seen: set[str] = set()
        ciphers: list[str] = []

        def _append(cipher: str) -> None:
            key = cipher.lower()
            if key not in seen:
                seen.add(key)
                ciphers.append(cipher)

        for cipher in _DEFAULT_DATA_CIPHERS:
            _append(cipher)

        if legacy_cipher:
            _append(legacy_cipher)

        if not ciphers:
            return []

        args = ["--data-ciphers", ":".join(ciphers)]

        if legacy_cipher:
            args.extend(["--data-ciphers-fallback", legacy_cipher])
            self.logger.debug(
                "Injecting data-ciphers fallback for legacy profile",
                endpoint=endpoint.endpoint_id,
                data_ciphers=args[1],
                fallback=legacy_cipher,
            )
        else:
            self.logger.debug(
                "Injecting default data-ciphers for profile lacking directive",
                endpoint=endpoint.endpoint_id,
                data_ciphers=args[1],
            )

        return args

    def _openvpn_supports_data_cipher_negotiation(self) -> bool:
        cached = self._openvpn_data_cipher_support
        if cached is not None:
            return cached

        support = False
        try:
            result = subprocess.run(
                ["openvpn", "--version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                check=False,
                timeout=5,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            self.logger.debug(
                "Unable to determine OpenVPN data-ciphers support",
                error=str(exc),
            )
        else:
            output = result.stdout or ""
            match = re.search(r"OpenVPN\s+(\d+)\.(\d+)\.(\d+)", output)
            if match:
                major, minor, patch = (int(part) for part in match.groups())
                support = (major, minor, patch) >= (2, 5, 0)
            else:
                first_line = output.splitlines()[0] if output else ""
                self.logger.debug(
                    "Unable to parse OpenVPN version output",
                    output_line=first_line,
                )

        self._openvpn_data_cipher_support = support
        return support

    async def _consume_vpn_stream(
        self,
        stream: asyncio.StreamReader,
        endpoint: EndpointInfo,
        ready: asyncio.Future[None],
        stream_name: str,
        connection: _VPNConnection,
    ) -> None:
        try:
            while True:
                line = await stream.readline()
                if not line:
                    break
                text = line.decode("utf-8", "replace").strip()
                if text:
                    self.logger.debug(
                        text,
                        endpoint=endpoint.endpoint_id,
                        stream=stream_name,
                        line=text,
                    )
                    self._record_interface_name(connection, text, endpoint)
                    self._record_dns_servers(connection, text, endpoint)
                upper = text.upper()
                if _AUTH_FAILED_TOKEN.search(upper):
                    raise OpenVPNAuthenticationRejected(
                        "OpenVPN authentication failed"
                    )
                if "AUTH" in upper and "FAILED" in upper:
                    raise RuntimeError(text or "OpenVPN authentication failure")
                if "INITIALIZATION SEQUENCE COMPLETED" in upper:
                    if not ready.done():
                        ready.set_result(None)
        except Exception as exc:
            if not ready.done():
                ready.set_exception(exc)

    def _record_dns_servers(
        self,
        connection: _VPNConnection,
        line: str,
        endpoint: EndpointInfo,
    ) -> None:
        matches = _DNS_OPTION_PATTERN.findall(line)
        if not matches:
            return

        existing = set(connection.dns_servers)
        updated = False
        for match in matches:
            server = match.strip()
            if server and server not in existing:
                existing.add(server)
                updated = True

        if not updated:
            return

        connection.dns_servers = tuple(sorted(existing))
        self.logger.debug(
            "Captured VPN DNS servers",
            endpoint=endpoint.endpoint_id,
            dns_servers=connection.dns_servers,
        )
        self._persist_dns_servers(endpoint.endpoint_id, connection.dns_servers)

    def _record_interface_name(
        self,
        connection: _VPNConnection,
        line: str,
        endpoint: EndpointInfo,
    ) -> None:
        if connection.interface_name:
            return
        match = _TUN_DEVICE_PATTERN.search(line)
        if not match:
            match = _NET_IFACE_PATTERN.search(line)
        if not match:
            return
        interface = match.group(1).strip()
        if not interface:
            return
        connection.interface_name = interface
        self.logger.debug(
            "Captured VPN interface",
            endpoint=endpoint.endpoint_id,
            interface=interface,
        )

    async def _monitor_vpn_process(
        self,
        process: aio_subprocess.Process,
        endpoint: EndpointInfo,
        ready: asyncio.Future[None],
    ) -> None:
        returncode = await process.wait()
        if returncode != 0 and not ready.done():
            ready.set_exception(RuntimeError(f"OpenVPN exited with code {returncode}"))
            self.logger.error(
                "OpenVPN process exited unexpectedly",
                endpoint=endpoint.endpoint_id,
                returncode=returncode,
            )
        elif not ready.done():
            ready.set_result(None)

    async def _terminate_connection(self, endpoint_id: str, connection: _VPNConnection) -> None:
        process = connection.process
        if process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=10.0)
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()

        tasks: Iterable[Optional[asyncio.Task[None]]] = [*connection.readers, connection.monitor]
        for task in tasks:
            if task:
                task.cancel()
        for task in tasks:
            if task:
                with contextlib.suppress(asyncio.CancelledError):
                    await task

        await self._cleanup_connection(endpoint_id, connection)

    async def _cleanup_connection(self, endpoint_id: str, connection: _VPNConnection) -> None:
        with contextlib.suppress(OSError):
            if connection.auth_file.exists():
                os.remove(connection.auth_file)
        with contextlib.suppress(OSError):
            if connection.work_dir.exists():
                for child in connection.work_dir.iterdir():
                    if child.exists():
                        os.remove(child)
                connection.work_dir.rmdir()
        self.logger.debug("Cleaned VPN workspace", endpoint=endpoint_id)

    async def status_check(self) -> Dict[str, Any]:
        status = await super().status_check()
        status["credentials_cached"] = len(self.credentials_store.list_credentials())
        return status

    async def run_dns_diagnostics(
        self,
        endpoint: EndpointInfo,
        host: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Resolve a hostname using the active VPN's DNS configuration."""

        target_host = host or endpoint.hostname or endpoint.endpoint_id
        if not target_host:
            target_host = "example.com"

        if self.dry_run:
            self.logger.debug(
                "Skipping DNS diagnostics in dry-run mode",
                endpoint=endpoint.endpoint_id,
                host=target_host,
            )
            return {
                "success": True,
                "host": target_host,
                "skipped": True,
                "strategies": [],
            }

        connection = self._connections.get(endpoint.endpoint_id)
        if not connection or connection.process.returncode is not None:
            raise RuntimeError(
                f"Endpoint '{endpoint.endpoint_id}' is not connected for DNS diagnostics"
            )

        original_dns = tuple(connection.dns_servers)
        strategies = self._build_dns_strategies(endpoint, connection)
        self.logger.info(
            "Starting VPN DNS diagnostics",
            endpoint=endpoint.endpoint_id,
            host=target_host,
            strategies=[strategy.source for strategy in strategies],
        )

        diagnostics: list[Dict[str, Any]] = []
        success = False

        for strategy in strategies:
            try:
                connector = self._create_connector(strategy)
            except _ConnectorSetupError as exc:
                self.logger.warning(
                    "Unable to initialise resolver for DNS diagnostics",
                    endpoint=endpoint.endpoint_id,
                    host=target_host,
                    strategy=strategy.source,
                    dns_servers=list(strategy.servers),
                    error=str(exc),
                )
                diagnostics.append(
                    {
                        "strategy": strategy.source,
                        "dns_servers": list(strategy.servers),
                        "success": False,
                        "error": str(exc),
                    }
                )
                continue

            resolver = getattr(connector, "_resolver", None)
            if resolver is None:
                diagnostics.append(
                    {
                        "strategy": strategy.source,
                        "dns_servers": list(strategy.servers),
                        "success": False,
                        "error": "resolver unavailable",
                    }
                )
                await connector.close()
                continue

            try:
                records = await resolver.resolve(
                    target_host,
                    80,
                    family=socket.AF_UNSPEC,
                )
            except asyncio.CancelledError:  # pragma: no cover - cooperative cancellation
                await connector.close()
                raise
            except Exception as exc:
                self.logger.error(
                    "DNS diagnostics failed",
                    endpoint=endpoint.endpoint_id,
                    host=target_host,
                    strategy=strategy.source,
                    dns_servers=list(strategy.servers),
                    error=str(exc),
                )
                diagnostics.append(
                    {
                        "strategy": strategy.source,
                        "dns_servers": list(strategy.servers),
                        "success": False,
                        "error": str(exc),
                    }
                )
            else:
                addresses = sorted(
                    {
                        entry.get("host")
                        for entry in records
                        if isinstance(entry, dict) and entry.get("host")
                    }
                )
                diagnostics.append(
                    {
                        "strategy": strategy.source,
                        "dns_servers": list(strategy.servers),
                        "success": True,
                        "addresses": addresses,
                    }
                )
                success = success or bool(addresses)
                if strategy.persist and strategy.servers:
                    connection.dns_servers = strategy.servers
                    self._persist_dns_servers(endpoint.endpoint_id, strategy.servers)
                    if strategy.source == "fallback":
                        fallback_reason = (
                            "dhcp_dns_missing" if not original_dns else "dhcp_dns_failed_validation"
                        )
                        self.logger.warning(
                            "Using fallback DNS servers",
                            endpoint=endpoint.endpoint_id,
                            dns_servers=list(strategy.servers),
                            reason=fallback_reason,
                        )
            finally:
                await connector.close()

        result = {
            "success": success,
            "host": target_host,
            "strategies": diagnostics,
        }

        if success:
            self._log_payload(
                self.logger.info,
                "Completed VPN DNS diagnostics",
                result,
                endpoint=endpoint.endpoint_id,
                host=target_host,
            )
        else:
            self._log_payload(
                self.logger.error,
                "DNS diagnostics completed without successful resolution",
                result,
                endpoint=endpoint.endpoint_id,
                host=target_host,
                payload=result,
            )

        return result

    def _select_latency_target(
        self, endpoint: EndpointInfo, connection: _VPNConnection
    ) -> str:
        if connection.dns_servers:
            return connection.dns_servers[0]
        return endpoint.hostname or endpoint.endpoint_id

    @staticmethod
    def _parse_latency(output: str) -> Optional[float]:
        match = _PING_AVG_LATENCY.search(output)
        if not match:
            return None
        try:
            return round(float(match.group(1)), 3)
        except (TypeError, ValueError):
            return None
