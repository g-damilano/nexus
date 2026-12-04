"""Requirements/oracle/source freeze only. No test/product/browser imports."""
import ast
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
sha = lambda raw: hashlib.sha256(raw).hexdigest()
def put(name, raw):
    path = ROOT / name
    assert not path.exists(), name
    path.write_bytes(raw)
def json_put(name, value):
    put(name, (json.dumps(value, indent=2) + "\n").encode())

prereq = json.loads((ROOT / "prerequisites.json").read_bytes())
for name, row in prereq["files"].items():
    assert sha((ROOT / "frozen" / name).read_bytes()) == row["sha256"]
tree = ast.parse((ROOT / "oracles.py").read_text())
families = ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign)
    and any(isinstance(t, ast.Name) and t.id == "FAMILIES" for t in n.targets)))
tests = [n.name for n in ast.parse((ROOT / "test_oracles.py").read_text()).body
         if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
assert list(families) == [f"V{i:02}" for i in range(1, 9)]
assert sum(len(row["facts"]) for row in families.values()) == 40
assert len(tests) == 8
json_put("task-plan.json", families)
names = ["recover.py", "oracles.py", "test_oracles.py", "ORACLE-FREEZE.md",
         "REPLAY.md", "prerequisites.json", "task-plan.json", "freeze.py"]
names += ["frozen/" + name for name in prereq["files"]]
json_put("source-freeze.json", dict(
    phase="REQUIREMENTS_BEFORE_UI_CANDIDATE_SOURCE_RATIONALE_OR_ADAPTER",
    files={n: sha((ROOT / n).read_bytes()) for n in sorted(names)},
    user_task_families=8, critical_facts=40, evaluator_control_sources=8,
    UI_candidate_inspected=False, browser_API_or_test_execution=False,
    candidate_adapter="UNBOUND; defer until immutable UI handoff",
    candidate_paths_labels_selectors_poll_counts_export_schema="UNBOUND",
    mandatory_cache_policy="-o cache_dir=<own G output outside immutable SOURCE>; PYTHONDONTWRITEBYTECODE=1"))
receipt = dict(
    outcome="VIEWER_REQUIREMENTS_ORACLES_FROZEN__ALL_NOT_RUN",
    original_goal_design_UXplanD02_auditA07_and_reviewed_core_contract_read=True,
    prerequisite_source_manifest_sha256=sha((ROOT / "prerequisites.json").read_bytes()),
    design_authority="7ec1d787f461b6544750b001ac1c639f6335f762",
    reviewed_core_contract="954098bcf491e68b70cab5493152608186e69a1d",
    UI_author_source_worktree_progress_or_rationale_inspected=False,
    source_freeze_sha256=sha((ROOT / "source-freeze.json").read_bytes()),
    oracle_document_sha256=sha((ROOT / "ORACLE-FREEZE.md").read_bytes()),
    semantic_contract_source_sha256=sha((ROOT / "oracles.py").read_bytes()),
    evaluator_controls_source_sha256=sha((ROOT / "test_oracles.py").read_bytes()),
    population=dict(task_families=8, critical_boolean_facts=40,
                    task_families_executed=0, task_families_NOT_RUN=8,
                    evaluator_controls=8, evaluator_controls_executed=0,
                    evaluator_controls_NOT_RUN=8, product_PASS=0, product_FAIL=0),
    dispositions={key: dict(purpose=row["purpose"], required_facts=row["facts"], status="NOT_RUN")
                  for key, row in families.items()},
    strict_controls=tests,
    scope="Readonly explicit-Advanced Management events only, authenticated actual core data, volatile process512/page128; not runtime/process/traffic/health/durable logs",
    threat_boundaries=[
        "Actual HTTP save/edit/plan-derived primary rows, no static fake viewer/model/ready authority",
        "Native service/severity/local-time exact UTC6 headers; no query/body or silent scope widening",
        "Local bounded search honest; cursor/gap/loss/error/503/empty truth; no GET feedback/control/writer/probe",
        "Pending Pause freezes rows/cursor; hidden/off/doc-hidden no polling; exact source-bound request counts",
        "Exact declared reviewed export scope; fixed safe field allowlist, no unknown/raw/private dump",
        "Real current401, lateA200, lateA401, B401 session ownership; no replay/private auth/generation/draft injection",
        "Shared Control/Status/draft/Stop/CAS/peers and A01 composition require affected actual carryforward",
        "Native keyboard/focus/scroll/44px/overflow and genuine200 scope; parent zoom only attributed parent exact-candidate evidence"],
    source_qualification_limit="Impossible oldcursor+newsession generation-hardening branch may be explicitly SOURCE_QUALIFIED, not fabricated or counted as executed; actual restart/session-reset path still required",
    candidate_binding="UNBOUND: no label/selector/read cadence/export representation/candidate identity invented",
    privacy="Only public immutable prerequisite sources and literal-only evaluator contracts; no private Kairos source, operator state, auth capabilities, key/config/instance/history/profile fingerprints, raw logs or real data",
    separate_holds=["Full D02/A07 runtime/process logs", "Human/full accessibility/install/live/native/G00/G17/Q/H/full-product",
                    "Parent combined Docker/genuine200/integration remains separate", "No old core/GUI/native/full replay in this preparation"],
    operations="Immutable Git reads/own G source writes+AST/hash custody only; no product/test/browser/API/native/Docker/VPN/profile/download/clipboard/production edit/dependency install/Git write/push/main index/polling",
    next="WAIT for explicit immutable UI candidate; freeze exact source/adapters before bounded actual replay; no author worktree/progress inspection")
json_put("review.json", receipt)
manifest_names = [*names, "source-freeze.json", "review.json"]
manifest = {n: dict(sha256=sha((ROOT / n).read_bytes()), bytes=(ROOT / n).stat().st_size)
            for n in sorted(manifest_names)}
manifest_raw = (json.dumps(manifest, indent=2) + "\n").encode()
put("PACKET-FILES.json", manifest_raw)
archive = ROOT / "events-ui-prereq-v1.zip"
assert not archive.exists()
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
    for n in sorted([*manifest, "PACKET-FILES.json"]):
        info = zipfile.ZipInfo(n, (2026, 12, 4, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, (ROOT / n).read_bytes())
with zipfile.ZipFile(archive) as z:
    for n, row in manifest.items():
        assert sha(z.read(n)) == row["sha256"]
summary = dict(
    outcome=receipt["outcome"], archive=str(archive), archive_sha256=sha(archive.read_bytes()),
    review_sha256=sha((ROOT / "review.json").read_bytes()),
    source_freeze_sha256=receipt["source_freeze_sha256"],
    oracle_sha256=receipt["oracle_document_sha256"],
    evaluator_controls_source_sha256=receipt["evaluator_controls_source_sha256"],
    manifest_sha256=sha(manifest_raw), manifest_files=len(manifest),
    families=8, facts=40, evaluator_controls=8,
    actual_executions=0, UI_candidate_inspected=False, no_push=True)
json_put("freeze-summary.json", summary)
print(json.dumps(summary, indent=2))
