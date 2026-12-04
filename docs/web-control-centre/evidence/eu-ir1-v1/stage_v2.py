"""Expected-page canonical context fix only, preserving original first source."""
import difflib
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
old = (root / "sampler.py").read_text()
before = '            "severity": "info", "since": "2019-12-31T18:30:00.123000Z"})\n'
after = '            "severity": "info", "since": "2019-12-31T18:30:00.123000Z"},\n            services={r["service_id"] for r in fixture.control.store.snapshot()["services"]})\n'
assert old.count(before) == 1
new = old.replace(before, after)
assert not (root / "sampler-v2.py").exists()
(root / "sampler-v2.py").write_bytes(new.encode())
diff = "".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                   fromfile="first/sampler.py", tofile="v2/sampler-v2.py"))
(root / "canonical-context-only.diff").write_bytes(diff.encode())
record = dict(
    first_source_sha256=hashlib.sha256((root / "sampler.py").read_bytes()).hexdigest(),
    corrected_source_sha256=hashlib.sha256((root / "sampler-v2.py").read_bytes()).hexdigest(),
    first_output="local/Temp/opencode/nexus-diagnostics-browser-tu9gir1v",
    first_failure="EventRequestError at independent expected-page core.page, missing canonical services argument",
    first_V01_facts_PASS=5, first_served7_before_after_equal=True,
    current_membership="Exact actual fixture.control.store.snapshot services; no invented label or fake auth",
    predicates_and_original8controls_unchanged=True, candidate_unchanged=True,
    original_eight_controls_NOT_REPEATED=True, no_newcase_count_for_repeated_setup=True,
    source_freeze_before_second_execution=True)
(root / "adapter-v2-freeze.json").write_text(json.dumps(record, indent=2) + "\n")
print(hashlib.sha256((root / "adapter-v2-freeze.json").read_bytes()).hexdigest())
