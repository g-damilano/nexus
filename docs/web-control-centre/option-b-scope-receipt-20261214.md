# Option B scope receipt — coherent display logic (2026-12-14)

## Objective

`coherentOptionBdisplaylogic`: while a service is selected, the global "Your
services" collection must be hidden as ONE display unit (heading row + VPN
library/Add buttons + service grid), so no orphaned global heading/list can
appear under the scoped selected-service view. Removed/ambiguous selections
keep exactly the scoped warning and nothing else selected or re-listed.

## Write scope (respected)

- `src/nexus/management/static/index.html` + byte-equal mirror
  `nexus/management/static/index.html`
- `src/nexus/management/static/app.js` + byte-equal mirror
  `nexus/management/static/app.js`
- NEW `tests/test_management_option_b_scope.py` (structural pins only)
- NEW `docs/web-control-centre/option-b-scope-harness-20261214.js` (VM harness)
- NEW evidence dir `docs/web-control-centre/evidence/option-b-scope-20261214/`
- No other test/backend/default changes; nothing committed or staged.
- Untracked native-replace docs/evidence/scripts and `probe-debug.js` untouched.

## Product change (minimal diff: 24 insertions, 2 deletions over 4 files)

`index.html` — wrap the heading row + `#services` grid in one region:

```html
<section id="services-collection" aria-labelledby="services-collection-title" hidden>
  <div class="nx-row nx-between">
    <div class="nx-tight">
      <h2 id="services-collection-title">Your services</h2>
      <p class="nx-muted">Saved service configuration and retained runtime records for this installation. Select a service in the rail for its scoped context.</p>
    </div>
    <div class="nx-row">…library-open…add-service…</div>
  </div>
  <div id="services" class="nx-columns"></div>
</section>
```

- Region starts `hidden`; `renderScopedService` reveals/hides it.
- Minimal installation-wide copy distinguishes the global collection from the
  scoped context; the scoped section keeps its own installation-wide separation
  copy (unchanged).
- New ids do not collide (verified by structural test + visual-contract parse).

`app.js` — two additive changes:

1. `renderScopedService` (after the preserved grid flag, before the
   controlView/mode guard so it runs on every render):
   `$("services-collection").hidden = workspaceSelection !== null;`
   - `$("services").hidden = Boolean(selected);` (line 476) stays **unchanged** —
     the workspace harness pins grid-hidden-when-matched and grid-visible-when-
     unmatched semantics; the region is the display unit on top of it.
2. `closeLibrary` focus guard: with an active selection, focus
   `$("control-service-title")` instead of `$("library-open")` (which would be
   inside the display-hidden region). Without a selection the old path is kept.

Preserved invariants: `restoreEditorOrigin` grid focus; `renderServices` focus
restore; `statusServiceControls` pre-existing hidden-focus hazard (out of
scope); rail focus pattern; scoped reason prefix; H12 ten-fail static-pin
family stays RED (no refreeze).

## Mirror equality (SHA-256)

| file | src | mirror |
|---|---|---|
| index.html | `E08008FC7E5375B2AC14EF97769AE26B533548B5E38C379E3BA7187341C320C4` | same |
| app.js | `05C4206AD9132C8B9CBAB38B315B688DD3E71DC80A790A1740FB3150EDD50358` | same |

> index.html hash `337315DD…` was superseded by the bounded copy correction
> below (2026-12-14); the current sealed hash is `E08008FC…`. app.js is
> unchanged by the copy correction.

## Test evidence (all runs offline via `scripts/safe_pytest.py`, guard `[]`)

Interpreter: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin`; harnesses via `node` (v24.22.3).

1. **Baseline at HEAD `a81bb29b`** (curated cohort A, evidence
   `option-b-scope-baseline-run-20261214.txt`): **10 failed / 326 passed**,
   guard `[]` — exactly the known H12 static-pin family (a02_projection ×3 +
   batch_composition ×7).
2. **Harness RED at HEAD** (`harness-red-at-head.txt`): **50/60 assertions**,
   10 FAILs, all genuine product gaps (region not hidden while selected;
   library close focuses the hidden `library-open`).
3. **Harness GREEN after fix** (`harness-green-after-fix.txt`): **60/60**.
4. **New structural test** `tests/test_management_option_b_scope.py`: **7/7**
   (region shape/label/hidden start, containment of heading+buttons+grid,
   installation-wide copy, design-system classes, single region-hidden
   binding inside `renderScopedService`, preserved grid flag, closeLibrary
   focus order, mirror equality).
5. **Curated pytest after fix** (`option-b-scope-after-curated-run-20261214.txt`):
   **10 failed / 119 passed** — failure set identical to the baseline H12
   family; zero new failures. **Population-label correction:** this is a
   *different selected cohort* (119 passed) from the baseline (326 passed); the
   two pass counts are **not a comparable pass-delta**. The defensible
   comparison is the identical 10-test failure set, not the pass-count
   difference.
6. **Management-scope pytest after fix** (`option-b-scope-after-management-run-20261214.txt`):
   **10 failed / 2252 passed / 1 skipped** — failures exactly the H12 family;
   zero new failures across every `tests/test_management_*.py` file.
   **Population-label correction:** "full management" means all
   `tests/test_management_*.py` files — a broader *selected* cohort, **not the
   entire `tests/` suite** (which additionally contains non-management modules
   and the loguru-shadowed files noted below).
7. **VM harnesses after fix**: workspace **66/66**, repair **30/30**, providers
   **58/60**. The 2 provider failures (leave-view cancel issuance, failed
   compensation retry) were verified **pre-existing at HEAD** by running the
   same harness against a clean detached HEAD worktree (`a81bb29b`): identical
   58/60 with the same 2 FAILs. Workspace and repair harnesses also verified
   passing at HEAD (66/66, 30/30).

### Pre-existing environment note (not caused by this change)

Running the entire `tests/` directory under `safe_pytest.py` produces 8
collection errors (`No module named 'loguru._…'; 'loguru' is not a package`)
because `tests/__init__.py` installs a dummy non-package `loguru` into
`sys.modules` before the runtime-log test modules import real loguru
submodules. These files (`test_account_change_review`, `test_independent_preformat`,
`test_runtime_log_*`) are unmodified at HEAD and unaffected by this change;
the curated populations above exclude them, matching the baseline population.

*Gap review (appended 2026-12-14, bounded independent validation):* the
"8 errors" figure above is my observation from a whole-`tests/` run, which is
an **uncanonical population**. The bounded independent reproduction over the
named loguru-shadowed files (`test_account_change_review`,
`test_independent_preformat`, 6 × `test_runtime_log_*`) yields **7 collection
errors**, all "No module named 'loguru._datetime'; 'loguru' is not a package",
guard `[]`. The exact count of 8 was **not reproduced as a population**; the
defensible figure is the 7 named-file errors. The original 8-claim is preserved
above for transparency, with this gap recorded. Classification is unchanged:
existing repo-side harness artifact (dummy-module shadowing in
`tests/__init__.py`), not caused by this change.

## Bounded copy correction (2026-12-14) — response to REJECT

Independent bounded review (`option-b-independent-20261214.md`) REJECTed on a
**copy finding only** (display-scope behavior passed): the new subtitle
"All configured services for this installation." misrepresents actual grid
scope. `servicePresentations()` merges configured services with **runtime-only**
control rows (`desired=None`), which `serviceCard` labels "No saved desired
service. Process-local runtime record retained for review and cleanup." The
reviewer's counterexample (real packaged app.js in VM, synthetic data) proved a
runtime-only record `svc-ghost` renders as a card inside the region whose copy
claims configured-only scope — the label is false.

**Settled truthful copy** (applied to `index.html:56`, src + byte-equal mirror):

> Saved service configuration and retained runtime records for this installation.
> Select a service in the rail for its scoped context.

It states the collection's actual scope (saved configuration **and** retained
runtime records), claims no configured-only completeness, and implies no
observed-listener/snapshot-readiness. The scoped view's installation-wide
separation copy is unchanged. `app.js` is **untouched** by this correction.

**RED→GREEN freeze (actual before/after):**

1. **RED (before HTML change):** updated the structural pin
   `test_collection_copy_distinguishes_installation_wide_from_scoped` to the new
   truth while the markup still carried the old copy → **1 failed / 6 passed**
   (the copy test fails; the other 6 structural pins hold). Evidence
   `copy-fix-red-before-html-change.txt`, guard `[]`.
2. **Copy applied** to src `index.html`, mirror synced (byte-equal).
3. **GREEN (after copy change):** structural test **7/7** (guard `[]`, evidence
   `copy-fix-green-structural.txt`) and scope VM harness **60/60** (evidence
   `copy-fix-green-scope-harness.txt`). Display logic unchanged.

**Counterexample re-run (frozen oracle, read-only — not modified):**
`copy-fix-counterexample-rerun.txt` → **12/15**. All 12 *behavior* assertions
pass (runtime-only `svc-ghost` card still renders, rail-selectable, snapshot-
unavailable scenario intact) — confirming the actual runtime cards **remain**.
The 3 FAILs are exactly the script's frozen *old-copy* assertions (the wording
this correction replaced); their failure is proof the copy changed. Exit 1 is
expected because the script's exit-0 oracle was "old copy present".

**Mirror proof (SHA-256, current):**

| file | src | mirror |
|---|---|---|
| index.html | `E08008FC7E5375B2AC14EF97769AE26B533548B5E38C379E3BA7187341C320C4` | same |
| app.js | `05C4206AD9132C8B9CBAB38B315B688DD3E71DC80A790A1740FB3150EDD50358` | same |

**Bounded scope honored:** only the structural string pin + the one subtitle
line (src+mirror) changed; no all-management/full-suite rerun, no new broad
tests, no review-record/old-capture/oracle edits, no commit/staging, native-22
parked work untouched.

## Evidence dir contents

- `option-b-scope-baseline-run-20261214.txt` — HEAD baseline (10F/326P, cohort A)
- `harness-red-at-head.txt` — harness RED at HEAD (50/60)
- `harness-green-after-fix.txt` — harness GREEN (60/60)
- `option-b-scope-after-curated-run-20261214.txt` — curated pytest after fix (10F/119P, cohort B)
- `option-b-scope-after-management-run-20261214.txt` — management-scope pytest after fix (10F/2252P/1 skip)
- `probe-matches.cjs` — throwaway probe used while fixing the harness selector regex (kept for transparency)
- `copy-fix-red-before-html-change.txt` — copy-correction RED: new truth pin vs old markup (1F/6P, guard `[]`)
- `copy-fix-green-structural.txt` — copy-correction GREEN structural test (7/7, guard `[]`)
- `copy-fix-green-scope-harness.txt` — copy-correction GREEN scope VM harness (60/60)
- `copy-fix-counterexample-rerun.txt` — frozen reviewer counterexample re-run (12/15: behavior intact, old-copy assertions now fail)

## Status

- Single-agent review; independent-agent review and live/qualifier holds remain separate.
- Bounded copy correction applied in response to the REJECT in
  `option-b-independent-20261214.md`; display-scope behavior unchanged. Ready
  for quick independent retest before commit.
- No commit, no staging, no merge. Working tree carries the change for review.