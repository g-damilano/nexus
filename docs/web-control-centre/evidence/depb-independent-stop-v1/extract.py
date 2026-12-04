import hashlib, json, pathlib, subprocess
ROOT = pathlib.Path(__file__).parent
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
HEAD = "4887e9899ac113a204bb5217ff953bf7f358bcab"
BASE = "c542e1443e19a7895eca1468b156312ff0ee39d8"
def git(*args):
    return subprocess.check_output(["git", "-c", f"safe.directory={REPO}", "-c", "core.commitGraph=false", "-c", "core.autocrlf=false", "-c", "core.eol=lf", "-C", REPO, *args])
files = [
    (HEAD, "scripts/Start-NexusManagementCandidate.ps1", "source/Start-NexusManagementCandidate.ps1"),
    (HEAD, "scripts/Start-NexusComposeCandidate.ps1", "source/Start-NexusComposeCandidate.ps1"),
    (HEAD, "scripts/management_compose_bundle.py", "source/management_compose_bundle.py"),
    (HEAD, "tests/management_compose_binding_offline.ps1", "tests/management_compose_binding_offline.ps1"),
    (BASE, "scripts/Start-NexusManagementCandidate.ps1", "dependencies/Start-NexusManagementCandidate.ps1"),
    (BASE, "tests/management_launch_candidate_offline.ps1", "dependencies/management_launch_candidate_offline.ps1"),
    (HEAD, "docs/web-control-centre/evidence/compose-artifact-v1/qualification.json", "evidence/producer-qualification.json"),
    (HEAD, "docs/web-control-centre/compose-artifact-v1.md", "evidence/producer-receipt.md"),
]
records = []
for commit, src, dest in files:
    data = git("show", f"{commit}:{src}")
    path = ROOT / dest
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    records.append(dict(commit=commit, source=src, extracted=dest, size=len(data), sha256=hashlib.sha256(data).hexdigest()))
core = (ROOT / "source/Start-NexusManagementCandidate.ps1").read_bytes()
assert b"\r" not in core
assert hashlib.sha256(core).hexdigest() == "1f0032df723aee895b5bf1eb293fc773071bd36ec89c231366096d7d1e037bee"
assert hashlib.sha256(core.replace(b"\n", b"\r\n")).hexdigest() == "dd37c10e55e78dc4e2efe5415478f7da753817d0333b0482e872015e967ff28e"
(ROOT / "source-custody.json").write_text(json.dumps(dict(head=HEAD, base=BASE, raw_git_lf_verified=True, crlf_only_reconstruction_matches_reported_windows_hash=True, files=records), indent=2) + "\n", encoding="utf-8")
(ROOT / "source.diff").write_bytes(git("diff", BASE, HEAD, "--", "scripts/Start-NexusManagementCandidate.ps1", "scripts/Start-NexusComposeCandidate.ps1", "scripts/management_compose_bundle.py", "tests/management_compose_binding_offline.ps1"))
print("RAW_GIT_LF_CUSTODY_PASS; CRLF_ONLY_RECONSTRUCTION_PASS")
