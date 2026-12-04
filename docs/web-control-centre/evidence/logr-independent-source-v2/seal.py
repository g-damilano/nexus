"""Deterministic public-safe packet and exact archive readback; no test execution."""
import hashlib
import json
from pathlib import Path
import zipfile

root = Path(__file__).parent
sha = lambda data: hashlib.sha256(data).hexdigest()
frozen = json.loads((root/"frozen-inputs.json").read_text())
for path,pin in frozen["files"].items():
    assert sha((root/"input"/path).read_bytes()) == pin["sha256"]
original = Path("G:/NexusQualification/logr-independent-v1/logr-independent-critical-v1.zip")
assert sha(original.read_bytes()) == "07b2727b25c8d3e37d35e14dbad1ee88ee8c6b5caf38eb23a9be2d157b224572"
stages = ("first","matching","pure","retry","filter_failure")
results = [json.loads((root/(stage+"-execution.json")).read_text()) for stage in stages]
assert all(result["accepted_execution"] for result in results)
files = [
    "REVIEW.md", "recover.py", "run.py", "seal.py", "frozen-inputs.json",
    "replay-plan.json", "first-facts.json",
    "input/src/nexus/observability/runtime_logs.py",
    "input/tests/test_independent_preformat.py",
    "input/tests/test_runtime_log_prefilter.py",
]
files += [stage+"-execution.json" for stage in stages]
manifest = {name:{"sha256":sha((root/name).read_bytes()), "bytes":(root/name).stat().st_size} for name in files}
(root/"SHA256-MANIFEST.json").write_text(json.dumps(manifest, indent=2))
files.append("SHA256-MANIFEST.json")
archive = root/"logr-independent-v2-source-pass-shipping-hold.zip"
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as out:
    for name in sorted(files):
        info = zipfile.ZipInfo(name, date_time=(1980,1,1,0,0,0))
        info.compress_type = zipfile.ZIP_DEFLATED
        out.writestr(info, (root/name).read_bytes())
with zipfile.ZipFile(archive) as readback:
    sealed = json.loads(readback.read("SHA256-MANIFEST.json"))
    assert set(readback.namelist()) == set(sealed)|{"SHA256-MANIFEST.json"}
    assert all(sha(readback.read(name)) == pin["sha256"] and len(readback.read(name)) == pin["bytes"] for name,pin in sealed.items())
digest = sha(archive.read_bytes())
(root/(archive.name+".sha256")).write_text(digest+"  "+archive.name+"\n")
print(json.dumps({"status":"PASS_SCOPED_SOURCE / SHIPPING HOLD", "zip":str(archive),
                  "sha256":digest, "pinned_files_verified":len(sealed),
                  "original_fail_zip_unchanged":True}, indent=2))
