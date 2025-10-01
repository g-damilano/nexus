# old/tracers/transaction_tracer.py
from ..log_compat import log
class TransactionTracer:
    def __init__(self, txid):
        self.txid = txid
        self.events = []
    def record(self, result):
        log.info(f"Tracing tx={self.txid} result_status={result.get('status_code')}")
        self.events.append({'result':result})
