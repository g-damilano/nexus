# L76 (VALIDATE) receipt — independent review of 4568e8e2, 2026-12-11

Lane: **L76 (VALIDATE)** — independent review of the retry-semantics oracle-pin commit
`4568e8e2` ("test(ND-03): pin retry/CONFLICT semantics per L67 finding #1"). This receipt
supplies the independent review the L72 lane's single-agent receipt could not. Orchestrator
is SOLE committer: **L76 made no commits, no pushes**; findings are advisory only.

## Pins

- Lane-start `git rev-parse HEAD`: **`4568e8e23d082f2c1e5581ac8eafa3e4fb6a7de2`** on
  `feature/web-control-centre-v01` — the commit under review was the branch head at pin.
- HEAD moved during the review via orchestrator/other-lane landings
  (`cd02c16d` L74, `56c80890` L75, `210aac99` dispatch docs); `git merge-base
  --is-ancestor 4568e8e2 HEAD` exit 0 — review target remains in history.
- Isolation: the dirty tree (L74/L75 modified test files, L69/L45c/L74/L75 untracked
  receipts/evidence) was **never read or run**. All code/spec reads used
  `git show`/`git cat-file` on committed blobs; both test runs used a detached scratch
  worktree `H:\nexus-l76-wt` at 4568e8e2, removed with `git worktree remove --force`.

## Verdicts per review question

**Q1 — ORACLE STRENGTH: SOUND** (advisory: one redundant test, one partial overlap).
- Test (a) (tests lines 595-628) genuinely discriminates append-only regression: it asserts
  the exact single-entry steps structure AND ledger_state "in_progress" — an append-only
  retry would produce two entries and state "failed". The pre-existing recovery test
  (old blob 424-433) does NOT catch append-only (never asserts structure/state), so (a)
  adds real coverage.
- Test (b) (630-657) fails in both directions: window reopening mutates the ledger
  (deepcopy-compare fails); replay-branch removal flips `replayed`. Partially overlaps
  pre-existing tests 381-400, but uniquely pins window closure for an entry that reached
  OK *via the overwrite path* — valid, narrow.
- Test (c) (659-673) is a **complete duplicate** of the pre-existing parametrized
  `test_conflict_entries_never_open_a_transaction` (old blob 220-230, untouched): same
  three observations, same assertions. Zero new oracle coverage; still not weak or
  tautological. Advisory: the "+3" count is technically correct but the receipt's
  "negative companion" framing slightly overstates its novelty.
- No tautology anywhere: assertions bind to real module outputs and live ledger state;
  inputs are built through the module's own `open_transaction`. The three conflict
  observations are independently pinned as CONFLICT by pre-existing classify tests
  (old blob 127-131, 136-140, 155-159), so the guard test cannot pass vacuously.
- Midflight correction was NOT a weakening: the draft's reverse-overwrite assumption
  (`assert 'OK' == 'CONFLICT'`, 1F/73P, preserved capture) was corrected to pin the real
  terminal-at-OK replay semantics — the corrected test is stricter in the direction that
  matters (fails if the window ever reopens).

**Q2 — SEMANTICS VERACITY: SOUND.** Producer blob `6c8fea8b` identical at commit and
parent (`git diff 4568e8e2^..4568e8e2 --stat` shows no scripts/src/nexus entries). All
four pinned behaviors verified at the cited lines: (1) record_step append + no-effect-on-
CONFLICT + failed state (301-305, 267-273); (2) in-place overwrite of non-OK entries,
effect-at-most-once, state recompute, `replayed: False`, entry_kind never written by
retry (336-346); (3) terminal replay at OK with zero ledger change, hostile evaluations
ignored (330-335); (4) open-time conflict guard BLOCKED `install_entry_conflict`, no
"steps" key (240-243, 61-65). The module docstring "re-evaluated (recovery)" quote
(314-321) is verbatim-accurate. No claimed behavior the code lacks; no misdescription.

**Q3 — SPEC-FIDELITY OF THE TOLERANCE VERDICT: SOUND.** Line 29 (verified verbatim) governs
resume-by-exact-identity/phase and is untouched by the retry seam — resume_transaction
(350-385) unchanged. Line 110's ND-03 row requires conflict/failed handling and idempotent
retry; the open-time fail-closed gate is intact, and an exhaustive spec grep
("conflict"/"retry"/"rerun") found **no rule making conflict state sticky across retries
or forbidding failed-step re-evaluation** at this layer. "Deliberate fixture-level
tolerance, not a defect" is honestly argued and does not gloss over a genuine conflict
rule. Strict caveats (advisory): (i) line 110 is a roadmap row — "the matrix gate is at
open time" is the module's correct interpretation, not literal spec text; (ii) the declared
contract string `retry_semantics = "idempotent_replay_of_completed_steps"` (line 92) does
not name the non-OK re-evaluation — reconcile declaration vs behavior before any real
installer consumes the seam (exactly L67's standing re-qualification advice, which the
receipt retains). The verdict correctly gates future module change: none needed now, any
change still requires orchestrator qualification; no qualification claimed.

**Q4 — RECEIPT ACCURACY: SOUND.** Independently replayed: baseline **71 passed** (pre-commit
blob in the scratch worktree, exit 0), post **74 passed** at 4568e8e2 (exit 0, guard lines
verbatim, matching the committed post-capture). +3 = 74, zero regressions. Blob claims all
check: producer `6c8fea8b...` identical both sides; test `b78e9c1d` → `061e99f2`; frozen
lifecycle `035a567c...` untouched; +96/-0 single additive hunk; evidence dir exactly 5
files; `test-file-diff.txt` byte-identical to the actual diff (5240 chars both). Midflight
capture internally consistent (draft name, `assert 'OK' == 'CONFLICT'`, 1F/73P). Non-claims
all hold: no module change, no H2/H3/H6 or other gate closure, register untouched (not in
commit), no real-installer qualification claim (explicitly disclaimed). Minor note: the
post-capture was taken at lane-end HEAD `8c4176e5` (docs-only since), and reproduces
exactly at the landing commit.

**Q5 — OPTIONAL RUN: DONE.** Exact harness in `H:\nexus-l76-wt` at 4568e8e2:
`74 passed`, exit 0, both guard lines verbatim (`Packaged imports: <repo>/src/nexus;
offline guard active` / `Offline guard blocked events: []`). Baseline replay: `71 passed`,
exit 0. Full captures: `evidence/independent-review-l76-20261211/test-capture.txt`.
(Only extra output: a pre-existing pytest-asyncio deprecation warning — environment noise,
not a failure.)

## Advisory findings for the orchestrator (none blocking)

1. **Redundant test (c)**: `test_open_guard_still_refuses_conflict_entries_despite_retry_
   overwrite` duplicates the pre-existing parametrized guard test exactly. Suggest a
   one-line acknowledgment in the CURRENT-STATUS fold, or leave as an intentional
   section-local companion. No oracle gap either way.
2. **Contract declaration vs behavior**: `retry_semantics` string (producer line 92) omits
   the non-OK re-evaluation that the docstring documents and the new tests pin. Fine at
   fixture level; must be reconciled at real-installer qualification (L67 advice stands).
3. **Reporting granularity**: test (c) loops three observations in one test function, so
   the first failure masks the others; the pre-existing parametrized form reports each
   independently. Cosmetic.

## Credential scan status (this lane, independent)

Scanned all seven committed files of 4568e8e2 (test diff, receipt, 5 evidence files)
against `password\s*=`, `token\s*=`, `secret`, `BEGIN [A-Z ]*PRIVATE KEY`, `eyJ`, `AKIA`,
`api[_-]?key`: **zero credential literals**. The only hits are the pattern-name prose in
the L72 receipt's scan paragraph and the scan record itself (self-referential pattern
lists). The pre-existing `PRIVATE_TOKEN` fixture canary does not match these patterns and
is untouched. No credential value was read, generated, or recorded by this lane. The
files written by this lane (this receipt + evidence dir) were re-scanned after writing:
zero hits beyond this scan's own pattern listing.

## Write boundary confirmation (this lane)

Written by L76 only:
- `docs/web-control-centre/independent-review-l76-receipt-20261211.md` (this file)
- `docs/web-control-centre/evidence/independent-review-l76-20261211/` (q1-oracle-strength.md,
  q2-semantics-verity.md, q3-spec-fidelity.md, q4-receipt-accuracy.md, test-capture.txt,
  worktree-record.txt)

NOT touched: any source/test/doc file outside the boundary, any other lane's files, the
acceptance register, CURRENT-STATUS, the ledger. No git commit, no push, no docker, no app
run, no live anything. Scratch worktree `H:\nexus-l76-wt` removed (`git worktree remove
--force`, verified via `git worktree list`); out-of-repo scratch blob dumps deleted.

## Non-claims

- **Single-reviewer review of one commit** (4568e8e2); not an independent-agent panel, not
  a full-suite replay (only `tests/test_management_deployment_transaction.py` was run, at
  two blobs). Pre-existing failures elsewhere were not re-run and are not claimed either way.
- **No register change; no gate closure** (H2/H3/H6 or otherwise); no method certification;
  no human acceptance by inference.
- **Findings are advisory to the orchestrator**, who is the sole committer; nothing here
  authorizes a module change, a merge, or deployment.
- The recovery semantics remain **fixture-only and NOT qualified for real installers**;
  L67's re-qualification advice stands unchanged.