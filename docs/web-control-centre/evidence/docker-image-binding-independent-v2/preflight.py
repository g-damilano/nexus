"""Freeze exact two-replacement byte proof before any native execution."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).parent
frozen = json.loads((ROOT/"frozen-inputs.json").read_text())
for name,pin in frozen["bundle"].items():
    assert sha256((ROOT/"bundle"/name).read_bytes()).hexdigest() == pin["sha256"]
old = (ROOT/"bundle/baseline-core.ps1").read_bytes()
changes = [
    (b"Qualified only for the explicit local image below, Linux/amd64 and G: storage.",
     b"Qualified only for the two explicit local images below, Linux/amd64 and G: storage."),
    (b"elseif ($ImageId -cne 'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f') {",
     b"elseif ($ImageId -isnot [string] -or\n"
     b"        (-not [string]::Equals($ImageId, 'sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f', [StringComparison]::Ordinal) -and\n"
     b"         -not [string]::Equals($ImageId, 'sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1', [StringComparison]::Ordinal))) {"),
]
expected = old
for before,after in changes:
    assert expected.count(before) == 1
    expected = expected.replace(before,after)
assert expected == (ROOT/"bundle/Start-NexusManagementCandidate.ps1").read_bytes()
prior = Path("G:/NexusQualification/docker-image-binding-independent-v1/docker-image-binding-independent-v1-critical-hold.zip")
assert sha256(prior.read_bytes()).hexdigest() == frozen["prior_critical_zip_unchanged_sha256"]
with ZipFile(prior) as archive:
    assert archive.read("exactness-probe.ps1") == (ROOT/"bundle/exactness-probe.ps1").read_bytes()
(ROOT/"source-proof.json").write_text(json.dumps({
    "candidate":frozen["candidate"],"whole_core_exact_two_count_one_byte_replacements":True,
    "predicate":"type guard plus exactly two explicit StringComparison.Ordinal calls",
    "original_critical_archive_evaluator_byte_equal":True,
    "source_core_sha256":sha256(expected).hexdigest(),
    "frozen_inputs_sha256":sha256((ROOT/"frozen-inputs.json").read_bytes()).hexdigest(),
    "native_execution":"NONE; counterexample must be FIRST",
},indent=2))
print("Pre-native proof frozen: exact whole-core two replacements; original packet evaluator byte-equal.")
