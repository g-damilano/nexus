"""Read-only diagnosis of the first strict full-build raw-byte assertion."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNTIME = Path("G:/NexusQualification/ux-stage07-runtime")
proof = json.loads((ROOT / "frozen/docs/web-control-centre/evidence/ux-remediation/stage07/producer/candidate2-source-blob-proof.json").read_text())
sha = lambda b: hashlib.sha256(b).hexdigest()
rows = []
source_count = 0
for name, expected in proof["files"].items():
    source = (RUNTIME / "candidate2-source" / name).read_bytes()
    assert sha(source) == expected["sha256"]
    source_count += 1
    build_path = RUNTIME / "candidate2-build-source" / name
    if not build_path.is_file():
        rows.append(dict(path=name, kind="MISSING"))
    else:
        build = build_path.read_bytes()
        if source != build:
            rows.append(dict(path=name, kind="RAW_DIFFERENCE", source_sha256=sha(source),
                             build_sha256=sha(build), source_bytes=len(source), build_bytes=len(build)))
data = dict(source_file_count_verified=source_count, mismatches=rows,
            first_failure="full_custody-first.py line37 raw source==build assertion; before browser/candidate execution")
dest = ROOT / "build-mismatch.json"
assert not dest.exists()
dest.write_text(json.dumps(data, indent=2) + "\n")
print(json.dumps(data, indent=2))
