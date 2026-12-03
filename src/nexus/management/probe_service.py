"""Root service entry point for an explicitly authorized, socket-activated helper.

No service installation, permission grant, default enablement or network test.
The fixed root-owned policy is independent of RPC and expires within 300s.
"""
from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import re
import signal
import socket
import stat
import sys
import time

POLICY_PATH = Path("/etc/nexus/probe-policy.json")
SOCKET_PATH = "/run/nexus-probe/probe.sock"
MANAGEMENT_STATE = Path("/var/lib/nexus-management")
CUSTODY_STATE = Path("/var/lib/nexus-probe")


class ServiceError(ValueError):
    pass


def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def _hash(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def _json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ServiceError("probe_policy_rejected")
            result[key] = value
        return result
    def constant(value):
        raise ServiceError("probe_policy_rejected")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


@dataclass(frozen=True)
class ServicePolicy:
    namespace: str
    identity: tuple[int, int]
    management_uid: int
    environment_revision: str
    destination: object
    issued_at: float
    expires_at: float
    recovery: bool
    configuration_revision: str
    account_revision: str
    service_id: str
    fingerprints: tuple[tuple[str, str], ...]

    @property
    def binding(self):
        return (self.namespace, self.identity, self.management_uid,
                self.environment_revision, self.destination)

    def allows(self, target):
        return (target.intent.configuration_revision == self.configuration_revision
                and target.account_revision == self.account_revision
                and target.environment_revision == self.environment_revision
                and target.intent.service_id == self.service_id
                and set(target.intent.endpoint_ids) == {e for e, _ in self.fingerprints}
                and (target.endpoint_id, target.profile_fingerprint) in self.fingerprints)


def parse_policy(value, now):
    from .namespace_probe import ProbeDestination
    if type(value) is not dict or type(value.get("version")) is not int or value["version"] != 1:
        raise ServiceError("probe_policy_rejected")
    if value == {"version": 1, "enabled": False} and value["enabled"] is False:
        return None
    keys = {"version", "enabled", "namespace", "namespace_identity", "management_uid",
            "environment_revision", "destination", "issued_at", "expires_at", "recovery",
            "configuration_revision", "account_revision", "service_id", "fingerprints"}
    if (set(value) != keys or value["enabled"] is not True
            or not isinstance(value["namespace"], str)
            or not re.fullmatch("nexus-probe-[a-z0-9-]{1,32}", value["namespace"])
            or type(value["namespace_identity"]) is not list or len(value["namespace_identity"]) != 2
            or any(type(n) is not int or n <= 0 for n in value["namespace_identity"])
            or type(value["management_uid"]) is not int or value["management_uid"] <= 0
            or not all(isinstance(value[k], str) and 0 < len(value[k]) <= 1024
                       and value[k].isprintable() for k in ("environment_revision", "service_id"))
            or not all(_finite(v) for v in (now, value["issued_at"], value["expires_at"]))
            or not value["issued_at"] <= now < value["expires_at"] <= value["issued_at"] + 300
            or type(value["recovery"]) is not bool
            or not _hash(value["configuration_revision"]) or not _hash(value["account_revision"])
            or type(value["fingerprints"]) is not dict or not 0 < len(value["fingerprints"]) <= 128
            or not all(isinstance(e, str) and 0 < len(e) <= 1024 and e.isprintable()
                       and ":" in e and _hash(h) for e, h in value["fingerprints"].items())
            or type(value["destination"]) is not dict):
        raise ServiceError("probe_policy_rejected")
    return ServicePolicy(
        value["namespace"], tuple(value["namespace_identity"]), value["management_uid"],
        value["environment_revision"], ProbeDestination(**value["destination"]),
        value["issued_at"], value["expires_at"], value["recovery"],
        value["configuration_revision"], value["account_revision"], value["service_id"],
        tuple(sorted(value["fingerprints"].items())))


class PolicyFile:
    def __init__(self, path=POLICY_PATH, *, clock=time.time):
        self.path, self.clock = Path(path), clock

    def current(self):
        from .bootstrap import _unlinked
        from .probe_custody import root_directory, root_file
        root_directory(self.path.parent)
        _unlinked(self.path)
        info = self.path.lstat()
        root_file(info, 16384)
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(self.path, flags), "rb") as stream:
            if not os.path.samestat(info, os.fstat(stream.fileno())):
                raise ServiceError("probe_policy_rejected")
            raw = stream.read(16385)
        if len(raw) > 16384:
            raise ServiceError("probe_policy_rejected")
        return parse_policy(_json(raw), self.clock())


def _management_uid():
    import pwd
    return pwd.getpwnam("nexus-management").pw_uid


def build_supervisor(source):
    from .accounts import AccountStore
    from .configuration import ConfigurationStore
    from .namespace_probe import LinuxNamespaceProbe, NamespacePermit
    from .probe_broker import ProbeBroker
    from .probe_supervisor import ProbeSupervisor, SupervisorPermit
    initial = source.current()
    if initial is None or initial.management_uid != _management_uid():
        raise ServiceError("probe_service_not_authorized")
    def current():
        policy = source.current()
        if policy is None or policy.binding != initial.binding:
            raise ServiceError("probe_service_binding_changed")
        return policy
    driver = LinuxNamespaceProbe(
        initial.namespace, MANAGEMENT_STATE / "profiles", initial.destination, clock=source.clock)
    def namespace_permission(target):
        policy = current()
        return NamespacePermit(target, policy.identity, policy.expires_at, policy.allows(target))
    driver.authorization_provider = namespace_permission
    accounts = AccountStore(ConfigurationStore(MANAGEMENT_STATE / "configuration.json"),
                            MANAGEMENT_STATE / "credential.key")
    def authorize(uid, target):
        policy = current()
        return type(uid) is int and uid == policy.management_uid and policy.allows(target)
    helper = ProbeBroker(accounts, MANAGEMENT_STATE / "profiles", driver,
                         management_uid=initial.management_uid,
                         environment_revision=initial.environment_revision,
                         authorization_provider=authorize,
                         clock=source.clock)
    owner = ProbeSupervisor(helper, CUSTODY_STATE, clock=source.clock)
    def permission(supervisor):
        policy = current()
        return SupervisorPermit(supervisor, policy.identity, policy.management_uid,
                                policy.environment_revision, policy.expires_at, True, policy.recovery)
    owner.permission_provider = permission
    return owner


def activation_socket(environ=None):
    from .probe_socket import _protected_socket_path
    environ = os.environ if environ is None else environ
    if (environ.get("LISTEN_PID") != str(os.getpid()) or environ.get("LISTEN_FDS") != "1"
            or environ.get("LISTEN_FDNAMES") != "nexus-probe"):
        raise ServiceError("probe_socket_activation_rejected")
    # Duplicate ownership; never reinterpret stdin or a request-supplied FD.
    descriptor = os.dup(3)
    result = None
    try:
        os.set_inheritable(descriptor, False)
        result = socket.socket(fileno=descriptor)
        _protected_socket_path(Path(SOCKET_PATH))
        if (result.family != socket.AF_UNIX or result.type != socket.SOCK_STREAM
                or result.getsockname() != SOCKET_PATH
                or result.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) != 1):
            raise ServiceError("probe_socket_activation_rejected")
        os.set_inheritable(3, False)  # Only after validating the borrowed descriptor.
    except BaseException:
        if result is None:
            os.close(descriptor)
        else:
            result.close()
        raise
    for key in ("LISTEN_PID", "LISTEN_FDS", "LISTEN_FDNAMES"):
        environ.pop(key, None)
    return result


async def run_service(source, *, recover_only=False, stop=None):
    if sys.platform != "linux" or os.geteuid() != 0 or source.current() is None:
        raise ServiceError("probe_service_not_authorized")
    listener = None
    owner = None
    shutdown_attempted = False
    signals = []
    loop = None
    try:
        if stop is None:
            stop = asyncio.Event()
            loop = asyncio.get_running_loop()
            for event in (signal.SIGTERM, signal.SIGINT):
                loop.add_signal_handler(event, stop.set)
                signals.append(event)
        if not recover_only:
            listener = activation_socket()
        owner = build_supervisor(source)
        state = await owner.prepare()
        if recover_only:
            if state["state"] != "recovery_required":
                raise ServiceError("probe_recovery_not_required")
            await owner.recover()  # Separate explicit CLI mode AND recovery permission.
        else:
            if state["state"] != "ready":
                raise ServiceError("probe_recovery_required")
            if not stop.is_set():
                await owner.serve(listener, SOCKET_PATH)
                await stop.wait()
        shutdown_attempted = True
        result = await owner.shutdown(timeout=120.)
        return 0 if result["state"] == "stopped" else 75
    finally:
        try:
            if owner is not None and owner._active and not shutdown_attempted:
                shutdown_attempted = True
                await owner.shutdown(timeout=120.)
        finally:
            if listener is not None:
                listener.close()
            if loop is not None:
                for event in signals:
                    loop.remove_signal_handler(event)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Opt-in Nexus probe helper; separately qualified Linux only.")
    parser.add_argument("--recover-only", action="store_true", help="Verify restart cleanup; never serve or probe")
    args = parser.parse_args(argv)
    try:
        return asyncio.run(run_service(PolicyFile(), recover_only=args.recover_only))
    except (Exception, KeyboardInterrupt):
        print("Probe helper is disabled, unavailable, or requires authorized recovery.", file=sys.stderr)
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
