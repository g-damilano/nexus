"""Freeze corrected candidate1 sources before any runtime or canary execution."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
sha = lambda raw: hashlib.sha256(raw).hexdigest()
original = json.loads((root.parent / "prerun-freeze-v1.json").read_bytes())
assert sha((root / "baseline/oracle-freeze.md").read_bytes()) == original["files"]["oracle-freeze.md"]
assert sha((root / "test_oracles.py").read_bytes()) == original["files"]["test_oracles.py"]
assert (root / "evaluate.py").read_bytes() == (root / "baseline/evaluate.py").read_bytes()
names = ["prepare.py", "binding-correction.json", "sampler.py", "run-case.ps1",
         "evaluate.py", "test_oracles.py", "adapter.diff", "custody-before.json",
         "unchanged-boundaries.json", "freeze_prerun.py"]
names += [p.relative_to(root).as_posix() for folder in ("baseline", "qualified", "frozen")
          for p in (root / folder).rglob("*") if p.is_file()]
record = dict(
    authority="Parent explicit canonical app pin correction; same f182/raw2819/wheel7e84/proof3940 candidate1",
    expected_app_sha256="9b6f36272ac79b241b5f323f67c86fb45c9f670eaf70f42b4ffe8b400836040c",
    sources={n: sha((root / n).read_bytes()) for n in sorted(names)},
    source_adapter="adapter.diff: installed/served-asset path and identity labels only",
    baseline="210 critical /42 new composition /6 strict unchanged; NOT added new task IDs",
    selected_order=["unbound1", "bound1", "unbound5", "bound5", "unbound25", "bound25"],
    stop_on_first_failed_completed_task=True,
    A05_source_context="runtime diff is egress diagnostic summary, executor diff is binding/identity diagnostic verification. Fixture never starts runtime or calls egress probing; it uses unchanged SimulatedAdapter and passive request observer with synthetic executor200/503. No real egress/admission qualification or blanket backend equality inferred.",
    unchanged_boundaries="servicePresentations/controlBlocker/requestControl/healthBadge/scheduleDiagnosticsExpiry and server/service_control/runtime_adapter/diagnostics/proxy controller/executor exact c340 bytes verified",
    limits="No new full/status/archive/creation/native/Docker/live or genuine zoom until critical matrix passes; no human claim",
    new_runtime_or_tests_executed_before_freeze=False)
target = root / "prerun-freeze.json"
assert not target.exists()
target.write_text(json.dumps(record, indent=2) + "\n")
print(sha(target.read_bytes()))
