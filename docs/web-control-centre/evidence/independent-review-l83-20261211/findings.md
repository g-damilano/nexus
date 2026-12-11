# L83 (VALIDATE) findings — independent review of 846937d2 (L79 BUILD landing)

Reviewer: L83 (VALIDATE), single independent reviewer. Commit under review:
`846937d2b6660fbf5b55d52d7a39ed6671f3bfa2` on `feature/web-control-centre-v01`.
All checks executed in a detached worktree `H:\nexus-l83-wt` at 846937d2.
No repo file was modified by this lane; no mutation probes against repo files.

## Q1 — Declaration correctness: SOUND

Producer trace (`scripts/management_deployment_transaction.py` at 846937d2):

- `retry_step` (def at line 315, docstring 316–323) has three branches:
  1. **Recorded OK** (lines 331–336): returns the RECORDED outcome/code with
     `replayed=True`; zero ledger mutation, zero new effects, zero new entries.
     This is exactly "idempotent_replay_of_completed_steps".
  2. **Recorded non-OK** (CONFLICT/UNKNOWN/BLOCKED; lines 337–347): the entry's
     outcome/code is OVERWRITTEN with the fresh evaluation, the effect is recorded
     at most once, state is recomputed, `replayed=False`. The docstring (lines
     320–321) names this "re-evaluated (recovery)". This is exactly
     "re-evaluation_of_recorded_non_ok_entries".
  3. **Unrecorded** (line 348): delegates to `record_step` — a fresh record, not a
     replay and not a re-evaluation; the declaration need not name it (it is the
     first-incomplete-step path governed by `resume_semantics`).

- Wording accuracy: the literal names BOTH recorded-entry behaviors and attaches
  re-evaluation to NON-OK entries only. OK entries are replayed (recorded outcome
  returned; the evaluation argument is shape-validated but never consumed for the
  result), so "re-evaluation of recorded non-OK entries" is the accurate nominal
  form of the docstring's "re-evaluated (recovery)". No over-claim: nothing in the
  literal asserts behavior the code does not perform.

- Declaration-only: the diff hunk (`@@ -89,7 +89,8 @@`) touches ONLY the
  `retry_semantics=` line inside `install_transaction_contract`. `retry_step`,
  `record_step`, `open_transaction`, `resume_transaction`, `classify_install`,
  `_validate_ledger` and all module constants are byte-identical (numstat:
  producer +2/−1, single hunk). The new value is a compile-time concatenation of
  two fixed literals — no dynamic content.

- Read-only probe (test-output.txt): producer actual value == new literal (True);
  == old literal (False); old != new (True).

## Q2 — Assertion update: SOUND

- `tests/test_management_deployment_transaction.py` diff (`@@ -79,7 +79,10 @@`,
  numstat +4/−1): ONE pre-existing assertion line replaced by a two-line comment
  citing "L76 finding #2" plus the updated assertion of the new literal (lines
  82–85 at 846937d2). No other assertion, test function, fixture or import changed;
  no new test added (51 `def test_` functions unchanged; the +4 lines are comment×2
  + assertion×2, −1 is the old assertion line).
- Faithfulness: the updated assertion equals the producer's actual returned value
  (probe: True). The comment correctly states the obligation: name BOTH retry
  behaviors — replay of completed steps AND re-evaluation (recovery) of recorded
  non-OK entries.
- Suite count: 74 (replay, both runs). Unchanged from the 4568e8e2/74-test
  population cited by L79.
- Discrimination: strict equality against a literal that differs from the old one.
  Under the OLD declaration the new assertion fails (probe: actual == old is False,
  hence == new is False). Under the NEW declaration the OLD assertion form fails.
  The assertion discriminates in both directions; a declaration regression to the
  old literal would fail this test.

## Q3 — Commit discipline: SOUND

- `git show 846937d2 --numstat` (7 files, 224 insertions, 2 deletions):
  - `scripts/management_deployment_transaction.py` +2/−1 ✓ (expected)
  - `tests/test_management_deployment_transaction.py` +4/−1 ✓ (expected)
  - receipt `docs/web-control-centre/retry-semantics-declaration-l79-receipt-20261211.md` +121/−0 (new)
  - evidence `.../retry-semantics-declaration-l79-20261211/{declaration-note.md +52,
    diff.txt +30, pins.txt +5, test-output.txt +10}` (all new)
- Evidence `diff.txt` matches the actual commit diff byte-for-byte in content
  (em-dash renders as UTF-8; file is LF).
- CURRENT-STATUS.md, remaining-slice-ledger-20261209.md,
  design-system/UX-ACCEPTANCE-REGISTER-v1.json: NOT in the commit ✓. No other
  lane's files in the commit ✓.
- Module/test blob changes limited to the disclosed edits: parent blobs
  6c8fea8b/061e99f2 → commit blobs 94f70e9d/eaa018c4, each a single disclosed hunk.
- Line endings: `core.autocrlf=true`, `.gitattributes` `* text=auto`. All committed
  blobs (producer, test, receipt, 4 evidence files) are pure LF (CR count 0 each).
  Working copies check out CRLF (producer 392 CR, test 676 CR in the worktree),
  consistent with the receipt's hygiene note. No mixed-ending blob in the commit.

## Q4 — Receipt accuracy: SOUND (one advisory on the review brief's pin citation)

Verified against `retry-semantics-declaration-l79-receipt-20261211.md` and
`pins.txt`:

- Lane-start `98913cd9471dec18603f2225001b6e962efe3111`: valid; ancestor of
  846937d2 (merge-base exit 0); both target blobs AT 98913cd9 equal the commit's
  parent blobs (6c8fea8b5419…, 061e99f20f8e…) — the lane's working copies were
  based on the pinned blobs ✓.
- Lane-end: the receipt/pins.txt record `195ef60dbd601e7df58e46ab79941d297c00d561`
  at capture — valid, docs-only (L69 landing); `git diff 98913cd9..195ef60d` on both
  target files is EMPTY ✓ (receipt's claim re-verified).
  ADVISORY: the review brief cites "lane-end a9f08128" — that string is NOT a valid
  object in the repository (`git cat-file -t a9f08128` → fatal). Its only occurrence
  in the repo is as a substring of `ec1c24a4a9f0812891e4f9b7b8556c7fd108a65b`
  (the L77 teardown HEAD line in
  `evidence/independent-review-l77-20261211/worktree-teardown-l77.txt` line 25).
  The L79 receipt itself never claims a9f08128; the discrepancy is in the review
  brief's pin citation, not in the receipt. Substance unaffected.
- Target blobs 6c8fea8b/061e99f2 → 94f70e9d/eaa018c4: all four full hashes verified
  via `git rev-parse` against the commit and its parent ✓.
- Counts: "74 passed, run twice" — independently reproduced (74 passed, exit 0,
  twice; test-output.txt). The receipt's two runs were pre-normalization and final
  CRLF copies; both identical results, consistent with my two runs.
- Guard lines verbatim: receipt lines 57–58 match `scripts/safe_pytest.py` output
  lines 171 and 178 exactly ✓ (and match my replay capture).
- Mirror-parity claim (scripts-only, no src/nexus or nexus/ counterpart): verified
  independently — `git ls-files` shows all `management_deployment*` entries under
  `scripts/` and `tests/` only; grep for `management_deployment_transaction` under
  `src/nexus` → zero matches; recursive search of `nexus/` for `*deployment*` →
  zero files. No mirror parity obligation applies ✓.
- Non-claims all present and accurate:
  - No evaluator logic change ✓ (diff is declaration-only; Q1 trace).
  - No H2/H3/H6 or other gate closure; register untouched ✓ (commit contains no
    register file; receipt lines 113–114).
  - Seam remains fixture-only; recovery semantics NOT qualified for real installers
    ✓ (module docstring lines 13–18 unchanged; receipt lines 115–117).
  - L67's standing re-qualification advice stands ✓ (receipt lines 116–119; L67
    1eec46b7 advisory remains open).
- Cosmetic note (no action needed): declaration-note.md cites "retry_step (lines
  314-321)" — pre-edit blob numbering (def at 314); at 846937d2 the def is at 315
  and the quoted recovery sentence at 320–321. The cited range covers the docstring
  under either numbering; the quoted vocabulary "re-evaluated (recovery)" is
  verbatim-accurate at lines 320–321.

## Q5 — Replay: SOUND

Exact harness in the detached worktree at 846937d2, run twice:
`74 passed`, `EXIT=0` both runs; guard lines verbatim
("Packaged imports: <repo>/src/nexus; offline guard active" /
"Offline guard blocked events: []"). Full capture in test-output.txt.

## Overall verdict: SOUND (all five questions)

One advisory (brief pin citation a9f08128 unresolvable; receipt's own lane-end pin
195ef60d valid and verified) and one cosmetic note (line-number citation basis).
Neither affects the commit's substance.
