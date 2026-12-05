"""Source-free first-access preflight only; one approved early source refusal."""
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

REPO = Path(__file__).resolve().parents[4]
ROOT = Path("G:/NexusQualification/first-access-preflight-v1/installed")
PS = "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE / "source-pins.json").read_bytes())
assert os.name == "nt" and sys.dont_write_bytecode and sys.flags.safe_path
assert not os.environ.get("DOCKER_HOST")
assert all(sha256((REPO / n).read_bytes()).hexdigest() == h for n, h in PINS.items())
ROOT.mkdir(exist_ok=False)
flat, incomplete = ROOT / "distribution", ROOT / "incomplete"
flat.mkdir()
incomplete.mkdir()
for n in PINS:
    b = (REPO / n).read_bytes()
    (flat / Path(n).name).write_bytes(b)
    if Path(n).name != "NativeFirstAccess.cs":
        (incomplete / Path(n).name).write_bytes(b)
before = {p.name: sha256(p.read_bytes()).hexdigest() for p in flat.iterdir()}
assert len(before) == 8
local = ROOT / "local"
(local / "Temp/opencode").mkdir(parents=True)
env = dict(os.environ, TEMP=str(ROOT), TMP=str(ROOT), LOCALAPPDATA=str(local),
           PYTHONDONTWRITEBYTECODE="1", PSModuleAnalysisCachePath=str(ROOT / "module-cache.bin"))
active = None
probe = None
spawns = binds = 0


def guard(event, args):
    global spawns, binds
    if event == "subprocess.Popen":
        if (active is not None and args[0] == PS and args[1] == subprocess.list2cmdline(active)
                and args[2] == str(ROOT) and args[3] is env and spawns < 6):
            spawns += 1
            return
    elif event == "socket.bind":
        if args[0] is probe and args[1] == ("127.0.0.1", 18908) and binds == 0:
            binds += 1
            return
    elif not event.startswith("socket.") or event == "socket.__new__":
        if event not in ("os.system", "os.posix_spawn"):
            return
    raise RuntimeError("qualification_scope_blocked")


sys.addaudithook(guard)
results = []
image = "sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14"
bundle, evidence = ROOT / "absent-bundle", ROOT / "absent-evidence"


def case(label, folder, extra, expected, exit_code, selected_bundle=bundle):
    global active
    assert not bundle.exists() and not evidence.exists()
    command = [PS, "-NoProfile", "-NonInteractive", "-File",
               str(folder / "New-FirstAccessCandidate.ps1"),
               "-BundleDirectory", str(selected_bundle), "-EvidenceDirectory", str(evidence),
               "-InstanceName", "nexus-fa-preflight95-v1", "-StateVolume", "nexus-fa-preflight95-v1-state",
               "-Port", "18908", "-ImageId", image, "-NetworkSubnet", "10.254.253.64/28", *extra]
    active = command
    process = None
    try:
        process = subprocess.Popen(command, executable=PS, cwd=str(ROOT), env=env,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        stdout, stderr = process.communicate(timeout=90)
    except (OSError, subprocess.TimeoutExpired):
        (ROOT / "uncertain-child.json").write_text(json.dumps({
            "label": label, "pid": process.pid if process else None,
            "exit": process.returncode if process else None,
        }))
        raise
    finally:
        active = None
    (ROOT / (label + "-stdout.json")).write_bytes(stdout)
    (ROOT / (label + "-stderr.txt")).write_bytes(stderr)
    reply = json.loads(stdout.decode("utf-8-sig"))
    assert process.returncode == exit_code and not stderr
    assert reply["code"] == expected
    assert not bundle.exists() and not evidence.exists()
    if "-CheckPrerequisites" in extra:
        assert reply["creation_authorized"] is False and reply["resources_created"] is False
        assert reply["health_verified"] is False
    if label == "ready":
        assert reply["outcome"] == "PREREQUISITES_VERIFIED"
        assert reply["protected_first_access_verified"] is False
        assert reply["plan"]["image"] == image and reply["plan"]["network_subnet"] == "10.254.253.64/28"
    results.append({"case": label, "code": expected, "exit": exit_code,
                    "bundle_absent": True, "evidence_absent": True})


case("conflict", flat, ["-CheckPrerequisites", "-ApproveCreation"], "preflight_creation_conflict", 1)
case("ready", flat, ["-CheckPrerequisites"], "snapshot_only_review_then_approve", 0)
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as bound:
    probe = bound
    try:
        bound.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        bound.bind(("127.0.0.1", 18908))
        bound.listen(1)
        case("occupied", flat, ["-CheckPrerequisites"], "prerequisite_port_failed", 1)
    finally:
        probe = None
case("existing_bundle", flat, ["-CheckPrerequisites"], "first_access_prerequisite_bundle_failed", 1, flat)
case("missing_source", incomplete, ["-CheckPrerequisites"], "first_access_prerequisite_sources_failed", 1)
case("approved_missing_source", incomplete, ["-ApproveCreation"], "first_access_bundle_unverified", 1)
assert before == {p.name: sha256(p.read_bytes()).hexdigest() for p in flat.iterdir()}
assert all(sha256((REPO / n).read_bytes()).hexdigest() == h for n, h in PINS.items())
assert spawns == 6 and binds == 1
report = {"status": "PASS_SCOPED_SOURCE_FREE_FIRST_ACCESS_PREFLIGHT", "cases": results,
          "source_bytes_unchanged": True, "flat_distribution_files": before,
          "parent_ps_children": spawns, "occupied_fixture_binds": binds,
          "token_reads": 0, "desktop_calls": 0, "ownership_issued": False,
          "scope": "Six real source-free creator entries, five preflights and one approved early source refusal. No positive creation, key/capsule/shortcut/token/browser path. Parent audit is not an OS-wide child trace."}
(ROOT / "public-results.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
