# old/proxy/proxy_controller.py
from ..controllers.transaction_controller import TransactionController
from ..log_compat import log

class ProxyController:
    """
    Thin adapter that receives wrapped schemas from listeners and calls the
    TransactionController orchestration. In a full implementation, this would
    manage auth, rate limits, etc.
    """
    def __init__(self, connection_pool, dbhandler=None):
        self.connection_pool = connection_pool
        self.dbhandler = dbhandler

    async def handle_transaction(self, transaction_schema, port=None, region=None):
        # Create a transaction controller (factory could be used)
        tx_controller = TransactionController(self.connection_pool)
        return await tx_controller.process(transaction_schema, port=port, region=region)
