"""Linux Unix-domain transport for the opt-in fixed-vocabulary probe broker.

Only a trusted external supervisor may provision/activate the helper socket.
No listener, root escalation, network connection or service starts on import.
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import socket
import stat
import struct
import sys

from .probe_broker import ProbeBroker, ProbeBrokerError, _request

MAX_FRAME = 16384


def _timeout(value):
    if type(value) not in (int, float) or not 0 < value <= 120:
        raise ValueError("A bounded broker timeout is required")
    return value


def _peer_uid(writer):
    peer = writer.get_extra_info("socket")
    if sys.platform != "linux" or peer is None or peer.family != socket.AF_UNIX:
        raise ProbeBrokerError("probe_broker_peer_unavailable")
    data = peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
    _, uid, _ = struct.unpack("3i", data)
    return uid


def _socket_path(path):
    if sys.platform != "linux" or os.geteuid() == 0:
        raise ProbeBrokerError("unprivileged_linux_management_required")
    return _protected_socket_path(path)


def _protected_socket_path(path):
    """Root-owned socket path validation shared with inherited-socket bootstrap."""
    if not path.is_absolute() or ".." in path.parts:
        raise ProbeBrokerError("probe_broker_socket_rejected")
    # Every ancestor is non-symlink, root-owned and not group/world writable.
    for parent in reversed(path.parents):
        info = parent.lstat()
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0
                or info.st_mode & 0o022 or parent.is_symlink()):
            raise ProbeBrokerError("probe_broker_socket_rejected")
    info = path.lstat()
    if (not stat.S_ISSOCK(info.st_mode) or info.st_uid != 0
            or info.st_mode & 0o007 or path.is_symlink()):
        raise ProbeBrokerError("probe_broker_socket_rejected")
    return info.st_dev, info.st_ino


async def _frame(reader, timeout):
    async def read():
        raw = bytearray()
        while len(raw) <= MAX_FRAME:
            block = await reader.read(min(1024, MAX_FRAME + 1 - len(raw)))
            if not block:
                raise ProbeBrokerError("probe_broker_frame_rejected")
            raw.extend(block)
            end = raw.find(b"\n")
            if end >= 0:
                if end + 1 <= MAX_FRAME:
                    return bytes(raw[:end + 1])
                break
        raise ProbeBrokerError("probe_broker_frame_rejected")
    # Bound both time and memory independently of the supervisor's Reader limit.
    raw = await asyncio.wait_for(read(), timeout)
    # Duplicate keys / nonfinite constants cannot smuggle authority or versions.
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError
            result[key] = value
        return result
    def constant(value):
        raise ValueError
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


async def _close(writer):
    writer.close()
    try:
        await asyncio.wait_for(writer.wait_closed(), 5.0)
    except (ConnectionError, OSError, TimeoutError):
        pass


class UnixProbeTransport:
    """Client verifies root identity before sending even a credential-free frame."""

    def __init__(self, socket_path, *, timeout=90.0):
        self.path, self.timeout = Path(socket_path), _timeout(timeout)
        self._pending = set()

    async def call(self, request):
        if any(not task.done() for task in self._pending):
            raise ProbeBrokerError("probe_broker_transport_busy")
        _request(request)
        raw = json.dumps(request, allow_nan=False).encode() + b"\n"
        if len(raw) > MAX_FRAME:
            raise ProbeBrokerError("probe_broker_frame_rejected")
        # Own connect/read/close across acquisition cancellation. A timed-out
        # response never becomes a later successful observation in the client.
        task = asyncio.create_task(self._call(raw))
        self._pending.add(task)
        def done(completed):
            self._pending.discard(completed)
            if not completed.cancelled():
                completed.exception()
        task.add_done_callback(done)
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            raise
        except Exception:
            raise ProbeBrokerError("probe_broker_transport_failed") from None

    async def _call(self, raw):
        identity = _socket_path(self.path)
        reader, writer = await asyncio.wait_for(
            asyncio.open_unix_connection(str(self.path), limit=MAX_FRAME), self.timeout)
        try:
            if _peer_uid(writer) != 0 or _socket_path(self.path) != identity:
                raise ProbeBrokerError("probe_broker_peer_rejected")
            writer.write(raw)
            await asyncio.wait_for(writer.drain(), self.timeout)
            return await _frame(reader, self.timeout)
        finally:
            await _close(writer)


async def serve_probe_connection(reader, writer, broker, *, timeout=90.0):
    """Handler for a supervisor-owned socket, not a bootstrap listener factory.

    Kernel peer identity is independent of JSON. Only the one configured
    non-root management UID is accepted; no claims in the frame can override it.
    Disconnect/cancellation leaves broker operation custody alive for ticketed
    cleanup. No automatic lost-connection success or unknown-ticket cleanup.
    """
    try:
        timeout = _timeout(timeout)
        if sys.platform != "linux" or os.geteuid() != 0 or type(broker) is not ProbeBroker:
            return
        uid = _peer_uid(writer)
        if uid != broker.management_uid:
            return
        request = _request(await _frame(reader, timeout))
        response = await broker.dispatch(uid, request)
        writer.write(json.dumps(response, allow_nan=False).encode() + b"\n")
        await asyncio.wait_for(writer.drain(), timeout)
    except asyncio.CancelledError:
        raise
    except Exception:
        pass  # Never forward a parsing, policy, filesystem or driver exception.
    finally:
        await _close(writer)
