# old/infrastructure.py
import asyncio
from .config import PROXY_PORTS, LISTENER_HOST
from .proxy.proxy_listener import ProxyListener
from .proxy.proxy_controller import ProxyController
from .wrappers import HTTPWrapper
from .connection_pool import ConnectionPool
from .log_compat import log

class Infrastructure:
    def __init__(self):
        self.config = {'ports': PROXY_PORTS}
        self.pool = ConnectionPool()
        for r in set(PROXY_PORTS.values()):
            self.pool.add_connection(r)
        self.listeners = []
        self.tasks = []

    def wrapper_factory(self, proto):
        if proto == 'http':
            return HTTPWrapper()
        raise RuntimeError("Unknown wrapper")

    def controller_factory(self, typ):
        # only proxy controller for now; pass the pool
        return ProxyController(self.pool)

    async def start(self):
        # Instantiate a listener per configured port
        for port, region in self.config['ports'].items():
            listener = ProxyListener(LISTENER_HOST, port, region, self.controller_factory, self.wrapper_factory)
            self.listeners.append(listener)
            task = asyncio.create_task(listener.run())
            self.tasks.append(task)
        log.info("Infrastructure started listeners")
        # Run forever (or until cancelled)
        await asyncio.gather(*self.tasks)

    async def stop(self):
        for t in self.tasks:
            t.cancel()
        log.info("Infrastructure stopping")
