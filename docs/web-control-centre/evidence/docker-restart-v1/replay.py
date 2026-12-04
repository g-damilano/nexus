"""Read-only first prerequisite for the exact Docker restart source/image pair."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[4]
BASE = "0787338cbf8d4950a1b01e1864c69f1e785d3512"
IMAGE = "sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1"
SOURCES = {
    "Start-NexusManagementCandidate.ps1":
        "1f0032df723aee895b5bf1eb293fc773071bd36ec89c231366096d7d1e037bee",
    "Manage-NexusManagementCandidate.ps1":
        "86b80e09fbf06a720e969360438d84a4461eba311c5ce78ff7d9f23e99deb691",
}
POWERSHELL = Path("C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe")
NATIVE = r'''
param([string]$Bundle,[string]$Image,[string]$Instance,[string]$Volume,[string]$Evidence)
$ErrorActionPreference='Stop'
$version=($PSVersionTable.PSVersion.Major -eq 5 -and $PSVersionTable.PSVersion.Minor -eq 1)
$x64=([IntPtr]::Size -eq 8)
if (-not ($version -and $x64)) {
    @{phase='native_prerequisite';code='powershell51_x64_required';exit_code=1} | ConvertTo-Json
    exit 1
}
# Load exact adjacent source without running either script's automatic entry.
# No -ApproveCreation, no lifecycle consent, no Docker function replacement.
. (Join-Path $Bundle 'Manage-NexusManagementCandidate.ps1') -Operation Launch `
    -ImageId $Image -InstanceName $Instance -StateVolume $Volume `
    -StateTarget '/var/lib/nexus' -Port 18895 -EvidenceDirectory $Evidence -NoBrowser
$result=Invoke-NexusOwnedEntry $script:NexusOwnedRequest
$docker=@($script:NexusEventBuffer.ToArray() | Where-Object { $_.kind -ceq 'docker' })
$states=@($docker | Where-Object {
    $_.arguments[2] -cin @('create','start','stop','rm','remove','prune') -or
    $_.arguments[3] -cin @('create','start','stop','rm','remove','prune')
})
[ordered]@{
    phase='source_plan_native';powershell51=$version;x64=$x64
    outcome=$result.outcome;code=$result.code;adapter_exit_code=$result.exit_code
    creation_approval_supplied=$false;management_change_approval_supplied=$false
    docker_events=$docker.Count;docker_state_events=$states.Count
    creation_evidence_exists=(Test-Path -LiteralPath $Evidence)
} | ConvertTo-Json -Depth 5
exit $result.exit_code
'''


def main(output):
    output.mkdir(parents=True, exist_ok=False)
    facts = {
        "status": "HOLD", "phase": "source_materialization", "requested_image": IMAGE,
        "stateful_attempts": 0, "fresh_labs": 0, "restart_transitions": 0,
        "http_requests": 0,
    }
    started = time.monotonic()
    try:
        assert os.name == "nt" and sys.dont_write_bytecode
        assert sys.version.split()[0] == "3.12.10"
        bundle = output / "bundle"
        bundle.mkdir()
        for name in ("temp", "cache", "local/Temp/opencode", "logs"):
            (output / name).mkdir(parents=True, exist_ok=False)
        git = [
            "git", "-c", "safe.directory=" + ROOT.as_posix(),
            "-c", "core.commitGraph=false", "-C", str(ROOT),
        ]
        records = {}
        for name, expected in SOURCES.items():
            raw = subprocess.check_output(git + ["cat-file", "blob", BASE + ":scripts/" + name])
            assert sha256(raw).hexdigest() == expected and b"\r\n" not in raw
            (bundle / name).write_bytes(raw)
            assert sha256((bundle / name).read_bytes()).hexdigest() == expected
            records[name] = {"sha256": expected, "bytes": len(raw), "raw_git_lf": True}
        facts["source_pair"] = records
        (output / "source-manifest.json").write_text(json.dumps({
            "source_commit": BASE, "files": records,
        }, indent=2) + "\n")
        native = output / "native-preflight.ps1"
        native.write_bytes(NATIVE.encode())
        facts["phase"] = "source_plan_native"
        # These proposed names authorize NO existing or new Docker operation.
        suffix = uuid4().hex[:12]
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                   TEMP=str(output / "temp"), TMP=str(output / "temp"),
                   LOCALAPPDATA=str(output / "local"),
                   PSModuleAnalysisCachePath=str(output / "cache/module-analysis.bin"))
        env.pop("PYTHONPATH", None)
        command = [
            str(POWERSHELL), "-NoProfile", "-NonInteractive", "-File", str(native),
            "-Bundle", str(bundle), "-Image", IMAGE,
            "-Instance", "nexus-depp-" + suffix, "-Volume", "nexus-state-depp-" + suffix,
            "-Evidence", str(output / "creation-evidence"),
        ]
        (output / "command-private.json").write_text(json.dumps(command, indent=2) + "\n")
        with (output / "stdout-private.txt").open("wb") as out, (output / "stderr-private.txt").open("wb") as err:
            result = subprocess.run(command, cwd=output, env=env, stdout=out, stderr=err, timeout=60)
        facts["native_exit_code"] = result.returncode
        text = (output / "stdout-private.txt").read_text(encoding="utf-8-sig")
        native_facts = json.loads(text)
        allowed = {
            "phase", "powershell51", "x64", "outcome", "code", "adapter_exit_code",
            "creation_approval_supplied", "management_change_approval_supplied",
            "docker_events", "docker_state_events", "creation_evidence_exists",
        }
        assert set(native_facts) <= allowed
        facts["native"] = native_facts
        facts["native_stderr_empty"] = (output / "stderr-private.txt").stat().st_size == 0
        if (result.returncode == 1 and native_facts.get("outcome") == "BLOCKED"
                and native_facts.get("code") == "image_not_qualified"
                and native_facts.get("docker_events") == 0
                and native_facts.get("docker_state_events") == 0
                and native_facts.get("creation_evidence_exists") is False):
            facts["hold"] = "requested_image_excluded_by_unchanged_owned_core_plan"
        else:
            facts["hold"] = "unexpected_native_prerequisite_result_requires_review"
        # STOP regardless: no stateful fallback exists in this blocked-prefix recipe.
        facts["NOT_RUN"] = [
            "daemon_context_image_storage_acl_port_preflight",
            "creation_consent_and_launch", "fresh_authority", "canonical_http_seed",
            "private_state_reads", "guarded_stop_start", "persistence_auth_rotation",
            "final_guarded_stop",
        ]
    except Exception:
        facts["hold"] = "source_or_native_tool_prerequisite_unavailable"
        facts["NOT_RUN_suffix"] = True
    finally:
        facts["outer_elapsed_seconds"] = round(time.monotonic() - started, 3)
        (output / "results.json").write_text(json.dumps(facts, indent=2) + "\n")
        print(json.dumps(facts, indent=2))
    return 1


if __name__ == "__main__":
    assert len(sys.argv) == 3 and sys.argv[1] == "--output"
    destination = Path(sys.argv[2]).resolve()
    assert destination.is_relative_to(Path("G:/NexusQualification").resolve())
    raise SystemExit(main(destination))
