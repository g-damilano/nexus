"""Pre-run collector clarification; preserves original hashes and first runs."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
sha = lambda b: hashlib.sha256(b).hexdigest()
original = json.loads((root / "prerun-freeze-v1.json").read_text())
assert sha((root / "sampler-first.py").read_bytes()) == original["files"]["sampler.py"]
record = dict(
    reason="Full observed saved-configuration/probe cleanup reasons have global scope, not service scope. Tighten exact HTTP plan fields/permission/ack proof. Original oracle unchanged.",
    prior_prerun_freeze_sha256=sha((root / "prerun-freeze-v1.json").read_bytes()),
    first_executing_source_sha256=sha((root / "sampler-first.py").read_bytes()),
    amended_sampler_sha256=sha((root / "sampler.py").read_bytes()),
    oracle_unchanged=sha((root / "oracle-freeze.md").read_bytes()) == original["files"]["oracle-freeze.md"],
    first_attempts_preserved=["unbound-1-first", "bound-1-first"],
    amendment_before_remaining_actual_runs=True,
    new_oracle_or_production_behavior=False,
    recipe="Select first unbound1 (unaffected); bound1 scope-tightened and first unbound/bound5/25 use amended source. Preserve all original observations and report counterexample/cohort maps.")
assert record["oracle_unchanged"]
target = root / "prerun-amendment-v2.json"
assert not target.exists()
target.write_text(json.dumps(record, indent=2) + "\n")
print(sha(target.read_bytes()))
