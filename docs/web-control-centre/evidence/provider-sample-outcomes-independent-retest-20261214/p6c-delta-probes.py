"""Independent P6-correction delta probes — profile-admissibility boundary.

Fresh expected-semantic probes for the correction pass at HEAD 87f0f977
(verifier pair sha256 742a3dae...f8bba, 43155 B; executor pair 6b58cb95...
UNCHANGED). Supersedes the prior review's M1/S1c/S1d profile-exception
expectations (those conflated profile ADMISSIBILITY with CONTEXT rejection
under the narrow §11 reading); the prior probe file remains as a
characterization record of the pre-correction state, NOT a green oracle.

Coordinator disposition probed here:
  D1: with a VALID authorized context, EVERY profile-admissibility failure
      (empty, oversize, NUL, private-key marker, invalid UTF-8, denied
      directives incl. script/up, public_profile gate) returns
      SampleResult(unsupported_profile, True) with ZERO allocations.
  D2: malformed CONTEXT (non-bytes profile, invalid credentials, bad IDs,
      non-Event cancelled, missing/denied authorization, non-SampleContext)
      keeps its fixed exception; never relabeled.
  D3: auth/cancel checks precede profile classification; a prior retained
      quarantine blocks new requests upfront even for unsupported profiles.
  D4: REAL ProviderSetup — denied-script profile reaches the
      unsupported_profile phase with NO cleanup hold; typed auth frame
      reaches credentials_rejected with NO hold; neither can complete.
  D5: typed negative paths re-verified against the corrected verifier file
      (exact frame, cleanup failure, revocation, stale nonce) — the same
      code paths the prior A-group probed, re-run on the new source.

Executor typed/generic token classification (old E1) is NOT re-run: the
executor pair hash is byte-identical to the previously reviewed state, so
those results remain valid by immutable-code coverage.

All seams synthetic (fake OS process seams, owned temps, synthetic profiles
and credentials). NEXUS_LOG_DIR points at an owned temp BEFORE nexus import
so tracked repo logs are never touched. Offline audit guard semantics match
scripts/safe_pytest.py (asyncio self-pipe allowance only).
"""
import asyncio
import json
import os
import socket
import sys
import tempfile
from pathlib import Path

TEMPBASE = Path(r"C:\Users\giaco\AppData\Local\Temp\opencode")
# Redirect nexus loguru sinks to an owned temp BEFORE any nexus import.
_LOGDIR = Path(tempfile.mkdtemp(prefix="p6c-logdir-", dir=TEMPBASE))
os.environ["NEXUS_LOG_DIR"] = str(_LOGDIR)

# --- Offline guard (same semantics as scripts/safe_pytest.py) --------------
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
sys.path.insert(0, str(ROOT / "src"))  # packaged source beats root mirror

import nexus
assert Path(nexus.__file__).resolve().is_relative_to(ROOT / "src"), "non-packaged import"

from nexus.management import provider_sample_verifier as psv
from nexus.management.accounts import AccountStore
from nexus.management.bootstrap import prepare_state
from nexus.management.configuration import ConfigurationStore
from nexus.management.provider_setup import ProviderSetupError, SampleResult
from tests.provider_setup_fixtures import synthetic_factory
from tests.test_provider_sample_verifier import (
    FakeProcess, VALID_PROFILE, _admit, _context, workspace_children)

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
    """Synthetic verifier fixture (mirrors the suite fixture): fake OS seams,
    real owned-temp IO, snapshot-call counter for the no-observation oracle."""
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

    patch(os, "killpg", fake_killpg)  # owned-group signal only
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
# D1: full admissibility matrix -> SampleResult(unsupported_profile, True)
# ---------------------------------------------------------------------------
ADMISSIBILITY_PROFILES = [
    ("empty", b""),
    ("nul", b"client\n\x00\n"),
    ("invalid-utf8", b"client\n\xff\xfe\n"),
    ("private-key-marker", b"client\n-----BEGIN PRIVATE KEY-----\nAAAA\n"),
    ("deny-script-security", b"client\nscript-security 2\n"),
    ("deny-up", b"client\nup /bin/sh\n"),
    ("oversize", b"client\n" + b"a" * (128 * 1024)),
    ("public-profile-no-inline-ca",
     b"client\ndev tun\nremote sample.synthetic.invalid 1198\nauth-user-pass\n"),
    ("public-profile-unreviewed", b"client\nnot-a-reviewed-directive\n"),
    ("public-profile-invalid-ca", b"client\n<ca>\nnot-a-certificate\n</ca>\n"),
]


async def probe_admissibility_matrix(tmp):
    for name, profile in ADMISSIBILITY_PROFILES:
        inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6c-d1-", dir=TEMPBASE)))
        context, _holder = _admit(inst, _context(profile=profile))
        result = await inst(context)
        ok = (type(result) is SampleResult
              and result.outcome == "unsupported_profile"
              and result.cleanup_confirmed is True
              and result.attempt_id == context.attempt_id
              and zero_allocation(inst))
        record(f"D1-unsupported[{name}]", ok,
               "" if ok else f"result={result!r} zero_alloc={zero_allocation(inst)}")


# ---------------------------------------------------------------------------
# D2: malformed CONTEXT keeps fixed exceptions (never relabeled)
# ---------------------------------------------------------------------------
MALFORMED_CONTEXT_CASES = [
    ("non-bytes-profile", {"profile": bytearray(b"client\n")},
     "sample_profile_rejected", False),
    ("empty-provider-id", {"provider_id": ""}, "sample_context_rejected", False),
    ("control-char-library", {"library_version": "1.0\x07"},
     "sample_context_rejected", False),
    ("oversize-revision", {"configuration_revision": "x" * 4097},
     "sample_context_rejected", False),
    ("empty-password", {"password": ""}, "sample_credentials_rejected", False),
    ("crlf-password", {"password": "bad\r\npassword"},
     "sample_credentials_rejected", False),
    ("non-event-cancelled", {"cancelled": object()}, "sample_context_rejected", False),
    ("cancelled-set", {}, "sample_cancelled", True),
    ("unauthorized", {"authorized": lambda: False}, "sample_not_authorized", False),
    ("authorized-not-true", {"authorized": lambda: 1}, "sample_not_authorized", False),
]


async def probe_malformed_context(tmp):
    for name, overrides, expected, set_cancel in MALFORMED_CONTEXT_CASES:
        inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6c-d2-", dir=TEMPBASE)))
        context, _holder = _admit(inst, _context(**overrides))
        if set_cancel:
            context.cancelled.set()
        try:
            result = await inst(context)
        except psv.ProviderSampleVerifierError as error:
            ok = str(error) == expected and zero_allocation(inst)
            record(f"D2-{name}", ok,
                   "" if ok else f"reason={error} zero_alloc={zero_allocation(inst)}")
        else:
            record(f"D2-{name}", False, f"returned {result!r} instead of {expected}")
    # non-SampleContext object
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6c-d2x-", dir=TEMPBASE)))
    try:
        result = await inst(object())
    except psv.ProviderSampleVerifierError as error:
        record("D2-non-sample-context", str(error) == "sample_context_rejected",
               f"reason={error}")
    else:
        record("D2-non-sample-context", False, f"returned {result!r}")


# ---------------------------------------------------------------------------
# D3: precedence (auth/cancel before classification) + quarantine gate
# ---------------------------------------------------------------------------
async def probe_precedence_and_quarantine(tmp):
    # D3a: auth denial + inadmissible profile stays an auth denial.
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6c-d3a-", dir=TEMPBASE)))
    context, _holder = _admit(inst, _context(profile=b"client\n",
                                             authorized=lambda: False))
    try:
        result = await inst(context)
        record("D3a-auth-denial-precedes-classification", False,
               f"returned {result!r}")
    except psv.ProviderSampleVerifierError as error:
        ok = str(error) == "sample_not_authorized" and zero_allocation(inst)
        record("D3a-auth-denial-precedes-classification", ok,
               "" if ok else f"reason={error}")
    # D3b: cancelled + inadmissible profile stays a cancellation.
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6c-d3b-", dir=TEMPBASE)))
    context, _holder = _admit(inst, _context(profile=b"client\n"))
    context.cancelled.set()
    try:
        result = await inst(context)
        record("D3b-cancelled-precedes-classification", False,
               f"returned {result!r}")
    except psv.ProviderSampleVerifierError as error:
        ok = str(error) == "sample_cancelled" and zero_allocation(inst)
        record("D3b-cancelled-precedes-classification", ok,
               "" if ok else f"reason={error}")
    # D3c: prior retained quarantine blocks new requests even for an
    # unsupported (empty) profile — the line-579 gate precedes everything.
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6c-d3c-", dir=TEMPBASE)))
    inst._quarantine = [{"reason": "sample_cleanup_unconfirmed"}]
    context, _holder = _admit(inst, _context(profile=b""))
    try:
        result = await inst(context)
        record("D3c-quarantine-blocks-unsupported", False, f"returned {result!r}")
    except psv.ProviderSampleVerifierError as error:
        record("D3c-quarantine-blocks-unsupported",
               str(error) == "sample_cleanup_required",
               f"reason={error}")


# ---------------------------------------------------------------------------
# D4: REAL ProviderSetup — both typed phases, no cleanup hold
# ---------------------------------------------------------------------------
async def probe_provider_setup(tmp):
    state = prepare_state(tmp / "setup-state")
    accounts = AccountStore(ConfigurationStore(state.config_path), state.key_path)
    setup = synthetic_factory(accounts)
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6c-d4-", dir=TEMPBASE)))
    setup.verifier = inst
    _admit(inst)  # typed permit bound to observed identity/clock, context-independent
    owner = "owner"

    def row(provider="alpha"):
        return next(p for p in setup.snapshot(owner)["providers"]
                    if p["id"] == provider)

    # D4a: denied-script directive -> unsupported_profile phase, NO hold.
    setup.library.raw = b"client\nscript-security 2\nup /bin/sh\n"
    setup.stage(owner, "alpha", row()["revision"], "synthetic-user",
                "SYNTHETIC-PROBE-password")
    await setup.verify(owner, "alpha", row()["revision"], consent=True,
                       authorized=lambda: True)
    ok = (row()["phase"] == "unsupported_profile"
          and not setup._cleanup_hold
          and not row()["can_complete"]
          and not inst._test_state["spawned"]
          and not any(workspace_children(inst)))
    record("D4a-setup-unsupported-phase-no-hold", ok,
           f"phase={row()['phase']} hold={setup._cleanup_hold}")
    try:
        setup.complete(owner, "alpha", row()["revision"], authorized=lambda: True)
        record("D4a-setup-complete-blocked", False, "complete unexpectedly succeeded")
    except ProviderSetupError:
        record("D4a-setup-complete-blocked", True)

    # D4b: valid inline-CA profile + typed auth_rejected child frame ->
    # credentials_rejected phase, NO hold, no custody.
    setup.library.raw = VALID_PROFILE
    setup.stage(owner, "alpha", row()["revision"], "synthetic-user",
                "SYNTHETIC-PROBE-password")
    reject_open(inst._test_state["process"])
    await setup.verify(owner, "alpha", row()["revision"], consent=True,
                       authorized=lambda: True)
    ok = (row()["phase"] == "credentials_rejected"
          and not setup._cleanup_hold
          and not row()["can_complete"]
          and inst._quarantine == [] and inst._target is None
          and not any(workspace_children(inst)))
    record("D4b-setup-auth-rejected-phase-no-hold", ok,
           f"phase={row()['phase']} hold={setup._cleanup_hold}")
    try:
        setup.complete(owner, "alpha", row()["revision"], authorized=lambda: True)
        record("D4b-setup-complete-blocked", False, "complete unexpectedly succeeded")
    except ProviderSetupError:
        record("D4b-setup-complete-blocked", True)


# ---------------------------------------------------------------------------
# D5: typed negative paths re-verified on the corrected verifier source
# ---------------------------------------------------------------------------
async def probe_typed_negative_paths(tmp):
    # D5a: exact current-nonce frame -> credentials_rejected, cleanup BEFORE
    # result, only the open command, process terminated, workspace empty.
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6c-d5a-", dir=TEMPBASE)))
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
          and events == [("cleanup", True)]
          and kinds == ["open"]
          and (process.killed or process.returncode is not None)
          and not any(workspace_children(inst))
          and inst._quarantine == [] and inst._target is None)
    record("D5a-exact-frame-cleanup-before-result", ok,
           "" if ok else f"result={result!r} events={events} kinds={kinds}")
    # D5b: cleanup proof failure -> hold custody, no result.
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6c-d5b-", dir=TEMPBASE)))
    context, _holder = _admit(inst)
    reject_open(inst._test_state["process"])

    async def failing_proof(session, ctx, permit, deadline):
        return False

    inst._cleanup_proof = failing_proof
    try:
        result = await inst(context)
        record("D5b-cleanup-failure-holds-custody", False,
               f"returned {result!r} despite failed proof")
    except psv.ProviderSampleVerifierError as error:
        ok = (str(error) == "sample_cleanup_unconfirmed"
              and len(inst._quarantine) == 1
              and inst._quarantine[0]["reason"] == "sample_cleanup_unconfirmed")
        record("D5b-cleanup-failure-holds-custody", ok,
               "" if ok else f"reason={error} quarantine={inst._quarantine}")
    # D5c: revocation after completed cleanup -> no result, no phantom quarantine.
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6c-d5c-", dir=TEMPBASE)))
    context, _holder = _admit(inst)
    reject_open(inst._test_state["process"])
    original_proof = inst._cleanup_proof

    async def cancel_then_prove(session, ctx, permit, deadline):
        ok = await original_proof(session, ctx, permit, deadline)
        context.cancelled.set()
        return ok

    inst._cleanup_proof = cancel_then_prove
    try:
        result = await inst(context)
        record("D5c-revoked-after-cleanup-no-result", False,
               f"returned {result!r} despite revocation")
    except psv.ProviderSampleVerifierError as error:
        ok = (str(error) == "sample_result_revoked"
              and inst._quarantine == []
              and inst._target is None
              and not any(workspace_children(inst)))
        record("D5c-revoked-after-cleanup-no-result", ok,
               "" if ok else f"reason={error} quarantine={inst._quarantine}")
    # D5d: foreign nonce -> conservative fence (sample_inconclusive quarantine).
    inst = build_verifier(Path(tempfile.mkdtemp(prefix="p6c-d5d-", dir=TEMPBASE)))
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
        record("D5d-foreign-nonce-conservative-fence", False,
               f"returned {result!r} for a foreign nonce")
    except psv.ProviderSampleVerifierError as error:
        ok = (str(error) == "sample_worker_rejected" and bool(inst._quarantine)
              and inst._quarantine[-1]["reason"] == "sample_inconclusive")
        record("D5d-foreign-nonce-conservative-fence", ok,
               "" if ok else f"reason={error} quarantine={inst._quarantine}")


async def main():
    tmp = Path(tempfile.mkdtemp(prefix="p6c-probes-", dir=TEMPBASE))
    try:
        await probe_admissibility_matrix(tmp)
        await probe_malformed_context(tmp)
        await probe_precedence_and_quarantine(tmp)
        await probe_provider_setup(tmp)
        await probe_typed_negative_paths(tmp)
    finally:
        restore_all()
    failures = [name for name, ok, _ in results if not ok]
    print(f"\nDelta probes: {len(results) - len(failures)}/{len(results)} passed")
    if failures:
        print("FAILED: " + "; ".join(failures))
    print(f"Offline guard blocked events: {blocked_events}")
    return 1 if failures or blocked_events else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))