"""Read-only input/evidence identity checks; write only this evidence directory."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
manifest = json.loads((OUT / "manifest.json").read_text())
result = {"candidate": manifest["candidate"], "head": subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip(), "inputs_unchanged": True}
for path, row in manifest["before"].items():
    result["inputs_unchanged"] &= hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == row["raw_sha256"]
producer_dir = OUT.parent / "advanced-pool-settings-20261211"
producer = json.loads((producer_dir / "manifest.json").read_text())
result["producer_logs"] = []
for run in producer["runs"]:
    data = (producer_dir / run["log"]).read_bytes()
    result["producer_logs"].append({
        "path": run["log"], "declared_sha256": run["log_sha256"],
        "raw_sha256": hashlib.sha256(data).hexdigest(),
        "lf_sha256": hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest(),
    })
result["oracle_populations"] = {}
for stem in ("cohort", "independent", "numeric-valid"):
    text = (OUT / f"{stem}-stdout.txt").read_text()
    atoms = []
    for line in text.splitlines():
        match = re.match(r"(.+::.+) (PASSED|FAILED) \[", line)
        if match:
            atoms.append({"node": match[1], "outcome": match[2]})
    result["oracle_populations"][stem] = atoms
result["unchanged_since_base"] = {}
for path in ("src/nexus/runtime_config.py", "src/nexus/config.py",
             "tests/test_management_configuration.py", "tests/test_management_configuration_review.py"):
    result["unchanged_since_base"][path] = subprocess.check_output(
        ["git", "rev-parse", f"c8b3a5494d83ea55d5ad001337d8d44eee5be29e:{path}"], cwd=ROOT) == subprocess.check_output(
        ["git", "rev-parse", f"{manifest['candidate']}:{path}"], cwd=ROOT)
result["evidence_sha256"] = {
    path.name: hashlib.sha256(path.read_bytes()).hexdigest()
    for path in OUT.iterdir() if path.is_file() and path.name != "final-audit.json"
}
(OUT / "final-audit.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps({key: value for key, value in result.items() if key not in ("oracle_populations", "evidence_sha256")}, indent=2))
