"""Narrow adapter-only response-capture correction; no product/control change."""
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
dest = ROOT / "replacement-attempt2"
assert not dest.exists()
assert (ROOT / "narrow2-first-failure.json").is_file()
old = (ROOT / "test_replacement.py").read_text()
before = "                response = await b.login(renewed)\n"
after = """                response = await b.request("POST", "/api/login", {
                    "token": renewed.token_path.read_text().strip()})
                assert response.status == 200, "actual B login must succeed"
                actual_login = json.loads(response.text)
                b.session = actual_login["session"]
                b.csrf = actual_login["csrf"]
"""
assert old.count(before) == 1
new = old.replace(before, after)
dest.mkdir()
for n in ("temp", "local/Temp/opencode", "output"):
    (dest / n).mkdir(parents=True, exist_ok=True)
for name in ("protocol_requests.py", "replacement_eval.py"):
    (dest / name).write_bytes((ROOT / name).read_bytes())
(dest / "test_replacement.py").write_bytes(new.encode())
diff = "".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
    fromfile="narrow2/test_replacement.py", tofile="replacement-attempt2/test_replacement.py"))
(dest / "response-capture-only.diff").write_bytes(diff.encode())
sha = lambda raw: hashlib.sha256(raw).hexdigest()
record = dict(
    original_source_sha256=sha((ROOT / "test_replacement.py").read_bytes()),
    corrected_source_sha256=sha((dest / "test_replacement.py").read_bytes()),
    correction="Use same original request protocol for B POST/login and copy its exact original client credential update, while retaining actual response. No extra request; no private server auth state/consume_login patch.",
    predicates_unchanged=True, additional_explicit_B_login_status_assertion=True,
    freeze_before_execution=True, original9_and_two_negative_controls_NOT_REPEATED=True,
    command="original safe_pytest <new>/test_replacement.py::test_E06_active_session_replacement_actual_HTTP -p scripts.egress_diagnostic_test_cleanup -x -q -o cache_dir=<new>/output/pytest-cache",
    files={n: sha((dest / n).read_bytes()) for n in
           ("protocol_requests.py", "replacement_eval.py", "test_replacement.py", "response-capture-only.diff")})
(dest / "source-freeze.json").write_text(json.dumps(record, indent=2) + "\n")
print(sha((dest / "source-freeze.json").read_bytes()))
