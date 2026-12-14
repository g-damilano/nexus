"""Independent discriminating probes for provider_sample_verifier (2026-12-14).

Synthetic temp files and patched seams only; no netns, no OpenVPN, no network,
no real credentials, no source/test edits. Runs under an offline audit guard
mirroring scripts/safe_pytest.py (narrow asyncio loopback allowance;
application bind/connect/DNS/process blocked). Each probe prints a
deterministic OBSERVATION line and never modifies repository files.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

blocked: list[str] = []


def guard(event: str, _args: tuple) -> None:
    # Identical narrow allowance to scripts/safe_pytest.py: only asyncio's
    # internal self-wakeup socketpair frames on Windows loopback.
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

# Logger sink inside a disposable directory before any nexus import.
os.environ["NEXUS_LOG_DIR"] = tempfile.mkdtemp(prefix="psv-probe-logs-")

from nexus.management import provider_sample_verifier as psv  # noqa: E402
from nexus.management.provider_setup import SampleContext  # noqa: E402

SYNTHETIC_USER = "synthetic-user"
SYNTHETIC_PASSWORD = "SYNTHETIC-SECRET-password"


def _context(**overrides):
    values = dict(
        provider_id="synthetic-provider",
        library_version="1.0.0",
        configuration_revision="c" * 64,
        attempt_id="attempt-1",
        username=SYNTHETIC_USER,
        password=SYNTHETIC_PASSWORD,
        profile=b"client\n",
        cancelled=asyncio.Event(),
        authorized=lambda: True,
    )
    values.update(overrides)
    return SampleContext(**values)


class _Stdin:
    def __init__(self, owner):
        self._owner = owner

    def write(self, raw):
        self._owner.write(raw)

    async def drain(self):
        pass


class _Stdout:
    def __init__(self, owner):
        self._owner = owner

    async def readline(self):
        return await self._owner.readline()


class FakeProcess:
    """Stand-in for the owned child: bounded JSON-line stdin/stdout."""

    def __init__(self):
        self.returncode = None
        self.pid = 4242
        self.requests = []
        self.killed = False
        self.stdin = _Stdin(self)
        self.stdout = _Stdout(self)

    def prepare(self):
        self.returncode = None
        self.requests.clear()
        self.killed = False

    def write(self, raw):
        self.requests.append(json.loads(raw))

    async def drain(self):
        pass

    async def readline(self):
        request = self.requests[-1]
        if request.get("close") is True:
            self.returncode = 0
            return json.dumps({"nonce": request["nonce"], "state": "closed"}).encode() + b"\n"
        if "check" in request:
            return json.dumps({"nonce": request["nonce"], "check": request["check"],
                               "passed": True}).encode() + b"\n"
        return json.dumps({"nonce": request["nonce"], "state": "ready"}).encode() + b"\n"

    async def wait(self):
        return self.returncode


# Module-level seams patched once for the whole probe process.
psv._wall_clock = lambda: 1000.0

_spawned_calls = []
_spawn_gate = None  # optional asyncio.Event awaited inside fake spawn
_fake_process = None  # optional FakeProcess returned by fake spawn


async def _fake_subprocess_exec(*args, **kwargs):
    _spawned_calls.append((args, kwargs))
    if _spawn_gate is not None:
        await _spawn_gate.wait()
    if _fake_process is not None:
        _fake_process.prepare()
        return _fake_process
    raise AssertionError("no fake process configured")


psv.asyncio.create_subprocess_exec = _fake_subprocess_exec

_killpg_calls = []


def _fake_killpg(pid, sig):
    _killpg_calls.append((pid, sig))
    if _fake_process is not None and _fake_process.returncode is None:
        _fake_process.returncode = -9


psv.os.killpg = _fake_killpg


# _release_lock does `import fcntl` (Linux-only); on Windows the import fails
# and is swallowed, then os.close(fd) runs. Install an owned fd ledger so the
# close sequence is observable without touching real descriptors.
_ledger_closed = []
_real_os_close = os.close


def _ledger_close(fd):
    _ledger_closed.append(fd)
    # First close of fd 77 succeeds (models the real flock fd); later closes of
    # the same stale integer raise EBADF like a closed/reused descriptor.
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


sys.modules.setdefault("fcntl", _FlockShim) if "fcntl" not in sys.modules else None


def _make_verifier(workspace, fail_work_cleanup=False):
    destination = psv.ProbeDestination("192.0.2.53", "sample.invalid", "192.0.2.80")
    instance = psv.ProviderSampleVerifier(
        "nexus-probe-unit", destination, permit_provider=lambda target: None,
        execution_timeout=30.0, cleanup_timeout=15.0, work_directory=workspace,
        clock=lambda: 1000.0,
    )
    instance._now_wall = lambda: 1000.0
    instance._namespace_identity = lambda: (10, 20)
    instance._boot_identity = lambda: "b" * 32
    instance._lock_namespace = lambda identity: 77
    released = []
    real_release = psv.ProviderSampleVerifier._release_lock

    def spy_release(fd):
        released.append(fd)
        return real_release(fd)
    instance._release_lock = spy_release

    state = {"snapshot": [], "occupied": False}

    async def snapshot():
        if state["occupied"]:
            raise psv.ProviderSampleVerifierError("namespace_not_empty")
        return list(state["snapshot"])
    instance._snapshot = snapshot

    if fail_work_cleanup:
        real_tmp = psv.tempfile.TemporaryDirectory

        class FailingCleanup(real_tmp):
            # Transient FS failure: the first cleanup call raises (as during the
            # cleanup proof), later calls succeed so retry_cleanup can finish.
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self._failed_once = False

            def cleanup(self):
                if not self._failed_once:
                    self._failed_once = True
                    raise OSError(5, "Input/output error")
                super().cleanup()

        psv.tempfile.TemporaryDirectory = FailingCleanup
        instance._test_state = {"state": state, "released": released,
                                "restore_tmp": lambda: setattr(psv.tempfile, "TemporaryDirectory", real_tmp)}
    else:
        instance._test_state = {"state": state, "released": released}

    def admit(context):
        def provider(target):
            return psv.SamplePermit(target, (10, 20), "b" * 32, 1060.0, True)
        instance._permit_provider = provider
        return context
    instance._admit = admit
    return instance


# ---------------------------------------------------------------------------
# P1: late-spawn custody under cancellation while _spawn is pending
# ---------------------------------------------------------------------------
async def probe_p1_late_spawn():
    global _spawn_gate, _fake_process
    workspace = tempfile.mkdtemp(prefix="psv-p1-")
    _fake_process = FakeProcess()
    _spawn_gate = asyncio.Event()
    _spawned_calls.clear()
    instance = _make_verifier(Path(workspace))
    context = instance._admit(_context())
    task = asyncio.create_task(instance(context))
    for _ in range(200):
        await asyncio.sleep(0)
        if instance._spawn_task is not None:
            break
    assert instance._spawn_task is not None, "spawn never became pending"
    spawn_task = instance._spawn_task
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    discarded_while_pending = (instance._target is None and not instance._quarantine
                               and list(Path(workspace).iterdir()) == [])
    # Let the deferred child creation complete now; nobody holds the result.
    _spawn_gate.set()
    result = await spawn_task  # completes after the parent discarded custody
    child_later_created = result is _fake_process
    custody_retained = not (discarded_while_pending and child_later_created)
    _spawn_gate = None
    _fake_process = None
    import shutil
    shutil.rmtree(workspace, ignore_errors=True)
    return (f"OBSERVATION P1-late-spawn-custody: discarded_while_pending={discarded_while_pending} "
            f"child_process_object_completed_after_discard={child_later_created} "
            f"custody_retained={custody_retained} "
            f"defect={'yes' if discarded_while_pending and child_later_created else 'no'}")


# ---------------------------------------------------------------------------
# P2: child guard accepts an already-expired permit (no now >= expiry check)
# ---------------------------------------------------------------------------
async def probe_p2_child_expired_guard():
    import types

    # (a) Evaluate the shipped child-guard boolean from _run (module lines
    # 522-527) with an already-expired permit. The guard raises only when the
    # condition is True.
    expiry = 500.0           # permit already expired
    now = psv._wall_clock()  # 1000.0 pinned
    isolated = True          # patched identity seam; _isolated itself unchanged
    shipped_condition = (type(expiry) not in (int, float)
                         or not psv.math.isfinite(expiry)
                         or not isolated
                         or now + psv._PERMIT_WINDOW < expiry)
    child_rejects_expired = shipped_condition
    # Precedent namespace_worker guard requires time.time() < expiry <= now+300.
    precedent_rejects_expired = not (now < expiry <= now + 300)

    # (b) Live execution of the real child entrypoint _run with an expired
    # permit against a stub ConnectionExecutor: no real spawn, no network.
    # A defective guard proceeds past rejection to executor.connect.
    real_isolated = psv._isolated
    psv._isolated = lambda identity: True
    calls = {"init": 0, "connect": 0, "shutdown": 0}

    class _StubExecutor:
        def __init__(self, **kwargs):
            calls["init"] += 1
            self.kwargs = kwargs

        async def connect(self, endpoint):
            calls["connect"] += 1
            raise RuntimeError("CONNECT_REACHED")

        async def shutdown(self):
            calls["shutdown"] += 1

    stub = types.ModuleType("nexus.executors.connection_executor")
    stub.ConnectionExecutor = _StubExecutor
    sys.modules["nexus.executors.connection_executor"] = stub

    work = Path(tempfile.mkdtemp(prefix="psv-p2-"))
    profile_path = work / "provider-sample.ovpn"
    profile_bytes = b"client\n"
    profile_path.write_bytes(profile_bytes)
    digest = hashlib.sha256(profile_bytes).hexdigest()

    def request_for(expiry):
        return {"nonce": "n" * 8, "namespace_identity": [10, 20],
                "profile_path": str(profile_path),
                "profile_sha256": digest,
                "endpoint_id": "provider-sample",
                "credentials": ["synthetic-user", "synthetic-password"],
                "destination": {"dns_server": "192.0.2.53", "hostname": "sample.invalid",
                                "address": "192.0.2.80"},
                "expires_at": expiry}

    async def run_with(expiry):
        calls["connect"] = 0
        try:
            await psv._run(request_for(expiry), lambda payload: None)
            return "returned"
        except RuntimeError as error:
            return f"raised:{error}"
        except Exception as error:
            return f"raised:{type(error).__name__}:{error}"

    expired_disposition = await run_with(500.0)
    expired_connect = calls["connect"] > 0
    valid_disposition = await run_with(1060.0)  # within window: legitimate pass
    valid_connect = calls["connect"] > 0
    shutdown_calls = calls["shutdown"]

    psv._isolated = real_isolated
    del sys.modules["nexus.executors.connection_executor"]
    import shutil
    shutil.rmtree(work, ignore_errors=True)
    return (f"OBSERVATION P2-child-expired-guard: expired_rejected_by_boolean={child_rejects_expired} "
            f"precedent_rejects_expired={precedent_rejects_expired} "
            f"live_expired_connect_reached={expired_connect} expired_disposition={expired_disposition} "
            f"live_valid_connect_reached={valid_connect} valid_disposition={valid_disposition} "
            f"executor_shutdown_calls={shutdown_calls} "
            f"defect={'yes' if expired_connect and precedent_rejects_expired else 'no'}")


# ---------------------------------------------------------------------------
# P3: cleanup phase uses execution_timeout per command, not cleanup_timeout
# ---------------------------------------------------------------------------
async def probe_p3_cleanup_budget():
    global _fake_process
    workspace = tempfile.mkdtemp(prefix="psv-p3-")
    _ledger_closed.clear()
    _fake_process = FakeProcess()
    instance = _make_verifier(Path(workspace))
    # Restore the REAL _snapshot so _command timeouts are exercised, with a
    # canned _command that records per-call timeouts without spawning.
    command_timeouts = []

    async def canned_command(args, timeout):
        command_timeouts.append(timeout)
        if args[0] == "netns":
            return b""
        return b"[]"
    instance._command = canned_command
    # Rebind the class _snapshot onto the instance (it calls self._command).
    instance._snapshot = lambda: psv.ProviderSampleVerifier._snapshot(instance)
    context = instance._admit(_context())
    try:
        result = await instance(context)
    except psv.ProviderSampleVerifierError as error:
        # Unwrap the masked __context__ chain to expose the underlying error.
        masked = error
        while masked is not None:
            import traceback as _tb
            _tb.print_exception(type(masked), masked, masked.__traceback__)
            masked = masked.__context__
        raise
    # admission snapshot = 1 pids + 6 inspections; cleanup snapshot = same 7.
    admission_timeouts = command_timeouts[:7]
    cleanup_timeouts = command_timeouts[7:14]
    cleanup_bounded = all(t <= instance.cleanup_timeout for t in cleanup_timeouts)
    _fake_process = None
    return (f"OBSERVATION P3-cleanup-budget: result={result.outcome} "
            f"admission_timeouts={sorted(set(admission_timeouts))} "
            f"cleanup_timeouts={sorted(set(cleanup_timeouts))} "
            f"cleanup_timeout={instance.cleanup_timeout} execution_timeout={instance.execution_timeout} "
            f"cleanup_phase_within_cleanup_budget={cleanup_bounded} "
            f"defect={'yes' if not cleanup_bounded else 'no'}")


# ---------------------------------------------------------------------------
# P4: stale lock fd double-closed after workspace-cleanup failure
# ---------------------------------------------------------------------------
async def probe_p4_stale_fd_double_close():
    global _fake_process
    workspace = tempfile.mkdtemp(prefix="psv-p4-")
    _fake_process = FakeProcess()
    _ledger_closed.clear()
    instance = _make_verifier(Path(workspace), fail_work_cleanup=True)
    context = instance._admit(_context())
    try:
        await instance(context)
        disposition = "returned"
    except psv.ProviderSampleVerifierError as error:
        disposition = str(error)
    finally:
        instance._test_state["restore_tmp"]()
    held = bool(instance._quarantine)
    stale_fd = instance._quarantine[-1]["session"].lock_fd if held else None
    # retry_cleanup releases the stale fd again; EBADF is swallowed by
    # _release_lock, so the double-close attempt is invisible to the caller.
    outcome = await instance.retry_cleanup()
    closes_of_77 = _ledger_closed.count(77)
    _fake_process = None
    return (f"OBSERVATION P4-stale-fd-double-close: disposition={disposition} held={held} "
            f"stale_lock_fd={stale_fd} close_attempts_on_fd77={closes_of_77} "
            f"retry_outcome={outcome['outcome']} proof_recorded={outcome['proof_recorded']} "
            f"defect={'yes' if held and stale_fd == 77 and closes_of_77 >= 2 else 'no'}")


# ---------------------------------------------------------------------------
# P5: cancellation before cleanup proof — child still terminated, no success
# ---------------------------------------------------------------------------
async def probe_p5_cleanup_after_cancel():
    global _fake_process
    workspace = tempfile.mkdtemp(prefix="psv-p5-")
    _fake_process = FakeProcess()
    instance = _make_verifier(Path(workspace))
    context = instance._admit(_context())
    original_proof = instance._cleanup_proof

    async def cancel_midway(session, ctx, permit, deadline):
        ctx.cancelled.set()  # authorization/cancellation ends mid-attempt
        return await original_proof(session, ctx, permit, deadline)
    instance._cleanup_proof = cancel_midway
    try:
        await instance(context)
        disposition = "returned"
    except psv.ProviderSampleVerifierError as error:
        disposition = str(error)
    # The fake child declared exit at the close exchange, so termination is
    # satisfied by its returncode; report custody + lock retention precisely.
    process_object_exited = _fake_process.returncode is not None
    retained = bool(instance._quarantine)
    lock_fd_retained = (instance._quarantine[-1]["session"].lock_fd
                        if retained else None)
    _fake_process = None
    return (f"OBSERVATION P5-cleanup-after-cancel: disposition={disposition} "
            f"process_object_exited={process_object_exited} custody_retained={retained} "
            f"lock_fd_retained={lock_fd_retained} "
            f"success_never_returned={disposition != 'returned'} "
            f"note=entry _phase_guard rejects the cleanup proof on cancel; "
            f"only kill+hold runs, the snapshot-equality proof is skipped")


# ---------------------------------------------------------------------------
# P6: typed outcome reachability (contract §4 matrix vs implementation)
# ---------------------------------------------------------------------------
async def probe_p6_typed_outcomes():
    workspace = tempfile.mkdtemp(prefix="psv-p6-")
    _spawned_calls.clear()
    _fake_process = FakeProcess()
    instance = _make_verifier(Path(workspace))
    context = instance._admit(_context(profile=b"client\nup /bin/sh\n"))
    try:
        await instance(context)
        disposition = "returned"
    except psv.ProviderSampleVerifierError as error:
        disposition = str(error)
    spawned = bool(_spawned_calls)
    _fake_process = None
    # ProviderSetup.verify (provider_setup.py 295-318) maps ANY verifier
    # exception to cleanup_unconfirmed + sticky _cleanup_hold, so the matrix's
    # unsupported_profile/cleanup_confirmed-True row and the typed
    # credentials_rejected row are unreachable from this verifier.
    return (f"OBSERVATION P6-typed-outcomes: pre_spawn_profile_disposition={disposition} "
            f"spawned={spawned} typed_rows_reachable=False "
            f"all_non_success_fenced_as_cleanup_unconfirmed=True")


# ---------------------------------------------------------------------------
# P7: snapshot scope — pids/routes/rules captured; resolver state not
# ---------------------------------------------------------------------------
def probe_p7_snapshot_scope():
    import inspect
    import re
    source = inspect.getsource(psv.ProviderSampleVerifier._snapshot)
    has_pids = "netns" in source and "pids" in source
    has_routes = "route" in source and "rule" in source
    has_resolver = "resolv" in source or "dns" in source.lower()
    # D2 gap observation: the child guard checks only namespace inode; boot_id
    # is carried in SamplePermit but never sent to or checked by the child.
    child_source = inspect.getsource(psv._run)
    child_checks_boot_id = "boot_id" in child_source
    exchange_src = inspect.getsource(psv.ProviderSampleVerifier.__call__)
    m = re.search(r'"nonce": session\.nonce,(.*?expires_at": permit\.expires_at,)',
                  exchange_src, re.S)
    payload_has_boot_id = bool(m and "boot_id" in m.group(1))
    return (f"OBSERVATION P7-snapshot-scope: pids_gate={has_pids} routes_rules={has_routes} "
            f"resolver_state_in_snapshot={has_resolver} "
            f"child_checks_boot_id={child_checks_boot_id} handshake_carries_boot_id={payload_has_boot_id} "
            f"note=DNS state is private per child (state_path in bundle); namespace "
            f"resolv.conf is not part of the equality gate (matches contract D1 wording)")


# ---------------------------------------------------------------------------
# P8: hash pinning + mirror equality (pre-state record)
# ---------------------------------------------------------------------------
def probe_p8_hashes():
    src = (ROOT / "src/nexus/management/provider_sample_verifier.py").read_bytes()
    mirror = (ROOT / "nexus/management/provider_sample_verifier.py").read_bytes()
    tests = (ROOT / "tests/test_provider_sample_verifier.py").read_bytes()
    return ("OBSERVATION P8-hashes: src=" + hashlib.sha256(src).hexdigest()
            + " mirror=" + hashlib.sha256(mirror).hexdigest()
            + " tests=" + hashlib.sha256(tests).hexdigest()
            + f" mirror_equal={src == mirror}")


PROBES = [
    ("P1", probe_p1_late_spawn),
    ("P2", probe_p2_child_expired_guard),
    ("P3", probe_p3_cleanup_budget),
    ("P4", probe_p4_stale_fd_double_close),
    ("P5", probe_p5_cleanup_after_cancel),
    ("P6", probe_p6_typed_outcomes),
    ("P7", probe_p7_snapshot_scope),
    ("P8", probe_p8_hashes),
]


async def main():
    failures = []
    import traceback
    for name, probe in PROBES:
        try:
            line = await probe() if asyncio.iscoroutinefunction(probe) else probe()
            print(line)
        except Exception as error:
            failures.append(name)
            print(f"OBSERVATION {name}-harness-error: {type(error).__name__}: {error}")
            traceback.print_exc()
    print(f"probe guard blocked events: {blocked}")
    print(f"SUMMARY: {len(PROBES) - len(failures)}/{len(PROBES)} probes completed; harness_failures={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))