"""ConnectionExecutor handling per-endpoint VPN lifecycle (dry-run aware)."""
from __future__ import annotations

import asyncio
import random
import time
from typing import Any, Dict, Optional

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
        creds = self.credentials_store.get_credentials(endpoint.endpoint_id)
        if not creds:
            self.logger.warning(
                "Credentials missing for endpoint",
                endpoint=endpoint.endpoint_id,
            )
        start = time.perf_counter()
        # Placeholder for real OpenVPN invocation
        await asyncio.sleep(0.1)
        latency_ms = round((time.perf_counter() - start) * 1000, 3)
        self.logger.debug(
            "Simulated connection complete",
            transaction_id=transaction_id,
            endpoint=endpoint.endpoint_id,
            latency_ms=latency_ms,
        )
        return {
            "transaction_id": transaction_id,
            "status": "success",
            "status_code": 200,
            "endpoint": endpoint.endpoint_id,
            "latency_ms": latency_ms,
            "body": transaction.get("request", {}).get("body", b""),
            "headers": {},
        }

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
