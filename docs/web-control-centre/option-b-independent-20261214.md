# Option B scope change — independent bounded validation (2026-12-14)

## Verdict

**REJECT — bounded copy finding** (display-scope behavior itself passes; the
new collection subtitle misrepresents actual scope). Single-agent independent
review, offline only (VM harnesses, no browser, no network, no service).

- HEAD validated: `a81bb29b700e44f3b20f759840514875` ("feat(ui): add provider
  list and detail workspace"), with the producer's uncommitted working-tree
  change (4 static files, 24 insertions / 2 deletions) exactly as described in
  `option-b-scope-receipt-20261214.md`.
- Write scope of this validation: NEW
  `docs/web-control-centre/option-b-independent-20261214.md` and NEW
  `docs/web-control-centre/evidence/option-b-independent-20261214/` only.
  No source/test/old-record/status edits, no commit, no staging. Native-22
  parked work and all other untracked producer files untouched.

## Reproduced native counts, guards, hashes

| Check | Result | Guard |
|---|---|---|
| NEW structural test `tests/test_management_option_b_scope.py` | **7/7 passed** | `[]` (safe_pytest offline guard) |
| Scope VM harness `option-b-scope-harness-20261214.js` at current tree | **60/60**, exit 0 | n/a (node) |
| Workspace harness `option-b-workspace-harness-20261214.js` | **66/66** | n/a |
| Workspace repair harness `option-b-workspace-repair-harness-20261214.js` | **30/30, failures: 0** | n/a |
| Providers harness `option-b-providers-harness-20261214.js` | **58/60**, exit 1 — 2 FAILs ("leaving the view issues exactly one cancel…", "failed compensation is never retried") identical to frozen prior evidence; qualified pre-existing stale-cumulative cancel-count assertions (`option-b-providers-marker-owner-receipt-20261214.md` lines 131–132; `evidence/option-b-providers-final-independent-20261214/frozen-providers-harness-run.txt` lines 55, 58). Not caused by this change. | n/a |
| H12 family reproduction at current tree (`test_management_a02_projection.py` + `test_management_batch_composition.py` + scope test) | **10 failed / 53 passed** — H12 static-pin family stays RED, no refreeze | `[]` |
| Baseline vs after-fix failure sets (evidence files, programmatic comparison) | **identical: True** (same 10 test ids) | n/a |

Mirror equality (SHA-256, recomputed; match the producer receipt exactly):

- `index.html` (src and mirror): `337315DD6F0C5DDEE69454C8B65510B22E819F5B60CB8D9803FB4088990E149C`
- `app.js` (src and mirror): `05C4206AD9132C8B9CBAB38B315B688DD3E71DC80A790A1740FB3150EDD50358`

Diff scope verified: only the 4 static files differ from HEAD; API/backend/
control authority and sealed functions unchanged. Behavior coverage in the
60/60 harness includes: collection hidden iff non-null selection (including
removed-selection warning state and ambiguous entries), overview list+heading
with no hidden-button focus, providers/editor/library/status modes with no
scope bleed, refresh with dirty draft, clear/Overview restoration, sign-out
clearing selection and resetting collection display state (legacy stable),
and empty-state honesty. `aria-labelledby="services-collection-title"` target
id is unique (single occurrence; structural parser reports no duplicate ids).

## COPY FINDING (bounded) — new subtitle misrepresents actual scope

**Locator:** `src/nexus/management/static/index.html:56` and byte-equal mirror
`nexus/management/static/index.html:56` — the new subtitle
"All configured services for this installation."; pinned misleading by
`tests/test_management_option_b_scope.py:122`.

**Baseline comparison:** at HEAD the heading was plain `<h2>Your services</h2>`
with **no scope claim** (`git show HEAD:src/nexus/management/static/index.html`).
The configured-only claim is newly introduced by this change.

**Actual scope of the collection:** `servicePresentations()`
(`src/nexus/management/static/app.js:1406–1411`) merges configured snapshot
services **with runtime-only control rows** (`runtimeOnly: true`), rendered by
`serviceCard` with the explicit label "No saved desired service. Process-local
runtime record retained for review and cleanup." (`app.js:1520`). Backend
reachability is not theoretical: `src/nexus/management/service_control.py:119`
iterates `set(configured ids) | set(runtime record ids)` and emits rows with
`desired=None` for runtime records lacking a saved service; the workspace
harness already pins the `runtime|<id>` selection key
(`tests/test_management_option_b_workspace.py:138`).

**Counterexample (evidence, real packaged app.js in VM, synthetic data only):**
`evidence/option-b-independent-20261214/counterexample-runtime-only-copy.js`,
run output `counterexample-runtime-only-copy-run.txt` — **15/15 assertions**:

- Scenario A (healthy configuration + one runtime-only record `svc-ghost`):
  the grid renders a card labeled "No saved desired service" **inside the
  region whose copy claims "All configured services for this installation"**;
  the rail presents `svc-ghost` as a selectable service.
- Scenario B (`/api/configuration` unavailable while runtime records remain):
  runtime summary states "Saved configuration is unavailable", the grid still
  renders the runtime-only record, and the copy still claims "All configured
  services".

**Conclusion:** yes — the new label misrepresents actual scope. The collection
is not configured-only; it also contains runtime-only legacy objects that the
UI itself labels as having no saved desired service.

**Bounded fix (for the producer; not applied here):** reword the subtitle at
`index.html:56` (both src and mirror) so it does not claim configured-only —
e.g. "Saved configuration and retained runtime records for this installation.
Select a service in the rail for its scoped context." — and update the
structural pin at `tests/test_management_option_b_scope.py:122` to the corrected
copy. No display-unit/behavior logic change is required (all behavioral pins
pass). Keep the scoped-view installation-wide separation copy unchanged.

## Observation — pytest population mismatch in the producer receipt

The producer receipt describes both runs as the same "curated population", but
the evidence reports different sizes: baseline **10 failed / 326 passed** vs
after-fix curated **10 failed / 119 passed**. The 10-failure sets are identical
(verified programmatically from the two evidence files), and the producer's
full management run (10F/2252P/1 skipped, evidence file present) is a broader
comparator; per packet, no full-management/full-suite repetition was performed
here. The population-size mismatch is recorded as a receipt-accuracy gap: the
two runs are not the same population, so "zero new failures" rests on the
identical failure set plus the broader management-run evidence, not on a
matched-population pair.

## loguru collection errors — classification (bounded, no broad rerun)

Mechanism verified in-repo: `tests/__init__.py:31–33` installs a dummy
non-package `loguru` into `sys.modules`, shadowing real loguru for modules that
import `loguru._…`. `tests/__init__.py` is unmodified since `4e43b487`
("Codex init") — pre-existing, unrelated to this change. Bounded
`--collect-only` reproduction over the 8 named files
(`test_account_change_review`, `test_independent_preformat`, 6 ×
`test_runtime_log_*`): **7 collection errors**, all
"No module named 'loguru._datetime'; 'loguru' is not a package", guard `[]`.

Classification: **existing repo-side harness artifact** (dummy-module shadowing),
not environment-qualification-dependent and not caused by this change. The
producer's whole-`tests/` run reporting 8 errors is an uncanonical population;
the exact count of 8 was not reproduced as a population (bounded reproduction
yields 7 over the named files) — recorded as a gap, no broad rerun performed.
These modules are excluded from the curated populations, matching the baseline
population.

## Privacy

All evidence uses synthetic-only fixtures (svc-alpha/svc-beta/
svc-ghost, 10.20.0.x addresses, `sess-fixture`, csrf-fixture). No real
conversation content, logs, credentials, or private-repository material in any
artifact from this validation. No duplicate hundred-file campaign: one probe,
one run output, this receipt.

## Status

- Single-agent independent review; distinct from the producer's single-agent
  review. Independent-agent review, live/browser qualification, and Option B
  acceptance remain separate holds.
- No commit, no staging, no merge; nothing committed or registered edited.
- REJECT is bounded to the copy finding above; the display-scope behavior
  (one display unit, focus safety, removed/ambiguous handling) is validated
  and needs no change.