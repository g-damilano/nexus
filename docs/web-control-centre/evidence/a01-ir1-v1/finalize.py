"""Collect frozen paired A01 facts and public source packet; no test execution."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
sha = lambda b: hashlib.sha256(b).hexdigest()
def load(path):
    return json.loads((ROOT / path).read_bytes())
def put(path, raw):
    p = ROOT / path
    assert not p.exists(), path
    p.write_bytes(raw)
def json_put(path, value):
    put(path, (json.dumps(value, indent=2) + "\n").encode())

frozen = load("prerun-freeze.json")
for name, digest in frozen["sources"].items():
    assert sha((ROOT / name).read_bytes()) == digest, "prerun drift:" + name
assert (ROOT / "custody-before.json").read_bytes() == (ROOT / "custody-after.json").read_bytes()
baseline = load("baseline/review.json")
assert sha((ROOT / "baseline/review.json").read_bytes()) == "8efc6699abff3d819a6ed83ec6462e21f1030d1c3ed382daab51e1aa2a903d74"
test_raw = (ROOT / "oracle-tests.log").read_bytes()
test_log = test_raw.decode("utf-16" if test_raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8")
assert "Ran 6 tests" in test_log and "\nOK" in test_log.replace("\r\n", "\n")
assert (ROOT / "oracle-tests.exit.txt").read_text().strip() == "0"
test_names = re.findall(r"\b(test_\w+) \(__main__\.Controls\.\1\)", test_log)
assert len(test_names) == 6

selected = {
    "unbound-1-first": ("ki6q3cw_", "unbound-1-first"),
    "bound-1-first": ("7o_feww9", "bound-1-scope-tightened"),
    "unbound-5-first": ("bf9k33vi", "unbound-5-first"),
    "bound-5-first": ("8hdfs57_", "bound-5-first"),
    "unbound-25-first": ("2_g7et87", "unbound-25-first"),
    "bound-25-first": ("ab8905os", "bound-25-first"),
}
allowed = {}
cases, cohorts = {}, {}
count_critical = count_new = improved = stable_new = 0
pair_gates = {}
for label, (suffix, old_label) in selected.items():
    folder = "Temp/opencode/nexus-diagnostics-browser-" + suffix
    obs, runner = load(folder + "/a01.json"), load(folder + "/report.json")
    assert (ROOT / (label + ".exit.txt")).read_text().strip() == "0"
    assert obs["assessment"]["critical_failures"] == [] and obs["assessment"]["composition_failures"] == []
    assert all(v is True for v in obs["critical"].values())
    assert all(v is True for v in obs["composition"].values())
    assert runner["guard_events"] == [] and runner["blocked_page_requests"] == runner["page_errors"] == 0
    gets = Counter(r["path"] for r in obs["http_trace"] if r["method"] == "GET")
    expected_gets = 1 if obs["mode"] == "unbound" else 5
    assert gets == Counter({p: expected_gets for p in
        ("/api/inventory", "/api/configuration", "/api/status", "/api/service-control", "/api/accounts")})
    assert len(obs["http_trace"]) == (5 if obs["mode"] == "unbound" else 28)
    assert obs["served_assets_before"] == obs["served_assets_after"] == runner["asset_sha256"]
    assert len(runner["asset_sha256"]) == 7
    assert runner["asset_sha256"]["app.js"] == frozen["expected_app_sha256"]
    old_cohort = baseline["cohorts"][old_label]
    old_output = old_cohort["output_locator"]
    old_raw = (BASE / old_output / "a01.json").read_bytes()
    assert sha(old_raw) == old_cohort["observations_sha256"]
    old = json.loads(old_raw)
    critical = dict(obs["critical"], exact_HTTP_read_and_write_population=True,
                    original_guard_page_and_process_checks=True)
    original_case = baseline["cases"][old_label]
    assert critical == original_case["critical"], "original critical label/value changed"
    assert obs["composition"].keys() == original_case["composition"].keys()
    assert list(obs["states"]) == list(old["states"])
    state_pairs = {}
    for state, current in obs["states"].items():
        prior = old["states"][state]
        def contract(row):
            return [dict(id=c["id"], unknown=c["unknown"], details=c["details"],
                         ledgerHidden=c["ledgerHidden"], configure=c["configure"],
                         actions=[{k: a[k] for k in
                             ("action", "service", "present", "blocked", "disabled", "reason")} for a in c["actions"]],
                         reason_scopes=sorted({(r["scope"], r["reason"]) for r in c["scopes"]}))
                    for c in row["cards"]]
        state_pairs[state] = dict(
            action_ID_permission_full_reason_scope_truth_detail_contract_equal=contract(current) == contract(prior),
            canonical_reason_counts_before=sorted({(r["scope"], r["reason"], r["count"])
                for c in prior["cards"] for r in c["scopes"]}),
            canonical_reason_counts_after=sorted({(r["scope"], r["reason"], r["count"])
                for c in current["cards"] for r in c["scopes"]}),
            unknown_phrase_counts_before=[c["unknownPhrases"] for c in prior["cards"]],
            unknown_phrase_counts_after=[c["unknownPhrases"] for c in current["cards"]])
    gates = dict(
        same_critical_entries_and_results=critical == original_case["critical"],
        same_new_oracle_entries=obs["composition"].keys() == original_case["composition"].keys(),
        same_native_decision_and_activation_selectors=[t["selector"] for t in obs["trace"]] == [t["selector"] for t in old["trace"]],
        same_exact_HTTP_read_write_actions=obs["http_trace"] == old["http_trace"],
        same_native_focus_and_onscreen_results=all(t["exact_focus"] and t["onscreen"] for t in obs["trace"]),
        same_exact_native_cancel_confirm_server_requests=obs.get("control_requests") == old.get("control_requests"),
        same_action_ID_permission_full_reason_scope_truth_detail_contract=all(
            p["action_ID_permission_full_reason_scope_truth_detail_contract_equal"] for p in state_pairs.values()))
    pair_gates[label] = gates
    before_failures = [k for k, v in original_case["composition"].items() if v is False]
    prior_passes = [k for k, v in original_case["composition"].items() if v is True]
    cases[label] = dict(
        baseline_selected_cohort=old_label, population=obs["population"], mode=obs["mode"],
        critical=critical, composition=obs["composition"],
        critical_passes=len(critical), composition_passes=len(obs["composition"]),
        baseline_new_failures_to_candidate_PASS=before_failures,
        baseline_new_PASS_retained=prior_passes,
        paired_contract_checks=gates, states=state_pairs,
        native_trace_locator="evidence/" + label + "/a01.json#trace",
        native_trace_before=old["trace"], native_trace_after=obs["trace"],
        HTTP_counts=dict(total=len(obs["http_trace"]), GETs=dict(gets)),
        served_assets_before_after=runner["asset_sha256"])
    cohorts[label] = dict(
        source="sampler.py", source_sha256=sha((ROOT / "sampler.py").read_bytes()),
        baseline_cohort=old_label, baseline_source_sha256=old_cohort["source_sha256"],
        observations_sha256=sha((ROOT / folder / "a01.json").read_bytes()),
        report_sha256=sha((ROOT / folder / "report.json").read_bytes()),
        launcher_log_locator=label + ".log",
        launcher_log_sha256=sha((ROOT / (label + ".log")).read_bytes()),
        raw_log_published=False)
    for name in ("a01.json", "report.json"):
        allowed["evidence/" + label + "/" + name] = folder + "/" + name
    count_critical += len(critical)
    count_new += len(obs["composition"])
    improved += len(before_failures)
    stable_new += len(prior_passes)
assert (count_critical, count_new, improved, stable_new) == (210, 42, 39, 3)

# Stronger provenance comparison, not an extra counted DOM/test case.
old_app = (BASE / "frozen/src/nexus/management/static/app.js").read_bytes()
new_app = (ROOT / "frozen/app.js").read_bytes()
def function(raw, name):
    lines = raw.splitlines(keepends=True)
    start = next(i for i, line in enumerate(lines)
                 if re.match(rb"^(?:async )?function " + name.encode() + rb"\(", line))
    end = next((i for i in range(start + 1, len(lines))
                if re.match(rb"^(?:async )?function \w+\(", lines[i])), len(lines))
    return b"".join(lines[start:end])
assert old_app.replace(function(old_app, "renderServices"), b"RENDER") == new_app.replace(
    function(new_app, "renderServices"), b"RENDER")
boundary_check = dict(only_renderServices_changes_in_app=True,
                      pinned_unchanged_functions=load("unchanged-boundaries.json"),
                      A05_context=frozen["A05_source_context"])
json_put("paired-contract-checks.json", pair_gates)
json_put("source-boundary-review.json", boundary_check)
paired_pass = all(all(g.values()) for g in pair_gates.values())
receipt = dict(
    outcome="PASS_SCOPED_FROZEN_A01_PAIRS" if paired_pass else "HOLD_PAIRED_CONTRACT_DIFFERENCE",
    application="f182380e8bbc2a5b67b06ae48e0d2207a0ed6be9",
    wheel_sha256=load("custody-before.json")["wheel_sha256"],
    app_sha256=frozen["expected_app_sha256"],
    baseline_review_sha256=sha((ROOT / "baseline/review.json").read_bytes()),
    oracle_sha256=sha((ROOT / "baseline/oracle-freeze.md").read_bytes()),
    prereq_source_freeze_sha256=sha((ROOT / "prerun-freeze.json").read_bytes()),
    sampler_sha256=sha((ROOT / "sampler.py").read_bytes()),
    test_source_sha256=sha((ROOT / "test_oracles.py").read_bytes()),
    evaluator_sha256=sha((ROOT / "evaluate.py").read_bytes()),
    adapter_diff_sha256=sha((ROOT / "adapter.diff").read_bytes()),
    population=dict(tasks=6, populations=[1, 5, 25],
                    critical_PASS=210, critical_FAIL=0,
                    new_composition_PASS=42, new_composition_FAIL=0,
                    baseline39FAIL_to_PASS=39, baseline3PASS_retained=3,
                    unchanged_strict_controls_PASS=6,
                    no_extra_pair_gates_counted_as_old_facts=True,
                    counting="Case-scoped entries, not unique user-task coverage; no broad suite execution"),
    cases=cases, source_execution_cohorts=cohorts,
    strict_controls=dict(names=test_names, source_unchanged=True,
                         raw_test_log_locator="oracle-tests.log", log_sha256=sha(test_raw),
                         test_exit=0, tests_executed=6, raw_log_published=False),
    same_frozen_policy_action_scope_pairs=paired_pass,
    source_review=boundary_check,
    custody=dict(before_sha256=sha((ROOT / "custody-before.json").read_bytes()),
                 after_sha256=sha((ROOT / "custody-after.json").read_bytes()),
                 exact_before_after=True, raw2819_all_blobs=True, all92_all5=True,
                 seven_actually_served_assets_each_task_before_after=True,
                 source_proof_sha256="3940b163f6a6fbf6c53b2349794cfeae396a6248deaaad5b9f20c8befb34b0c3",
                 source_proof_locator="G:/NexusQualification/a01-runtime/source-blob-proof.json"),
    first_failures=dict(
        preserved_prior_identity_hold_review_sha256="a37c10a9ddf9d0fd5db97b2ff071856d8126f311c88a3581a0a46d89e4184fb0",
        preserved_prior_packet_sha256="97c1a8bbaf642f8b5fe308dd9721953afb615d7967e3c41ff10dfdfe92d4a9f4",
        correction=load("binding-correction.json"),
        candidate_DOM_failures=[],
        note="Previous wrong working-CRLF app pin was explicitly corrected by parent; existing f182/wheel/raw/install were not rebuilt, normalized or relabelled. Parent working230/Docker preflight reports not independently replayed here."),
    privacy="Public source/package/static hashes, synthetic IDs, canonical reason text, boolean equality/counts and actual native/HTTP request/scroll traces only. Protected state fingerprints, keys, capabilities/tokens, encrypted state, downloads/browser profiles and raw private/host logs omitted.",
    scope="Existing installed real server/coordinator and passive observer; synthetic trusted admission/adapter/request executor results only; runtime never started, no VPN/route/real egress proof.",
    remaining_holds=[
        "Genuine browser100/200zoom NOT_RUN in this review; normal1440/narrow320 viewport is NOT zoom",
        "Parent combined Docker/persisted-intent/zoom/compatibility and final A01 qualification remain separate",
        "No human usability/accessibility certification or timing/click-quota grade",
        "A02/native/G00/G17/Q/H/live/full-product and full loggingA07 unchanged",
        "No broad2534/1194/status/archive/creation/native114/old-lab replay"],
    authority="Independent candidate reviewer source/DOM scoped result, not author acceptance or full A01 closure. No prod/guard/test/oracle changes, Git writes/push/index or owner progress inspection.")
json_put("review.json", receipt)
recipe = r"""# Canonical A01candidate1 independent paired review

Exact immutable f182380e8bbc2a5b67b06ae48e0d2207a0ed6be9 / wheel
7e84af630c8e7846d683e91b2c9ee0225424daabe36865123465f6c295331519 /
app9b6f36272ac79b241b5f323f67c86fb45c9f670eaf70f42b4ffe8b400836040c.
The prior identity-HOLD packet/first-failure sources remain unchanged. Parent's
explicit binding correction is preserved; no new candidate/rebuild/normalization
or oracle change. Sources were frozen BEFORE canary/browser execution.

Six original task pairs at1/5/25, same state phases/IDs, native plan Cancel and
fresh plan Confirm, exact two HTTP plans/one action, full reasons/scopes, request
generations, peers/membership, dirty base/draft, focus/44px/overflow. Compare
review.json with original baseline/review.json. Paired source/read/write/selector
checks are separate qualification gates, NOT new entries added to original210/42.
Native selectors, actual focus and scroll positions are preserved in cases and
evidence/*/a01.json, without interaction-count/timing/human grades.

## Reproduction dependencies and exact interfaces

Existing Python3.12 at G:\NexusQualification\ux-runtime\venv\Scripts\python.exe,
existing runtime/aiohttp deps and Chrome at
C:\Program Files\Google\Chrome\Application\chrome.exe. No new installs/platform.
Read-only exact objects: G:\NexusQualification\ux-stage07-v1. Immutable candidate
source/build/install/wheel under G:\NexusQualification\a01-runtime\candidate1-*.
raw2819 proof at a01-runtime/source-blob-proof.json has SHA3940b163... in review.
All92 package bytes and all5 entrypoints checked before/after; only build/src
exists, no claim about immutable generated build metadata or historical prebuild.

For a separately authorized repeat, use a fresh nonexistent G: own reviewer
directory with these same relative source/qualified layouts. Create temp and
Temp\opencode, set child TEMP/TMP there, LOCALAPPDATA to root and
PYTHONDONTWRITEBYTECODE=1. Refuse existing outputs. Preserve all failed attempts
and their exact source hashes; never rerun in place or relabel archived evidence.
No replacement of canonical2, source imports, guard changes or fake DOM/draft/
projection/permission writes. Exact adapter.diff changes paths/identity labels
only; evaluator/test/common scripts are byte-identical to baseline.

Original serial commands were run-case.ps1 -Mode unbound|bound -Count 1|5|25 in
order unbound1,bound1,unbound5,bound5,unbound25,bound25, reading assessment after
each before starting the next. All six passed first actual product attempt.
Do NOT invoke original broad common-script CLIs. They supply Fixture/run/guards
only. The six strict controls used explicit Python -P module-path launcher:
python.exe -P -c "import sys,runpy;sys.path.insert(0,r'<fresh-root>');runpy.run_path(r'<fresh-root>\test_oracles.py',run_name='__main__')"
The exact sampler/evaluator/test/common sources are hash-bound, not rewritten.
prepare.py checked custody before and `prepare.py after` rechecked it. Its main
entrypoint stages sources and refuses overwrites; do not run against this frozen
directory. The original finalizer binds historical run IDs and is not a generic
new-run receipt generator. New runs need new explicit cohort mapping; never copy
historical indexes/results into a fresh run or manufacture PASS from exit0.

app.js outside renderServices is exact baseline bytes. ControlBlocker,
servicePresentations, requestControl, healthBadge, diagnostics timer and protected
management/proxy modules are unchanged. Runtime/connection_executor have prior
A05 egress diagnostic changes, NOT assumed whole-backend identical. Their exact
diffs and fixture-impact analysis are retained. This fixture never calls egress
probes or starts runtime; request executor200/503 and admission are synthetic.
No host SO_BINDTODEVICE/capability/VPN/egress success claim or parent230 raw replay.

Ordinary1440x900/320x800 renders are NOT genuine zoom. Independent genuine zoom
is explicitly NOT_RUN; parent owns combined Docker/persisted-intent/zoom and
affected compatibility/final qualification. No broad old matrix, status/archive,
creation/native/live/clipboard/old labs, release or new infrastructure. Separate
human/Q/H/native/G00/G17/full-product/live/logging holds remain. No final A01
acceptance inferred. No polling, prod changes, Git writes/push or main index work.

This packet is an allowlisted source/evidence freeze, not the whole reviewer
workspace: profiles/state/downloads/keys/capabilities/ciphertexts/raw private logs
are omitted. Restricted test/launcher log SHA locators retain coverage without
copying raw logs. No OS-enforced immutability or signature claim.
"""
put("REPLAY.md", recipe.encode())
names = ["prepare.py", "binding-correction.json", "prerun-freeze.json", "freeze_prerun.py",
         "sampler.py", "run-case.ps1", "evaluate.py", "test_oracles.py", "adapter.diff",
         "custody-before.json", "custody-after.json", "unchanged-boundaries.json",
         "paired-contract-checks.json", "source-boundary-review.json",
         "review.json", "REPLAY.md", "finalize.py"]
names += [p.relative_to(ROOT).as_posix() for folder in ("baseline", "qualified", "frozen")
          for p in (ROOT / folder).rglob("*") if p.is_file()]
allowed.update({n: n for n in names})
old_hold = BASE / "candidate1"
for name in ("prepare-first.py", "prepare.py", "preparation-first-failure.json",
             "identity-failure.json", "review.json", "freeze_blocked.py"):
    allowed["history/identity-hold/" + name] = str(old_hold / name)
allowed["tools/resume_candidate1.py"] = str(BASE / "resume_candidate1.py")
manifest = {dest: dict(origin=src, sha256=sha((ROOT / src).read_bytes()), bytes=(ROOT / src).stat().st_size)
            for dest, src in sorted(allowed.items())}
manifest_raw = (json.dumps(manifest, indent=2) + "\n").encode()
put("PACKET-FILES.json", manifest_raw)
archive = ROOT / "a01-candidate1-independent-v1.zip"
assert not archive.exists()
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
    for dest, src in [*sorted(allowed.items()), ("PACKET-FILES.json", "PACKET-FILES.json")]:
        info = zipfile.ZipInfo(dest, (2026, 12, 4, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, (ROOT / src).read_bytes())
with zipfile.ZipFile(archive) as z:
    for name, row in manifest.items():
        assert sha(z.read(name)) == row["sha256"]
summary = dict(outcome=receipt["outcome"], population=receipt["population"],
               review_sha256=sha((ROOT / "review.json").read_bytes()),
               archive=str(archive), archive_sha256=sha(archive.read_bytes()),
               file_manifest_sha256=sha(manifest_raw), manifest_files=len(manifest),
               prereq_source_freeze_sha256=receipt["prereq_source_freeze_sha256"],
               sampler_sha256=receipt["sampler_sha256"], tests_sha256=receipt["test_source_sha256"],
               prior_identity_hold_preserved=True, genuine_zoom="NOT_RUN", no_push=True)
json_put("freeze-summary.json", summary)
print(json.dumps(summary, indent=2))
