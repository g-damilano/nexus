"""Append-only canonical pin correction staging; no runtime/test execution."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
old = root / "candidate1"
dest = root / "candidate1-canonical"
assert not dest.exists()
source = (old / "prepare.py").read_text()
wrong = "0710ba6ea91eda4e219d7e7e6f18a045b4500b7d28c11e3b691121e75d0beb5c"
correct = "9b6f36272ac79b241b5f323f67c86fb45c9f670eaf70f42b4ffe8b400836040c"
assert source.count(wrong) == 1
dest.mkdir()
(dest / "temp").mkdir()
(dest / "prepare.py").write_bytes(source.replace(wrong, correct).encode())
record = dict(
    authority="Explicit parent annotation correction: same immutable f182/raw2819/wheel7e84/sourceproof3940; expected app pin corrected to existing canonical manifest",
    prior_hold_review_sha256=hashlib.sha256((old / "review.json").read_bytes()).hexdigest(),
    prior_hold_packet_preserved=True, prior_product_or_test_execution=0,
    previous_prepare_sha256=hashlib.sha256((old / "prepare.py").read_bytes()).hexdigest(),
    corrected_prepare_sha256=hashlib.sha256((dest / "prepare.py").read_bytes()).hexdigest(),
    change_only=dict(expected_app_pin_before=wrong, expected_app_pin_after=correct),
    no_candidate_rebuild_normalization_or_oracle_change=True)
(dest / "binding-correction.json").write_text(json.dumps(record, indent=2) + "\n")
print(str(dest))
