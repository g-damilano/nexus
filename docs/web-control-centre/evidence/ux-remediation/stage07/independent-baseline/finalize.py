"""Allowlisted Stage07 early baseline receipt; no private fixture collection."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert (ROOT / "custody-before.json").read_bytes() == (ROOT / "custody-after.json").read_bytes()
custody = json.loads((ROOT / "custody-before.json").read_text())
requirements = json.loads((ROOT / "requirements-manifest.json").read_text())
for name, digest in requirements["files"].items():
    assert sha(ROOT / "frozen" / name) == digest
for name, digest in custody["harness_sha256"].items():
    assert sha(ROOT / "qualified/scripts" / name) == digest
extra = json.loads((ROOT / "supplemental-harness.json").read_text())
for name, digest in extra["files"].items():
    assert sha(ROOT / "qualified/scripts" / name) == digest
files = ["recover.py", "oracle-freeze.md", "requirements-manifest.json", "custody-before.json",
         "custody-after.json", "supplemental-harness.json", "sampler.py", "run-case.ps1",
         "test_capacity.py", "finalize.py", "capacity-tests.log", "capacity-tests.exit.txt",
         "custody-after.log", "custody-after.exit.txt"]
tasks = {}
for case, population in (("status", 11), ("repair", 7)):
    output = Path((ROOT / (case + "-output.txt")).read_text())
    obs = json.loads((output / "observations.json").read_text())
    run = json.loads((output / "report.json").read_text())
    assert obs["status"] == "BASELINE_OBSERVED" and len(obs["facts"]) == population
    assert all(row == dict(expected=True, observed=True, status="PASS") for row in obs["facts"].values())
    assert obs["served_before"] == obs["served_after"] and len(obs["served_after"]) == 7
    assert run["browser"]["product"] == "Chrome/158.0.8127.89"
    assert not run["guard_events"] and not run["blocked_page_requests"] and not run["page_errors"]
    raw = (ROOT / (case + "-sampler.sha256.txt")).read_bytes()
    digest = raw.decode("utf-16" if raw.startswith(b"\xff\xfe") else "utf-8-sig").strip()
    assert digest == sha(ROOT / "sampler.py")
    tasks[case] = dict(observations=obs, script_sha256=digest,
                       browser=run["browser"]["product"], guard_events=0, blocked_requests=0, page_errors=0)
    files += [case + "-output.txt", case + "-sampler.sha256.txt", case + ".log", case + ".exit.txt",
              str((output / "observations.json").relative_to(ROOT)).replace("\\", "/"),
              str((output / "report.json").relative_to(ROOT)).replace("\\", "/")]
for case in ("status", "repair", "capacity-tests", "custody-after"):
    raw = (ROOT / (case + ".exit.txt")).read_bytes()
    assert raw.decode("utf-16" if raw.startswith(b"\xff\xfe") else "utf-8-sig").strip() == "0"
record = dict(
    disposition="EARLY_ORACLES_AND_BASELINE_CAPACITY_ONLY; D01–D04 NOT_QUALIFIED",
    baseline=custody["commit"], package_cohort="Exact immutable Stage06candidate1 bits; not a Stage07 candidate",
    wheel_sha256=custody["wheel_sha256"], package_manifest_sha256=custody["package_manifest_sha256"],
    custody_before_after_sha256=sha(ROOT / "custody-before.json"),
    custody="All92 Git468 src/root, provided source src/root, wheel and installed pairs/all5 entries independently verified before/after. Every completed task seven real served assets match before/after.",
    oracle_freeze_sha256=sha(ROOT / "oracle-freeze.md"),
    preparation_exposure="No Stage07 candidate implementation/rationale/progress or working-copy register read. Only exact468 objects. Prior Stage06 exposure remains historical and disclosed, not new Stage07 design exposure.",
    source_contracts="Frozen goal/AGENTS/handoff/design, Stage07/D01–D04/INV01–10, rounds17–20 and qualified Stage06; pertinent diagnostic/history/recovery/archive/server/runtime/UI source frozen and byte-bound. No private method source published or new native-method certification.",
    tasks=tasks,
    functional_before=dict(
        D01="ALREADY_CORRECT named subset: actual503 incident,200 same-generation recovery, canonical test-clock stale unknown/discrete samples, known configuration revision invalidation and active-binding absence. Navigation adds no traffic/mutation; no continuous uptime claim.",
        D02="OBSERVED: normal incident screen displays3 technical paragraphs before the incident, no in-card native action, generic Control next-action text. Actual Control followup opens exact saved service. Advanced explicitly exposes ledger and truthfully says logs unavailable. This is composition evidence, not a backend defect or human effort/satisfaction score.",
        D03="ALREADY_CORRECT named subset: actual encrypted download, corrupt own-history hold, readonly200 preview showing exact service/count/impact and safe Cancel focus, native200 Cancel restores visible preview focus. Four protected files and exact directory inventory unchanged, zero archives/confirmations/actions.",
        D04="NOT_RUN: capacity/export/ack/deletion/uncertain contextual return; obligations retained, not falsely passed by baseline completion.",
    ),
    material_security_defect_observed=False,
    tests="4/4 small actual-cancel/count/missing/false-fact/completion-vs-proof evaluator controls; no product model, framework or broad suite.",
    first_failures="None: both actual task attempts and the4 controls completed first try. PowerShell may wrap unittest stderr as NativeCommandError text; recorded child exit0 and all4 results are retained, not an application/test failure.",
    source_scope="Same sampler hash for both tasks. Original fixtures/runner/CDP/SafetyGuard/Fetch/process/numeric-loopback guard source unchanged. Native helper reuses exact original HELPERS and rejects hidden/disabled/closed-details/disabled-fieldset controls. No private application draft mutation.",
    protected_state_note="Status task intentionally makes one own canonical service transaction and changes own test clock/active binding; not reported as an unchanged-config whole task. Repair intentionally corrupts only its own history before the protected preview/cancel snapshot. No archive deletion, credential/account fixture or actual VPN/IO.",
    remaining_NOT_RUN={
        "D01": ["real process restart", "dry-run", "browser timer-only expiry", "status GET failure", "retained Stop during simultaneous failed reads"],
        "D02": ["candidate concise hierarchy/contextual actions", "full authenticated bounded redacted log delivery/filter/export"],
        "D03": ["foreign backup", "preview expiry/stale/session/auth", "confirmation and selected archive export/acknowledgement"],
        "D04": ["capacity recovery", "uncertain repair/removal no replay", "contextual return after capacity recovery"],
    },
    limits="No allD-case capacity/acceptance inferred from exit0/NOT_RUN; no all15/1194/full/native114/Docker/zoom reruns. No predicted numeric click target, human/ordinary-install/native/G00/G17/full-product acceptance. Full logs remain separately HOLD where backend absent.",
    environment=dict(python=sys.version.split()[0], interpreter="G:/NexusQualification/ux-runtime/venv/Scripts/python.exe",
                     browser="Chrome158.0.8127.89", state="Fresh reviewer-owned G paths; numeric-loopback listeners and owned Chrome profiles only"),
    artifacts={p: dict(sha256=sha(ROOT / p), bytes=(ROOT / p).stat().st_size) for p in files},
    publication_allowlist="Only indexed reviewer files/public frozen source and requirement manifests plus this receipt. Do not copy runs/**/state, keys/identity/tokens/config/envelopes, owned encrypted downloads, private-logs or profile residue.",
    writes="Only G:/NexusQualification/ux-stage07-independent-v1. No author/register/Git write or push, progress polling, first-access GUI/IO/clipboard/broker or old-lab mutation.",
    next="Return this early baseline/oracle result, then wait for explicit immutable Stage07 candidate. Separate queued creation-candidate review is disjoint and does not grant Stage07 implementation access.",
)
dest = ROOT / "review.json"
assert not dest.exists()
dest.write_text(json.dumps(record, indent=2) + "\n")
print("review_sha256=" + sha(dest))
print("sampler_sha256=" + sha(ROOT / "sampler.py"))
print("oracle_freeze_sha256=" + sha(ROOT / "oracle-freeze.md"))
