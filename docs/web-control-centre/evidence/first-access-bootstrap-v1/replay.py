"""Actual incomplete-distribution CLI failures; no usable bootstrap or Docker."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

REPO = Path(__file__).resolve().parents[4]
ROOT = Path("G:/NexusQualification/first-access-bootstrap-v1/entries-v2")
PS = "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
BASE = "6c16bd1d9507d070dbb1bb22a24c5c55e57fb476"
CREATOR = "scripts/first-access-v1/New-FirstAccessCandidate.ps1"
MANAGER = "scripts/Manage-NexusManagementCandidate.ps1"
PINS = json.loads((Path(__file__).parent / "source-pins.json").read_bytes())
assert os.name == "nt" and sys.dont_write_bytecode and sys.flags.safe_path
assert all(sha256((REPO / n).read_bytes()).hexdigest() == h for n, h in PINS.items())
# Immutable baseline bytes are materialized before the live audit boundary.
baseline = subprocess.check_output([
    "C:/Program Files/Git/cmd/git.exe", "-c", "safe.directory=" + REPO.as_posix(),
    "-c", "core.commitGraph=false", "show", BASE + ":" + CREATOR], cwd=REPO)
ROOT.mkdir(exist_ok=False)
env = dict(os.environ, TEMP=str(ROOT), TMP=str(ROOT), LOCALAPPDATA=str(ROOT),
           PYTHONDONTWRITEBYTECODE="1", PSModuleAnalysisCachePath=str(ROOT / "module-cache.bin"))
active = None
spawns = 0


def guard(event, args):
    global spawns
    if event == "subprocess.Popen":
        if (active is not None and args[0] == PS and args[1] == subprocess.list2cmdline(active)
                and args[2] == str(ROOT) and args[3] is env and spawns < 10):
            spawns += 1
            return
    elif not event.startswith("socket.") and event not in ("os.system", "os.posix_spawn"):
        return
    raise RuntimeError("qualification_scope_blocked")


sys.addaudithook(guard)
results = []
marker = "SYNTHETIC-PRIVATE-BOOTSTRAP-CANARY"
for version, kind, mode in [
    *(("baseline", "throwing_manager", mode) for mode in ("check", "approve")),
    *(("candidate", kind, mode) for kind in
      ("missing_manager", "missing_core", "throwing_manager", "malformed_core")
      for mode in ("check", "approve")),
]:
    name = f"{version}-{kind}-{mode}"
    folder = ROOT / name / marker
    folder.mkdir(parents=True)
    (folder / "New-FirstAccessCandidate.ps1").write_bytes(
        baseline if version == "baseline" else (REPO / CREATOR).read_bytes())
    if kind in ("missing_core", "malformed_core"):
        (folder / "Manage-NexusManagementCandidate.ps1").write_bytes((REPO / MANAGER).read_bytes())
    if kind == "throwing_manager":
        (folder / "Manage-NexusManagementCandidate.ps1").write_text(f"throw '{marker}'\n")
    if kind == "malformed_core":
        (folder / "Start-NexusManagementCandidate.ps1").write_text("param(\n")
    bundle, evidence = ROOT / (name + "-absent-bundle"), ROOT / (name + "-absent-evidence")
    command = [PS, "-NoProfile", "-NonInteractive", "-File", str(folder / "New-FirstAccessCandidate.ps1"),
               "-BundleDirectory", str(bundle), "-EvidenceDirectory", str(evidence),
               "-InstanceName", "nexus-bootstrap-refusal", "-StateVolume", "nexus-bootstrap-refusal-state",
               "-Port", "18910", "-CheckPrerequisites" if mode == "check" else "-ApproveCreation"]
    assert not bundle.exists() and not evidence.exists()
    active = command
    process = None
    try:
        process = subprocess.Popen(command, executable=PS, cwd=str(ROOT), env=env,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        stdout, stderr = process.communicate(timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        (ROOT / "uncertain-child.json").write_text(json.dumps({
            "case": name, "pid": process.pid if process else None}))
        raise
    finally:
        active = None
    (ROOT / (name + "-private-stdout.txt")).write_bytes(stdout)
    (ROOT / (name + "-private-stderr.txt")).write_bytes(stderr)
    assert process.returncode == 1 and not bundle.exists() and not evidence.exists()
    if version == "baseline":
        assert not stdout.strip() and stderr and marker.encode() in stderr
        results.append({"version": version, "case": kind, "mode": mode, "exit": 1,
                        "raw_error_disclosure_reproduced": True, "new_paths_absent": True})
    else:
        assert not stderr and marker.encode() not in stdout
        reply = json.loads(stdout.decode("utf-8-sig"))
        assert set(reply) == {"outcome", "code", "phase", "exit_code", "creation_authorized",
                              "resources_created", "health_verified", "protected_first_access_verified", "recovery"}
        assert reply["outcome"] == "BLOCKED" and reply["code"] == "first_access_bootstrap_unavailable"
        assert reply["phase"] == "bootstrap" and reply["exit_code"] == 1
        assert all(reply[k] is False for k in
                   ("creation_authorized", "resources_created", "health_verified", "protected_first_access_verified"))
        results.append({"version": version, "case": kind, "mode": mode, "exit": 1,
                        "code": reply["code"], "stderr_empty": True, "canary_absent": True,
                        "new_paths_absent": True})
assert spawns == 10 and all(sha256((REPO / n).read_bytes()).hexdigest() == h for n, h in PINS.items())
report = {"status": "PASS_SCOPED_BOOTSTRAP_FAILURE_CONTAINMENT",
          "baseline": BASE, "baseline_creator_sha256": sha256(baseline).hexdigest(),
          "baseline_cases": 2, "candidate_cases": 8, "cases": results,
          "source_bytes_unchanged": True, "parent_ps_children": spawns,
          "scope": "Actual full CLI early failures with missing, controlled-throwing or unparsable bootstrap dependencies. No usable manager/core pair, Docker, authority, COM, desktop or token path. Parent audit is not an OS-wide sandbox."}
(ROOT / "public-results.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
