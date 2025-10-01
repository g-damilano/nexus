# old/controllers/connection_controller.py
import asyncio
from ..log_compat import log

class ConnectionController:
    def __init__(self, region, connection_id):
        self.region = region
        self.connection_id = connection_id
        self.alive = True
        self.metrics = {'pings':0,'failures':0,'last_ping_ms':0}

    async def ensure_alive(self):
        # Simulated health check; in real life we'd check IP, ping, etc.
        await asyncio.sleep(0.05)
        self.metrics['pings'] += 1
        return self.alive

    async def restart(self):
        log.info(f"Restarting connection {self.connection_id} region={self.region}")
        await asyncio.sleep(0.1)
        self.alive = True
        return self.alive
