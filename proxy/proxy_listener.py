# nexus/proxy/proxy_listener.py
import asyncio
from aiohttp import web
from nexus.logger import logger
from nexus.proxy.proxy_controller import ProxyController

class ProxyListener:
    def __init__(self, host='127.0.0.1', port=8080, controller=None):
        self.host = host
        self.port = port
        self.controller = controller or ProxyController()

    async def handle_request(self, request: web.Request):
        raw_req = {
            'method': request.method,
            'path': str(request.rel_url),
            'headers': dict(request.headers),
            'body': await request.read()
        }
        logger.debug(f"Received request: {raw_req['method']} {raw_req['path']}")
        transaction = await self.controller.wrap_transaction(raw_req)
        raw_response = await self.controller.unwrap_transaction(transaction)
        return web.Response(body=raw_response)

    def start(self):
        app = web.Application()
        app.router.add_route('*', '/{tail:.*}', self.handle_request)
        logger.info(f"Starting ProxyListener on {self.host}:{self.port}")
        web.run_app(app, host=self.host, port=self.port)
