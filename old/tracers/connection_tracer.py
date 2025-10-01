# old/tracers/connection_tracer.py
from ..log_compat import log
class ConnectionTracer:
    def __init__(self, conn_id):
        self.conn_id = conn_id
    def record(self, event):
        log.info(f"Connection {self.conn_id}: {event}")
