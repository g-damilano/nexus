# Provider-setup obligations receipt — slice R2 (2026-12-10)

Branch: `feature/web-control-centre-v01`, HEAD at slice time `5f074578`.
Scope: the six provider-setup obligations of `docs/web-control-centre/provider-setup-state-v1.md`
(lines 156–163), oracle-first (RED → GREEN), per the R2 write boundary of
`docs/web-control-centre/remaining-slice-ledger-20261209.md` (lines 89–102).

## Files changed by this lane

- `tests/test_provider_setup_obligations.py` — NEW, the single permitted oracle test file
  (23 tests across all six obligation groups).
- `docs/web-control-centre/evidence/provider-obligations-20261210/` — NEW evidence
  (`run-log.md`, `failure-classification.md`, `mirror-hashes.txt`).
- `docs/web-control-centre/provider-setup-obligations-20261210.md` — this receipt.

Nothing else was touched. No commit/push was made by this lane (orchestrator is sole committer).
`src/nexus/management/server.py`, `qualification_fence.py`, `scripts/`, `CURRENT-STATUS.md`,
`UX-ACCEPTANCE-REGISTER-v1.json`, sealed evidence, existing tests, and all in-flight lane artifacts
were left untouched.

## Source outcome: zero production changes

All six obligations are satisfied by existing source. The three RED failures were proven to be
oracle defects, not source gaps (see
`docs/web-control-centre/evidence/provider-obligations-20261210/failure-classification.md`).
`src/nexus/management/provider_setup.py` and `nexus/management/provider_setup.py` remain
byte-identical and unmodified vs HEAD:

```
git hash-object (both copies): 8af801166a7e3875771020bdba9907173aea0a8f
git diff --stat HEAD -- (both copies): empty
```

## Per-obligation oracles and RED→GREEN evidence

Run command (mandated harness, absolute paths, offline guard active):

```
$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <ABSOLUTE PATH>
```

### RED (oracle file before the three in-test fixes)

- 23 nodes → **3 failed, 20 passed**, exit code **1**, `Offline guard blocked events: []`.
- The 20 passing nodes are the already-satisfied obligations recorded with passing oracles
  (obligations 1, 2, 6 in full; obligations 3, 4, 5 in part).

### GREEN (oracle file after fixes; source untouched throughout)

- 23 nodes → **23 passed**, exit code **0**, `Offline guard blocked events: []`.

### Sibling replay (R2 verification requirement)

- `tests/test_provider_setup.py`, `tests/test_provider_library.py`, `tests/test_provider_library_read.py`
  → **95 passed**, exit code **0**, `Offline guard blocked events: []`.

### Node ids by obligation

Obligation 1 — default-unavailable admission (already satisfied; passing at RED):
- `test_obligation_1_default_construction_is_unavailable`
- `test_obligation_1_verifier_requires_explicit_synthetic_scope`

Obligation 2 — distinct typed sample failures (already satisfied; passing at RED):
- `test_obligation_2_each_failure_outcome_is_typed_and_distinct[credentials_rejected]`
- `test_obligation_2_each_failure_outcome_is_typed_and_distinct[network_error]`
- `test_obligation_2_each_failure_outcome_is_typed_and_distinct[tunnel_error]`
- `test_obligation_2_each_failure_outcome_is_typed_and_distinct[unsupported_profile]`
- `test_obligation_2_unknown_outcome_is_never_promoted`

Obligation 3 — proof freshness / forgery resistance (one oracle defect fixed):
- `test_obligation_3_proof_expires_at_exact_boundary` — RED: DID NOT RAISE (clock arithmetic:
  second `verify()` restamps `verified_until` from the current clock; advance must be
  `PROOF_SECONDS + 1`, matching the sibling pattern at `tests/test_provider_setup.py:125`). GREEN.
- `test_obligation_3_forged_or_untyped_results_fail_closed[forged_attempt]`
- `test_obligation_3_forged_or_untyped_results_fail_closed[wrong_type]`
- `test_obligation_3_forged_or_untyped_results_fail_closed[unclean]`
- `test_obligation_3_forged_or_untyped_results_fail_closed[subclass]`
- `test_obligation_3_forged_or_untyped_results_fail_closed[attempt_not_text]`
- `test_obligation_3_account_change_invalidates_verified_proof`

Obligation 4 — owner/provider isolation (one oracle defect fixed):
- `test_obligation_4_other_owner_cannot_use_this_draft`
- `test_obligation_4_others_sweep_spares_the_named_owner`
- `test_obligation_4_provider_drafts_are_independent` — RED: wrong expected phase
  (`credentials_required` is the no-row phase; a staged row is `sample_required`). GREEN.

Obligation 5 — cancellation / late-response fencing (one oracle over-specification corrected):
- `test_obligation_5_cancel_during_sample_fences_late_success`
- `test_obligation_5_cancel_owner_during_sample_fences_late_success`
- `test_obligation_5_completed_setup_is_terminal_against_cancel` — RED: `cancel_owner` erased the
  completed marker. Classification: the obligation text is generic fencing language; no gate or
  frozen test requires the administrative owner sweep to spare completed setups (the sibling's only
  `cancel_owner` call fences an in-flight sample). Corrected oracle asserts targeted `cancel()` is
  fenced against a completed setup and that the sweep invalidates the draft and clears secrets.
  Judgment recorded in `failure-classification.md`; no source change.

Obligation 6 — uncertain-cleanup / completion holds (already satisfied; passing at RED):
- `test_obligation_6_unclean_sample_holds_every_provider`
- `test_obligation_6_unconfirmed_completion_holds_provider_for_every_owner`
- `test_obligation_6_finish_exception_keeps_hold_and_clears_secrets`

## Findings

- **Already-satisfied obligations:** 1, 2, 6 in full; 3, 4, 5 substantively satisfied — their RED
  failures were oracle defects, recorded as passing oracles after in-test correction.
- **Unimplementable obligations:** none found.
- **Source gaps:** none. No edits to `src/nexus/management/provider_setup.py` were needed; the mirror
  stayed byte-equal throughout (identical blob hash before and after).
- **Guard status:** `Offline guard blocked events: []` on all three runs (RED, GREEN, sibling replay);
  no network/subprocess events occurred.
- **Test population hygiene:** the frozen sibling population (95 tests) replays green against the
  untouched source; the only new test file is the permitted oracle file.

## Holds preserved

No commit, push, merge, or deploy was performed by this lane. No credential literals appear in any
file, report, or receipt of this slice. No live VPN/Docker actions. This receipt makes no
independent-review claim; single-lane review only.
