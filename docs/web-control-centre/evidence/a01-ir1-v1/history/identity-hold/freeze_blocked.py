"""Freeze identity-blocked handoff. Does not run or import product/test code."""
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parent
sha = lambda b: hashlib.sha256(b).hexdigest()
APP = "f182380e8bbc2a5b67b06ae48e0d2207a0ed6be9"
EXPECTED = "0710ba6ea91eda4e219d7e7e6f18a045b4500b7d28c11e3b691121e75d0beb5c"
ACTUAL = "9b6f36272ac79b241b5f323f67c86fb45c9f670eaf70f42b4ffe8b400836040c"


def put(name, raw):
    p = ROOT / name
    assert not p.exists(), name
    p.write_bytes(raw)


def json_put(name, data):
    put(name, (json.dumps(data, indent=2) + "\n").encode())


before = (ROOT / "custody-before.json").read_bytes()
assert before == (ROOT / "custody-after.json").read_bytes()
custody = json.loads(before)
assert custody["application"] == APP
assert custody["package_sha256"]["nexus/management/static/app.js"] == ACTUAL
git_args = ["git", "-C", "G:/NexusQualification/ux-stage07-v1", "-c",
            "safe.directory=G:/NexusQualification/ux-stage07-v1"]
raw = subprocess.check_output(git_args + ["show", APP + ":src/nexus/management/static/app.js"],
                              stderr=subprocess.PIPE)
assert sha(raw) == ACTUAL and ACTUAL != EXPECTED
blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
for name, digest in (("evaluate.py", None),
                     ("test_oracles.py", "84e5b1fa88038cc773ff7cf174c89eab1907999d35753de37b66c641ddf6304f")):
    data = (ROOT / name).read_bytes()
    assert data == (ROOT / "baseline" / name).read_bytes()
    if digest:
        assert sha(data) == digest
old = (ROOT / "baseline/sampler.py").read_text()
assert sha((ROOT / "baseline/sampler.py").read_bytes()) == "5c67b445483aedd72a59808e6f7bb1047c897693bc729cd45b17ae1c0586d2b6"
adapted = old
for a, b in {
    "G:/NexusQualification/ux-stage07-runtime/candidate2-installed":
        "G:/NexusQualification/a01-runtime/candidate1-installed",
    "A01 NO_CHANGE composition; canonical installed HTTP/UI":
        "A01 candidate1 composition; canonical installed HTTP/UI",
    "NO_CHANGE installed canonical2;": "Paired candidate1 installed f182380e;",
    "NO_CHANGE_BASELINE_NOT_CANDIDATE_ACCEPTANCE": "PAIRED_CANDIDATE_OBSERVATIONS_NOT_ACCEPTANCE",
}.items():
    assert adapted.count(a) == 1
    adapted = adapted.replace(a, b)
assert (ROOT / "sampler.py").read_bytes() == adapted.encode()
assert (ROOT / "run-case.ps1").read_bytes() == (ROOT / "baseline/run-case.ps1").read_text().replace(
    r"G:\NexusQualification\ux-stage07-runtime\candidate2-installed",
    r"G:\NexusQualification\a01-runtime\candidate1-installed").encode()
first_failure = dict(
    source="prepare.py", source_sha256=sha((ROOT / "prepare.py").read_bytes()),
    line=143, exception="AssertionError", classification="candidate identity pin mismatch",
    expected_app_sha256=EXPECTED, actual_app_sha256=ACTUAL,
    Git_source_commit=APP, Git_app_blob=blob,
    expected_pin_not_relaxed=True, browser_backend_canary_execution=False,
    artifacts_before_failure=["custody-before.json", "baseline/*", "qualified/scripts/*",
                              "sampler.py", "run-case.ps1", "evaluate.py", "test_oracles.py", "adapter.diff"],
    no_semantic_product_counterexample_observed=True)
json_put("identity-failure.json", first_failure)
source_names = ["prepare.py", "prepare-first.py", "preparation-first-failure.json",
                "sampler.py", "run-case.ps1", "evaluate.py", "test_oracles.py",
                "adapter.diff", "freeze_blocked.py", "identity-failure.json",
                "custody-before.json", "custody-after.json"]
source_names += [p.relative_to(ROOT).as_posix() for folder in ("baseline", "qualified")
                 for p in (ROOT / folder).rglob("*") if p.is_file()]
source_manifest = {n: sha((ROOT / n).read_bytes()) for n in sorted(source_names)}
json_put("staged-source-freeze.json", dict(
    outcome="PREREQUISITE_IDENTITY_BLOCKED_BEFORE_EXECUTION",
    files=source_manifest, source_adapter_diff="adapter.diff",
    policy_oracles_evaluator_test_sources_changed=False,
    runtime_or_test_execution=False,
    executable_permission="NONE until immutable identity tuple clarified; this packet does not authorize bypassing prepare.py"))
receipt = dict(
    outcome="HOLD_IDENTITY_MISMATCH__CANDIDATE_DOM_NOT_RUN",
    application=APP, wheel_sha256=custody["wheel_sha256"],
    expected_app_sha256=EXPECTED, actual_app_sha256=ACTUAL, Git_app_blob=blob,
    actual_app_matches=["f182 Git src blob", "f182 Git root blob via verified tree/raw proof",
                        "raw src/nexus", "raw nexus historical mirror", "wheel", "installed", "disposable build/src"],
    no_source_or_artifact_mutation=True,
    identity_evidence="identity-failure.json",
    custody=dict(before_sha256=sha(before), after_sha256=sha((ROOT / "custody-after.json").read_bytes()),
                 equal=True, raw2819_Git_blobs_verified=True, all92_source_root_wheel_install_build_src=True,
                 entrypoints=5, source_blob_proof_sha256=custody["source_blob_proof_sha256"],
                 source_blob_proof_locator="G:/NexusQualification/a01-runtime/source-blob-proof.json"),
    baseline=dict(review_sha256="8efc6699abff3d819a6ed83ec6462e21f1030d1c3ed382daab51e1aa2a903d74",
                  oracle_sha256="cd61ab6be09a6569ec5edc285d3ba4cdd14c7017902824a76f47bf9d221e3c43",
                  frozen_population="210 critical entries /42 composition entries /6 strict controls unchanged",
                  no_new_interpretation=True),
    candidate_population=dict(planned_paired_tasks=6, completed_tasks=0,
                              critical_executed=0, critical_not_run=210,
                              composition_executed=0, composition_not_run=42,
                              strict_controls_executed=0, strict_controls_not_run=6,
                              native_workflows="NOT_RUN", served7_assets="NOT_RUN",
                              genuine_zoom="NOT_RUN"),
    staged_sources=dict(manifest="staged-source-freeze.json",
                        manifest_sha256=sha((ROOT / "staged-source-freeze.json").read_bytes()),
                        sampler_sha256=sha((ROOT / "sampler.py").read_bytes()),
                        driver_sha256=sha((ROOT / "run-case.ps1").read_bytes()),
                        unchanged_tests_sha256=sha((ROOT / "test_oracles.py").read_bytes()),
                        unchanged_evaluator_sha256=sha((ROOT / "evaluate.py").read_bytes())),
    preserved_failures=["preparation-first-failure.json: reviewer build-layout assumption, zero runtime/tests",
                        "identity-failure.json: immutable supplied AppSHA contradicts f182/wheel/raw/install bytes"],
    semantic_counterexample="NONE OBSERVED; prerequisite custody pin mismatch, not a rendered product failure",
    source_review=dict(renderServices="NOT_REVIEWED; stopped at exact app identity assertion",
                       unchanged_policy_functions="NOT_YET_VERIFIED",
                       A05_runtime_executor_consumer_impact="NOT_YET_ANALYZED; not assumed unchanged from c340"),
    privacy="Public source/package/Git hashes and fixed artifact paths only. No actual state, token/capability, protected fingerprints, browser profiles/downloads, encrypted bodies or private logs.",
    limits=["No production/test/oracle/guard edits", "No other owner worktree/progress inspection",
            "No broad suites/Docker/old labs/creation/VPN/live/global dependencies",
            "No candidate pass claim; A01 and existing separate Q/H/native/live/logging holds remain"],
    next="Confirm/correct the expected app SHA for this exact immutable f182/wheel tuple, or provide a new immutable artifact. No test execution, artifact substitution, polling or push while blocked.")
json_put("review.json", receipt)
recipe = """# Identity-blocked A01candidate1 source handoff

This is NOT an executed candidate review or a semantic FAIL. Before any browser/
backend/canary run, prepare.py rejected the supplied app SHA. review.json records
the exact contradictory pins and all planned populations as NOT_RUN.

The source adapter was staged without policy/evaluator/test changes; adapter.diff
is explicit and independently reversed by freeze_blocked.py. All baseline files
and sources remain intact. staged-source-freeze.json binds the exact staged
sources before any execution; it is not authority to ignore the failed pin.

All2819 raw Git source blobs and all92 raw source/root/wheel/install/build-src
package files plus all5 entrypoints were checked before/after. Only packaged src
exists in the disposable build: prepare-first.py's erroneous root-build check is
retained separately, not attributed to product behavior. No build or immutable
artifact was changed. The full proof remains at the fixed restricted/local
artifact locator with public SHA in the receipt; it is not copied wholesale.

Existing dependencies: supported Python3.12 at
G:/NexusQualification/ux-runtime/venv/Scripts/python.exe, existing runtime/aiohttp,
owned Chrome at C:/Program Files/Google/Chrome/Application/chrome.exe.
No install/upgrade/global state changes. Every eventual run must use fresh owned
G: fixture/cache/TEMP/LOCALAPPDATA/output/profile directories and inherited exact
numeric-loopback/process/page guards. Never execute against baseline canonical2
by replacing its files or falling back to source imports.

WAIT for an explicit immutable identity clarification. If approved, first retain
this packet unchanged, stage a new explicit prerequisite binding in a new own
attempt directory (never overwrite/relabel this failed stage), verify unchanged
control/projection/requestControl/healthBadge/timers and required A05 consumer
context, and freeze source hashes before invoking the same selected six task
pairs. This packet does not supply a command that bypasses that approval.

The frozen oracle/plan and original native workflow are in baseline/. Test source
and evaluator copies are exact. Use an explicit import path under Python -P when
later authorized to run the six canaries; original direct-script import failure
and its correction belong to the unchanged original baseline, not new execution.

No product code/model, new expected result, backend unchanged assumption, zoom/
human/live/native/full-product or composition acceptance is asserted here.
No raw private logs, browser profiles, state/envelopes or downloads are included.
Local hash-bound freeze only; no Git writes, commit, push or index change.
"""
put("REPLAY.md", recipe.encode())
names = source_names + ["staged-source-freeze.json", "review.json", "REPLAY.md"]
manifest = {n: dict(sha256=sha((ROOT / n).read_bytes()), bytes=(ROOT / n).stat().st_size) for n in sorted(names)}
manifest_raw = (json.dumps(manifest, indent=2) + "\n").encode()
put("PACKET-FILES.json", manifest_raw)
archive = ROOT / "a01-candidate1-identity-hold-v1.zip"
assert not archive.exists()
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
    for name in sorted([*manifest, "PACKET-FILES.json"]):
        info = zipfile.ZipInfo(name, (2026, 12, 4, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, (ROOT / name).read_bytes())
with zipfile.ZipFile(archive) as z:
    for name, row in manifest.items():
        assert sha(z.read(name)) == row["sha256"]
summary = dict(outcome=receipt["outcome"], archive=str(archive), archive_sha256=sha(archive.read_bytes()),
               review_sha256=sha((ROOT / "review.json").read_bytes()),
               file_manifest_sha256=sha(manifest_raw), files=len(manifest),
               staged_source_manifest_sha256=receipt["staged_sources"]["manifest_sha256"],
               staged_sampler_sha256=receipt["staged_sources"]["sampler_sha256"],
               actual_app_sha256=ACTUAL, no_runtime_or_tests=True, no_push=True)
json_put("freeze-summary.json", summary)
print(json.dumps(summary, indent=2))
