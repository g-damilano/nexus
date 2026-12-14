"""Independent final-pass regressions for module b4708877... — small scope,
deterministic, all fake process/OS seams; offline guard identical to
scripts/safe_pytest.py and the frozen probe harness. No netns, OpenVPN,
network, Docker, SSH or real process syscalls.

T1  real _snapshot/_phase_remaining: decreasing remaining per command against
    one latched absolute deadline; refusal before a command past the deadline;
    cleanup phase latches its OWN independent deadline once (caller's deadline
    argument not re-latched; budget never re-opened mid-phase).
T2  real _exchange with a never-completing drain: bounded by the exchange's
    OWN timeout parameter (TimeoutError inside the window). Documents the old
    E2 measurement limitation (0.05-outer vs 15-inner showed pending but did
    not prove a total bound; the parameter itself must be the bound).
T3  post-cleanup revocation (cancelled / authorized / permit expiry):
    sample_result_revoked raised, never a success SampleResult; cleanup
    completed exactly once — no phantom quarantine, lock fd closed exactly
    once (ledger delta), workspace removed.
T4  execution-phase expiry during close with a valid permit: cleanup runs under
    its independent budget and still grants success.
T5  P1: cancel mid-pending-spawn retains custody; retry_cleanup resolves the
    late child and releases; no success proof ever.
"""
from __future__ import annotations

import asyncio
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

blocked: list[str] = []


def guard(event: str, _args) -> None:
    # Identical narrow allowance to the frozen probe harness and
    # scripts/safe_pytest.py: only asyncio's internal self-wakeup
    # socketpair frames on Windows loopback.
    if os.name == "nt" and event in {"socket.bind", "socket.connect"}:
        import socket
        from asyncio import selector_events
        from asyncio import proactor_events
        loop_pair_codes = {selector_events.BaseSelectorEventLoop._make_self_pipe.__code__}
        loop_pair_codes.add(proactor_events.BaseProactorEventLoop._make_self_pipe.__code__)
        pair_code = getattr(socket.socketpair, "__code__", None)
        frame = sys._getframe(1)
        if frame.f_code is pair_code and frame.f_back is not None \
                and frame.f_back.f_code in loop_pair_codes:
            local = frame.f_locals
            sock, address = _args
            allowed = ((sock is local.get("lsock") and address == (local.get("host"), 0))
                       if event == "socket.bind"
                       else (sock is local.get("csock")
                             and address == (local.get("addr"), local.get("port"))))
            if allowed and address[0] in {"127.0.0.1", "::1"}:
                return
    if event in {"socket.connect", "socket.bind", "socket.getaddrinfo",
                 "socket.gethostbyname", "socket.gethostbyaddr", "socket.sendto",
                 "subprocess.Popen", "os.system", "os.posix_spawn"}:
        blocked.append(event)
        raise RuntimeError(f"guard blocked {event}")


sys.addaudithook(guard)
os.environ["NEXUS_LOG_DIR"] = tempfile.mkdtemp(prefix="psv-final-logs-")

from nexus.management import provider_sample_verifier as psv  # noqa: E402
from nexus.management.provider_setup import SampleContext, SampleResult  # noqa: E402

# Owned fd ledger (mirrors the frozen probe harness): models flock fd 77.
_ledger: list[int] = []
_real_close = os.close


def _ledger_close(fd):
    _ledger.append(fd)


os.close = _ledger_close


class _FlockShim:
    LOCK_EX = 2
    LOCK_NB = 4
    LOCK_UN = 8

    @staticmethod
    def flock(fd, op):
        return None


if "fcntl" not in sys.modules:
    sys.modules["fcntl"] = _FlockShim

# Fake killpg: never a real signal syscall; records and marks fake children.
_killpg_calls: list[tuple[int, int]] = []
_fake_processes: list = []


def _fake_killpg(pid, sig):
    _killpg_calls.append((pid, sig))
    for proc in _fake_processes:
        if getattr(proc, "pid", None) == pid and proc.returncode is None:
            proc.returncode = -9


os.killpg = _fake_killpg


class FakeClock:
    def __init__(self, start=1000.0):
        self.now = start

    def __call__(self):
        return self.now


def make_verifier(clock, workspace=None):
    workspace = Path(workspace or tempfile.mkdtemp(prefix="psv-final-work-"))
    instance = psv.ProviderSampleVerifier(
        "nexus-probe-final", psv.ProbeDestination("192.0.2.53", "sample.invalid",
                                                 "192.0.2.80"),
        permit_provider=lambda target: psv.SamplePermit(
            target=target, namespace_identity=(10, 20), boot_id="b" * 32,
            expires_at=1060.0, authorized=True),
        execution_timeout=30.0, cleanup_timeout=15.0,
        work_directory=workspace, clock=clock)
    instance._now_wall = lambda: 1000.0
    instance._namespace_identity = lambda: (10, 20)
    instance._boot_identity = lambda: "b" * 32
    instance._lock_namespace = lambda identity: 77
    instance._observed_identity = (10, 20)
    instance._observed_boot_id = "b" * 32
    # Stable synthetic snapshot (the oracle fixture's pattern): T1/T1b exercise
    # the REAL _snapshot with a fake _command; flow tests use this stable seam.
    async def snapshot():
        return [[], [], [], [], [], []]
    instance._snapshot = snapshot
    return instance, workspace


# ---------------------------------------------------------------------------
# T1 — TOTAL remaining per command; one latched deadline; refusal past it.
# ---------------------------------------------------------------------------
async def t1_cleanup_total(clock):
    instance, _ = make_verifier(clock)
    # Exercise the REAL _snapshot/_phase_remaining with a fake _command
    # (the oracle _record_commands pattern).
    instance._snapshot = lambda: psv.ProviderSampleVerifier._snapshot(instance)
    budgets = []

    async def canned(args, timeout):
        budgets.append(timeout)
        clock.now += 1.0  # each command consumes one second
        return b"" if args[0] == "netns" else b"[]"

    instance._command = canned
    session = psv._Session(object(), (10, 20), "b" * 32, "n" * 32)
    session.process = None
    session.work = None
    session.lock_fd = 77
    session.baseline = [[], [], [], [], [], []]  # six empty JSON arrays
    entry = clock.now
    caller_deadline = entry + 99.0
    ledger_before = len(_ledger)
    proof = await instance._cleanup_proof(session, None, None, entry + 99.0)
    cleanup_latched = instance._phase_deadline
    decreasing = all(b < a for a, b in zip(budgets, budgets[1:]))
    return (f"OBSERVATION T1-cleanup-total: proof_returned={proof} "
            f"cleanup_budgets={budgets} count={len(budgets)} "
            f"decreasing={decreasing} all_within_15={all(b <= 15.0 for b in budgets)} "
            f"latched_once_at_entry_plus_15={cleanup_latched == entry + 15.0} "
            f"caller_deadline_not_relatched={cleanup_latched != entry + 99.0} "
            f"lock_fd_77_closed_once={_ledger[ledger_before:].count(77) == 1} "
            f"proof_not_minted_by_retry_path=n/a")


async def t1b_execution_decreasing_and_refusal(clock):
    instance, _ = make_verifier(clock)
    instance._snapshot = lambda: psv.ProviderSampleVerifier._snapshot(instance)
    budgets = []

    async def canned(args, timeout):
        budgets.append(timeout)
        clock.now += 1.0
        return b"" if args[0] == "netns" else b"[]"

    instance._command = canned
    instance._phase_budget = 30.0
    instance._phase_deadline = clock.now + 30.0  # mirrors __call__ line 575
    await instance._snapshot()
    execution = list(budgets)
    decreasing = all(b < a for a, b in zip(execution, execution[1:]))
    # Deadline already passed: refusal BEFORE any command runs.
    budgets.clear()
    instance._phase_deadline = clock.now - 1.0
    refused = None
    try:
        await instance._snapshot()
    except psv.ProviderSampleVerifierError as error:
        refused = str(error)
    refusal_before_command = refused == "sample_phase_timeout" and budgets == []
    return (f"OBSERVATION T1b-execution-decreasing: budgets={execution} "
            f"count={len(execution)} decreasing={decreasing} "
            f"all_within_30={all(b <= 30.0 for b in execution)} "
            f"past_deadline_refusal={refused} refusal_before_any_command={refusal_before_command}")


# ---------------------------------------------------------------------------
# T2 — bounded drain: the exchange's OWN parameter bounds write+drain+read.
# ---------------------------------------------------------------------------
class NeverStdin:
    def __init__(self):
        self.written = []

    def write(self, raw):
        self.written.append(raw)

    async def drain(self):
        await asyncio.Event().wait()  # never completes; owned fixture


class NeverProcess:
    def __init__(self):
        self.returncode = None
        self.stdin = NeverStdin()


async def t2_bounded_drain():
    instance, _ = make_verifier(FakeClock(1000.0))
    process = NeverProcess()
    param = 0.05
    started = time.monotonic()
    try:
        await asyncio.wait_for(instance._exchange(process, {"nonce": "n"}, param), 2.0)
        outcome = "returned"
    except asyncio.TimeoutError:
        outcome = "timeout"
    except Exception as error:
        outcome = f"error:{error!r}"
    elapsed = time.monotonic() - started
    bounded = outcome == "timeout" and elapsed < 1.0
    return (f"OBSERVATION T2-bounded-drain: exchange_param={param} outcome={outcome} "
            f"elapsed={elapsed:.3f} drain_bounded_by_own_param={bounded} "
            f"limitation=old-E2 (0.05 outer vs 15 inner) showed pending but proved no total "
            f"bound; this proves the parameter itself bounds write+drain+read (384-395)")


# ---------------------------------------------------------------------------
# Fake child process for full __call__ runs (T3/T4/T5).
# ---------------------------------------------------------------------------
class FakeProcess:
    def __init__(self, on_close=None):
        self.returncode = None
        self.pid = 4242
        self.killed = False
        self.requests = []
        self._on_close = on_close
        self.stdin = self
        self.stdout = self
        _fake_processes.append(self)

    def write(self, raw):
        import json
        self.requests.append(json.loads(raw))

    async def drain(self):
        pass

    async def readline(self):
        import json
        request = self.requests[-1]
        if request.get("close") is True:
            self.returncode = 0
            if self._on_close:
                self._on_close()
            return json.dumps({"nonce": request["nonce"], "state": "closed"}).encode() + b"\n"
        if "check" in request:
            return json.dumps({"nonce": request["nonce"], "check": request["check"],
                               "passed": True}).encode() + b"\n"
        return json.dumps({"nonce": request["nonce"], "state": "ready"}).encode() + b"\n"

    async def wait(self):
        return self.returncode


def make_context(cancelled=None, authorized=None):
    return SampleContext(
        provider_id="synthetic-provider", library_version="1.0.0",
        configuration_revision="c" * 64, attempt_id="attempt-1",
        username="synthetic-user", password="SYNTHETIC-SECRET",
        profile=b"client\n", cancelled=cancelled or asyncio.Event(),
        authorized=authorized or (lambda: True))


async def run_with_fake_spawn(instance, process, context):
    import nexus.management.provider_sample_verifier as mod
    real_create = mod.asyncio.create_subprocess_exec

    async def spawn(*args, **kwargs):
        return process

    mod.asyncio.create_subprocess_exec = spawn
    try:
        return await instance(context)
    finally:
        mod.asyncio.create_subprocess_exec = real_create


# ---------------------------------------------------------------------------
# T3 — post-cleanup revocation: cancelled / authorized / permit expiry.
# ---------------------------------------------------------------------------
async def t3_revocation(kind, clock):
    instance, workspace = make_verifier(clock)
    process = FakeProcess()
    real_proof = instance._cleanup_proof
    flip = {"authorized": True}

    async def flip_then_prove(session, ctx, permit, deadline):
        ok = await real_proof(session, ctx, permit, deadline)
        if kind == "cancelled":
            ctx.cancelled.set()
        elif kind == "authorized":
            flip["authorized"] = False
        elif kind == "permit":
            instance._now_wall = lambda: 2100.0  # wall clock past permit expiry
        return ok

    instance._cleanup_proof = flip_then_prove
    context = make_context(
        authorized=(lambda: flip["authorized"]) if kind == "authorized" else None)
    ledger_before = len(_ledger)
    revoked_error = None
    result = None
    try:
        result = await run_with_fake_spawn(instance, process, context)
    except psv.ProviderSampleVerifierError as error:
        revoked_error = str(error)
    closes_77 = _ledger[ledger_before:].count(77)
    return (f"OBSERVATION T3-{kind}: revoked_error={revoked_error} "
            f"success_result={'YES' if result is not None else 'no'} "
            f"quarantine_empty={instance._quarantine == []} "
            f"target_cleared={instance._target is None} "
            f"lock_fd_77_close_count={closes_77} "
            f"workspace_gone={not list(workspace.iterdir())}")


# ---------------------------------------------------------------------------
# T4 — execution-phase expiry during close; independent cleanup budget.
# ---------------------------------------------------------------------------
async def t4_cleanup_after_execution_expiry(clock):
    instance, workspace = make_verifier(clock)
    close_time = {}

    def on_close():
        clock.now += 30.0  # execution phase expires while the close runs
        close_time["at"] = clock.now

    process = FakeProcess(on_close=on_close)
    result = await run_with_fake_spawn(instance, process, make_context())
    success = (type(result) is SampleResult and result.outcome == "success"
               and result.cleanup_confirmed is True)
    # The cleanup deadline must be latched at the POST-EXPIRY clock + 15:
    # execution expiry mid-close never blocks or re-opens the cleanup budget.
    cleanup_deadline = instance._phase_deadline
    own_budget = cleanup_deadline == close_time["at"] + 15.0
    return (f"OBSERVATION T4-cleanup-after-execution-expiry: success={success} "
            f"cleanup_confirmed={getattr(result, 'cleanup_confirmed', None)} "
            f"quarantine_empty={instance._quarantine == []} "
            f"cleanup_latched_at_post_expiry_clock_plus_15={own_budget}")


# ---------------------------------------------------------------------------
# T5 — P1: cancel mid-pending-spawn retains custody; retry resolves, no proof.
# ---------------------------------------------------------------------------
async def t5_cancel_pending_spawn(clock):
    instance, workspace = make_verifier(clock)
    gate = asyncio.Event()
    process = FakeProcess()
    import nexus.management.provider_sample_verifier as mod
    real_create = mod.asyncio.create_subprocess_exec

    async def slow_spawn(*args, **kwargs):
        await gate.wait()
        return process

    mod.asyncio.create_subprocess_exec = slow_spawn
    task = asyncio.create_task(instance(make_context()))
    for _ in range(200):
        await asyncio.sleep(0)
        if instance._spawn_task is not None:
            break
    pending_at_cancel = instance._spawn_task is not None and not instance._spawn_task.done()
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    retained = bool(instance._quarantine) and instance._target is not None
    session = instance._quarantine[-1]["session"] if instance._quarantine else None
    refs_intact = (session is not None and session.spawn_task is instance._spawn_task
                   and session.work is not None)
    gate.set()
    outcome = await instance.retry_cleanup()
    resolved = (outcome["outcome"] == "cleaned" and outcome["proof_recorded"] is False
                and instance._quarantine == [])
    mod.asyncio.create_subprocess_exec = real_create
    return (f"OBSERVATION T5-cancel-mid-spawn: pending_at_cancel={pending_at_cancel} "
            f"custody_retained={retained} session_refs_intact={refs_intact} "
            f"retry_outcome={outcome['outcome']} proof_recorded={outcome['proof_recorded']} "
            f"resolved_and_released={resolved} workspace_gone={not list(workspace.iterdir())}")


async def main():
    failures = []
    clock = FakeClock(1000.0)
    cases = (t1_cleanup_total(clock), t1b_execution_decreasing_and_refusal(clock),
             t2_bounded_drain(), t3_revocation("cancelled", clock),
             t3_revocation("authorized", clock), t3_revocation("permit", clock),
             t4_cleanup_after_execution_expiry(clock),
             t5_cancel_pending_spawn(clock))
    for coro in cases:
        try:
            print(await coro)
        except Exception as error:  # noqa: BLE001
            failures.append(f"{coro.__name__}: {error!r}")
    print(f"killpg fake calls: {_killpg_calls}")
    print(f"guard blocked events: {blocked}")
    print(f"SUMMARY: {len(cases)} regressions, failures={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))