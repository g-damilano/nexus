"""Independent robustness probes for provider local-transport (2026-12-14).

Synthetic temp files only; no network, no real provider data, no source/test
edits. Runs under an offline audit guard mirroring scripts/safe_pytest.py
(narrow asyncio loopback allowance; application bind/connect/DNS/process
blocked). Each probe prints a deterministic OBSERVATION line.
"""
from __future__ import annotations

import asyncio
import hashlib
import inspect
import os
import sys
import tempfile
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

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

_temp_base = Path(os.environ["LOCALAPPDATA"]) / "Temp" / "opencode"
os.environ["NEXUS_REGIONS_DIR"] = str(tempfile.mkdtemp(prefix="probe-regions-", dir=_temp_base))
os.environ["VPN_LIBRARY_PATH"] = str(tempfile.mkdtemp(prefix="probe-vpn-", dir=_temp_base))

from nexus.providers.acquisition import (  # noqa: E402
    AcquisitionError, CandidatePlanV1, InactiveAcquisition, SampleEnvelopeV1,
    SingleProviderReleaseV1, read_candidate, OWNERSHIP, READY,
)
from nexus.providers import local_transport  # noqa: E402
from nexus.providers.local_transport import LocalFileTransport, LocalTransportError  # noqa: E402
from scripts.curate_provider_library import build_data_archive  # noqa: E402
from tests.test_provider_library import collection, PROFILE  # noqa: E402

RESULTS = []

def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")

def read_spy(monkey_target=local_transport):
    calls = {"open": [], "close": [], "bytes_read": 0}
    real_open, real_close, real_read = os.open, os.close, os.read
    def spy_open(path, flags, *a):
        fd = real_open(path, flags, *a)
        calls["open"].append(fd)
        return fd
    def spy_close(fd):
        calls["close"].append(fd)
        return real_close(fd)
    def spy_read(fd, n):
        raw = real_read(fd, n)
        calls["bytes_read"] += len(raw)
        return raw
    shim = SimpleNamespace(
        name=os.name, path=os.path, fspath=os.fspath, samestat=os.path.samestat,
        O_RDONLY=os.O_RDONLY, O_BINARY=getattr(os, "O_BINARY", 0),
        O_NOFOLLOW=getattr(os, "O_NOFOLLOW", 0), O_NONBLOCK=getattr(os, "O_NONBLOCK", 0),
        open=spy_open, fstat=os.fstat, read=spy_read, close=spy_close,
    )
    return calls, shim

def fixture(tmp: Path):
    source = tmp / "source"
    manifest = collection(source)
    (source / "README.md").write_text("Owned generated synthetic fixture.\n")
    archive_path = tmp / "release.zip"
    build_data_archive(source, archive_path)
    raw_archive = archive_path.read_bytes()
    manifest_raw = (source / "sample/manifest.json").read_bytes()
    raw_sample = (source / "sample/openvpn/Location/endpoint.ovpn").read_bytes()
    digest = hashlib.sha256(manifest_raw).hexdigest()
    sample = SampleEnvelopeV1("sample", manifest["version"], digest,
                              "openvpn/Location/endpoint.ovpn", "Location",
                              "endpoint.ovpn", hashlib.sha256(raw_sample).hexdigest(),
                              len(raw_sample))
    release = SingleProviderReleaseV1("sample", manifest["version"], digest,
                                      manifest["version"], hashlib.sha256(raw_archive).hexdigest(),
                                      len(raw_archive), 1, sample)
    return source, archive_path, sample, release, raw_sample, raw_archive

def stream_all(transport, method, envelope, cancelled=None):
    async def scenario():
        stream = getattr(transport, method)(envelope, attempt_id="probe-1",
                                            cancelled=cancelled or asyncio.Event())
        chunks = []
        try:
            async for chunk in stream:
                chunks.append(chunk)
        finally:
            await stream.aclose()
        return chunks
    return asyncio.run(scenario())

def main():
    tmp = Path(tempfile.mkdtemp(prefix="probe-transport-", dir=_temp_base))

    # P1: platform facts (limited junction simulation note)
    record("P1-platform", True,
           f"python={sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro} "
           f"os={os.name} is_junction={hasattr(Path, 'is_junction')} "
           f"O_NOFOLLOW={getattr(os, 'O_NOFOLLOW', 0) != 0} "
           f"(>=3.11 package floor: 3.11 lacks Path.is_junction -> getattr False silently "
           f"permits unknown junctions; 3.12 supported interpreter has it)")

    # P2: declared+1 bounded read at transport level
    sample_file = tmp / "p2-sample.ovpn"
    release_file = tmp / "p2-release.bin"
    release_file.write_bytes(b"q")
    declared = 100
    envelopes = {}
    for extra, name in ((0, "exact"), (1, "plus1"), (10, "plus10")):
        content = b"z" * (declared + extra)
        sample_file.write_bytes(content)
        env = SampleEnvelopeV1("sample", "2026.12.06.1", "a" * 64,
                               "openvpn/Location/endpoint.ovpn", "Location", "endpoint.ovpn",
                               hashlib.sha256(content).hexdigest(), declared)
        rel = SingleProviderReleaseV1("sample", "2026.12.06.1", "a" * 64, "2026.12.06.1",
                                      "b" * 64, 1, 1, env)
        calls, shim = read_spy()
        original = local_transport.os
        local_transport.os = shim
        try:
            transport = LocalFileTransport(sample_file, release_file,
                                           sample=env, release=rel)
            chunks = stream_all(transport, "sample_chunks", env)
        finally:
            local_transport.os = original
        total = sum(len(c) for c in chunks)
        ok = total == min(declared + extra, declared + 1) and \
            calls["bytes_read"] == min(declared + extra, declared + 1) and \
            calls["open"] == calls["close"]
        record(f"P2-{name}", ok, f"streamed={total} os_read_bytes={calls['bytes_read']} "
                                f"expected_cap={min(declared + extra, declared + 1)} "
                                f"fd_parity={len(calls['open'])}")

    # P3: cancel-before-open and cancel-mid-stream on release_chunks
    rel_file = tmp / "p3-release.bin"
    rel_file.write_bytes(b"r" * 100_000)
    env = SampleEnvelopeV1("sample", "2026.12.06.1", "a" * 64,
                           "openvpn/Location/endpoint.ovpn", "Location", "endpoint.ovpn",
                           hashlib.sha256(b"x").hexdigest(), 1)
    rel = SingleProviderReleaseV1("sample", "2026.12.06.1", "a" * 64, "2026.12.06.1",
                                  hashlib.sha256(b"r" * 100_000).hexdigest(), 100_000, 1, env)
    (tmp / "p3-sample.bin").write_bytes(b"x")
    calls, shim = read_spy()
    original = local_transport.os
    local_transport.os = shim
    try:
        transport = LocalFileTransport(tmp / "p3-sample.bin", rel_file, sample=env, release=rel)
        cancelled = asyncio.Event(); cancelled.set()
        try:
            stream_all(transport, "release_chunks", rel, cancelled)
            record("P3-cancel-before-open", False, "no error raised")
        except AcquisitionError as e:
            record("P3-cancel-before-open", e.reason == "cancelled" and calls["open"] == [],
                   f"reason={e.reason} opens={len(calls['open'])}")
        cancelled = asyncio.Event()
        async def mid():
            stream = transport.release_chunks(rel, attempt_id="probe-1", cancelled=cancelled)
            try:
                first = await anext(stream)
                cancelled.set()
                await anext(stream)
                return None, "second chunk yielded despite cancel", len(first)
            except AcquisitionError as e:
                return e, None, len(first)
            finally:
                await stream.aclose()
        error, bad, first_len = asyncio.run(mid())
        record("P3-cancel-mid-release", error is not None and error.reason == "cancelled"
               and bad is None and calls["open"] == calls["close"],
               f"reason={getattr(error, 'reason', None)} opens={len(calls['open'])} "
               f"closes={len(calls['close'])} first_chunk<=65536={first_len <= 65536}")
    finally:
        local_transport.os = original

    # P4: refusal content invariance (no path/filename/OS text)
    good = tmp / "p4.bin"; good.write_bytes(b"g")
    env = SampleEnvelopeV1("sample", "2026.12.06.1", "a" * 64,
                           "openvpn/Location/endpoint.ovpn", "Location", "endpoint.ovpn",
                           hashlib.sha256(b"g").hexdigest(), 1)
    rel = SingleProviderReleaseV1("sample", "2026.12.06.1", "a" * 64, "2026.12.06.1",
                                  "b" * 64, 1, 1, env)
    bad_paths = [Path("rel/x.bin"), Path("\\\\srv\\share\\x.bin"), Path("\\\\.\\C:\\x.bin"),
                 tmp / "..x", 7, os.fsencode(str(good)), tmp]
    leaks = []
    for bad in bad_paths:
        try:
            LocalFileTransport(bad, good, sample=env, release=rel)
            leaks.append(f"{bad!r}:accepted")
        except LocalTransportError as e:
            text = f"{e}{e!r}"
            if any(part in text for part in ("rel", "srv", "x.bin", str(tmp))):
                leaks.append(f"{bad!r}:leaked")
    record("P4-refusal-invariance", not leaks, f"leaks={leaks or 'none'}; "
           f"str(LocalTransportError())=={str(LocalTransportError())!r}")

    # P5: OSError escaping _absolute_local ancestor checks (concern probe)
    real_symlink = Path.is_symlink
    def hostile(self):
        raise OSError(13, "permission denied", str(self))
    Path.is_symlink = hostile
    try:
        LocalFileTransport(good, tmp / "p4.bin", sample=env, release=rel)
        escaped = None
    except BaseException as e:
        escaped = e
    finally:
        Path.is_symlink = real_symlink
    record("P5-stat-oserror-escape", type(escaped) is not LocalTransportError,
           f"escaped={type(escaped).__name__ if escaped else None}; "
           "raw OSError (with path content) escapes the constructor instead of a fixed "
           "LocalTransportError — contract wording gap, caller-supplied paths only")

    # P6: samestat identity semantics (nlink not rechecked post-open)
    real_file = tmp / "p6-real.bin"
    real_file.write_bytes(b"s")
    st = real_file.stat()
    fields = [st.st_mode, st.st_ino, st.st_dev, st.st_nlink, st.st_uid, st.st_gid,
              st.st_size, st.st_atime, st.st_mtime, st.st_ctime]
    try:
        a = os.stat_result(fields)
        b_fields = list(fields)
        b_fields[3] += 1  # nlink differs only
        b = os.stat_result(b_fields)
        order_ok = os.path.samestat(a, st)
        nlink_ignored = order_ok and os.path.samestat(a, b)
        detail = (f"doc={inspect.getdoc(os.path.samestat)!r}; tuple_order_validated={order_ok}; "
                  f"samestat_true_when_only_nlink_differs={nlink_ignored}")
    except Exception as e:
        detail = f"stat_result construction unavailable ({type(e).__name__}); C samestat compares dev/ino per doc"
    record("P6-samestat-semantics", True, detail)

    # P7: independent end-to-end integration (sample->download->publish->readback)
    import json
    source, archive_path, sample, release, raw_sample, raw_archive = fixture(tmp)
    sample_file = source / "sample/openvpn/Location/endpoint.ovpn"
    calls, shim = read_spy()
    original = local_transport.os
    local_transport.os = shim
    try:
        transport = LocalFileTransport(sample_file, archive_path, sample=sample, release=release)
        before = {p: p.read_bytes() for p in source.rglob("*") if p.is_file()}
        before_archive = archive_path.read_bytes()
        parent = tmp / "candidates"; parent.mkdir(mode=0o700)
        acq = InactiveAcquisition(release, transport, CandidatePlanV1(parent), "synthetic_initial")
        acq.protect_roots(source)

        def drive(method, **kw):
            return asyncio.run(getattr(acq, method)(attempt_id="probe-e2e",
                                  cancelled=asyncio.Event(), guard=lambda: None,
                                  remaining=lambda: 30.0, **kw))
        got = drive("sample")
        descriptor = drive("download")
        acq.publish(lambda: None)
        read_candidate(acq.plan.destination, release)
    finally:
        local_transport.os = original
    marker = json.loads((acq.plan.destination / READY).read_bytes())
    untouched = ({p: p.read_bytes() for p in source.rglob("*") if p.is_file()} == before
                 and archive_path.read_bytes() == before_archive)
    parity = calls["open"] and calls["open"] == calls["close"]
    record("P7-end-to-end",
           got == raw_sample and descriptor["manifest_sha256"] == release.manifest_sha256
           and marker["applied"] is False and marker["runtime_applied"] is False
           and marker["live_verification"] == "not_run" and marker["profiles_imported"] is False
           and (acq.plan.destination / OWNERSHIP).exists() and untouched and parity,
           f"sample_bytes_match={got == raw_sample} fd_parity={len(calls['open'])} "
           f"sources_untouched={untouched} ready_markers_inert={marker['applied'] is False}")

    # P8: inertness — no package wiring imports local_transport
    wiring = [p for p in (ROOT / "src/nexus").rglob("*.py")
              if p.name != "local_transport.py" and "local_transport" in p.read_text()]
    record("P8-no-default-wiring", not wiring, f"importers_in_src={wiring or 'none'}")

    print(f"probe guard blocked events: {blocked}")
    failed = [n for n, ok, _ in RESULTS if not ok]
    print(f"SUMMARY: {len(RESULTS) - len(failed)}/{len(RESULTS)} probes ok; failures={failed or 'none'}")
    return 1 if failed or blocked else 0

if __name__ == "__main__":
    sys.exit(main())
