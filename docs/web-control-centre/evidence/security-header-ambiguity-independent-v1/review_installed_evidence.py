"""Static public-evidence crosscheck only: no build/install/replay/target access."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path("G:/NexusQualification/integrate-ux-docker-v1")
OUT = Path(__file__).resolve().parent
PREFIX = "docs/web-control-centre/evidence/security-header-ambiguity-v1/"
PUBLIC = "a0c85ebf0212fa39fa03c55bae6935655a969c2b"


def public_read(name):
    return subprocess.check_output([
        "git", "-c", "safe.directory=" + ROOT.as_posix(), "show",
        PUBLIC + ":" + PREFIX + name,
    ], cwd=ROOT, stderr=subprocess.PIPE)


wrapper = public_read("installed-replay.py")
assert hashlib.sha256(wrapper).hexdigest() == "c51a78c7eb79ede88c7967a5eaabf8b5047d6a58ff4d7b95d5e6814c8b55aa6f"
recipe_path = "docs/web-control-centre/evidence/runtime-log-api-v1/installed-replay.py"
recipe = subprocess.check_output([
    "git", "-c", "safe.directory=" + ROOT.as_posix(), "show",
    "cb6066b9836d3af599552207ea867a5dae4a88ef:" + recipe_path,
], cwd=ROOT, stderr=subprocess.PIPE)
assert hashlib.sha256(recipe).hexdigest() == "ebfcf106883b2de4b58cab7c0d6a30e188d59d96da26787618b87d35c9bf65fc"
tree = ast.parse(wrapper)
bindings = next(ast.literal_eval(node.value) for node in tree.body
                if isinstance(node, ast.Assign) and any(
                    isinstance(t, ast.Name) and t.id == "bindings" for t in node.targets))
assert len(bindings) == 5
text = recipe.decode()
for before, after in bindings.items():
    assert text.count(before) == 1
    text = text.replace(before, after)
compile(text, "<static-bound-recipe>", "exec")
custody = json.loads(public_read("installed-custody.json"))
results = json.loads(public_read("installed-results.json"))
own = json.loads((OUT / "custody.json").read_bytes())
dependency_hashes = {item["path"]: item["raw_git_sha256"] for item in own["dependencies"]}
assert dependency_hashes["tests/test_management_security_review.py"] == "ad4a76da87c17dcaf487fdfb198634160177713fd2b0a0a5355c20bbf1171526"
assert dependency_hashes["scripts/safe_pytest.py"] == "7ae07b2f53bb6a2e5c73723cc38ae8eb75a1afca2ca5e1c1c99c0c625caadae0"
expected = {item["path"].removeprefix("src/"): item["raw_git_sha256"]
            for item in own["package_manifest"]}
assert expected == custody["package"] and len(expected) == 94
assert custody["candidate"] == results["candidate"] == own["source_commit"]
assert custody["parent"] == own["base_commit"]
assert custody["wheel_sha256"] == results["wheel_sha256"] == "fc61d1c351d0aa973c048e4f4b382d211d2592a31b64b04fbfc54a605b9c1517"
assert results["passed"] == 5 and results["exit"] == 0
assert results["offline_guard_blocked_events"] == []
public = []
for name in ("installed-replay.py", "installed-custody.json", "installed-results.json"):
    raw = public_read(name)
    (OUT / ("parent-" + name)).write_bytes(raw)
    public.append({"owner_path": PREFIX + name, "sha256": hashlib.sha256(raw).hexdigest()})
(OUT / "installed-evidence-review.json").write_text(json.dumps({
    "verdict": "INSTALLED_EVIDENCE_REVIEW",
    "public_evidence_commit": PUBLIC,
    "kind": "Independent static review of parent's public artifact/test evidence; no independent installed execution",
    "recipe_commit": "cb6066b9836d3af599552207ea867a5dae4a88ef",
    "recipe_path": recipe_path,
    "recipe_sha256": hashlib.sha256(recipe).hexdigest(),
    "exact_five_bindings_only": bindings,
    "public_package94_map_matches_independent_git_custody": True,
    "parent_reported_installed_tests": 5,
    "new_unique_installed_cases": 0,
    "parent_reported_post_replay_closure": results["post_replay_exact94_byte_closure"],
    "private_shipping_target_or_logs_inspected": False,
    "public_inputs": public,
}, indent=2) + "\n", encoding="utf-8")
print("Installed evidence: five exact recipe bindings; public94 map equals independent pinned Git map.")
