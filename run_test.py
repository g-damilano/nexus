# run_test.py

import asyncio
from pathlib import Path
import sys
# Ensure the parent directory of this script is on sys.path so 'nexus' package can be imported when running directly.
repo_root = Path(__file__).resolve().parent
src_dir = repo_root / "src"
for candidate in (src_dir, repo_root):
    path = str(candidate)
    if candidate.exists() and path not in sys.path:
        sys.path.insert(0, path)
from nexus import NexusRuntime
from nexus.config import LISTENER_HOST

async def start_runtime():
    runtime = NexusRuntime(dry_run=False)
    await runtime.start()
    return runtime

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
    runtime = await start_runtime()
    resp = await send_raw_http(LISTENER_HOST, 8081)
    print("---- Response received (truncated) ----")
    print(resp[:500])
    await runtime.stop()

if __name__ == '__main__':
    asyncio.run(main_test())
