# connection_pool.py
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


def add_connections_from_vpn_map(pool, vpn_map):
    """Populate a ConnectionPool instance from a vpn_map as returned by vpn_loader.load_vpn_endpoints"""
    for region, endpoints in (vpn_map or {}).items():
        for ep in endpoints:
            # create a connection entry with id equal to ip and include path
            cid = f"conn-{region}-{ep.get('ip')}"
            pool.add_connection(region, conn_id=cid)
            # attach path metadata if pool implementation supports it
            try:
                # naive: append last added connection with path info
                pool._pool[region][-1]['ovpn_path'] = ep.get('path')
                pool._pool[region][-1]['ip'] = ep.get('ip')
            except Exception:
                pass
