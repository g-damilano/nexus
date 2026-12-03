"""Allowlisted pre-run source custody only; does not import/run test sources."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
target = root / "prerun-freeze-v1.json"
assert not target.exists()
names = ["oracle-freeze.md", "REPLAY-PLAN.md", "recover.py", "dependency.py",
         "dependency-manifest.json", "requirements-manifest.json", "custody-before.json",
         "sampler.py", "evaluate.py", "test_oracles.py", "run-case.ps1", "freeze_prerun.py"]
names += [p.relative_to(root).as_posix() for folder in ("qualified", "frozen")
          for p in (root / folder).rglob("*") if p.is_file()]
record = dict(scope="A01 prereq/oracle/source freeze BEFORE actual execution",
              application="c340b54c5ea18a89bcdcc7ca1692c30cd63e2ac4",
              files={n: hashlib.sha256((root / n).read_bytes()).hexdigest() for n in sorted(names)},
              commands=["run-case.ps1 -Mode unbound -Count 1/5/25 (serial separate calls)",
                        "run-case.ps1 -Mode bound -Count 1/5/25 (serial separate calls)",
                        "python -P test_oracles.py", "python -P recover.py after"],
              runtime_executed_by_freezer=False,
              expected_new_A01_failures_only="equal_reason_once_per_scope / unknown_once_per_card",
              no_candidate=True)
target.write_text(json.dumps(record, indent=2) + "\n")
print(hashlib.sha256(target.read_bytes()).hexdigest())
