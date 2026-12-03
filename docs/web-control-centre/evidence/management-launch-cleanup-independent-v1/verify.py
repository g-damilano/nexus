from pathlib import Path
import json
import hashlib

b = Path("G:/NexusQualification/launch-cleanup-independent-v1")
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def text(p):
    raw = p.read_bytes()
    return raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")


read = lambda p: json.loads(text(p))
m = read(b / "source-manifest.json")
for n, v in m["files"].items():
    assert sha(b / "frozen" / Path(n).name) == v["sha256"]
assert sha(b / "frozen/cleanup-proof-canary.ps1") == m["original_canary_sha256"]
old = (b / "frozen/original54.ps1").read_bytes()
new = (b / "frozen/management_launch_candidate_offline.ps1").read_bytes()
start = b"Run-Case 'consent_required_zero_docker_calls'"
assert old[old.index(start):old.index(b"$summary=")] == new[
    new.index(start):new.index(b"# Original54 Run-Case")
]
n = read(b / "native70.log")
r = read(b / "repair-oracles.log")
assert n["cases"] == len(n["results"]) == 70
assert all(x["outcome"] == "PASS" for x in n["results"])
assert r["cases"] == len(r["results"]) == 5
assert all(x["result"] == "PASS" for x in r["results"])
for name, expected in [
    ("native70.exit.txt", "0"),
    ("repair-oracles.exit.txt", "0"),
    ("original-canary.exit.txt", "1"),
]:
    assert text(b / name).strip() == expected
log = text(b / "original-canary-on-repair.log")
assert "counterexample_not_reproduced" in log
assert '"false_nonrunning_custody_reproduced":  false' in log
files = [
    "source-manifest.json", "run-original-canary.ps1", "repair-oracles.ps1",
    "original-canary-on-repair.log", "original-canary.exit.txt",
    "repair-oracles.log", "repair-oracles.exit.txt", "native70.log",
    "native70.exit.txt", "verify.py",
]
result = {
    "original54_assertion_body_bytes_preserved": True,
    "native70_pass": 70,
    "separate_repair_oracles_pass": 5,
    "original_reproduction_exit": 1,
    "reproduction_exit_meaning": "EXPECTED_NOT_REPRODUCED; not same-test PASS",
    "files": {
        p: {"sha256": sha(b / p), "bytes": (b / p).stat().st_size}
        for p in files
    },
}
(b / "execution-manifest.json").write_text(
    json.dumps(result, indent=2) + "\n", encoding="utf-8"
)
print(json.dumps(result, indent=2))
