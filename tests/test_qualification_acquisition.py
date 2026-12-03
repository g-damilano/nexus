"""Offline fake-probe observations only; no platform isolation qualification."""
import asyncio
from dataclasses import replace
import json
from types import SimpleNamespace

from cryptography.fernet import Fernet
import pytest

from nexus.management.accounts import AccountStore
from nexus.management.configuration import ConfigurationStore
from nexus.management.integration import QualificationRegistry, build_managed_control
from nexus.management.qualification import (
    ProbeCleanup, ProbeObservation, QualificationAcquirer, QualificationError,
)
from nexus.management.service_control import ExecutionContext, _Record


class FakeProbe:
    scope = "live"
    isolated = True

    def __init__(self):
        self.calls = []
        self.sessions = []
        self.transform = lambda observation: observation
        self.hook = None
        self.cleanup_complete = True

    async def open(self, target, credentials):
        assert credentials == ("synthetic-user", "synthetic-password")
        self.calls.append(("open", target.endpoint_id))
        session = FakeSession(self, target)
        self.sessions.append(session)
        return session


class FakeSession:
    def __init__(self, probe, target):
        self.probe, self.target = probe, target

    async def check(self, check):
        self.probe.calls.append((check, self.target.endpoint_id))
        if self.probe.hook:
            await self.probe.hook(self, check)
        return self.probe.transform(ProbeObservation(
            self.target, check, True, 100.0, True, "live"))

    async def close(self):
        self.probe.calls.append(("close", self.target.endpoint_id))
        return ProbeCleanup(self.target, self.probe.cleanup_complete)


@pytest.fixture
def setup(tmp_path):
    profiles = tmp_path / "profiles"
    north = profiles / "north"
    north.mkdir(parents=True)
    profile = "client\ndev tun\nremote synthetic.invalid 1194\nauth-user-pass\n<ca>\nFAKE CA\n</ca>\n"
    for endpoint in ("a", "b"):
        (north / f"{endpoint}.ovpn").write_text(profile)
    path = tmp_path / "configuration.json"
    path.write_text(json.dumps({
        "host": "127.0.0.1", "dry_run": False,
        "port_map": {"18080": "north"}, "port_redistribution": {},
        "services": {"18080": {"service_id": "a", "endpoint_ids": ["north:a", "north:b"]}},
        "metrics_server": {"enabled": False},
    }))
    key = tmp_path / "instance.key"
    key.write_bytes(Fernet.generate_key())
    store = ConfigurationStore(path)
    accounts = AccountStore(store, key)
    accounts.save(expected_revision=store.snapshot()["revision"], endpoint_ids=["north:a", "north:b"],
                  username="synthetic-user", password="synthetic-password")
    registry = QualificationRegistry()
    auth = [True]
    control = build_managed_control(
        store, profiles, key_path=key, environment_revision="synthetic-environment",
        qualification_registry=registry, authorization_provider=lambda: auth[0])
    probe = FakeProbe()
    return SimpleNamespace(control=control, accounts=accounts, registry=registry, probe=probe,
                           auth=auth, profiles=profiles, path=path, now=[100.0])


def acquirer(s, **kwargs):
    return QualificationAcquirer(s.control, s.accounts, s.registry,
                                probe=kwargs.pop("probe", s.probe),
                                clock=lambda: s.now[0], **kwargs)


async def acquire(s, worker):
    return await worker.acquire("a", s.control.store.snapshot()["revision"], s.control._revision)


def proof(s):
    return s.registry.lookup(s.control._intent(s.control.store.snapshot(), "a"))


@pytest.mark.asyncio
async def test_full_exact_endpoint_acquisition_records_only_after_cleanup(setup):
    s = setup
    result = await acquire(s, acquirer(s))
    assert result["outcome"] == "qualified" and result["endpoint_count"] == 2
    assert proof(s).checks == s.control.REQUIRED_CHECKS
    assert proof(s).checked_at == 100 and proof(s).expires_at == 160
    assert s.probe.calls == [(check, endpoint) for endpoint in ("north:a", "north:b")
                             for check in ("open", "authentication", "tunnel", "dns", "traffic", "close")]
    assert s.probe.sessions[0].target is not s.probe.sessions[1].target


@pytest.mark.parametrize("kind", ["missing_probe", "probe_dryrun", "not_isolated", "auth",
                                  "runtime_dryrun", "account", "revision", "control_revision"])
@pytest.mark.asyncio
async def test_denials_do_not_probe(setup, kind):
    s = setup
    if kind == "probe_dryrun":
        s.probe.scope = "dry_run"
    if kind == "not_isolated":
        s.probe.isolated = 1
    if kind == "auth":
        s.auth[0] = 1
    if kind == "runtime_dryrun":
        s.control.adapter.runtime.dry_run = True
    if kind == "account":
        s.accounts.load_credentials = lambda **kw: SimpleNamespace(list_credentials=lambda: {})
    worker = acquirer(s, probe=None if kind == "missing_probe" else s.probe)
    revision = s.control.store.snapshot()["revision"]
    with pytest.raises(QualificationError):
        await worker.acquire("a", "stale" if kind == "revision" else revision,
                             1 if kind == "control_revision" else 0)
    assert not s.probe.calls and proof(s) is None


@pytest.mark.parametrize("kind", ["active", "retained", "cleanup", "connections", "legacy",
                                  "pins", "owner", "ownership_task"])
@pytest.mark.asyncio
async def test_any_runtime_or_untracked_peer_use_denies(setup, kind):
    s = setup
    runtime = s.control.adapter.runtime
    executor = runtime.connection_executor
    if kind == "active":
        runtime._managed_active_service_ids.add("untracked")
    elif kind in {"retained", "cleanup"}:
        s.control._records["peer"] = _Record(
            resource=s.control._intent(s.control.store.snapshot(), "a") if kind == "retained" else None,
            phase="cleanup_failed" if kind == "cleanup" else "unknown")
    elif kind == "connections":
        executor._connections["unselected:peer"] = object()
    elif kind == "legacy":
        executor._legacy_claims.add("unselected:peer")
    elif kind == "pins":
        executor._active_pins["unselected:peer"] = 1
    elif kind == "owner":
        executor._owners[object()] = SimpleNamespace(closed=False, claims=set(), pins={})
    else:
        executor._ownership_tasks[object()] = 1
    with pytest.raises(QualificationError, match="runtime_not_idle"):
        await acquire(s, acquirer(s))
    assert not s.probe.calls


@pytest.mark.parametrize("kind", ["dict", "false", "truthy", "nan", "future", "stale", "scope",
                                  "route", "check", "nonce", "endpoint", "generation", "partial"])
@pytest.mark.asyncio
async def test_observation_rejected_and_cleaned(setup, kind):
    s = setup
    def transform(o):
        if kind == "dict":
            return vars(o)
        changes = {
            "false": {"passed": False}, "truthy": {"passed": 1},
            "nan": {"checked_at": float("nan")}, "future": {"checked_at": 101.0},
            "stale": {"checked_at": 99.0}, "scope": {"scope": "dry_run"},
            "route": {"route_bound": 1}, "check": {"check": "skipped"},
            "nonce": {"target": replace(o.target)},
            "endpoint": {"target": replace(o.target, endpoint_id="north:unselected")},
            "generation": {"target": replace(o.target, account_revision="other")},
        }
        if kind == "partial":
            return replace(o, passed=False) if o.check == "traffic" else o
        return replace(o, **changes[kind])
    s.probe.transform = transform
    with pytest.raises(QualificationError, match="probe_observation_rejected"):
        await acquire(s, acquirer(s))
    assert s.probe.calls[-1][0] == "close"
    assert proof(s) is None


@pytest.mark.parametrize("kind", ["config", "profile", "account", "environment", "auth", "settings"])
@pytest.mark.asyncio
async def test_drift_while_awaiting_never_mints_proof(setup, kind):
    s = setup
    async def change(session, check):
        if kind == "config":
            s.path.write_text(s.path.read_text() + "\n")
        elif kind == "profile":
            with (s.profiles / "north/a.ovpn").open("a") as handle:
                handle.write("\n# changed\n")
        elif kind == "account":
            s.accounts.save(expected_revision=s.control.store.snapshot()["revision"],
                            endpoint_ids=["north:a"], username="changed", password="changed")
        elif kind == "environment":
            original = s.control.context_provider()
            s.control.context_provider = lambda: replace(original, environment_revision="changed")
        elif kind == "auth":
            s.auth[0] = False
        else:
            s.control.adapter.runtime.connection_executor._fallback_dns_servers = ("192.0.2.9",)
    s.probe.hook = change
    worker = acquirer(s)
    old_intent = s.control._intent(s.control.store.snapshot(), "a")
    with pytest.raises(QualificationError):
        await acquire(s, worker)
    assert s.registry.lookup(old_intent) is None
    assert s.probe.calls[-1][0] == "close"


@pytest.mark.asyncio
async def test_failure_invalidates_previous_same_intent_proof(setup):
    s = setup
    worker = acquirer(s)
    await acquire(s, worker)
    assert proof(s) is not None
    s.auth[0] = False
    with pytest.raises(QualificationError):
        await acquire(s, worker)
    assert proof(s) is None


@pytest.mark.asyncio
async def test_cleanup_failure_quarantines_then_retry_never_records(setup):
    s = setup
    s.probe.cleanup_complete = False
    worker = acquirer(s)
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await acquire(s, worker)
    calls = len(s.probe.calls)
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await acquire(s, worker)
    assert len(s.probe.calls) == calls
    s.probe.cleanup_complete = True
    assert (await worker.retry_cleanup())["proof_recorded"] is False
    assert proof(s) is None
    await acquire(s, worker)
    assert proof(s) is not None


@pytest.mark.parametrize("cancel", [False, True])
@pytest.mark.asyncio
async def test_timeout_and_cancellation_track_uncooperative_check(setup, cancel):
    s = setup
    entered, release = asyncio.Event(), asyncio.Event()
    async def stubborn(session, check):
        entered.set()
        try:
            await release.wait()
        except asyncio.CancelledError:
            await release.wait()
    s.probe.hook = stubborn
    worker = acquirer(s, timeout=0.02)
    task = asyncio.create_task(acquire(s, worker))
    await entered.wait()
    if cancel:
        task.cancel()
    with pytest.raises(asyncio.CancelledError if cancel else QualificationError):
        await asyncio.wait_for(task, 0.5)
    assert not any(call[0] == "close" for call in s.probe.calls)
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await acquire(s, worker)
    release.set()
    await asyncio.wait({worker._pending}, timeout=0.5)
    worker.timeout = 0.5
    assert (await worker.retry_cleanup())["proof_recorded"] is False
    assert s.probe.calls[-1][0] == "close" and proof(s) is None


@pytest.mark.parametrize("error_type", [RuntimeError, QualificationError])
@pytest.mark.asyncio
async def test_safe_probe_errors_never_expose_exception_text(setup, error_type):
    s = setup
    async def fail(session, check):
        raise error_type("synthetic-password raw-private-probe-result")
    s.probe.hook = fail
    with pytest.raises(QualificationError) as exc:
        await acquire(s, acquirer(s))
    assert exc.value.reason == "qualification_failed"
    assert "password" not in str(exc.value) and not exc.value.details
    assert s.probe.calls[-1][0] == "close"


@pytest.mark.parametrize("kwargs", [{"timeout": 0}, {"timeout": float("inf")},
                                  {"proof_ttl": 301}, {"proof_ttl": True}])
def test_invalid_bounds(setup, kwargs):
    with pytest.raises(ValueError):
        acquirer(setup, **kwargs)


def test_one_acquirer_authority_per_control(setup):
    acquirer(setup)
    with pytest.raises(ValueError, match="One acquisition authority"):
        acquirer(setup)


@pytest.mark.parametrize("stage", ["open", "close"])
@pytest.mark.asyncio
async def test_late_open_or_close_retains_custody_until_trusted_cleanup(setup, stage):
    s = setup
    release, entered = asyncio.Event(), asyncio.Event()
    worker = acquirer(s, timeout=0.02)
    original_open = s.probe.open
    original_close = FakeSession.close

    async def delayed():
        entered.set()
        try:
            await release.wait()
        except asyncio.CancelledError:
            await release.wait()

    async def open_late(target, credentials):
        await delayed()
        return await original_open(target, credentials)

    async def close_late(session):
        await delayed()
        return await original_close(session)

    if stage == "open":
        s.probe.open = open_late
    else:
        # Patch only this test's synthetic session creation, never the engine.
        async def open_with_close(target, credentials):
            session = await original_open(target, credentials)
            session.close = lambda: close_late(session)
            return session
        s.probe.open = open_with_close
    task = asyncio.create_task(acquire(s, worker))
    await entered.wait()
    with pytest.raises(QualificationError):
        await asyncio.wait_for(task, 0.5)
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await acquire(s, worker)
    release.set()
    await asyncio.sleep(0)
    # A close may have completed at the outer cleanup deadline; retry observes
    # that operation before admitting another close or acquisition.
    for _ in range(3):
        try:
            result = await worker.retry_cleanup()
            break
        except QualificationError:
            await asyncio.sleep(0)
    else:
        pytest.fail("Late operation did not become clean")
    assert result["proof_recorded"] is False and proof(s) is None
    assert len(s.probe.sessions) == 1
    assert sum(check == "close" for check, _ in s.probe.calls) == 1


@pytest.mark.asyncio
async def test_cooperative_check_cancellation_still_cleans(setup):
    s = setup
    entered = asyncio.Event()
    async def wait(session, check):
        entered.set()
        await asyncio.Event().wait()
    s.probe.hook = wait
    worker = acquirer(s)
    task = asyncio.create_task(acquire(s, worker))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    # A cancelled check can finish on the following loop turn; explicit retry
    # verifies cleanup in either scheduling order, without ever minting proof.
    await worker.retry_cleanup()
    assert s.probe.calls[-1][0] == "close" and proof(s) is None


@pytest.mark.parametrize("kind", ["wrong_target", "truthy", "dict", "raises"])
@pytest.mark.asyncio
async def test_cleanup_requires_exact_typed_confirmation(setup, kind):
    s = setup
    original = s.probe.open
    async def open_bad_close(target, credentials):
        session = await original(target, credentials)
        async def close():
            if kind == "raises":
                raise RuntimeError("synthetic-password")
            if kind == "dict":
                return {"target": target, "complete": True}
            return ProbeCleanup(replace(target) if kind == "wrong_target" else target,
                                1 if kind == "truthy" else True)
        session.close = close
        return session
    s.probe.open = open_bad_close
    worker = acquirer(s)
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await acquire(s, worker)
    assert proof(s) is None
    s.probe.sessions[0].close = lambda: FakeSession.close(s.probe.sessions[0])
    await worker.retry_cleanup()
    assert proof(s) is None


@pytest.mark.asyncio
async def test_final_cleanup_revalidates_authorization_before_publication(setup):
    s = setup
    original = s.probe.open
    async def open_revoke(target, credentials):
        session = await original(target, credentials)
        async def close():
            result = await FakeSession.close(session)
            s.auth[0] = False
            return result
        session.close = close
        return session
    s.probe.open = open_revoke
    with pytest.raises(QualificationError, match="execution_not_authorized"):
        await acquire(s, acquirer(s))
    assert proof(s) is None


@pytest.mark.asyncio
async def test_expiration_during_cleanup_cannot_record_stale_proof(setup):
    s = setup
    original = s.probe.open
    async def open_expire(target, credentials):
        session = await original(target, credentials)
        async def close():
            result = await FakeSession.close(session)
            if target.endpoint_id == "north:b":
                s.now[0] = 161
            return result
        session.close = close
        return session
    s.probe.open = open_expire
    with pytest.raises(QualificationError, match="qualification_stale"):
        await acquire(s, acquirer(s))
    assert proof(s) is None


@pytest.mark.asyncio
async def test_control_lock_held_across_adapter_awaits(setup):
    s = setup
    async def assert_lock(session, check):
        assert s.control.lock.locked()
    s.probe.hook = assert_lock
    await acquire(s, acquirer(s))


@pytest.mark.asyncio
async def test_open_exception_cannot_assert_no_allocated_resources(setup):
    s = setup
    async def unsafe_open(target, credentials):
        raise RuntimeError("synthetic-password")
    s.probe.open = unsafe_open
    worker = acquirer(s)
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await acquire(s, worker)
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await worker.retry_cleanup()
    assert proof(s) is None


@pytest.mark.parametrize("kind", ["missing", "false", "truthy", "wrong_target", "dict", "raises"])
@pytest.mark.asyncio
async def test_allocated_then_failed_open_requires_verified_abort_on_retry(setup, kind):
    s = setup
    worker = acquirer(s)
    await acquire(s, worker)
    assert proof(s) is not None
    allocated = []
    original_open = s.probe.open
    async def allocate_then_raise(target, credentials):
        allocated.append(target)
        raise RuntimeError("synthetic-password private-allocation-state")
    s.probe.open = allocate_then_raise
    async def bad_abort(target):
        assert target is allocated[0]
        if kind == "raises":
            raise RuntimeError("synthetic-password")
        if kind == "dict":
            return {"target": target, "complete": True}
        return ProbeCleanup(replace(target) if kind == "wrong_target" else target,
                            1 if kind == "truthy" else kind == "wrong_target")
    if kind != "missing":
        s.probe.abort = bad_abort
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await acquire(s, worker)
    assert proof(s) is None
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await worker.retry_cleanup()
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await acquire(s, worker)
    assert len(allocated) == 1
    async def verified_abort(target):
        assert target is allocated[0]
        allocated.clear()
        return ProbeCleanup(target, True)
    s.probe.abort = verified_abort
    assert (await worker.retry_cleanup())["proof_recorded"] is False
    assert not allocated and proof(s) is None
    s.probe.open = original_open
    await acquire(s, worker)
    assert proof(s) is not None


@pytest.mark.asyncio
async def test_partial_explicit_accounts_cannot_use_region_fallback(setup):
    from nexus.utilities.credentials_store import CredentialsStore
    s = setup
    credentials = CredentialsStore()
    credentials.set_credentials("north:a", "synthetic-user", "synthetic-password")
    credentials.set_credentials("north", "synthetic-user", "synthetic-password")
    assert credentials.get_credentials("north:b") is not None
    s.accounts.load_credentials = lambda **kwargs: credentials
    with pytest.raises(QualificationError, match="explicit_accounts_required"):
        await acquire(s, acquirer(s))
    assert not s.probe.calls


@pytest.mark.asyncio
async def test_proof_time_is_earliest_observation_not_completion(setup):
    s = setup
    async def advance(session, check):
        s.now[0] += 1
    s.probe.hook = advance
    s.probe.transform = lambda o: replace(o, checked_at=s.now[0])
    await acquire(s, acquirer(s))
    assert proof(s).checked_at == 101.0
    assert proof(s).expires_at == 161.0
    assert s.now[0] == 108.0


@pytest.mark.parametrize("kind", [
    "sync_raise", "sync_none", "sync_nonawaitable", "async_none",
    "missing_check", "missing_close", "noncallable_check", "noncallable_close",
])
@pytest.mark.asyncio
async def test_invalid_open_handles_keep_custody_and_allow_explicit_abort(setup, kind):
    s = setup
    worker = acquirer(s)
    original_open = s.probe.open
    allocated = []
    def broken_open(target, credentials):
        allocated.append(target)
        if kind == "sync_raise":
            raise RuntimeError("synthetic-password")
        if kind == "sync_none":
            return None
        if kind == "sync_nonawaitable":
            return object()
        async def invalid_result():
            handles = {
                "async_none": None,
                "missing_check": SimpleNamespace(close=lambda: None),
                "missing_close": SimpleNamespace(check=lambda check: None),
                "noncallable_check": SimpleNamespace(check=True, close=lambda: None),
                "noncallable_close": SimpleNamespace(check=lambda check: None, close=True),
            }
            return handles[kind]
        return invalid_result()
    s.probe.open = broken_open
    assert worker.cleanup_pending is False
    with pytest.raises(AttributeError):
        worker.cleanup_pending = False
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await acquire(s, worker)
    assert worker.cleanup_pending is True and proof(s) is None
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await worker.retry_cleanup()
    with pytest.raises(QualificationError, match="probe_cleanup_required"):
        await acquire(s, worker)
    assert len(allocated) == 1
    assert worker._session is None
    async def abort(target):
        assert target is allocated[0]
        allocated.clear()
        return ProbeCleanup(target, True)
    s.probe.abort = abort
    await worker.retry_cleanup()
    assert worker.cleanup_pending is False and proof(s) is None
    assert not allocated
    s.probe.open = original_open
    await acquire(s, worker)
    assert worker.cleanup_pending is False and proof(s) is not None


@pytest.mark.parametrize("attribute,value", [
    ("_target", object()), ("_session", object()), ("_pending", object()),
    ("_cleanup_task", object()), ("_failed_open", True),
])
def test_cleanup_pending_reports_each_custody_component(setup, attribute, value):
    worker = acquirer(setup)
    assert worker.cleanup_pending is False
    setattr(worker, attribute, value)
    assert worker.cleanup_pending is True
    setattr(worker, attribute, False if attribute == "_failed_open" else None)
    assert worker.cleanup_pending is False


@pytest.mark.asyncio
async def test_cleanup_pending_is_true_inside_open_check_and_close(setup):
    s = setup
    worker = acquirer(s)
    original_open = s.probe.open
    async def check_custody(session, check):
        assert worker.cleanup_pending is True
    s.probe.hook = check_custody
    async def open_custody(target, credentials):
        assert worker.cleanup_pending is True
        session = await original_open(target, credentials)
        async def close():
            assert worker.cleanup_pending is True
            return await FakeSession.close(session)
        session.close = close
        return session
    s.probe.open = open_custody
    await acquire(s, worker)
    assert worker.cleanup_pending is False
