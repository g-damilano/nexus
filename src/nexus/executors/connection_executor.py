"""ConnectionExecutor handling per-endpoint VPN lifecycle (dry-run aware)."""
from __future__ import annotations

import asyncio
import random
import time
from typing import Any, Dict, Optional, Tuple

import aiohttp
from aiohttp import BasicAuth, ClientError, ClientTimeout
from yarl import URL

import aiohttp
from aiohttp import BasicAuth, ClientError, ClientTimeout

from nexus.executors.base_executor import BaseExecutor
from nexus.logger import get_logger
from nexus.utilities.credentials_store import CredentialsStore, default_credentials_store
from nexus.utilities.vpn_registry import EndpointInfo
from nexus.utils.async_tools import QueuePolicy


class ConnectionExecutor(BaseExecutor):
    queue_policy = QueuePolicy(max_size=200, concurrency=8, backpressure="drop")

    def __init__(
        self,
        *,
        credentials_store: Optional[CredentialsStore] = None,
        dry_run: bool = True,
    ) -> None:
        super().__init__(
            name=self.__class__.__name__,
            queue_policy=self.queue_policy,
            dry_run=dry_run,
        )
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self.credentials_store = credentials_store or default_credentials_store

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
            self._log_connection_result(transaction_id, endpoint.endpoint_id, result)
            return result

        async def _run() -> Dict[str, Any]:
            result = await self._execute_connection(transaction, endpoint)
            result.setdefault("headers", {})
            return result

        result = await self.attempt_with_retry(
            _run,
            transaction_id=transaction_id,
            endpoint=endpoint.endpoint_id,
        )
        self._log_connection_result(transaction_id, endpoint.endpoint_id, result)
        return result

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

        start = time.perf_counter()
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.request(
                    method,
                    url,
                    data=body_bytes if body_bytes else None,
                    headers=request_headers,
                    allow_redirects=follow_redirect,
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
        except (asyncio.TimeoutError, ClientError) as exc:
            latency_ms = round((time.perf_counter() - start) * 1000, 3)
            self.logger.warning(
                "Connection attempt failed",
                transaction_id=transaction_id,
                endpoint=endpoint.endpoint_id,
                error=str(exc),
                latency_ms=latency_ms,
            )
            raise RuntimeError(f"connection failure: {exc}") from exc

    def _log_connection_result(
        self,
        transaction_id: str,
        endpoint_id: str,
        result: Dict[str, Any],
    ) -> None:
        """Emit a structured log for VPN connection outcomes."""

        self.logger.info(
            "VPN connection result",
            transaction_id=transaction_id,
            endpoint=endpoint_id,
            status=result.get("status"),
            status_code=result.get("status_code"),
            latency_ms=result.get("latency_ms"),
        )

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

    async def connect(self, endpoint: EndpointInfo) -> None:  # pragma: no cover - placeholder
        self.logger.debug("Connect called", endpoint=endpoint.endpoint_id)

    async def disconnect(self, endpoint: EndpointInfo) -> None:  # pragma: no cover - placeholder
        self.logger.debug("Disconnect called", endpoint=endpoint.endpoint_id)

    async def status_check(self) -> Dict[str, Any]:
        status = await super().status_check()
        status["credentials_cached"] = len(self.credentials_store.list_credentials())
        return status
