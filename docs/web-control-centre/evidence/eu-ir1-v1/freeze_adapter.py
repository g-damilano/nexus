"""Freeze candidate-specific source binding BEFORE any evaluator/browser run."""
import ast
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
sha = lambda raw: hashlib.sha256(raw).hexdigest()
for n in ("oracles.py", "test_oracles.py", "ORACLE-FREEZE.md"):
    assert (ROOT / n).read_bytes() == (ROOT.parent / n).read_bytes()
ast.parse((ROOT / "sampler.py").read_text())
old = Path("G:/NexusQualification/ux-a01-independent-v1/candidate1-canonical/frozen/app.js").read_bytes()
new = (ROOT / "frozen/app.js").read_bytes()
def function(raw, name):
    lines = raw.splitlines(keepends=True)
    start = next(i for i, line in enumerate(lines)
                 if re.match(rb"^(?:async )?function " + name.encode() + rb"\(", line))
    end = next((i for i in range(start + 1, len(lines))
                if re.match(rb"^(?:async )?function \w+\(", lines[i])), len(lines))
    return b"".join(lines[start:end])
names = ("renderServices", "servicePresentations", "controlBlocker", "requestControl",
         "reviewControl", "openEditor", "closeEditor", "backToControl", "resumeEditor",
         "beginComparison", "renderEndpoints", "refresh", "renderStatus", "healthBadge",
         "scheduleDiagnosticsExpiry", "renderHistoryTask")
pins = {}
for n in names:
    a, b = function(old, n), function(new, n)
    assert a == b, "qualified A01 source boundary differs:" + n
    pins[n] = sha(b)
p = ROOT / "protected16-source-pins.json"
assert not p.exists()
p.write_text(json.dumps(pins, indent=2) + "\n")
files = ["prepare.py", "prepare-first.py", "preparation-first-failure.json",
         "oracles.py", "test_oracles.py", "ORACLE-FREEZE.md", "custody-before.json",
         "sampler.py", "BINDING.md", "protected16-source-pins.json", "freeze_adapter.py"]
files += [p.relative_to(ROOT).as_posix() for folder in ("qualified", "frozen")
          for p in (ROOT / folder).rglob("*") if p.is_file()]
record = dict(
    original_source_freeze_sha256="d5776325cd9e8eaec80cfb79034e224cefc288864083591ca11ef52b3a128815",
    new_adapter_only="sampler.py + BINDING.md; original oracle/evaluator bytes unchanged",
    files={n: sha((ROOT / n).read_bytes()) for n in sorted(files)},
    no_execution_before_freeze=True,
    evaluator_command="existing Python -P original candidate4-source/scripts/safe_pytest.py <own>/test_oracles.py -p scripts.egress_diagnostic_test_cleanup -x -q -o cache_dir=<own>/output/pytest-cache",
    browser_command="existing Python -P <own>/sampler.py --installed <immutable candidate4-installed> --browser <original owned Chrome>",
    all_env_profile_downloads_temp_cache_on_own_G=True, PYTHONDONTWRITEBYTECODE=1,
    no_fake_generation_auth_projection_or_document_hidden=True,
    stop_first_critical_failure=True, remaining_families_not_promoted=True)
p = ROOT / "adapter-freeze.json"
assert not p.exists()
p.write_text(json.dumps(record, indent=2) + "\n")
print(sha(p.read_bytes()))
