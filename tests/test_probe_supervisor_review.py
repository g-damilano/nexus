"""Independent round15 counterexamples; offline, mocked privilege/transport only."""
import asyncio
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from nexus.management import probe_custody as custody
from nexus.management import probe_supervisor as supervisor
from tests.test_probe_broker import boundary, setup  # noqa: F401
from tests.test_namespace_probe import transport  # noqa: F401


@pytest.fixture
def reviewed(boundary, transport, monkeypatch, tmp_path):
    b, t = boundary, transport
    b.helper.driver = t.driver
    baseline = [[] for _ in range(6)]
    async def snapshot():
        return baseline
    monkeypatch.setattr(t.driver, "_snapshot", snapshot)
    monkeypatch.setattr(supervisor.sys, "platform", "linux")
    monkeypatch.setattr(supervisor.os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(supervisor, "_linux_preflight", lambda: None)
    monkeypatch.setattr(supervisor, "root_directory", lambda *a, **k: None)
    monkeypatch.setattr(custody, "root_directory", lambda *a, **k: None)
    monkeypatch.setattr(custody, "root_file", lambda *a, **k: None)
    leases = []
    @contextmanager
    def lease(path):
        path.mkdir(mode=0o700, exist_ok=True)
        leases.append(True)
        try:
            yield
        finally:
            leases.pop()
    monkeypatch.setattr(supervisor, "instance_lock", lease)
    owner = supervisor.ProbeSupervisor(b.helper, tmp_path / "custody", clock=lambda: 100.)
    owner.permission_provider = lambda s: supervisor.SupervisorPermit(
        s, (10, 20), 1001, "synthetic-environment", 160., True, True)
    return SimpleNamespace(owner=owner, broker=b.helper, driver=t.driver,
                           baseline=baseline, leases=leases, target=b.target)


@pytest.mark.asyncio
async def test_shutdown_while_prepare_pending_never_reports_ready(reviewed, monkeypatch):
    s = reviewed
    entered, release = asyncio.Event(), asyncio.Event()
    original = s.driver._snapshot
    async def pending():
        entered.set()
        await release.wait()
        return await original()
    monkeypatch.setattr(s.driver, "_snapshot", pending)
    preparing = asyncio.create_task(s.owner.prepare())
    await entered.wait()
    stopped = await s.owner.shutdown()
    release.set()
    try:
        result = await preparing
    except supervisor.SupervisorError:
        result = {"state": "rejected"}
    assert not (stopped["state"] == "cleanup_required" and result["state"] == "ready"), (
        "prepare reported ready after concurrent shutdown had begun")


@pytest.mark.asyncio
async def test_cleanup_namespace_rebound_during_snapshot_never_acknowledged(reviewed, monkeypatch):
    s = reviewed
    await s.owner.prepare()
    ticket = "a" * 48
    await s.owner.begin(ticket, s.target)
    async def rebound():
        monkeypatch.setattr(s.driver, "_namespace_identity", lambda: (10, 21))
        return s.baseline
    monkeypatch.setattr(s.driver, "_snapshot", rebound)
    try:
        await s.owner.cleaned(ticket, s.target)
    except supervisor.SupervisorError:
        pass
    assert s.owner.journal.load()["clean"] is False, (
        "cleanup journal acknowledged a namespace binding invalidated during snapshot")


@pytest.mark.asyncio
async def test_failed_clean_journal_write_revokes_admission(reviewed, monkeypatch):
    s = reviewed
    await s.owner.prepare()
    ticket = "a" * 48
    await s.owner.begin(ticket, s.target)
    def failed(value):
        raise OSError("synthetic durable write failure")
    monkeypatch.setattr(s.owner.journal, "save", failed)
    with pytest.raises(OSError):
        await s.owner.cleaned(ticket, s.target)
    assert s.owner.authorized() is False, "journal failure left supervisor authorization enabled"


@pytest.mark.asyncio
async def test_cancelled_prepare_does_not_leave_unleased_driver_binding(reviewed, monkeypatch):
    s = reviewed
    entered = asyncio.Event()
    calls = 0
    async def snapshot():
        nonlocal calls
        calls += 1
        if calls == 2:
            entered.set()
            await asyncio.Event().wait()
        return s.baseline
    monkeypatch.setattr(s.driver, "_snapshot", snapshot)
    task = asyncio.create_task(s.owner.prepare())
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert s.driver.work_directory is None or s.leases, (
        "cancelled prepare released lifetime lease but left concrete driver bound")


@pytest.mark.asyncio
async def test_unknown_workspace_file_blocks_cleanup_without_deletion(reviewed):
    s = reviewed
    await s.owner.prepare()
    ticket = "a" * 48
    await s.owner.begin(ticket, s.target)
    unknown = s.owner.workspace / "unknown-secret"
    unknown.write_text("SYNTHETIC")
    with pytest.raises(supervisor.SupervisorError, match="private_state"):
        await s.owner.cleaned(ticket, s.target)
    assert unknown.read_text() == "SYNTHETIC"
    assert s.owner.journal.load()["clean"] is False


@pytest.mark.asyncio
async def test_overlapping_recover_cannot_clean_new_generation_operation(reviewed, monkeypatch):
    s = reviewed
    await s.owner.prepare()
    await s.owner.begin("a" * 48, s.target)
    # Model the exact dirty restart state without invoking a namespace/process.
    s.owner._ready = False
    s.owner._restart_hold = True
    entered = [asyncio.Event(), asyncio.Event()]
    release = [asyncio.Event(), asyncio.Event()]
    count = 0
    async def snapshot():
        nonlocal count
        index = count
        count += 1
        if index < 2:
            entered[index].set()
            await release[index].wait()
        return s.baseline
    monkeypatch.setattr(s.driver, "_snapshot", snapshot)
    first = asyncio.create_task(s.owner.recover())
    await entered[0].wait()
    second = asyncio.create_task(s.owner.recover())
    await entered[1].wait()
    release[0].set()
    await first
    # Successful first recovery permits a new begin while second recovery waits.
    await s.owner.begin("b" * 48, s.target)
    release[1].set()
    try:
        await second
    except supervisor.SupervisorError:
        pass
    assert s.owner.journal.load()["clean"] is False, (
        "overlapping recovery marked a newly begun operation clean")
    assert "b" * 48 not in s.broker._receipts
