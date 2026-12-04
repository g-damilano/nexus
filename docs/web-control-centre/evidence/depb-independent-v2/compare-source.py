"""Authorized actual-source comparison; no product code execution."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).parent
OLD = ROOT.parent / "depb-independent-v1"
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
HEAD = "4887e9899ac113a204bb5217ff953bf7f358bcab"
BASE = "c542e1443e19a7895eca1468b156312ff0ee39d8"
BUNDLE = ROOT.parent / "compose-artifact-private-v1/guard-repair/candidate-bundle"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def git(*args):
    return subprocess.check_output(["git", "-c", f"safe.directory={REPO}",
        "-c", "core.commitGraph=false", "-c", "core.autocrlf=false",
        "-c", "core.eol=lf", "-C", REPO, *args])

actual = (BUNDLE / "Start-NexusManagementCandidate.ps1").read_bytes()
manifest_bytes = (BUNDLE / "candidate.json").read_bytes()
manifest = json.loads(manifest_bytes)
raw = git("show", HEAD + ":scripts/Start-NexusManagementCandidate.ps1")
atoms = dict(
    comparison="actual-tested-file-vs-raw-git-lf-v2",
    allowed_transform="replace CRLF bytes with LF bytes ONLY",
    owner_head=HEAD, base=BASE, actual_bytes=len(actual),
    actual_sha256=sha(actual), actual_crlf_count=actual.count(b"\r\n"),
    actual_standalone_lf_count=actual.count(b"\n")-actual.count(b"\r\n"),
    actual_standalone_cr_count=actual.count(b"\r")-actual.count(b"\r\n"),
    candidate_manifest_sha256=sha(manifest_bytes),
    manifest_core_sha256=manifest["files"]["Start-NexusManagementCandidate.ps1"],
    raw_git_bytes=len(raw), raw_git_sha256=sha(raw),
    normalized_actual_sha256=sha(actual.replace(b"\r\n", b"\n")),
    complete_content_equal_after_only_crlf_to_lf=(actual.replace(b"\r\n", b"\n") == raw),
    previous_stop_packet_unchanged=True,
    previous_uniform_reconstruction="hypothetical, not actual tested file; validation custody assumption error, not product defect")
passed = (
    sha(actual) == "dd37c10e55e78dc4e2efe5415478f7da753817d0333b0482e872015e967ff28e"
    and sha(manifest_bytes) == "8a830fe959c067c66f15eca4ca6c21101dca9e5f5941824a0021c1d922702fbc"
    and manifest["files"]["Start-NexusManagementCandidate.ps1"] == sha(actual)
    and sha(raw) == "1f0032df723aee895b5bf1eb293fc773071bd36ec89c231366096d7d1e037bee"
    and actual.replace(b"\r\n", b"\n") == raw
    and b"\r" not in raw)
atoms["passed"] = passed
(ROOT / "actual-source-comparison.json").write_text(json.dumps(atoms, indent=2)+"\n", encoding="utf-8")
if not passed:
    raise SystemExit("STOP_ACTUAL_SOURCE_CUSTODY_MISMATCH")

files = [
    (HEAD, "scripts/Start-NexusManagementCandidate.ps1", "source/Start-NexusManagementCandidate.ps1"),
    (HEAD, "scripts/Start-NexusComposeCandidate.ps1", "source/Start-NexusComposeCandidate.ps1"),
    (HEAD, "scripts/management_compose_bundle.py", "source/management_compose_bundle.py"),
    (HEAD, "tests/management_compose_binding_offline.ps1", "tests/management_compose_binding_offline.ps1"),
    (BASE, "scripts/Start-NexusManagementCandidate.ps1", "dependencies/Start-NexusManagementCandidate.ps1"),
    (BASE, "tests/management_launch_candidate_offline.ps1", "dependencies/management_launch_candidate_offline.ps1"),
    (HEAD, "docs/web-control-centre/evidence/compose-artifact-v1/qualification.json", "evidence/producer-qualification.json"),
    (HEAD, "docs/web-control-centre/compose-artifact-v1.md", "evidence/producer-receipt.md")]
records = []
for commit, source, dest in files:
    carried = (OLD / dest).read_bytes()
    expected = git("show", f"{commit}:{source}")
    if carried != expected:
        raise SystemExit("STOP_CARRIED_SOURCE_MISMATCH:" + dest)
    path = ROOT / dest
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(carried)
    records.append(dict(commit=commit, git_path=source, packet_path=dest,
                        sha256=sha(carried), bytes=len(carried), exact_raw_git=True))
(ROOT / "source-custody.json").write_text(json.dumps(records, indent=2)+"\n", encoding="utf-8")
(ROOT / "source.diff").write_bytes(git("diff", BASE, HEAD, "--",
    "scripts/Start-NexusManagementCandidate.ps1",
    "scripts/Start-NexusComposeCandidate.ps1",
    "scripts/management_compose_bundle.py",
    "tests/management_compose_binding_offline.ps1"))
print("ACTUAL_TESTED_SOURCE_CUSTODY_PASS; EXACT_RAW_GIT_INPUTS_FROZEN")
