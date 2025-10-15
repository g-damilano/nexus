"""ConnectionExecutor handling per-endpoint VPN lifecycle (dry-run aware)."""
from __future__ import annotations

import asyncio
import random
import time
from typing import Any, Dict, Optional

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
            return {
                "transaction_id": transaction_id,
                "status": "success",
                "status_code": 200,
                "endpoint": endpoint.endpoint_id,
                "latency_ms": latency,
                "body": transaction.get("request", {}).get("body", b""),
                "headers": {},
            }

        async def _run() -> Dict[str, Any]:
            result = await self._execute_connection(transaction, endpoint)
            result.setdefault("headers", {})
            return result

        return await self.attempt_with_retry(
            _run,
            transaction_id=transaction_id,
            endpoint=endpoint.endpoint_id,
        )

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
        scheme = str(metadata.get("upstream_scheme", "http"))

        creds = self.credentials_store.get_credentials(endpoint.endpoint_id)
        if not creds:
            self.logger.debug(
                "No credentials cached for endpoint",
                endpoint=endpoint.endpoint_id,
            )

        host_header = headers.get("Host") or headers.get("host")
        target_host = endpoint.hostname or host_header
        if not target_host:
            raise RuntimeError("Unable to resolve upstream host for transaction")

        if path.startswith("http://") or path.startswith("https://"):
            url = path
        else:
            normalised_path = path if path.startswith("/") else f"/{path}"
            if target_host.startswith("http://") or target_host.startswith("https://"):
                base = target_host.rstrip("/")
                url = f"{base}{normalised_path}"
            else:
                url = f"{scheme}://{target_host}{normalised_path}"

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

        request_headers = dict(headers)
        if host_header:
            request_headers["Host"] = host_header
        elif "host" in request_headers:
            request_headers["Host"] = request_headers.pop("host")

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
