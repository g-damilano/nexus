"""First requirements freeze, before reading producer manifests/source."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
names = ("ORACLE-FREEZE.md", "evaluate.py", "freeze_requirements.py")
target = root / "requirements-freeze.json"
assert not target.exists()
target.write_text(json.dumps(dict(
    phase="REQUIREMENTS_FIRST_BEFORE_PRODUCER_SOURCE_MANIFEST_RATIONALE",
    files={n: hashlib.sha256((root / n).read_bytes()).hexdigest() for n in names},
    product_or_fixture_execution=False, candidate_inspected=False), indent=2) + "\n")
print(hashlib.sha256(target.read_bytes()).hexdigest())
