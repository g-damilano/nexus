# old/proxy/proxy_listener.py
import asyncio
import json
import uuid
from ..wrappers.http_wrapper import HTTPWrapper
from ..log_compat import log

class ProxyListener:
    def __init__(self, host, port, region, controller_factory, wrapper_factory):
        self.host = host
        self.port = port
        self.region = region
        self.controller_factory = controller_factory
        self.wrapper_factory = wrapper_factory
        self.server = None
        self._running = False

    async def handle_client(self, reader, writer):
        peer = writer.get_extra_info('peername')
        log.info(f"Accepted connection from {peer} on port {self.port} (region={self.region})")
        try:
            data = await asyncio.wait_for(reader.read(65536), timeout=5)
        except asyncio.TimeoutError:
            log.warning("Timeout reading from client")
            writer.close()
            await writer.wait_closed()
            return
        text = data.decode('utf-8', errors='ignore')
        # VERY naive parse: look for GET line and Host header
        lines = text.split('\r\n')
        if not lines:
            writer.close()
            await writer.wait_closed()
            return
        first = lines[0].split()
        if len(first) < 2:
            writer.close()
            await writer.wait_closed()
            return
        method, path = first[0], first[1]
        host = None
        headers = {}
        for ln in lines[1:]:
            if not ln:
                break
            parts = ln.split(":",1)
            if len(parts)==2:
                k,v = parts[0].strip(), parts[1].strip()
                headers[k]=v
                if k.lower()=='host':
                    host=v
        target = f"http://{host}{path}" if host else path
        raw_request = {'method':method,'target':target,'headers':headers,'body':None}
        wrapper = self.wrapper_factory('http')
        tx_id = str(uuid.uuid4())
        schema = wrapper.wrap(raw_request, metadata={'transaction_id':tx_id, 'options':{}})
        # Create controller and submit
        controller = self.controller_factory('transaction')
        response_schema = await controller.handle_transaction(schema, port=self.port, region=self.region)
        raw_response = wrapper.unwrap(response_schema)
        writer.write(raw_response)
        await writer.drain()
        writer.close()
        await writer.wait_closed()
        log.info(f"Closed connection {peer} tx={tx_id}")

    async def run(self):
        self._running = True
        self.server = await asyncio.start_server(self.handle_client, self.host, self.port)
        addrs = ', '.join(str(sock.getsockname()) for sock in self.server.sockets)
        log.info(f"ProxyListener serving on {addrs} for region {self.region}")
        async with self.server:
            await self.server.serve_forever()

    def stop(self):
        if self.server:
            self.server.close()
