"""Pre-execution source/semantic adapter freeze; no product imports or tests."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sha = lambda b: hashlib.sha256(b).hexdigest()
for name in ("oracles.py", "test_oracles.py"):
    assert (ROOT / name).read_bytes() == (ROOT.parent / name).read_bytes()
assert (ROOT / "protocol_requests.py").read_bytes() == (ROOT.parent / "frozen/tests/test_management_service_control_http.py").read_bytes()
ast.parse((ROOT / "test_core.py").read_text())
names = ["oracles.py", "test_oracles.py", "protocol_requests.py", "test_core.py",
         "prepare.py", "prepare-first.py", "preparation-first-failure.json",
         "test_core-before-syntax-fix.py", "adapter-syntax-first-failure.json",
         "ADAPTER-BINDING.md", "custody-before.json", "freeze_adapter.py"]
names += [p.relative_to(ROOT).as_posix() for p in (ROOT / "frozen").rglob("*") if p.is_file()]
record = dict(
    phase="ORIGINAL_REQUIREMENTS_FROZEN_BEFORE_CANDIDATE; ADAPTER_FROZEN_BEFORE_EXECUTION",
    original_source_freeze_sha256="5b294b612460df3245c3767ec2ab13ac574837ab910b445d72f1fbd802bc3fa1",
    original_oracles_sha256=sha((ROOT / "oracles.py").read_bytes()),
    original_nine_controls_sha256=sha((ROOT / "test_oracles.py").read_bytes()),
    files={n: sha((ROOT / n).read_bytes()) for n in sorted(names)},
    case_population="18 semantic cases /72 original required booleans /9 exact original controls",
    adapter_diff="ADAPTER-BINDING.md plus new test_core.py; original oracle/evaluator/protocol bytes unchanged",
    command="existing Python -P immutable candidate2-source/scripts/safe_pytest.py <own>/test_oracles.py <own>/test_core.py -x -q -o cache_dir=<own>/output/pytest-cache",
    output_outside_immutable_source=True, PYTHONDONTWRITEBYTECODE=1,
    source_native_only=True, no_candidate_test_executed_before_freeze=True)
path = ROOT / "adapter-freeze.json"
assert not path.exists()
path.write_text(json.dumps(record, indent=2) + "\n")
print(sha(path.read_bytes()))
