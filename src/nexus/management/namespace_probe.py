"""Opt-in Linux probe transport. Never installed into the default bootstrap.

Uses an ALREADY provisioned, dedicated network namespace. This module does not
create networks, grant permission, or attest that an operator's isolation policy
is adequate. No shell, sudo, HTTP authority, or host-route probe is available.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import secrets
import signal
import stat
import sys
import tempfile
import time

from .qualification import ProbeCleanup, ProbeObservation, ProbeTarget


class NamespaceProbeError(RuntimeError):
    """Fixed public failure; never includes worker output or credential values."""


@dataclass(frozen=True)
class NamespacePermit:
    """Trusted Python permission, freshly bound to this exact target object."""

    target: ProbeTarget
    namespace_identity: tuple[int, int]
    expires_at: float
    authorized: bool = False


@dataclass(frozen=True)
class ProbeDestination:
    """Explicit numeric DNS and HTTPS destinations; no ambient DNS or proxy."""

    dns_server: str
    hostname: str
    address: str
    path: str = "/"
    port: int = 443

    def __post_init__(self):
        for value in (self.dns_server, self.address):
            address = ipaddress.IPv4Address(value)
            if (address.is_unspecified or address.is_multicast or address.is_loopback
                    or int(address) == 0xFFFFFFFF):
                raise ValueError("A non-loopback unicast IPv4 destination is required")
        if (not isinstance(self.hostname, str) or len(self.hostname) > 253
                or not re.fullmatch(r"[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*", self.hostname)
                or any(len(part) > 63 for part in self.hostname.split("."))):
            raise ValueError("A DNS hostname is required")
        if (not isinstance(self.path, str) or not self.path.startswith("/")
                or len(self.path) > 1024 or any(ord(c) < 33 or ord(c) > 126 for c in self.path)):
            raise ValueError("A bounded ASCII HTTPS path is required")
        if type(self.port) is not int or not 1 <= self.port <= 65535:
            raise ValueError("A valid HTTPS port is required")


class LinuxNamespaceProbe:
    scope = "live"
    isolated = True

    def __init__(self, namespace, profiles_path, destination, *, authorization_provider=None,
                 timeout=60.0, clock=time.time, work_directory=None):
        if not isinstance(namespace, str) or not re.fullmatch(r"nexus-probe-[a-z0-9-]{1,32}", namespace):
            raise ValueError("A dedicated nexus-probe namespace name is required")
        if type(destination) is not ProbeDestination:
            raise TypeError("A typed probe destination is required")
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 0 < timeout <= 120:
            raise ValueError("A bounded operation timeout is required")
        self.namespace, self.profiles_path = namespace, Path(profiles_path).absolute()
        self.destination, self.authorization_provider = destination, authorization_provider
        self.timeout, self.clock = timeout, clock
        # Trusted supervisor-owned scratch parent; never supplied over RPC.
        self.work_directory = None if work_directory is None else Path(work_directory).absolute()
        self._session = None
        self._target = None
        self._inspections = set()

    def _authorize(self, target, identity):
        permit = self.authorization_provider(target) if callable(self.authorization_provider) else None
        now = self.clock()
        if (type(permit) is not NamespacePermit or permit.target is not target
                or permit.authorized is not True or permit.namespace_identity != identity
                or type(permit.expires_at) not in (int, float)
                or not math.isfinite(permit.expires_at)
                or type(now) not in (int, float) or not math.isfinite(now)
                or not now < permit.expires_at <= now + 300):
            raise NamespaceProbeError("namespace_execution_not_authorized")
        return permit

    def _namespace_identity(self):
        if sys.platform != "linux" or os.geteuid() != 0:
            raise NamespaceProbeError("linux_privileged_probe_required")
        path = Path("/run/netns") / self.namespace
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0
                or info.st_mode & 0o022 or path.is_symlink()):
            raise NamespaceProbeError("namespace_identity_rejected")
        identity = (info.st_dev, info.st_ino)
        host = os.stat("/proc/self/ns/net")
        if identity == (host.st_dev, host.st_ino):
            raise NamespaceProbeError("host_namespace_rejected")
        return identity

    async def _command(self, *args):
        # Retain command custody even when the caller times out/cancels. Commands
        # are read-only; never execute ip netns add/delete or host route changes.
        async def inspect():
            process = await asyncio.create_subprocess_exec(
                "/usr/sbin/ip", *args, stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL, limit=65536)
            try:
                # Bounded reader, not communicate(), which buffers without limit.
                async def read():
                    output = bytearray()
                    while len(output) <= 65536:
                        block = await process.stdout.read(min(8192, 65537 - len(output)))
                        if not block:
                            break
                        output.extend(block)
                    return bytes(output)
                output = await asyncio.wait_for(read(), self.timeout)
                if len(output) > 65536:
                    raise NamespaceProbeError("namespace_inspection_failed")
                await asyncio.wait_for(process.wait(), self.timeout)
                if process.returncode != 0:
                    raise NamespaceProbeError("namespace_inspection_failed")
                return output
            finally:
                if process.returncode is None:
                    process.kill()
                    await process.wait()
        task = asyncio.create_task(inspect())
        self._inspections.add(task)
        try:
            return await asyncio.shield(task)
        finally:
            # Completed tasks remain until cleanup; retrieving errors prevents
            # unhandled-task diagnostics from disclosing subprocess details.
            if task.done() and not task.cancelled():
                task.exception()

    async def _snapshot(self):
        pids = await self._command("netns", "pids", self.namespace)
        if pids.strip():
            raise NamespaceProbeError("namespace_not_empty")
        result = []
        for command in (("link", "show"), ("address", "show"),
                        ("-4", "route", "show", "table", "all"),
                        ("-6", "route", "show", "table", "all"),
                        ("-4", "rule", "show"), ("-6", "rule", "show")):
            raw = await self._command("-n", self.namespace, "-j", *command)
            result.append(json.loads(raw))
        return result

    async def open(self, target, credentials):
        if self._target is not None:
            raise NamespaceProbeError("namespace_probe_busy")
        if type(target) is not ProbeTarget or target.endpoint_id not in target.intent.endpoint_ids:
            raise NamespaceProbeError("probe_target_rejected")
        self._target = target
        try:
            identity = self._namespace_identity()
            permit = self._authorize(target, identity)
            if (type(credentials) is not tuple or len(credentials) != 2
                    or any(not isinstance(c, str) or not c or len(c) > 4096
                           or any(x in c for x in ("\r", "\n", "\0")) for c in credentials)):
                raise NamespaceProbeError("probe_credentials_rejected")
            session = _NamespaceSession(self, target, identity)
            self._session = session
            await session.prepare()
            permit = self._authorize(target, identity)
            await session.start(credentials, permit)
            return session
        except asyncio.CancelledError:
            raise
        except Exception:
            raise NamespaceProbeError("namespace_probe_open_failed") from None

    async def abort(self, target):
        if target is not self._target:
            return ProbeCleanup(target)
        if self._session is None:
            self._target = None
            return ProbeCleanup(target, True)  # No subprocess was attempted.
        return await self._session.close()


class _NamespaceSession:
    def __init__(self, driver, target, identity):
        self.driver, self.target, self.identity = driver, target, identity
        self.nonce = secrets.token_hex(24)
        self.process = None
        self.spawn = None
        self.lock_file = None
        self.work_dir = None
        self.baseline = None
        self.closed = False
        self.sequence = 0

    async def prepare(self):
        import fcntl
        # Lock the mounted namespace itself, not an unlinkable sidecar name.
        fd = os.open("/run/netns/" + self.driver.namespace, os.O_RDONLY | os.O_NOFOLLOW)
        self.lock_file = os.fdopen(fd, "rb")
        info = os.fstat(fd)
        if (info.st_dev, info.st_ino) != self.identity:
            raise NamespaceProbeError("namespace_identity_changed")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.baseline = await self.driver._snapshot()

    async def start(self, credentials, permit):
        self.work_dir = tempfile.TemporaryDirectory(
            prefix="nexus-probe-session-", dir=self.driver.work_directory)
        self.spawn = asyncio.create_task(asyncio.create_subprocess_exec(
            "/usr/sbin/ip", "netns", "exec", self.driver.namespace,
            sys.executable, "-I", "-m", "nexus.management.namespace_worker",
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL, limit=16384, start_new_session=True,
            env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C.UTF-8",
                 "TMPDIR": self.work_dir.name}))
        self.process = await asyncio.shield(self.spawn)
        payload = {
            "nonce": self.nonce, "namespace_identity": self.identity,
            "profiles_path": str(self.driver.profiles_path),
            "endpoint_id": self.target.endpoint_id,
            "profile_fingerprint": self.target.profile_fingerprint,
            "credentials": credentials, "expires_at": permit.expires_at,
            "destination": vars(self.driver.destination),
        }
        reply = await self._exchange(payload)
        if reply != {"nonce": self.nonce, "state": "ready"}:
            raise NamespaceProbeError("namespace_worker_rejected")

    async def _exchange(self, payload):
        process = self.process
        if process is None or process.returncode is not None:
            raise NamespaceProbeError("namespace_worker_unavailable")
        process.stdin.write(json.dumps(payload).encode() + b"\n")
        await process.stdin.drain()
        raw = await asyncio.wait_for(process.stdout.readline(), self.driver.timeout)
        if len(raw) > 16384:
            raise NamespaceProbeError("namespace_worker_rejected")
        return json.loads(raw)

    async def check(self, check):
        order = ("authentication", "tunnel", "dns", "traffic")
        if self.closed or self.sequence >= len(order) or check != order[self.sequence]:
            raise NamespaceProbeError("probe_check_order_rejected")
        self.driver._authorize(self.target, self.identity)
        if self.driver._namespace_identity() != self.identity:
            raise NamespaceProbeError("namespace_identity_changed")
        reply = await self._exchange({"check": check, "nonce": self.nonce})
        self.driver._authorize(self.target, self.identity)
        if self.driver._namespace_identity() != self.identity:
            raise NamespaceProbeError("namespace_identity_changed")
        if (type(reply) is not dict or set(reply) != {"nonce", "check", "passed"}
                or reply["nonce"] != self.nonce or reply["check"] != check
                or reply["passed"] is not True):
            raise NamespaceProbeError("namespace_check_failed")
        self.sequence += 1
        return ProbeObservation(self.target, check, True, self.driver.clock(), True, "live")

    async def close(self):
        # Cleanup is permitted after authorization expiry/revocation.
        if self.closed:
            return ProbeCleanup(self.target, True)
        if any(not task.done() for task in self.driver._inspections):
            return ProbeCleanup(self.target)
        for task in self.driver._inspections:
            if not task.cancelled():
                task.exception()
        if self.spawn is not None:
            if not self.spawn.done():
                return ProbeCleanup(self.target)
            try:
                self.process = self.spawn.result()
            except BaseException:
                # A failed spawn cannot attest to no late-created process.
                return ProbeCleanup(self.target)
        process = self.process
        if process is not None:
            if process.returncode is None:
                try:
                    await self._exchange({"close": True, "nonce": self.nonce})
                    await asyncio.wait_for(process.wait(), self.driver.timeout)
                except Exception:
                    if process.returncode is None:
                        os.killpg(process.pid, signal.SIGKILL)
                        await process.wait()
            # A crashed worker may leave OpenVPN; never assume process exit is
            # cleanup. Unknown namespace occupants are quarantined, not killed.
        try:
            if self.spawn is None:
                # Failed preflight cannot have started VPN or modified networking.
                if self.lock_file is not None:
                    self.lock_file.close()
                self.driver._session = self.driver._target = None
                self.driver._inspections.clear()
                self.closed = True
                return ProbeCleanup(self.target, True)
            if self.driver._namespace_identity() != self.identity:
                return ProbeCleanup(self.target)
            current = await self.driver._snapshot()
            if self.baseline is None or current != self.baseline:
                return ProbeCleanup(self.target)
        except Exception:
            return ProbeCleanup(self.target)
        if self.lock_file is not None:
            self.lock_file.close()
        if self.work_dir is not None:
            self.work_dir.cleanup()
        self.driver._session = self.driver._target = None
        self.driver._inspections.clear()
        self.closed = True
        return ProbeCleanup(self.target, True)
