"""Freeze narrow approved followup before pure probe or replacement execution."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent / "candidate2"
sha = lambda raw: hashlib.sha256(raw).hexdigest()
def put(name, raw):
    path = ROOT / name
    assert not path.exists(), name
    path.write_bytes(raw)
assert sha((OLD / "review.json").read_bytes()) == "21731faeff8b877a2e8a14cbfd82c8d35961e49404394c91fd924622d8842ec4"
assert sha((OLD / "events-core-candidate2-independent-v1.zip").read_bytes()) == "d6bba1e6ce4411d7a5193ef2952651dd97a42f590243d8a00fa3e3e332fda49c"
assert sha((OLD / "test_core.py").read_bytes()) == "6a8729cbcbe966c03bc9b1fc30784a2972dab8127672c27e6fe4839a4712bc15"
for n in ("oracles.py", "test_oracles.py", "protocol_requests.py"):
    assert (ROOT / n).read_bytes() == (OLD / n).read_bytes()
for name in ("test_owned_sink_probe.py", "replacement_eval.py", "test_replacement.py"):
    ast.parse((ROOT / name).read_text())
source_server = (ROOT / "frozen/src/nexus/management/server.py").read_text()
source_bootstrap = (ROOT / "frozen/src/nexus/management/bootstrap.py").read_text()
pins = {}
for label, raw, names in (
    ("server", source_server, ("login", "session", "logout")),
    ("bootstrap", source_bootstrap, ("consume_login", "prepare_state")),
):
    functions = {n.name: n for n in ast.walk(ast.parse(raw))
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for name in names:
        pins[label + "." + name] = sha(ast.dump(functions[name], include_attributes=False).encode())
put("server-bootstrap-function-pins.json", (json.dumps(pins, indent=2) + "\n").encode())
diff = ""
for name in ("test_owned_sink_probe.py", "replacement_eval.py", "test_replacement.py"):
    diff += "".join(difflib.unified_diff([], (ROOT / name).read_text().splitlines(True),
                                       fromfile="/dev/null", tofile="narrow-run2/" + name))
put("followup-adapter.diff", diff.encode())
names = ["bind.py", "prepare.py", "historical-association.json",
         "test_owned_sink_probe.py", "replacement_eval.py", "test_replacement.py",
         "oracles.py", "test_oracles.py", "protocol_requests.py", "custody-before.json",
         "server-bootstrap-function-pins.json", "followup-adapter.diff", "freeze_followup.py"]
names += [p.relative_to(ROOT).as_posix() for p in (ROOT / "frozen").rglob("*") if p.is_file()]
record = dict(
    approved_scope="TEST_ONLY_NARROW_FOLLOWUP; NO_REPLAY_OF_ORIGINAL18",
    candidate_source="954098bcf491e68b70cab5493152608186e69a1d",
    historical_run1_review_sha256="21731faeff8b877a2e8a14cbfd82c8d35961e49404394c91fd924622d8842ec4",
    original18_assertions_and_exit1_failure_preserved=True,
    files={n: sha((ROOT / n).read_bytes()) for n in sorted(names)},
    phase1="One pure actual owned logger probe via original safe_pytest. Inspect actual open own file sink association, Win32 rename lock, call unchanged13-line hook, prove closed/rename succeeds, normal original temp cleanup and launcherexit0. No API/body input.",
    phase2_gate="Only if phase1 passes with normal temp deletion and clean exit0; use unchanged hook as pytest plugin -p scripts.egress_diagnostic_test_cleanup.",
    phase2="Original9 controls + two literal replacement-negative controls + ONE actual E06 active-replacement subcase. No all18/227/full rerun.",
    E06="A actual active before and after controlled prepare_state on same synthetic state and before B; actual B login on SAME app, B200/A401, oldCSRF403-before-body, cookie-no-authority, same gen/config/key/identity/profile bytes, no control/feedback",
    bootstrap_scope="Controlled owned test token renewal ONLY; no reissue API, restart, private session/consume_login monkeypatch or product lifecycle authority",
    helper_unchanged_and_child_process_only=True,
    launcher="Original immutable source safe_pytest.py -x -q -o cache_dir=<own G output outside SOURCE>; PYTHONDONTWRITEBYTECODE=1",
    stop_at_new_semantic_or_cleanup_failure=True, no_blind_retry_or_forced_unlock=True,
    no_execution_before_source_freeze=True)
put("followup-source-freeze.json", (json.dumps(record, indent=2) + "\n").encode())
print(sha((ROOT / "followup-source-freeze.json").read_bytes()))
