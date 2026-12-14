# Option B provider list/detail workspace slice — build receipt (2026-12-14)

**Status: built and offline-validated; NOT accepted.** This is a bounded build slice: the
provider list/detail view becomes a first-class control workspace (`controlView ===
"providers"`) with the settings dialog slimmed to global items only. No whole-Option-B
claim, no provider-onboarding or live-VPN claim, no acceptance-register/status edit, no
commit/stage/push/merge, no deployment/network/Docker/live execution. Single-agent review
only; no independent-agent review claimed. Independent re-test is the next authority.

## 1. Binding

- HEAD `f07d1bfef2436f5bd1bafed4cbb6512790beca64`, branch `feature/web-control-centre-v01`.
- All changes uncommitted and unstaged against that HEAD (`git diff --cached --stat` empty).
- Write scope: six tracked files modified (both static trees byte-equal, the workspace test,
  the workspace harness) plus new untracked artifacts (providers harness + capture, providers
  structural test, population capture, this receipt).
- Untracked concurrent work NOT touched: `native-replace-*` docs/evidence,
  `scripts/management_native_replace_transaction.py`,
  `tests/test_management_native_replace_transaction.py`,
  `evidence/option-b-workspace-independent-retest-20261214/probe-debug.js`.

## 2. What was built (source diff)

Tracked diff: 341 insertions / 144 deletions across the six files below (both trees
identical; `style.css` untouched in this slice).

- `src/nexus/management/static/index.html` (+ mirror):
  - New `<section id="providers">` between `#control-service` and `#editor` inside the
    workspace: pane header stating the boundary ("Global settings stay in Settings; nothing
    here starts, applies or verifies a VPN automatically"), `#providers-library` and
    `#provider-refresh` buttons, `#provider-scope` live note, `#provider-list` rail,
    `#provider-select` select, and `#provider-setup-panel` (title, library version line,
    `#provider-phase` live region, step-1 credentials fieldset with `autocomplete="off"`
    bounded inputs, an explicit disclosure note, steps 2/3 plus cancel shipped `disabled`,
    `#provider-result` live region).
  - Settings dialog slimmed to global items only: import, accounts, sessions, close, the
    "Automatic provider-specific retrieval is not available yet" note, and a pointer that
    provider library setup is a workspace view. No provider-setup ids remain in the dialog.
- `src/nexus/management/static/app.js` (+ mirror):
  - State: `providerViewEpoch`, `providersViewActive`, `providerProjection`,
    `providerPending`/`providerUncertain` per-provider sets.
  - `providerIdentityCounts()`; `openProviders()` (epoch++, load, focus title);
    `closeProviderView()` (epoch++, projection null, form/list/result cleared; one explicit
    cancel for a cancellable selected row; failed compensation reported — "Provider
    cancellation is unconfirmed. Reopen the providers view to reconcile; no automatic retry
    was sent." — never retried).
  - `renderProviderList()` renders rail entries through the shared `railButton` builder;
    duplicate ids are ambiguous: disabled entries, "Provider identity ambiguous — duplicate
    provider id; disabled" title, never selected.
  - `selectProvider()`/`#provider-select` change handler: ambiguous or removed ids are never
    auto-selected ("Removed or ambiguous selection is never auto-replaced.").
  - `loadProviderSetup()`: epoch + request + session fences; evidence gate
    (`runtime_applied !== false` or scope outside `{synthetic, unavailable}` throws
    "Provider setup evidence is unavailable."); empty catalogue states "No distributable
    provider libraries are available. A compatible library and qualified sample verifier are
    required."; refresh never steals a non-unique selection.
  - `providerOperation()`: per-provider pending blocks non-cancel operations for that
    provider only; uncertain outcome blocks every new non-cancel operation; sample/complete
    honour rendered button gating; every POST carries `expected_revision`; a late success
    after the view closed cancels the row once (no retry loop); errors mark uncertainty with
    explicit non-retrying messages.
  - `PROVIDER_PHASE_LABELS` (18 phases) + `providerPhaseText()`; the verified-sample label
    states the simulation ceiling ("Sample verification succeeded in simulation only.").
  - Rail: `railButton("Providers", openProviders, …)` with `data-presentation-key =
    "providers"`; `renderWorkspace()` routes every leave through `closeProviderView()`.
  - `signedOut()` clears the entire provider surface (epoch++, projection/pending/uncertain,
    view flag, pane hidden, list/select/form/panel/result reset).
  - Library round trip: `openLibrary("providers")` shows "Back to providers";
    `closeLibrary()` with `libraryOrigin === "providers"` reloads through the gated
    `openProviders()` path.
  - Settings-dialog close no longer touches provider state; provider event wiring is
    complete (select change, refresh, library, submit with synchronous form clear before
    dispatch, test, complete, cancel). No `innerHTML` anywhere in `app.js` (pinned).
- `tests/test_management_option_b_workspace.py`: +3 contracts pinning the providers rail
  entry (21 tests total).
- `docs/web-control-centre/option-b-workspace-harness-20261214.js`: +3 assertions for the
  rail entry and workspace routing (66 total).

## 3. Final mirror hashes (SHA-256, byte-equal pairs)

| Asset | src/nexus/management/static | nexus/management/static |
|---|---|---|
| app.js | `6557164FDFD94B1F02AF2A45BCDB0A3519B01B7A95927C95A2B987FC6B49435A` | same |
| index.html | `3ACB53B55A9A3A927BF2D80B19F8E85E4472F0AB36347B27E0E5DA7B0A2F86B9` | same |
| style.css | `8E65383587117CBE902B6283A10CDA3DE2B423B08EEF4D17E8FA56697140F345` (unchanged this slice) | same |

## 4. Population verification (fresh run, not carried results)

Invocation: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe` (3.12.10),
`-B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin`, over the same 15
static-consuming baseline files as the workspace receipt plus
`tests/test_management_option_b_workspace.py` and the new
`tests/test_management_option_b_providers.py` (17 files).

- **Result: 10 failed / 316 passed, exit 1, guard `[]`.** Capture:
  `option-b-providers-population-run-20261214.txt`.
- The 10 failed nodes are **exactly** the known H12 baseline set recorded at this HEAD:
  `a02_projection[app.js]`, `[index.html]`, `[style.css]`;
  `batch_composition[parent-app.js]`, `[parent-index.html]`, `[parent-style.css]`,
  `[batch-app.js]`, `[batch-index.html]`, `[batch-style.css]`; and
  `test_all_94_composed_package_members_and_mirrors_are_closed`.
  **No new failure families; no refreeze; no oracle weakened; H12 sealed-pin HOLD stays.**
- `test_all_94_…` fails on inventory extras (pre-existing `__pycache__` `.pyc` files plus
  the tracked `src/nexus/providers/public_data.py`, committed at `9f347460`, absent from the
  94-member proof record) — the same already-RED condition as the recorded baseline; this
  slice adds no package member.
- Pass delta vs the recorded 10F/294P current run: +22 = +3 workspace-test contracts and
  +19 new provider structural contracts. Standalone run of the two contract files:
  **40 passed**, guard `[]`, exit 0.

## 5. Behavioral harness (offline, direct node run)

`docs/web-control-centre/option-b-providers-harness-20261214.js` — full-file `vm`
evaluation of the real packaged `src/nexus/management/static/app.js` with a stub DOM and
exact-route fetch stubs; drives the real boot path and the real `api()`/`refresh()`/
renderer chain. All provider snapshots are synthetic fixtures in the harness file only; no
network, no real provider, no credential persistence. Node v24.22.3.

- **Result: 60/60 assertions passed, exit 0.** Capture:
  `option-b-providers-harness-run-20261214.txt`. Coverage: empty-catalogue all-blocked
  state and its scope text; staging (form cleared synchronously before dispatch,
  `expected_revision` carried); hold/pending gating; stale-epoch fence (late load ignored);
  session fence (sign-out mid-flight clears the surface, late 401 does not sign out a newer
  session); removal and duplicate-id selection hygiene (never auto-selected, ambiguous
  entries disabled); refresh reconciliation (no selection steal, evidence-gate failure
  path); library round trip ("Back to providers" reloads through the gated path); leave
  compensation (one cancel, failed compensation reported once, never retried); late success
  after close cancels once; sign-out reset.
- Re-verified unchanged gates: workspace harness **66/66, exit 0**; repair harness
  **30/30 gate assertions, 0 failures, exit 0, MODE: current (post-repair)**. F1/F2/F3
  repair gates stay green.

## 6. Limitations (stated exactly)

- **H9 in-browser qualification gap is absolute:** no browser, rendered, container or live
  execution was performed. Harness and structural tests are offline logic contracts only.
- The shipped catalogue is empty and the verifier is unavailable: every provider action is
  blocked by design ("No distributable provider libraries are available…"). No provider
  onboarding, library import or real-verification behavior was exercised beyond synthetic
  fixtures; no fiction of verified provider state.
- Simulation-scope labelling is asserted in code contracts and harness text, not visually
  qualified.
- H12 sealed-pin HOLD remains: the 10 RED nodes are recorded, not resolved.
- Single-agent review only; no independent re-test claimed, no method certification, no
  human acceptance by inference.
- No acceptance-register or CURRENT-STATUS edit at build stage; deployment/live and
  native-method holds remain separate and untouched.

## 7. Evidence

- `option-b-providers-harness-20261214.js` — the 60-assertion behavioral harness (new).
- `option-b-providers-harness-run-20261214.txt` — 60/60 pass capture, exit 0.
- `option-b-providers-population-run-20261214.txt` — 17-file population capture,
  10F/316P, guard `[]`, exit 1.
- `tests/test_management_option_b_providers.py` — 19 structural contracts (new).
- `tests/test_management_option_b_workspace.py` — updated (+3 contracts, 21 total).
- `option-b-workspace-harness-20261214.js` — updated (+3 assertions, 66 total; re-run green).

All new artifacts are untracked (`git status --short` → `??`); the index is empty; HEAD
remains `f07d1bfe` with the six tracked files modified but unstaged.