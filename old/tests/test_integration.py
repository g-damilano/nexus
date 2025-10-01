# old/tests/test_integration.py

import pytest, asyncio
pytest.importorskip('httptools')
from nexus.infrastructure import Infrastructure
from nexus.config import LISTENER_HOST
import socket

# Integration test: start a small local HTTP server as target, then infra and send request through proxy.
async def _start_target_server(loop, port=18080):
    async def handle(reader, writer):
        data = await reader.read(65536)
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\nhello")
        await writer.drain()
        writer.close()
        await writer.wait_closed()
    server = await asyncio.start_server(handle, '127.0.0.1', port)
    return server

@pytest.mark.asyncio
async def test_integration_flow(event_loop):
    # start target server
    target = await _start_target_server(event_loop, port=18080)
    infra = Infrastructure()
    # override config to point to localhost target by editing wrapper usage? We'll rely on Host header.
    task = asyncio.create_task(infra.start())
    await asyncio.sleep(0.5)
    # send raw HTTP to proxy (port configured in PROXY_PORTS default)
    reader, writer = await asyncio.open_connection(LISTENER_HOST, 8081)
    req = "GET / HTTP/1.1\r\nHost: 127.0.0.1:18080\r\nConnection: close\r\n\r\n"
    writer.write(req.encode())
    await writer.drain()
    data = await reader.read(65536)
    writer.close()
    await writer.wait_closed()
    # cleanup
    await infra.stop()
    task.cancel()
    target.close()
    await target.wait_closed()
    assert b'hello' in data
