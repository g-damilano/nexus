# controllers/transaction_controller.py
import asyncio
from ..log_compat import log
from ..executors.transaction_executor import TransactionExecutor
from ..tracers.transaction_tracer import TransactionTracer
from ..controllers.connection_controller import ConnectionController

class TransactionController:
    """
    Orchestrates a wrapped transaction schema: selects connection, queues, waits for execution.
    """
    def __init__(self, connection_pool):
        self.connection_pool = connection_pool

    async def process(self, transaction_schema, port=None, region=None):
        txid = transaction_schema.get('transaction_id','tx-unknown')
        log.info(f"TransactionController processing tx={txid} port={port} region={region}")\n        log.debug(f"Selected connection: {conn}")
        # Select a connection from pool for region (simple choice)
        conn = self.connection_pool.get_connection(region)
        conn_controller = ConnectionController(region, connection_id=conn['id'])
        alive = await conn_controller.ensure_alive()
        if not alive:
            await conn_controller.restart()
        # Execute via TransactionExecutor
        tx_executor = TransactionExecutor(conn)
        tracer = TransactionTracer(txid)
        result = await tx_executor.execute(transaction_schema)
        tracer.record(result)
        # Wrap response schema
        response_schema = {'transaction_id': txid, 'status': 'success', 'result': result, 'error': None}
        return response_schema
