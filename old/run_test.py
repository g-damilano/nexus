# old/run_test.py

import asyncio
from pathlib import Path
import sys
# Ensure the parent directory of this script is on sys.path so 'nexus' package can be imported when running directly.
repo_root = Path(__file__).resolve().parent
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))
from nexus import Infrastructure
from nexus.config import LISTENER_HOST, PROXY_PORTS
from nexus.log_compat import log

async def start_infra():
    infra = Infrastructure()
    task = asyncio.create_task(infra.start())
    await asyncio.sleep(0.3)
    return infra, task

async def send_raw_http(host, port):
    reader, writer = await asyncio.open_connection(host, port)
    req = "GET / HTTP/1.1\r\nHost: example.com\r\nConnection: close\r\n\r\n"
    writer.write(req.encode())
    await writer.drain()
    data = await reader.read(65536)
    writer.close()
    await writer.wait_closed()
    return data.decode('utf-8', errors='ignore')

async def main_test():
    infra, task = await start_infra()
    resp = await send_raw_http(LISTENER_HOST, 8081)
    print("---- Response received (truncated) ----")
    print(resp[:500])
    await infra.stop()
    try:
        await task
    except asyncio.CancelledError:
        pass

if __name__ == '__main__':
    asyncio.run(main_test())
