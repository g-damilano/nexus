"""Opt-in Docker transport, not remote management or another control plane.

The supplied deployment MUST publish 8766 only on host 127.0.0.1 and declare
the same advertised port. A raw bounded relay reaches the unchanged loopback
application; no Forwarded headers, rewritten Host or additional authority.

The relay makes every request appear loopback to the backend, so fresh
browser-side password setup stays CLOSED unless the launcher passes the
explicit installer-supplied local-owner assertion (``local_owner_setup``).
The assertion is a deployment fact, not a secret: it states that the gateway
port is published on host loopback only. There is no token, no expiry and no
automatic trust inference; without the assertion, first setup returns 403 and
a configured instance keeps normal password sign-in.
"""
import asyncio
import os
from pathlib import Path
import signal
import sys

from .bootstrap import BootstrapError, instance_lock, prepare_state


BACKEND_PORT = 8765
GATEWAY_PORT = 8766


def require_container():
    if (sys.platform != "linux" or not Path("/.dockerenv").is_file()
            or os.geteuid() == 0):
        raise BootstrapError("Container transport requires a non-root Docker Linux container.")


async def _close(writer):
    if writer is None:
        return
    writer.close()
    try:
        await asyncio.wait_for(writer.wait_closed(), 1)
    except (OSError, TimeoutError):
        pass


class ContainerRelay:
    MAX_CONNECTIONS = 64
    IDLE_SECONDS = 15
    CONNECT_SECONDS = 3
    CHUNK_BYTES = 64 * 1024

    def __init__(self):
        self.tasks = set()
        self.closing = False

    async def _pump(self, reader, writer):
        while True:
            chunk = await asyncio.wait_for(reader.read(self.CHUNK_BYTES), self.IDLE_SECONDS)
            if not chunk:
                if writer.can_write_eof():
                    writer.write_eof()
                    await asyncio.wait_for(writer.drain(), self.IDLE_SECONDS)
                return
            writer.write(chunk)
            await asyncio.wait_for(writer.drain(), self.IDLE_SECONDS)

    async def handle(self, reader, writer):
        task = asyncio.current_task()
        if self.closing or len(self.tasks) >= self.MAX_CONNECTIONS:
            await _close(writer)
            return
        self.tasks.add(task)
        backend_writer = None
        pumps = []
        try:
            backend_reader, backend_writer = await asyncio.wait_for(
                asyncio.open_connection("127.0.0.1", BACKEND_PORT,
                                        limit=self.CHUNK_BYTES), self.CONNECT_SECONDS)
            pumps = [asyncio.create_task(self._pump(reader, backend_writer)),
                     asyncio.create_task(self._pump(backend_reader, writer))]
            await asyncio.gather(*pumps)
        except (OSError, TimeoutError):
            pass  # Never log request, response, tokens or peer-controlled bytes.
        finally:
            for pump in pumps:
                pump.cancel()
            await asyncio.gather(*pumps, return_exceptions=True)
            await _close(backend_writer)
            await _close(writer)
            self.tasks.discard(task)

    async def close(self):
        self.closing = True
        tasks = list(self.tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def _run(state_dir, advertised_port, *, local_owner_setup=False):
    from aiohttp import web
    from .server import create_app
    relay = ContainerRelay()
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    signals = (signal.SIGTERM, signal.SIGINT)
    installed = []
    try:
        for value in signals:
            loop.add_signal_handler(value, stop.set)
            installed.append(value)
        with instance_lock(state_dir):
            state = prepare_state(state_dir)
            runner = web.AppRunner(create_app(
                state, port=advertised_port,
                container_relay=True, container_first_setup=local_owner_setup),
                access_log=None)
            gateway = None
            try:
                await runner.setup()
                await web.TCPSite(runner, "127.0.0.1", BACKEND_PORT).start()
                gateway = await asyncio.start_server(relay.handle, "0.0.0.0", GATEWAY_PORT,
                                                    limit=relay.CHUNK_BYTES)
                print(f"Container listener ready; requires host publication 127.0.0.1:{advertised_port}:{GATEWAY_PORT}.", flush=True)
                if local_owner_setup:
                    print("Local-owner first setup is asserted: the installer publishes this port on host loopback only.", flush=True)
                else:
                    print("Local-owner first setup is not asserted: browser password setup stays closed until the deployment asserts loopback-only publication.", flush=True)
                print("Host reachability must be checked by the launcher. No VPN is started.", flush=True)
                await stop.wait()
            finally:
                if gateway is not None:
                    gateway.close()
                    await gateway.wait_closed()
                await relay.close()
                await runner.cleanup()
    finally:
        for value in installed:
            loop.remove_signal_handler(value)


def serve(state_dir, advertised_port, *, local_owner_setup=False):
    """Serve the container gateway. ``local_owner_setup`` is the explicit
    installer assertion that the gateway port is published on host loopback
    only; it gates fresh browser password setup and defaults to closed."""
    if type(local_owner_setup) is not bool:
        raise BootstrapError("Container local-owner first setup must be true or false.")
    require_container()
    asyncio.run(_run(state_dir, advertised_port, local_owner_setup=local_owner_setup))
    return 0
