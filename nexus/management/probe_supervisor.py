"""Explicit trusted helper bootstrap; default management never imports this.

No process, namespace or socket is provisioned. Only a separately authorized
supervisor may supply an already-listening Unix socket and root-private storage.
Restart recovery verifies existing evidence; it never kills unknown processes,
deletes secret directories, adopts live tunnels or records qualification proof.
"""
from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import stat
import sys
import time

from .bootstrap import instance_lock
from .namespace_probe import LinuxNamespaceProbe
from .probe_broker import ProbeBroker, _finite, _target
from .probe_custody import CustodyJournal, root_directory
from .probe_socket import MAX_FRAME, _close, _protected_socket_path, serve_probe_connection


class SupervisorError(ValueError):
    """Fixed public failure, never state contents or filesystem/worker details."""


@dataclass(frozen=True)
class SupervisorPermit:
    supervisor: object
    namespace_identity: tuple[int, int]
    management_uid: int
    environment_revision: str
    expires_at: float
    authorized: bool = False
    recovery: bool = False


def _capabilities(status):
    entries = [line.split(":", 1)[1].strip() for line in status.splitlines() if line.startswith("CapEff:")]
    required = sum(1 << bit for bit in (12, 13, 21))  # NET_ADMIN, NET_RAW, SYS_ADMIN.
    if len(entries) != 1 or not re.fullmatch("[0-9a-fA-F]{1,16}", entries[0]):
        raise SupervisorError("probe_capability_preflight_failed")
    if int(entries[0], 16) & required != required:
        raise SupervisorError("probe_capability_preflight_failed")


def _linux_preflight():
    """Read-only prerequisites, not an isolation attestation or test probe."""
    _capabilities(Path("/proc/self/status").read_text())
    tun = os.stat("/dev/net/tun")
    if not stat.S_ISCHR(tun.st_mode) or (os.major(tun.st_rdev), os.minor(tun.st_rdev)) != (10, 200):
        raise SupervisorError("probe_tun_preflight_failed")
    openvpn = shutil.which("openvpn", path="/usr/sbin:/usr/bin:/sbin:/bin")
    if openvpn is None:
        raise SupervisorError("probe_executable_preflight_failed")
    for name in ("/usr/sbin/ip", openvpn, sys.executable, __file__):
        path = Path(name).resolve(strict=True)
        for parent in path.parents:
            info = parent.stat()
            if info.st_uid != 0 or info.st_mode & 0o022:
                raise SupervisorError("probe_executable_preflight_failed")
        info = path.stat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022
                or (name != __file__ and not info.st_mode & 0o111)):
            raise SupervisorError("probe_executable_preflight_failed")


class ProbeSupervisor:
    def __init__(self, broker, directory, *, permission_provider=None, clock=time.time):
        if type(broker) is not ProbeBroker or type(broker.driver) is not LinuxNamespaceProbe:
            raise TypeError("Canonical broker and concrete namespace driver are required")
        if broker.custody is not None or broker._ticket is not None:
            raise ValueError("A nonstarted dedicated broker is required")
        self.broker, self.driver = broker, broker.driver
        self.journal = CustodyJournal(directory)
        self.permission_provider, self.clock = permission_provider, clock
        self._identity = self._record = self._lease = self._server = self._closing = self._activation = None
        self._active = self._ready = self._stopping = self._faulted = False
        self._restart_hold = False
        self._preparing = False
        self._connections = set()
        broker.custody = self

    def _permission(self, recovery=False):
        if sys.platform != "linux" or os.geteuid() != 0:
            raise SupervisorError("privileged_linux_supervisor_required")
        identity = self.driver._namespace_identity()
        permit = self.permission_provider(self) if callable(self.permission_provider) else None
        now = self.clock()
        if (type(permit) is not SupervisorPermit or permit.supervisor is not self
                or permit.authorized is not True or (recovery and permit.recovery is not True)
                or permit.namespace_identity != identity
                or (self._identity is not None and self._identity != identity)
                or permit.management_uid != self.broker.management_uid
                or type(permit.management_uid) is not int
                or permit.environment_revision != self.broker.environment_revision
                or not _finite(now) or not _finite(permit.expires_at)
                or not now < permit.expires_at <= now + 300):
            raise SupervisorError("probe_supervisor_not_authorized")
        return identity

    @property
    def workspace(self):
        return self.journal.directory / ("generation-" + self._record["generation"])

    def _validate(self, value):
        if (type(value) is not dict or set(value) != {
                "version", "identity", "management_uid", "environment_revision",
                "generation", "baseline", "ticket", "target", "clean"}
                or type(value["version"]) is not int or value["version"] != 1
                or value["identity"] != list(self._identity)
                or any(type(n) is not int or n < 0 for n in value["identity"])
                or value["management_uid"] != self.broker.management_uid
                or type(value["management_uid"]) is not int
                or value["environment_revision"] != self.broker.environment_revision
                or not isinstance(value["generation"], str)
                or not re.fullmatch("[0-9a-f]{32}", value["generation"])
                or type(value["baseline"]) is not list or len(value["baseline"]) != 6
                or any(type(row) is not list for row in value["baseline"])
                or type(value["clean"]) is not bool):
            raise SupervisorError("probe_custody_record_rejected")
        if value["ticket"] is None:
            if value["target"] is not None or value["clean"] is not True:
                raise SupervisorError("probe_custody_record_rejected")
        elif (not isinstance(value["ticket"], str) or not re.fullmatch("[0-9a-f]{48}", value["ticket"])):
            raise SupervisorError("probe_custody_record_rejected")
        else:
            _target(value["target"])
        return value

    async def _restored(self):
        root_directory(self.workspace)
        if any(self.workspace.iterdir()):
            raise SupervisorError("probe_private_state_cleanup_required")
        if self.driver._namespace_identity() != self._identity:
            raise SupervisorError("probe_namespace_changed")
        current = await self.driver._snapshot()  # Includes empty PID set, both route families/rules.
        if self.driver._namespace_identity() != self._identity:
            raise SupervisorError("probe_namespace_changed")
        root_directory(self.workspace)
        if any(self.workspace.iterdir()):
            raise SupervisorError("probe_private_state_cleanup_required")
        if current != self._record["baseline"]:
            raise SupervisorError("probe_network_cleanup_required")

    async def prepare(self):
        if self._active or self._preparing or self._stopping:
            raise SupervisorError("probe_supervisor_already_prepared")
        self._identity = self._permission()
        _linux_preflight()
        if (self.driver._target is not None or self.driver._session is not None
                or self.broker._operation is not None or self.driver.work_directory is not None):
            raise SupervisorError("probe_supervisor_binding_in_use")
        root_directory(self.journal.directory, missing=True)
        lease = instance_lock(self.journal.directory)
        lease.__enter__()
        self._lease, self._active = lease, True
        self._preparing = True
        try:
            record = self.journal.load()
            if record is None:
                baseline = await self.driver._snapshot()
                self._permission()
                if self._stopping:
                    raise SupervisorError("probe_supervisor_stopping")
                record = dict(version=1, identity=list(self._identity),
                              management_uid=self.broker.management_uid,
                              environment_revision=self.broker.environment_revision,
                              generation=secrets.token_hex(16), baseline=baseline,
                              ticket=None, target=None, clean=True)
                self._record = self._validate(record)
                self.workspace.mkdir(mode=0o700)
                root_directory(self.workspace)
                self.journal.save(record)
            else:
                self._record = self._validate(record)
            self.driver.work_directory = self.workspace
            if record["clean"]:
                await self._restored()
                self._permission()
                if self._stopping:
                    raise SupervisorError("probe_supervisor_stopping")
                self._ready = True
                if record["ticket"] is not None:
                    self.broker._receipts.add(record["ticket"])
            else:
                self._restart_hold = True
                self.broker._ticket = record["ticket"]
                self.broker._target = _target(record["target"])
                self.broker._open_attempted = True
            return {"state": "ready" if self._ready else "recovery_required", "proof_recorded": False}
        except BaseException:
            self._active = False
            self._ready = False
            # prepare never admitted an operation; remove only our unstarted
            # driver's binding when releasing its lifetime lease.
            self.driver.work_directory = None
            self._lease.__exit__(*sys.exc_info())
            self._lease = None
            raise
        finally:
            self._preparing = False

    def authorized(self):
        try:
            self._permission()
            return self._active and self._ready and not self._stopping and not self._faulted
        except Exception:
            return False

    def admit(self, request):
        if not self._active:
            return False
        return request["operation"] == "cleanup" or self.authorized()

    async def begin(self, ticket, target):
        if not self.authorized() or not self._record["clean"]:
            raise SupervisorError("probe_supervisor_not_ready")
        expected = self._record
        await self._restored()
        self._permission()
        if self._record is not expected or not self.authorized():
            raise SupervisorError("probe_custody_transition_changed")
        record = self._record | dict(clean=False, ticket=ticket, target=json.loads(json.dumps(asdict(target))))
        try:
            self.journal.save(record)  # Durable BEFORE entering the driver.
        except BaseException:
            self._faulted = True
            raise
        self._record = record

    async def cleaned(self, ticket, target):
        if not self._active:
            raise SupervisorError("probe_supervisor_not_active")
        # A denied admission which never invoked begin owns no persistent resource.
        if self._record["clean"] and ticket != self._record["ticket"]:
            return
        if ticket != self._record["ticket"] or _target(self._record["target"]) != target:
            raise SupervisorError("probe_custody_scope_changed")
        expected = self._record
        await self._restored()
        if not self._active or self._record is not expected:
            raise SupervisorError("probe_custody_transition_changed")
        record = self._record | {"clean": True}
        try:
            self.journal.save(record)  # Durable BEFORE a successful cleanup reply.
        except BaseException:
            self._faulted = True
            raise
        self._record, self._faulted = record, False

    async def recover(self):
        if (not self._active or self._stopping or not self._restart_hold
                or self.driver._target is not None or self.driver._session is not None
                or (self.broker._operation is not None and not self.broker._operation.done())):
            raise SupervisorError("probe_recovery_busy")
        self._permission(recovery=True)
        expected = self._record
        await self._restored()
        self._permission(recovery=True)
        if (not self._active or self._stopping or not self._restart_hold
                or self._record is not expected):
            raise SupervisorError("probe_custody_transition_changed")
        record = self._record | {"clean": True}
        try:
            self.journal.save(record)
        except BaseException:
            self._faulted = True
            raise
        self._record, self._ready, self._faulted = record, True, False
        self._restart_hold = False
        if record["ticket"] is not None:
            self.broker._receipts.add(record["ticket"])
        self.broker._ticket = self.broker._target = self.broker._session = None
        self.broker._admitted = False
        return {"state": "recovered", "proof_recorded": False}

    async def serve(self, listener, socket_path):
        if not self.authorized() or self._activation is not None:
            raise SupervisorError("probe_supervisor_not_ready")
        path = Path(socket_path)
        identity = _protected_socket_path(path)
        if (listener.family != socket.AF_UNIX or listener.type != socket.SOCK_STREAM
                or listener.getsockname() != str(path)
                or listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) != 1):
            raise SupervisorError("probe_inherited_socket_rejected")
        self._activation = asyncio.create_task(asyncio.start_unix_server(
            self.handle, sock=listener, limit=MAX_FRAME, start_serving=False))
        self._server = await asyncio.shield(self._activation)
        if not self.authorized() or _protected_socket_path(path) != identity:
            self._server.close()
            await self._server.wait_closed()
            raise SupervisorError("probe_supervisor_not_ready")
        await self._server.start_serving()
        return {"state": "serving", "proof_recorded": False}

    async def handle(self, reader, writer):
        if self._stopping or not self._active or self._connections:
            await _close(writer)
            return
        self._connections.add(writer)
        try:
            await serve_probe_connection(reader, writer, self.broker)
        finally:
            self._connections.discard(writer)

    async def _shutdown(self):
        self._stopping = True
        if self._preparing:
            return {"state": "cleanup_required", "proof_recorded": False}
        if self._activation is not None:
            self._server = await asyncio.shield(self._activation)
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()
        for writer in tuple(self._connections):
            writer.close()
        if self.broker._operation is not None:
            await asyncio.shield(self.broker._operation)
        if self.broker._ticket is not None:
            result = await self.broker.dispatch(self.broker.management_uid, {
                "version": 1, "operation": "cleanup", "ticket": self.broker._ticket})
            if result.get("complete") is not True:
                return {"state": "cleanup_required", "proof_recorded": False}
        await self._restored()
        if not self._record["clean"] or self._faulted:
            return {"state": "cleanup_required", "proof_recorded": False}
        self._ready = False
        self._lease.__exit__(None, None, None)
        self.driver.work_directory = None
        self._active = False
        self._lease = None
        return {"state": "stopped", "proof_recorded": False}

    async def shutdown(self, *, timeout=60.0):
        if not _finite(timeout) or not 0 < timeout <= 120:
            raise ValueError("A bounded supervisor shutdown budget is required")
        if not self._active:
            return {"state": "stopped", "proof_recorded": False}
        if self._closing is None or self._closing.done():
            self._closing = asyncio.create_task(self._shutdown())
        done, _ = await asyncio.wait({self._closing}, timeout=timeout)
        if not done:
            return {"state": "cleanup_required", "proof_recorded": False}
        try:
            return self._closing.result()
        except Exception:
            return {"state": "cleanup_required", "proof_recorded": False}
