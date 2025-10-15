"""ProxyExecutor routes transactions towards the transaction executor layer."""
from __future__ import annotations

from typing import Any, Dict, Optional

from nexus.executors.base_executor import BaseExecutor
from nexus.controllers.transaction_controller import TransactionController
from nexus.logger import get_logger
from nexus.utils.async_tools import QueuePolicy


class ProxyExecutor(BaseExecutor):
    queue_policy = QueuePolicy(max_size=50, concurrency=10, backpressure="retry")

    def __init__(
        self,
        *,
        transaction_controller: Optional[TransactionController] = None,
        dry_run: bool = True,
    ) -> None:
        super().__init__(
            name=self.__class__.__name__,
            queue_policy=self.queue_policy,
            dry_run=dry_run,
        )
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self.transaction_controller = transaction_controller

    async def execute_transaction(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        transaction_id = transaction.get("transaction_id", "-")
        if self.dry_run:
            # Simulate immediate success preserving schema
            self.logger.debug(
                "Dry-run proxy execution",
                transaction_id=transaction_id,
            )
            return {
                "transaction_id": transaction_id,
                "status": "dry_run",
                "status_code": 200,
                "headers": {"x-nexus-dry-run": "true"},
                "body": transaction.get("request", {}).get("body", b""),
            }

        if not self.transaction_controller:
            raise RuntimeError("TransactionController not configured for ProxyExecutor")
        return await self.transaction_controller.receive_wrapped_transaction(transaction)

    async def execute(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        return await self.execute_transaction(transaction)

    def set_dry_run(self, value: bool) -> None:
        super().set_dry_run(value)
        if self.transaction_controller:
            self.transaction_controller.set_dry_run(value)
