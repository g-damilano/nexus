# L67 independent review — commit d1fa5461 (ND-03 installer-transaction producer)

Reviewer: L67 (VALIDATE), single-reviewer independent code review of committed blobs only.
Review pin: HEAD `d1fa5461689d734dc3064270b91b45cb0c530300`; commit under review is the pin
itself: `d1fa5461689d734dc3064270b91b45cb0c530300` (parent `14792366...` chain).
All source references are to `git show d1fa5461:<path>` blobs.

## Verdict: CLEAN (1 advisory observation, no findings requiring action)

## Evidence

### Boundary (f)
`git diff --name-only 14792366..d1fa5461` → exactly:
- `scripts/management_deployment_transaction.py` (new)
- `tests/test_management_deployment_transaction.py` (new)
- receipt `docs/web-control-centre/nd03-installer-transaction-l62-receipt-20261211.md`
- 4 evidence files under `docs/web-control-centre/evidence/nd03-installer-transaction-l62-20261211/`

No src/nexus, nexus/, register, CURRENT-STATUS or other-lane files touched. No stray writes.

### Frozen custody (d)
- `scripts/management_deployment_lifecycle.py` blob at d1fa5461 = `035a567c3bdd7f58f1bb8966cceee68bbb24ea07`
  — identical to the receipt's claimed pin and untouched by the commit (not in the diff).
- `tests/test_management_deployment_lifecycle.py` blob = `09224f00454c1436901765995310525852ceb295`
  — matches receipt §"Frozen custody".
- New module blobs match receipt claims: transaction producer = `6c8fea8b5419b219569727adc58010c29a2c619b`,
  test file = `b78e9c1de5caa19db5ffb5c6979543596adb4cff`. ✓
- Mirror parity: N/A as claimed — the commit is entirely `scripts/`-placed; no src/nexus or
  nexus/ file changed, so no mirror obligation arises. The module imports the frozen lifecycle
  (`from scripts.management_deployment_lifecycle import FLAGS, PHASES, evaluate_lifecycle,
  lifecycle_contract`, producer lines 26–30) and resolves profiles through
  `lifecycle_contract` → `deployment_profile_contract` (line 82) — consumed, not redefined.
  Test line 101 pins the frozen PHASES tuple and line 103 asserts contract-string distinctness.

### Oracle strength (a) — 71 tests claimed, 71 static test nodes counted, 71 passed at runtime replay
Each headline guarantee has a non-tautological test that fails if the guarantee is removed:

- **Effects at most once.** `test_duplicate_record_is_blocked_without_duplicate_effect`
  (test line 306): deepcopy-compare + `effects.count("discover") == 1` — fails if the
  `step not in ledger["effects"]` guard (producer line 303) or the `step_already_recorded`
  gate (line 299) were removed. `test_repeated_retries_never_duplicate_effects` (line 394):
  3 retries → count==1 and `len(steps)==1`. `test_retry_of_a_failed_step_recovers_with_at_most_one_effect`
  (line 424): CONFLICT→OK recovery appends the effect exactly once, then a further retry keeps count==1.
- **Recorded-OK replay strict (replayed: True, zero ledger change).**
  `test_retry_of_a_completed_step_replays_the_same_outcome` (line 381): a HOSTILE caller
  evaluation (`{"outcome": "CONFLICT", "code": "anything_else"}`) against an already-OK step
  replays the recorded outcome/code, `replayed is True`, `ledger == before` (deepcopy), effect
  count 1. Fails if retry re-evaluated OK steps (producer line 330 early-return removed).
  `test_retry_after_completion_replays_without_reviving` (line 436) covers completed ledgers.
- **Resume at first non-OK step, never zero.** `test_resume_returns_the_first_recorded_non_ok_step`
  (line 491): discover OK + plan UNKNOWN → `resume_step == "plan"`, completed_steps == ("discover",).
  `test_resume_never_restarts_at_zero` (line 482): 6 OK steps → resume at INSTALL_STEPS[6].
  `test_resume_of_a_planned_ledger_starts_at_discover` (line 501) and idempotent completed
  resume (line 509). Fails if resume returned step 0 unconditionally.
- **Conflicts never open.** `test_conflict_entries_never_open_a_transaction`
  (test lines 220–230; three parametrized conflict observations): result BLOCKED
  `install_entry_conflict`, `"steps" not in result`, flags False. Fails if open_transaction's
  classification gate (producer lines 240–243) were bypassed.
- **No echo.** `test_unknown_pairs_are_rejected_without_echoing_inputs` (line 90),
  `test_classification_never_echoes_observation_values` (line 186, PRIVATE_TOKEN canary),
  `test_retry_never_echoes_caller_evaluation_material` (line 456), `test_identity_is_never_reproduced_in_operation_results`
  (line 257), identity-mismatch non-echo (line 528). CODE_PATTERN (producer line 58) blocks
  secret-shaped codes; `test_invalid_evaluations_fail_closed` (line 337) includes
  `{"outcome": "OK", "code": "PRIVATE_TOKEN"}` → BLOCKED.
- **Malformed ledger fail-closed across all three operations.** `test_malformed_ledgers_fail_closed`
  (line 349): six corruptions (contract, profile, identity, state, duplicate_step,
  ok_without_effect) × record_step/retry_step/resume_transaction → BLOCKED
  `invalid_transaction_ledger`. The `ok_without_effect` corruption proves the ledger invariant
  `ok_steps ⊆ effects` (producer lines 220–222) is actually enforced.

### Flags / fail-closed (c)
- All seven lifecycle FLAGS (`launch_authorized, provisioning_authorized, state_written,
  authentication_change_authorized, migration_authorized, management_ready, routing_verified`)
  are hardcoded False in every result via `_blocked`/`_flags_false` (producer lines 61–71);
  `read_only_flags` is asserted across the contract, matrix, opening, recording, retry and
  resume test families, and `test_every_result_hardcodes_all_read_only_flags_false` (line 564)
  samples one result from every public entry point.
- Fail-closed defaults present: malformed observations/ledgers/steps/evaluations/identities all
  BLOCKED or UNKNOWN; unknown never becomes OK (aggregation and gating verified above).
- Advisory observation: the `open_transaction` LEDGER dict itself (producer lines 248–257) carries
  no flag keys — flags are asserted on results, not on the caller-owned ledger state. The receipt
  says "all seven ... FLAGS hardcoded False in every result", which is accurate; noted only so no
  future reader assumes ledgers bear flags.

### Receipt accuracy (e)
- Committed `evidence/.../test-results.txt` contains verbatim guard lines
  (`Packaged imports: <repo>/src/nexus; offline guard active` / `Offline guard blocked events: []`)
  and the claimed results: 71 passed (new), 50 passed (frozen lifecycle baseline), 93 passed
  (native-transaction + preflight adjacent), 87 passed (topology-preflight + bootstrap-journey adjacent).
- Runtime replay at the pin from detached worktree `H:\nexus-l67-wt` reproduced 71 passed, exit 0,
  guard lines verbatim (see test-captures.txt).
- Receipt §"Delta attribution" (50 before and after) is consistent with the untouched lifecycle blob.
- No overclaim or misattribution found; the receipt correctly labels everything fixture/contract-level
  and keeps the ND-06 native consumer HOLD and host-qualification non-claims.

### Credential scan
My independent scan of both new files (patterns: `password=`, `token=`, `secret`, private-key
headers, JWT-shaped `eyJ...`, `AKIA...`, `api[_-]?key`):
- producer module: 1 hit — a prose comment ("caller/secret material"), no literal.
- test file: 0 hits; fixture observations use non-secret placeholders only.
No credential literals in the commit. ✓ (matches receipt §"Credential scan".)

### Advisory observation
`retry_step` on a recorded non-OK entry overwrites the entry with the caller's new evaluation
(producer lines 336–341), so a CONFLICT/BLOCKED step record can be recovered to OK and the ledger
state can move failed→in_progress. This is documented recovery semantics and safe at the fixture
level (the caller owns the ledger; no trust boundary is crossed). If this seam later drives a real
installer, the conflict-overwrite path should be re-qualified against the spec's conflict handling
before live use. Not a finding for this commit.
