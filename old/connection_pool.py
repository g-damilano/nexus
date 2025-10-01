# old/connection_pool.py
# Simple in-memory connection pool used by controllers
from random import randint
class ConnectionPool:
    def __init__(self):
        # For prototype, create a connection per region
        self._pool = {}
    def add_connection(self, region, conn_id=None):
        cid = conn_id or f"conn-{region}-{randint(1,9999)}"
        self._pool.setdefault(region, []).append({'id': cid, 'region': region})
    def get_connection(self, region):
        # return first available or create one
        lst = self._pool.get(region)
        if not lst:
            self.add_connection(region)
            lst = self._pool[region]
        return lst[0]
