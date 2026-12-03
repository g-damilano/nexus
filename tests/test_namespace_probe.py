"""Synthetic transport/worker tests. No namespace, subprocess, or network use."""
import asyncio
from dataclasses import replace
import ipaddress
import json
from pathlib import Path
import struct
from types import SimpleNamespace

import pytest

from nexus.management import namespace_probe as probe
from nexus.management import namespace_worker as worker
from nexus.management.qualification import ProbeTarget, QualificationAcquirer, QualificationError
from nexus.management.service_control import ServiceIntent

# Reuse the canonical accounts/control fixture, not a parallel control plane.
from tests.test_qualification_acquisition import setup  # noqa: F401


class Process:
    def __init__(self):
        self.returncode = None
        self.pid = 12345
        self.stdin = self
        self.stdout = self
        self.requests = []
        self.transform = lambda reply: reply
        self.killed = False

    def write(self, raw):
        self.requests.append(json.loads(raw))

    async def drain(self):
        pass

    async def readline(self):
        request = self.requests[-1]
        reply = {"nonce": request["nonce"]}
        if request.get("close") is True:
            self.returncode = 0
            reply["state"] = "closed"
        elif "check" in request:
            reply.update(check=request["check"], passed=True)
        else:
            reply["state"] = "ready"
        return json.dumps(self.transform(reply)).encode() + b"\n"

    async def wait(self):
        return self.returncode


@pytest.fixture
def transport(tmp_path, monkeypatch):
    intent = ServiceIntent("a", "config", 1, 18080, ("north:a",), "north")
    target = ProbeTarget(intent, "north:a", "fingerprint", "account", "environment", 100.)
    destination = probe.ProbeDestination("192.0.2.53", "probe.invalid", "192.0.2.80")
    driver = probe.LinuxNamespaceProbe("nexus-probe-test", tmp_path, destination, clock=lambda: 100.)
    permit = [probe.NamespacePermit(target, (10, 20), 160., True)]
    driver.authorization_provider = lambda t: permit[0]
    monkeypatch.setattr(driver, "_namespace_identity", lambda: (10, 20))
    state = [[], []]
    async def snapshot():
        return state
    monkeypatch.setattr(driver, "_snapshot", snapshot)
    async def prepare(session):
        session.baseline = await session.driver._snapshot()
    monkeypatch.setattr(probe._NamespaceSession, "prepare", prepare)
    process = Process()
    commands = []
    async def spawn(*args, **kwargs):
        commands.append((args, kwargs))
        process.returncode = None
        return process
    monkeypatch.setattr(probe.asyncio, "create_subprocess_exec", spawn)
    return SimpleNamespace(driver=driver, target=target, permit=permit, process=process,
                           commands=commands, snapshot=state, spawn=spawn)


@pytest.mark.parametrize("namespace", ["default", "nexus-probe-../x", "nexus-probe-;id",
                                        "nexus-probe-", "nexus-probe-ABC", 1])
def test_only_dedicated_namespace_names(namespace, tmp_path):
    with pytest.raises(ValueError):
        probe.LinuxNamespaceProbe(namespace, tmp_path,
                                  probe.ProbeDestination("192.0.2.53", "x.invalid", "192.0.2.80"))


@pytest.mark.parametrize("changes", [
    {"dns_server": "127.0.0.1"}, {"address": "0.0.0.0"}, {"address": "::1"},
    {"dns_server": "example.org"}, {"address": "224.0.0.1"}, {"hostname": "x\r\nHost: y"},
    {"hostname": "-bad.invalid"}, {"hostname": "a" * 64 + ".invalid"},
    {"path": "//x\r\nAuthorization: y"}, {"port": True}, {"port": 65536},
])
def test_destinations_reject_ambient_resolution_and_injection(changes):
    values = dict(dns_server="192.0.2.53", hostname="probe.invalid", address="192.0.2.80")
    with pytest.raises(ValueError):
        probe.ProbeDestination(**(values | changes))


@pytest.mark.parametrize("kind", ["none", "false", "truthy", "foreign", "inode", "expired",
                                  "future", "nan", "dict", "raising"])
@pytest.mark.asyncio
async def test_denied_permission_never_spawns(transport, kind):
    s = transport
    p = s.permit[0]
    s.permit[0] = {
        "none": None, "false": replace(p, authorized=False), "truthy": replace(p, authorized=1),
        "foreign": replace(p, target=replace(s.target)),
        "inode": replace(p, namespace_identity=(10, 21)),
        "expired": replace(p, expires_at=100.), "future": replace(p, expires_at=401.),
        "nan": replace(p, expires_at=float("nan")), "dict": vars(p), "raising": None,
    }[kind]
    if kind == "raising":
        s.driver.authorization_provider = lambda t: 1 / 0
    with pytest.raises(probe.NamespaceProbeError) as exc:
        await s.driver.open(s.target, ("synthetic-user", "SYNTHETIC-SECRET"))
    assert "SECRET" not in str(exc.value)
    assert not s.commands
    assert (await s.driver.abort(s.target)).complete is True


@pytest.mark.parametrize("credentials", [("a\nx", "p"), ("a", "p\0"), ("a", ""),
                                          ["a", "p"], ("a",), ("a", "b" * 4097)])
@pytest.mark.asyncio
async def test_credentials_are_not_argument_or_newline_injection(transport, credentials):
    s = transport
    with pytest.raises(probe.NamespaceProbeError):
        await s.driver.open(s.target, credentials)
    assert not s.commands
    assert (await s.driver.abort(s.target)).complete is True


@pytest.mark.asyncio
async def test_real_transport_order_secret_stdin_and_verified_cleanup(transport):
    s = transport
    session = await s.driver.open(s.target, ("synthetic-user", "SYNTHETIC-SECRET"))
    args, kwargs = s.commands[0]
    assert args[:4] == ("/usr/sbin/ip", "netns", "exec", "nexus-probe-test")
    assert args[5:] == ("-I", "-m", "nexus.management.namespace_worker")
    assert "SYNTHETIC-SECRET" not in repr((args, kwargs))
    assert kwargs["start_new_session"] is True
    assert set(kwargs["env"]) == {"PATH", "LANG", "TMPDIR"}
    temporary = Path(kwargs["env"]["TMPDIR"])
    (temporary / "synthetic-auth.txt").write_text("synthetic")
    for name in ("authentication", "tunnel", "dns", "traffic"):
        observation = await session.check(name)
        assert observation.target is s.target and observation.check == name
        assert observation.passed is True and observation.route_bound is True
    with pytest.raises(probe.NamespaceProbeError):
        await session.check("traffic")
    assert (await session.close()).complete is True
    assert not temporary.exists()
    assert s.driver._target is s.driver._session is None
    assert (await session.close()).complete is True


@pytest.mark.parametrize("reply", [
    {"passed": 1}, {"passed": "yes"}, {"passed": False}, {"nonce": "foreign"},
    {"check": "traffic"}, {"extra": "authority"}, {"state": "failed"},
])
@pytest.mark.asyncio
async def test_worker_claims_must_be_exact(transport, reply):
    s = transport
    session = await s.driver.open(s.target, ("u", "p"))
    s.process.transform = lambda value: value | reply
    with pytest.raises(probe.NamespaceProbeError):
        await session.check("authentication")
    assert session.sequence == 0
    s.process.transform = lambda value: value
    assert (await session.close()).complete is True


@pytest.mark.asyncio
async def test_revocation_blocks_checks_but_never_cleanup(transport):
    s = transport
    session = await s.driver.open(s.target, ("u", "p"))
    s.permit[0] = replace(s.permit[0], authorized=False)
    with pytest.raises(probe.NamespaceProbeError):
        await session.check("authentication")
    assert len(s.process.requests) == 1
    assert (await session.close()).complete is True


@pytest.mark.asyncio
async def test_replaced_namespace_and_unknown_routes_cannot_release_custody(transport, monkeypatch):
    s = transport
    session = await s.driver.open(s.target, ("u", "p"))
    monkeypatch.setattr(s.driver, "_namespace_identity", lambda: (10, 21))
    assert (await session.close()).complete is False
    assert s.driver._target is s.target
    monkeypatch.setattr(s.driver, "_namespace_identity", lambda: (10, 20))
    async def changed():
        return [["unknown"], []]
    monkeypatch.setattr(s.driver, "_snapshot", changed)
    assert (await session.close()).complete is False
    monkeypatch.setattr(s.driver, "_snapshot", lambda: asyncio.sleep(0, result=s.snapshot))
    assert (await session.close()).complete is True


@pytest.mark.asyncio
async def test_cancelled_spawn_retains_late_process_until_cleanup(transport, monkeypatch):
    s = transport
    entered, release = asyncio.Event(), asyncio.Event()
    async def delayed(*args, **kwargs):
        entered.set()
        await release.wait()
        return await s.spawn(*args, **kwargs)
    monkeypatch.setattr(probe.asyncio, "create_subprocess_exec", delayed)
    task = asyncio.create_task(s.driver.open(s.target, ("u", "p")))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert (await s.driver.abort(s.target)).complete is False
    release.set()
    await s.driver._session.spawn
    assert (await s.driver.abort(s.target)).complete is True
    assert s.process.returncode == 0


@pytest.mark.asyncio
async def test_driver_integrates_with_canonical_acquisition(setup, transport):
    s = setup
    driver = transport.driver
    driver.profiles_path = s.profiles
    driver.authorization_provider = lambda target: probe.NamespacePermit(target, (10, 20), 160., True)
    acquisition = QualificationAcquirer(s.control, s.accounts, s.registry,
                                       probe=driver, clock=lambda: 100.)
    result = await acquisition.acquire("a", s.control.store.snapshot()["revision"], 0)
    assert result["outcome"] == "qualified" and result["endpoint_count"] == 2
    assert len(transport.commands) == 2
    assert acquisition.cleanup_pending is False
    assert s.registry.lookup(s.control._intent(s.control.store.snapshot(), "a")) is not None


@pytest.mark.asyncio
async def test_denied_concrete_driver_cannot_mint_proof(setup, transport):
    s = setup
    driver = transport.driver
    driver.authorization_provider = None
    acquisition = QualificationAcquirer(s.control, s.accounts, s.registry,
                                       probe=driver, clock=lambda: 100.)
    with pytest.raises(QualificationError):
        await acquisition.acquire("a", s.control.store.snapshot()["revision"], 0)
    assert not transport.commands
    assert s.registry.lookup(s.control._intent(s.control.store.snapshot(), "a")) is None
    await acquisition.retry_cleanup()
    assert acquisition.cleanup_pending is False


@pytest.mark.parametrize("child,parent,expected,passed", [
    ((1, 2), (1, 1), (1, 2), True), ((1, 2), (1, 2), (1, 2), False),
    ((1, 2), (1, 1), (1, 3), False),
])
def test_worker_kernel_namespace_guard(monkeypatch, child, parent, expected, passed):
    monkeypatch.setattr(worker.sys, "platform", "linux")
    monkeypatch.setattr(worker, "_identity", lambda path: child if "/self/" in path else parent)
    assert worker._isolated(expected) is passed


@pytest.mark.parametrize("kind", ["host", "writable", "owner", "symlink", "nonregular", "nonroot"])
def test_driver_rejects_host_and_untrusted_namespace_handle(transport, monkeypatch, kind):
    import stat
    info = SimpleNamespace(st_dev=10, st_ino=20, st_uid=1 if kind == "owner" else 0,
                           st_mode=(stat.S_IFDIR if kind == "nonregular" else stat.S_IFREG)
                           | (0o622 if kind == "writable" else 0o600))
    class NamespacePath:
        def __truediv__(self, other):
            return self
        def lstat(self):
            return info
        def is_symlink(self):
            return kind == "symlink"
    with monkeypatch.context() as patch:
        patch.setattr(probe, "Path", lambda path: NamespacePath())
        patch.setattr(probe.sys, "platform", "linux")
        patch.setattr(probe.os, "geteuid", lambda: 1 if kind == "nonroot" else 0, raising=False)
        patch.setattr(probe.os, "stat", lambda *args, **kwargs:
                      SimpleNamespace(st_dev=10, st_ino=20 if kind == "host" else 1))
        with pytest.raises(probe.NamespaceProbeError):
            probe.LinuxNamespaceProbe._namespace_identity(transport.driver)


@pytest.mark.parametrize("rows", [[{"dev": "eth0"}], [], [{"dev": "tun7"}, {"dev": "eth0"}],
                                 [{"dev": "tun7", "type": "blackhole"}]])
def test_no_default_route_fallback(monkeypatch, rows):
    monkeypatch.setattr(worker, "_json_ip", lambda *args: rows)
    with pytest.raises(ValueError, match="probe_route_unbound"):
        worker._route("tun7", "192.0.2.80")


def test_device_binding_failure_closes_socket_without_connect_or_retry(monkeypatch):
    calls = []
    class Socket:
        def settimeout(self, value):
            calls.append("timeout")
        def setsockopt(self, *args):
            calls.append("bind")
            raise PermissionError("synthetic")
        def connect(self, *args):
            calls.append("connect")
        def close(self):
            calls.append("close")
    monkeypatch.setattr(worker, "_route", lambda *args: None)
    monkeypatch.setattr(worker.socket, "SO_BINDTODEVICE", 25, raising=False)
    monkeypatch.setattr(worker.socket, "socket", lambda *args: Socket())
    with pytest.raises(PermissionError):
        worker._bound_socket("tun7", "192.0.2.80", 443)
    assert calls == ["timeout", "bind", "close"]


def dns_packet(*, owner=b"\xc0\x0c", address="192.0.2.80", tx=7, flags=0x8180):
    name = b"\x05probe\x07invalid\0"
    question = name + b"\0\1\0\1"
    answer = owner + struct.pack("!HHIH", 1, 1, 60, 4) + ipaddress.IPv4Address(address).packed
    return struct.pack("!6H", tx, flags, 1, 1, 0, 0) + question + answer


@pytest.mark.parametrize("changes", [
    {"tx": 8}, {"address": "192.0.2.81"}, {"flags": 0x8183}, {"flags": 0x8380},
    {"owner": b"\x05other\x07invalid\0"}, {"flags": 0x0100},
])
def test_dns_requires_exact_transaction_question_owner_address(changes):
    assert not worker._dns_answer(dns_packet(**changes), 7, "probe.invalid", "192.0.2.80")


def test_dns_positive_wire_and_pointer_loop_counterexample():
    assert worker._dns_answer(dns_packet(), 7, "probe.invalid", "192.0.2.80")
    with pytest.raises(ValueError):
        worker._dns_name(b"\xc0\0", 0)


@pytest.mark.asyncio
async def test_revoke_during_check_discards_late_success(transport):
    s = transport
    session = await s.driver.open(s.target, ("u", "p"))
    def revoke(reply):
        s.permit[0] = replace(s.permit[0], authorized=False)
        return reply
    s.process.transform = revoke
    with pytest.raises(probe.NamespaceProbeError):
        await session.check("authentication")
    assert session.sequence == 0
    s.process.transform = lambda value: value
    assert (await session.close()).complete is True


@pytest.mark.asyncio
async def test_snapshot_covers_ipv4_ipv6_policy_addresses_and_namespace_occupants(transport, monkeypatch):
    s = transport
    seen = []
    async def command(*args):
        seen.append(args)
        return b"" if args[:2] == ("netns", "pids") else b"[]"
    monkeypatch.setattr(s.driver, "_command", command)
    # Call the real implementation, not the transport fixture's synthetic stub.
    result = await probe.LinuxNamespaceProbe._snapshot(s.driver)
    assert len(result) == 6
    for family in ("-4", "-6"):
        assert any(family in row and "route" in row and "all" in row for row in seen)
        assert any(family in row and "rule" in row for row in seen)
    assert any("address" in row for row in seen)
    async def occupied(*args):
        return b"123\n"
    monkeypatch.setattr(s.driver, "_command", occupied)
    with pytest.raises(probe.NamespaceProbeError, match="namespace_not_empty"):
        await probe.LinuxNamespaceProbe._snapshot(s.driver)


@pytest.mark.parametrize("kind", ["dead", "pending", "cancelled", "failed", "loopback", "missing"])
def test_canonical_process_readiness_not_just_log_text(monkeypatch, kind):
    class Ready:
        def done(self):
            return kind != "pending"
        def cancelled(self):
            return kind == "cancelled"
        def exception(self):
            return RuntimeError() if kind == "failed" else None
    connection = SimpleNamespace(process=SimpleNamespace(returncode=1 if kind == "dead" else None),
                                 ready=Ready(), interface_name="lo" if kind == "loopback" else "tun7")
    monkeypatch.setattr(worker, "_json_ip", lambda *args: [])
    with pytest.raises(ValueError):
        worker._interface(connection)


@pytest.mark.asyncio
async def test_worker_reuses_engine_and_checks_before_each_typed_reply(setup, monkeypatch):
    from nexus.executors import connection_executor
    from nexus.utilities.profile_inventory import ProfileInventory
    from nexus.utilities.vpn_registry import VPNRegistry
    calls, replies = [], []
    registry = VPNRegistry(regions_dir=setup.profiles, dry_run=True)
    record = ProfileInventory(registry, allow_managed_auth=True).snapshot()[0]
    request = dict(namespace_identity=[10, 20], expires_at=160., profiles_path=str(setup.profiles),
                   endpoint_id=record.endpoint_id, profile_fingerprint=record.evidence_sha256,
                   credentials=["synthetic-user", "synthetic-password"], nonce="synthetic",
                   destination=dict(dns_server="192.0.2.53", hostname="probe.invalid",
                                    address="192.0.2.80"))
    class Executor:
        def __init__(self, **kwargs):
            assert kwargs["dry_run"] is False and kwargs["ignore_redirect_gateway"] is False
            assert kwargs["credentials_store"].get_credentials(record.endpoint_id) == (
                "synthetic-user", "synthetic-password")
            self._connections = {record.endpoint_id: object()}
        async def connect(self, endpoint):
            calls.append(("connect", endpoint.endpoint_id))
        async def shutdown(self):
            calls.append(("shutdown",))
    monkeypatch.setattr(connection_executor, "ConnectionExecutor", Executor)
    monkeypatch.setattr(worker, "_isolated", lambda expected: expected == [10, 20])
    monkeypatch.setattr(worker.time, "time", lambda: 100.)
    commands = iter([{"nonce": "synthetic", "check": name}
                     for name in ("authentication", "tunnel", "dns", "traffic")]
                    + [{"nonce": "synthetic", "close": True}])
    monkeypatch.setattr(worker, "_read", lambda: next(commands))
    monkeypatch.setattr(worker, "_interface", lambda conn: calls.append(("interface",)) or "tun7")
    monkeypatch.setattr(worker, "_dns", lambda name, dest: calls.append(("dns", name)))
    monkeypatch.setattr(worker, "_traffic", lambda name, dest: calls.append(("traffic", name)))
    await worker._run(request, replies.append)
    assert [r.get("check") for r in replies if "check" in r] == [
        "authentication", "tunnel", "dns", "traffic"]
    assert calls.count(("interface",)) == 4
    assert calls[-1] == ("shutdown",)
    assert replies[-1] == {"nonce": "synthetic", "state": "closed"}
    assert "synthetic-password" not in repr(replies)
