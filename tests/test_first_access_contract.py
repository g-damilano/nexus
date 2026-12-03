"""New first-access source boundary; no Docker, desktop or secret operations."""
from pathlib import Path
import re
import runpy
import hashlib
import json
import stat
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "scripts/first-access-v1"
HELPER = (BASE / "FirstAccess.ps1").read_text(encoding="utf-8")
NATIVE = (BASE / "NativeFirstAccess.cs").read_text(encoding="utf-8")
LAUNCH = (BASE / "New-FirstAccessCandidate.ps1").read_text(encoding="utf-8")


def forbidden_transport(source):
    return bool(re.search(
        r"\bClipboard\s*\.|\bSendKeys\s*\.|Set-Clipboard|Get-Clipboard|"
        r"ReadToEnd|Write-Host|Write-Output|Write-Debug|Write-Verbose",
        source, re.I))


def contains_sentinel(data, sentinel):
    return any(sentinel.encode(encoding) in data
               for encoding in ("utf-8", "utf-16-le", "utf-16-be"))


def test_no_clipboard_simulated_typing_console_or_unbounded_reads():
    assert not forbidden_transport(HELPER + NATIVE + LAUNCH)


def test_forbidden_scanner_negative_canaries():
    for injected in ("Clipboard.SetText(secret)", "SendKeys.Send(secret)",
                     "Set-Clipboard $secret", "stream.ReadToEnd()", "Write-Host $secret"):
        assert forbidden_transport(injected)


def test_sentinel_scanner_negative_canaries():
    sentinel = "S" * 43
    for encoding in ("utf-8", "utf-16-le", "utf-16-be"):
        assert contains_sentinel(b"prefix" + sentinel.encode(encoding), sentinel)
    assert not contains_sentinel(b'{"outcome":"PASS"}', sentinel)


def test_private_command_fixed_nonroot_exact_id_and_no_logging_wrapper():
    private = HELPER.split("function Read-NexusFirstAccessPrivate {", 1)[1].split(
        "function Install-NexusFirstAccessWorkerBoundary", 1)[0]
    executable_code = "\n".join(line for line in private.splitlines()
                                if not line.strip().startswith("#"))
    assert "Invoke-NexusDocker" not in executable_code
    assert "Write-NexusCandidateEvent" not in executable_code
    assert "'10001:10001'" in private and "$Authority.data.container_id" in private
    assert "credential.key" not in private
    assert "os.O_NOFOLLOW|os.O_NONBLOCK" in private
    assert "bootstrap-auth.json" in private and "hashlib.sha256" in private
    assert "sys.exit(21)" in private and "except BaseException" in private


def test_no_backend_login_reissue_or_lifecycle_in_helper():
    assert "/api/login" not in HELPER
    assert "prepare_state" not in HELPER
    assert "'start'" not in HELPER and "'stop'" not in HELPER
    assert "first_access_boot_changed" in HELPER
    assert "StartedAt" in HELPER and "RestartCount" in HELPER and "State.Pid" in HELPER
    assert "code_presented_not_authenticated" in HELPER
    assert "$read.Enabled=$false" in HELPER and "$secret.Dispose()" in HELPER


def test_native_guards_precede_base_and_bound_both_streams():
    assert NATIVE.index("if (IsTransfer(m.Msg))") < NATIVE.index("base.WndProc")
    assert "ShortcutsEnabled=false" in NATIVE and "ContextMenuStrip=new" in NATIVE
    assert "Execute(executable,arguments,milliseconds,256,256,operation)" in NATIVE
    assert "Read(p.StandardOutput.BaseStream,outputLimit)" in NATIVE
    assert "Read(p.StandardError.BaseStream,errorLimit)" in NATIVE
    assert "new UTF8Encoding(false,true)" in NATIVE
    assert "public string Token" not in NATIVE


def test_worker_does_not_rerun_interactive_preflight_or_touch_controls():
    worker = HELPER.split("function Invoke-NexusFirstAccessWorker {", 1)[1].split(
        "function Start-NexusFirstAccessWorker", 1)[0]
    assert "Initialize-NexusFirstAccess" not in worker
    assert "$Operation.Check()" in worker and "$Operation.Complete($secret,$after.data.url)" in worker
    assert ".Present(" not in worker and "$Box" not in worker
    assert "$secret.Dispose()" in worker
    assert "$runspace.ApartmentState='MTA'" in HELPER
    assert "workerRequest.Context" in HELPER


def test_opaque_ui_handoff_and_bounded_shutdown():
    assert "private SecretResult secret;" in NATIVE
    assert "box.InvokeRequired" in NATIVE and "presentation_thread_rejected" in NATIVE
    assert "Cancel()" in NATIVE and "HasPrivateResult" in NATIVE
    assert "WaitOne(3000)" in HELPER and "worker_cleanup_uncertain" in HELPER
    assert "$job.Generation -eq $state.Generation" in HELPER
    assert "$state.Job.Operation.Cancel()" in HELPER
    assert "DoEvents" not in HELPER
    assert "ReadWriteTimeout=100" in HELPER


def test_fresh_capsule_and_bundle_only_no_old_manifest_parameter():
    assert "fresh_bundle_required" in LAUNCH and "ownership.key" in LAUNCH
    assert "first-access.mac" in LAUNCH and "first-access.json" in LAUNCH
    assert "files=$files" in LAUNCH and "New-FirstAccessCandidate.ps1" in HELPER
    assert "CreateShortcut" in LAUNCH and "Join-Path $request.Bundle" in LAUNCH
    assert "NoBrowser=$true" in LAUNCH
    assert "OwnershipManifest" not in LAUNCH.split("$ErrorActionPreference", 1)[0]


def test_sentinel_scanner_counts_without_payload_reporting(monkeypatch):
    scan = runpy.run_path(str(ROOT / "tests/first_access_scan.py"))["scan"]

    class FixtureFile:
        def is_file(self):
            return True

        def read_bytes(self):
            return ("S" * 43).encode("utf-16-le")

    monkeypatch.setattr(Path, "rglob", lambda self, pattern: [FixtureFile()])
    result = scan("synthetic-in-memory-fixture")
    assert result == {"outcome": "FAIL", "files_scanned": 1, "findings": 1}


@pytest.mark.parametrize("mode", [
    "valid", "expired", "missing", "consumed", "wrong_verifier", "wrong_type",
    "foreign_uid", "broad_mode", "hardlink", "oversize", "truncated",
    "changed_metadata", "changed_token", "wrong_character", "wrong_length",
])
def test_static_container_reader_on_pure_private_files(mode):
    """Run exact constant child code with in-memory modules, never Docker/IO."""
    program = HELPER.split("$program=@'\n", 1)[1].split("\n'@", 1)[0]
    token = "S" * (42 if mode == "wrong_length" else 43)
    if mode == "wrong_character":
        token = "!" * 43
    expiry = 900 if mode == "expired" else (True if mode == "wrong_type" else 1200)
    auth = json.dumps({"expires_at": expiry,
                       "verifier": "wrong" if mode == "wrong_verifier" else
                       hashlib.sha256(token.encode()).hexdigest()}).encode()
    payloads = {"/var/lib/nexus/bootstrap-auth.json": auth,
                "/var/lib/nexus/bootstrap-token": (token + "\n").encode()}
    handles, visits, emitted = {}, {}, []
    next_handle = 0

    class FixedExit(Exception):
        pass

    def open_file(path, flags):
        nonlocal next_handle
        assert path in payloads
        assert flags == 7
        visits[path] = visits.get(path, 0) + 1
        if mode == "missing" or mode == "consumed" and path.endswith("bootstrap-token"):
            raise OSError()
        data = payloads[path]
        if mode == "changed_metadata" and visits[path] > 1 and path.endswith(".json"):
            data += b" "
        if mode == "changed_token" and visits[path] > 1 and path.endswith("bootstrap-token"):
            data = b"changed\n"
        next_handle += 1
        handles[next_handle] = [data, 0]
        return next_handle

    def fstat(handle):
        return SimpleNamespace(
            st_mode=stat.S_IFREG | (0o644 if mode == "broad_mode" else 0o600),
            st_nlink=2 if mode == "hardlink" else 1,
            st_uid=10002 if mode == "foreign_uid" else 10001,
            st_size=4096 if mode == "oversize" else len(handles[handle][0]))

    def read_file(handle, maximum):
        data, offset = handles[handle]
        if mode == "truncated":
            data = b""
        result = data[offset:offset + maximum]
        handles[handle][1] += len(result)
        return result

    def exit_fixed(code):
        raise FixedExit(code)

    modules = {
        "os": SimpleNamespace(open=open_file, fstat=fstat, read=read_file,
                              close=lambda handle: None, geteuid=lambda: 10001,
                              O_RDONLY=1, O_NOFOLLOW=2, O_NONBLOCK=4),
        "stat": stat, "json": json, "hashlib": hashlib,
        "time": SimpleNamespace(time=lambda: 1000),
        "sys": SimpleNamespace(stdout=SimpleNamespace(write=emitted.append), exit=exit_fixed),
    }
    import builtins
    private_builtins = dict(vars(builtins))
    private_builtins["__import__"] = lambda name, *a, **kw: modules[name]
    failed = False
    try:
        exec(compile(program, "<fixed-private-reader>", "exec"),
             {"__builtins__": private_builtins})
    except FixedExit as error:
        failed = True
        assert error.args == (21,)
    if mode == "valid":
        assert not failed
        # Do not let assertion rendering expose even the synthetic payload.
        if len(emitted) != 1 or hashlib.sha256(emitted[0].encode()).digest() != hashlib.sha256(
                (token + "\n1200000\n").encode()).digest():
            raise AssertionError("private_fixture_output_mismatch")
    else:
        assert failed
        assert len(emitted) == 0
