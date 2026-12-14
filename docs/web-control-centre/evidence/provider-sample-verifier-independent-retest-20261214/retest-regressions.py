"""Independent retest regressions for the corrected provider_sample_verifier.

Minimal discriminating assertions at the intended correction sites (not just
absence of old signatures), plus the P5 residual-window repro. Synthetic temp
files, fake process, patched OS seams only; offline guard mirrors
scripts/safe_pytest.py. No netns, no OpenVPN, no network, no real credentials.
"""
from __future__ import annotations

import asyncio
import json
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
os.environ["NEXUS_LOG_DIR"] = tempfile.mkdtemp(prefix="psv-retest-logs-")

from nexus.management import provider_sample_verifier as psv  # noqa: E402
from nexus.management.provider_setup import SampleContext  # noqa: E402

# Owned fd ledger (mirrors the frozen probe harness): models the real flock
# descriptor 77; a second close of the same stale integer raises EBADF so a
# double close is observable without touching real descriptors.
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


def _context(**overrides):
    values = dict(provider_id="synthetic-provider", library_version="1.0.0",
                  configuration_revision="c" * 64, attempt_id="attempt-1",
                  username="synthetic-user", password="synthetic-password",
                  profile=b"client\n", cancelled=asyncio.Event(),
                  authorized=lambda: True)
    values.update(overrides)
    return SampleContext(**values)


class _Stdout:
    def __init__(self, owner):
        self._owner = owner

    async def readline(self):
        request = self._owner.requests[-1]
        if request.get("close"):
            self._owner.returncode = 0
            return json.dumps({"nonce": request["nonce"], "state": "closed"}).encode()
        if "check" in request:
            return json.dumps({"nonce": request["nonce"], "check": request["check"],
                               "passed": True}).encode()
        return json.dumps({"nonce": request["nonce"], "state": "ready"}).encode()


class _Stdin:
    def __init__(self, owner):
        self._owner = owner

    def write(self, raw):
        self._owner.requests.append(json.loads(raw))

    async def drain(self):
        pass


class FakeProcess:
    def __init__(self):
        self.returncode = None
        self.pid = 4242
        self.requests = []
        self.stdin = _Stdin(self)
        self.stdout = _Stdout(self)

    def kill(self):
        self.returncode = -9

    async def wait(self):
        return self.returncode


def _make_verifier(workspace):
    instance = psv.ProviderSampleVerifier(
        "nexus-probe-retest", psv.ProbeDestination("192.0.2.53", "sample.invalid",
                                                  "192.0.2.80"),
        permit_provider=lambda target: psv.SamplePermit(
            target=target, namespace_identity=(10, 20), boot_id="b" * 32,
            expires_at=1060.0, authorized=True),
        execution_timeout=30.0, cleanup_timeout=15.0,
        work_directory=workspace, clock=lambda: 1000.0)
    instance._now_wall = lambda: 1000.0
    instance._namespace_identity = lambda: (10, 20)
    instance._boot_identity = lambda: "b" * 32
    instance._lock_namespace = lambda identity: 77
    state = {"snapshot": [[]]}

    async def snapshot():
        return list(state["snapshot"])

    instance._snapshot = snapshot
    instance._test_state = state
    return instance


async def regression_p1_command_inspection_custody():
    """Cancel mid-_command: the inspection task is tracked; cancelling it kills
    its own child (the namespace_probe tracked-task precedent at the site)."""
    workspace = tempfile.mkdtemp(prefix="psv-retest-p1-")
    instance = _make_verifier(Path(workspace))
    children = []

    async def fake_exec(*args, **kwargs):
        child = FakeProcess()

        async def slow_read(_size):
            await asyncio.sleep(3600)
            return b"[]"

        child.stdout = type("_Slow", (), {"read": slow_read})()
        children.append(child)
        return child

    original_exec = psv.asyncio.create_subprocess_exec
    psv.asyncio.create_subprocess_exec = fake_exec
    try:
        outer = asyncio.create_task(instance._command(("link", "show"), 30.0))
        for _ in range(50):
            await asyncio.sleep(0)
            if instance._inspections:
                break
        tracked = len(instance._inspections) == 1
        outer.cancel()
        try:
            await outer
        except asyncio.CancelledError:
            pass
        # The shielded inner task survives the outer cancel (tracked custody);
        # cancelling it exercises the site's own-child kill (source 219-222).
        inner = next(iter(instance._inspections))
        inner.cancel()
        await asyncio.gather(inner, return_exceptions=True)
        killed = children and children[0].returncode is not None
        instance._inspections.clear()
    finally:
        psv.asyncio.create_subprocess_exec = original_exec
    return (f"OBSERVATION R1-command-inspection-custody: tracked_in_inspections={tracked} "
            f"inner_task_cancel_kills_own_child={killed} "
            f"note=shielded tracked task per namespace_probe precedent; outer cancel "
            f"retains custody, inner cancel runs the finally kill (source 219-222)")


def regression_p2_child_guard_discriminating():
    """_child_guard rejects expired permits, out-of-window expiry, non-isolation
    and any boot_id mismatch (missing/malformed = mismatch); accepts valid."""
    boot = "b" * 32
    base = {"expires_at": 1060.0, "boot_id": boot}
    cases = {
        "expired_permits_rejected": psv._child_guard({**base, "expires_at": 999.0},
                                                       True, 1000.0, boot) is False,
        "boundary_now_equals_expiry_rejected": psv._child_guard(
            {**base, "expires_at": 1000.0}, True, 1000.0, boot) is False,
        "future_beyond_window_rejected": psv._child_guard(
            {**base, "expires_at": 1400.0}, True, 1000.0, boot) is False,
        "non_isolation_rejected": psv._child_guard(base, False, 1000.0, boot) is False,
        "boot_mismatch_rejected": psv._child_guard(
            {**base, "boot_id": "c" * 32}, True, 1000.0, boot) is False,
        "missing_boot_id_is_mismatch": psv._child_guard(
            {"expires_at": 1060.0}, True, 1000.0, boot) is False,
        "malformed_boot_id_is_mismatch": psv._child_guard(
            {**base, "boot_id": "not-a-boot-id"}, True, 1000.0, boot) is False,
        "valid_permits_accepted": psv._child_guard(base, True, 1000.0, boot) is True,
    }
    all_ok = all(cases.values())
    return (f"OBSERVATION R2-child-guard-discriminating: all_cases_pass={all_ok} "
            f"cases={sorted(cases)} defect={'yes' if not all_ok else 'no'}")


async def regression_p4_lock_fd_single_close_clear_refs():
    """Workspace cleanup failure holds the lock + fd ref; retry closes exactly
    once and clears the ref."""
    workspace = tempfile.mkdtemp(prefix="psv-retest-p4-")
    instance = _make_verifier(Path(workspace))
    closes = []
    original_release = psv.ProviderSampleVerifier._release_lock

    def spy_release(fd):
        if fd is not None:
            closes.append(fd)
        return original_release(fd)

    instance._release_lock = spy_release
    fake = FakeProcess()
    original_exec = psv.asyncio.create_subprocess_exec
    psv.asyncio.create_subprocess_exec = lambda *a, **k: _coro(fake)

    work_fail = {"count": 0}
    original_tmp = tempfile.TemporaryDirectory

    class FailingCleanup(original_tmp):
        # Transient FS failure: the first cleanup raises (as during the cleanup
        # proof); later calls delegate to the real cleanup so retry_cleanup can
        # finish (mirrors the frozen probe's FailingCleanup).
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._failed_once = False

        def cleanup(self):
            work_fail["count"] += 1
            if work_fail["count"] == 1:
                raise OSError(5, "synthetic input/output error")
            super().cleanup()

    psv.tempfile.TemporaryDirectory = FailingCleanup
    try:
        context = _context()
        try:
            await instance(context)
            disposition = "returned"
        except psv.ProviderSampleVerifierError as error:
            disposition = str(error)
        held = bool(instance._quarantine)
        session = instance._quarantine[-1]["session"] if held else None
        fd_retained = session.lock_fd if session else None
        outcome = await instance.retry_cleanup()
        fd_after = session.lock_fd if session else None
        quarantine_cleared = not instance._quarantine
        target_cleared = instance._target is None
        spawn_task_cleared = instance._spawn_task is None
    finally:
        psv.asyncio.create_subprocess_exec = original_exec
        psv.tempfile.TemporaryDirectory = original_tmp
    single_close = len(closes) == 1 and _ledger_closed.count(77) == 1
    defect = ("yes" if not (single_close and fd_after is None and quarantine_cleared
                            and target_cleared and spawn_task_cleared) else "no")
    return (f"OBSERVATION R4-lock-fd-single-close: disposition={disposition} held={held} "
            f"fd_retained_through_fs_failure={fd_retained} close_attempts={len(closes)} "
            f"fd77_close_attempts={_ledger_closed.count(77)} "
            f"retry_outcome={outcome['outcome']} fd_ref_cleared={fd_after is None} "
            f"quarantine_cleared={quarantine_cleared} target_cleared={target_cleared} "
            f"spawn_task_cleared={spawn_task_cleared} "
            f"defect={defect}")


async def repro_p5_final_grant_missing():
    """P5 residual: cancelled flag set during the cleanup proof -> the verifier
    still returns success (the final grant re-check is missing)."""
    workspace = tempfile.mkdtemp(prefix="psv-retest-p5-")
    instance = _make_verifier(Path(workspace))
    context = _context()
    fake = FakeProcess()
    original_exec = psv.asyncio.create_subprocess_exec
    psv.asyncio.create_subprocess_exec = lambda *a, **k: _coro(fake)
    original_snapshot = instance._snapshot
    snapshot_calls = {"count": 0}

    async def snapshot_with_flip():
        result = await original_snapshot()
        snapshot_calls["count"] += 1
        if snapshot_calls["count"] >= 2:  # the cleanup-proof snapshot call
            context.cancelled.set()  # revocation lands during the cleanup await
        return result

    instance._snapshot = snapshot_with_flip
    try:
        try:
            result = await instance(context)
            granted = (type(result) is psv.SampleResult
                       and result.outcome == "success"
                       and result.cleanup_confirmed is True)
        except psv.ProviderSampleVerifierError:
            granted = False
        flag_set = context.cancelled.is_set()
    finally:
        psv.asyncio.create_subprocess_exec = original_exec
    return (f"OBSERVATION R5-final-grant-missing: success_granted_while_cancelled_set="
            f"{granted and flag_set} flag_set_during_cleanup_await={flag_set} "
            f"note=flag flipped at the cleanup snapshot await; "
            f"the proof completes and SampleResult(success,True) is returned because "
            f"_cleanup_proof carries no phase guard (D3) and no final grant re-check "
            f"exists at source 531-534")


async def _coro(value):
    return value


async def main():
    failures = []
    import traceback
    for name, probe in [
        ("R1", regression_p1_command_inspection_custody),
        ("R2", regression_p2_child_guard_discriminating),
        ("R4", regression_p4_lock_fd_single_close_clear_refs),
        ("R5", repro_p5_final_grant_missing),
    ]:
        try:
            line = await probe() if asyncio.iscoroutinefunction(probe) else probe()
            print(line)
        except Exception as error:
            failures.append(name)
            print(f"OBSERVATION {name}-harness-error: {type(error).__name__}: {error}")
            traceback.print_exc()
    print(f"guard blocked events: {blocked}")
    print(f"SUMMARY: {4 - len(failures)}/4 regressions completed; failures={failures}")
    os.close = _real_os_close
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
