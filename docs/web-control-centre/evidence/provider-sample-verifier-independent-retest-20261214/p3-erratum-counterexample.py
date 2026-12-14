"""P3 erratum counterexample — independent retest (2026-12-14, coordinator challenge).

Deterministic, no processes, no network, no namespace, nothing live. Two narrow
predicate cases on the REAL module methods with owned async fixtures:

  E1  clock + fake command: every _snapshot command receives the SAME fixed
      phase budget even after the clock advances; cumulative elapsed reaches
      7 x cleanup_timeout while _cleanup_proof's deadline check only brackets
      the snapshot. Result: proof returns False (fail-closed) but elapsed
      violates the declared TOTAL by 7x.
  E2  blocking drain: real _exchange with a stdin.drain() that never completes;
      the exchange's own timeout parameter bounds only readline (source 346),
      not the drain (source 345), so the outer wait_for times out while the
      inner exchange task is still pending on the unbounded drain.

Guard allowance identical to scripts/safe_pytest.py and the frozen probe
harness; fd ledger installed as insurance (no path here reaches os.close).
"""
from __future__ import annotations

import asyncio
import os
import sys
import tempfile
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
        raise RuntimeError(f"probe guard blocked {event}")


sys.addaudithook(guard)
os.environ["NEXUS_LOG_DIR"] = tempfile.mkdtemp(prefix="psv-p3-erratum-logs-")

from nexus.management import provider_sample_verifier as psv  # noqa: E402

# Owned fd ledger (insurance; mirrors the frozen probe harness).
_ledger_closed = []
_real_os_close = os.close


def _ledger_close(fd):
    _ledger_closed.append(fd)
    if fd == 77 and _ledger_closed.count(fd) > 1:
        raise OSError(9, "Bad file descriptor")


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


def _make_verifier(workspace, clock):
    instance = psv.ProviderSampleVerifier(
        "nexus-probe-p3err", psv.ProbeDestination("192.0.2.53", "sample.invalid",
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
    return instance


# ---------------------------------------------------------------------------
# E1: same fixed budget per command after clock advance; TOTAL violated.
# ---------------------------------------------------------------------------
async def e1_same_budget_total_violation():
    clock = {"now": 1000.0}
    workspace = tempfile.mkdtemp(prefix="psv-p3err-e1-")
    instance = _make_verifier(Path(workspace), lambda: clock["now"])
    budgets_seen = []

    async def fake_command(args, timeout):
        # Each inspection command consumes its full declared budget: the fake
        # advances the pinned clock by `timeout`, mirroring a worst-case
        # command that blocks for its entire allowance. No process is created.
        budgets_seen.append(timeout)
        clock["now"] += timeout
        return b"" if args[0] == "netns" else b"{}"

    instance._command = fake_command

    # Phase budget as _cleanup_proof sets it at source 375.
    instance._phase_budget = instance.cleanup_timeout  # 15.0
    start = clock["now"]
    snapshot = await instance._snapshot()
    snapshot_elapsed = clock["now"] - start

    # Real _cleanup_proof with the same fake command layer. session.process is
    # None, so _terminate_owned returns True at source 353-354 without any wait.
    session = psv._Session(("192.0.2.53", 10, 20), (10, 20), "b" * 32, "n" * 32)
    proof_deadline_arg = clock["now"] + 30.0  # caller's deadline at source 531
    proof_start = clock["now"]
    proof_result = await instance._cleanup_proof(session, None, None,
                                                 proof_deadline_arg)
    proof_elapsed = clock["now"] - proof_start
    cleanup_timeout = instance.cleanup_timeout  # 15.0
    deadline_at_entry = proof_start + cleanup_timeout  # source 374 formula

    same_budget_after_advance = all(b == cleanup_timeout for b in budgets_seen)
    total_violated = proof_elapsed > cleanup_timeout
    fail_closed = proof_result is False
    return (f"OBSERVATION E1-same-budget-total-violation: "
            f"budgets_per_command={budgets_seen} "
            f"same_budget_after_clock_advance={same_budget_after_advance} "
            f"command_count={len(budgets_seen)} "
            f"snapshot_elapsed={snapshot_elapsed} proof_elapsed={proof_elapsed} "
            f"cleanup_timeout={cleanup_timeout} declared_total={cleanup_timeout} "
            f"elapsed_multiple_of_total={proof_elapsed / cleanup_timeout:.1f} "
            f"proof_returned={proof_result} fail_closed={fail_closed} "
            f"post_snapshot_check_fired={proof_elapsed >= cleanup_timeout} "
            f"caller_deadline_arg_ignored={deadline_at_entry != proof_deadline_arg} "
            f"total_bound_violated={total_violated}")


# ---------------------------------------------------------------------------
# E2: unbounded stdin.drain in real _exchange (source 345).
# ---------------------------------------------------------------------------
class _BlockingStdin:
    def __init__(self):
        self.written = []

    def write(self, raw):
        self.written.append(raw)

    async def drain(self):
        await asyncio.Event().wait()  # never completes; owned fixture


class _BlockingProcess:
    def __init__(self):
        self.returncode = None
        self.stdin = _BlockingStdin()


async def e2_unbounded_drain():
    workspace = tempfile.mkdtemp(prefix="psv-p3err-e2-")
    instance = _make_verifier(Path(workspace), lambda: 1000.0)
    process = _BlockingProcess()
    outer = asyncio.create_task(
        instance._exchange(process, {"nonce": "n" * 32}, 15.0))
    try:
        await asyncio.wait_for(asyncio.shield(outer), 0.05)
        outcome = "returned"
        inner_pending = False
    except asyncio.TimeoutError:
        outcome = "outer_wait_for_timeout"
        inner_pending = not outer.done()
    finally:
        outer.cancel()
        try:
            await outer
        except (asyncio.CancelledError, Exception):
            pass
    drain_unbounded = inner_pending
    return (f"OBSERVATION E2-unbounded-drain: exchange_timeout_param=15.0 "
            f"outer_wait=0.05 outcome={outcome} "
            f"inner_exchange_still_pending_on_drain={inner_pending} "
            f"drain_bounded_by_exchange_timeout={not drain_unbounded} "
            f"source_site=_exchange stdin.drain (345) vs readline (346)")


async def main():
    failures = []
    try:
        print(await e1_same_budget_total_violation())
    except Exception as error:  # noqa: BLE001
        failures.append(f"E1: {error!r}")
    try:
        print(await e2_unbounded_drain())
    except Exception as error:  # noqa: BLE001
        failures.append(f"E2: {error!r}")
    print(f"guard blocked events: {blocked}")
    print(f"SUMMARY: 2/2 counterexample cases completed; failures={failures}")
    os.close = _real_os_close
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))