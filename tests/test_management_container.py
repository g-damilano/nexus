"""Explicit Docker transport contracts; no real listeners/processes in pytest."""
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from nexus.management import container_transport as transport
from nexus.management.bootstrap import BootstrapError


class Reader:
    def __init__(self, *chunks):
        self.chunks = list(chunks)
        self.sizes = []

    async def read(self, maximum):
        self.sizes.append(maximum)
        return self.chunks.pop(0) if self.chunks else b""


class Writer:
    def __init__(self):
        self.data = bytearray()
        self.closed = False
        self.eof = False
        self.drains = 0

    def write(self, chunk):
        self.data.extend(chunk)

    async def drain(self):
        self.drains += 1

    def can_write_eof(self):
        return True

    def write_eof(self):
        self.eof = True

    def close(self):
        self.closed = True

    async def wait_closed(self):
        return


@pytest.mark.asyncio
async def test_relay_preserves_host_origin_and_bytes_without_forwarded_authority(monkeypatch):
    request = b"POST /api/status HTTP/1.1\r\nHost: 127.0.0.1:18765\r\nOrigin: http://127.0.0.1:18765\r\n\r\n"
    response = b"HTTP/1.1 401 Unauthorized\r\n\r\nLocal login required."
    incoming, outgoing = Reader(request), Writer()
    backend, target = Reader(response), Writer()
    connect = AsyncMock(return_value=(backend, target))
    monkeypatch.setattr(transport.asyncio, "open_connection", connect)
    relay = transport.ContainerRelay()
    await relay.handle(incoming, outgoing)
    connect.assert_awaited_once_with("127.0.0.1", 8765, limit=65536)
    assert target.data == request and outgoing.data == response
    assert b"Forwarded" not in target.data
    assert target.eof and outgoing.eof and target.closed and outgoing.closed
    assert incoming.sizes and all(n == 65536 for n in incoming.sizes)
    assert not relay.tasks


@pytest.mark.asyncio
@pytest.mark.parametrize("reason", ["closing", "capacity"])
async def test_closed_or_full_gateway_does_not_open_backend(monkeypatch, reason):
    connect = AsyncMock()
    monkeypatch.setattr(transport.asyncio, "open_connection", connect)
    relay = transport.ContainerRelay()
    if reason == "closing":
        relay.closing = True
    else:
        relay.MAX_CONNECTIONS = 0
    client = Writer()
    await relay.handle(Reader(), client)
    connect.assert_not_awaited()
    assert client.closed and not relay.tasks


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [OSError("synthetic"), TimeoutError()])
async def test_failed_fixed_backend_connection_closes_client(monkeypatch, error):
    monkeypatch.setattr(transport.asyncio, "open_connection", AsyncMock(side_effect=error))
    relay = transport.ContainerRelay()
    client = Writer()
    await relay.handle(Reader(), client)
    assert client.closed and not relay.tasks


@pytest.mark.asyncio
async def test_shutdown_cancels_owned_active_connections_and_closes_streams(monkeypatch):
    entered = asyncio.Event()
    class BlockingReader:
        async def read(self, maximum):
            entered.set()
            await asyncio.Event().wait()
    client, backend = Writer(), Writer()
    monkeypatch.setattr(transport.asyncio, "open_connection",
                        AsyncMock(return_value=(BlockingReader(), backend)))
    relay = transport.ContainerRelay()
    task = asyncio.create_task(relay.handle(BlockingReader(), client))
    await entered.wait()
    await relay.close()
    assert task.cancelled() and client.closed and backend.closed and not relay.tasks
    assert relay.closing


@pytest.mark.asyncio
async def test_slow_connection_expires_without_unbounded_buffering(monkeypatch):
    class Slow:
        async def read(self, maximum):
            await asyncio.Event().wait()
    client, backend = Writer(), Writer()
    monkeypatch.setattr(transport.asyncio, "open_connection",
                        AsyncMock(return_value=(Slow(), backend)))
    relay = transport.ContainerRelay()
    relay.IDLE_SECONDS = .01
    await relay.handle(Slow(), client)
    assert client.closed and backend.closed and not relay.tasks


def test_gateway_never_selected_by_normal_management_startup():
    source = (Path(__file__).resolve().parents[1] / "src/nexus/management/bootstrap.py").read_text()
    assert 'parser.add_argument("--container-gateway", action="store_true"' in source
    assert "if args.container_gateway:" in source
    assert 'web.run_app(app, host=(["127.0.0.1", lan_address] if lan_address else "127.0.0.1")' in source


def test_gateway_rejects_native_windows_before_touching_state():
    if transport.sys.platform != "linux":
        with pytest.raises(BootstrapError, match="non-root Docker Linux"):
            transport.require_container()


def test_supplied_compose_matches_advertised_loopback_port_and_least_authority():
    root = Path(__file__).resolve().parents[1]
    compose = (root / "docker/compose.management.yaml").read_text()
    dockerfile = (root / "docker/management.Dockerfile").read_text()
    assert '"127.0.0.1:${NEXUS_MANAGEMENT_PORT:-8765}:8766"' in compose
    assert '["--container-gateway", "--port", "${NEXUS_MANAGEMENT_PORT:-8765}"]' in compose
    assert "network_mode: host" not in compose
    assert "read_only: true" in compose and "cap_drop: [ALL]" in compose
    assert "docker.sock" not in compose and "/dev/net/tun" not in compose
    assert 'USER 10001:10001' in dockerfile
    assert 'CMD ["--container-gateway"]' in dockerfile
