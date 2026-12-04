"""Read-only Git/public-evidence consistency review, never a Nexus replay."""
import ast
import copy
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import zipfile

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
BASE = "b004acba5fb64a0d5e35b3d6ad78ce8af4bdc2c3"
FINAL = "aa25d74b56037834e982964bc029425a0d58676a"
PREFIX = "docs/web-control-centre/evidence/windows-update-rollback-v1/"
HELP = "docs/web-control-centre/evidence/state-restart-windows-v1/"
GIT = ["git", "-c", "safe.directory=" + ROOT.as_posix(),
       "-c", "core.commitGraph=false", "-C", str(ROOT)]


def git(*args):
    return subprocess.check_output(GIT + list(args))


def blob(commit, path):
    return git("cat-file", "blob", commit + ":" + path)


def tree(commit, path):
    rows = git("ls-tree", "-r", commit, "--", path).decode().splitlines()
    return {row.split("\t", 1)[1]: row.split()[2] for row in rows}


def dump(value):
    return ast.dump(value, include_attributes=False)


def main():
    assert sys.dont_write_bytecode
    assert git("rev-parse", FINAL).decode().strip() == FINAL
    changed = git("diff", "--name-only", BASE, FINAL).decode().splitlines()
    assert changed and all(p.startswith(PREFIX) or p in (
        "docs/web-control-centre/windows-update-rollback-contract-v1.md",
        "docs/web-control-centre/windows-update-rollback-receipt-v1.md") for p in changed)
    populations = {}
    for scope in ("src/nexus", "nexus", "tests", "scripts"):
        a, b = tree(BASE, scope), tree(FINAL, scope)
        assert a == b
        populations[scope] = {"files": len(a), "git_blob_map_equal": True}
    package = tree(FINAL, "src/nexus")
    mirror = tree(FINAL, "nexus")
    assert len(package) == 94
    assert {p.removeprefix("src/"): h for p, h in package.items()} == mirror
    history = [
        "8c3ae9179eeb82b90dc6f1172d4c662350dc0e85",
        "7ac0f12401ed7d418aff3d75b9ee7acc26062d23",
        "19a5f29022c80d84a52f009b462c9cfcd01de48d",
    ]
    preserved = {}
    final_evidence = tree(FINAL, PREFIX)
    for commit in history:
        old = tree(commit, PREFIX)
        assert all(final_evidence[p] == h for p, h in old.items())
        preserved[commit] = {"evidence_files_preserved": len(old)}
    inputs = {}
    raw = {}
    for p in final_evidence:
        raw[p] = blob(FINAL, p)
    for name in ("restart-replay.py", "restart-replay-v2.py"):
        p = HELP + name
        raw[p] = blob(BASE, p)
    for name in ("windows-update-rollback-contract-v1.md", "windows-update-rollback-receipt-v1.md"):
        p = "docs/web-control-centre/" + name
        raw[p] = blob(FINAL, p)
    pins = {
        PREFIX + "replay.py": "649f1ea5e01530ec3012c98adfa68accf0628f5c83bc1c7d128af55adbe04df6",
        PREFIX + "replay-v2.py": "51e3dec049e27871ae35bac8b7966969dfe60db19833f51256a945c5d67e363b",
        PREFIX + "replay-v3.py": "22aa98c2b56a7cb50d9dcee9c27b61f9b70d36c0ca52a8821a6043d60622066f",
        PREFIX + "replay-v4.py": "8959448d90a9dc510c74e54a13f9e8c65f4a84292011d78ebdbfb4facefea89f",
        HELP + "restart-replay.py": "f39648926296d6db77cd9c7b40bd8406ddf32fd60da0feb97b9b1cb048aa13dd",
        HELP + "restart-replay-v2.py": "49ed3922073f0800885079b880e18d66bd18f8fb078c49b2c4ee73d6e84f33d6",
    }
    for p, expected in pins.items():
        assert sha256(raw[p]).hexdigest() == expected
    # Reconstruct ONLY literal/AST transformations in memory. No main, guards,
    # old pure controls, artifact imports, native ACL reader or journey executes.
    def function(source, name, namespace):
        node = next(n for n in ast.parse(source).body
                    if isinstance(n, ast.FunctionDef) and n.name == name)
        exec(compile(ast.Module(body=[node], type_ignores=[]), "<static review>", "exec"), namespace)
        return namespace[name]
    common = {"ast": ast, "copy": copy, "sha256": sha256}
    accepted = function(raw[HELP + "restart-replay-v2.py"], "adapted_source",
                        dict(common, V1=SimpleNamespace(read_bytes=lambda: raw[HELP + "restart-replay.py"]),
                             V1_SHA=pins[HELP + "restart-replay.py"]))()
    journey, proof = function(raw[PREFIX + "replay.py"], "adapted_source",
                             dict(common, ROOT=ROOT, load_v2=lambda: SimpleNamespace(
                                 adapted_source=lambda: accepted)))()
    assert proof["literal_count"] == 15 and proof["all_other_ast_equal"]
    assert proof["adapted_sha256"] == "0761de894a2279506beda3ac5b51b685e894a507bc6b9419cca2e6d906831751"
    original = raw[PREFIX + "replay.py"].decode()
    helper = 'HELPERS = ROOT / "docs/web-control-centre/evidence/state-restart-windows-v1"'
    replacement = "HELPERS = Path('G:/NexusQualification/windows-update-rollback-inputs-v2')"
    version = 'assert b"\\nVersion: 0.1.0\\n" in metadata'
    assert original.count(helper) == original.count(version) == 1
    v2 = original.replace(helper, replacement)
    v3 = v2.replace(version, "assert metadata_version_exact(metadata)")
    assert sha256(v2.encode()).hexdigest() == "025d488b2f7e8a4989c455ca5a26e95b3b9af92ff3d6f6722d5e5f4dfe27aa20"
    assert sha256(v3.encode()).hexdigest() == "890c38a0c51e2cda4a59749380476b18c929025adcc4c6671ac14c9b0a473f21"
    before, restored = ast.parse(original), ast.parse(v3)
    i = next(i for i, n in enumerate(before.body) if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == "HELPERS" for t in n.targets))
    restored.body[i] = copy.deepcopy(before.body[i])
    old = next(n for n in before.body if isinstance(n, ast.FunctionDef) and n.name == "verify_artifact")
    new = next(n for n in restored.body if isinstance(n, ast.FunctionDef) and n.name == "verify_artifact")
    j = next(i for i, n in enumerate(new.body) if isinstance(n, ast.Assert)
             and isinstance(n.test, ast.Call) and isinstance(n.test.func, ast.Name)
             and n.test.func.id == "metadata_version_exact")
    new.body[j] = copy.deepcopy(old.body[j])
    assert dump(before) == dump(restored)
    wrapper4 = ast.parse(raw[PREFIX + "replay-v4.py"])
    initialize = next(ast.literal_eval(n.value) for n in wrapper4.body if isinstance(n, ast.Assign)
                      and any(isinstance(t, ast.Name) and t.id == "INITIALIZE" for t in n.targets))
    load4 = next(n for n in wrapper4.body if isinstance(n, ast.FunctionDef) and n.name == "load")
    changes = next(n.value for n in load4.body if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "changes" for t in n.targets))
    changes = eval(compile(ast.Expression(changes), "<literal changes>", "eval"), {"INITIALIZE": initialize})
    adapted4 = raw[PREFIX + "replay-v3.py"].decode()
    for a, b in changes:
        assert adapted4.count(a) == 1
        adapted4 = adapted4.replace(a, b)
    # Execute only v4's in-memory AST proof, stopping before namespace execution.
    proof_prefix = load4.body[:next(i for i, n in enumerate(load4.body)
                                  if isinstance(n, ast.Assign) and any(
                                      isinstance(t, ast.Name) and t.id == "namespace" for t in n.targets))]
    proof_prefix = proof_prefix[4:]  # omit filesystem read/hash; exact raw pins already verified
    # First retained statement is changes; source=original follows it.
    assert isinstance(proof_prefix[0], ast.Assign)
    ns = dict(common, original=raw[PREFIX + "replay-v3.py"].decode(), INITIALIZE=initialize)
    exec(compile(ast.Module(body=proof_prefix, type_ignores=[]), "<v4 static proof>", "exec"), ns)
    assert sha256(adapted4.encode()).hexdigest() == "d9d0651a6ac19a5de7a54a612f22eecac136608f1706dc83c08b763aa4696e18"
    results = json.loads(raw[PREFIX + "results-v4.json"])
    preflight = json.loads(raw[PREFIX + "preflight-v3.json"])
    assert results["status"] == "PASS_SCOPED" and results["phase"] == "complete"
    assert results["DEP-U-W"] == results["DEP-R-W"] == "PASS_SCOPED"
    assert results["artifacts"] == preflight["artifacts"]
    a, b = (results["artifacts"][r] for r in ("A", "B"))
    assert a["package_version"] == b["package_version"] == "0.1.0"
    assert len(a["package"]) == len(b["package"]) == 94
    assert set(a["package"]) == set(b["package"])
    assert [p for p in a["package"] if a["package"][p] != b["package"][p]] == ["nexus/management/server.py"]
    for item in (a, b):
        assert sha256(json.dumps(item["package"], sort_keys=True, separators=(",", ":")).encode()).hexdigest() == item["target_map_sha256"]
        # Git source ownership independently binds every reported package hash;
        # no private installed artifact or wheel is reopened.
        for p, expected in item["package"].items():
            assert sha256(blob(item["source"], "src/" + p)).hexdigest() == expected
    assert Counter(row["stage"] for row in results["http"]) == {"A": 14, "B": 7, "C": 7}
    for role in ("A", "B", "C"):
        item = results[role]
        assert item["exit_code"] == 0 and item["client_closed"]
        assert item["server"]["status"] == "PASS_SCOPED"
        assert all(item["server"]["cleanup"].values()) and len(item["server"]["cleanup"]) == 4
        assert item["server"]["lock_context_exited"]
        assert item["server"]["guard"] == {"spawns": 0, "binds": 1, "connects": 0, "blocked": []}
    assert results["parent_guard"] == {"spawns": 3, "binds": 0, "connects": 0, "blocked": []}
    assert results["backup"] == results["backup_after_forward"] == results["backup_after_rollback"]
    assert results["backup"]["files"] == 6 and not results["backup"]["restore_performed"]
    for commit, result_name in zip(history, ("results.json", "results-v2.json", "results-v3.json")):
        assert blob(commit, PREFIX + result_name) == raw[PREFIX + result_name]
    for p, data in raw.items():
        inputs[p] = {"commit": BASE if p.startswith(HELP) else FINAL,
                     "bytes": len(data), "sha256": sha256(data).hexdigest()}
    # Output only inside this review's dedicated documentation directory.
    facts = {
        "verdict": "ACCEPT_SCOPED", "review_kind": "independent_driver_public_evidence_review",
        "base": BASE, "candidate": FINAL, "new_product_replay": False,
        "new_server_children": 0, "new_HTTP": 0, "old_controls_rerun": 0,
        "production_tests_scripts": populations, "mirror94_equal": True,
        "changed_paths": changed, "historical_evidence_preserved": preserved,
        "static_literal_AST_proof": proof, "v2_v3_exact_node_proof": True,
        "v4_exact_node_proof": True, "reported_pair_maps_match_exact_source94_each": True,
        "reported_HTTP_populations": {"A": 14, "B": 7, "C": 7},
        "private_targets_wheels_state_logs_reopened": False,
        "cost_active_wait_tokens_provider_compute": "UNKNOWN", "inputs": inputs,
    }
    (OUT / "custody.json").write_bytes((json.dumps(facts, indent=2) + "\n").encode())
    archive = OUT / "windows-update-rollback-independent-v1.zip"
    members = dict(raw)
    for name in ("REVIEW.md", "verify_review.py", "custody.json"):
        members["review/" + name] = (OUT / name).read_bytes()
    manifest = {p: {"bytes": len(data), "sha256": sha256(data).hexdigest()}
                for p, data in sorted(members.items())}
    (OUT / "manifest.json").write_bytes((json.dumps(manifest, indent=2) + "\n").encode())
    members["review/manifest.json"] = (OUT / "manifest.json").read_bytes()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for p, data in sorted(members.items()):
            entry = zipfile.ZipInfo(p, date_time=(2026, 12, 5, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(entry, data)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and set(z.namelist()) == set(members)
        assert all(z.read(p) == data for p, data in members.items())
    digest = sha256(archive.read_bytes()).hexdigest()
    (OUT / "SHA256SUMS.txt").write_bytes((digest + "  " + archive.name + "\n").encode())
    print(json.dumps({"verdict": "ACCEPT_SCOPED", "archive": archive.name,
                      "sha256": digest, "archive_members": len(members),
                      "static_review_only": True, "populations": populations}, indent=2))


if __name__ == "__main__":
    main()
