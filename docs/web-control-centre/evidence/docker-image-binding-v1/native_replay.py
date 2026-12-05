"""Frozen raw-Git-LF native plan/authority tests. Never invokes Docker."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[4]
BASE = "b004acba5fb64a0d5e35b3d6ad78ce8af4bdc2c3"
PINS = {
    "Start-NexusManagementCandidate.ps1": "1f0032df723aee895b5bf1eb293fc773071bd36ec89c231366096d7d1e037bee",
    "Manage-NexusManagementCandidate.ps1": "86b80e09fbf06a720e969360438d84a4461eba311c5ce78ff7d9f23e99deb691",
}
TESTS = ("management_launch_candidate_offline.ps1", "management_owned_candidate_offline.ps1",
         "management_image_binding_offline.ps1")
PS = "C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe"


def main(output, baseline, counterexample=False):
    assert os.name == "nt" and sys.version.split()[0] == "3.12.10" and sys.dont_write_bytecode
    assert output.is_relative_to(Path("G:/NexusQualification").resolve())
    output.mkdir(parents=True, exist_ok=False)
    git = ["git", "-c", "safe.directory=" + ROOT.as_posix(),
           "-c", "core.commitGraph=false", "-C", str(ROOT)]

    def blob(spec):
        return subprocess.check_output(git + ["show", spec])

    started = time.monotonic()
    manifest = {"base": BASE, "baseline": baseline, "counterexample_first": counterexample, "files": {}}
    bundle = output / "bundle"
    bundle.mkdir()
    for name in ("temp", "cache", "local/Temp/opencode", "logs"):
        (output / name).mkdir(parents=True)
    for name, pin in PINS.items():
        original = blob(BASE + ":scripts/" + name)
        assert sha256(original).hexdigest() == pin and b"\r" not in original
        if name.startswith("Start-"):
            (bundle / "baseline-core.ps1").write_bytes(original)
        raw = original if baseline else blob(":scripts/" + name)
        if not baseline and name.startswith("Start-"):
            expected = original.replace(
                b"Qualified only for the explicit local image below, Linux/amd64 and G: storage.",
                b"Qualified only for the two explicit local images below, Linux/amd64 and G: storage."
            ).replace(
                b"elseif ($ImageId -cne 'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f') {",
                b"elseif ($ImageId -isnot [string] -or\n"
                b"        (-not [string]::Equals($ImageId, 'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f', [StringComparison]::Ordinal) -and\n"
                b"         -not [string]::Equals($ImageId, 'sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1', [StringComparison]::Ordinal))) {"
            )
            assert raw == expected, "outside_frozen_production_delta"
        else:
            assert raw == original
        assert b"\r" not in raw
        (bundle / name).write_bytes(raw)
        manifest["files"]["scripts/" + name] = {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}
    for name in TESTS:
        raw = blob(":tests/" + name) if name == TESTS[-1] else blob(BASE + ":tests/" + name)
        assert b"\r" not in raw
        (bundle / name).write_bytes(raw)
        manifest["files"]["tests/" + name] = {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}
    probe_path = "docs/web-control-centre/evidence/docker-image-binding-v1/ordinal-counterexample.ps1"
    probe = blob(":" + probe_path)
    assert sha256(probe).hexdigest() == "4e31b622beee3bc8d17f7c10a6a5841cf5b30cf67f14fe04a9469566fa4ae87f"
    (bundle / "ordinal-counterexample.ps1").write_bytes(probe)
    manifest["files"][probe_path] = {"sha256": sha256(probe).hexdigest(), "bytes": len(probe)}
    for path, record in manifest["files"].items():
        assert sha256((bundle / Path(path).name).read_bytes()).hexdigest() == record["sha256"]
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TEMP=str(output / "temp"),
               TMP=str(output / "temp"), LOCALAPPDATA=str(output / "local"),
               PSModuleAnalysisCachePath=str(output / "cache/module-analysis.bin"))
    env.pop("PYTHONPATH", None)
    command = [PS, "-NoProfile", "-NonInteractive", "-File", str(bundle / TESTS[-1]),
               "-Manager", str(bundle / "Manage-NexusManagementCandidate.ps1"),
               "-CoreHarness", str(bundle / TESTS[0]), "-OwnedHarness", str(bundle / TESTS[1]),
               "-BaselineCore", str(bundle / "baseline-core.ps1"),
               "-Root", str(output / "fixtures")]
    if baseline:
        command.append("-Baseline")
    if counterexample:
        command = [PS, "-NoProfile", "-NonInteractive", "-File",
                   str(bundle / "ordinal-counterexample.ps1"),
                   "-Core", str(bundle / "Start-NexusManagementCandidate.ps1")]
    (output / "command-private.json").write_text(json.dumps(command, indent=2) + "\n")
    with (output / "stdout-private.txt").open("wb") as out, (output / "stderr-private.txt").open("wb") as err:
        result = subprocess.run(command, cwd=output, env=env, stdout=out, stderr=err, timeout=180)
    facts = {"baseline": baseline, "counterexample_first": counterexample, "native_exit_code": result.returncode,
             "stderr_empty": (output / "stderr-private.txt").stat().st_size == 0,
             "outer_elapsed_seconds": round(time.monotonic() - started, 3)}
    if result.returncode == 0:
        facts["native"] = json.loads((output / "stdout-private.txt").read_text(encoding="utf-8-sig"))
    else:
        facts["outcome"] = "HOLD_native_failure_private_diagnostics"
    (output / "results.json").write_text(json.dumps(facts, indent=2) + "\n")
    print(json.dumps(facts, indent=2))
    return result.returncode


if __name__ == "__main__":
    assert len(sys.argv) in (3, 4) and sys.argv[1] == "--output"
    option = sys.argv[3] if len(sys.argv) == 4 else ""
    assert option in ("", "--baseline", "--counterexample-first")
    raise SystemExit(main(Path(sys.argv[2]).resolve(), option == "--baseline",
                          option == "--counterexample-first"))
