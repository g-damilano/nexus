# Option B workspace vertical slice — build receipt (2026-12-14)

**Status: built and offline-validated; NOT accepted.** This is a bounded build slice
(improved workspace display logic, attachment variant B: object rail + persistent
selected-service context). No whole-Option-B claim, no provider-onboarding claim, no
acceptance-register/status edit, no commit/stage/push/merge, no deployment/network/live
execution. Single-agent review only; no independent-agent review claimed.

## 1. Binding

- HEAD `48d6feb68dc4ceebe0893faa6c4be277f9e341d4`, branch `feature/web-control-centre-v01`.
  All changes are uncommitted and unstaged against that HEAD. The primary checkout was
  never disturbed by the baseline replay (section 4).
- Baseline replay worktree (kept for re-verification): `C:\Users\giaco\AppData\Local\Temp\opencode\nexus-optionb-baseline-20261214`,
  detached at the same HEAD, git-clean.

## 2. What was built (source diff)

Six tracked files, 558 insertions / 226 deletions (both trees, byte-equal):

- `src/nexus/management/static/index.html` (+ mirror): `<nav id="object-rail">` inside the
  workspace before `#control`; `<section id="control-service">` (title `h2#control-service-title`
  `tabindex="-1"`, live-region `#control-service-context`, `#control-service-clear`
  "Back to overview", `#control-service-body`) between `#control-overview` and `#editor`;
  explicit installation-wide-vs-service-context labelling. `mode-nav` ids and editor step
  ordering (`1 · Choose endpoints` < `2 · Local listener` < `3 · Review and save`) preserved.
- `src/nexus/management/static/app.js` (+ mirror):
  - `workspaceSelection` state; `selectionKeys` binds identity per the existing uniqueness
    rule — `saved|<service_id>`, `runtime|<service_id>` for runtime-only objects (never mapped
    to a saved config), `legacy|<port>` only while the anonymous port is unique, `null`
    (disabled rail entry, "identity ambiguous", no-op action) for duplicate ports.
  - `renderObjectRail` generates entries only from real `servicePresentations()` joined data
    (no static fixture data, no product hardcodes); global entries reuse the existing
    `openEditor`/`openSettings`/`openLibrary`/`showMode("status")` renderers.
  - `renderScopedService` presents ONE scoped detail via the same extracted `serviceCard`
    builder used by the overview (no duplicate renderer, no second source of truth); the
    overview grid stays populated but hidden while a selection is active; reason ids are
    isolated with the `scoped-control-reason-` prefix; removal is stated explicitly ("The
    selected service is no longer available or its identity is no longer unique. Nothing was
    selected automatically.") with no auto-reselection; open-details state and focus restore
    through `data-presentation-key`.
  - `selectWorkspaceObject` guards `busy || !session`; selection focuses the scoped title.
  - Real bug fixed: `signedOut()` now clears `workspaceSelection` and re-renders the rail and
    scoped section, so no stale session-derived entries survive sign-out.
  - `serviceCard` and `installationControlReasons` were extracted from existing code and
    shared; `servicePresentations`, `controlBlocker` and `requestControl` bodies are
    byte-identical to HEAD (verified in section 4).
- `src/nexus/management/static/style.css` (+ mirror): `.nx-object-rail` chip strip using
  canonical tokens only (`--nx-space-*`, `--nx-navy`, `--nx-surface`), `min-height:var(--nx-control)`
  (44px), `aria-current="true"` selection state, `@media (max-width:720px)` collapse to a
  single scrollable strip preserving DOM/keyboard order and current selection.
- Asset set remains exactly `{index.html, app.js, style.css, tokens.css, components.css,
  nexus-mark.svg, icons.svg}`; `api()` unchanged (session header, incarnation-v1 protocol
  header, 401 `session === sentSession` binding).

## 3. Final mirror hashes (SHA-256, byte-equal pairs)

| Asset | src/nexus/management/static | nexus/management/static |
|---|---|---|
| app.js | `5330EBE23B63FDBBE906A019485E34D638A1B335F2C3C82DBF264A048FE251153` | same |
| index.html | `D5B086CCB599D5863CD10019826D9F0483AE0A7FB6160737BE9C7A756944D5D0` | same |
| style.css | `8E65383587117CBE902B6283A10CDA3DE2B423B08EEF4D17E8FA56697140F345` | same |

## 4. Validation (fresh replay, not carried results)

Invocation: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe` (3.12.10),
`-B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin`, guard active.

**Population definition (self-contained):** the 15 tracked test files that consume the
static surface (a02_projection, batch_composition, batch_import_ui, batch_retention,
composition, endpoint_workspace, import_target_fence, library_workspace, packaging, server,
status_workspace, visual_contract, workspace, inventory_review_ui_contract,
runtime_log_ui_contract) plus the new `tests/test_management_option_b_workspace.py`.

- **Baseline** (detached worktree @ HEAD, 15 files): **7 failed / 279 passed**, guard `[]`,
  exit 1 — exactly the known 7-node AMBIGUOUS-H12 sealed-pin family
  (`a02[app.js]`, `a02[index.html]`, `batch_composition[parent-app.js]`,
  `[parent-index.html]`, `[batch-app.js]`, `[batch-index.html]`, `test_all_94_…`).
  Capture: `option-b-workspace-baseline-run-20261214.txt`.
- **Current** (primary checkout, 16 files): **10 failed / 294 passed**, guard `[]`, exit 1.
  Capture: `option-b-workspace-current-run-20261214.txt`.
- **Delta:** +3 failures, all H12-family sealed-pin drift caused by the mandated
  `style.css` edit: `a02[style.css]`, `batch_composition[parent-style.css]`,
  `batch_composition[batch-style.css]`. +18 passes = the new contract file. The baseline
  7 nodes are unchanged. **No refreeze, no oracle weakening, no skip waiver.** H12 stays HOLD.
- **Pin-slice integrity:** an intermediate current run showed 11F/293P including a new
  `test_management_composition.py::test_stage02_preserves_baseline_authority_function[servicePresentations…]`
  failure. Diagnosis: the extracted `installationControlReasons` had been inserted between
  `servicePresentations` and `renderServices`, polluting the hashed slice (the
  `servicePresentations` body itself was unchanged). Fix: relocated the new function to
  immediately **before** `servicePresentations`; the oracle test was not touched. Re-verified:
  `servicePresentations`, `controlBlocker`, `requestControl` slices are byte-equal to both
  HEAD and their pinned hashes; `node --check` exit 0; rerun gives the 10F/294P above.
- **New contracts:** `tests/test_management_option_b_workspace.py` — 18 in-process
  structural contracts (mirror equality, asset set, rail/scoped id+aria contracts, editor
  step order, asset-reference closure, function presence, selection-identity rule, explicit
  removal, busy/session guard, no `innerHTML`, no fixture hardcodes, unchanged `api()`
  surface, token-only rail styling, 720px collapse). Standalone run: 18 passed, guard `[]`.
  In-process only because `safe_pytest.py` blocks `subprocess.Popen` (repo precedent:
  in-process-only test execution under the guard).

## 5. Behavioral harness (offline, direct node run)

`docs/web-control-centre/option-b-workspace-harness-20261214.js` — full-file `vm` evaluation
of the real `app.js` against a stub DOM and fixture routes, driven through the real boot path
(`api("/api/auth")` → session → `api("/api/session")` → `openWorkspace()` → `refresh()`).
Node v24.22.3. **Result: 63/63 assertions passed, exit 0.** Capture:
`option-b-workspace-harness-result-20261214.txt`. Coverage includes: rail generation from
joined data; saved/runtime/legacy-unique selection keys; duplicate-port entries disabled and
inert; scoped card rendered by the same builder as the overview (text-equal), overview hidden
but retained; context labelling; focus management; explicit removal with no auto-select;
degraded evidence path genuinely bound (admission-active live event → amber state +
"Inspect service status", never green); Start/Stop action binding; runtime-only object shows
"No saved desired service" with Start blocked; provider setup 404 handled gracefully;
library/status routing; **stale 401** (session switch lands mid-flight → no sign-out of the
newer session) vs **fresh 401** (sign-out, unchanged semantics); busy guard.

## 6. Limitations (stated exactly)

- **H9 in-browser qualification gap is absolute:** no browser, container, live or rendered
  run was performed. The harness validates logic contracts offline; it does not certify
  rendered pixels, accessibility, responsiveness, or real-browser keyboard/focus behavior.
  The 720px collapse, 44px targets and 320px/no-overflow claims are CSS-contract level only.
- Provider rail entry reuses the real `openSettings`/`renderProviderSetup` path; a full
  provider list/detail is NOT completed. Catalogue-unavailable/verifier-held state is
  unchanged; no fiction; manual-import fallback and password-first state retained.
- Dirty-editor capture/resume/back-origin, provider epoch and session-bound 401 semantics are
  preserved in code and exercised in the harness's session-binding cases, but not
  browser-qualified.
- Runtime-only/ambiguous identity semantics are validated offline against fixtures; live
  runtime binding behavior is not re-qualified here.
- H12 sealed-pin HOLD remains; the three new drift nodes are recorded, not resolved.
- Untracked native files (`native-replace-*` docs/evidence, `scripts/management_native_replace_transaction.py`,
  `tests/test_management_native_replace_transaction.py`) were not touched.
- No acceptance-register or CURRENT-STATUS edit at build stage; no Q01/G17 closure claimed.

## 7. Evidence

- `option-b-workspace-baseline-run-20261214.txt` — baseline population capture (7F/279P, guard []).
- `option-b-workspace-current-run-20261214.txt` — current population capture (10F/294P, guard []).
- `option-b-workspace-harness-20261214.js` — the behavioral harness source.
- `option-b-workspace-harness-result-20261214.txt` — 63/63 pass capture.
- `tests/test_management_option_b_workspace.py` — 18 structural contracts (new; untracked
  and unstaged, per the no-commit constraint).

All six files above are untracked (`git status --short` → `??`); the index is empty
(`git diff --cached --stat` produces no output); HEAD remains `48d6feb6` with the three
source/mirror asset pairs modified but unstaged.

## 8. Erratum (appended 2026-12-14, versioned — sealed lines above are NOT rewritten)

**E1 — line-60 app.js hash transcription error.** Section 3 line 60 records the pre-repair
app.js SHA-256 as a 65-hex-char string: `5330EBE23B63FDBBE906A019485E34D638A1B335F2C3C82DBF264A048FE251153`.
The measured value (sealed capture `evidence/option-b-workspace-independent-20261214/hashes.txt`
lines 11–12, both trees) is 64 hex chars: `5330EBE23B63FDBBE906A019485E34D638A1B335F2C3C82DBF264A048FE25153`.
The discrepancy is a single extra `1` in the tail (`…48FE251153` vs `…48FE25153`) — a
transcription error in the receipt, not a measurement disagreement. The sealed capture is
authoritative; the receipt line is left as-is per the no-rewrite constraint and corrected
only by this erratum. The pre-repair hash is historical (app.js was subsequently modified by
the F1/F2/F3 repair); the current post-repair hash is recorded in the repair receipt.
