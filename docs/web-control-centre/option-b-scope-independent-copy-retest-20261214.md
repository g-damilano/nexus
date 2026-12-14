# Option B copy-delta independent retest (2026-12-14)

Bounded follow-up to `option-b-independent-20261214.md` (REJECT, bounded copy
finding) against the producer's appended copy correction. Single-agent
independent review, offline only; NOT user acceptance, not Option B acceptance.

## Verdict: PASS_SCOPED (source-only)

The corrected subtitle is truthful for the actual rendered scope, and the
scope behavior is retained (app.js byte-identical to the previously proven
tree). H9/H12 remain not closed.

## Source hashes (SHA-256, src == mirror, recomputed pre/post)

| File | Pre (prior receipt) | Post |
|---|---|---|
| `index.html` (src+mirror) | `337315DD6F0C5DDEE69454C8B65510B22E819F5B60CB8D9803FB4088990E149C` | `E08008FC7E5375B2AC14EF97769AE26B533548B5E38C379E3BA7187341C320C4` |
| `app.js` (src+mirror) | `05C4206AD9132C8B9CBAB38B315B688DD3E71DC80A790A1740FB3150EDD50358` | `05C4206AD9132C8B9CBAB38B315B688DD3E71DC80A790A1740FB3150EDD50358` (unchanged) |

Because `app.js` is byte-identical to the previously validated tree, the
prior behavior proofs stand without rerun: scope harness **60/60**, workspace
**66/66**, repair **30/30** (cited from `option-b-independent-20261214.md`;
not rerun here). Working-tree diff vs HEAD remains 24+/2− over the same 4
static files only (API/backend/control authority untouched).

## Copy truth (read from actual files)

- New subtitle, `src/nexus/management/static/index.html:56` (+ byte-equal
  mirror): "Saved service configuration and retained runtime records for this
  installation. Select a service in the rail for its scoped context." The old
  "All configured services for this installation" claim is absent.
- The grid still renders runtime-only records labeled "No saved desired
  service. Process-local runtime record retained for review and cleanup."
  (`app.js:1520`) — the "retained runtime records" wording truthfully covers
  exactly that class. No overclaim, no underclaim of saved configuration.
- Single test-pin update: `tests/test_management_option_b_scope.py:125–127`
  now pins the corrected subtitle verbatim (same test function, still 7 tests;
  the scoped-view installation-wide separation copy pin at line 131 unchanged).

## Reproductions at current tree (native guards / exits)

- Structural test: **7/7 passed, exit 0, guard `[]`** (safe_pytest offline).
- NEW regression oracle
  `evidence/option-b-scope-independent-copy-retest-20261214/truthful-copy-oracle.js`:
  **16/16, exit 0** (run output in same dir). It expects the CORRECT header,
  explicit retained-runtime label on actual cards, unknown-snapshot honesty
  (Scenario B: configuration unavailable → summary states unavailable,
  runtime-only presentation availability stays `unknown`, never
  available/degraded), and unchanged collection hide/show (selection hides,
  clear restores). Deliberately separate from the frozen defect-presence probe
  in `evidence/option-b-independent-20261214/` (15 assertions, NOT modified):
  the producer's rerun of that frozen probe gives 12/15 — the 3 failing
  assertions are precisely the old-copy presence checks, behavior intact.
- H12 family (`test_management_a02_projection.py` +
  `test_management_batch_composition.py` + scope test): **10 failed / 53
  passed, guard `[]`** — static-pin family stays RED as before; not closed.

## Recorded non-blockers

- Prior cohorts 326 passed vs 119 passed are different populations (already
  disclosed in the prior receipt); no pass-delta is claimed from them, and no
  broad rerun (all-management/full-suite/loguru cohorts) was performed here.
- My writes are only this receipt and the same-name evidence dir (oracle +
  its run output). No source/tests/old-record/status/register edits, no
  staging/commit, no browser/network.

Single-agent independent source review only; user acceptance, live/browser
qualification, H9/H12 closure and Option B acceptance remain separate holds.