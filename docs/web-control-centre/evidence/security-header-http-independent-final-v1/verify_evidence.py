"""Readonly immutable public-evidence checks; no live-driver import or execution."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

OWNER = Path("G:/NexusQualification/integrate-ux-docker-v1")
OUT = Path(__file__).resolve().parent
COMMIT = "708848d85f8be06fabf515f8de4a986c8034230a"
ACCEPTED = "1a2a7715ff372e7d4be9479014c4fe3fb9d2df48"
BASE = "b801fcfcab667c9bb95381f49cd96d33a4565945"
PREFIX = "docs/web-control-centre/evidence/security-header-http-v1/"
pins = []


def git(*args):
    return subprocess.check_output([
        "git", "-c", "safe.directory=" + OWNER.as_posix(),
        "-c", "core.commitGraph=false", *args,
    ], cwd=OWNER, stderr=subprocess.PIPE)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(commit, path):
    raw = git("show", commit + ":" + path)
    pins.append({"commit": commit, "path": path, "sha256": sha(raw)})
    return raw


recipe = read(COMMIT, PREFIX + "replay.py")
assert sha(recipe) == "0a5a69c3b1d1a593303b22da69808547a49b7692e7f0073e16273b1c757becfd"
assert recipe == read(ACCEPTED, PREFIX + "replay.py")
compile(ast.parse(recipe), "<static-only-no-import>", "exec")
changed = git("diff", "--name-only", BASE, COMMIT).decode().splitlines()
assert changed and all(path.startswith("docs/") for path in changed)
assert not git("diff", BASE, COMMIT, "--", "src/nexus", "nexus", "tests", "scripts", "pyproject.toml")
raw = read(COMMIT, PREFIX + "live-results.json")
facts = json.loads(raw)
assert facts["status"] == "PASS_SCOPED" and facts["phase"] == "complete"
names = ["Host", "Origin", "Sec-Fetch-Site", "X-Nexus-Session", "X-Nexus-CSRF"]
expected = [("health", 200), ("unauthenticated", 401)]
expected += [("duplicate_login_" + name, 400) for name in names]
expected += [("login", 200), *(("profile_upload", 201) for _ in range(3)),
             ("accounts_revision", 200), ("accounts_save", 200), ("service_create", 200)]
expected += [("before_" + name, 200) for name in ("configuration", "accounts", "inventory")]
for name in names:
    expected += [("duplicate_logout_" + name, 400), ("session_after_" + name, 200)]
expected += [("after_" + name, 200) for name in ("configuration", "accounts", "inventory")]
expected += [("logout", 200), ("old_session", 401)]
assert len(expected) == 32
assert [(row["name"], row["status"]) for row in facts["http"]] == expected
negatives = [row for row in facts["http"] if row["name"].startswith("duplicate_")]
assert len(negatives) == 10
for row in facts["http"]:
    duplicate = row in negatives
    assert set(row) == ({"name", "status", "two_header_fields_verified", "sender", "rejection_layer"}
                        if duplicate else {"name", "status"})
    if duplicate:
        assert row["two_header_fields_verified"] is True and row["sender"] == "raw_http"
        assert row["rejection_layer"] == ("http_parser" if row["name"].endswith("_Host") else "middleware")
atoms = facts["raw_response_atoms"]
assert len(atoms) == 10
for atom, row in zip(atoms, negatives):
    host = row["name"].endswith("_Host")
    assert atom == {"phase": row["name"], "version": "HTTP/1.0" if host else "HTTP/1.1",
                    "status": 400, "header_bytes": 162 if host else 471}
cleanup = {"client_closed", "sites_empty", "server_none",
           "listener_closed_by_runner", "listener_closed_finally"}
assert set(facts["cleanup"]) == cleanup and all(value is True for value in facts["cleanup"].values())
assert facts["guard"] == {"blocked": [], "owned_binds": 1, "exact_port_connect_events": 0}
assert facts["target"] == {
    "source": "874a65cf4d95d517832e08b14ebee98293654dec",
    "wheel_sha256": "fc61d1c351d0aa973c048e4f4b382d211d2592a31b64b04fbfc54a605b9c1517",
    "server_sha256": "cc671c7041be3d8554b6939d74b9de06b618233dc11efec38a631e31d33d782f",
    "exact94": True, "other93_entries5": "carried",
}
booleans = {
    "lock_acquired", "state_prepared_under_lock", "prelogin_capability_preserved",
    "critical_six_files_equal", "managed_decryption_preserved", "safe_snapshot_equal",
    "exact_mixed_membership_preserved", "session_survived_all_rejections",
    "normal_logout_revokes_session", "cleanup_under_lock", "lock_context_exited",
    "package_closure_after",
}
assert all(facts[name] is True for name in booleans)
assert set(facts) == booleans | {
    "status", "phase", "http", "guard", "cleanup", "target", "raw_response_atoms",
}
for filename, phase, count in (
    ("live-initial-results.json", "duplicate_login_Host", 2),
    ("live-v2-results.json", "duplicate_login_Origin", 3),
):
    previous = json.loads(read(COMMIT, PREFIX + filename))
    assert previous["status"] == "NOT_COMPLETED" and previous["phase"] == phase
    assert len(previous["http"]) == count
    assert all(value is True for value in previous["cleanup"].values())
accepted_prefix = "docs/web-control-centre/evidence/security-header-http-recipe-accepted-v2/"
manifest = json.loads(read(COMMIT, accepted_prefix + "manifest.json"))
assert set(manifest) == {"REVIEW.md", "static-results.json", "cleanup-results.json",
                         "verify_static.py", "package_packet.py"}
for filename, digest in manifest.items():
    assert sha(read(COMMIT, accepted_prefix + filename)) == digest
receipt = read(COMMIT, "docs/web-control-centre/security-header-http-v1.md").decode()
assert "PASS_SCOPED, exit0, phase complete" in receipt
assert "two stopped actual prefixes" in receipt
result = {
    "verdict": "ACCEPT_SCOPED_LIVE_EVIDENCE",
    "producer_commit": COMMIT,
    "accepted_recipe_unchanged": True,
    "recipe_sha256": sha(recipe),
    "public_generated_result_sha256": sha(raw),
    "actual_evidence_population": {"completed_journeys": 1, "requests": 32,
                                  "normal_requests": 22, "raw_duplicate_requests": 10,
                                  "host_parser_rejections": 2, "middleware_rejections": 8},
    "exact_order_status_atoms_and_closed_public_schema": "PASS",
    "cleanup5_guard_lock_target_and_preservation_conjunctions": "PASS",
    "prior_failed_prefixes_preserved_not_added_to32": True,
    "all_changed_paths_since_b801_are_documentation": True,
    "retained_accepted_packet_payload_manifest": "PASS",
    "exit0": "Parent-recorded receipt; consistent with unchanged driver's return rule, not independently observed shell execution",
    "reviewer_live_replay_or_private_artifact_access": False,
    "evidence_pins": pins,
}
(OUT / "results-custody.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps({key: value for key, value in result.items() if key != "evidence_pins"}, indent=2))
