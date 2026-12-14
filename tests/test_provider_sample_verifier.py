"""Source-only oracle for the provider SampleContext verifier.

Genuine RED first: the module under test does not exist yet at HEAD, so the
import below fails closed before any behavior is claimed. All OS, subprocess,
namespace and network seams are synthetic; profiles and credentials are
synthetic bytes only. No netns, OpenVPN, DNS, proxy or real credential access.
"""
import asyncio
import json
import os
import stat
import sys
import tempfile
from pathlib import Path

# Logger sinks must stay inside a disposable directory before any nexus import.
os.environ["NEXUS_LOG_DIR"] = tempfile.mkdtemp(prefix="nexus-sample-verifier-logs-")

import pytest

from nexus.management import provider_sample_verifier as psv
from nexus.management.provider_setup import SampleContext, SampleResult


# ---------------------------------------------------------------------------
# Synthetic fixtures
# ---------------------------------------------------------------------------

SYNTHETIC_USER = "synthetic-user"
SYNTHETIC_PASSWORD = "SYNTHETIC-SECRET-password"


def _synthetic_inline_ca_profile():
    """Valid synthetic profile: admitted directives + a synthetic inline <ca>.

    Fixture correction (P6): the child already gated on ``public_profile``,
    which requires an inline valid CA block, so bare ``b"client\\n"`` could
    never have been a SUCCESS fixture. This replaces it with a genuinely
    admissible profile; no oracle is weakened.
    """
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.serialization import Encoding
    from datetime import datetime, timezone

    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,
                                         "nexus-synthetic-ca")])
    cert = (x509.CertificateBuilder()
            .subject_name(name).issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(datetime(2026, 1, 1, tzinfo=timezone.utc))
            .not_valid_after(datetime(2027, 1, 1, tzinfo=timezone.utc))
            .sign(key, hashes.SHA256()))
    pem = cert.public_bytes(Encoding.PEM)
    return (b"client\ndev tun\nremote sample.synthetic.invalid 1198\n"
            b"auth-user-pass\n<ca>\n" + pem + b"</ca>\n")


VALID_PROFILE = _synthetic_inline_ca_profile()


def _context(**overrides):
    values = dict(
        provider_id="synthetic-provider",
        library_version="1.0.0",
        configuration_revision="c" * 64,
        attempt_id="attempt-1",
        username=SYNTHETIC_USER,
        password=SYNTHETIC_PASSWORD,
        profile=VALID_PROFILE,
        cancelled=asyncio.Event(),
        authorized=lambda: True,
    )
    values.update(overrides)
    return SampleContext(**values)


def _permit_for(verifier, target, **overrides):
    values = dict(
        target=target,
        namespace_identity=verifier._observed_identity,
        boot_id=verifier._observed_boot_id,
        expires_at=verifier._now_wall() + 60.0,
        authorized=True,
    )
    values.update(overrides)
    return psv.SamplePermit(**values)


@pytest.fixture
def workspace(tmp_path):
    root = tmp_path / "supervisor-workspace"
    root.mkdir()
    return root


@pytest.fixture
def verifier(workspace, monkeypatch):
    """Verifier with all privileged OS seams synthetic; real owned temp IO."""
    destination = psv.ProbeDestination("192.0.2.53", "sample.invalid", "192.0.2.80")
    instance = psv.ProviderSampleVerifier(
        "nexus-probe-unit", destination, permit_provider=lambda target: None,
        execution_timeout=30.0, cleanup_timeout=15.0, work_directory=workspace,
        clock=lambda: 1000.0,
    )
    monkeypatch.setattr(psv, "_wall_clock", lambda: 1000.0)
    monkeypatch.setattr(instance, "_namespace_identity", lambda: (10, 20))
    monkeypatch.setattr(instance, "_boot_identity", lambda: "b" * 32)
    # Lock seam: the netns inode flock is a Linux-only privileged operation.
    monkeypatch.setattr(instance, "_lock_namespace", lambda identity: None)
    instance._observed_identity = (10, 20)
    instance._observed_boot_id = "b" * 32
    instance._now_wall = lambda: 1000.0
    # Synthetic namespace inspection: empty occupants, stable baseline.
    state = {"snapshot": [], "occupied": False}

    async def snapshot():
        if state["occupied"]:
            raise psv.ProviderSampleVerifierError("namespace_not_empty")
        return list(state["snapshot"])
    monkeypatch.setattr(instance, "_snapshot", snapshot)
    # Synthetic spawn: a fake process speaking the child protocol over queues.
    process = FakeProcess()
    spawned = []

    async def spawn(*args, **kwargs):
        spawned.append((args, kwargs))
        process.prepare()
        return process
    monkeypatch.setattr(psv.asyncio, "create_subprocess_exec", spawn)

    # Owned-group termination: only the verifier's own child group is signalled.
    def fake_killpg(pid, sig):
        assert pid == process.pid
        process.killed = True
        if process.returncode is None:
            process.returncode = -9
    monkeypatch.setattr(psv.os, "killpg", fake_killpg, raising=False)
    instance._test_state = {"state": state, "process": process, "spawned": spawned}
    return instance


class _Stdin:
    """Stream shim: the module speaks the real asyncio subprocess API."""

    def __init__(self, owner):
        self._owner = owner

    def write(self, raw):
        self._owner.write(raw)

    async def drain(self):
        pass


class _Stdout:
    """Stream shim delegating to the owner so patched readline is honored."""

    def __init__(self, owner):
        self._owner = owner

    async def readline(self):
        return await self._owner.readline()


class FakeProcess:
    """Stand-in for the owned child process: bounded JSON-line stdin/stdout."""

    def __init__(self):
        self.returncode = None
        self.pid = 4242
        self.requests = []
        self.replies = []
        self.killed = False
        self.exit_on_close = True
        self.stdin = _Stdin(self)
        self.stdout = _Stdout(self)

    def prepare(self):
        self.returncode = None
        self.requests.clear()
        self.replies.clear()
        self.killed = False

    def write(self, raw):
        self.requests.append(json.loads(raw))

    async def drain(self):
        pass

    async def readline(self):
        request = self.requests[-1]
        if request.get("close") is True:
            if self.exit_on_close:
                self.returncode = 0
            return json.dumps({"nonce": request["nonce"], "state": "closed"}).encode() + b"\n"
        if "check" in request:
            return json.dumps({"nonce": request["nonce"],
                               "check": request["check"], "passed": True}).encode() + b"\n"
        return json.dumps({"nonce": request["nonce"], "state": "ready"}).encode() + b"\n"

    async def wait(self):
        return self.returncode


def _admit(verifier, context=None):
    """Install a matching permit provider for the given context."""
    context = context or _context()
    holder = {}

    def provider(target):
        holder["target"] = target
        return _permit_for(verifier, target)
    verifier._permit_provider = provider
    return context, holder


# ---------------------------------------------------------------------------
# Construction guards
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("namespace", ["default", "nexus-probe-../x", "nexus-probe-",
                                        "nexus-probe-ABC", 1, None])
def test_construction_requires_dedicated_namespace(workspace, namespace):
    with pytest.raises(ValueError):
        psv.ProviderSampleVerifier(
            namespace, psv.ProbeDestination("192.0.2.53", "s.invalid", "192.0.2.80"),
            permit_provider=lambda t: None, execution_timeout=10.0, cleanup_timeout=10.0,
            work_directory=workspace)


@pytest.mark.parametrize("field", ["execution_timeout", "cleanup_timeout"])
@pytest.mark.parametrize("value", [None, 0, -1, 121, float("nan"), float("inf"), True, "10"])
def test_construction_requires_explicit_bounded_timeouts(workspace, field, value):
    kwargs = dict(permit_provider=lambda t: None, execution_timeout=10.0,
                  cleanup_timeout=10.0, work_directory=workspace)
    kwargs[field] = value
    with pytest.raises(ValueError):
        psv.ProviderSampleVerifier("nexus-probe-unit",
                                   psv.ProbeDestination("192.0.2.53", "s.invalid", "192.0.2.80"),
                                   **kwargs)


def test_construction_requires_typed_destination_and_trusted_permit(workspace):
    with pytest.raises(TypeError):
        psv.ProviderSampleVerifier("nexus-probe-unit", {"dns_server": "1"},
                                   permit_provider=lambda t: None, execution_timeout=10.0,
                                   cleanup_timeout=10.0, work_directory=workspace)
    with pytest.raises(ValueError):
        psv.ProviderSampleVerifier("nexus-probe-unit",
                                   psv.ProbeDestination("192.0.2.53", "s.invalid", "192.0.2.80"),
                                   permit_provider=None, execution_timeout=10.0,
                                   cleanup_timeout=10.0, work_directory=workspace)


# ---------------------------------------------------------------------------
# Refusals before spawn
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_missing_or_foreign_permit_never_spawns(verifier):
    context, _ = _admit(verifier)
    verifier._permit_provider = lambda target: None
    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(context)
    assert not verifier._test_state["spawned"]


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["false", "identity", "boot", "expired", "future",
                                   "nan", "dict", "foreign-target"])
async def test_permit_refusals_before_spawn(verifier, kind):
    context, _ = _admit(verifier)

    def provider(t):
        if kind == "dict":
            return vars(psv.SamplePermit(t, (10, 20), "b" * 32, 1060.0, True))
        if kind == "foreign-target":
            return psv.SamplePermit(object(), (10, 20), "b" * 32, 1060.0, True)
        overrides = {
            "false": dict(authorized=False),
            "identity": dict(namespace_identity=(10, 21)),
            "boot": dict(boot_id="c" * 32),
            "expired": dict(expires_at=1000.0),
            "future": dict(expires_at=1400.0),
            "nan": dict(expires_at=float("nan")),
        }[kind]
        base = dict(namespace_identity=(10, 20), boot_id="b" * 32,
                    expires_at=1060.0, authorized=True)
        return psv.SamplePermit(t, **{**base, **overrides})
    verifier._permit_provider = provider
    with pytest.raises(psv.ProviderSampleVerifierError) as exc:
        await verifier(context)
    assert SYNTHETIC_PASSWORD not in str(exc.value)
    assert not verifier._test_state["spawned"]


@pytest.mark.asyncio
async def test_cancelled_or_unauthorized_context_is_rejected_before_spawn(verifier):
    context, _ = _admit(verifier)
    event = asyncio.Event()
    event.set()
    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(_context(cancelled=event))
    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(_context(authorized=lambda: False))
    assert not verifier._test_state["spawned"]


@pytest.mark.asyncio
async def test_unsafe_profile_is_rejected_before_spawn_with_trivial_cleanup(verifier):
    """Controlled requirement change (P6 correction): with valid context and
    authorization, a denied script directive is profile INADMISSIBILITY, not a
    context/credential rejection. It classifies unsupported_profile with zero
    allocations instead of raising — the no-allocation assertions are kept and
    strengthened; malformed-CONTEXT behavior is covered separately."""
    context, _ = _admit(verifier)
    result = await verifier(_context(profile=b"client\nscript-security 2\nup /bin/sh\n"))
    assert type(result) is SampleResult
    assert result.outcome == "unsupported_profile"
    assert result.cleanup_confirmed is True
    assert not verifier._test_state["spawned"]
    assert not verifier._inspections
    assert not any(workspace_children(verifier))
    assert verifier._quarantine == []
    assert verifier._target is None


def workspace_children(verifier):
    return list(verifier.work_directory.iterdir())


@pytest.mark.asyncio
async def test_credentials_shape_is_rejected_before_spawn(verifier):
    context, _ = _admit(verifier)
    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(_context(password="a\r\nb"))
    assert not verifier._test_state["spawned"]


# ---------------------------------------------------------------------------
# Success path and private state
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_success_requires_all_checks_and_full_cleanup(verifier):
    context, holder = _admit(verifier)
    result = await verifier(context)
    assert type(result) is SampleResult
    assert result.attempt_id == context.attempt_id
    assert result.outcome == "success"
    assert result.cleanup_confirmed is True
    args, kwargs = verifier._test_state["spawned"][0]
    assert args[:4] == ("/usr/sbin/ip", "netns", "exec", "nexus-probe-unit")
    assert SYNTHETIC_PASSWORD not in repr((args, kwargs))
    assert set(kwargs["env"]) == {"PATH", "LANG", "TMPDIR"}
    assert Path(kwargs["env"]["TMPDIR"]).is_relative_to(verifier.work_directory)
    # Credentials travel only through the stdin payload, never argv.
    payload = verifier._test_state["process"].requests[0]
    assert payload["credentials"] == [SYNTHETIC_USER, SYNTHETIC_PASSWORD]
    # Private workspace fully removed after confirmed cleanup.
    assert list(verifier.work_directory.iterdir()) == []
    assert verifier._target is None and verifier._quarantine == []


@pytest.mark.asyncio
async def test_child_protocol_is_bounded_and_ordered(verifier):
    context, _ = _admit(verifier)
    await verifier(context)
    requests = verifier._test_state["process"].requests
    kinds = [r.get("check") or ("close" if r.get("close") else "open") for r in requests]
    assert kinds == ["open", "authentication", "tunnel", "dns", "traffic", "close"]


@pytest.mark.asyncio
async def test_stale_worker_reply_never_counts_as_success(verifier):
    context, _ = _admit(verifier)
    process = verifier._test_state["process"]
    original = process.readline

    async def stale():
        reply = json.loads(await original())
        if reply.get("state") == "ready":
            reply["nonce"] = "foreign"
        return json.dumps(reply).encode() + b"\n"
    process.readline = stale
    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(context)
    # Custody retained: cleanup could not be confirmed.
    assert verifier._quarantine


@pytest.mark.asyncio
async def test_baseline_drift_retains_custody_without_success(verifier):
    context, _ = _admit(verifier)
    state = verifier._test_state["state"]
    original = verifier._snapshot
    calls = {"n": 0}

    async def drifting():
        calls["n"] += 1
        if calls["n"] > 1:
            return [["unknown-route"]]
        return await original()
    monkey = verifier._snapshot
    verifier._snapshot = drifting
    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(context)
    assert verifier._quarantine
    assert verifier._target is not None


@pytest.mark.asyncio
async def test_namespace_occupants_block_precondition(verifier):
    context, _ = _admit(verifier)
    verifier._test_state["state"]["occupied"] = True
    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(context)
    assert not verifier._test_state["spawned"]


@pytest.mark.asyncio
async def test_boot_or_identity_change_blocks_cleanup_proof(verifier):
    context, _ = _admit(verifier)
    # Simulate a reboot/namespace swap between baseline and cleanup.
    real_snapshot = verifier._snapshot
    calls = {"n": 0}

    async def swapped():
        calls["n"] += 1
        if calls["n"] > 1:
            verifier._boot_identity = lambda: "d" * 32
        return await real_snapshot()
    verifier._snapshot = swapped
    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(context)
    assert verifier._quarantine


# ---------------------------------------------------------------------------
# Independent-review correction cases (P1-P4, child boot, command custody)
# Genuine RED against the unpatched module; patched afterwards in one pass.
# ---------------------------------------------------------------------------

class _FakeClock:
    """Advancing monotonic clock for budget tests."""

    def __init__(self, start=1000.0):
        self.now = start

    def __call__(self):
        return self.now


def _advance(verifier, seconds):
    verifier._clock.now = verifier._clock.now + seconds


@pytest.fixture
def budget_verifier(workspace, monkeypatch):
    """Verifier with an advancing clock and recording wait_for seam."""
    clock = _FakeClock(1000.0)
    destination = psv.ProbeDestination("192.0.2.53", "sample.invalid", "192.0.2.80")
    instance = psv.ProviderSampleVerifier(
        "nexus-probe-unit", destination, permit_provider=lambda target: None,
        execution_timeout=30.0, cleanup_timeout=15.0, work_directory=workspace,
        clock=clock,
    )
    monkeypatch.setattr(psv, "_wall_clock", lambda: 1000.0)
    monkeypatch.setattr(instance, "_namespace_identity", lambda: (10, 20))
    monkeypatch.setattr(instance, "_boot_identity", lambda: "b" * 32)
    monkeypatch.setattr(instance, "_lock_namespace", lambda identity: None)
    instance._observed_identity = (10, 20)
    instance._observed_boot_id = "b" * 32
    instance._now_wall = lambda: 1000.0
    state = {"snapshot": [], "occupied": False}

    async def snapshot():
        if state["occupied"]:
            raise psv.ProviderSampleVerifierError("namespace_not_empty")
        return list(state["snapshot"])
    monkeypatch.setattr(instance, "_snapshot", snapshot)
    process = FakeProcess()
    spawned = []

    async def spawn(*args, **kwargs):
        spawned.append((args, kwargs))
        process.prepare()
        return process
    monkeypatch.setattr(psv.asyncio, "create_subprocess_exec", spawn)

    def fake_killpg(pid, sig):
        assert pid == process.pid
        process.killed = True
        if process.returncode is None:
            process.returncode = -9
    monkeypatch.setattr(psv.os, "killpg", fake_killpg, raising=False)

    # Record every wait_for (timeout, clock-at-call) without changing
    # asyncio semantics.
    waits = []
    real_wait_for = asyncio.wait_for

    async def recording_wait_for(awaitable, timeout):
        waits.append((timeout, clock.now))
        return await real_wait_for(awaitable, timeout)
    monkeypatch.setattr(psv.asyncio, "wait_for", recording_wait_for)
    instance._test_state = {"state": state, "process": process, "spawned": spawned,
                            "waits": waits, "clock": clock}
    return instance


@pytest.mark.asyncio
async def test_p1_cancelled_pending_spawn_retains_custody(budget_verifier):
    """P1: cancel while create_subprocess is pending must not discard custody."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    gate = asyncio.Event()
    process = verifier._test_state["process"]

    async def slow_spawn(*args, **kwargs):
        verifier._test_state["spawned"].append((args, kwargs))
        await gate.wait()
        process.prepare()
        return process

    # Patch the module attribute used by _spawn so creation stays pending.
    import nexus.management.provider_sample_verifier as mod
    real_create = mod.asyncio.create_subprocess_exec
    mod.asyncio.create_subprocess_exec = slow_spawn
    try:
        task = asyncio.create_task(verifier(context))
        for _ in range(200):
            await asyncio.sleep(0)
            if getattr(verifier, "_spawn_task", None) is not None:
                break
        assert verifier._spawn_task is not None
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        # Custody must be retained: quarantine non-empty, workspace + lock kept.
        assert verifier._quarantine, "P1: pending spawn custody was discarded"
        assert verifier._target is not None
        assert list(verifier.work_directory.iterdir()), "P1: workspace discarded while pending"
        session = verifier._quarantine[-1]["session"]
        # The pending creation task must still be referenced by the session.
        assert getattr(session, "spawn_task", None) is verifier._spawn_task
        # Let the deferred creation complete; retry_cleanup must await/kill it.
        gate.set()
        outcome = await verifier.retry_cleanup()
        assert outcome["proof_recorded"] is False
        assert process.killed or process.returncode is not None
    finally:
        mod.asyncio.create_subprocess_exec = real_create


@pytest.mark.asyncio
async def test_p1_command_spawn_is_tracked_and_killed_on_cancel(budget_verifier):
    """P1: _command inspections follow the tracked-task precedent."""
    verifier = budget_verifier
    mod = psv
    gate = asyncio.Event()

    class FakeCommandProcess:
        def __init__(self):
            self.returncode = None
            self.pid = 99
            self.killed = False

        def kill(self):
            self.killed = True
            self.returncode = -9

        async def wait(self):
            return self.returncode

    fake = FakeCommandProcess()

    async def blocking_exec(*args, **kwargs):
        await gate.wait()
        return fake
    real_create = mod.asyncio.create_subprocess_exec
    mod.asyncio.create_subprocess_exec = blocking_exec
    try:
        task = asyncio.create_task(verifier._command(("link", "show"), 5.0))
        for _ in range(200):
            await asyncio.sleep(0)
            if getattr(verifier, "_inspections", None):
                break
        assert getattr(verifier, "_inspections", None), "P1: _command spawn not tracked"
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        # The tracked task survives cancellation (shield precedent).
        assert any(not t.done() for t in verifier._inspections)
        gate.set()
        await asyncio.gather(*verifier._inspections, return_exceptions=True)
        assert fake.killed or fake.returncode is not None
    finally:
        mod.asyncio.create_subprocess_exec = real_create


@pytest.mark.asyncio
async def test_p2_child_guard_rejects_expired_and_future_boot_mismatch():
    """P2: child guard must reject now>=expiry, impossible future, boot mismatch."""
    base = dict(nonce="n" * 48, namespace_identity=[10, 20],
                profile_path="x", profile_sha256="a" * 64,
                endpoint_id="provider-sample",
                credentials=["u", "p"],
                destination={"dns_server": "192.0.2.53", "hostname": "s.invalid",
                             "address": "192.0.2.80"},
                boot_id="b" * 32)
    # Expired: now >= expires_at.
    request = dict(base, expires_at=1000.0)
    assert psv._child_guard(request, isolated=True, now=1000.0,
                            boot_id="b" * 32) is False
    request = dict(base, expires_at=999.0)
    assert psv._child_guard(request, isolated=True, now=1000.0,
                            boot_id="b" * 32) is False
    # Impossible future bound (beyond the 300s window).
    request = dict(base, expires_at=1400.0)
    assert psv._child_guard(request, isolated=True, now=1000.0,
                            boot_id="b" * 32) is False
    # Boot mismatch (recycled inode / wrong host).
    request = dict(base, expires_at=1060.0)
    assert psv._child_guard(request, isolated=True, now=1000.0,
                            boot_id="c" * 32) is False
    # Not isolated.
    assert psv._child_guard(request, isolated=False, now=1000.0,
                            boot_id="b" * 32) is False
    # Valid binding.
    assert psv._child_guard(request, isolated=True, now=1000.0,
                            boot_id="b" * 32) is True


@pytest.mark.asyncio
async def test_p2_handshake_carries_boot_id(budget_verifier):
    """P2: parent must pass the observed boot_id into the child payload."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    await verifier(context)
    payload = verifier._test_state["process"].requests[0]
    assert payload.get("boot_id") == verifier._observed_boot_id


@pytest.mark.asyncio
async def test_p3_execution_budget_is_total_remaining(budget_verifier):
    """P3: each exchange is bounded by the TOTAL remaining monotonic budget."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    process = verifier._test_state["process"]
    original = process.readline

    async def slow_readline():
        reply = await original()
        _advance(verifier, 3.0)  # each exchange consumes budget
        return reply
    process.readline = slow_readline
    waits = verifier._test_state["waits"]
    await verifier(context)
    assert waits, "no bounded waits recorded"
    assert all(t is not None and t > 0 and t <= verifier.execution_timeout
               for t, _ in waits)
    # Once the clock has advanced, no exchange may still be granted the full
    # execution_timeout: the budget is the TOTAL remaining monotonic time.
    assert all(t < verifier.execution_timeout for t, c in waits if c > 1000.0), \
        "P3: exchange timeouts do not track the remaining monotonic budget"


@pytest.mark.asyncio
async def test_p3_cleanup_uses_independent_total_budget(budget_verifier):
    """P3: cleanup snapshot commands run under cleanup_timeout, not execution."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    # Restore the real _snapshot so _command timeouts are exercised.
    command_timeouts = []

    async def canned_command(args, timeout):
        command_timeouts.append(timeout)
        if args[0] == "netns":
            return b""
        return b"[]"
    verifier._command = canned_command
    verifier._snapshot = lambda: psv.ProviderSampleVerifier._snapshot(verifier)
    await verifier(context)
    # admission = 1 pids + 6 inspections; cleanup = same 7.
    cleanup_timeouts = command_timeouts[7:14]
    assert cleanup_timeouts, "cleanup performed no bounded commands"
    assert all(t <= verifier.cleanup_timeout for t in cleanup_timeouts), \
        "P3: cleanup phase exceeded its declared cleanup budget"


@pytest.mark.asyncio
async def test_p3_cleanup_allowed_after_execution_expiry(budget_verifier):
    """P3: cleanup proof must not require an unexpired execution budget."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    process = verifier._test_state["process"]
    original = process.readline

    async def slow_close():
        reply = await original()
        if b'"closed"' in reply:
            # The execution budget expires while the close exchange runs.
            _advance(verifier, verifier.execution_timeout)
        return reply
    process.readline = slow_close
    # Cleanup runs within its OWN budget: success is still reachable.
    result = await verifier(context)
    assert result.outcome == "success"
    assert result.cleanup_confirmed is True
    assert verifier._quarantine == []


@pytest.mark.asyncio
async def test_p3_cancel_after_spawn_kills_and_holds_without_success(budget_verifier):
    """P3/regression: task cancellation after spawn kills the child and holds."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    process = verifier._test_state["process"]
    entered = asyncio.Event()

    async def blocking_readline():
        # Cancel lands while the first exchange is pending.
        entered.set()
        await asyncio.sleep(30)  # never resolves before the cancel
        return b""
    process.readline = blocking_readline
    task = asyncio.create_task(verifier(context))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    # Custody retained; owned child killed; no success and no workspace loss.
    assert verifier._quarantine
    assert verifier._target is not None
    assert process.killed or process.returncode is not None
    assert list(verifier.work_directory.iterdir()), "workspace discarded under cancel"


@pytest.mark.asyncio
async def test_p4_lock_retained_until_workspace_cleanup_succeeds(budget_verifier, monkeypatch):
    """P4: workspace cleanup failure must retain the lock; no stale-fd close."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    # Real owned fd through the lock seam, as the independent probe does.
    monkeypatch.setattr(verifier, "_lock_namespace", lambda identity: 77)
    closed = []
    monkeypatch.setattr(psv.os, "close", lambda fd: closed.append(fd))
    # Make the workspace cleanup fail once, then succeed.
    real_tmp = psv.tempfile.TemporaryDirectory

    class FailingCleanup(real_tmp):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._failed_once = False

        def cleanup(self):
            if not self._failed_once:
                self._failed_once = True
                raise OSError(5, "Input/output error")
            super().cleanup()
    monkeypatch.setattr(psv.tempfile, "TemporaryDirectory", FailingCleanup)
    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(context)
    assert verifier._quarantine
    session = verifier._quarantine[-1]["session"]
    # Lock must still be held (fd 77 not closed) while workspace cleanup failed.
    assert session.lock_fd == 77 and closed == [], \
        "P4: lock released before workspace cleanup succeeded"
    # Retry reconciles: workspace cleaned, lock closed exactly once.
    outcome = await verifier.retry_cleanup()
    assert outcome["proof_recorded"] is False
    assert closed == [77], "P4: lock close is not exactly once"
    assert verifier._quarantine == []


@pytest.mark.asyncio
async def test_quarantine_retry_cleanup_reconciles_without_success_proof(verifier):
    context, _ = _admit(verifier)
    verifier._test_state["state"]["occupied"] = False
    # Force an inconclusive check failure after ready.
    process = verifier._test_state["process"]
    original = process.readline

    async def fail_dns():
        reply = json.loads(await original())
        if reply.get("check") == "dns":
            return json.dumps({"nonce": "foreign", "check": "dns", "passed": True}).encode() + b"\n"
        return json.dumps(reply).encode() + b"\n"
    process.readline = fail_dns
    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(context)
    assert verifier._quarantine
    # Retry reconciles custody but can never mint a success proof.
    outcome = await verifier.retry_cleanup()
    assert outcome["proof_recorded"] is False
    assert verifier._quarantine == []
    assert list(verifier.work_directory.iterdir()) == []


# ---------------------------------------------------------------------------
# Second bounded safety pass (P3 total-remaining deadlines, P5 post-cleanup
# authority recheck). Genuine RED against module 3a5864ad... first; the
# implementation pass follows. No existing case's intent is altered.
# ---------------------------------------------------------------------------

def _record_commands(verifier, result=b"[]"):
    """Install a recording canned _command over the REAL zero-arg _snapshot."""
    timeouts = []

    async def canned(args, timeout):
        timeouts.append((timeout, verifier._clock.now))
        if args[0] == "netns":
            return b""
        return result
    verifier._command = canned
    verifier._snapshot = lambda: psv.ProviderSampleVerifier._snapshot(verifier)
    return timeouts


@pytest.mark.asyncio
async def test_p3_snapshot_commands_receive_decreasing_remaining(budget_verifier):
    """P3: snapshot commands get TOTAL remaining monotonic time, recomputed
    now per command — never the same full phase budget copied each time."""
    verifier = budget_verifier
    timeouts = _record_commands(verifier)
    context, _ = _admit(verifier)

    # Advance between every command so each later command sees less time.
    original_command = verifier._command

    async def advancing(args, timeout):
        _advance(verifier, 1.0)
        return await original_command(args, timeout)
    verifier._command = advancing

    try:
        await verifier(context)
    except psv.ProviderSampleVerifierError:
        pass  # admission snapshot may exhaust; the recorded sequence is asserted
    admission = timeouts[:7]
    assert admission, "no snapshot commands were bounded"
    remaining = [t for t, _ in admission]
    assert len(remaining) >= 2, "fewer than two bounded commands recorded"
    # DECREASING remaining after fake-clock advance (TOTAL, not full interval).
    assert all(later < earlier for earlier, later in zip(remaining, remaining[1:]))
    assert remaining[0] <= verifier.execution_timeout
    assert all(t > 0 for t in remaining), "a non-positive budget was granted"


@pytest.mark.asyncio
async def test_p3_phase_exhaustion_refuses_before_another_command(budget_verifier):
    """P3: once the phase deadline passes, the next command is refused."""
    verifier = budget_verifier
    timeouts = _record_commands(verifier)
    context, _ = _admit(verifier)
    original_command = verifier._command

    async def exhaust_after_first(args, timeout):
        # Exhaust the phase while the FIRST command runs: the next admission
        # must see a passed deadline and refuse before running it.
        if not timeouts:
            _advance(verifier, verifier.execution_timeout)
        return await original_command(args, timeout)
    verifier._command = exhaust_after_first

    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(context)
    assert len(timeouts) == 1, "a command ran after phase exhaustion"


@pytest.mark.asyncio
async def test_p3_cleanup_runs_under_one_total_deadline(budget_verifier):
    """P3: cleanup termination+resolve+snapshot share ONE cleanup deadline;
    remaining decreases and never re-opens the full budget mid-phase."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    timeouts = _record_commands(verifier)
    original_command = verifier._command

    async def advancing(args, timeout):
        _advance(verifier, 1.0)
        return await original_command(args, timeout)
    verifier._command = advancing

    await verifier(context)
    cleanup = timeouts[7:14]
    assert len(cleanup) == 7, "cleanup snapshot did not run seven bounded commands"
    remaining = [t for t, _ in cleanup]
    assert all(later < earlier for earlier, later in zip(remaining, remaining[1:]))
    assert all(t <= verifier.cleanup_timeout for t in remaining)
    assert remaining[0] <= verifier.cleanup_timeout


@pytest.mark.asyncio
async def test_p3_retry_cleanup_uses_one_deadline_and_never_proofs(budget_verifier):
    """P3: retry_cleanup runs resolve+terminate+snapshot under ONE cleanup
    deadline with decreasing remaining; a proof is never minted."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    process = verifier._test_state["process"]
    original = process.readline

    async def fail_dns():
        reply = json.loads(await original())
        if reply.get("check") == "dns":
            return json.dumps({"nonce": "foreign", "check": "dns",
                               "passed": True}).encode() + b"\n"
        return json.dumps(reply).encode() + b"\n"
    process.readline = fail_dns
    # The recording seam (REAL zero-arg _snapshot over a canned _command) is
    # installed BEFORE the run so the baseline and the retry snapshot share
    # the same inspection semantics.
    timeouts = _record_commands(verifier)
    original_command = verifier._command

    async def advancing(args, timeout):
        _advance(verifier, 1.0)
        return await original_command(args, timeout)
    verifier._command = advancing

    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(context)
    assert verifier._quarantine

    outcome = await verifier.retry_cleanup()
    assert outcome["proof_recorded"] is False, "retry minted a success proof"
    assert outcome["outcome"] == "cleaned"
    # The retry's seven snapshot commands run under ONE cleanup deadline:
    # each receives the TOTAL remaining, decreasing after every command —
    # never the full budget re-copied per command.
    cleanup = timeouts[7:14]
    assert len(cleanup) == 7, "retry snapshot did not run seven bounded commands"
    remaining = [t for t, _ in cleanup]
    assert all(later < earlier for earlier, later in zip(remaining, remaining[1:]))
    assert all(t <= verifier.cleanup_timeout for t in remaining)
    assert verifier._quarantine == []


@pytest.mark.asyncio
async def test_p3_retry_expiry_holds_references_without_new_budget(budget_verifier):
    """P3: a retry whose deadline expires mid-phase keeps the session held
    with references retained; nothing further is granted within that attempt."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    process = verifier._test_state["process"]
    original = process.readline

    async def fail_dns():
        reply = json.loads(await original())
        if reply.get("check") == "dns":
            return json.dumps({"nonce": "foreign", "check": "dns",
                               "passed": True}).encode() + b"\n"
        return json.dumps(reply).encode() + b"\n"
    process.readline = fail_dns
    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(context)
    assert verifier._quarantine
    session = verifier._quarantine[-1]["session"]
    verifier._snapshot = lambda: psv.ProviderSampleVerifier._snapshot(verifier)

    async def expire_inside(args, timeout):
        # The retry's own cleanup deadline expires while the first command runs.
        _advance(verifier, verifier.cleanup_timeout + 1.0)
        return b"" if args[0] == "netns" else b"[]"
    verifier._command = expire_inside

    outcome = await verifier.retry_cleanup()
    assert outcome["outcome"] == "cleanup_unconfirmed"
    assert outcome["proof_recorded"] is False
    # The held session and its references survive the expired attempt.
    assert verifier._quarantine
    assert verifier._quarantine[-1]["session"] is session
    assert session.work is not None, "expired retry discarded the workspace"
    assert list(verifier.work_directory.iterdir()), "workspace removed under expiry"


@pytest.mark.asyncio
async def test_p3_cleanup_refuses_while_owned_inspection_unresolved(budget_verifier):
    """P3: cleanup never grants while an owned inspection task is pending."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    armed = []

    async def canned_with_pending(args, timeout):
        if args[0] == "netns":
            return b""
        # The first inspection arms a pending owned task that never resolves.
        if not armed:
            task = asyncio.create_task(asyncio.sleep(300))
            verifier._inspections.add(task)
            armed.append(task)
        return b"[]"
    verifier._command = canned_with_pending
    verifier._snapshot = lambda: psv.ProviderSampleVerifier._snapshot(verifier)

    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(context)
    # Cleanup refused while the inspection was pending: session held.
    assert verifier._quarantine
    assert armed and not armed[0].done(), "unresolved inspection was not retained"
    armed[0].cancel()
    await asyncio.gather(*verifier._inspections, return_exceptions=True)


@pytest.mark.asyncio
async def test_p5_cancelled_flag_after_cleanup_revokes_success(budget_verifier):
    """P5: cancelled set during cleanup proof must revoke the grant — the
    fixed revocation error is raised, never a false success."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    proof = verifier._cleanup_proof

    async def cancel_then_prove(session, ctx, permit, deadline):
        ok = await proof(session, ctx, permit, deadline)
        ctx.cancelled.set()  # cancellation lands after FULL cleanup completed
        return ok
    verifier._cleanup_proof = cancel_then_prove

    with pytest.raises(psv.ProviderSampleVerifierError) as exc:
        await verifier(context)
    assert str(exc.value) == "sample_result_revoked"
    # Cleanup already completed: no phantom quarantine, no re-kill, no
    # workspace/lock re-touching.
    assert verifier._quarantine == []
    assert verifier._target is None
    assert list(verifier.work_directory.iterdir()) == []


@pytest.mark.asyncio
async def test_p5_authority_revoked_after_cleanup_revokes_success(budget_verifier):
    """P5: authorized() flipping false during cleanup revokes the grant."""
    verifier = budget_verifier
    state = {"authorized": True}

    def authorized():
        return state["authorized"]
    context, _ = _admit(verifier, _context(authorized=authorized))
    proof = verifier._cleanup_proof

    async def revoke_then_prove(session, ctx, permit, deadline):
        ok = await proof(session, ctx, permit, deadline)
        state["authorized"] = False
        return ok
    verifier._cleanup_proof = revoke_then_prove

    with pytest.raises(psv.ProviderSampleVerifierError) as exc:
        await verifier(context)
    assert str(exc.value) == "sample_result_revoked"
    assert verifier._quarantine == []
    assert verifier._target is None


@pytest.mark.asyncio
async def test_p5_permit_expiry_during_cleanup_revokes_success(budget_verifier):
    """P5: permit expiry during cleanup (wall clock past expires_at) revokes
    the grant; cleanup still completed exactly once."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    proof = verifier._cleanup_proof
    original_wall = verifier._now_wall

    async def expire_then_prove(session, ctx, permit, deadline):
        ok = await proof(session, ctx, permit, deadline)
        # Wall clock jumps past the permit expiry after cleanup completed.
        verifier._now_wall = lambda: original_wall() + 1000.0
        return ok
    verifier._cleanup_proof = expire_then_prove

    with pytest.raises(psv.ProviderSampleVerifierError) as exc:
        await verifier(context)
    assert str(exc.value) == "sample_result_revoked"
    # Cleanup completed: no phantom quarantine, no re-kill, workspace gone.
    assert verifier._quarantine == []
    assert verifier._target is None
    assert list(verifier.work_directory.iterdir()) == []


@pytest.mark.asyncio
async def test_p5_valid_permit_cleanup_outliving_execution_still_succeeds(budget_verifier):
    """P5: with a valid permit, cleanup outliving the execution budget within
    its own independent budget still grants success (cleanup auth-free)."""
    verifier = budget_verifier
    context, _ = _admit(verifier)
    process = verifier._test_state["process"]
    original = process.readline

    async def slow_close():
        reply = await original()
        if b'"closed"' in reply:
            _advance(verifier, verifier.execution_timeout)
        return reply
    process.readline = slow_close
    result = await verifier(context)
    assert result.outcome == "success"
    assert result.cleanup_confirmed is True
    assert verifier._quarantine == []
    assert verifier._target is None
    assert list(verifier.work_directory.iterdir()) == []


# ---------------------------------------------------------------------------
# P6 outcome path: typed child auth rejection -> credentials_rejected, and
# parent-side public_profile classification -> unsupported_profile with zero
# allocations. Genuine RED against the unpatched module (no typed frame
# acceptance, no parent-side profile classification yet).
# ---------------------------------------------------------------------------

def _auth_reply(request, nonce=None, state="auth_rejected"):
    return json.dumps({"nonce": nonce if nonce is not None else request["nonce"],
                       "state": state}).encode() + b"\n"


@pytest.mark.asyncio
async def test_p6_auth_rejected_frame_yields_credentials_rejected(verifier):
    """The exact child auth_rejected frame is accepted ONLY for the current
    nonce; the same independent cleanup proof and authority recheck run before
    the terminal negative is granted."""
    context, holder = _admit(verifier)
    process = verifier._test_state["process"]
    original = process.readline

    async def reject_open():
        request = process.requests[-1]
        if "check" not in request and request.get("close") is not True:
            return _auth_reply(request)
        return await original()
    process.readline = reject_open

    # Record ordering: cleanup must COMPLETE before the result is granted.
    events = []
    proof = verifier._cleanup_proof

    async def recorded(session, ctx, permit, deadline):
        ok = await proof(session, ctx, permit, deadline)
        events.append(("cleanup", ok))
        return ok
    verifier._cleanup_proof = recorded

    result = await verifier(context)

    assert type(result) is SampleResult
    assert result.outcome == "credentials_rejected"
    assert result.cleanup_confirmed is True
    assert result.attempt_id == context.attempt_id
    # The cleanup proof COMPLETED before the grant: the recorded event exists
    # at the moment the result is returned.
    assert events == [("cleanup", True)], \
        "credentials_rejected granted without a completed cleanup proof"
    # Terminal negative: no check/close protocol commands were ever sent.
    kinds = [r.get("check") or ("close" if r.get("close") else "open")
             for r in process.requests]
    assert kinds == ["open"], "protocol commands followed the auth rejection"
    # Cleanup evidence: owned child terminated, workspace removed, no custody.
    assert process.killed or process.returncode is not None
    assert list(verifier.work_directory.iterdir()) == []
    assert verifier._quarantine == []
    assert verifier._target is None


@pytest.mark.asyncio
async def test_p6_auth_rejected_with_revoked_authority_is_never_granted(verifier):
    """Cancellation landing after the completed cleanup proof revokes the
    negative just as it revokes success: fixed error, no phantom quarantine,
    no double close."""
    context, _ = _admit(verifier)
    process = verifier._test_state["process"]
    original = process.readline

    async def reject_open():
        request = process.requests[-1]
        if "check" not in request and request.get("close") is not True:
            return _auth_reply(request)
        return await original()
    process.readline = reject_open
    proof = verifier._cleanup_proof

    async def cancel_then_prove(session, ctx, permit, deadline):
        ok = await proof(session, ctx, permit, deadline)
        ctx.cancelled.set()  # revocation lands after cleanup completed
        return ok
    verifier._cleanup_proof = cancel_then_prove

    with pytest.raises(psv.ProviderSampleVerifierError) as exc:
        await verifier(context)
    assert str(exc.value) == "sample_result_revoked"
    assert verifier._quarantine == []
    assert verifier._target is None
    assert list(verifier.work_directory.iterdir()) == []


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["foreign", "rejected-state", "extra-field"])
async def test_p6_non_conforming_rejection_frames_stay_inconclusive(verifier, kind):
    """Only the EXACT current-nonce auth_rejected frame is a negative; any
    other frame keeps the conservative cleanup fence."""
    context, _ = _admit(verifier)
    process = verifier._test_state["process"]
    original = process.readline

    async def foreign_frame():
        request = process.requests[-1]
        if "check" not in request and request.get("close") is not True:
            if kind == "foreign":
                return _auth_reply(request, nonce="f" * 48)
            if kind == "rejected-state":
                return _auth_reply(request, state="rejected")
            raw = json.loads(_auth_reply(request))
            raw["detail"] = 1
            return json.dumps(raw).encode() + b"\n"
        return await original()
    process.readline = foreign_frame

    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(context)
    # Inconclusive: custody retained, never a credentials_rejected claim.
    assert verifier._quarantine
    kinds = [r.get("check") or ("close" if r.get("close") else "open")
             for r in process.requests]
    assert kinds == ["open"]


@pytest.mark.asyncio
@pytest.mark.parametrize("profile", [
    b"client\n",  # legacy bare fixture: no inline CA at all
    b"client\ndev tun\nremote sample.synthetic.invalid 1198\nauth-user-pass\n",
    b"client\nnot-a-reviewed-directive\n",
])
async def test_p6_unsupported_profile_is_classified_before_any_allocation(
        verifier, profile):
    """Profiles the authoritative public_profile gate cannot admit are
    classified unsupported_profile with NO namespace observation, lock,
    workspace or spawn — never relabeled as a context/credential rejection."""
    context, holder = _admit(verifier, _context(profile=profile))
    result = await verifier(context)
    assert type(result) is SampleResult
    assert result.outcome == "unsupported_profile"
    assert result.cleanup_confirmed is True
    assert result.attempt_id == context.attempt_id
    # Zero allocations: nothing spawned, nothing observed, nothing held.
    assert not verifier._test_state["spawned"]
    assert not verifier._inspections
    assert not any(workspace_children(verifier))
    assert verifier._quarantine == []
    assert verifier._target is None
    assert verifier._phase_deadline is None


@pytest.mark.asyncio
async def test_p6_unsupported_profile_never_masks_context_or_auth_rejection(
        verifier):
    """P6 correction boundary: context/credential TYPE and shape failures keep
    their fixed exceptions; profile ADMISSIBILITY failures (here a denied
    script directive) map to unsupported_profile — never the reverse."""
    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(_context(password="bad\r\npassword"))
    with pytest.raises(psv.ProviderSampleVerifierError):
        await verifier(_context(profile=bytearray(b"client\n")))
    result = await verifier(_context(profile=b"client\nscript-security 2\nup /bin/sh\n"))
    assert type(result) is SampleResult
    assert result.outcome == "unsupported_profile"
    assert result.cleanup_confirmed is True
    assert not verifier._test_state["spawned"]


@pytest.mark.asyncio
async def test_p6_typed_outcomes_reach_real_provider_setup_without_fence(
        workspace, verifier):
    """End-to-end through the REAL ProviderSetup with the synthetic verifier
    seams: a synthetic-library profile without inline CA classifies as
    unsupported_profile before any allocation, and a valid inline-CA profile
    whose child emits the typed auth_rejected frame classifies as
    credentials_rejected — neither trips the cleanup fence, neither can
    complete the draft."""
    from nexus.management.accounts import AccountStore
    from nexus.management.bootstrap import prepare_state
    from nexus.management.configuration import ConfigurationStore
    from nexus.management.provider_setup import ProviderSetupError
    from tests.provider_setup_fixtures import synthetic_factory

    USER = "synthetic-provider-user"
    PASSWORD = "synthetic-provider-password"
    OWNER = "owner"

    state = prepare_state(workspace / "setup-state")
    accounts = AccountStore(ConfigurationStore(state.config_path), state.key_path)
    setup = synthetic_factory(accounts)
    setup.verifier = verifier  # the synthetic-seam ProviderSampleVerifier

    def row(provider="alpha"):
        return next(p for p in setup.snapshot(OWNER)["providers"]
                    if p["id"] == provider)

    # 1. The synthetic library profile has NO inline CA: the authoritative
    #    public_profile gate classifies it unsupported_profile before any
    #    allocation — a typed outcome, not the cleanup fence.
    setup.stage(OWNER, "alpha", row()["revision"], USER, PASSWORD)
    await setup.verify(OWNER, "alpha", row()["revision"], consent=True,
                       authorized=lambda: True)
    assert row()["phase"] == "unsupported_profile"
    assert not row()["can_complete"]
    assert not setup._cleanup_hold
    assert not verifier._test_state["spawned"]
    with pytest.raises(ProviderSetupError):
        setup.complete(OWNER, "alpha", row()["revision"], authorized=lambda: True)

    # 2. A valid inline-CA profile whose child reports the typed rejection
    #    grants credentials_rejected through the same real gates.
    _admit(verifier)
    setup.library.raw = VALID_PROFILE
    setup.stage(OWNER, "alpha", row()["revision"], USER, PASSWORD)
    process = verifier._test_state["process"]
    original = process.readline

    async def reject_open():
        request = process.requests[-1]
        if "check" not in request and request.get("close") is not True:
            return _auth_reply(request)
        return await original()
    process.readline = reject_open

    await setup.verify(OWNER, "alpha", row()["revision"], consent=True,
                       authorized=lambda: True)
    assert row()["phase"] == "credentials_rejected"
    assert not row()["can_complete"]
    assert not setup._cleanup_hold
    assert verifier._quarantine == [] and verifier._target is None
    with pytest.raises(ProviderSetupError):
        setup.complete(OWNER, "alpha", row()["revision"], authorized=lambda: True)


# ---------------------------------------------------------------------------
# P6 correction (coordinator disposition): context validation is split from
# profile ADMISSIBILITY. With a VALID context and authorization, EVERY
# profile-admissibility failure classifies unsupported_profile BEFORE any
# namespace observation, lock, workspace or spawn — preventing an unnecessary
# global ProviderSetup cleanup hold when nothing was allocated. Context
# structure, credential format, cancellation and authorization denials keep
# their fixed exceptions and are checked BEFORE profile classification; they
# are never relabeled. Genuine RED against the un-refactored source.
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
@pytest.mark.parametrize("profile", [
    b"",                                            # empty bytes
    b"client\n\x00\n",                              # NUL byte
    b"client\n\xff\xfe\n",                          # invalid UTF-8
    b"client\n-----BEGIN PRIVATE KEY-----\n",       # private-key marker
    b"client\nscript-security 2\nup /bin/sh\n",     # denied script directive
    b"client\n" + b"a" * (128 * 1024),              # oversize profile
])
async def test_p6_correction_every_profile_admissibility_failure_is_unsupported(
        verifier, profile):
    context, _ = _admit(verifier, _context(profile=profile))
    result = await verifier(context)
    assert type(result) is SampleResult
    assert result.outcome == "unsupported_profile"
    assert result.cleanup_confirmed is True
    assert result.attempt_id == context.attempt_id
    # Zero allocations regardless of which admissibility gate fired.
    assert not verifier._test_state["spawned"]
    assert not verifier._inspections
    assert not list(verifier.work_directory.iterdir())
    assert verifier._quarantine == []
    assert verifier._target is None
    assert verifier._phase_deadline is None


@pytest.mark.asyncio
async def test_p6_correction_auth_denial_precedes_profile_classification(verifier):
    """authorized()=False with an inadmissible profile stays an AUTH denial;
    profile classification never masks it."""
    context, _ = _admit(verifier,
                         _context(profile=b"client\n", authorized=lambda: False))
    with pytest.raises(psv.ProviderSampleVerifierError) as exc:
        await verifier(context)
    assert str(exc.value) == "sample_not_authorized"
    assert not verifier._test_state["spawned"]
    assert verifier._quarantine == []
    assert verifier._target is None
    assert verifier._phase_deadline is None


@pytest.mark.asyncio
async def test_p6_correction_cancelled_precedes_profile_classification(verifier):
    event = asyncio.Event()
    event.set()
    context, _ = _admit(verifier, _context(profile=b"client\n", cancelled=event))
    with pytest.raises(psv.ProviderSampleVerifierError) as exc:
        await verifier(context)
    assert str(exc.value) == "sample_cancelled"
    assert not verifier._test_state["spawned"]
    assert verifier._quarantine == []
    assert verifier._target is None


@pytest.mark.asyncio
@pytest.mark.parametrize("overrides, code", [
    ({"provider_id": ""}, "sample_context_rejected"),
    ({"library_version": "1.0\x07"}, "sample_context_rejected"),
    ({"configuration_revision": "x" * 4097}, "sample_context_rejected"),
    ({"password": ""}, "sample_credentials_rejected"),
    ({"password": "bad\r\npassword"}, "sample_credentials_rejected"),
    ({"profile": bytearray(b"client\n")}, "sample_profile_rejected"),
])
async def test_p6_correction_malformed_context_stays_a_fixed_exception(
        verifier, overrides, code):
    context, _ = _admit(verifier, _context(**overrides))
    with pytest.raises(psv.ProviderSampleVerifierError) as exc:
        await verifier(context)
    assert str(exc.value) == code
    assert not verifier._test_state["spawned"]
    assert verifier._quarantine == []
    assert verifier._target is None
    assert verifier._phase_deadline is None


@pytest.mark.asyncio
async def test_p6_correction_non_sample_context_stays_a_fixed_exception(verifier):
    with pytest.raises(psv.ProviderSampleVerifierError) as exc:
        await verifier(object())
    assert str(exc.value) == "sample_context_rejected"
    assert not verifier._test_state["spawned"]


@pytest.mark.asyncio
async def test_p6_correction_denied_script_profile_never_trips_cleanup_hold(
        workspace, verifier):
    """A real ProviderSetup draft with a denied script directive reaches the
    unsupported_profile phase with NO cleanup hold and no new resources —
    the global fence is not triggered when nothing was allocated."""
    from nexus.management.accounts import AccountStore
    from nexus.management.bootstrap import prepare_state
    from nexus.management.configuration import ConfigurationStore
    from nexus.management.provider_setup import ProviderSetupError
    from tests.provider_setup_fixtures import synthetic_factory

    USER = "synthetic-provider-user"
    PASSWORD = "synthetic-provider-password"
    OWNER = "owner"

    state = prepare_state(workspace / "setup-state-hold")
    accounts = AccountStore(ConfigurationStore(state.config_path), state.key_path)
    setup = synthetic_factory(accounts)
    setup.verifier = verifier

    def row(provider="alpha"):
        return next(p for p in setup.snapshot(OWNER)["providers"]
                    if p["id"] == provider)

    setup.library.raw = b"client\nscript-security 2\nup /bin/sh\n"
    setup.stage(OWNER, "alpha", row()["revision"], USER, PASSWORD)
    await setup.verify(OWNER, "alpha", row()["revision"], consent=True,
                       authorized=lambda: True)
    assert row()["phase"] == "unsupported_profile"
    assert not row()["can_complete"]
    assert not setup._cleanup_hold
    assert not verifier._test_state["spawned"]
    assert verifier._quarantine == [] and verifier._target is None
    with pytest.raises(ProviderSetupError):
        setup.complete(OWNER, "alpha", row()["revision"], authorized=lambda: True)