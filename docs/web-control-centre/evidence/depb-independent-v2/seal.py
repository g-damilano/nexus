import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

root = Path(__file__).parent
old = root.parent / "depb-independent-v1/depb-independent-stop-v1.zip"
sha = lambda data: hashlib.sha256(data).hexdigest()
assert sha(old.read_bytes()) == "e4241fe4bac1a5723241e5d8a77e1fcc9ae577ec275cf004eac2a03cbdfe819c"
repo = "G:/NexusQualification/integrate-ux-docker-v1"
head = "4887e9899ac113a204bb5217ff953bf7f358bcab"
manager = subprocess.check_output(["git", "-c", f"safe.directory={repo}",
    "-c", "core.commitGraph=false", "-c", "core.autocrlf=false",
    "-c", "core.eol=lf", "-C", repo, "show",
    head + ":scripts/Manage-NexusManagementCandidate.ps1"])
lines = manager.decode("utf-8").splitlines()
excerpt = "\n".join(f"{i+1}: {lines[i]}" for start, end in [(39,45),(201,208),(265,274)]
                    for i in range(start-1,end)) + "\n"
(root / "dependencies/manager-authority-excerpt.txt").write_text(excerpt, encoding="utf-8")
(root / "review-metadata.json").write_text(json.dumps(dict(
    status="PASS_SCOPED", complete_operational_delivery=False,
    native_passed=49, native_executions=1, new_unique_cases=0,
    prior_stop_native_executed=0, prior_stop_native_not_run=49,
    prior_packet_sha256=sha(old.read_bytes()),
    shell="Windows PowerShell 5.1.26100.9818",
    manager_source=dict(commit=head, path="scripts/Manage-NexusManagementCandidate.ps1",
                        sha256=sha(manager), evidence="dependencies/manager-authority-excerpt.txt"),
    product_code_changes=0, product_tests_modified=0,
    independently_replayed_docker_browser=False,
    cost_time_tokens_compute="UNKNOWN except native subprocess elapsed in execution.json"
), indent=2)+"\n", encoding="utf-8")
allow = [
    "REVIEW.md", "compare-source.py", "run-native.py", "seal.py",
    "actual-source-comparison.json", "source-custody.json", "source.diff", "review-metadata.json",
    "source/Start-NexusManagementCandidate.ps1", "source/Start-NexusComposeCandidate.ps1",
    "source/management_compose_bundle.py", "tests/management_compose_binding_offline.ps1",
    "dependencies/Start-NexusManagementCandidate.ps1", "dependencies/management_launch_candidate_offline.ps1",
    "dependencies/manager-authority-excerpt.txt", "evidence/producer-qualification.json",
    "evidence/producer-receipt.md", "native-execution-v1/command.json",
    "native-execution-v1/execution.json", "native-execution-v1/stdout.txt",
    "native-execution-v1/stderr.txt", "native-execution-v1/results/guard-results.json"]
manifest = [dict(path=name, bytes=len((root/name).read_bytes()),
                 sha256=sha((root/name).read_bytes())) for name in allow]
(root / "SHA256-manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
archive = root / "depb-independent-pass-scoped-v2.zip"
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
    for name in allow + ["SHA256-manifest.json"]:
        z.write(root / name, name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for item in manifest:
        assert sha(z.read(item["path"])) == item["sha256"]
digest = sha(archive.read_bytes())
(root / "depb-independent-pass-scoped-v2.zip.sha256").write_text(
    digest + "  " + archive.name + "\n", encoding="ascii")
print(digest)
