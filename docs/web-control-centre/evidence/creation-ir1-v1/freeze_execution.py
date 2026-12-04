"""Input/source freeze before pure prerequisite and conditional GUI execution."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
sha = lambda raw: hashlib.sha256(raw).hexdigest()
req = json.loads((root / "requirements-freeze.json").read_bytes())
for n, digest in req["files"].items():
    assert sha((root / n).read_bytes()) == digest
files = ["ORACLE-FREEZE.md", "requirements-freeze.json", "evaluate.py",
         "test_evaluate.py", "recover.py", "recover-first.py",
         "recovery-first-failure.json", "approved-test.diff", "custody-before.json",
         "freeze_execution.py"]
files += [p.relative_to(root).as_posix() for folder in ("input", "replay", "frozen")
          for p in (root / folder).rglob("*") if p.is_file()]
record = dict(
    state="FROZEN_BEFORE_PURE_AND_GUI",
    files={n: sha((root / n).read_bytes()) for n in sorted(files)},
    pure_command="powershell.exe -NoProfile -NonInteractive -STA -ExecutionPolicy Bypass -File input/tests/creation_report_boundary_diagnostic.ps1 -OriginalOracle input/tests/creation_candidate_gui_broader.ps1 -Root <own fresh pure-v1>",
    GUI_conditional_command="powershell.exe -NoProfile -NonInteractive -STA -ExecutionPolicy Bypass -File replay/tests/creation_emergency_replay.ps1 -Bundle <own replay/package/Create Nexus> -Oracle <own exact repaired legacy alias> -OracleSha256 e83f899d92fd1290c5ab9474129ea71ea53f92dc58e2135ded2850a3a2722b0c -Root <own fresh gui-v1>",
    pure_required_before_GUI=True, cohorts=1, unchanged_observer_bound_ms=30000,
    unchanged_responsiveness_bound_ms=500,
    no_retry_kill_state_injection_or_gate_bypass=True,
    terminal_release_evidence="Original strict native CustodyCount0 guard after real pending/dispose + exact unchanged native Terminal/Release requiring exited process and both EOF. Source-qualified inference, not a newly instrumented native114 replay.",
    private_data="No actual outputs/provider values/fingerprints copied or published; raw native outputs stay private")
path = root / "execution-freeze.json"
assert not path.exists()
path.write_text(json.dumps(record, indent=2) + "\n")
print(sha(path.read_bytes()))
