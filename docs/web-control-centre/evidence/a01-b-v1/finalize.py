"""Public-safe A01 baseline collection/source freeze. No runtime/test execution."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parent
sha = lambda b: hashlib.sha256(b).hexdigest()
def load(path):
    return json.loads((ROOT / path).read_text())
def write_new(path, raw):
    p = ROOT / path
    assert not p.exists(), "never overwrite " + path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(raw)
def json_new(path, data):
    write_new(path, (json.dumps(data, indent=2) + "\n").encode())

prerun = load("prerun-freeze-v1.json")
amendment = load("prerun-amendment-v2.json")
for name, digest in prerun["files"].items():
    path = "sampler-first.py" if name == "sampler.py" else name
    assert sha((ROOT / path).read_bytes()) == digest, "prerun source drift: " + path
assert sha((ROOT / "sampler.py").read_bytes()) == amendment["amended_sampler_sha256"]
assert (ROOT / "custody-before.json").read_bytes() == (ROOT / "custody-after.json").read_bytes()
assert (ROOT / "oracle-tests.exit.txt").read_text().strip() == "1"
assert (ROOT / "oracle-tests-explicit-path.exit.txt").read_text().strip() == "0"
test_log_raw = (ROOT / "oracle-tests-explicit-path.log").read_bytes()
test_log = test_log_raw.decode("utf-16" if test_log_raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8")
assert "Ran 6 tests" in test_log and "\nOK" in test_log.replace("\r\n", "\n")
# Inspect only the explicitly owned fresh reviewer directory, never owner tree.
result = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--show-toplevel"],
                        capture_output=True)
assert result.returncode != 0, "Git root discovered: use authorized own branch instead"

selected = {
    "unbound-1-first": ("67f_ws43", "sampler-first.py"),
    "bound-1-scope-tightened": ("1_2pkt5o", "sampler.py"),
    "unbound-5-first": ("udpvlobx", "sampler.py"),
    "bound-5-first": ("qo_9y44l", "sampler.py"),
    "unbound-25-first": ("ahrsb_is", "sampler.py"),
    "bound-25-first": ("fs54bwte", "sampler.py"),
}
all_attempts = dict(selected, **{"bound-1-first": ("5x64jzfn", "sampler-first.py")})
allowed = {}
case_facts, cohort_map = {}, {}
critical_count = new_count = new_fails = 0
read_paths = ["/api/inventory", "/api/configuration", "/api/status", "/api/service-control", "/api/accounts"]
for label, (suffix, source) in all_attempts.items():
    output = "Temp/opencode/nexus-diagnostics-browser-" + suffix
    obs = load(output + "/a01.json")
    runner = load(output + "/report.json")
    assert runner["guard_events"] == [] and runner["blocked_page_requests"] == 0 and runner["page_errors"] == 0
    assert (ROOT / (label + ".exit.txt")).read_text().strip() == "0"
    assert obs["assessment"]["critical_failures"] == []
    assert all(v is True for v in obs["critical"].values())
    gets = Counter(r["path"] for r in obs["http_trace"] if r["method"] == "GET")
    expected_gets = 1 if obs["mode"] == "unbound" else 5
    assert gets == Counter({p: expected_gets for p in read_paths})
    assert len(obs["http_trace"]) == 5 if obs["mode"] == "unbound" else len(obs["http_trace"]) == 28
    assert obs["served_assets_before"] == obs["served_assets_after"] == runner["asset_sha256"]
    cohort_map[label] = dict(
        output_locator=output, source=source, source_sha256=sha((ROOT / source).read_bytes()),
        selected=label in selected, population=obs["population"], mode=obs["mode"],
        observations_sha256=sha((ROOT / output / "a01.json").read_bytes()),
        runner_report_sha256=sha((ROOT / output / "report.json").read_bytes()),
        launcher_log_sha256=sha((ROOT / (label + ".log")).read_bytes()),
        launcher_log_published=False)
    for name in ("a01.json", "report.json"):
        allowed["evidence/" + label + "/" + name] = output + "/" + name
    if label not in selected:
        continue
    failures = obs["assessment"]["composition_failures"]
    assert all(k.endswith((".equal_reason_once_per_scope", ".unknown_once_per_card")) for k in failures)
    facts = dict(obs["critical"], exact_HTTP_read_and_write_population=True,
                 original_guard_page_and_process_checks=True)
    case_facts[label] = dict(
        population=obs["population"], mode=obs["mode"], states=list(obs["states"]),
        critical=facts, composition=obs["composition"],
        critical_passes=len(facts), critical_failures=0,
        composition_passes=sum(v is True for v in obs["composition"].values()),
        composition_failures=len(failures), exact_failed_new_oracles=failures,
        GET_counts=dict(gets), HTTP_total=len(obs["http_trace"]),
        reason_scope_counts={state: sorted(set((r["scope"], r["reason"], r["count"])
                                  for c in row["cards"] for r in c["scopes"]))
                             for state, row in obs["states"].items()},
        unknown_phrase_counts={state: [c["unknownPhrases"] for c in row["cards"]]
                               for state, row in obs["states"].items()})
    critical_count += len(facts)
    new_count += len(obs["composition"])
    new_fails += len(failures)

app = (ROOT / "frozen/src/nexus/management/static/app.js").read_bytes()
lines = app.splitlines(keepends=True)
pins = {}
for name in ("servicePresentations", "controlBlocker", "requestControl", "renderServices"):
    start = next(i for i, line in enumerate(lines)
                 if re.match(rb"^(?:async )?function " + name.encode() + rb"\(", line))
    end = next((i for i in range(start + 1, len(lines))
                if re.match(rb"^(?:async )?function \w+\(", lines[i])), len(lines))
    pins[name] = dict(start_line=start + 1, through_line=end,
                      sha256=sha(b"".join(lines[start:end])),
                      authority="unchanged exact c340 installed/source/wheel bytes; no browser function replacement")
json_new("source-boundaries.json", pins)
recipe = r"""# A01 independent NO_CHANGE baseline replay — scoped, not acceptance

Original prerequisites/oracles were frozen BEFORE execution in
prerun-freeze-v1.json (f22a9a5f273e291f78b3953a4411086f934d695f60641f94336ee93d3887584d).
No candidate has been inspected. The sole existing artifact is Stage07candidate2
c340b54c5ea18a89bcdcc7ca1692c30cd63e2ac4, wheel
fdbcc1546440a78d846b463f6671e6bc934fae8f17ce2f457897db2a035fac5c.
All92 source/root/installed/wheel and all5 entrypoints were reverified; seven
actually served static assets matched before/after each task.

## Small exact dependencies and commands (future execution needs authority)

Use existing G:\NexusQualification\ux-runtime\venv\Scripts\python.exe, existing
aiohttp/runtime dependencies and C:\Program Files\Google\Chrome\Application\chrome.exe.
No new platform/dependency/install/build. Installed/source/wheel paths remain
under G:\NexusQualification\ux-stage07-runtime\candidate2-*. Read-only exact
Git object repository G:\NexusQualification\ux-stage07-v1; no worktree inspection.

Materialize the sources in an entirely new G: reviewer directory, preserving
qualified/scripts and frozen layout. Refuse existing outputs. Create temp and
Temp\opencode under the new directory; set child TEMP/TMP there, LOCALAPPDATA
to its root and PYTHONDONTWRITEBYTECODE=1. Do not reuse browser profiles, private
state or historical run indexes. Exact run-case.ps1 computes fresh state there.
The sampler reads only the fixed existing canonical installed artifact. Missing/
relocated dependencies require separate explicit qualification, not path/guard
rewrites, installation or fallback imports.

For a later authorized paired candidate replay, FIRST obtain exact separately
authorized candidate identity and adapter to the mandated installed path. This
packet does NOT select/invent one or authorize overwriting canonical2. Until then
WAIT; it is not a command to replay or implement the next candidate.

Each isolated baseline task used `run-case.ps1 -Mode unbound|bound -Count 1|5|25`
serially. Default Attempt=first. The sole affected narrow rerun used
`-Mode bound -Count 1 -Attempt scope-tightened`. Exact selected historical sources/
outputs/failures are in review.json. The final sampler gives all modes the same
task contract; first unbound1 used sampler-first.py and is unchanged by the
subsequent config/probe-global scope annotation and bound-only plan-field checks.
Never relabel an old run/source cohort. Preserve each failed attempt append-only.
Do NOT rerun the broad original composition/stage02 script CLIs: only their exact
Fixture and runner/guard functions are imported by sampler.py.

Bound task preparation uses real coordinator start/stop to establish stopped,
real event-gated synthetic adapter start to establish pending, real passive
request observer with synthetic200/503 result to establish partial availability,
and a synthetic release exception through the real coordinator to establish
cleanup_failed. Existing fixture middleware delivers actual configuration500.
No private record/permission/projection/draft writes, fake DOM or global clock
changes. Native editor input changes a synthetic port; native Back/Resume and
read-only base/draft equality prove custody, not arbitrary draft assignment.
HTTP tracing observes actual responses and publishes no revision/capability
values. Actual API Cancel means dismissing review, NOT an invented server cancel:
two native plan openings, first Escape sends no action, second Confirm sends
exactly one Stop. One extra direct read-only canonical plan checks authority,
and is explicitly not an HTTP/user action. Other direct coordinator operations
are setup only, not counted browser actions.

For the exact six strict controls use explicit existing interpreter:
`python.exe -P -c "import sys,runpy;sys.path.insert(0,r'<fresh-root>');runpy.run_path(r'<fresh-root>\test_oracles.py',run_name='__main__')"`
The initially recorded direct `-P test_oracles.py` launcher failed at import,
ran ZERO tests and was retained; the synthetic literal test source was unchanged.
No production/guard/oracle fix was made to achieve a pass.

The original finalizer is historical-run-ID-bound; do not run it as a generic new
review generator. Hash manifests identify its exact source and original reports.
Parent can replay the same task contract against a later explicitly authorized
candidate, then separately review true changed source boundaries. No acceptance
by silently converting these expected composition failures to skip/pass.

## Recorded task facts and limits

Default1440x900 and narrow320x800 are ordinary responsive viewports, NOT genuine
100/200zoom. Native Enter/Tab/Escape controls, focus/scroll positions, all direct
runtime IDs, 44px targets and full explanations were observed. No screenshots
were captured; the public parent integration renders remain separate existing
evidence. Logs/profiles/fixtures are private and not copied into this packet.
No timing/interaction-count grade or human usability claim.

Every protected critical fact passed. Only new A01 full-reason economy/unknown
repetition failed; exact per-state counts/failures are in review.json. Several
composition facts pass for actual no-duplicate subsets; these do not close A01.
Full reasons, including distinct configuration-unavailable and no-retained-intent
reasons, must stay reachable even when grouped globally or service-locally.
No mandated one-paragraph-per-button DOM structure. Sharing visible descriptions
is expressly accepted by the strict synthetic positive control.

No source/UI implementation; no A02/creation/current owner tree inspection; no
broad2505/262/625/1194, archive/status/firstaccess/clipboard/native/old-lab, Docker,
VPN/live/infrastructure/release/global-dependency work. Timers were not edited,
accelerated or newly expiry-qualified in this narrow composition review.
Existing C/S proofs/source remain separate; this supplements rather than replaces
them. Private methodology was not newly recovered/certified in this bounded
review. G00/G17/native, human, Q/H, live, loggingA07 and whole-product holds remain.
The fresh reviewer path is not Git: hash-bound local freeze only, no push/index.
"""
write_new("REPLAY.md", recipe.encode())
receipt = dict(
    outcome="A01_NO_CHANGE_BASELINE_COMPOSITION_FAIL__CRITICAL_INVARIANTS_PASS",
    candidate_inspected=False, application=load("custody-before.json")["application"],
    wheel_sha256=load("custody-before.json")["wheel_sha256"],
    prereq_freeze_sha256=sha((ROOT / "prerun-freeze-v1.json").read_bytes()),
    oracle_sha256=sha((ROOT / "oracle-freeze.md").read_bytes()),
    sampler_sha256=sha((ROOT / "sampler.py").read_bytes()),
    tests_sha256=sha((ROOT / "test_oracles.py").read_bytes()),
    evaluator_sha256=sha((ROOT / "evaluate.py").read_bytes()),
    population=dict(selected_tasks=6, populations=[1, 5, 25], completed_attempts=7,
                    superseded_collector_attempts=1, critical_passes=critical_count,
                    critical_failures=0, new_composition_entries=new_count,
                    new_composition_passes=new_count-new_fails, new_composition_failures=new_fails,
                    strict_controls_passed=6, initial_control_import_failure_tests_executed=0,
                    counting="Case-scoped facts, repeated states/context not unique coverage"),
    cases=case_facts, cohorts=cohort_map,
    strict_control_names=["false_cannot_pass", "missing_not_run_integer_rejected",
                          "two_distinct_reasons_cannot_overmerge", "shared_visible_full_reasons_allowed",
                          "disabled_stop_strictly_rejected", "enabled_stop_positive"],
    preserved_failures=dict(
        import_failure=dict(locator="oracle-tests.log", sha256=sha((ROOT / "oracle-tests.log").read_bytes()),
                            classification="reviewer invocation failure, zero tests, not product",
                            corrected="explicit module path launcher; same test source"),
        collector_amendment=amendment),
    finalizer_failure=dict(classification="collector-only log decoding assertion; no product/test rerun",
                           first_source="finalize-first.py",
                           evidence="finalize-first-failure.json"),
    custody=dict(before_sha256=sha((ROOT / "custody-before.json").read_bytes()),
                 after_sha256=sha((ROOT / "custody-after.json").read_bytes()),
                 exact_equal=True, package_population=92, entrypoints=5,
                 actually_served_static_assets=7, source_boundaries="source-boundaries.json"),
    privacy="Public source/static/package hashes, synthetic IDs/full canonical reasons, count/boolean facts and native request/focus/scroll traces only. No protected state fingerprints, token/session/preview capabilities, encrypted state, profiles/downloads or raw host/private logs copied. HTTP generation equality is boolean only.",
    scope="Original coordinator/server/status projection; admission/adapter/request executor explicitly synthetic, no actual runtime/VPN started. No fake DOM/projection/record or draft writes.",
    separate_gates=["A01 implementation and paired candidate qualification NOT_STARTED",
                    "A02 out of scope", "full logging A07 HOLD", "Q/H/native/G00/G17/human/live/full-product unchanged",
                    "Genuine100/200zoom later candidate only; ordinary viewport is not zoom",
                    "Existing C/S and Stage07 outcomes preserved, not replaced or replayed broadly"],
    next="WAIT for explicit immutable parent A01 candidate; do not implement or poll",
    git="Own reviewer directory is not a Git repository. Local source-custody freeze only; no commit/push/index.",
)
json_new("review.json", receipt)
names = ["recover.py", "dependency.py", "freeze_prerun.py", "freeze_amendment.py",
         "prerun-freeze-v1.json", "prerun-amendment-v2.json", "sampler-first.py",
         "sampler.py", "evaluate.py", "test_oracles.py", "run-case.ps1", "finalize.py",
         "finalize-first.py", "finalize-first-failure.json",
         "oracle-freeze.md", "REPLAY-PLAN.md", "REPLAY.md", "requirements-manifest.json",
         "dependency-manifest.json", "custody-before.json", "custody-after.json",
         "source-boundaries.json", "review.json"]
names += [p.relative_to(ROOT).as_posix() for folder in ("qualified", "frozen")
          for p in (ROOT / folder).rglob("*") if p.is_file()]
allowed.update({n: n for n in names})
manifest = {dest: dict(origin=src, sha256=sha((ROOT / src).read_bytes()), bytes=(ROOT / src).stat().st_size)
            for dest, src in sorted(allowed.items())}
manifest_raw = (json.dumps(manifest, indent=2) + "\n").encode()
write_new("PACKET-FILES.json", manifest_raw)
archive = ROOT / "a01-no-change-baseline-v1.zip"
assert not archive.exists()
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
    for dest, src in [*sorted(allowed.items()), ("PACKET-FILES.json", "PACKET-FILES.json")]:
        info = zipfile.ZipInfo(dest, (2026, 12, 3, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, (ROOT / src).read_bytes())
with zipfile.ZipFile(archive) as z:
    assert len(z.namelist()) == len(manifest) + 1
    for name, row in manifest.items():
        assert sha(z.read(name)) == row["sha256"]
summary = dict(outcome=receipt["outcome"], population=receipt["population"],
               archive=str(archive), archive_sha256=sha(archive.read_bytes()),
               review_sha256=sha((ROOT / "review.json").read_bytes()),
               file_manifest_sha256=sha(manifest_raw), manifest_files=len(manifest),
               oracle_sha256=receipt["oracle_sha256"], sampler_sha256=receipt["sampler_sha256"],
               tests_sha256=receipt["tests_sha256"], no_push=True, waiting_for_candidate=True)
json_new("freeze-summary.json", summary)
print(json.dumps(summary, indent=2))
