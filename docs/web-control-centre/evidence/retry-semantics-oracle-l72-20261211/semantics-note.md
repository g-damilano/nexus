L72 — pinned retry-conflict-overwrite semantics note (2026-12-11)

Source finding: independent-review-l67-receipt-20261211.md (landed 1eec46b7),
Advisory observation #1 [Low, ND-03]: "Conflict-record overwrite on retry.
retry_step on a recorded non-OK entry replaces the entry with the caller's new
evaluation (producer lines 336-341), so a recorded CONFLICT can be recovered to
OK and the ledger state can move failed->in_progress. Safe at the fixture/
contract level (caller owns the ledger; no trust boundary crossed) and
documented, but if this seam later drives a real installer, the
conflict-clearing semantics should be re-qualified before live use."

Pins (all verified this lane):
- Lane-start HEAD: bd0ec57b63c5ed28603c48639291ae65638b228d (expected pin).
- Final HEAD at lane end: 8c4176e5fb78cc18bb118fcc73f643974c979815. Intervening
  landings 4aef29ab (dispatch), b7b52ecd (L70 docs), 8c4176e5 (L71 docs) are
  docs-only: `git diff --name-only bd0ec57b..HEAD -- tests scripts src nexus`
  is EMPTY.
- Test-file blob b78e9c1de5caa19db5ffb5c6979543596adb4cff and producer blob
  6c8fea8b5419b219569727adc58010c29a2c619b identical at every pin; frozen
  lifecycle blob 035a567c3bdd7f58f1bb8966cceee68bbb24ea07 untouched.
- Working-tree producer SHA-256: 26B72A892DA966B8848DD7B01870B583C1B7BC236340175F08472E543C6A0BFD.

PINNED SEMANTICS (scripts/management_deployment_transaction.py, blob 6c8fea8b):

1. Recording a CONFLICT: record_step appends {step, outcome:"CONFLICT", code},
   records no effect, and _next_state (lines 267-273) sets ledger state
   "failed" whenever any recorded outcome is CONFLICT or BLOCKED.

2. Retry of a recorded NON-OK entry (CONFLICT/UNKNOWN/BLOCKED), lines 336-346:
   the entry is REPLACED IN PLACE with the caller's new evaluation
   (outcome+code overwrite); if the new evaluation is OK, the step's effect is
   appended exactly once (guarded by "step not in ledger["effects"]"); state is
   recomputed. Consequence pinned by test (a): a recorded CONFLICT recovered
   with OK moves the ledger failed -> in_progress (when no other
   CONFLICT/BLOCKED entry remains), the entry list keeps exactly one entry for
   the step, and a subsequent record_step proceeds normally. The entry_kind
   chosen at open time is never rewritten by retry.

3. Retry of a recorded OK entry, lines 330-335: the recorded outcome/code is
   REPLAYED with replayed:True and ZERO ledger change. The overwrite window
   for a step therefore closes permanently at the moment the step is OK: a
   hostile CONFLICT evaluation against a recovered-OK entry is ignored (never
   applied, never echoed). Pinned by test (b); the mid-flight 1F/73P capture
   in test-results-baseline-and-midflight.txt is direct evidence this assertion
   binds to real module behavior (the draft that assumed otherwise failed).

4. record_step never re-records an existing entry (step_already_recorded,
   lines 299-300); a completed ledger never accepts new records (lines
   297-298). Effects are append-only; because an effect is only ever appended
   for an OK evaluation and an OK entry is never overwritten, effects can
   never become stale (ledger invariant OK-steps subset-of effects, lines
   220-222, is maintained across every overwrite path).

5. Open-time guard (the negative companion, test (c)): open_transaction gates
   CONFLICT classification at OPEN time only — BLOCKED install_entry_conflict
   with no "steps" key (lines 241-243) for all three conflict observations
   (conflicting workloads; existing install without preserved state; failed
   install claiming readiness). The retry overwrite path is reachable ONLY
   inside an already-opened ledger (entry_kind fresh/existing/failed); it is
   never a way to open a conflicting entry.

DEFECT-vs-TOLERANCE CONCLUSION: current behavior is deliberate
fixture-level tolerance, NOT a genuine defect against spec line 29/110.
Grounds: (i) the module docstring (lines 314-321) explicitly declares "A step
recorded non-OK is re-evaluated (recovery)"; (ii) the contract's
retry_semantics is "idempotent_replay_of_completed_steps" (line 92) — replay
strictness for completed steps is intact and independently tested; (iii) spec
line 29 (resume by exact identity and phase, not blind rerun) governs
resume_transaction, which this seam does not alter; (iv) spec line 110's
fresh/existing/conflict/failed matrix governs entry classification at OPEN
time, which remains fail-closed; (v) the seam is pure fixture-level: the
caller owns the ledger, evaluation codes are pattern-bounded lowercase
snake_case (lines 56-58), no echo path, no trust boundary crossed (L67
assessment). Module was NOT changed; module changes would need orchestrator
qualification regardless.

Oracle failure directions (each new test fails if semantics move):
- If retry_step were tightened to refuse overwriting recorded CONFLICT
  entries -> test_retry_overwrite_of_recorded_conflict_pins_failed_to_in_progress
  fails (recovery outcome, failed->in_progress transition, entry overwrite).
- If retry_step were loosened to overwrite recorded OK entries ->
  test_retry_overwrite_window_closes_once_entry_is_ok fails (hostile replay,
  zero ledger change).
- If the open_transaction conflict guard were weakened ->
  test_open_guard_still_refuses_conflict_entries_despite_retry_overwrite fails.

Scope: tests/ only. Mirror parity N/A (no src/nexus or nexus/ file changed).
L67's advice stands: this seam is NOT qualified for real installers; the
conflict-clearing semantics must be re-qualified before live use.