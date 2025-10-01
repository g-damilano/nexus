# old/proxy/proxy_executor.py
from ..executors.transaction_executor import TransactionExecutor
from ..log_compat import log

class ProxyExecutor:
    def __init__(self, connection):
        self.connection = connection
        self.tx_executor = TransactionExecutor(connection)

    async def execute(self, transaction_schema):
        # Delegate to transaction executor
        return await self.tx_executor.execute(transaction_schema)
