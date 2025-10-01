# nexus/proxy/proxy_controller.py
import asyncio
from nexus.wrappers.base_wrapper import BaseWrapper
from nexus.proxy.proxy_executor import ProxyExecutor
from nexus.tracers.transaction_tracer import TransactionTracer
from nexus.logger import logger

class ProxyController:
    def __init__(self):
        self.wrapper = BaseWrapper()
        self.executor = ProxyExecutor()
        self.tracer = TransactionTracer()

    async def wrap_transaction(self, raw_req: dict) -> dict:
        """
        Convert raw HTTP request to internal transaction schema.
        """
        transaction = self.wrapper.wrap(raw_req)
        logger.debug(f"Transaction wrapped: {transaction.get('id')}")
        return transaction

    async def execute_transaction(self, transaction: dict) -> dict:
        """
        Executes transaction via executor and records via tracer.
        """
        result = await self.executor.execute(transaction)
        self.tracer.record(transaction, result)
        logger.debug(f"Transaction executed: {transaction.get('id')} with result: {result.get('status')}")
        return result

    async def unwrap_transaction(self, transaction: dict) -> bytes:
        """
        Convert internal transaction result back to raw HTTP response.
        """
        result = await self.execute_transaction(transaction)
        raw_resp = self.wrapper.unwrap(result)
        logger.debug(f"Transaction unwrapped for response: {transaction.get('id')}")
        return raw_resp
