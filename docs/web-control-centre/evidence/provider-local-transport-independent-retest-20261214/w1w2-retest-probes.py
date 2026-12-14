"""Independent retest probes for W1/W2 (post-correction module f4c14499...).

Fresh, targeted probes — NOT a rerun of the frozen v1 probe oracles. The v1 P5
expectation (raw PermissionError escaping the constructor) is now ADAPTED: W1
requires a fixed, content-free LocalTransportError instead. Probes use the same
synthetic fixtures as the suite (collection/build_data_archive via the test
module's local_fixture helper); fixtures live in owned temp only. All probes are
synchronous (no asyncio loop needed), so the guard blocks ALL network/exec
events with zero allowances.
"""
import hashlib
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

BLOCKED = {"socket.connect", "socket.bind", "socket.getaddrinfo",
           "socket.sendto", "subprocess.Popen", "os.system",
           "webbrowser.open", "urllib.Request"}
blocked_events = []


def guard(event, _args):
    if event in BLOCKED:
        blocked_events.append(event)
        raise RuntimeError("offline guard blocked " + event)


sys.addaudithook(guard)

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from nexus.providers import local_transport
from nexus.providers.local_transport import LocalFileTransport, LocalTransportError, _link_free
from tests.test_provider_local_transport import local_fixture

results = []


def record(name, ok, detail):
    results.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + ": " + detail)


def fresh_tmp():
    d = Path(tempfile.mkdtemp(prefix="w1w2-retest-",
                              dir=r"C:\Users\giaco\AppData\Local\Temp\opencode"))
    return d


# ---- R1 (W1): ancestor stat OSError -> fixed LocalTransportError, no details
def probe_r1():
    tmp = fresh_tmp()
    source, archive_path, sample, release, _, _ = local_fixture(tmp)
    sample_file = source / "sample/openvpn/Location/endpoint.ovpn"
    canary = "private-canary-path-detail"
    real_symlink = Path.is_symlink

    def failing_symlink(self):
        if self == sample_file:
            raise OSError(canary)
        return real_symlink(self)

    Path.is_symlink = failing_symlink
    try:
        try:
            LocalFileTransport(sample_file, archive_path, sample=sample, release=release)
            return False, "constructor did NOT raise"
        except LocalTransportError as exc:
            if isinstance(exc, OSError):
                return False, "raised an OSError subclass, not a pure refusal"
            text = str(exc) + repr(exc)
            leaks = [c for c in (canary, "endpoint.ovpn", str(tmp), str(source))
                     if c in text]
            suppressed = getattr(exc, "__suppress_context__", False)
            chained = exc.__context__ is not None and not suppressed
            ok = not leaks and suppressed and not chained and str(exc) == ""
            return ok, (f"LocalTransportError raised; leaks={leaks or 'none'}; "
                        f"str=''={str(exc) == ''}; from-None suppressed={suppressed}; "
                        f"context-chained={chained}; not-OSError={not isinstance(exc, OSError)}")
        except Exception as exc:
            return False, f"raw {type(exc).__name__} escaped (W1 regression): {exc}"
    finally:
        Path.is_symlink = real_symlink


# ---- R2 (W2, Windows): missing junction detector fails closed; present -> no false refusal
def probe_r2():
    tmp = fresh_tmp()
    source, archive_path, sample, release, _, _ = local_fixture(tmp)
    sample_file = source / "sample/openvpn/Location/endpoint.ovpn"
    real_check = local_transport._JUNCTION_CHECK
    if os.name != "nt":
        return True, "skipped: probe host is not Windows (fail-closed branch is nt-only)"
    if real_check is None:
        return False, "unexpected: supported 3.12 interpreter lacks Path.is_junction"
    local_transport._JUNCTION_CHECK = None
    try:
        # fail closed at the unit level
        try:
            _link_free(sample_file)
            unit = False
        except LocalTransportError as exc:
            unit = str(exc) == "" and "endpoint.ovpn" not in repr(exc)
        # fail closed at the constructor level, content-free
        try:
            LocalFileTransport(sample_file, archive_path, sample=sample, release=release)
            ctor = False
        except LocalTransportError as exc:
            ctor = (str(exc) + repr(exc)).find(str(tmp)) < 0 and str(exc) == ""
        except Exception as exc:
            ctor = False
        return unit and ctor, (f"unit_refused={unit}; constructor_refused={ctor}; "
                               f"discriminating: same inputs accepted with detector present (below)")
    finally:
        local_transport._JUNCTION_CHECK = real_check
        # positive control: with the detector present, a clear node is NOT refused
        ok = _link_free(sample_file) is True
        record("R2-positive-control", ok, "detector present -> _link_free True (no false refusal)")


# ---- R3 (W2, POSIX holdout): absent detector is NOT a gap on POSIX; symlink concept still works
def probe_r3():
    tmp = fresh_tmp()
    source, _archive, _sample, _release, _, _ = local_fixture(tmp)
    node = source / "sample/openvpn/Location/endpoint.ovpn"
    real_check = local_transport._JUNCTION_CHECK
    real_os = local_transport.os
    real_symlink = Path.is_symlink
    posix_shim = SimpleNamespace(name="posix")
    local_transport._JUNCTION_CHECK = None
    local_transport.os = posix_shim
    try:
        # absent junction detector on POSIX must not refuse a clear node
        clear_ok = _link_free(node) is True
        # the symlink concept remains the POSIX link check
        Path.is_symlink = lambda self: True if self == node else real_symlink(self)
        link_ok = _link_free(node) is False
        Path.is_symlink = real_symlink
        return clear_ok and link_ok, (f"posix_absent_detector_no_refusal={clear_ok}; "
                                      f"symlink_still_refused={link_ok}")
    finally:
        local_transport._JUNCTION_CHECK = real_check
        local_transport.os = real_os


def main():
    record("R1-w1-stat-oserror-fixed-refusal", *probe_r1())
    r2 = probe_r2()
    record("R2-w2-windows-fail-closed", r2[0], r2[1])
    record("R3-w2-posix-detector-absence-not-a-gap", *probe_r3())
    print("probe guard blocked events:", blocked_events)
    failed = [r for r in results if not r[1]]
    print(f"SUMMARY: {len(results) - len(failed)}/{len(results)} probes ok; "
          f"failures={[r[0] for r in failed] or 'none'}")
    return 1 if failed or blocked_events else 0


if __name__ == "__main__":
    sys.exit(main())