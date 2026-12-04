"""Append-only prereq/oracle/source packet; no imports of product/test modules."""
import ast
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
sha = lambda b: hashlib.sha256(b).hexdigest()
def put(name, raw):
    p = ROOT / name
    assert not p.exists(), "never overwrite:" + name
    p.write_bytes(raw)
def json_put(name, value):
    put(name, (json.dumps(value, indent=2) + "\n").encode())

prereq = json.loads((ROOT / "prerequisites.json").read_bytes())
for name, row in prereq["files"].items():
    assert sha((ROOT / "frozen" / name).read_bytes()) == row["sha256"]
tree = ast.parse((ROOT / "oracles.py").read_text())
assignment = next(n for n in tree.body if isinstance(n, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == "CASES" for t in n.targets))
cases = ast.literal_eval(assignment.value)
assert list(cases) == [f"E{i:02}" for i in range(1, 19)]
assert sum(len(row["facts"]) for row in cases.values()) == 72
tests_ast = ast.parse((ROOT / "test_oracles.py").read_text())
tests = [n.name for n in tests_ast.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
assert len(tests) == 9
json_put("case-plan.json", cases)
sources = ["recover.py", "oracles.py", "test_oracles.py", "ORACLE-FREEZE.md",
           "REPLAY.md", "prerequisites.json", "case-plan.json", "freeze.py"]
sources += ["frozen/" + name for name in prereq["files"]]
source_hashes = {n: sha((ROOT / n).read_bytes()) for n in sorted(sources)}
json_put("source-freeze.json", dict(
    scope="A07 core independent preparation before candidate source exposure",
    files=source_hashes, product_cases=18, required_semantic_facts=72,
    evaluator_control_sources=9, candidate_inspected=False,
    execution="NONE: source extraction and AST/byte custody only, no tests or product import",
    fixture_adapter="DEFERRED until immutable candidate2 handoff; not mocked or invented",
    safe_launcher_sha256=prereq["files"]["scripts/safe_pytest.py"]["sha256"],
    mandatory_future_cache_option="-o cache_dir=<own fresh G OUTPUT outside immutable SOURCE>",
))
receipt = dict(
    outcome="PREPARATION_ORACLES_FROZEN__ALL_PRODUCT_AND_CONTROL_CASES_NOT_RUN",
    prerequisite_pins=prereq["pins"],
    prerequisites_sha256=sha((ROOT / "prerequisites.json").read_bytes()),
    original_goal_D02_A07_auth_redaction_control_history_sources_read=True,
    prerequisite_files_identical_at_both_pins=len(prereq["files"]),
    candidate_or_author_A07_implementation_inspected=False,
    original_oracle_freeze_sha256=sha((ROOT / "ORACLE-FREEZE.md").read_bytes()),
    semantic_contract_source_sha256=sha((ROOT / "oracles.py").read_bytes()),
    literal_evaluator_test_source_sha256=sha((ROOT / "test_oracles.py").read_bytes()),
    source_freeze_sha256=sha((ROOT / "source-freeze.json").read_bytes()),
    population=dict(semantic_cases=18, required_boolean_facts=72,
                    semantic_cases_executed=0, semantic_cases_NOT_RUN=18,
                    evaluator_controls=9, evaluator_controls_executed=0, evaluator_controls_NOT_RUN=9,
                    product_PASS=0, product_FAIL=0, no_product_baseline_replay=True),
    case_dispositions={case: dict(status="NOT_RUN", purpose=row["purpose"],
                                 required_facts=row["facts"]) for case, row in cases.items()},
    evaluator_controls=tests,
    implementation_binding="Routes/codes/schema/capacity/cursor/time domains and actual aiohttp/core adapter DEFERRED; no new framework/product model/capability/response invented",
    future_replay="REPLAY.md: existing real-byte Requests/prepare_state/control fixture; original safe_pytest import/network/process guard; explicit G output cache_dir outside immutable SOURCE",
    first_failures="NONE: no product/evaluator run performed; preserve every future first attempt and source before execution",
    holds=["Full Advanced UI/runtime events/pause-resume/search/log-delivery UI remain HOLD",
           "Management-only volatile core NOT_YET_QUALIFIED; useful config-unavailable diagnostics required",
           "Human/Q/H/native/G00/G17/live/whole-product and existing logging holds unchanged"],
    privacy="Public immutable source/Git hashes and synthetic literal evaluator inputs only; no actual state/credential/token/key/instance/history fingerprint, raw private profile/traffic/log or host access",
    operations="Git immutable blob reads and own G source/custody writes only. No product imports/tests/browser/listener/network/VPN/Docker/global dependency/prod/policy edit, other owner tree/progress inspection, commit/push/index or polling.",
    next="WAIT for explicit immutable candidate2 identity/manifest/wheel/early scope; then independently bind/freeze minimal actual adapter without changing original purpose or accepting metadata-only success.")
json_put("review.json", receipt)
names = [*sources, "source-freeze.json", "review.json"]
manifest = {n: dict(sha256=sha((ROOT / n).read_bytes()), bytes=(ROOT / n).stat().st_size)
            for n in sorted(names)}
manifest_raw = (json.dumps(manifest, indent=2) + "\n").encode()
put("PACKET-FILES.json", manifest_raw)
archive = ROOT / "events-core-prereq-v1.zip"
assert not archive.exists()
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
    for name in sorted([*manifest, "PACKET-FILES.json"]):
        info = zipfile.ZipInfo(name, (2026, 12, 4, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, (ROOT / name).read_bytes())
with zipfile.ZipFile(archive) as z:
    for name, row in manifest.items():
        assert sha(z.read(name)) == row["sha256"]
summary = dict(
    outcome=receipt["outcome"], archive=str(archive), archive_sha256=sha(archive.read_bytes()),
    review_sha256=sha((ROOT / "review.json").read_bytes()),
    source_freeze_sha256=receipt["source_freeze_sha256"],
    oracle_sha256=receipt["original_oracle_freeze_sha256"],
    semantic_contract_source_sha256=receipt["semantic_contract_source_sha256"],
    test_source_sha256=receipt["literal_evaluator_test_source_sha256"],
    file_manifest_sha256=sha(manifest_raw), manifest_files=len(manifest),
    semantic_cases=18, semantic_facts=72, evaluator_controls=9,
    executed_tests=0, candidate_inspected=False, no_push=True)
json_put("freeze-summary.json", summary)
print(json.dumps(summary, indent=2))
