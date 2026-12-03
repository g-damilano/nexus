"""Unix transport with in-memory streams only. No real sockets/listeners/root."""
import asyncio
from dataclasses import asdict
import json
import socket
import stat
import struct
from types import SimpleNamespace

import pytest

from nexus.management import probe_socket as rpc
from nexus.management.probe_broker import ProbeBroker, ProbeBrokerError
from nexus.management.qualification import ProbeTarget
from nexus.management.service_control import ServiceIntent
from tests.test_probe_broker import boundary  # noqa: F401
from tests.test_qualification_acquisition import setup  # noqa: F401

TICKET = "a" * 48


def message(operation="cleanup"):
    return dict(version=1, ticket=TICKET, operation=operation)


class Writer:
    def __init__(self, uid):
        self.uid = uid
        self.family = 1  # Synthetic AF_UNIX; guard host may not expose that constant.
        self.writes = []
        self.closed = False
    def get_extra_info(self, key):
        return self
    def getsockopt(self, level, option, size):
        assert option == socket.SO_PEERCRED
        return struct.pack("3i", 9000, self.uid, 2000)
    def write(self, raw):
        self.writes.append(raw)
    async def drain(self):
        pass
    def close(self):
        self.closed = True
    async def wait_closed(self):
        pass


def reader(raw):
    stream = asyncio.StreamReader(limit=rpc.MAX_FRAME)
    stream.feed_data(raw)
    stream.feed_eof()
    return stream


@pytest.mark.parametrize("raw", [
    b'{"version":1,"version":1}\n', b'{"a":NaN}\n', b'{"a":Infinity}\n',
    b'{"a":1}', b'x\n', b" " * (rpc.MAX_FRAME + 1) + b"\n",
])
@pytest.mark.asyncio
async def test_framing_rejects_duplicates_nonfinite_truncation_and_overflow(raw):
    with pytest.raises((ValueError, asyncio.IncompleteReadError, asyncio.LimitOverrunError, ProbeBrokerError)):
        await rpc._frame(reader(raw), 1.)


@pytest.mark.parametrize("value", [True, 0, -1, float("inf"), float("nan"), 121, "90"])
def test_transport_budgets_are_strict(value):
    with pytest.raises(ValueError):
        rpc.UnixProbeTransport("/run/nexus/probe.sock", timeout=value)


@pytest.mark.asyncio
async def test_unprivileged_client_checks_root_peer_before_any_message(monkeypatch):
    monkeypatch.setattr(rpc.socket, "AF_UNIX", 1, raising=False)
    writer = Writer(1002)
    called = []
    async def connect(path, **kwargs):
        called.append(path)
        return reader(b"{}\n"), writer
    monkeypatch.setattr(rpc, "_socket_path", lambda path: (1, 2))
    monkeypatch.setattr(rpc.sys, "platform", "linux")
    monkeypatch.setattr(rpc.socket, "SO_PEERCRED", 17, raising=False)
    monkeypatch.setattr(rpc.asyncio, "open_unix_connection", connect, raising=False)
    with pytest.raises(ProbeBrokerError, match="probe_broker_transport_failed"):
        await rpc.UnixProbeTransport("/run/nexus/probe.sock").call(message())
    assert called and not writer.writes and writer.closed


@pytest.mark.asyncio
async def test_client_accepts_only_same_root_socket_identity(monkeypatch):
    monkeypatch.setattr(rpc.socket, "AF_UNIX", 1, raising=False)
    writer = Writer(0)
    reply = message() | {"result": "denied"}
    async def connect(path, **kwargs):
        return reader(json.dumps(reply).encode() + b"\n"), writer
    monkeypatch.setattr(rpc.sys, "platform", "linux")
    monkeypatch.setattr(rpc.socket, "SO_PEERCRED", 17, raising=False)
    monkeypatch.setattr(rpc.asyncio, "open_unix_connection", connect, raising=False)
    identities = iter([(1, 2), (1, 3)])
    monkeypatch.setattr(rpc, "_socket_path", lambda path: next(identities))
    with pytest.raises(ProbeBrokerError):
        await rpc.UnixProbeTransport("/run/nexus/probe.sock").call(message())
    assert not writer.writes and writer.closed


@pytest.mark.asyncio
async def test_transport_root_authenticated_roundtrip_and_close(monkeypatch):
    monkeypatch.setattr(rpc.socket, "AF_UNIX", 1, raising=False)
    writer = Writer(0)
    reply = dict(version=1, ticket=TICKET, result="cleaned", complete=True)
    async def connect(path, **kwargs):
        assert kwargs == {"limit": rpc.MAX_FRAME}
        return reader(json.dumps(reply).encode() + b"\n"), writer
    monkeypatch.setattr(rpc.sys, "platform", "linux")
    monkeypatch.setattr(rpc.socket, "SO_PEERCRED", 17, raising=False)
    monkeypatch.setattr(rpc, "_socket_path", lambda path: (1, 2))
    monkeypatch.setattr(rpc.asyncio, "open_unix_connection", connect, raising=False)
    transport = rpc.UnixProbeTransport("/run/nexus/probe.sock")
    assert await transport.call(message()) == reply
    assert json.loads(writer.writes[0]) == message()
    assert writer.closed


@pytest.mark.parametrize("uid", [0, 1001, 1002])
@pytest.mark.asyncio
async def test_handler_uses_kernel_uid_not_json_claim(monkeypatch, tmp_path, uid):
    monkeypatch.setattr(rpc.socket, "AF_UNIX", 1, raising=False)
    helper = ProbeBroker(SimpleNamespace(store=None), tmp_path, None, management_uid=1001,
                         environment_revision="synthetic")
    calls = []
    async def dispatch(peer_uid, value):
        calls.append((peer_uid, value))
        return dict(version=1, ticket=TICKET, result="denied")
    monkeypatch.setattr(helper, "dispatch", dispatch)
    monkeypatch.setattr(rpc.sys, "platform", "linux")
    monkeypatch.setattr(rpc.os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(rpc.socket, "SO_PEERCRED", 17, raising=False)
    writer = Writer(uid)
    await rpc.serve_probe_connection(reader(json.dumps(message()).encode() + b"\n"), writer, helper)
    assert bool(calls) is (uid == 1001)
    assert bool(writer.writes) is (uid == 1001)
    assert writer.closed


@pytest.mark.asyncio
async def test_handler_rejects_authority_fields_and_nonroot_helper(monkeypatch, tmp_path):
    monkeypatch.setattr(rpc.socket, "AF_UNIX", 1, raising=False)
    helper = ProbeBroker(SimpleNamespace(store=None), tmp_path, None, management_uid=1001,
                         environment_revision="synthetic")
    calls = []
    async def dispatch(*args):
        calls.append(args)
    monkeypatch.setattr(helper, "dispatch", dispatch)
    monkeypatch.setattr(rpc.sys, "platform", "linux")
    monkeypatch.setattr(rpc.os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(rpc.socket, "SO_PEERCRED", 17, raising=False)
    writer = Writer(1001)
    raw = json.dumps(message() | {"authorized": True, "uid": 1001}).encode() + b"\n"
    await rpc.serve_probe_connection(reader(raw), writer, helper)
    assert not calls and not writer.writes and writer.closed
    monkeypatch.setattr(rpc.os, "geteuid", lambda: 1001)
    writer = Writer(1001)
    await rpc.serve_probe_connection(reader(json.dumps(message()).encode() + b"\n"), writer, helper)
    assert not calls and not writer.writes and writer.closed


@pytest.mark.parametrize("kind", ["root_client", "relative", "parent_escape", "parent_writable",
                                  "parent_owner", "parent_link", "socket_owner", "socket_world",
                                  "socket_link", "not_socket"])
def test_socket_path_requires_root_controlled_ancestors_and_restricted_socket(monkeypatch, kind):
    class Parent:
        def lstat(self):
            return SimpleNamespace(st_uid=1001 if kind == "parent_owner" else 0,
                                   st_mode=stat.S_IFDIR | (0o777 if kind == "parent_writable" else 0o750))
        def is_symlink(self):
            return kind == "parent_link"
    class Path:
        parents = [Parent()]
        parts = ("run", "..", "probe.sock") if kind == "parent_escape" else ("run", "probe.sock")
        def is_absolute(self):
            return kind != "relative"
        def is_symlink(self):
            return kind == "socket_link"
        def lstat(self):
            return SimpleNamespace(st_uid=1001 if kind == "socket_owner" else 0,
                                   st_mode=(stat.S_IFREG if kind == "not_socket" else stat.S_IFSOCK)
                                   | (0o666 if kind == "socket_world" else 0o660), st_dev=1, st_ino=2)
    monkeypatch.setattr(rpc.sys, "platform", "linux")
    monkeypatch.setattr(rpc.os, "geteuid", lambda: 0 if kind == "root_client" else 1001, raising=False)
    with pytest.raises(ProbeBrokerError):
        rpc._socket_path(Path())


def test_boundary_modules_not_wired_into_bootstrap():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    for name in ("bootstrap.py", "server.py"):
        content = (root / "src/nexus/management" / name).read_text()
        assert "probe_broker" not in content and "probe_socket" not in content


@pytest.mark.asyncio
async def test_canonical_acquisition_through_real_framing_and_handler_in_memory(boundary, monkeypatch):
    from nexus.management.probe_broker import BrokerProbe
    from nexus.management.qualification import QualificationAcquirer
    b = boundary
    handlers, writes = [], []
    class PipeWriter(Writer):
        def __init__(self, uid, destination):
            super().__init__(uid)
            self.destination = destination
        def write(self, raw):
            writes.append(raw)
            self.destination.feed_data(raw)
        def close(self):
            super().close()
            self.destination.feed_eof()
    async def connect(path, **kwargs):
        client_reader = asyncio.StreamReader(limit=rpc.MAX_FRAME)
        helper_reader = asyncio.StreamReader(limit=rpc.MAX_FRAME)
        client_writer = PipeWriter(0, helper_reader)
        helper_writer = PipeWriter(1001, client_reader)
        handlers.append(asyncio.create_task(
            rpc.serve_probe_connection(helper_reader, helper_writer, b.helper)))
        return client_reader, client_writer
    monkeypatch.setattr(rpc.sys, "platform", "linux")
    monkeypatch.setattr(rpc.os, "geteuid", lambda: 0, raising=False)  # Helper only; client path check is replaced.
    monkeypatch.setattr(rpc.socket, "AF_UNIX", 1, raising=False)
    monkeypatch.setattr(rpc.socket, "SO_PEERCRED", 17, raising=False)
    monkeypatch.setattr(rpc, "_socket_path", lambda path: (1, 2))
    monkeypatch.setattr(rpc.asyncio, "open_unix_connection", connect, raising=False)
    client = BrokerProbe(rpc.UnixProbeTransport("/run/nexus/probe.sock"))
    acquisition = QualificationAcquirer(b.state.control, b.state.accounts, b.state.registry,
                                       probe=client, clock=lambda: 100.)
    result = await acquisition.acquire("a", b.state.control.store.snapshot()["revision"], 0)
    await asyncio.gather(*handlers)
    assert result["outcome"] == "qualified" and result["endpoint_count"] == 2
    assert len(handlers) == 12 and len(writes) == 24
    assert all(len(raw) <= rpc.MAX_FRAME for raw in writes)
    assert not any(secret in b"".join(writes) for secret in (
        b"synthetic-user", b"synthetic-password", str(b.state.profiles).encode()))
    assert not acquisition.cleanup_pending and b.helper._target is None
