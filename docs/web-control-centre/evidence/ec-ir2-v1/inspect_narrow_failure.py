"""Sanitize actual narrow failure without raw private auth/trace values."""
import json
from pathlib import Path
import re

root = Path(__file__).resolve().parent
raw = (root / "narrow2-private.log").read_bytes()
log = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
assert "AttributeError" in log and "NoneType" in log
assert "WinError 32" not in log
assert "Offline guard blocked events: []" in log
assert "." * 11 + "F" in log, "exact9 original plus2 new controls must actually pass before adapter failure"
assert (root / "narrow2.exit.txt").read_text().strip() == "1"
record = dict(
    phase="NARROW_RUN2_FIRST_E06_ADAPTER_ATTEMPT",
    classification="reviewer protocol response-capture error, NOT product semantic/cleanup failure",
    original9_controls_completed_PASS=True, two_E06_negative_controls_completed_PASS=True,
    original_protocol_login_asserts200_but_returns_None=True,
    exception="AttributeError: NoneType has no status attribute",
    actual_partial_proof="A read/export200 before renewal and after renewal before B",
    launcher_exit=1, guard_blocked_events=0, new_cleanup_failure=False,
    source_frozen_before_execution=True, no_predicate_change_allowed=True,
    raw_log_and_auth_values_private=True)
path = root / "narrow2-first-failure.json"
assert not path.exists()
path.write_text(json.dumps(record, indent=2) + "\n")
print(json.dumps(record, indent=2))
