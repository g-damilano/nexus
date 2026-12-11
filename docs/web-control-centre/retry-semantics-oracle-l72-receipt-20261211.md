# L72 (BUILD) receipt — retry-conflict-overwrite oracle pin, 2026-12-11

Lane: **L72 (BUILD)** — bounded tests-only slice converting the L67 independent-review
advisory finding #1 into a permanent oracle. Orchestrator is SOLE committer: this lane made
**no commits and no pushes**; all changes remain in the working tree for the orchestrator.

## Pins

- Lane-start `git rev-parse HEAD`: **`bd0ec57b63c5ed28603c48639291ae65638b228d`**
  (branch `feature/web-control-centre-v01`) — matches the expected pin.
- Lane-end `git rev-parse HEAD`: **`8c4176e5fb78cc18bb118fcc73f643974c979815`**. Intervening
  landings `4aef29ab` (dispatch), `b7b52ecd` (L70 docs), `8c4176e5` (L71 docs) are
  docs-only: `git diff --name-only bd0ec57b..HEAD -- tests scripts src nexus` is **empty**.
- Blob identities stable across every pin: test file `b78e9c1de5caa19db5ffb5c6979543596adb4cff`,
  producer `6c8fea8b5419b219569727adc58010c29a2c619b` (matches the L67 receipt's recorded
  producer blob), frozen lifecycle `035a567c3bdd7f58f1bb8966cceee68bbb24ea07` untouched.
  Working-tree producer SHA-256: `26B72A892DA966B8848DD7B01870B583C1B7BC236340175F08472E543C6A0BFD`.
- Advisory source: `docs/web-control-centre/independent-review-l67-receipt-20261211.md`
  (landed `1eec46b7`), finding #1 [Low, ND-03] — read, not modified.

## Pinned semantics (stated precisely)

Full note with line refs: `evidence/retry-semantics-oracle-l72-20261211/semantics-note.md`.

1. `record_step` with a CONFLICT evaluation appends the entry, records no effect, and sets
   ledger state `failed` (any CONFLICT/BLOCKED recorded outcome ⇒ failed).
2. `retry_step` on a recorded **non-OK** entry **replaces the entry in place** with the
   caller's shape-validated evaluation (producer lines 336–346): outcome+code overwritten,
   effect appended at most once when the new evaluation is OK, state recomputed. A recorded
   CONFLICT recovered with OK moves the ledger **failed → in_progress**; the entry list keeps
   one entry per step; `entry_kind` is never rewritten by retry; a subsequent `record_step`
   proceeds normally.
3. `retry_step` on a recorded **OK** entry **replays** the recorded outcome with
   `replayed: True` and **zero ledger change** (lines 330–335): the overwrite window closes
   permanently at OK; hostile evaluations against an OK entry are ignored, never echoed.
4. `open_transaction` refuses to OPEN on conflicts at open time only: BLOCKED
   `install_entry_conflict`, no `steps` key, for all three conflict observations (lines
   241–243). The overwrite path is reachable only inside an already-opened ledger and is
   never a way to open a conflicting entry.

**Defect-vs-tolerance conclusion: deliberate fixture-level tolerance, NOT a genuine defect
against spec line 29/110.** The behavior is documented in the module docstring ("A step
recorded non-OK is re-evaluated (recovery)"), the contract's `retry_semantics` is
`idempotent_replay_of_completed_steps` (replay strictness for completed steps is intact and
independently tested), spec line 29 governs `resume_transaction` (unaffected), spec line 110's
matrix governs open-time classification (guard intact), and the seam is pure fixture-level
with pattern-bounded codes and no echo path (L67 assessment). No STOP condition triggered;
no module change made or needed.

## Tests added (append-only; existing tests untouched)

Section `retry conflict-overwrite` in `tests/test_management_deployment_transaction.py`,
header comment citing L67 finding #1; +96 lines, 0 deletions (single additive hunk):

- `test_retry_overwrite_of_recorded_conflict_pins_failed_to_in_progress` — (a): full
  overwrite sequence; recorded CONFLICT → retry OK → entry overwritten in place,
  failed → in_progress, effect once, entry_kind preserved, subsequent record_step OK.
- `test_retry_overwrite_window_closes_once_entry_is_ok` — overwrite applies only to
  recorded non-OK entries; once OK, hostile retries replay with zero ledger change;
  effect never duplicated or removed.
- `test_open_guard_still_refuses_conflict_entries_despite_retry_overwrite` — (b) negative
  companion: all three conflict observations still BLOCKED `install_entry_conflict`, no
  `steps` key; invariant must not weaken.

Each test fails if semantics move in either direction (tightening the overwrite or weakening
the open guard), per the failure-direction analysis in the semantics note.

## Test results (exact harness, never bare pytest)

Command: `$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P
scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin
tests/test_management_deployment_transaction.py`

- Baseline before edits: **71 passed**, exit 0. Guard lines verbatim:
  `Packaged imports: <repo>/src/nexus; offline guard active` /
  `Offline guard blocked events: []`.
- Post-addition at final HEAD: **74 passed** (71 + 3 new), exit 0, **zero regressions**.
  Same guard lines verbatim (capture: `evidence/.../test-results-post.txt`).
- Oracle-strength evidence: the first draft of the second test predicted a reverse
  overwrite (OK → CONFLICT) that does not exist; it **failed 1F/73P against the real
  module** (`AssertionError: assert 'OK' == 'CONFLICT'` — recorded OK entries replay
  permanently) and was corrected to pin the actual semantics. The failing capture is
  preserved verbatim in `test-results-baseline-and-midflight.txt`: the tests bind to real
  module behavior, not to assumptions.

## Mirror parity

**N/A — tests/ only.** No `src/nexus` or `nexus/` file changed; producer blob identical at
every pin (verified above).

## Write boundary confirmation (this lane)

Written/changed by L72 only:
- `tests/test_management_deployment_transaction.py` (modified, append-only, +96/−0)
- `docs/web-control-centre/retry-semantics-oracle-l72-receipt-20261211.md` (this file)
- `docs/web-control-centre/evidence/retry-semantics-oracle-l72-20261211/` (test-file-diff.txt,
  test-results-post.txt, test-results-baseline-and-midflight.txt, semantics-note.md,
  credential-scan-l72.txt)

NOT touched by this lane: receipt files, CURRENT-STATUS (note: the working tree shows an
uncommitted `M docs/web-control-centre/CURRENT-STATUS.md` — that is the orchestrator's, not
this lane's), acceptance register, ledger, other lanes' evidence (the untracked
`independent-review-l70/l71` and `installed-browser-replay-full-l45c` directories belong to
other lanes). No git commit, no push, no docker, no live deployment, no app run.

## Credential scan status

Zero credential literals in every file written or changed by this lane (patterns
`password=`, `token=`, `secret`, private-key headers, `eyJ`, `AKIA`, `api[_-]?key`); scan
record in `evidence/.../credential-scan-l72.txt`. Test codes introduced are pattern-bounded
fixture identifiers only.

## Non-claims

- **No module change**: `scripts/management_deployment_transaction.py` semantics untouched;
  module changes would require orchestrator qualification regardless.
- **No H2/H3/H6 closure** and no other gate closure; no register update; no method
  certification; no human acceptance by inference. Single-agent slice; not an
  independent-agent qualification.
- **The seam remains fixture-only**: pure, caller-owned ledger, no host install executed or
  qualified. **No claim that the retry/conflict-clearing semantics are qualified for real
  installers** — L67's re-qualification advice stands; these tests pin current behavior, they
  do not qualify it for live use.
- Deployment/live and ND-06 holds untouched; no live VPN, docker, or server provisioning.
- Baseline population is exactly the pre-existing 71 tests of this suite; the known
  pre-existing failures elsewhere (e.g. batch-composition) were not re-run and are not
  claimed either way.