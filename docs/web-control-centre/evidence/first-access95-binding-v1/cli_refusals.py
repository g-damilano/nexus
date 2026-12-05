"""Only early-refusal entry cases; no successful launch or desktop operation."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

REPO = Path(__file__).resolve().parents[4]
ROOT = Path("G:/NexusQualification/first-access95-binding-v1/cli")
PS = "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"
SOURCE = "scripts/first-access-v1/New-FirstAccessCandidate.ps1"
PINS = {
    SOURCE: ("3e75c2625ee3cc5e2a11ebe7beacb2c0ff5b55ada362a568c99f4030f003b0fb",
             "89ad0bdcdba4d3a79ed05572994f5c90869e1f3e2dbb43c0c95df39532043d54"),
    "scripts/Manage-NexusManagementCandidate.ps1": (
        "314ab91148bc5bdaba3428894578f4bf06acb6b6dc9a10d05f8336714fa787cb",
        "86b80e09fbf06a720e969360438d84a4461eba311c5ce78ff7d9f23e99deb691"),
    "scripts/Start-NexusManagementCandidate.ps1": (
        "a2d8fd9a56ac0f96b8de3ef42d27a9547e4695f004e09f5682efe641bb4744fd",
        "da78060a4059e83b271e31e734cb97da14440705caed0ff956a6603daa30463e"),
}
assert os.name == "nt" and sys.dont_write_bytecode and sys.flags.safe_path
before = {p: sha256((REPO / p).read_bytes()).hexdigest() for p in PINS}
assert all(before[p] in pins for p, pins in PINS.items())
ROOT.mkdir(exist_ok=False)
env = dict(os.environ, TEMP=str(ROOT), TMP=str(ROOT), LOCALAPPDATA=str(ROOT),
           PYTHONDONTWRITEBYTECODE="1", PSModuleAnalysisCachePath=str(ROOT / "module-cache.bin"))
active = None
spawns = 0


def guard(event, args):
    global spawns
    if event == "subprocess.Popen":
        if (active is not None and args[0] == PS
                and args[1] == subprocess.list2cmdline(active) and args[2] == str(ROOT)
                and args[3] is env and spawns < 3):
            spawns += 1
            return
    elif not event.startswith("socket.") and event not in ("os.system", "os.posix_spawn"):
        return
    raise RuntimeError("Refusal qualifier scope blocked")


sys.addaudithook(guard)
cases = []
image = "sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14"
for label, selected, name, consent in (
    ("no_consent", image, "nexus-fa95-cli", False),
    ("unsupported_image", "sha256:" + "f" * 64, "nexus-fa95-cli", True),
    ("invalid_descriptor", image, "../not-allowed", True),
):
    bundle, evidence = ROOT / (label + "-bundle"), ROOT / (label + "-evidence")
    assert not bundle.exists() and not evidence.exists()
    command = [PS, "-NoProfile", "-NonInteractive", "-File", str(REPO / SOURCE),
               "-BundleDirectory", str(bundle), "-EvidenceDirectory", str(evidence),
               "-InstanceName", name, "-StateVolume", "nexus-fa95-cli-state",
               "-Port", "18900", "-ImageId", selected]
    if consent:
        command.append("-ApproveCreation")
    active = command
    process = None
    try:
        process = subprocess.Popen(command, executable=PS, cwd=str(ROOT), env=env,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        stdout, stderr = process.communicate(timeout=30)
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
    result = json.loads(stdout.decode("utf-8-sig"))
    assert process.returncode == 1 and not stderr
    assert result["outcome"] == "UNKNOWN" and result["code"] == "first_access_bundle_unverified"
    assert not bundle.exists() and not evidence.exists()
    cases.append({"case": label, "exit": 1, "bundle_absent": True, "evidence_absent": True})
assert before == {p: sha256((REPO / p).read_bytes()).hexdigest() for p in PINS}
report = {
    "status": "PASS_SCOPED_EARLY_REFUSALS", "cases": cases, "parent_ps_children": spawns,
    "source_bytes_unchanged": True, "source_sha256": before,
    "scope": "Three real early-refusal entrypoints; no positive creator, Docker, signing, shortcut, desktop or token execution. No child/OS-wide trace is claimed.",
}
(ROOT / "public-results.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
