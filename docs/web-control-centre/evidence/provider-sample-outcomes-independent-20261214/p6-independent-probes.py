"""Independent P6 review probes — typed auth rejection + pre-allocation classification.

Fresh targeted probes for the P6 source increment at HEAD 87f0f977 (working-tree
diff: connection_executor.py, provider_sample_verifier.py, both mirrors, two test
files). NOT a rerun of the repo test population (that ran once separately under
scripts/safe_pytest.py). Synthetic fixtures only: in-memory ECDSA CA, fake OS
process seams, owned temp dirs. All probes run under the same offline audit guard
semantics as scripts/safe_pytest.py (asyncio self-pipe allowance only).

Coordinator's named functional contract under probe:
  - well-formed context + authorized True + profile the public-data gate cannot
    admit  -> SampleResult(unsupported_profile, True) with ZERO allocations
    (no namespace observation, lock, workspace, child), and through the REAL
    ProviderSetup.verify -> phase unsupported_profile, NO cleanup fence.
  - malformed context / credential shape / denylisted or private-material
    profiles -> existing ProviderSampleVerifierError fence, never relabeled.
  - executor: COMPLETE AUTH_FAILED token -> typed OpenVPNAuthenticationRejected
    with the legacy-compatible message; embedded/loose -> generic RuntimeError.
  - parent: exact current-nonce auth_rejected frame -> full cleanup proof +
    synchronous authority recheck -> credentials_rejected; cleanup failure ->
    hold; revocation -> no result, no phantom quarantine; stale/wrong frames ->
    conservative fence. No check/close commands after the negative.
"""
import asyncio
import json
import os
import socket
import sys
import tempfile
from pathlib import Path

# --- Offline guard: same semantics as scripts/safe_pytest.py -----------------
BLOCKED = {"socket.connect", "socket.bind", "socket.getaddrinfo",
           "socket.gethostbyname", "socket.gethostbyaddr", "socket.sendto",
           "subprocess.Popen", "os.system", "os.posix_spawn"}
blocked_events = []


def guard(event, _args):
    if os.name == "nt" and event in {"socket.bind", "socket.connect"}:
        frame = sys._getframe(1)
        if (frame.f_code is pair_code and frame.f_back is not None
                and frame.f_back.f_code in loop_pair_codes):
            local = frame.f_locals
            sock, address = _args
            if event == "socket.bind":
                allowed = (sock is local.get("lsock")
                           and address == (local.get("host"), 0))
            else:
                allowed = (sock is local.get("csock")
                           and address == (local.get("addr"), local.get("port")))
            if allowed and address[0] in {"127.0.0.1", "::1"}:
                return
    if event in BLOCKED:
        blocked_events.append(event)
        raise RuntimeError("offline guard blocked " + event)


from asyncio import selector_events
loop_pair_codes = {selector_events.BaseSelectorEventLoop._make_self_pipe.__code__}
if os.name == "nt":
    from asyncio import proactor_events
    loop_pair_codes.add(proactor_events.BaseProactorEventLoop._make_self_pipe.__code__)
pair_code = getattr(socket.socketpair, "__code__", None)
sys.addaudithook(guard)

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))  # src first: packaged source beats root mirror

import nexus
assert Path(nexus.__file__).resolve().is_relative_to(ROOT / "src"), "non-packaged import"

from nexus.executors.connection_executor import (
    ConnectionExecutor, OpenVPNAuthenticationRejected)
from nexus.management import provider_sample_verifier as psv
from nexus.management.accounts import AccountStore
from nexus.management.bootstrap import prepare_state
from nexus.management.configuration import ConfigurationStore
from nexus.management.provider_setup import ProviderSetupError, SampleResult
from tests.provider_setup_fixtures import synthetic_factory
from tests.test_connection_executor import (
    _LineStream, _create_endpoint, _stub_connection)
from tests.test_provider_sample_verifier import (
    FakeProcess, VALID_PROFILE, _admit, _context, workspace_children)

TEMPBASE = Path(r"C:\Users\giaco\AppData\Local\Temp\opencode")

results = []


def record(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + ((" — " + detail) if detail else ""))


_patches = []


def patch(obj, name, value):
    had = hasattr(obj, name)
    old = getattr(obj, name, None)
    setattr(obj, name, value)
    _patches.append((obj, name, old, had))


def restore_all():
    for obj, name, old, had in reversed(_patches):
        if had:
            setattr(obj, name, old)
        else:
            delattr(obj, name)


def build_verifier(workdir):
    """Replicates the repo suite's synthetic verifier fixture (fake OS seams,
    real owned-temp IO), plus a snapshot-call counter for the no-observation
    oracle."""
    dest = psv.ProbeDestination("192.0.2.53", "sample.invalid", "192.0.2.80")
    inst = psv.ProviderSampleVerifier(
        "nexus-probe-unit", dest, permit_provider=lambda target: None,
        execution_timeout=30.0, cleanup_timeout=15.0, work_directory=workdir,
        clock=lambda: 1000.0)
    patch(psv, "_wall_clock", lambda: 1000.0)
    patch(inst, "_namespace_identity", lambda: (10, 20))
    patch(inst, "_boot_identity", lambda: "b" * 32)
    patch(inst, "_lock_namespace", lambda identity: None)
    inst._observed_identity = (10, 20)
    inst._observed_boot_id = "b" * 32
    patch(inst, "_now_wall", lambda: 1000.0)
    state = {"snapshot": [], "occupied": False}
    calls = {"snapshot": 0}

    async def snapshot():
        calls["snapshot"] += 1
        if state["occupied"]:
            raise psv.ProviderSampleVerifierError("namespace_not_empty")
        return list(state["snapshot"])

    patch(inst, "_snapshot", snapshot)
    process = FakeProcess()
    spawned = []

    async def spawn(*args, **kwargs):
        spawned.append((args, kwargs))
        process.prepare()
        return process

    patch(asyncio, "create_subprocess_exec", spawn)

    def fake_killpg(pid, sig):
        assert pid == process.pid
        process.killed = True
        if process.returncode is None:
            process.returncode = -9

    patch(os, "killpg", fake_killpg)  # owned-group signal only (fixture parity)
    inst._test_state = {"state": state, "process": process, "spawned": spawned}
    inst._snapshot_calls = calls
    return inst


def zero_allocation(inst):
    return (not inst._test_state["spawned"]
            and not inst._inspections
            and not any(workspace_children(inst))
            and inst._quarantine == []
            and inst._target is None
            and inst._phase_deadline is None
            and inst._snapshot_calls["snapshot"] == 0)


def auth_reply(request, nonce=None, state="auth_rejected"):
    return json.dumps({"nonce": nonce if nonce is not None else request["nonce"],
                       "state": state}).encode() + b"\n"


def reject_open(process):
    original = process.readline

    async def reject():
        request = process.requests[-1]
        if "check" not in request and request.get("close") is not True:
            return auth_reply(request)
        return await original()

    process.readline = reject


# ---------------------------------------------------------------------------
# E1: executor typed-vs-generic classification at the stream site
# ---------------------------------------------------------------------------
async def probe_executor(tmp):
    executor_cases = [
        (b"AUTH_FAILED\n", "typed"),
        (b"Thu Dec 11 09:00:00 2026 AUTH_FAILED,client:bad username/password\n", "typed"),
        (b"AUTH_FAILED: bad password\n", "typed"),
        (b"XAUTH_FAILEDY\n", "generic"),
        (b"MYAUTH_FAILED_TOKEN\n", "generic"),
        (b"AUTH_FAILEDX\n", "generic"),
        (b"xAUTH_FAILED\n", "generic"),
        (b"AUTH_FAILED-2\n", "generic"),
        (b"AUTH sequence FAILED later\n", "generic"),
    ]
    for line, expected in executor_cases:
        executor = ConnectionExecutor(dry_run=True)
        endpoint = _create_endpoint(tmp, "p6-probe")
        connection = _stub_connection(tmp)
        ready = asyncio.get_running_loop().create_future()
        await executor._consume_vpn_stream(
            _LineStream([line]), endpoint, ready, "stdout", connection)
        exc = ready.exception()
        if expected == "typed":
            ok = (type(exc) is OpenVPNAuthenticationRejected
                  and isinstance(exc, RuntimeError)
                  and str(exc) == "OpenVPN authentication failed")
            name = "E1-typed " + repr(line[:44])
        else:
            ok = (type(exc) is RuntimeError
                  and not isinstance(exc, OpenVPNAuthenticationRejected))
            name = "E1-generic " + repr(line[:44])
        record(name, ok, "" if ok else f"exc={exc!r}")
    # Legacy loose-branch message parity: the generic path keeps the line text.
    executor = ConnectionExecutor(dry_run=True)
    endpoint = _create_endpoint(tmp, "p6-probe-loose")
    connection = _stub_connection(tmp)
    ready = asyncio.get_running_loop().create_future()
    await executor._consume_vpn_stream(
        _LineStream([b"AUTH sequence FAILED later\n"]), endpoint, ready,
        "stdout", connection)
    exc = ready.exception()
    record("E1-loose-legacy-message",
           type(exc) is RuntimeError and str(exc) == "AUTH sequence FAILED later",
           "" if type(exc) is RuntimeError else f"exc={exc!r}")


# ---------------------------------------------------------------------------
# P1: well-formed context + unsupported profile -> SampleResult, zero allocation
# ---------------------------------------------------------------------------
UNSUPPORTED_PROFILES = [
    ("no-inline-ca",
     b"client\ndev tun\nremote sample.synthetic.invalid 1198\nauth-user-pass\n"),
    ("unreviewed-directive", b"client\nnot-a-reviewed-directive\n"),
    ("invalid-ca-block", b"client\n<ca>\nnot-a-certificate\n</ca>\n"),
]


async def probe_unsupported(tmp):
    for name, profile in UNSUPPORTED_PROFILES:
        inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6-unsup-", dir=TEMPBASE)))
        context, _holder = _admit(inst, _context(profile=profile))
        result = await inst(context)
        ok = (type(result) is SampleResult
              and result.outcome == "unsupported_profile"
              and result.cleanup_confirmed is True
              and result.attempt_id == context.attempt_id
              and zero_allocation(inst))
        record(f"P1-unsupported[{name}]", ok,
               "" if ok else f"result={result!r} zero_alloc={zero_allocation(inst)}")


# ---------------------------------------------------------------------------
# M1: malformed context / auth denials / denylisted profiles -> raise, never relabeled
# ---------------------------------------------------------------------------
MALFORMED_CASES = [
    ("invalid-utf8", {"profile": b"client\n\xff\xfe\n"}, "sample_profile_rejected"),
    ("nul-byte", {"profile": b"client\n\x00\n"}, "sample_profile_rejected"),
    ("private-key-material",
     {"profile": b"client\n-----BEGIN PRIVATE KEY-----\nAAAA\n"},
     "sample_profile_rejected"),
    ("deny-script-security", {"profile": b"client\nscript-security 2\n"},
     "sample_profile_rejected"),
    ("deny-up-directive", {"profile": b"client\nup /bin/sh\n"},
     "sample_profile_rejected"),
    ("non-bytes-profile", {"profile": bytearray(b"client\n")},
     "sample_profile_rejected"),
    ("empty-profile", {"profile": b""}, "sample_profile_rejected"),
    ("oversized-profile", {"profile": b"x" * (128 * 1024 + 1)},
     "sample_profile_rejected"),
    ("credential-crlf", {"password": "bad\r\npassword"},
     "sample_credentials_rejected"),
    ("context-cancelled", {"cancelled_set": True}, "sample_cancelled"),
    ("unauthorized", {"authorized": lambda: False}, "sample_not_authorized"),
    ("authorized-not-true", {"authorized": lambda: 1}, "sample_not_authorized"),
]


async def probe_malformed(tmp):
    for name, overrides, expected in MALFORMED_CASES:
        inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6-mal-", dir=TEMPBASE)))
        cancelled_set = overrides.pop("cancelled_set", False)
        context, _holder = _admit(inst, _context(**overrides))
        if cancelled_set:
            context.cancelled.set()
        try:
            result = await inst(context)
        except psv.ProviderSampleVerifierError as error:
            ok = str(error) == expected and zero_allocation(inst)
            record(f"M1-{name}", ok,
                   "" if ok else f"reason={error} zero_alloc={zero_allocation(inst)}")
        else:
            record(f"M1-{name}", False, f"returned {result!r} instead of raising {expected}")


# ---------------------------------------------------------------------------
# A1: parent negative path — exact frame, cleanup ordering, no later commands
# ---------------------------------------------------------------------------
async def probe_parent_exact(tmp):
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6-auth-", dir=TEMPBASE)))
    context, _holder = _admit(inst)
    process = inst._test_state["process"]
    reject_open(process)
    events = []
    original_proof = inst._cleanup_proof

    async def recorded(session, ctx, permit, deadline):
        ok = await original_proof(session, ctx, permit, deadline)
        events.append(("cleanup", ok))
        return ok

    inst._cleanup_proof = recorded
    result = await inst(context)
    kinds = [r.get("check") or ("close" if r.get("close") else "open")
             for r in process.requests]
    ok = (type(result) is SampleResult
          and result.outcome == "credentials_rejected"
          and result.cleanup_confirmed is True
          and result.attempt_id == context.attempt_id
          and events == [("cleanup", True)]
          and kinds == ["open"]
          and (process.killed or process.returncode is not None)
          and not any(workspace_children(inst))
          and inst._quarantine == [] and inst._target is None)
    record("A1-exact-frame-credentials_rejected", ok,
           "" if ok else f"result={result!r} events={events} kinds={kinds}")


# ---------------------------------------------------------------------------
# A2: cleanup failure in the negative branch -> custody retained, no result
# ---------------------------------------------------------------------------
async def probe_parent_cleanup_failure(tmp):
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6-authfail-", dir=TEMPBASE)))
    context, _holder = _admit(inst)
    process = inst._test_state["process"]
    reject_open(process)

    async def failing_proof(session, ctx, permit, deadline):
        return False  # simulated incomplete cleanup proof

    inst._cleanup_proof = failing_proof
    try:
        result = await inst(context)
    except psv.ProviderSampleVerifierError as error:
        ok = (str(error) == "sample_cleanup_unconfirmed"
              and len(inst._quarantine) == 1
              and inst._quarantine[0]["reason"] == "sample_cleanup_unconfirmed")
        record("A2-cleanup-failure-holds-custody", ok,
               "" if ok else f"reason={error} quarantine={inst._quarantine}")
    else:
        record("A2-cleanup-failure-holds-custody", False,
               f"returned {result!r} despite failed cleanup proof")


# ---------------------------------------------------------------------------
# A3: revocation after completed cleanup -> no result, no phantom quarantine
# ---------------------------------------------------------------------------
async def probe_parent_revoked(tmp):
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6-revoked-", dir=TEMPBASE)))
    context, _holder = _admit(inst)
    process = inst._test_state["process"]
    reject_open(process)
    original_proof = inst._cleanup_proof

    async def cancel_then_prove(session, ctx, permit, deadline):
        ok = await original_proof(session, ctx, permit, deadline)
        context.cancelled.set()  # revocation lands after the completed proof
        return ok

    inst._cleanup_proof = cancel_then_prove
    try:
        result = await inst(context)
    except psv.ProviderSampleVerifierError as error:
        kinds = [r.get("check") or ("close" if r.get("close") else "open")
                 for r in process.requests]
        ok = (str(error) == "sample_result_revoked"
              and inst._quarantine == []
              and inst._target is None
              and not any(workspace_children(inst))
              and kinds == ["open"])
        record("A3-revoked-after-cleanup-no-result", ok,
               "" if ok else f"reason={error} quarantine={inst._quarantine} kinds={kinds}")
    else:
        record("A3-revoked-after-cleanup-no-result", False,
               f"returned {result!r} despite revocation")


# ---------------------------------------------------------------------------
# A4: stale-nonce / wrong-state frames -> conservative fence (exact reason)
# ---------------------------------------------------------------------------
async def probe_parent_stale_nonce(tmp):
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6-stale-", dir=TEMPBASE)))
    context, _holder = _admit(inst)
    process = inst._test_state["process"]
    original = process.readline

    async def stale():
        request = process.requests[-1]
        if "check" not in request and request.get("close") is not True:
            return auth_reply(request, nonce="f" * 48)
        return await original()

    process.readline = stale
    try:
        result = await inst(context)
    except psv.ProviderSampleVerifierError as error:
        ok = (str(error) == "sample_worker_rejected" and bool(inst._quarantine)
              and inst._quarantine[-1]["reason"] == "sample_inconclusive")
        record("A4-stale-nonce-conservative-fence", ok,
               "" if ok else f"reason={error} quarantine={inst._quarantine}")
    else:
        record("A4-stale-nonce-conservative-fence", False,
               f"returned {result!r} for a foreign-nonce frame")


# ---------------------------------------------------------------------------
# S1: REAL ProviderSetup.verify phases for both typed outcomes (no fence)
# ---------------------------------------------------------------------------
async def probe_provider_setup(tmp):
    state = prepare_state(tmp / "setup-state")
    accounts = AccountStore(ConfigurationStore(state.config_path), state.key_path)
    setup = synthetic_factory(accounts)
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6-setup-", dir=TEMPBASE)))
    setup.verifier = inst
    # Typed permit provider (same as the suite's _admit): the permit is bound
    # to the verifier's observed identity/clock, not to any one context, so it
    # serves the contexts ProviderSetup builds itself. Without it the permit
    # check raises sample_permit_rejected once the flow passes the gate.
    _admit(inst)
    owner = "owner"

    def row(provider="alpha"):
        return next(p for p in setup.snapshot(owner)["providers"]
                    if p["id"] == provider)

    # S1a: library profile without inline CA -> unsupported_profile phase.
    setup.library.raw = UNSUPPORTED_PROFILES[0][1]
    setup.stage(owner, "alpha", row()["revision"], "synthetic-user",
                "SYNTHETIC-PROBE-password")
    await setup.verify(owner, "alpha", row()["revision"], consent=True,
                       authorized=lambda: True)
    ok = (row()["phase"] == "unsupported_profile"
          and not setup._cleanup_hold
          and not row()["can_complete"]
          and not inst._test_state["spawned"])
    record("S1a-setup-unsupported_profile-no-fence", ok,
           f"phase={row()['phase']} hold={setup._cleanup_hold}")
    try:
        setup.complete(owner, "alpha", row()["revision"], authorized=lambda: True)
        record("S1a-setup-complete-blocked", False, "complete unexpectedly succeeded")
    except ProviderSetupError:
        record("S1a-setup-complete-blocked", True)

    # S1b: valid inline-CA profile + typed auth_rejected child frame ->
    # credentials_rejected phase, no fence, no custody.
    setup.library.raw = VALID_PROFILE
    setup.stage(owner, "alpha", row()["revision"], "synthetic-user",
                "SYNTHETIC-PROBE-password")
    process = inst._test_state["process"]
    reject_open(process)
    await setup.verify(owner, "alpha", row()["revision"], consent=True,
                       authorized=lambda: True)
    ok = (row()["phase"] == "credentials_rejected"
          and not setup._cleanup_hold
          and not row()["can_complete"]
          and inst._quarantine == [] and inst._target is None)
    record("S1b-setup-credentials_rejected-no-fence", ok,
           f"phase={row()['phase']} hold={setup._cleanup_hold}")
    try:
        setup.complete(owner, "alpha", row()["revision"], authorized=lambda: True)
        record("S1b-setup-complete-blocked", False, "complete unexpectedly succeeded")
    except ProviderSetupError:
        record("S1b-setup-complete-blocked", True)

    # S1c (documenting boundary, NOT a relabeling requirement): a denylisted
    # profile keeps the existing rejection fence — the verifier raises before
    # any allocation and ProviderSetup's conservative cleanup_hold engages.
    # Contract §11: malformed/dangerous rejections are never relabeled.
    # FRESH setup/verifier: a cleanup hold from an earlier probe would block
    # staging (sample_cleanup_or_test_pending), which is itself correct
    # conservative behavior — verified separately in S1d below.
    state2 = prepare_state(tmp / "setup-state-2")
    accounts2 = AccountStore(ConfigurationStore(state2.config_path), state2.key_path)
    setup2 = synthetic_factory(accounts2)
    inst2 = build_verifier(Path(tempfile.mkdtemp(prefix="p6-setup2-", dir=TEMPBASE)))
    setup2.verifier = inst2
    _admit(inst2)

    def row2(provider="alpha"):
        return next(p for p in setup2.snapshot(owner)["providers"]
                    if p["id"] == provider)

    setup2.library.raw = b"client\nscript-security 2\nup /bin/sh\n"
    setup2.stage(owner, "alpha", row2()["revision"], "synthetic-user",
                 "SYNTHETIC-PROBE-password")
    raised = None
    try:
        await setup2.verify(owner, "alpha", row2()["revision"], consent=True,
                            authorized=lambda: True)
    except Exception as error:
        raised = error
    ok = (raised is None and setup2._cleanup_hold
          and not inst2._test_state["spawned"]
          and not any(workspace_children(inst2)))
    record("S1c-denylisted-profile-keeps-existing-fence", ok,
           f"raised={raised!r} hold={setup2._cleanup_hold} "
           f"spawned={bool(inst2._test_state['spawned'])} "
           "(preserved pre-P6 behavior; verifier-level rejection is resource-free)")

    # S1d: with a cleanup hold engaged, staging is blocked (conservative).
    try:
        setup2.stage(owner, "alpha", row2()["revision"], "synthetic-user",
                     "SYNTHETIC-PROBE-password")
        record("S1d-hold-blocks-restage", False, "stage unexpectedly succeeded")
    except ProviderSetupError as error:
        record("S1d-hold-blocks-restage", str(error) == "sample_cleanup_or_test_pending",
               f"reason={error}")


async def main():
    tmp = Path(tempfile.mkdtemp(prefix="p6-probes-", dir=TEMPBASE))
    try:
        await probe_executor(tmp)
        await probe_unsupported(tmp)
        await probe_malformed(tmp)
        await probe_parent_exact(tmp)
        await probe_parent_cleanup_failure(tmp)
        await probe_parent_revoked(tmp)
        await probe_parent_stale_nonce(tmp)
        await probe_provider_setup(tmp)
    finally:
        restore_all()
    failures = [name for name, ok, _ in results if not ok]
    print(f"\nProbes: {len(results) - len(failures)}/{len(results)} passed"
          + (f"; FAILED: {failures}" if failures else ""))
    print(f"Offline guard blocked events: {blocked_events}")
    return 1 if failures or blocked_events else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
