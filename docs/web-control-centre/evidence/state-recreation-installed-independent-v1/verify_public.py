"""Read immutable public Git/code metadata only; never import/execute Nexus/drivers."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import tomllib

ROOT = Path("G:/NexusQualification/integrate-ux-docker-v1")
OUT = Path(__file__).absolute().parent
FREEZE = "238b19f6ca18decaecdc31c693466d91e7a482f5"
CANDIDATE = "518760cbba42de9afb60b826919973ebc48231a1"
PARENT = "4941594c84140067866c8fe916bf0f3b3d96ae16"
GIT = ["git", "-c", f"safe.directory={ROOT}", "-c", "core.commitGraph=false", "-C", str(ROOT)]
def git(*args):
    return subprocess.check_output(GIT + list(args))
def read(commit, path):
    return git("show", commit + ":" + path)
def digest(raw):
    return hashlib.sha256(raw).hexdigest()
def paths(commit):
    return git("ls-tree", "-r", "--name-only", commit, "--", "src/nexus/").decode().splitlines()
def tree(raw):
    return ast.dump(ast.parse(raw), include_attributes=False)
prefix = "docs/web-control-centre/evidence/state-recreation-v1/"
v2 = read(FREEZE, prefix + "installed-replay-v2.py")
assert digest(v2) == "9beaf515e073786b7d09489a2be0b9ded3695474d79eb292799faad29340f108"
v1 = read("788c4d6857ab9aafdfdaf52027bc908719a52fd3", prefix + "installed-replay.py")
assert digest(v1) == "26deb31a276d28232e8d98be18bab9f3e99ecc391c49f3a57514394265907bc3"
recipe_path = "docs/web-control-centre/evidence/runtime-log-api-v1/installed-replay.py"
recipe = read("cb6066b9836d3af599552207ea867a5dae4a88ef", recipe_path)
assert digest(recipe) == "ebfcf106883b2de4b58cab7c0d6a30e188d59d96da26787618b87d35c9bf65fc"
# Whitelisted static string evaluation only; no exec/eval of driver code.
def literal(node, names=None):
    if isinstance(node, ast.Name):
        return names[node.id]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return literal(node.left, names) + literal(node.right, names)
    return ast.literal_eval(node)
def replace_once(text, old, new):
    assert text.count(old) == 1
    return text.replace(old, new)
bound_v1 = v1.decode()
v2tree = ast.parse(v2)
loops = [n for n in v2tree.body if isinstance(n, ast.For)]
assert len(loops) == 1
bindings = ast.literal_eval(loops[0].iter.func.value)
assert len(bindings) == 2
for old, new in bindings.items():
    bound_v1 = replace_once(bound_v1, old, new)
anchor_node = next(n for n in v2tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "anchor")
anchor = ast.literal_eval(anchor_node.value)
injection = next(n for n in v2tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "code"
                 and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute)
                 and n.value.func.attr == "replace")
bound_v1 = replace_once(bound_v1, anchor, literal(injection.value.args[1], {"anchor": anchor}))
effective = recipe.decode()
for node in ast.parse(bound_v1).body:
    if isinstance(node, ast.For):
        for old, new in ast.literal_eval(node.iter.func.value).items():
            effective = replace_once(effective, old, new)
    elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == "replace":
        effective = replace_once(effective, *(ast.literal_eval(arg) for arg in node.value.args))
ast.parse(effective)
assert f'candidate = "{CANDIDATE}"' in effective
assert f'parent = "{PARENT}"' in effective
assert 'module.SRC = target' in effective
assert 'regression, node, "-q", "-x"' in effective
assert effective.index("regression =") < effective.index("argv =")
assert "::test_original_independent_dotdot_regression" in effective
assert "::test_recreated_state_authentication_and_accounts" in effective
assert 'len(paths) == 95 and len(parent_paths) == 94' in effective
assert 'assert set(parent_paths) <= set(paths)' in effective
assert 'assert changed == ["src/nexus/management/bootstrap.py"]' in effective
assert '== set(expected)' in effective
assert 'dict(config["console_scripts"]) == entries and len(entries) == 5' in effective
assert all(option in effective for option in ("--no-index", "--no-deps", "--no-compile", "--no-cache-dir"))
custody_raw = read(FREEZE, prefix + "installed-v2-custody.json")
results_raw = read(FREEZE, prefix + "installed-v2-results.json")
custody, results = json.loads(custody_raw), json.loads(results_raw)
candidate_paths, parent_paths = paths(CANDIDATE), paths(PARENT)
expected = {p.removeprefix("src/"): digest(read(CANDIDATE, p)) for p in candidate_paths}
assert len(expected) == 95 and expected == custody["package"]
assert len(parent_paths) == 94
assert set(candidate_paths) - set(parent_paths) == {"src/nexus/management/state_recreation.py"}
assert set(parent_paths) <= set(candidate_paths)
assert [p for p in parent_paths if read(CANDIDATE, p) != read(PARENT, p)] == ["src/nexus/management/bootstrap.py"]
assert all(read(CANDIDATE, p) == read(FREEZE, p) for p in candidate_paths)
assert all(read(CANDIDATE, p) == read(CANDIDATE, p.removeprefix("src/")) for p in candidate_paths)
entries = tomllib.loads(read(CANDIDATE, "pyproject.toml").decode())["project"]["scripts"]
assert len(entries) == 5
assert entries == tomllib.loads(read(PARENT, "pyproject.toml").decode())["project"]["scripts"]
assert custody["candidate"] == results["candidate"] == CANDIDATE
assert custody["package_count"] == results["exact_post_replay_package_files"] == 95
assert custody["unchanged_parent_members"] == results["unchanged_old_files"] == 93
assert custody["entry_points_unchanged"] == results["unchanged_console_entries"] == 5
assert custody["wheel_sha256"] == results["wheel_sha256"] == "302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33"
assert results["wrapper_sha256"] == digest(v2)
assert results["exit"] == 0 and results["passed"] == 2 and results["offline_guard_blocked_events"] == []
assert custody["argv"][1].endswith("::test_original_independent_dotdot_regression")
assert custody["argv"][2].endswith("::test_recreated_state_authentication_and_accounts")
assert "-x" in custody["argv"]
for path in ("tests/test_state_recreation.py", "scripts/safe_pytest.py"):
    assert tree(read(CANDIDATE, path)) == tree(read(FREEZE, path))
test = read(CANDIDATE, "tests/test_state_recreation.py")
assert b'witness.ROOT = tmp_path' in test
assert b'witness.test_dotdot_alias_into_source_must_refuse_before_mutation()' in test
witness_path = "docs/web-control-centre/evidence/state-recreation-independent-hold-v1/test_independent.py"
assert digest(read(FREEZE, witness_path)) == "4f25848d607b3a7a2e01c5ea40e77710ea0163a05c8ba0d0ae061e60c29d09ab"
for name in ("installed-replay.py", "installed-custody.json", "installed-initial-results.json"):
    assert read(FREEZE, prefix + name) == read("788c4d6857ab9aafdfdaf52027bc908719a52fd3", prefix + name)
facts = {
    "verdict": "ACCEPT_SCOPED_INSTALLED_EVIDENCE",
    "freeze": FREEZE, "source_candidate": CANDIDATE,
    "static_driver_chain_bindings_verified": True,
    "public_package_map_equals_immutable_git95": True,
    "public_parent94_delta_exact": True, "all95_git_mirrors_equal": True,
    "source_package_unchanged_at_evidence_freeze": True,
    "console_entries_equal_parent5": True,
    "test_and_launcher_ast_equal_candidate": True,
    "original_witness_hash_and_first_node_verified": True,
    "old_installed_public_history_unchanged": True,
    "producer_reported": {"passed": 2, "exit": 0, "pytest_seconds": 5.65, "offline_guard_blocked_events": []},
    "independent_installed_replay": False, "private_artifact_inspected": False,
    "new_runtime_test_count": 0, "wire_http_acceptance": False,
    "post_replay_private_filemap_verification": "producer assertion only",
    "actual_cost": "UNKNOWN",
    "public_input_sha256": {
        "installed-replay-v2.py": digest(v2),
        "installed-v2-custody.json": digest(custody_raw),
        "installed-v2-results.json": digest(results_raw),
        "effective_driver_static_text": digest(effective.encode()),
    },
}
(OUT / "verification.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
print(json.dumps(facts, indent=2))
