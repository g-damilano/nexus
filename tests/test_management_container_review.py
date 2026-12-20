"""Independent round-23 review: synthetic streams only, no application sockets."""
import asyncio
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from nexus.management import bootstrap
from nexus.management import container_transport as transport


ROOT = Path(__file__).resolve().parents[1]


class Reader:
    def __init__(self, *chunks):
        self.chunks = list(chunks)
        self.sizes = []

    async def read(self, size):
        self.sizes.append(size)
        return self.chunks.pop(0) if self.chunks else b""


class Writer:
    def __init__(self, eof=True):
        self.data = bytearray()
        self.eof = eof
        self.eof_written = False
        self.closed = False
        self.drains = 0

    def write(self, chunk):
        self.data.extend(chunk)

    async def drain(self):
        self.drains += 1

    def can_write_eof(self):
        return self.eof

    def write_eof(self):
        self.eof_written = True

    def close(self):
        self.closed = True

    async def wait_closed(self):
        pass


@pytest.mark.asyncio
async def test_review_duplex_bytes_are_not_http_rewritten(monkeypatch):
    request = (b"POST /api/example HTTP/1.1\r\nHost: localhost:9123\r\n"
               b"Origin: http://localhost:9123\r\nForwarded: for=example\r\n"
               b"Cookie: synthetic=review\r\nContent-Length: 4\r\n\r\n\x00\xff\r\n")
    response = b"HTTP/1.1 403 Forbidden\r\nContent-Length: 2\r\n\r\nno"
    client, backend = Writer(), Writer()
    connect = AsyncMock(return_value=(Reader(response[:17], response[17:]), backend))
    monkeypatch.setattr(transport.asyncio, "open_connection", connect)
    relay = transport.ContainerRelay()
    await relay.handle(Reader(request[:31], request[31:]), client)
    assert bytes(backend.data) == request
    assert bytes(client.data) == response
    assert backend.eof_written and client.eof_written
    assert backend.closed and client.closed
    assert not relay.tasks
    connect.assert_awaited_once_with("127.0.0.1", 8765, limit=65536)


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [OSError("synthetic refusal"), TimeoutError()])
async def test_review_connect_failure_closes_client_without_bytes(monkeypatch, error):
    monkeypatch.setattr(transport.asyncio, "open_connection", AsyncMock(side_effect=error))
    relay, writer = transport.ContainerRelay(), Writer()
    await relay.handle(Reader(b"private synthetic request"), writer)
    assert writer.closed and not writer.data and not relay.tasks


@pytest.mark.asyncio
async def test_review_capacity_rejects_before_backend_connect(monkeypatch):
    connect = AsyncMock()
    monkeypatch.setattr(transport.asyncio, "open_connection", connect)
    relay, writer = transport.ContainerRelay(), Writer()
    occupied = {object() for _ in range(relay.MAX_CONNECTIONS)}
    relay.tasks.update(occupied)
    await relay.handle(Reader(), writer)
    assert writer.closed
    assert relay.tasks == occupied
    connect.assert_not_called()


@pytest.mark.asyncio
async def test_review_closing_rejects_new_connections(monkeypatch):
    connect = AsyncMock()
    monkeypatch.setattr(transport.asyncio, "open_connection", connect)
    relay, writer = transport.ContainerRelay(), Writer()
    await relay.close()
    await relay.handle(Reader(), writer)
    assert writer.closed
    connect.assert_not_called()


@pytest.mark.asyncio
async def test_review_idle_failure_cancels_other_direction(monkeypatch):
    hanging_cancelled = asyncio.Event()

    class HangingReader:
        async def read(self, size):
            try:
                await asyncio.Future()
            finally:
                hanging_cancelled.set()

    reader = SimpleNamespace(read=AsyncMock(side_effect=TimeoutError()))
    backend, client = Writer(), Writer()
    monkeypatch.setattr(transport.asyncio, "open_connection",
                        AsyncMock(return_value=(HangingReader(), backend)))
    relay = transport.ContainerRelay()
    await relay.handle(reader, client)
    assert hanging_cancelled.is_set()
    assert client.closed and backend.closed and not relay.tasks


@pytest.mark.asyncio
async def test_review_drain_failure_is_bounded_and_cleans_both_sides(monkeypatch):
    backend, client = Writer(), Writer()
    backend.drain = AsyncMock(side_effect=TimeoutError())
    monkeypatch.setattr(transport.asyncio, "open_connection",
                        AsyncMock(return_value=(Reader(), backend)))
    relay = transport.ContainerRelay()
    await relay.handle(Reader(b"synthetic"), client)
    assert backend.closed and client.closed and not relay.tasks


@pytest.mark.asyncio
async def test_review_pump_applies_chunk_and_backpressure_limits():
    reader, writer = Reader(b"a" * 65536, b"b", b""), Writer(eof=False)
    await transport.ContainerRelay()._pump(reader, writer)
    assert reader.sizes == [65536, 65536, 65536]
    assert writer.drains == 2
    assert bytes(writer.data) == b"a" * 65536 + b"b"
    assert not writer.eof_written


@pytest.mark.asyncio
async def test_review_close_cancels_established_connection_and_pumps(monkeypatch):
    started = asyncio.Event()

    class HangingReader:
        async def read(self, size):
            started.set()
            await asyncio.Future()

    backend, client = Writer(), Writer()
    monkeypatch.setattr(transport.asyncio, "open_connection",
                        AsyncMock(return_value=(HangingReader(), backend)))
    relay = transport.ContainerRelay()
    task = asyncio.create_task(relay.handle(HangingReader(), client))
    await started.wait()
    await relay.close()
    assert task.done() and task.cancelled()
    assert backend.closed and client.closed and not relay.tasks
    assert relay.closing


@pytest.mark.parametrize("platform,docker,uid", [
    ("win32", True, 10001), ("darwin", True, 10001),
    ("linux", False, 10001), ("linux", True, 0),
])
def test_review_gateway_rejected_outside_nonroot_linux_container(monkeypatch, platform, docker, uid):
    monkeypatch.setattr(transport.sys, "platform", platform)
    monkeypatch.setattr(transport.Path, "is_file", lambda _: docker)
    monkeypatch.setattr(transport.os, "geteuid", lambda: uid, raising=False)
    with pytest.raises(bootstrap.BootstrapError, match="non-root Docker Linux"):
        transport.require_container()


def test_review_gateway_accepts_only_explicit_container_preconditions(monkeypatch):
    monkeypatch.setattr(transport.sys, "platform", "linux")
    monkeypatch.setattr(transport.Path, "is_file", lambda path: path.as_posix() == "/.dockerenv")
    monkeypatch.setattr(transport.os, "geteuid", lambda: 10001, raising=False)
    transport.require_container()


def test_review_explicit_flag_delegates_advertised_port(monkeypatch, tmp_path):
    serve = Mock(return_value=0)
    monkeypatch.setattr(transport, "serve", serve)
    assert bootstrap.main(["--container-gateway", "--state-dir", str(tmp_path),
                           "--port", "9123"]) == 0
    # Default closed: no local-owner assertion, so browser setup stays closed.
    serve.assert_called_once_with(tmp_path, 9123, local_owner_setup=False)


def test_review_explicit_first_setup_flag_is_passed_through(monkeypatch, tmp_path):
    serve = Mock(return_value=0)
    monkeypatch.setattr(transport, "serve", serve)
    assert bootstrap.main(["--container-gateway", "--container-first-setup",
                           "--state-dir", str(tmp_path), "--port", "9123"]) == 0
    serve.assert_called_once_with(tmp_path, 9123, local_owner_setup=True)


def test_review_first_setup_requires_explicit_gateway(monkeypatch):
    with pytest.raises(SystemExit):
        bootstrap.main(["--container-first-setup", "--state-dir", "/unused-state"])


def test_review_default_keeps_loopback_application_without_gateway(monkeypatch, tmp_path):
    from aiohttp import web
    from nexus.management import server
    serve = Mock(side_effect=AssertionError("gateway must be explicit"))
    app = object()
    run = Mock()
    monkeypatch.setattr(transport, "serve", serve)
    monkeypatch.setattr(bootstrap, "instance_lock", lambda _: nullcontext())
    monkeypatch.setattr(bootstrap, "prepare_state", lambda _: SimpleNamespace(identity_path=tmp_path / "instance-identity", key_path=tmp_path / "instance-key"))
    monkeypatch.setattr(server, "create_app", lambda state, port, control_factory=None: app)
    monkeypatch.setattr(web, "run_app", run)
    assert bootstrap.main(["--state-dir", str(tmp_path), "--port", "9123"]) == 0
    assert run.call_args.args == (app,)
    assert run.call_args.kwargs["host"] == "127.0.0.1"
    assert run.call_args.kwargs["port"] == 9123
    assert run.call_args.kwargs["access_log"] is None
    serve.assert_not_called()


def test_review_compose_loopback_and_advertised_port_are_same():
    text = (ROOT / "docker/compose.management.yaml").read_text()
    assert '["--container-gateway", "--port", "${NEXUS_MANAGEMENT_PORT:-8765}"]' in text
    assert '- "127.0.0.1:${NEXUS_MANAGEMENT_PORT:-8765}:8766"' in text
    assert "network_mode: host" not in text
    assert "docker.sock" not in text
    assert "read_only: true" in text and "cap_drop: [ALL]" in text
    image = (ROOT / "docker/management.Dockerfile").read_text()
    assert 'ENTRYPOINT ["nexus-management"]' in image
    assert 'CMD ["--container-gateway"]' in image


@pytest.mark.asyncio
async def test_review_signal_shutdown_preserves_listener_order_and_cleanup(monkeypatch, tmp_path):
    from aiohttp import web
    from nexus.management import server
    calls = []
    runner = SimpleNamespace(setup=AsyncMock(), cleanup=AsyncMock())
    gateway = SimpleNamespace(close=Mock(), wait_closed=AsyncMock())
    site = SimpleNamespace(start=AsyncMock())
    app = object()
    create_app = Mock(return_value=app)
    tcp_site = Mock(return_value=site)
    start_server = AsyncMock(return_value=gateway)
    loop = asyncio.get_running_loop()
    def add_signal(sig, callback):
        calls.append(sig)
        callback()  # Synthetic shutdown requested, no OS signals.
    remove_signal = Mock()
    monkeypatch.setattr(loop, "add_signal_handler", add_signal)
    monkeypatch.setattr(loop, "remove_signal_handler", remove_signal)
    monkeypatch.setattr(transport, "instance_lock", lambda _: nullcontext())
    monkeypatch.setattr(transport, "prepare_state",
                        lambda _: SimpleNamespace(token_path=tmp_path / "synthetic-token"))
    monkeypatch.setattr(server, "create_app", create_app)
    monkeypatch.setattr(web, "AppRunner", lambda app, access_log: runner)
    monkeypatch.setattr(web, "TCPSite", tcp_site)
    monkeypatch.setattr(transport.asyncio, "start_server", start_server)
    await transport._run(tmp_path, 9123)
    assert set(calls) == {transport.signal.SIGTERM, transport.signal.SIGINT}
    create_app.assert_called_once()
    assert create_app.call_args.kwargs["port"] == 9123
    tcp_site.assert_called_once_with(runner, "127.0.0.1", 8765)
    assert start_server.call_args.args[1:] == ("0.0.0.0", 8766)
    gateway.close.assert_called_once()
    gateway.wait_closed.assert_awaited_once()
    runner.cleanup.assert_awaited_once()
    assert remove_signal.call_count == 2


@pytest.mark.asyncio
async def test_review_setup_failure_removes_signal_handlers(monkeypatch, tmp_path):
    from aiohttp import web
    from nexus.management import server
    loop = asyncio.get_running_loop()
    remove = Mock()
    monkeypatch.setattr(loop, "add_signal_handler", Mock())
    monkeypatch.setattr(loop, "remove_signal_handler", remove)
    monkeypatch.setattr(transport, "instance_lock", lambda _: nullcontext())
    monkeypatch.setattr(transport, "prepare_state", lambda _: object())
    monkeypatch.setattr(server, "create_app",
                        lambda state, port, container_relay=False,
                        container_first_setup=False: object())
    runner = SimpleNamespace(setup=AsyncMock(side_effect=OSError("synthetic setup failure")),
                             cleanup=AsyncMock())
    monkeypatch.setattr(web, "AppRunner", lambda app, access_log: runner)
    with pytest.raises(OSError, match="synthetic setup"):
        await transport._run(tmp_path, 8765)
    assert remove.call_count == 2
