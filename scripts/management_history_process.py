"""Owned separate-process crash/restart replay; no listener, network or VPN.

The existing offline pytest guard stays unchanged. This standalone qualification
permits only its exact worker command; workers prohibit network and child launch.
Python audit hooks are defensive allowlists, not an OS sandbox or power-loss test.
"""
from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import time


STOPS = ("snapshot_partial", "snapshot_pending", "snapshot_replaced",
         "repair_archive", "repair_temporary", "repair_replaced",
         "repair_pending_removed", "archive_removed", "review", "writer")
MODES = ("seed", "probe", "append", "damage", "repair", "archive", "review", "writer")
NETWORK = {"socket.bind", "socket.connect", "socket.getaddrinfo", "socket.sendto",
           "socket.gethostbyname", "socket.gethostbyaddr"}
PROCESSES = {"subprocess.Popen", "os.system", "os.posix_spawn"}
SERVICE = dict(service_id="synthetic-service", desired_revision=1, port=19080,
               endpoint_ids=["synthetic:endpoint"], region="synthetic")
WORKER_PYTHON = sys._base_executable if os.name == "nt" else sys.executable
DEPENDENCIES = (Path(sys.prefix) / "Lib/site-packages" if os.name == "nt" else
                Path(sys.prefix) / f"lib/python{sys.version_info.major}.{sys.version_info.minor}/site-packages")
HARNESS_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def command(installed, state, mode, stop=""):
    if mode not in MODES or stop not in ("", *STOPS):
        raise ValueError("unsupported worker operation")
    return [WORKER_PYTHON, "-P", "-S", str(Path(__file__).resolve()), "--worker",
            "--dependencies", str(DEPENDENCIES.resolve()),
            "--installed", str(Path(installed).resolve()), "--state", str(Path(state).resolve()),
            "--mode", mode, "--stop", stop]


def approved_launch(args, expected, cwd, env):
    """Exact argv, executable, isolated cwd and explicit environment only."""
    executable, argv, actual_cwd, actual_env = args
    argv_matches = (argv == subprocess.list2cmdline(expected) if os.name == "nt" and type(argv) is str
                    else type(argv) in (list, tuple) and list(argv) == expected)
    return (executable is not None
            and str(Path(executable).resolve()) == str(Path(WORKER_PYTHON).resolve())
            and argv_matches and actual_cwd == str(cwd) and actual_env == env)


def emit(value):
    print(json.dumps(value, allow_nan=False), flush=True)


def worker(args):
    state_path = args.state.resolve()
    owner = state_path.parent
    if (not owner.name.startswith("nexus-history-process-")
            or not re.fullmatch("[0-9a-f]{32}", (owner / ".owner").read_text())
            or state_path.name not in STOPS):
        raise ValueError("worker requires a newly owned qualification directory")
    sys.path[:0] = [str(args.installed.resolve()), str(args.dependencies.resolve())]
    for key in tuple(os.environ):
        if key.startswith("NEXUS_") or key in {"VPN_LIBRARY_PATH", "PYTHONPATH"}:
            del os.environ[key]
    os.environ["NEXUS_REGIONS_DIR"] = str(state_path / "profiles")
    os.environ["VPN_LIBRARY_PATH"] = str(state_path / "profiles")
    os.environ["NEXUS_DNS_STATE"] = str(state_path / "fixture-dns.json")
    blocked = []
    def guard(event, values):
        if event in NETWORK | PROCESSES:
            blocked.append(event)
            raise RuntimeError("Qualification worker blocked " + event)
    sys.addaudithook(guard)
    from nexus.management.bootstrap import prepare_state, private_write
    from nexus.management.server import Management
    from nexus.management.history_recovery import HistoryRecovery
    from nexus.management.archive_custody import ArchiveCustody
    from nexus.management.service_control import ServiceIntent, ControlError
    import nexus.management.diagnostic_history as history_module
    import nexus.management.history_recovery as repair_module
    import aiohttp
    import cryptography
    state = prepare_state(state_path)
    manager = Management(state, 8765)  # No listener or runtime factory.
    diagnostics = manager.diagnostics
    store = diagnostics._store
    backup_path = state_path / "fixture-backup.json"
    review_path = state_path / "fixture-review.json"
    old_session_path = state_path / "fixture-session"
    imports = all(Path(module.__file__).resolve().is_relative_to(args.installed.resolve())
                  for name, module in tuple(sys.modules.items())
                  if (name == "nexus" or name.startswith("nexus.")) and getattr(module, "__file__", None))
    assert imports
    dependencies = all(Path(module.__file__).resolve().is_relative_to(args.dependencies.resolve())
                       for module in (aiohttp, cryptography))
    assert dependencies

    def pause(point):
        if args.stop != point:
            return
        emit(dict(checkpoint=point, pid=os.getpid(), installed_imports=imports,
                  dependencies=dependencies, guard_events=blocked, harness_sha256=HARNESS_SHA256))
        if sys.stdin.buffer.read(1) != b"g":
            raise RuntimeError("Qualification checkpoint was not released")

    def observe():
        intent = ServiceIntent(SERVICE["service_id"], "a"*64, 1, 19080,
                               tuple(SERVICE["endpoint_ids"]), "synthetic")
        binding = ((intent, intent), (("synthetic-profile",), ("synthetic-profile",)), object(), object())
        diagnostics._binding = lambda proxy, route: binding
        completed = diagnostics.begin(object(), {"proxy_port_route": 19080})
        assert callable(completed)
        completed(dict(execution_scope="live", status="success",
                       endpoint="synthetic:endpoint", status_code=503))

    recovery = HistoryRecovery(state, diagnostics, manager.store)
    original_write = history_module.private_write
    original_replace = os.replace
    original_sync = repair_module._sync
    original_unlink = Path.unlink

    def write(path, raw, **kwargs):
        if path.name.startswith(".history-") and args.stop == "snapshot_partial":
            original_write(path, raw[:len(raw)//2], **kwargs)
            pause("snapshot_partial")
        original_write(path, raw, **kwargs)
        if path.name.startswith(".history-"):
            pause("snapshot_pending")
        if path.name.startswith(".restore-"):
            pause("repair_temporary")

    def replace(source, target):
        original_replace(source, target)
        if Path(source).name.startswith(".history-"):
            pause("snapshot_replaced")
        if Path(source).name.startswith(".restore-"):
            pause("repair_replaced")

    def sync(directory):
        original_sync(directory)
        pause("repair_archive")

    def unlink(path, *values, **kwargs):
        result = original_unlink(path, *values, **kwargs)
        if path.name == ".history-interrupted":
            pause("repair_pending_removed")
        if re.fullmatch(r"recovery-[0-9a-f]{32}\.nxbak", path.name):
            pause("archive_removed")
        return result

    # Hooks are local test seams in this process, installed after real startup.
    history_module.private_write = repair_module.private_write = write
    os.replace = replace
    repair_module._sync = sync
    Path.unlink = unlink
    if args.mode == "seed":
        observe()
        private_write(backup_path, json.dumps(recovery.backup()).encode())
    elif args.mode == "damage":
        private_write(store.path, b'{"schema":999,"synthetic":"preserve crash evidence"}')
        private_write(store.directory / ".history-interrupted", b"synthetic interrupted pending")
    elif args.mode in {"append", "writer"}:
        if args.mode == "writer":
            pause("writer")
        observe()
    elif args.mode in {"repair", "review"}:
        preview = recovery.preview(json.loads(backup_path.read_bytes()), "fixture-operator")
        private_write(review_path, json.dumps(preview).encode())
        capability = secrets.token_urlsafe(32)
        manager.sessions[hashlib.sha256(capability.encode()).hexdigest()] = (time.time()+60, "fixture-csrf")
        private_write(old_session_path, capability.encode())
        pause("review")
        if args.mode == "repair":
            recovery.confirm(preview["preview_token"], "fixture-operator")
    elif args.mode == "archive":
        custody = ArchiveCustody(recovery)
        entry = custody.inventory()["archives"][0]
        exported = custody.export(entry["archive_id"], "fixture-operator")
        preview = custody.preview(exported["export_token"], "fixture-operator", True)
        custody.confirm(preview["preview_token"], "fixture-operator")
    projection = diagnostics.snapshot(SERVICE, "a"*64)
    stale_review_rejected = None
    if args.mode == "probe" and review_path.exists():
        try:
            recovery.confirm(json.loads(review_path.read_bytes())["preview_token"], "fixture-operator")
        except ControlError as error:
            stale_review_rejected = error.reason == "history_preview_required"
        assert stale_review_rejected
    session_revoked = None
    if args.mode == "probe" and old_session_path.exists():
        from types import SimpleNamespace
        request = SimpleNamespace(headers={"X-Nexus-Session": old_session_path.read_text()})
        session_revoked = manager.session(request) is None
        assert session_revoked
    if args.mode == "probe":
        assert projection["availability"] == "unknown"
        assert all(i["before_restart"] for i in projection["history"])
        if projection["history"]:  # Every seeded observation is a failed request.
            assert projection["incidents"]
        assert all(i["state"] == "coverage_lost" and i["resolved_at"] is None
                   for i in projection["incidents"])
    evidence_hashes = []
    for path in sorted(store.directory.glob("recovery-*.nxbak")):
        evidence = json.loads(recovery._evidence_cipher.decrypt(
            store._read_file(path, recovery.MAX_EVIDENCE_BYTES)))
        evidence_hashes.append(dict(main=None if evidence["main"] is None else
            hashlib.sha256(base64.b64decode(evidence["main"])).hexdigest(),
            pending={item["name"]: hashlib.sha256(base64.b64decode(item["content"])).hexdigest()
                     for item in evidence["pending"]}))
    emit(dict(pid=os.getpid(), mode=args.mode, installed_imports=imports,
        dependencies=dependencies, guard_events=blocked,
        harness_sha256=HARNESS_SHA256,
        history_storage=projection["history_storage"], availability=projection["availability"],
        samples=len(projection["history"]), incident_states=[i["state"] for i in projection["incidents"]],
        gaps=[i["reason"] for i in projection["gaps"]],
        pending=len(list(store.directory.glob(".history-*"))),
        restore_pending=len(list(store.directory.glob(".restore-*"))),
        archives=len(list(store.directory.glob("recovery-*.nxbak"))),
        evidence_hashes=evidence_hashes,
        stale_review_rejected=stale_review_rejected, session_revoked=session_revoked))
    assert not blocked


def run(installed):
    installed = installed.resolve()
    assert (installed / "nexus/management/history_recovery.py").is_file()
    root = Path(tempfile.mkdtemp(prefix="nexus-history-process-",
        dir=Path(os.environ["LOCALAPPDATA"]) / "Temp/opencode" if os.name == "nt" else None))
    (root / ".owner").write_text(secrets.token_hex(16))
    source = Path(__file__).read_bytes()
    assert hashlib.sha256(source).hexdigest() == HARNESS_SHA256
    worker_script = root / "worker.py"
    worker_script.write_bytes(source)
    active, events, workers = [], [], []
    launch = {"expected": None, "env": None}
    def guard(event, values):
        if event == "subprocess.Popen":
            if approved_launch(values, launch["expected"], root, launch["env"]):
                return
        elif event not in NETWORK | PROCESSES:
            return
        events.append(event)
        raise RuntimeError("Qualification parent blocked " + event)
    sys.addaudithook(guard)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("NEXUS_") and k not in {"VPN_LIBRARY_PATH", "PYTHONPATH"}}
    env["PYTHONNOUSERSITE"] = "1"
    pool = ThreadPoolExecutor(max_workers=1)

    def start(case, mode, stop=""):
        argv = command(installed, root / case, mode, stop)
        argv[3] = str(worker_script)  # Immutable owned copy, never a caller script.
        launch.update(expected=argv, env=env)
        child = subprocess.Popen(argv, executable=WORKER_PYTHON, cwd=str(root), env=env, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        active.append(child)
        return child

    def finish(child, *, killed=False):
        stdout, stderr = child.communicate(timeout=30)
        workers.append(dict(instance=len(workers)+1, pid=child.pid,
                            exit=child.returncode, deliberately_killed=killed))
        active.remove(child)
        if killed:
            assert child.returncode != 0
        if stderr or (not killed and child.returncode != 0):
            (root / f"worker-{child.pid}-failure.log").write_text(stdout + stderr)
            raise AssertionError("Owned qualification worker failed; private evidence retained")
        rows = [json.loads(line) for line in stdout.splitlines() if line]
        for row in rows:
            assert row["pid"] == child.pid
            assert row["pid"] != os.getpid()
            assert row["installed_imports"] and row["dependencies"] and row["guard_events"] == []
            assert row["harness_sha256"] == HARNESS_SHA256
        return rows[-1] if rows else None

    def normal(case, mode):
        return finish(start(case, mode))

    def parked(case, mode, stop):
        child = start(case, mode, stop)
        line = pool.submit(child.stdout.readline).result(timeout=30)
        if not line:
            finish(child)  # Retain the worker's actual error, not just JSON EOF.
            raise AssertionError("Worker exited before its required checkpoint")
        value = json.loads(line)
        assert value["checkpoint"] == stop and value["pid"] == child.pid
        assert value["guard_events"] == [] and value["installed_imports"] and value["dependencies"]
        assert value["harness_sha256"] == HARNESS_SHA256
        return child

    def canonical(case):
        base = root / case
        return {name: (base / name).read_bytes() for name in
                ("configuration.json", "instance-id", "credential.key") if (base / name).is_file()}

    report = dict(platform=sys.platform, python=sys.version, harness_sha256=HARNESS_SHA256,
        immutable_worker_copy=True, scenarios=[], workers=workers,
        guard_events=events, synthetic_observations=True,
        scope="Separate owned Python processes; forced termination at instrumented file boundaries; no listener, network, VPN or runtime start",
        limits="Not power loss, kernel crash, Linux certification, full installation or independent live evidence")
    try:
        for case in STOPS:
            normal(case, "seed")
            protected = canonical(case)
            assert len(protected) == 3
            if case.startswith("repair_") or case == "archive_removed":
                normal(case, "damage")
            displaced = None
            if case.startswith("repair_"):
                displaced = dict(main=hashlib.sha256(
                    (root / case / "diagnostic-history/history.json").read_bytes()).hexdigest(),
                    pending={".history-interrupted": hashlib.sha256(
                        (root / case / "diagnostic-history/.history-interrupted").read_bytes()).hexdigest()})
            if case == "archive_removed":
                normal(case, "repair")
            mode = ("append" if case.startswith("snapshot_") else
                    "repair" if case.startswith("repair_") else
                    "archive" if case == "archive_removed" else case)
            if case == "writer":
                child = parked(case, mode, case)
                normal(case, "append")
                before = (root / case / "diagnostic-history/history.json").read_bytes()
                child.stdin.write("g"); child.stdin.flush()
                result = finish(child)
                assert result["history_storage"] == "unavailable"
                assert (root / case / "diagnostic-history/history.json").read_bytes() == before
            else:
                child = parked(case, mode, case)
                child.kill()
                finish(child, killed=True)
            result = normal(case, "probe")
            assert result["samples"] == (2 if case in {"snapshot_replaced", "writer"} else 1
                                         if case not in {"repair_archive", "repair_temporary"} else 0)
            assert canonical(case) == protected
            if displaced is not None:
                assert displaced in result["evidence_hashes"]
            recovered = None
            if (case.startswith("snapshot_") and case != "snapshot_replaced"
                    or case in {"repair_archive", "repair_temporary", "repair_replaced"}):
                directory = root / case / "diagnostic-history"
                expected = dict(main=hashlib.sha256((directory / "history.json").read_bytes()).hexdigest(),
                    pending={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                             for pattern in (".history-*", ".restore-*") for p in directory.glob(pattern)})
                if case.startswith("snapshot_"):
                    assert result["pending"] == 1 and result["history_storage"] == "unavailable"
                normal(case, "repair")
                recovered = normal(case, "probe")
                assert recovered["history_storage"] == "durable"
                assert expected in recovered["evidence_hashes"]
                assert recovered["pending"] == recovered["restore_pending"] == 0
            if case == "archive_removed":
                assert result["archives"] == 0
            assert canonical(case) == protected
            report["scenarios"].append(dict(checkpoint=case, outcome="PASS", restarted=result,
                                           guided_recovery=recovered, canonical_preserved=True))
        # OSes may reuse a PID after exit. Each launch/handle/handshake is bound
        # independently; global PID uniqueness is not a valid acceptance metric.
        assert sum(w["deliberately_killed"] for w in workers) == len(STOPS)-1
        report["outcome"] = "PASS"
    except Exception as error:
        report["outcome"] = "FAIL"
        report["failure_checkpoint"] = case
        report["failure_type"] = type(error).__name__
        raise
    finally:
        for child in active:
            child.kill()
            child.communicate(timeout=30)
        pool.shutdown(wait=True)
        (root / "report.json").write_text(json.dumps(report, indent=2)+"\n")
        print(str(root), flush=True)
    return root


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--dependencies", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--state", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--mode", choices=MODES, help=argparse.SUPPRESS)
    parser.add_argument("--stop", default="", choices=("", *STOPS), help=argparse.SUPPRESS)
    args = parser.parse_args()
    worker(args) if args.worker else run(args.installed)
