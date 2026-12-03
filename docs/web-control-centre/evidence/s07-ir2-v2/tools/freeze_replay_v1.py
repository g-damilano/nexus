"""Freeze approved replay source/facts only. Executes NO application or tests."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
CANDIDATE = ROOT / "candidate2"
DEST = ROOT / "replay-freeze-v1"
sha = lambda raw: hashlib.sha256(raw).hexdigest()
review_raw = (CANDIDATE / "review.json").read_bytes()
assert sha(review_raw) == "62b5f5e0e580c91446a7e945728accbf0b14d348b59803d0e0f527a290d8a734"
review = json.loads(review_raw)
assert not DEST.exists(), "never_overwrite_freeze"
DEST.mkdir()
files = {}


def put(name, raw, *, role, origin):
    dest = DEST / name
    assert not dest.exists()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)
    files[name] = dict(sha256=sha(raw), bytes=len(raw), role=role, origin=origin)


def copy(source, name, role, *, digest=None):
    raw = source.read_bytes()
    if digest is not None:
        assert sha(raw) == digest, "approved_source_drift:" + source.name
    put(name, raw, role=role, origin=source.relative_to(ROOT).as_posix())


# Exact common module: imported functions only, NOT an approved baseline replay.
copy(ROOT / "sampler.py", "sources/sampler.py", "imported baseline common module; never invoke its baseline CLI",
     digest="feb09084130fc36b9d4ba3ae07299af60f80974351ab889c5a341ccf69bcc856")
base_custody = json.loads((ROOT / "custody-before.json").read_text())
for name, digest in base_custody["harness_sha256"].items():
    copy(ROOT / "qualified/scripts" / name, "sources/qualified/scripts/" + name,
         "unchanged qualified runner/fixture/guard dependency", digest=digest)
extra = json.loads((ROOT / "supplemental-harness.json").read_text())
for name, digest in extra["files"].items():
    copy(ROOT / "qualified/scripts" / name, "sources/qualified/scripts/" + name,
         "unchanged native visibility/trace helper dependency", digest=digest)
for name in ("custody-before.json", "supplemental-harness.json", "oracle-freeze.md"):
    copy(ROOT / name, "sources/" + name, "baseline public source-hash/oracle dependency; no private result copied")
for name in ("sampler.py", "run-case.ps1", "evaluate.py", "test_capacity.py", "custody.py",
             "full_custody.py", "inheritance.py", "plan.md", "audit-delta.md"):
    copy(CANDIDATE / name, "sources/candidate2/" + name, "exact final permitted replay/checker/custody source",
         digest=review["artifacts"][name]["sha256"])
assert files["sources/candidate2/sampler.py"]["sha256"] == "3b31c4493694e9d4d33cd606de068a0fce4843542a6dbc269e19b18d164250f5"
assert files["sources/candidate2/test_capacity.py"]["sha256"] == "79801fcef5eb7f98146e5ca29b65560261c731ebd7361dbfdfc32689becca3c4"

# Retain exact unsuccessful/superseded fixture/collector versions without making
# them entrypoints for the final selected matrix.
for name in ("sampler-first.py", *(f"sampler-v{i}.py" for i in range(2, 9)),
             "evaluate-first.py", "full_custody-first.py", "build_mismatch.py",
             "first-custody-failure.md", "finalize.py"):
    copy(CANDIDATE / name, "historical/candidate2/" + name,
         "historical executing source/first-failure reconstruction; not final replay entrypoint",
         digest=review["artifacts"][name]["sha256"])
copy(ROOT / "test_capacity.py", "historical/baseline/test_capacity.py",
     "unchanged original four baseline controls; retained, not rerun")
for name in ("custody-before.json", "custody-after-final.json", "full-custody-before.json",
             "full-custody-after-final.json", "inherited-boundaries.json", "build-mismatch.json"):
    copy(CANDIDATE / name, "references/candidate2/" + name, "public source/package custody or labelled inherited scope",
         digest=review["artifacts"][name]["sha256"])
snapshot = json.loads((CANDIDATE / "custody-before.json").read_text())["frozen_sha256"]
for name, digest in snapshot.items():
    copy(CANDIDATE / "frozen" / name, "references/candidate2/frozen/" + name,
         "pinned public source/contract/proof snapshot", digest=digest)
req = json.loads((ROOT / "requirements-manifest.json").read_text())
copy(ROOT / "requirements-manifest.json", "references/requirements-manifest.json", "original pinned requirements identities")
for name, digest in req["files"].items():
    copy(ROOT / "frozen" / name, "references/requirements/" + name,
         "immutable requirements/qualified-contract source read before candidate inspection", digest=digest)
put("evidence/review.json", review_raw, role="exact approved public final review; not a new test result", origin="candidate2/review.json")

# Only public-safe reports/observations. No logs, indexes with absolute output
# paths, profiles, downloads, state files, token/capability or encrypted blobs.
for path in review["artifacts"]:
    if path.startswith("runs/") and path.endswith(("/observations.json", "/report.json")):
        copy(CANDIDATE / path, "evidence/" + path, "allowlisted historical observed boolean/count/source-asset facts",
             digest=review["artifacts"][path]["sha256"])
cohorts = {
    path: dict(source="historical/candidate2/" + row["executing_source"]
               if row["executing_source"] != "sampler.py" else "sources/candidate2/sampler.py",
               source_sha256=row["source_sha256"], completed=row["completed"],
               observations="evidence/" + path + "/observations.json")
    for path, row in review["exact_all_attempts"].items()
}
# The final age-gap used final sampler.py; append-only capacity used sampler-v8.
for row in cohorts.values():
    assert files[row["source"]]["sha256"] == row["source_sha256"]
mapping = dict(
    application=review["application"], artifact=review["artifact"],
    custody_commit=review["custody_commit"], evidence_commit=review["affected_evidence_commit"],
    review_sha256=sha(review_raw), exact_historical_cohorts=cohorts,
    preexercise_failure=review["preexercise_failed_attempt"],
    selected_replay_labels={
        "status": "first", "expiry": "first", "cleanup": "first",
        "boundaries": "class-contract", "capacity": "append-only",
        "foreign-restart": "startup-diagnostic", "age-gap": "first",
    },
    counts="Seven selected tasks /60 case-scoped entries /6 final strict controls. Repeated contexts are not unique coverage; prior/superseded attempts remain separate.",
    baseline=dict(restricted_original_sha256=review["requirement_order"]["baseline_private_receipt_sha256"],
                  locator=review["requirement_order"]["baseline_locator"],
                  original_content_in_packet=False),
    log_coverage="Raw logs intentionally omitted. Original approved review preserves exact original log SHA/size locators. Archived observations, executing source versions and public source manifests retained here; omitted logs are not claimed replayed or copied.",
)
put("COHORTS.json", (json.dumps(mapping, indent=2) + "\n").encode(),
    role="append-only revision/execution/log-coverage map", origin="derived from exact approved public review")

recipe = r"""# Stage07 canonical2 independent replay freeze v1

This is a **source-custody handoff**, not a new execution. The exact approved
review is `evidence/review.json` (SHA256
`62b5f5e0e580c91446a7e945728accbf0b14d348b59803d0e0f527a290d8a734`).
No tests, browser, backend, Docker, ports, creation or live operations ran while
freezing. No push/index change. Reviewer directory was inspected and is NOT a Git
repository; this is the expressly permitted local hash-bound freeze, not a commit.
It is not a signature or an OS-enforced immutability/distribution claim.

## Exact content and roles

`PACKET-FILES.json` identifies every file and original byte hash.
`sources/` is the runnable layout. The seven qualified common script dependencies,
native visibility helper, baseline common imported module and all final selected
sampler/driver/evaluator/test sources are exact bytes, not edited for packaging.
`historical/` preserves first-failure/superseded sources and the original collector.
**Do not run the historical finalizer on a new replay:** it is tied to archived
run IDs. `COHORTS.json` maps actual historical source hashes, outcomes and original
restricted-log coverage. A repeated checker label never relabels a new run as an
old cohort. Original four baseline controls and 18 baseline facts are preserved
historically, not additional newly executed candidate proofs.

`references/` has public pinned requirements, app/index/contracts and custody.
`evidence/` has exact approved public review and allowlisted observations/runner
reports, not private raw state. No original private baseline review, protected
key/config/instance/history fingerprint values, downloads/ciphertexts, session/
preview capabilities, tokens, browser profile, personal/raw host logs or private
application logs are included. Source/package/static hashes remain public.

## Existing reproduction dependencies — no installation/rebuild authorized

Use the already qualified Windows host and existing:

* `G:\NexusQualification\ux-runtime\venv\Scripts\python.exe`
  (supported Python3.12 environment, its existing aiohttp/cryptography/runtime
  dependencies). The six checker cases use stdlib unittest; no new framework.
* `C:\Program Files\Google\Chrome\Application\chrome.exe`, qualified
  Chrome158.0.8127.89. Fresh owned profiles, original process/Fetch/numeric-loopback
  guards; never the user's browser profile.
* Canonical2 source, separate disposable build copy and installed package:
  `G:\NexusQualification\ux-stage07-runtime\candidate2-source`,
  `candidate2-build-source`, `candidate2-installed`.
* Canonical wheel `candidate2-artifacts\nexus_router-0.1.0-py3-none-any.whl`,
  SHA256 `fdbcc1546440a78d846b463f6671e6bc934fae8f17ce2f457897db2a035fac5c`;
  raw92 manifest `dc43dbe89ed662025d6571f374a5b192d8b395943ba965cb1b49340b94981de9`.
* Existing Git object store at `G:\NexusQualification\ux-stage07-v1`, containing
  `4681c5fb735d1074554402190245174887d58490`,
  `c340b54c5ea18a89bcdcc7ca1692c30cd63e2ac4`,
  `62ac9dd0ca4f1592d4c81f39f87004e248ba83cb`,
  `12ce3e89b28d4df3687388fe1bed7c3845852523`.
  Read exact objects only; no checkout/fetch/progress polling or Git writes.
* Full2537 source proof SHA256
  `98a586b79f76d4416211baf41923b5e8e1228a3213ac600333a46458a1c82786`.
  All2537 source blobs, all92 root/source/wheel/install/all5 and seven actual
  served assets must still match. No CRLF normalization or candidate1 fallback.
  The disposable post-build copy has exactly the three recorded regenerated
  egg-info outputs; do not assert all2537 post-build files are untouched inputs.

These paths are deliberately unchanged in the exact sources. If dependencies
are missing/moved/different, STOP and request a separately qualified relocation
or artifact; do not silently rewrite paths, install/upgrade, rebuild or relax
guards. No ordinary-install/release/new-OS-crash/human/live qualification follows.

## Future replay recipe — only after separate execution authority

Nothing below was executed by this freeze. Materialize **only `sources/`** into
a fresh nonexistent G: reviewer run directory (for example
`G:\NexusQualification\ux-stage07-independent-v1\rp-<new-id>`), preserving its
relative layout. Refuse existing output paths; do not overwrite historical data.
Do not copy `evidence/` or historical output indexes into the fresh run layout.
Set child-only TEMP/TMP/LOCALAPPDATA and PYTHONDONTWRITEBYTECODE to that fresh
G: root before invoking Python. Existing `run-case.ps1` sets these for each task.
No global settings/dependency/permission changes.

From the fresh layout, using the existing interpreter:

1. `python -P candidate2\custody.py before`
2. `python -P candidate2\full_custody.py before`
3. Invoke the **exact** `candidate2\run-case.ps1` for these pairs, serially:

   | Case | RunId (checker interface label) |
   |---|---|
   | status | first |
   | expiry | first |
   | cleanup | first |
   | boundaries | class-contract |
   | capacity | append-only |
   | foreign-restart | startup-diagnostic |
   | age-gap | first |

   Example: `& .\candidate2\run-case.ps1 -Case status -RunId first`.
   Each starts a new private fixture/Chrome and writes new output/source-hash
   indexes. Every new failed attempt must remain under a new label/source cohort.
   Do not rerun failed attempts in place. New run IDs are not archived evidence.

4. `python -P candidate2\test_capacity.py` — exact six strict controls.
5. `python -P candidate2\inheritance.py` — source binding only, NOT process/old15
   execution. No new forced process termination.
6. `python -P candidate2\custody.py after-final` and
   `python -P candidate2\full_custody.py after-final`.

Use the explicit interpreter path above, not an inferred shell `python`. The
command examples use the short name only for readability. Capture new source
hashes/log locators/outcomes append-only; never replace the approved review.
The final evaluator must reject missing/false/NOT_RUN/integer facts and an
earlier false overwritten by later true. No hidden-submit rescue/private draft
write, copied private fingerprint, or fixed contract/oracle modification.

The baseline `sources/sampler.py` is **imported common code only**. Do not invoke
its old baseline CLI or rerun original18/4/full suites. Do not run historical
source versions as the approved final matrix. They exist for explicitly
authorized counterexample reconstruction, not automatic retry/navigation.

## Scope/gates

D01 freshness/generation/age/gap/timer; D02 normal/Advanced and honest unavailable
logs; D03 encrypted repair/archive bindings; D04 capacity/uncertainty/return use
the original IDs. Full logs/A07 is still unimplemented HOLD, independent of D02
disclosure PASS. Actual server/runtime-object restart is not a newly executed
OS-process crash. Protected earlier process/old15 populations retain their
authorship/cohorts, not new executions. Management-only mocked admission/result/
lifecycle evidence is not live VPN/probe/route proof.

Q01 full populations, Q02 genuine responsive/zoom/accessibility, Q03 paired human
review, native/G00/G17, ordinary installation and whole-product/live/release
remain separate. No creation/firstaccess/clipboard/Docker/broker/old-lab work.
Parent owns integration, final full/Docker/zoom/currentness/publication/index.
"""
put("REPLAY.md", recipe.encode(), role="non-executed minimal recipe and dependency/scope contract", origin="source-custody handoff v1")
copy(Path(__file__), "tools/freeze_replay_v1.py", "this deterministic allowlist freezer; no application/test execution")

# Privacy custody check only, NOT product/canary execution. Private values remain
# in memory and are neither hardcoded here nor emitted in the packet/summary.
private = json.loads((ROOT / "review.json").read_text())["tasks"]["repair"]["observations"]["protected_sha256_before_after"]
for name in files:
    raw = (DEST / name).read_bytes()
    assert all(value.encode() not in raw for value in private.values()), "private_fingerprint_copy_refused"
manifest = dict(
    purpose="stage07-independent-canonical2-permitted-replay-source-freeze-v1",
    source_review_sha256=sha(review_raw), files=files, file_count=len(files),
    new_product_or_test_execution=False, git_repository_at_reviewer_root=False,
    privacy="Explicit public source/fact allowlist; original private state fingerprints and raw logs omitted",
)
manifest_raw = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
(DEST / "PACKET-FILES.json").write_bytes(manifest_raw)
archive = ROOT / "stage07-independent-canonical2-replay-v1.zip"
assert not archive.exists()
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
    for name in sorted([*files, "PACKET-FILES.json"]):
        raw = (DEST / name).read_bytes()
        info = zipfile.ZipInfo(name, (2026, 12, 3, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, raw)
with zipfile.ZipFile(archive) as z:
    for name in files:
        assert sha(z.read(name)) == files[name]["sha256"]
    assert z.read("PACKET-FILES.json") == manifest_raw
summary = dict(
    outcome="HASH_BOUND_LOCAL_SOURCE_FREEZE; NO_NEW_TEST_EXECUTION; NO_GIT_WRITE_OR_PUSH",
    directory=str(DEST), archive=str(archive), zip_sha256=sha(archive.read_bytes()),
    file_manifest_sha256=sha(manifest_raw), manifest_file_count=len(files),
    approved_review_sha256=sha(review_raw),
    final_sampler_sha256=files["sources/candidate2/sampler.py"]["sha256"],
    unchanged_test_source_sha256=files["sources/candidate2/test_capacity.py"]["sha256"],
)
summary_path = ROOT / "replay-freeze-v1-summary.json"
assert not summary_path.exists()
summary_path.write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
