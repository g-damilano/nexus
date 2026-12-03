"""Offline supervisor/bootstrap replay. Privilege, capabilities and IPC are fake."""
import asyncio
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import pytest_asyncio

from nexus.management import probe_custody as custody
from nexus.management import probe_supervisor as module
from nexus.management.namespace_probe import LinuxNamespaceProbe, NamespacePermit
from nexus.management.probe_broker import ProbeBroker, ProbeBrokerError
from tests.test_probe_broker import boundary  # noqa: F401
from tests.test_qualification_acquisition import setup  # noqa: F401
from tests.test_namespace_probe import transport  # noqa: F401


@pytest_asyncio.fixture
async def supervised(boundary, transport, monkeypatch, tmp_path):
    b = boundary
    directory = tmp_path / "helper"
    grants = [True, False]
    supervisors = []
    monkeypatch.setattr(module.sys, "platform", "linux")
    monkeypatch.setattr(module.os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(module.socket, "AF_UNIX", 1, raising=False)
    monkeypatch.setattr(module, "_linux_preflight", lambda: None)
    monkeypatch.setattr(module, "root_directory", lambda *args, **kwargs: None)
    monkeypatch.setattr(custody, "root_directory", lambda *args, **kwargs: None)
    monkeypatch.setattr(custody, "root_file", lambda *args, **kwargs: None)
    async def snapshot():
        return [[], [], [], [], [], []]
    def make():
        driver = LinuxNamespaceProbe("nexus-probe-test", b.state.profiles, transport.driver.destination,
                                     clock=lambda: 100.)
        monkeypatch.setattr(driver, "_namespace_identity", lambda: (10, 20))
        monkeypatch.setattr(driver, "_snapshot", snapshot)
        driver.authorization_provider = lambda target: NamespacePermit(target, (10, 20), 160., True)
        helper = ProbeBroker(
            b.state.accounts, b.state.profiles, driver, management_uid=1001,
            environment_revision="synthetic-environment",
            authorization_provider=lambda uid, target: b.permission[0], clock=lambda: 100.)
        supervisor = module.ProbeSupervisor(helper, directory, clock=lambda: 100.)
        supervisor.permission_provider = lambda current: module.SupervisorPermit(
            current, (10, 20), 1001, "synthetic-environment", 160., grants[0], grants[1])
        supervisors.append(supervisor)
        return supervisor
    supervisor = make()
    async def call(request):
        return await supervisor.broker.dispatch(1001, request)
    b.client.transport = SimpleNamespace(call=call)
    value = SimpleNamespace(boundary=b, supervisor=supervisor, make=make, grants=grants,
                            directory=directory, commands=transport.commands, supervisors=supervisors)
    try:
        yield value
    finally:
        # Test fixture only: settle fake handles and release own native file
        # locks even when a negative assertion deliberately holds the product.
        for item in supervisors:
            if item.driver._session is not None:
                await item.driver._session.close()
            if item._lease is not None:
                item._lease.__exit__(None, None, None)
                item._lease = None


def crash_lease(supervisor):
    """Model process death/OS lease release, not a clean product shutdown."""
    supervisor._lease.__exit__(None, None, None)
    supervisor._lease = None
    supervisor._active = False


@pytest.mark.parametrize("kind", ["none", "false", "truthy", "foreign", "uid", "environment", "inode",
                                  "expired", "nan", "future"])
@pytest.mark.asyncio
async def test_permission_preflight_denial_has_no_storage_or_socket_effect(supervised, kind):
    s = supervised.supervisor
    permit = s.permission_provider(s)
    changes = {
        "false": dict(authorized=False), "truthy": dict(authorized=1),
        "foreign": dict(supervisor=object()), "uid": dict(management_uid=1002),
        "environment": dict(environment_revision="foreign"), "inode": dict(namespace_identity=(10, 21)),
        "expired": dict(expires_at=100.), "nan": dict(expires_at=float("nan")),
        "future": dict(expires_at=401.),
    }
    s.permission_provider = lambda current: None if kind == "none" else replace(permit, **changes[kind])
    with pytest.raises(module.SupervisorError):
        await s.prepare()
    assert not supervised.directory.exists() and not supervised.commands


@pytest.mark.asyncio
async def test_preflight_missing_capability_does_not_create_state(supervised, monkeypatch):
    def fail():
        raise module.SupervisorError("probe_capability_preflight_failed")
    monkeypatch.setattr(module, "_linux_preflight", fail)
    with pytest.raises(module.SupervisorError):
        await supervised.supervisor.prepare()
    assert not supervised.directory.exists() and not supervised.commands


@pytest.mark.asyncio
async def test_prepare_durable_before_driver_and_cleanup_before_ack(supervised):
    s, b = supervised.supervisor, supervised.boundary
    assert (await s.prepare())["state"] == "ready"
    assert s.journal.load()["clean"] is True and not supervised.commands
    session = await b.client.open(b.target, ("unused", "unused"))
    record = s.journal.load()
    assert record["clean"] is False and record["ticket"] == b.client._ticket
    assert "synthetic-password" not in json.dumps(record)
    assert "credentials" not in record
    assert s.driver._session.work_dir.name.startswith(str(s.workspace))
    assert (await session.check("authentication")).passed is True
    assert (await session.close()).complete is True
    assert s.journal.load()["clean"] is True and not any(s.workspace.iterdir())
    assert (await s.shutdown())["state"] == "stopped"
    assert not s._active and s._lease is None


@pytest.mark.asyncio
async def test_supervised_bootstrap_to_canonical_acquisition_over_in_memory_unix(supervised, monkeypatch):
    from nexus.management import probe_socket as rpc
    from nexus.management.probe_broker import BrokerProbe
    from nexus.management.qualification import QualificationAcquirer
    from tests.test_probe_socket import Writer
    s, b = supervised.supervisor, supervised.boundary
    await s.prepare()
    handlers = []
    class PipeWriter(Writer):
        def __init__(self, uid, destination):
            super().__init__(uid)
            self.destination = destination
        def write(self, raw):
            self.destination.feed_data(raw)
        def close(self):
            super().close()
            self.destination.feed_eof()
    async def connect(*args, **kwargs):
        client_reader, helper_reader = asyncio.StreamReader(), asyncio.StreamReader()
        client_writer, helper_writer = PipeWriter(0, helper_reader), PipeWriter(1001, client_reader)
        handlers.append(asyncio.create_task(s.handle(helper_reader, helper_writer)))
        return client_reader, client_writer
    async def start(*args, **kwargs):
        return Server()
    monkeypatch.setattr(module, "_protected_socket_path", lambda path: (1, 2))
    monkeypatch.setattr(module.asyncio, "start_unix_server", start, raising=False)
    monkeypatch.setattr(rpc, "_socket_path", lambda path: (1, 2))
    monkeypatch.setattr(rpc.socket, "SO_PEERCRED", 17, raising=False)
    monkeypatch.setattr(rpc.asyncio, "open_unix_connection", connect, raising=False)
    await s.serve(listener(), "/run/nexus/probe.sock")
    client = BrokerProbe(rpc.UnixProbeTransport("/run/nexus/probe.sock"))
    worker = QualificationAcquirer(b.state.control, b.state.accounts, b.state.registry,
                                   probe=client, clock=lambda: 100.)
    result = await worker.acquire("a", b.state.control.store.snapshot()["revision"], 0)
    await asyncio.gather(*handlers)
    assert result["outcome"] == "qualified" and result["endpoint_count"] == 2
    assert len(handlers) == 12 and s.journal.load()["clean"] is True
    assert not worker.cleanup_pending and b.state.registry._proofs
    assert (await s.shutdown())["state"] == "stopped"


@pytest.mark.asyncio
async def test_current_live_session_cannot_be_bypassed_by_restart_recovery(supervised):
    s, b = supervised.supervisor, supervised.boundary
    await s.prepare()
    await b.client.open(b.target, ("unused", "unused"))
    supervised.grants[1] = True
    with pytest.raises(module.SupervisorError, match="probe_recovery_busy"):
        await s.recover()
    assert s.journal.load()["clean"] is False
    assert (await s.shutdown())["state"] == "stopped"


@pytest.mark.asyncio
async def test_permission_revocation_keeps_cleanup_available(supervised):
    s, b = supervised.supervisor, supervised.boundary
    await s.prepare()
    session = await b.client.open(b.target, ("unused", "unused"))
    supervised.grants[0] = False
    with pytest.raises(ProbeBrokerError):
        await session.check("authentication")
    assert (await session.close()).complete is True
    assert (await s.shutdown())["state"] == "stopped"


@pytest.mark.asyncio
async def test_dirty_restart_requires_explicit_recovery_and_preserves_old_ticket(supervised):
    s, b = supervised.supervisor, supervised.boundary
    await s.prepare()
    await b.client.open(b.target, ("unused", "unused"))
    ticket = b.client._ticket
    # Model externally verified cgroup/worker cleanup, without changing journal.
    assert (await s.driver._session.close()).complete is True
    crash_lease(s)
    restarted = supervised.make()
    assert (await restarted.prepare())["state"] == "recovery_required"
    assert restarted.authorized() is False
    with pytest.raises(module.SupervisorError):
        await restarted.recover()
    assert restarted.journal.load()["clean"] is False
    supervised.grants[1] = True
    assert await restarted.recover() == {"state": "recovered", "proof_recorded": False}
    async def call(request):
        return await restarted.broker.dispatch(1001, request)
    b.client.transport = SimpleNamespace(call=call)
    assert (await b.client.abort(b.target)).complete is True
    assert ticket in restarted.broker._receipts
    assert not b.state.registry._proofs
    assert (await restarted.shutdown())["state"] == "stopped"


@pytest.mark.parametrize("kind", ["workspace", "routes", "inode", "permission"])
@pytest.mark.asyncio
async def test_restart_recovery_does_not_assume_or_delete_unknown_resources(supervised, monkeypatch, kind):
    s, b = supervised.supervisor, supervised.boundary
    await s.prepare()
    await b.client.open(b.target, ("unused", "unused"))
    await s.driver._session.close()
    crash_lease(s)
    restarted = supervised.make()
    await restarted.prepare()
    supervised.grants[1] = True
    if kind == "workspace":
        (restarted.workspace / "unknown-private-state").write_text("synthetic")
    elif kind == "routes":
        monkeypatch.setattr(restarted.driver, "_snapshot",
                            lambda: asyncio.sleep(0, result=[[{"unknown": True}], [], [], [], [], []]))
    elif kind == "inode":
        monkeypatch.setattr(restarted.driver, "_namespace_identity", lambda: (10, 21))
    else:
        supervised.grants[0] = False
    with pytest.raises((module.SupervisorError, ValueError)):
        await restarted.recover()
    assert restarted.journal.load()["clean"] is False
    assert not b.state.registry._proofs
    if kind == "workspace":
        assert (restarted.workspace / "unknown-private-state").exists()


@pytest.mark.asyncio
async def test_cleanup_persistence_failure_cannot_acknowledge_clean(supervised, monkeypatch):
    s, b = supervised.supervisor, supervised.boundary
    await s.prepare()
    session = await b.client.open(b.target, ("unused", "unused"))
    original = s.journal.save
    def fail(record):
        if record["clean"]:
            raise OSError("synthetic persistence failure")
        original(record)
    monkeypatch.setattr(s.journal, "save", fail)
    assert (await session.close()).complete is False
    assert s.broker._ticket is not None and s.journal.load()["clean"] is False
    monkeypatch.setattr(s.journal, "save", original)
    assert (await session.close()).complete is True
    assert s.journal.load()["clean"] is True


@pytest.mark.asyncio
async def test_dirty_write_failure_prevents_worker_spawn_and_holds_supervisor(supervised, monkeypatch):
    s, b = supervised.supervisor, supervised.boundary
    await s.prepare()
    def fail(record):
        raise OSError("synthetic")
    monkeypatch.setattr(s.journal, "save", fail)
    with pytest.raises(ProbeBrokerError):
        await b.client.open(b.target, ("unused", "unused"))
    assert not supervised.commands and not s.authorized()
    assert (await s.shutdown())["state"] == "cleanup_required"
    assert s._lease is not None


@pytest.mark.asyncio
async def test_single_helper_lease_is_not_silently_shared(supervised):
    await supervised.supervisor.prepare()
    second = supervised.make()
    with pytest.raises(ValueError):
        await second.prepare()


class Server:
    def __init__(self):
        self.started = self.closed = False
    async def start_serving(self):
        self.started = True
    def close(self):
        self.closed = True
    async def wait_closed(self):
        pass


def listener(path="/run/nexus/probe.sock"):
    return SimpleNamespace(family=1, type=1, getsockname=lambda: str(Path(path)), getsockopt=lambda *args: 1)


@pytest.mark.asyncio
async def test_inherited_socket_adoption_and_shutdown_never_bind_a_new_path(supervised, monkeypatch):
    s = supervised.supervisor
    await s.prepare()
    calls, server = [], Server()
    async def start(handler, **kwargs):
        calls.append(kwargs)
        return server
    monkeypatch.setattr(module, "_protected_socket_path", lambda path: (1, 2))
    monkeypatch.setattr(module.asyncio, "start_unix_server", start, raising=False)
    sock = listener()
    assert (await s.serve(sock, "/run/nexus/probe.sock"))["state"] == "serving"
    assert calls == [dict(sock=sock, limit=16384, start_serving=False)]
    assert server.started and not supervised.commands
    assert (await s.shutdown())["state"] == "stopped" and server.closed


@pytest.mark.asyncio
async def test_cancelled_socket_adoption_retains_late_server_for_shutdown(supervised, monkeypatch):
    s = supervised.supervisor
    await s.prepare()
    entered, release = asyncio.Event(), asyncio.Event()
    server = Server()
    async def start(*args, **kwargs):
        entered.set()
        await release.wait()
        return server
    monkeypatch.setattr(module, "_protected_socket_path", lambda path: (1, 2))
    monkeypatch.setattr(module.asyncio, "start_unix_server", start, raising=False)
    task = asyncio.create_task(s.serve(listener(), "/run/nexus/probe.sock"))
    await asyncio.wait_for(entered.wait(), 1.)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert (await s.shutdown(timeout=.01))["state"] == "cleanup_required"
    assert s._lease is not None
    release.set()
    await s._closing
    assert server.closed and not server.started and s._lease is None


@pytest.mark.parametrize("status", ["", "CapEff: z\n", "CapEff: 0\n",
                                    "CapEff: 202000\n", "CapEff: 203000\nCapEff: 203000\n"])
def test_capability_preflight_rejects_missing_bits_or_ambiguous_input(status):
    with pytest.raises(module.SupervisorError):
        module._capabilities(status)


def test_capability_preflight_accepts_required_bits_not_permission_by_itself():
    module._capabilities("Name: synthetic\nCapEff: 0000000000203000\n")
