"""Early native/source review only; no broad creation or live-operation claim."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def text(p):
    raw = p.read_bytes()
    return raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")


assert (ROOT / "custody-before.json").read_bytes() == (ROOT / "custody-after.json").read_bytes()
custody = json.loads((ROOT / "custody-before.json").read_text())
native = json.loads(text(ROOT / "native-faults-ready.log"))
assert native["outcome"] == "PASS_SCOPED_EXPECTED_UNCERTAIN" and native["cases"] == 2
assert text(ROOT / "native-faults-ready.exit.txt").strip() == "0"
for row in native["results"]:
    for key in ("pass", "real_owned_process", "actual_exit_observed", "custody_retained_on_return",
                "retained_unknown_custody"):
        assert row[key] is True
    for key in ("first_release_clean", "post_exit_release_clean", "terminal_claim_after_fault"):
        assert row[key] is False
assert text(ROOT / "native-faults.exit.txt").strip() == "1"
assert "cannot be converted to type 'System.String'" in text(ROOT / "native-faults.log")
assert text(ROOT / "emergency-fault.exit.txt").strip() == "1"
assert "interactive_sta_desktop_required" in text(ROOT / "emergency-fault.log")
assert not (ROOT / "emergency-owned/result.json").exists()
recovered = json.loads((ROOT / "source-manifest.json").read_text())
for name, data in recovered["git_files"].items():
    assert sha(ROOT / "frozen" / name) == data["sha256"]
for name, data in recovered["bundle"].items():
    assert sha(ROOT / "frozen/bundle" / name) == data["sha256"]
# Retain public source authority already read before this candidate's receipt.
repo = "G:/NexusQualification/deployment-mount-preflight-v1"
requirements = {}
for name in ("OPENCODE-GOAL.txt", "DEPLOYMENT-SPECIFICATION.md"):
    path = "docs/web-control-centre/" + name
    raw = subprocess.check_output(["git", "-C", repo, "-c", "safe.directory=" + repo,
        "show", custody["commit"] + ":" + path], stderr=subprocess.PIPE)
    target = ROOT / "frozen" / path
    assert not target.exists()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    requirements[path] = hashlib.sha256(raw).hexdigest()
files = [
    "requirements-freeze.md", "recover.py", "verify.py", "finalize.py", "source-manifest.json",
    "custody-before.json", "custody-after.json", "custody-after.log", "custody-after.exit.txt",
    "native-custody-faults-first.ps1", "native-custody-faults.ps1",
    "native-faults.log", "native-faults.exit.txt", "native-faults-ready.log", "native-faults-ready.exit.txt",
    "emergency-form-fault.ps1", "emergency-fault.log", "emergency-fault.exit.txt",
    "native-owned/StartAfterAssociation.cs",
    "native-owned-ready/StartAfterAssociation.cs", "native-owned-ready/ProcessDispose.cs",
    "native-owned-ready/fixed child/CreationChecks.ps1",
]
result = dict(
    status="PASS_SCOPED_EARLY_SOURCE_AND_TWO_NATIVE_CUSTODY_FAULTS; GRAPHICAL_EXCEPTION_QUALIFICATION_HOLD",
    candidate=custody["commit"], parent=custody["parent"],
    requirement_order="Original goal/deployment and independent653/startup/custody requirements read first, then frozen eabd receipt/13-file bundle/source/tests. No old oracle replay, changing owner tree, Stage07 candidate inspection or cross-artifact replay.",
    freeze_sha256=sha(ROOT / "requirements-freeze.md"),
    prior_custody=recovered["original_independent"],
    custody=dict(
        zip_sha256=custody["zip_sha256"], manifest_sha256=custody["manifest_sha256"],
        before_after_sha256=sha(ROOT / "custody-before.json"),
        fixed_file_count=13, zip_files_including_manifest=14,
        actual="Full exact basename set/purpose, every supplied directory/ZIP/frozen byte, Git blob and SHA independently matched eabd. Noncreation bundle payload also matches exact2dd parent. Protected whole src/nexus/root/firstaccess/core diff is empty; server/bootstrap/accounts/app/index hashes independently checked unchanged.",
        identities=custody["fixed_bundle"], unchanged_auth_app=custody["unchanged_auth_application"],
        trust="Unsigned local Git-byte custody only; no signature/publisher/malicious-same-user or distribution trust.",
    ),
    source_review={
        "single_writer_and_consent": "Label ASCII display only; fixed executable/script/arguments, random names, G-only fresh input, process-local settings. Create's committed/attempt gate precedes one explicit ApproveCreation child. GUI introduces no Docker writer, Stop/Kill/tree/adoption/delete/restart/reissue; original sole creator,45s own-CLI kill behavior and exact new-owned launch-failure Stop unchanged.60s GUI warning is observation only, not a hard overall lifetime.",
        "registry": "Child enters native static registry before Process allocation/property/start/drain setup. Before-start failures may mark known noChild; an attempted Start failure remains uncertain. Missing or faulted drain/EOF/disposal cannot be promoted to terminal/Release. This is truthful retained custody, not guaranteed reclamation.",
        "streams_and_result": "Two real drain tasks keep at most64KiB each while draining excess; stderr/nonzero/overflow/parse/mismatched result fails acceptance. Evaluate only follows terminal+bothEOF; UI progression only after successful Release. Creator report is not final authority: separate VERIFY then explicit HANDOFF checks remain.",
        "source_and_handoff": "Full13 source verification before stage, copied8 existing firstaccess/core/assets checked; MAC/ownership/live exact resource/boot/health rechecked before existing FirstAccess Form. No automatic Read/login/token/browser/clipboard path introduced.",
        "exceptional_UI": "Primary finally stops/disposes its UI timer even with retained native custody; top-level catch opens emergency registry-custody Form. Normal Close deferred while owned children remain. These branches are source-reviewed, NOT independently GUI-fault-qualified because desktop gate blocked.",
        "TOCTOU": "Hash checks are repeated, not an atomic execution lock. Same-user/source/manifest replacement and publisher authenticity are explicitly outside unsigned local trust. No source-race fault replay or distribution guarantee claimed.",
    },
    native_actual=native,
    native_fault_method=dict(
        original_source_sha256=custody["fixed_bundle"]["CreationNative.cs"]["sha256"],
        test_sha256=sha(ROOT / "native-custody-faults.ps1"),
        seams="Two isolated namespaces cloned from exact native source. Replace only Process.Start expression with actual p.Start then throw, or Process.Dispose expression with throwing seam. Original registry/catches/Terminal/Evaluate/Release unchanged. Actual fixed System32 PowerShell children, not fake Process objects.",
        StartAfterAssociation="Actual child starts, injected throw occurs before drain assignment, registry retains exact Process; Release refused before and after actual exit, UNKNOWN retained, no retry/absence inference.",
        ProcessDispose="Actual child exits and both drains finish; nominal projection passes before injected disposal failure. Release fails and native registry retains uncertain object; terminal/cleanup not falsely promoted.",
        cleanup="Reviewer independently drains only the tiny Start-fault child after actual exit and disposes captured exited processes. Product retains uncertain registry entries in this private test host. No early product cleanup claim; test-host exit occurs with no running fixture child.",
        production_operations="Zero Docker/HTTP/port/token/browser/clipboard/old-resource operations; no Stop/Kill or OS failure induction.",
    ),
    first_failures=[
        "First native fixture attempt failed at Reflection.Invoke argument conversion (PSObject->String), before invoking native Preflight. Initial source/log/generated C# retained. Changed only invocation to direct typed factory calls; exact fault/control-flow/oracles preserved. Ready run2/2 passed.",
        "Exceptional Form test failed at unchanged FirstAccess interactive_sta_desktop_required gate (Desktop.Available false). No Form, preflight or creation child started. Source/result absence/log/exit retained. Gate not bypassed or mocked; no retry.",
        "Producer's earlier G:/ versus G:\\ driver failure remains its separate historical receipt/cohort, not a reviewer execution.",
    ],
    graphical_probe=dict(status="NOT_RUN_DESKTOP_GATE",
        source_sha256=sha(ROOT / "emergency-form-fault.ps1"),
        intended="One real original Form and real original registry child; fixed native fixture source only, observing primary timer seam, induced primary Dispose after explicit consent, original exceptional wrapper. No fake Child.",
        not_observed=["postcommit emergency visible custody", "primary callbacks stopped in actual fault", "pending emergency Close response", "late real-child completion/no VERIFY", "emergency release/close"],
        limitation="All remain NOT_RUN, not passed from producer early positives or source review. Pending noncloseable behavior is not human installer acceptance."),
    remaining_NOT_RUN=[
        "Allocation/property/stream allocation/EOF/Task.Run/physical OS failures beyond exact two expression faults",
        "Actual exceptional Form/timer/fallback faults and pre-consent cancel/Escape/source-race cases",
        "Production preflight/real Docker/new resources/new port, double-click WSH",
        "Explicit real handoff, MAC/live ownership/health failures, token/auth/browser/clipboard operations",
        "Broader future GUI/fault/accessibility/DPI matrix, ordinary install/release/distribution/publisher trust",
    ],
    no_material_product_defect_observed_in_executed_scope=True,
    disposition="Parent may use this early source/custody/two-native-fault disposition only. It does not open actual Docker/new-port/token/browser/clipboard gates or authorize broad readiness claims. Exceptional GUI custody is still held for supported-desktop replay; no owner repair was made.",
    requirements_sha256=requirements,
    artifacts={name: dict(sha256=sha(ROOT / name), bytes=(ROOT / name).stat().st_size) for name in files},
    publication_allowlist="This receipt and explicit reviewer/frozen public source/hash/test-output artifacts only. No fixture/private compile caches/host logs, future creation-attempt records/keys/config/envelopes or old-lab artifacts.",
    work_boundaries="Only this external reviewer root written. No owner/register/Git write/push or progress polling. Stage07 baseline c4f6300e remains frozen; latest c340 artifact heads-up is not authority for candidate inspection/testing.",
    method_ceiling="Bounded single-agent independent source/security/fault review. No new private/native-method/G00/G17, human/ordinary-install/live/full-product certification.",
)
path = ROOT / "review.json"
assert not path.exists()
path.write_text(json.dumps(result, indent=2) + "\n")
print("review_sha256=" + sha(path))
print("native_faults_sha256=" + sha(ROOT / "native-custody-faults.ps1"))
print("source_manifest_sha256=" + sha(ROOT / "source-manifest.json"))
