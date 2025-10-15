"""TransactionExecutor bridging proxy transactions to connection handling."""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from nexus.executors.base_executor import BaseExecutor
from nexus.logger import get_logger
from nexus.utils.async_tools import QueuePolicy
from nexus.utils.policies import RetryPolicy

ConnectionControllerFactory = Callable[[Dict[str, Any]], Any]


class TransactionExecutor(BaseExecutor):
    queue_policy = QueuePolicy(max_size=50, concurrency=10, backpressure="retry")

    def __init__(
        self,
        *,
        connection_controller_factory: Optional[ConnectionControllerFactory] = None,
        retry_policy: Optional[RetryPolicy] = None,
        dry_run: bool = True,
    ) -> None:
        super().__init__(
            name=self.__class__.__name__,
            queue_policy=self.queue_policy,
            retry_policy=retry_policy,
            dry_run=dry_run,
        )
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self._connection_controller_factory = connection_controller_factory

    def set_connection_controller_factory(
        self, factory: ConnectionControllerFactory
    ) -> None:
        self._connection_controller_factory = factory

    async def execute_transaction(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        transaction_id = transaction.get("transaction_id", "-")

        metadata = transaction.get("wrap_metadata", {})
        if self.dry_run or not self._connection_controller_factory:
            self.logger.debug(
                "Dry-run transaction execution",
                transaction_id=transaction_id,
            )
            return {
                "transaction_id": transaction_id,
                "status": "dry_run",
                "status_code": 200,
                "headers": {"x-nexus-transaction": transaction_id},
                "body": transaction.get("request", {}).get("body", b""),
                "endpoint": None,
            }

        controller = self._connection_controller_factory(transaction)

        async def _execute() -> Dict[str, Any]:
            return await controller.queue_transaction(transaction)
        connection_retries = int(metadata.get("connection_retries", metadata.get("per_vpn_retry", 2)))
        retry_delay = float(metadata.get("retry_delay", 0.0) or 0.0)
        retry_policy = RetryPolicy(attempts=max(1, connection_retries), delay_seconds=retry_delay)

        return await self.attempt_with_retry(
            _execute,
            transaction_id=transaction_id,
            endpoint=transaction.get("proxy_port_route"),
            retry_policy=retry_policy,
        )

    async def execute(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        return await self.execute_transaction(transaction)
