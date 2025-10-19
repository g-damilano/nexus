"""ConnectionExecutor handling per-endpoint VPN lifecycle (dry-run aware)."""
from __future__ import annotations

import asyncio
import inspect
import json
from asyncio import subprocess as aio_subprocess
import contextlib
import ipaddress
import socket
import os
import random
import re
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import aiohttp
from aiohttp import (
    BasicAuth,
    ClientError,
    ClientTimeout,
    client_exceptions,
)
from yarl import URL

from nexus.executors.base_executor import BaseExecutor
from nexus.logger import get_logger
from nexus.utilities.credentials_store import CredentialsStore, default_credentials_store
from nexus.utilities.vpn_registry import EndpointInfo
from nexus.utils.async_tools import QueuePolicy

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
_DEFAULT_DATA_CIPHERS: tuple[str, ...] = ("AES-256-GCM", "AES-128-GCM")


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


class ConnectionExecutor(BaseExecutor):
    queue_policy = QueuePolicy(max_size=200, concurrency=8, backpressure="drop")

    def __init__(
        self,
        *,
        credentials_store: Optional[CredentialsStore] = None,
        dry_run: bool = True,
        fallback_dns_servers: Optional[Iterable[str]] = None,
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
        self._connection_start_timeout = 45.0
        self._fallback_dns_servers: Tuple[str, ...] = ()
        self._logged_fallback_dns = False
        self._openvpn_data_cipher_support: bool | None = None
        self._ipv6_available = socket.has_ipv6
        self._latency_probe_count = 3
        self._latency_probe_timeout = 15.0
        self._dns_probe_timeout = 5.0
        if fallback_dns_servers:
            self.set_fallback_dns_servers(fallback_dns_servers)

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
        """Invoke the connection-result logger when present."""

        log_method = getattr(self, "_log_connection_result", None)
        if callable(log_method):
            log_method(transaction_id, endpoint_id, result)

    @staticmethod
    def _normalise_dns_servers(servers: Iterable[str]) -> Tuple[str, ...]:
        normalised: list[str] = []
        seen: set[str] = set()
        for entry in servers:
            try:
                candidate = str(ipaddress.ip_address(str(entry).strip()))
            except ValueError:
                continue
            if candidate in seen:
                continue
            seen.add(candidate)
            normalised.append(candidate)
        return tuple(normalised)

    def set_fallback_dns_servers(self, servers: Iterable[str]) -> None:
        """Configure resolver fallbacks used when VPN connections provide no DNS."""

        self._fallback_dns_servers = self._normalise_dns_servers(servers)
        self._logged_fallback_dns = False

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
            await self._ensure_connection(endpoint)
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
        connector: aiohttp.BaseConnector | None = None
        attempted_custom_dns = False
        try:
            connection_state = self._connections.get(endpoint.endpoint_id)
            dns_candidates: Tuple[str, ...] = ()
            if connection_state and connection_state.dns_servers:
                dns_candidates = connection_state.dns_servers
            elif self._fallback_dns_servers:
                dns_candidates = self._fallback_dns_servers
                if not self._logged_fallback_dns:
                    self.logger.debug(
                        "Using fallback DNS resolvers",
                        endpoint=endpoint.endpoint_id,
                        dns_servers=dns_candidates,
                    )
                    self._logged_fallback_dns = True
            if connection_state and not connection_state.dns_servers and dns_candidates:
                connection_state.dns_servers = dns_candidates

            if dns_candidates:
                try:
                    resolver = aiohttp.AsyncResolver(nameservers=list(dns_candidates))
                    connector = aiohttp.TCPConnector(resolver=resolver, ttl_dns_cache=300)
                    attempted_custom_dns = True
                except Exception as resolver_exc:  # pragma: no cover - depends on optional deps
                    connector = None
                    self.logger.warning(
                        "Failed to configure VPN DNS resolver",
                        endpoint=endpoint.endpoint_id,
                        error=str(resolver_exc),
                        dns_servers=list(dns_candidates),
                    )

            async def _issue_request(
                connector_override: aiohttp.BaseConnector | None,
                *,
                allow_redirects_override: Optional[bool] = None,
            ) -> Dict[str, Any]:
                session_kwargs = {"timeout": timeout}
                if connector_override is not None:
                    session_kwargs["connector"] = connector_override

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
                            "endpoint": endpoint.endpoint_id,
                            "latency_ms": latency_ms,
                            "body": response_body,
                            "headers": response_headers,
                        }

            try:
                return await _issue_request(connector)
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
                    redirect_count=len(redirect_history),
                    redirect_history=redirect_history,
                )
                if follow_redirect:
                    request_snapshot["follow_redirect"] = False
                    return await _issue_request(
                        connector,
                        allow_redirects_override=False,
                    )
                raise
            except client_exceptions.ClientConnectorDNSError as dns_exc:
                if connector is not None or attempted_custom_dns:
                    self.logger.error(
                        "DNS lookup failed via VPN resolver",
                        endpoint=endpoint.endpoint_id,
                        dns_servers=list(dns_candidates),
                        error=str(dns_exc),
                    )
                raise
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
        finally:
            if connector is not None:
                await connector.close()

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

    async def connect(self, endpoint: EndpointInfo) -> None:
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
        lock = self._lock_for(endpoint.endpoint_id)
        async with lock:
            existing = self._connections.pop(endpoint.endpoint_id, None)
            if not existing:
                return
            await self._terminate_connection(endpoint.endpoint_id, existing)
            self.logger.info("VPN connection terminated", endpoint=endpoint.endpoint_id)

    async def run_leak_test(self, endpoint: EndpointInfo) -> Dict[str, Any]:
        """Inspect the live tunnel for obvious leak indicators."""

        if self.dry_run:
            self.logger.debug("Skipping VPN leak test in dry-run mode", endpoint=endpoint.endpoint_id)
            return {
                "leak_detected": False,
                "indicators": [],
                "skipped": True,
                "reason": "dry_run",
            }

        connection_state = self._connections.get(endpoint.endpoint_id)
        if not connection_state:
            self.logger.warning(
                "Unable to run VPN leak test without an active connection",
                endpoint=endpoint.endpoint_id,
            )
            return {
                "leak_detected": True,
                "indicators": ["no_active_connection"],
                "skipped": False,
            }

        indicators: list[str] = []
        try:
            if not connection_state.dns_servers:
                indicators.append("missing_dns_servers")
            if not connection_state.interface_name:
                indicators.append("missing_interface")

            leak_detected = bool(indicators)
            log_method = self.logger.warning if leak_detected else self.logger.info
            message = (
                "VPN leak test detected potential issues"
                if leak_detected
                else "VPN leak test passed without leak indicators"
            )
            log_method(
                message,
                endpoint=endpoint.endpoint_id,
                leak_detected=leak_detected,
                indicators=indicators or None,
                dns_servers=connection_state.dns_servers or None,
                interface=connection_state.interface_name,
            )
            return {
                "leak_detected": leak_detected,
                "indicators": indicators,
                "dns_servers": connection_state.dns_servers,
                "interface": connection_state.interface_name,
                "skipped": False,
            }
        except Exception as exc:  # pragma: no cover - defensive guard
            self.logger.error(
                "VPN leak test encountered an unexpected error",
                endpoint=endpoint.endpoint_id,
                indicators=indicators or None,
                dns_servers=connection_state.dns_servers or None,
                interface=connection_state.interface_name,
                exception=exc,
            )
            return {
                "leak_detected": True,
                "indicators": indicators + ["unexpected_exception"],
                "dns_servers": connection_state.dns_servers,
                "interface": connection_state.interface_name,
                "skipped": False,
                "error": str(exc),
            }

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
                        self.logger.info(
                            "Using fallback DNS servers",
                            endpoint=endpoint.endpoint_id,
                            dns_servers=list(connection_state.dns_servers),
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

        if self.dry_run:
            self.logger.debug("Skipping latency probe in dry-run mode", endpoint=endpoint.endpoint_id)
            return {
                "latency_ms": None,
                "success": False,
                "error": "dry_run",
                "error_detail": None,
                "skipped": True,
            }

        connection_state = self._connections.get(endpoint.endpoint_id)
        if not connection_state:
            self.logger.warning(
                "Latency probe requested without an active connection",
                endpoint=endpoint.endpoint_id,
            )
            return {
                "latency_ms": None,
                "success": False,
                "error": "no_active_connection",
                "error_detail": None,
                "skipped": False,
            }

        host = endpoint.hostname.strip()
        if not host:
            self.logger.warning("Cannot derive latency target host", endpoint=endpoint.endpoint_id)
            return {
                "latency_ms": None,
                "success": False,
                "error": "missing_hostname",
                "error_detail": None,
                "skipped": False,
            }

        if host.startswith("[") and "]" in host:
            host_for_ping = host[1 : host.index("]")]
        elif ":" in host and not re.match(r"^[0-9a-fA-F:]+$", host):
            host_for_ping = host.split(":", 1)[0]
        else:
            host_for_ping = host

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
            self.logger.warning("Ping command not available", command=" ".join(cmd))
            return {
                "latency_ms": None,
                "success": False,
                "error": "ping_unavailable",
                "error_detail": "ping binary not found",
                "skipped": False,
            }
        except Exception as exc:  # pragma: no cover - defensive guard
            self.logger.error(
                "Failed to launch latency probe",
                endpoint=endpoint.endpoint_id,
                host=host_for_ping,
                command=" ".join(cmd),
                exception=exc,
            )
            return {
                "latency_ms": None,
                "success": False,
                "error": "unexpected_exception",
                "error_detail": str(exc),
                "skipped": False,
            }

        start = time.perf_counter()
        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self._latency_probe_timeout,
            )
        except asyncio.TimeoutError:
            process.kill()
            await process.communicate()
            self.logger.warning(
                "Latency probe timed out",
                endpoint=endpoint.endpoint_id,
                host=host_for_ping,
                timeout_s=self._latency_probe_timeout,
            )
            return {
                "latency_ms": None,
                "success": False,
                "error": "timeout",
                "error_detail": f"exceeded {self._latency_probe_timeout}s timeout",
                "skipped": False,
            }
        except Exception as exc:  # pragma: no cover - defensive guard
            process.kill()
            await process.communicate()
            self.logger.error(
                "Latency probe encountered an unexpected error",
                endpoint=endpoint.endpoint_id,
                host=host_for_ping,
                exception=exc,
            )
            return {
                "latency_ms": None,
                "success": False,
                "error": "unexpected_exception",
                "error_detail": str(exc),
                "skipped": False,
            }

        duration_ms = round((time.perf_counter() - start) * 1000, 3)
        output = ((stdout or b"") + (stderr or b"")).decode("utf-8", "replace")
        match = re.search(r"= [^/]+/([^/]+)/", output)
        avg_latency = None
        if match:
            try:
                avg_latency = float(match.group(1))
            except ValueError:
                avg_latency = None

        success = process.returncode == 0 and avg_latency is not None
        error_detail = None
        if not success:
            lines = [line.strip() for line in output.splitlines() if line.strip()]
            error_detail = lines[-1] if lines else None

        if success:
            self.logger.info(
                "Latency probe completed",
                endpoint=endpoint.endpoint_id,
                host=host_for_ping,
                latency_ms=avg_latency,
                duration_ms=duration_ms,
            )
        else:
            message = "Latency probe failed"
            if error_detail:
                message = f"{message}: {error_detail}"
            self.logger.warning(
                message,
                endpoint=endpoint.endpoint_id,
                host=host_for_ping,
                returncode=process.returncode,
                latency_ms=avg_latency,
                duration_ms=duration_ms,
                error_detail=error_detail,
            )

        return {
            "latency_ms": avg_latency,
            "success": success,
            "error": None if success else "probe_failed",
            "error_detail": error_detail,
            "duration_ms": duration_ms,
            "skipped": False,
        }

    async def shutdown(self) -> None:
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

        if not self._ipv6_available:
            command.extend(("--pull-filter", "ignore", "route-ipv6"))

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
                if "AUTH_FAILED" in upper:
                    raise RuntimeError("OpenVPN authentication failed")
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

        strategies: list[tuple[str, tuple[str, ...]]] = []
        if connection.dns_servers:
            strategies.append(("vpn", connection.dns_servers))
        if self._fallback_dns_servers:
            strategies.append(("fallback", self._fallback_dns_servers))
        strategies.append(("system", tuple()))

        self.logger.info(
            "Starting VPN DNS diagnostics",
            endpoint=endpoint.endpoint_id,
            host=target_host,
            strategies=[name for name, _ in strategies],
        )

        diagnostics: list[Dict[str, Any]] = []
        success = False

        for source, servers in strategies:
            resolver: aiohttp.abc.AbstractResolver | None = None
            try:
                resolver = aiohttp.AsyncResolver(nameservers=list(servers) or None)
            except Exception as exc:
                self.logger.warning(
                    "Unable to initialise resolver for DNS diagnostics",
                    endpoint=endpoint.endpoint_id,
                    host=target_host,
                    strategy=source,
                    dns_servers=list(servers),
                    error=str(exc),
                )
                diagnostics.append(
                    {
                        "strategy": source,
                        "dns_servers": list(servers),
                        "success": False,
                        "error": str(exc),
                    }
                )
                continue

            try:
                records = await resolver.resolve(
                    target_host,
                    80,
                    family=socket.AF_UNSPEC,
                )
            except asyncio.CancelledError:  # pragma: no cover - cooperative cancellation
                raise
            except Exception as exc:
                self.logger.error(
                    "DNS diagnostics failed",
                    endpoint=endpoint.endpoint_id,
                    host=target_host,
                    strategy=source,
                    dns_servers=list(servers),
                    error=str(exc),
                )
                diagnostics.append(
                    {
                        "strategy": source,
                        "dns_servers": list(servers),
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
                        "strategy": source,
                        "dns_servers": list(servers),
                        "success": True,
                        "addresses": addresses,
                    }
                )
                success = success or bool(addresses)
            finally:
                if resolver is not None:
                    close_result = resolver.close()
                    if inspect.isawaitable(close_result):
                        with contextlib.suppress(Exception):
                            await close_result

        if success:
            self.logger.info(
                "Completed VPN DNS diagnostics",
                endpoint=endpoint.endpoint_id,
                host=target_host,
                success=True,
            )
        else:
            self.logger.error(
                "DNS diagnostics completed without successful resolution",
                endpoint=endpoint.endpoint_id,
                host=target_host,
            )

        return {
            "success": success,
            "host": target_host,
            "strategies": diagnostics,
        }

    async def run_latency_test(self, endpoint: EndpointInfo) -> Dict[str, Any]:
        """Run a lightweight latency probe against an active VPN connection."""

        if self.dry_run:
            self.logger.debug(
                "Skipping latency probe in dry-run mode",
                endpoint=endpoint.endpoint_id,
            )
            return {
                "success": True,
                "latency_ms": 0.0,
                "host": endpoint.hostname,
                "skipped": True,
            }

        connection = self._connections.get(endpoint.endpoint_id)
        if not connection or connection.process.returncode is not None:
            raise RuntimeError(
                f"Endpoint '{endpoint.endpoint_id}' is not connected for latency probing"
            )

        host_for_ping = self._select_latency_target(endpoint, connection)
        self.logger.info(
            "Starting VPN latency probe",
            endpoint=endpoint.endpoint_id,
            host=host_for_ping,
            count=self._latency_probe_count,
        )

        cmd = ["ping", "-c", str(self._latency_probe_count), "-n", host_for_ping]
        if connection.interface_name:
            cmd.extend(["-I", connection.interface_name])

        start = time.perf_counter()
        process = await aio_subprocess.create_subprocess_exec(
            *cmd,
            stdout=aio_subprocess.PIPE,
            stderr=aio_subprocess.PIPE,
        )

        try:
            stdout_bytes, stderr_bytes = await asyncio.wait_for(
                process.communicate(),
                timeout=self._latency_probe_timeout,
            )
        except asyncio.TimeoutError as exc:
            process.kill()
            await process.communicate()
            raise RuntimeError("Latency probe timed out") from exc

        stdout = (stdout_bytes or b"").decode("utf-8", "replace")
        stderr = (stderr_bytes or b"").decode("utf-8", "replace")

        if process.returncode != 0:
            self.logger.error(
                "Latency probe failed",
                endpoint=endpoint.endpoint_id,
                host=host_for_ping,
                returncode=process.returncode,
                stderr=stderr.strip() or None,
            )
            raise RuntimeError(
                f"Latency probe failed for '{endpoint.endpoint_id}' (exit {process.returncode})"
            )

        latency_ms = self._parse_latency(stdout)
        if latency_ms is None:
            elapsed_ms = round((time.perf_counter() - start) * 1000 / self._latency_probe_count, 3)
            latency_ms = elapsed_ms

        self.logger.info(
            "Completed VPN latency probe",
            endpoint=endpoint.endpoint_id,
            host=host_for_ping,
            latency_ms=latency_ms,
        )

        return {
            "success": True,
            "latency_ms": latency_ms,
            "host": host_for_ping,
        }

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
