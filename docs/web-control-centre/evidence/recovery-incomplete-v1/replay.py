"""Installed main/argparse refusal of incomplete recreation; no server overrides."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[4]
ROOT = Path("G:/NexusQualification/recovery-incomplete-v1/installed-v2")
SHIP = Path("G:/NexusQualification/state-recreation-installed-v2")
TARGET = SHIP / "target"
CUSTODY = json.loads((REPO / "docs/web-control-centre/evidence/state-recreation-v1/installed-v2-custody.json").read_bytes())
assert os.name == "nt" and sys.dont_write_bytecode and sys.flags.isolated
assert json.loads((SHIP / "custody.json").read_bytes()) == CUSTODY


def package():
    files = {p.relative_to(TARGET).as_posix(): sha256(p.read_bytes()).hexdigest()
             for p in (TARGET / "nexus").rglob("*") if p.is_file()}
    assert len(files) == 95 and files == CUSTODY["package"]
    return files


before_package = package()
assert sha256((SHIP / "artifacts/nexus_router-0.1.0-py3-none-any.whl").read_bytes()).hexdigest() == (
    "302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33")
ROOT.mkdir(exist_ok=False)
os.environ.update(TEMP=str(ROOT), TMP=str(ROOT), LOCALAPPDATA=str(ROOT),
                  PYTHONDONTWRITEBYTECODE="1")
sys.path.insert(0, str(TARGET))
armed = False
writes = []
blocked = []
token_reads = 0
allowed_write_path = None
local_hostname_queries = 0


def normalize_write_path(path):
    return os.path.normcase(os.path.realpath(os.path.abspath(os.fsdecode(path))))


def guard(event, args):
    global token_reads, local_hostname_queries
    # platform.system() in aiohttp's cold import queries local OS metadata.
    # No address argument, DNS, socket transport or hostname value is exported.
    if event == "socket.gethostname" and args == () and local_hostname_queries == 0:
        local_hostname_queries += 1
        return
    if event.startswith("socket.") and event != "socket.__new__":
        blocked.append(event)
        raise RuntimeError("network_forbidden")
    if (event in ("subprocess.Popen", "os.system", "os.posix_spawn", "pty.spawn")
            or event.startswith(("os.spawn", "os.startfile", "os.exec", "os.fork"))):
        blocked.append(event)
        raise RuntimeError("process_forbidden")
    if event == "open":
        flags = args[2]
        writing = bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
        is_path = isinstance(args[0], (str, bytes, os.PathLike))
        path = normalize_write_path(args[0]) if is_path else None
        reading = not bool(flags & os.O_WRONLY) or bool(flags & os.O_RDWR)
        if is_path and Path(path).name.casefold() == "bootstrap-token" and reading:
            token_reads += 1
            raise RuntimeError("token_read_forbidden")
        if armed and writing:
            # Include outside-root, same-basename and unresolvable FD opens.
            # Reject before a write rather than silently omit it from evidence.
            writes.append(path)
            if path is None or path != allowed_write_path:
                blocked.append("open.write")
                raise RuntimeError("unexpected_write_open")


sys.addaudithook(guard)
from nexus.management.bootstrap import BootstrapState, instance_lock, main, prepare_state, private_write
from nexus.management.state_recreation import MARKER


def snapshot(directory):
    # Token contents are never read. Track its inode/size/timestamps instead.
    result = {}
    for path in directory.rglob("*"):
        if path.is_dir():
            result[path.relative_to(directory).as_posix() + "/"] = "directory"
        elif path.is_file() and path.name != ".management.lock":
            stat = path.stat()
            result[path.relative_to(directory).as_posix()] = (
                (stat.st_ino, stat.st_size, stat.st_mtime_ns) if path.name == "bootstrap-token"
                else sha256(path.read_bytes()).hexdigest())
    return result


complete, partial = ROOT / "complete-marked", ROOT / "partial-marked"
with instance_lock(complete):
    prepare_state(complete)
    private_write(complete / MARKER, b"incomplete\n", create_only=True)
with instance_lock(partial):
    private_write(partial / "instance-id", b"00000000-0000-0000-0000-000000000001\n", create_only=True)
    private_write(partial / "configuration.json", b"{}\n", create_only=True)
    private_write(partial / MARKER, b"incomplete\n", create_only=True)
snapshots = {p: snapshot(p) for p in (complete, partial)}
rows = []
cases = [
    ("complete_marked_start", complete, ["--state-dir", str(complete), "--port", "18911"],
     "Incomplete state recreation. Keep this directory for recovery review; do not start it."),
    ("partial_marked_start", partial, ["--state-dir", str(partial), "--port", "18911"],
     "Incomplete state recreation. Keep this directory for recovery review; do not start it."),
    ("marked_source_recreate", complete, ["--state-dir", str(ROOT / "absent-copy"),
      "--recreate-from", str(complete), "--port", "18911"],
     "Incomplete recovery source is not supported."),
]
for label, directory, argv, message in cases:
    stdout, stderr = io.StringIO(), io.StringIO()
    writes.clear()
    allowed_write_path = normalize_write_path(directory / ".management.lock")
    armed = True
    try:
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(argv)  # Actual installed parser, locks and bootstrap. No mocks.
    finally:
        armed = False
    assert code == 1 and stdout.getvalue() == "" and stderr.getvalue() == message + "\n"
    assert not blocked and token_reads == 0
    assert writes and set(writes) == {allowed_write_path}
    assert snapshot(directory) == snapshots[directory] and (directory / MARKER).exists()
    assert not (ROOT / "absent-copy").exists()
    # Verify OS lock was released, not merely a returned error.
    with instance_lock(directory):
        pass
    rows.append({"case": label, "exit": code, "exact_recovery_diagnostic": True,
                 "stdout_empty": True, "state_unchanged": True, "marker_retained": True,
                 "only_exact_current_lock_write_opens": True, "lock_reacquired": True})
assert package() == before_package
assert all(getattr(m, "__file__", None) is None or
           Path(m.__file__).resolve().is_relative_to(TARGET.resolve())
           for name, m in sys.modules.items() if name == "nexus" or name.startswith("nexus."))
report = {"status": "PASS_SCOPED_INSTALLED_INCOMPLETE_RECOVERY_REFUSAL",
          "cases": rows, "exact_installed_package_files": 95,
          "wheel_sha256": CUSTODY["wheel_sha256"],
          "blocked_events": blocked, "token_reads": token_reads,
          "local_hostname_queries": local_hostname_queries,
          "scope": "Actual retained95 installed main/argparse/native locks; two marked startup refusals and marked-source recreate refusal. No web.run_app/create_app mock, listener, HTTP, desktop, Docker, VPN or automatic recovery. Fresh fixture key hashed only as fixture owner; no token contents read. Python audit is not an OS sandbox."}
(ROOT / "public-results.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
