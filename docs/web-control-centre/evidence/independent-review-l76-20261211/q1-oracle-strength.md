L76 — Q1 oracle strength (commit 4568e8e2, tests blob 061e99f2)

Verdict: SOUND (no tautology, no weakened oracle) with two advisory redundancy notes.

Method: read the committed diff (`git show 4568e8e2 -- tests/...`, +96/-0, single
additive hunk @@ -575,3 +575,99 @@) against the committed producer blob 6c8fea8b.

Test (a) test_retry_overwrite_of_recorded_conflict_pins_failed_to_in_progress
(tests lines 595-628):
- Asserts exact steps structure `ledger["steps"] == [{"step": "discover",
  "outcome": "OK", "code": "host_discovered"}]` — a single entry. If retry_step
  reverted to append-only, steps would hold two discover entries AND
  recovered["ledger_state"] would be "failed" (a surviving CONFLICT entry keeps
  _next_state at failed, producer 267-273) — the test fails on BOTH counts.
  Discriminating.
- CRITICAL CHECK: the pre-existing test test_retry_of_a_failed_step_recovers_with_
  at_most_one_effect (old blob lines 424-433) does NOT catch append-only — it never
  asserts steps-list structure or ledger state, only outcome/replayed/effects. So
  test (a) adds genuinely new discriminating power, not a duplicate.
- Also pins: effects == ["discover"] then ["discover","plan"] after a subsequent
  record_step; entry_kind stays "fresh" (retry never touches ledger["entry_kind"] —
  producer has no write to it in retry_step 314-347); read_only_flags on both results.

Test (b) test_retry_overwrite_window_closes_once_entry_is_ok (tests lines 630-657):
- Hostile CONFLICT retry against a recovered-OK entry: asserts replayed is True,
  outcome "OK", code "host_discovered", ledger == deepcopy(before). If the overwrite
  window stayed open past OK, the hostile evaluation would mutate the ledger and
  the test fails. If overwrite window semantics were removed entirely (no replay
  branch), replayed would be False — also fails. Two-directional.
- Then 3 more ok() retries: effects.count("discover") == 1, len(steps) == 1.
- Advisory: partially overlaps pre-existing tests 381-391 (hostile eval against a
  recorded-OK-via-record_step entry, ledger == before) and 394-400 (repeated retries
  no duplicate effects). The marginal new coverage is real but narrow: window closure
  for an entry that reached OK *via the overwrite path* (a distinct code path in the
  producer). Valid pin, not a tautology.

Test (c) test_open_guard_still_refuses_conflict_entries_despite_retry_overwrite
(tests lines 659-673):
- ADVISORY (redundancy): this is a complete duplicate of the pre-existing
  parametrized test_conflict_entries_never_open_a_transaction (old blob lines
  220-230, untouched): identical three observations, identical assertions
  (BLOCKED / install_entry_conflict / "steps" not in result / read_only_flags).
  Zero new oracle coverage; the +3 count includes it. It is NOT weak or tautological
  (it still fails if the guard weakens), but the receipt's framing as a distinct
  "negative companion" overstates its novelty slightly. Also a loop-in-one-test
  vs parametrized: first failure masks the other two observations in reporting.
- Non-vacuity verified: each of the three observations is independently pinned as
  classify_install CONFLICT by pre-existing tests (old blob 136-140 conflicting
  workloads; 127-131 state_not_preserved; 155-159 failed_installation_claims_ready).
  If any observation were not CONFLICT, open_transaction would return a different
  code and the assertion fails — the test cannot pass vacuously.

Midflight correction check: the preserved failing capture (assert 'OK' == 'CONFLICT',
1F/73P, exit 1, draft test test_retry_overwrite_back_to_conflict_restores_failed_and_
keeps_effect) shows the first draft assumed a reverse overwrite (OK -> CONFLICT
re-overwrite) that the real module does not implement (replay branch 330-335 is
terminal at OK). The corrected final test pins the ACTUAL behavior and is STRICTER
in the direction that matters: it fails if the window ever reopens. This is a
correction toward reality, not a weakening. No assertion in the final tests merely
restates a fixture value or mirrors an input.