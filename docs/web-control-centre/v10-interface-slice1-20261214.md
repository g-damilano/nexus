# V10 interface slice 1 — production nav/shell (2026-12-14)

Scope: V10 responsive production navigation shell wired to existing workflows
(no static mocks). Baseline was run and saved BEFORE any edit. No commit/stage/
push performed (not authorized). H9 STOP honoured: no browser/DOM engine, no
network, no Docker/SSH/live anything; everything below is in-process, offline.

## What changed

| File | Change |
| --- | --- |
| `src/nexus/management/static/index.html` | V10 rail `<nav id="workspace-nav">` (brand, Workspace group: Control/Services/Providers/Activity/Settings, Public group: `#nav-public-status`), `#nav-menu-toggle` (Menu, `aria-expanded`/`aria-controls`), `#nav-menu-close` (Close) in the appbar. Legacy `#mode-nav`, `#control-tab`, `#status-tab`, `#settings-open`, `#advanced-toggle` untouched (pinned contracts preserved). |
| `src/nexus/management/static/app.js` | Presentation-only nav wiring: `nav-control` → `showMode("control", true)` (same semantics as `#control-tab`); `nav-services` → control overview + saved/runtime collection focus, or selected-service context focus when scoped (selection keys, drafts, CAS untouched); `nav-providers` → existing `openProviders()` (cancellation/secret erasure retained); `nav-activity` → `showMode("status", true)` (authenticated `#status` section, not public data); `nav-settings` → existing `openSettings()` dialog. `renderWorkspaceNav()` mirrors active state (`aria-current="page"`; Settings never current — it is a dialog trigger). Disclosure: Menu toggle opens (focus → first item), Escape/Close close with focus return to Menu; closed rail is `display:none` at narrow widths (nothing focusable inside). Rail and Menu button are session-bound (hidden on sign-out, `resetWorkspaceNav()` in `signedOut`, shown by `openWorkspace`). Public link href `/status` (real login-free server route with HTML content negotiation) is assigned in `openWorkspace`, not in markup, because the static asset contract only allows `#…`/packaged asset paths in `index.html` hrefs. **No nav interaction issues any HTTP request** (no `api()`/`fetch()` in the wiring; harness proves zero non-GET calls across all nav clicks). |
| `src/nexus/management/static/style.css` | V10 composition: 212px sticky navy rail (`grid-template-columns:212px minmax(0,1fr)` — composition-local literal; tokens.css is a pinned blob, out of slice scope), canonical tokens only (`--nx-navy`, `--nx-surface`, `--nx-teal`, `--nx-selected`, `--nx-control` 44px item height, `--nx-radius-sm`, spacing/type tokens), active inset border via `box-shadow:inset 3px 0 var(--nx-selected)`, no raw hex, no token redefinition. Legacy `#mode-nav` consolidated visually (`.nx #mode-nav {display:none}`) while its DOM/aria contracts remain. Narrow viewport (≤720px, rules merged into the existing final 720px block so the rail-collapse contract still holds): single column, rail becomes a Menu disclosure; closed rail `display:none!important`. |
| `nexus/management/static/*` | Byte-identical mirror of the three files (SHA-256 equality verified). |
| `tests/test_management_v10_navigation.py` | NEW structural contracts: rail/disclosure markup, separate real public link, legacy compatibility anchors, presentation-only wiring (no mutations, no selection/draft/CAS writes), session binding, token-only responsive CSS, no preview/demo chrome, sprite href validity. |
| `docs/web-control-centre/option-b-workspace-harness-20261214.js` | EXTENDED only: window listeners now recorded (previously discarded; no existing assertion fired a window listener) + section 9b with 29 new nav assertions. No assertion weakened or removed. |

## Nav mapping (protected requirements)

- Control → existing controls, sub-view context preserved (`showMode("control", true)`).
- Services → saved/runtime collection + existing selected-service context; never clears/rebinds selection (harness-asserted).
- Providers → `openProviders()`; settings dialog NOT opened; cancellation compensation intact (existing section 6 assertions still pass).
- Activity → authenticated `#status` (Service status + history), not public data.
- Settings → existing settings dialog; `settingsReturnMode` semantics unchanged.
- Public status → separate link to `/status` (real route, `server.py` router; HTML content negotiation for browser navigation). Public-status HTML polish is a NEXT packet.
- Library/account/import/advanced logs remain reachable through existing controls; `#control`/`#status` anchors unchanged.

## Results (before/after, native exits captured before the pipeline)

| Run | Population | Result | Native exit |
| --- | --- | --- | --- |
| Guard self-check (baseline) | `scripts/safe_pytest.py` offline guard | passed | 0 (`guard-check-baseline.txt`) |
| Pytest baseline | 6 workspace test files | **190 passed** | 0 (`pytest-baseline.txt`) |
| Harness baseline | `option-b-workspace-harness-20261214.js` | **66/66** | 0 (`harness-baseline.txt`) |
| Pytest after | same 6 files + `test_management_visual_contract.py` + NEW `test_management_v10_navigation.py` | **216 passed** (190 baseline population unchanged; +17 visual-contract, +9 new nav contracts) | 0 (`pytest-after.txt`, `PYTEST_EXIT=0`) |
| Harness after | same harness | **95/95** (66 baseline + 29 new nav assertions) | 0 (`harness-after.txt`, `HARNESS_EXIT=0`) |

- Offline guard blocked events: `[]` in both pytest runs.
- All runs: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts/safe_pytest.py` (3.12.10) and `node` (24.22.3).
- Mirror equality: SHA-256 of `src/nexus/management/static/{index.html,app.js,style.css}` equals `nexus/management/static/` counterparts (verified; also asserted by `test_slice_files_mirror_identically`).

## Slice diff

- Scoped diff artifact: `docs/web-control-centre/evidence/v10-interface-slice1-20261214/v10-nav-slice1.diff`
  (this slice's files only: 3 static files × 2 mirrors + harness; 61 KB).
- `git hash-object` of the diff: **`1d1c4a83e8bfbcdb2188a069b69968cfc4a3aba3`**
- Diffstat: harness +64/−? ; app.js +87; index.html +23; style.css +28 (per mirror).

## Holds and open items (no inference of closure)

- Structural/in-process coverage only. No browser render, keyboard, zoom,
  contrast or responsive qualification (H9 STOP; rendered replay is parent-owned).
- Next mandatory step: independent-agent review before checkpoint. No H9/H12
  closure, no visual acceptance, no method certification.
- Native procedure authority unresolved; private orchestration pin recovered
  read-only earlier; no private source, credentials or raw conversation evidence
  published here.
- Pre-existing dirty logs (`nexus_debug.log`, `nexus_info.log`) and other
  working-tree work (server.py native-replace packet, v10-public-status-html
  packet) were preserved untouched and are NOT part of this slice's diff.
- Public-status HTML polish and service-tabs/editor recomposition: NEXT packets.

## Coordinator-review repair (same working tree, appended 2026-12-14)

Four issues found in review were repaired in the working tree only (no
commit/stage/push; H9 still honoured; pinned blobs and the native-replace /
public-status packets untouched).

### Issues and repairs

1. **Signed-out shell layout + brand-at-login.** The hidden rail left the main
   column as a 212px slot and the login screen lost the brand. Repaired in
   `style.css` (V10 block): `.nx-v10-shell:has(> .nx-v10-rail[hidden])
   {grid-template-columns:minmax(0,1fr)}` — keyed only on the real `[hidden]`
   DOM state, never a JS class or second mode; `.nx .nx-v10-brand-appbar
   {display:none}` + `:has(> .nx-v10-rail[hidden]) … {display:flex}`. New
   appbar brand element in `index.html` reuses the canonical `.nx-brand`
   component and the real `/nexus-mark.svg`; the rail keeps its own brand.
   `index.html` is not a pinned blob, so the markup addition is in scope; the
   style.css token-redefinition pin is respected (no `--nx-*` redefinitions).
2. **Explicit presentation destination for Control/Services routing.**
   `aria-current` followed `workspaceSelection`, so Control could not be
   current while a selection existed and Services had no destination state.
   Repaired: `navDestination` ("control" | "services") declared once, set by
   nav clicks and by `selectWorkspaceObject(key)` (a real selection routes to
   Services; an explicit clear returns to Control); `renderWorkspaceNav()`
   derives active state from the destination, never the selection. Selection
   semantics unchanged (scoped-vs-collection rendering still keys on
   `workspaceSelection`; nav never rebinds it). `navDestination` and
   `settingsNavOrigin` are session-bound (reset in `signedOut`).
3. **Busy guards + honest mutation claim.** All page-change nav handlers
   (`nav-control`, `nav-services`, `nav-providers`, `nav-activity`,
   `nav-settings`) now refuse while busy (`if (busy || !session) return;`);
   the disclosure Close stays available while busy (not a page change). The
   slice-1 line "No nav interaction issues any HTTP request" is corrected to
   the honest claim, now stated in the app.js nav comment: nav interactions
   issue **zero unintended MUTATING requests** of their own; the only
   requests they can cause are the reused views' existing GET evidence loads
   (`openProviders` → `/api/provider-setup`) and the providers view's
   existing single cancellation compensation on leave — pre-existing
   semantics, never a new mutation, never retried. Harness asserts
   `navWrites() === 0` (non-GET count) plus the intended GET load.
4. **Settings-dialog focus origin on mobile.** Closing settings restored
   focus to `#settings-open` unconditionally; opened from the narrow-viewport
   disclosure the rail item is hidden, so focus could land on a hidden
   element or skip the visible origin. Repaired: `nav-settings` records
   `settingsNavOrigin` from the disclosure state BEFORE the rail closes
   (Menu button when disclosed, rail item on wide viewport); the dialog close
   handler restores focus only to a still-visible origin and falls back to
   the always-visible appbar `#settings-open` otherwise. Origin is consumed
   once and cleared on sign-out.

### Harness stub note (faithful-DOM repair, no assertion weakened)

The stub's `dialog.close()` now dispatches the `close` event like the real
DOM, so the app's settings close-focus handler runs in-process. The settings
dialog is the only close listener in the app; every pre-existing assertion
(95/95 slice-1 population) still passes unchanged.

### Results (after repair; native exits captured)

| Run | Population | Result | Native exit |
| --- | --- | --- | --- |
| Pytest after repair | same 8 files as slice-1 after | **220 passed** (216 slice-1 + 4 new repair contracts) | 0 (`pytest-after-repair.txt`) |
| Harness after repair | same harness | **121/121** (95 slice-1 + 26 new repair assertions: 9c + section 10) | 0 (`harness-after-repair.txt`) |

- Offline guard blocked events: `[]` in the pytest run.
- Interpreter: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`
  (Python 3.12.10), `node` v24.22.3 — same majors as slice-1 runs.
- Mirrors re-verified byte-identical after every edit:
  `index.html` SHA-256 `6AD2ED71…FB27695`, `app.js` `62A42101…F7B17B2`,
  `style.css` `6DF676BA…89D53` (src == nexus mirror).
- Derivative scoped diff: `docs/web-control-centre/evidence/v10-interface-slice1-20261214/v10-nav-repair.diff`
  (same 7-file scope, working tree vs HEAD, UTF-8). The slice-1 artifact
  `v10-nav-slice1.diff` was NOT overwritten; its `git hash-object` remains
  **`1d1c4a83e8bfbcdb2188a069b69968cfc4a3aba3`** (re-verified after all writes).
- New repair contracts in `tests/test_management_v10_navigation.py`:
  signed-out collapse keyed on real `[hidden]` + brand-at-login (negative
  oracle: no class-driven signed-out mode); destination routing independent
  of selection (no `workspaceSelection` rebind in nav wiring); busy guards on
  every page-change handler with Close exempt; settings-origin capture-before-
  close and visible-only focus restoration with appbar fallback.
- Untouched: `nexus_debug.log`/`nexus_info.log`, server.py native-replace
  packet, v10-public-status-html packet. No commit/stage/push performed.

### Still open (no inference of closure)

- Same holds as slice-1: no browser/DOM-engine/render/zoom/accessibility
  qualification (H9; `:has()` and the signed-out collapse are CSS-only and
  unrendered here); independent-agent review still the next mandatory step;
  no visual acceptance or method certification.

## Visible-context fix increment (2026-12-14, later same day)

Independent review verdict FAIL (`option-b-workspace-independent-20261214.md`
companion; `REVIEW-REPORT.md` in the temp probe dir): `navDestination` was
aria-current-only — with any active selection the Control destination kept the
scoped service body and the collection stayed hidden. Probe failures: "Control
destination shows the services collection", "Control destination hides the
scoped service body", "overview service grid visible on the Control
destination"; probe E showed the rails disagreeing on current state.

### Fix landed (allowed files only; mirror synced)

- `src/nexus/management/static/app.js` (+ byte-identical mirror), SHA-256
  `F7FBC592F2C41A8AF2C81407199C6A22EB148525562EDFBC560E9CA5293EE005`:
  - `renderScopedService`: `const scopedView = navDestination === "services";`
    is the presentation authority; `$("services").hidden = Boolean(selected)
    && scopedView;` and `$("services-collection").hidden = workspaceSelection
    !== null && scopedView;`; an `if (!scopedView) { section.hidden = true;
    body.replaceChildren(); context cleared; return; }` guard sits BEFORE the
    removal branch, so the removal note is a Services-destination surface only
    and a remembered — even stale — key never hides the Control collection.
    The pinned `controlView !== "overview" || mode !== "control"` guard string
    (workspace test) stays intact.
  - `renderObjectRail`: Overview current ⇔ `mode === "control" &&
    controlView === "overview" && navDestination === "control"`; selected chip
    current ⇔ `... && navDestination === "services" && workspaceSelection ===
    key`. Neither renderer assigns `workspaceSelection` (assignments remain
    only at declaration, signed-out, and `selectWorkspaceObject`).
- `tests/test_management_v10_navigation.py`: new source oracle
  `test_destination_is_the_visibility_authority_for_control_and_services`
  asserting the visible hidden-state bindings, guard-before-removal ordering,
  destination-based rail current keys, and the no-selection-ownership negative
  oracle in both renderers; docstring now points behavioural coverage to
  harness section 9d. SHA-256 `F742E05B8651EFAA54855DEE92E6DAE08B178432A9402512A470A73EDD5FC2C7`.
- `docs/web-control-centre/option-b-workspace-harness-20261214.js` section 9d:
  probes A–E plus a stale-key probe (routes saved and restored around the
  empty-configuration probe so later sections keep the real rail). 55 new
  assertions; the previous 121 are preserved unweakened. SHA-256
  `62E4B7B51458D6C33132FCE6F972F8CC7402DE50FCF6EEB79416D0380D483F90`.

### Validation (native exit captured before pipeline; UTF-8 evidence)

- `safe_pytest` on the two authorized files: **36 passed**, exit 0, offline
  guard `[]` — `evidence/v10-interface-slice1-20261214/pytest-visible-context-fix.txt`.
- Harness: **176/176** (121 preserved + 55 new), exit 0 —
  `evidence/v10-interface-slice1-20261214/harness-visible-context-fix.txt`.
- The three independent failures are closed by the new oracles at stub/source
  level only. H9 actual DOM/browser qualification still does NOT apply: these
  green runs are not qualification, and no visual or method acceptance is
  inferred. The independent review must still replay (including the deferred
  8-file campaign) before any closure claim.

### FAIL history preserved

`REVIEW-REPORT.md`, `harness-probe.js`, `probe-run.txt` (temp probe dir) and
the independent FAIL report were read-only and are untouched; no evidence or
receipt was rewritten.

### Conflict requiring coordinator authority (not edited here)

`tests/test_management_option_b_scope.py::test_region_hidden_tracks_selection_
inside_render_scoped_service` pins the PRE-fix strings
`  $("services-collection").hidden = workspaceSelection !== null;` and
`$("services").hidden = Boolean(selected);` (count==1 each). The settled fix
breaks that pin: replay gives **1 failed, 6 passed**, exit 1, guard `[]` —
`evidence/v10-interface-slice1-20261214/scope-conflict-evidence.txt`. That
file and `docs/web-control-centre/option-b-scope-harness-20261214.js` are
outside the allowed edit list and were NOT edited or weakened. Static trace
analysis says the scope harness holds under the fix (`navDestination` is only
assigned by `selectWorkspaceObject` and the nav wiring; Providers/Library
clicks never reset it; every selection in that harness arrives via a rail
click and Overview clears the selection, so the changed state — destination
Control with a non-null selection — never arises there); its actual replay is
a review item, not a claim made here. The workspace repair harness
(`option-b-workspace-repair-harness-20261214.js`) GREEN gates need a review
replay too, and its `--prefix` reconstruction pair is stale against the fix;
both flagged, neither run in this slice.

### Derivative diff and preserved hashes

- New derivative diff for the four allowed files vs HEAD:
  `evidence/v10-interface-slice1-20261214/v10-nav-visible-context-fix.diff`,
  SHA-256 `49AF256CE079482F2AC7ECF679D9AC523DCB8AFFBB29249FF7B4160A59C78E5C`.
- Preserved untouched: `v10-nav-slice1.diff` (`1d1c4a83…`),
  `v10-nav-repair.diff` (`785a8f4e…`), all earlier baseline/after receipts.

### Mirror and intervening-work note

- app.js src == mirror (`F7FBC592…`); index.html src == mirror (`6AD2ED71…`,
  untouched). style.css src == mirror, observed `D3D865B0…` at 17548 bytes:
  66 bytes beyond the public-status-style receipt pin (`9BC573C7…`, 17482),
  mtime 23:08:31 after that receipt (23:05:38) with no receipt attributing it.
  This slice did not touch style.css; the intervening work is preserved as-is
  and flagged for the coordinator.
- No stage/commit/push; working tree only. No 8-file campaign, browser,
  DOM-engine, or network use in this increment.

## Review-2 closeLibrary visibility fix (2026-12-14, later same day)

Independent review #2 verdict FAIL (`REVIEW-REPORT-2.md`, temp probe dir):
`closeLibrary` keyed the scoped-title focus on `workspaceSelection` ALONE
(app.js 676-679), and the stale comment claimed the collection is
display-hidden whenever a key exists. On the Control destination with a
retained selection (including stale), `renderWorkspace` keeps
`control-service` hidden while the collection/library button stays visible —
so focus landed on the display-hidden `control-service-title` (in a real
browser this falls to `<body>`). Probe F repro: select svc-alpha → Control →
open VPN library → Close. Probes G (Services) and H (restoreEditorOrigin)
were NOT bugs. Reachable whenever any selection is remembered.

### Fix landed (allowed files only; mirror byte-identical)

- `src/nexus/management/static/app.js` `closeLibrary` (655-694): the
  scoped-heading branch is now `else if (workspaceSelection &&
  !$("control-service").hidden) {` — the exact `restoreEditorOrigin:583`
  visibility-guard pattern — with a corrected comment (scoped focus only when
  identity is retained AND the scoped section is visible after
  renderWorkspace; Services destination including the stale/ambiguous removal
  note; never a display-hidden node). Otherwise the visible collection library
  button takes focus, gated on actual usability (`collection &&
  !collection.hidden && !libraryButton.hidden && !libraryButton.disabled`);
  if not usable the existing visible appbar control `refresh` takes over (the
  established 584/664 fallback pattern) — never a hidden panel. Exactly three
  focus targets remain: the editor-origin fallback, the guarded scoped
  heading, and the usable library-or-appbar fallback.
- Mirror `nexus/management/static/app.js` byte-identical, SHA-256
  `56112A8C2E2B7D0EB1AFD23ADB3751D4D62C1BCF59CEA7034CCA2E12750A343E`.
- `tests/test_management_option_b_scope.py`: the ONE authorized function was
  replaced — `test_library_close_never_focuses_a_display_hidden_collection_
  button` → `test_library_close_focuses_only_a_visible_surface`. Stronger
  visibility-guard + fallback-ordering oracle (guarded branch string
  count==1; scoped focus inside the guarded branch; library tier gated on
  button/container hidden + disabled; scoped tier precedes the library tier;
  the selection-alone branch and the stale comment are absent; exactly three
  `.focus()` targets). NOT a deletion or relaxation. The other 6 tests are
  byte-unchanged. Updated file SHA-256
  `7D30EE89DE6CDCFCB5185C63B91C5F823F7BCCCA4E8CDF60F186964B1D95B41E`.
- `docs/web-control-centre/option-b-workspace-harness-20261214.js`: new
  section 12 — 45 assertions added, the prior 176 preserved unweakened (221
  total). It re-establishes a signed-in session through the REAL login-form
  submit wiring (sections 10-11 end signed out), then imports the Review-2
  probes meaningfully (not spy calls): 12a = probe F (Control destination +
  retained key: `library-open` VISIBLE focused, scoped title NOT focused,
  key retained, scoped body cleared, no MUTATING); 12b = probe G (Services +
  selection: visible scoped heading focused, key retained, exact remembered
  service shown); 12c = stale-key variant (removal note stated, focus scoped
  to the visible heading, no silent re-selection, routes saved and restored);
  12d = probe H (restoreEditorOrigin: hidden heading NOT focused, visible
  `add-service` takes focus). Every focus assertion pairs the target identity
  with visible-ancestor checks (focused element's own `hidden` flag plus its
  logical ancestor's visibility — the stub tree is flat, so ancestor
  visibility is asserted explicitly). Harness SHA-256
  `C3370F70247E68D9D7717F775D3E86AB681B8CD338BE5BD71728BF9B74F67499`.
- `tests/test_management_v10_navigation.py`: NO additive case needed and no
  edit — its 15 contracts do not pin `closeLibrary` (verified by inspection;
  its source oracles pin the unchanged nav-services wiring only).

### Validation (native exit captured before pipeline; UTF-8 evidence)

- Prior RED (old oracle vs the FIXED source):
  `evidence/v10-interface-slice1-20261214/scope-library-close-red.txt` —
  1 failed, 6 passed, exit 1, guard `[]`, SHA-256
  `165CD111E945E88B0C29C8EC6056722AC1CC5642266963E8E95C9F3CFAA80672`. The
  old order-only pin enshrined the buggy branch shape; the RED is preserved
  historically, not rewritten.
- Harness RED prefix (new section 12 vs the PRE-FIX `closeLibrary`, temp-dir
  copies only — repo files untouched):
  `evidence/v10-interface-slice1-20261214/harness-section12-red-prefix.txt` —
  219/221, exit 1, guard n/a (stub harness), SHA-256
  `F9DBA016E7B74A0C2899E7237F4DA71EAA8163EDFEAA06BD64E5D94A9AA1DBB6`. Exactly
  two failures: "12a: close does NOT focus the display-hidden scoped heading"
  and "12a: close focuses the visible collection library button". This proves
  section 12a is a meaningful Review-2 bug detector: every prior assertion
  (176) and every new assertion except the two focus-target checks still pass
  against the buggy code.
- `safe_pytest.py tests/test_management_option_b_scope.py
  tests/test_management_v10_navigation.py`: **22 passed** (scope 7 + v10 nav
  15 — the complete population of both authorized files; v10 nav contains
  exactly 15 test functions), exit 0, guard `[]` —
  `evidence/v10-interface-slice1-20261214/scope-v10nav-green.txt`, SHA-256
  `9A9BFA0AD07819BC77D103BF694C04C04C9688A0EEC59C2785ECA4A367B83A28`.
  Baseline-number note (recorded to prevent drift): the carried "36 passed"
  figure belonged to the earlier scope(7)+providers(29) pair, NOT this file
  pair; the true full population here is 7+15=22, all passing.
- Harness: **221/221** (176 preserved + 45 new), exit 0 —
  `evidence/v10-interface-slice1-20261214/harness-section12-green.txt`,
  SHA-256 `6AA4F31E3FA4E14D9C8B3D6BBDF43B34125991906352D13D8BE3E74E1FC621DC`.
- Providers `closeLibrary` pin verified READ-ONLY (not replayed in this
  increment per the run-population authority): the unchanged branch strings
  `else if (libraryOrigin === "providers") {` and `openProviders();` are
  intact at app.js 666-669. The independent review replays the deferred
  8-file campaign after this fix.

### Preserved and unchanged (hash-verified)

- New derivative diff (working tree vs HEAD, 4 files: app.js src+mirror,
  harness, scope test):
  `evidence/v10-interface-slice1-20261214/v10-nav-close-library-fix.diff`,
  SHA-256 `A8E64B327777822FFD20167E243ED34AE913B23F2FB01ADA7F04BD451607A79F`,
  git blob `4598cad8431ba1bffccd6c65b1d5219f22cb3f3b`. Prior artifacts
  untouched: `v10-nav-slice1.diff` git `1d1c4a83e8bf…` (SHA-256
  `8791D1B2…`), `v10-nav-repair.diff` git `785a8f4e3369…` (SHA-256
  `6CA4A846…`), `v10-nav-visible-context-fix.diff` SHA-256 `49AF256C…`,
  `v10-scope-oracle-update.diff` SHA-256 `3C2500DB…` (4507 bytes).
- index.html src == mirror `6AD2ED71…FB27695` (untouched); server.py src ==
  mirror `974A32DA…DECA798F` (untouched); style.css src == mirror
  `7537BB38…` — this slice did not touch style.css; the concurrent
  public-style worker's pin remains outside this receipt's authority as
  previously flagged.
- HEAD `a82ea00f` unchanged; nothing staged, committed or pushed; no build,
  no network, no 8-file campaign.
- FAIL history preserved: `REVIEW-REPORT-2.md`, `harness-probe.js` and the
  temp probe dir were read-only; the repair harness `--prefix` pair was NOT
  touched or refrozen.

### Still open (no inference of closure)

- H9 actual DOM/browser qualification still does NOT apply: the green runs
  are stub/source-level evidence only. No visual or method acceptance is
  inferred. The independent review must still replay (including the deferred
  8-file campaign and a real-browser focus trace of the probe F sequence)
  before any closure claim.

## Coordinator-authorized oracle update (scope pin replacement, 2026-12-14)

Authorized scope: `tests/test_management_option_b_scope.py` ONLY plus this
receipt/evidence append. No runtime/style/index/server/harness/other-test
edits. The replaced pin was NOT a frozen byte-hash/H12 oracle: the explicit
V10 navigation requirement intentionally changes that predicate.

### Replacement (one function, renamed accurately)

`test_region_hidden_tracks_selection_inside_render_scoped_service` →
`test_region_hidden_tracks_destination_and_identity_conjunction`. Stronger
destination+identity conjunction assertions, not a deletion or relaxation:

- Unique `const scopedView = navDestination === "services";` — count==1 app
  wide, inside the canonical renderer, and never rebound
  (`scoped.count("scopedView =") == 1`).
- Grid hidden EXACTLY `$("services").hidden = Boolean(selected) && scopedView;`
  (count==1, inside the renderer).
- Collection hidden EXACTLY `  $("services-collection").hidden =
  workspaceSelection !== null && scopedView;` (count==1, inside the renderer).
- The `if (!scopedView) {` guard hides (`section.hidden = true;`) and clears
  (`body.replaceChildren();`) BEFORE the `if (workspaceSelection && !selected) {`
  stale-removal branch.
- The renderer never assigns `workspaceSelection` (precise assignment detector
  `workspaceSelection\s*=(?!=)` — narrow negative oracle, not broad regex
  acceptance).

The other 6 tests are byte-unchanged. The new docstring cites the intentional
V10 Control remembered-selection semantics and preserves the prior RED 1F6P
reference.

### Validation (native exit before pipeline; UTF-8 evidence)

- `safe_pytest.py tests/test_management_option_b_scope.py` ONLY: **7 passed**,
  exit 0, offline guard `[]` —
  `evidence/v10-interface-slice1-20261214/scope-oracle-update.txt`.
- Prior RED preserved untouched: `scope-conflict-evidence.txt` (1 failed,
  6 passed, exit 1; git blob `893e6f70e22801eba701acdd30a7320cf6a8573b`).
- Focused diff (HEAD → updated, exactly the function replacement):
  `evidence/v10-interface-slice1-20261214/v10-scope-oracle-update.diff`,
  SHA-256 `3C2500DB044E952BE7EE2E7C39DA659659E89A22A21C0FFC57B69825A7F8FAF4`
  (4507 bytes). Updated test file SHA-256
  `F9C01292A5D810CB36D786A5D3DC41BD65CA30E8F446BED2B74F296EE9DA0235`.

### Unchanged (hash-verified) and handoff notes

- app.js src == mirror `F7FBC592…` (no runtime edits); nav harness
  `62E4B7B5…` (the 176 behavioural oracles remain, no edits); v10 nav test
  `F742E05B…`.
- Repair harness `--prefix` reconstruction pairs: untouched, NOT refrozen.
  Independent review will replay normally and record the stale reconstruction
  separately.
- style-pin attribution RESOLVES the earlier flag: per coordinator,
  `D3D865B0…` (17548 bytes) is the concurrent AUTHORIZED public-style worker
  repair (base margin + contrast), not an unexplained production edit. Its
  unstable pin is not captured as frozen anywhere, and the public-status-style
  receipt is not overwritten; the earlier observation in this receipt stands
  as an observation only.
- No stage/commit/build/browser/DOM-engine/network in this increment.


---

## Integration staging checkpoint (2026-12-14, append-only)

Staging-only checkpoint for coordinator review at HEAD `a82ea00f2e264341ce301c0b79d630c439b669b0` (branch `feature/web-control-centre-v01`): the reviewed V10 shell + public-status foundation is folded into a 17-path explicit whitelist (this receipt, the public /status HTML receipt, the public-status style receipt, CURRENT-STATUS, the four test files, the workspace harness, and the static/server sources with byte-identical mirrors). No commit, no push, no merge, no tests rerun in this packet; no reset/checkout/clean/stash operations. `nexus_debug.log`, `nexus_info.log`, the native-replace / state-backup lane, stash@{0} and all other parked work remain untouched and unstaged.

This receipt's slice (nav shell, mirror static files, harness extension, scope-oracle replacements) is staged exactly at the pins below; the review-2 closeLibrary fix and its additive scope oracle are inside the staged `app.js` / `test_management_option_b_scope.py` states.

### Pins measured for staging (full SHA-256; src == mirror byte-identical; path-aware git blob)

| File | SHA-256 | git blob |
|---|---|---|
| `static/index.html (+ nexus mirror)` | `6ad2ed71cefa3adb554d104b1b9d756fb8e9259304ed571336f03adf8fb27695` | `5cd987022e163562f79ce12f2cd34c0cc87850d0` |
| `static/app.js (+ nexus mirror)` | `56112a8c2e2b7d0eb1afd23adb3751d4d62c1bcf59cea7034cca2e12750a343e` | `5c9f3ee5ac28f3eae1c6469019370bdad4db58f0` |
| `static/style.css (+ nexus mirror)` | `7537bb38d230cc34fd22c22efe60bb891a6bc5814a7b3aba2f08e8d8c88f01dd` | `cd947a300954f727780dcf693899249b673806e7` |
| `management/server.py (+ nexus mirror)` | `974a32da530de6e7b3aa2a67c67734bd358091a250d99dd730be9220deca798f` | `a88da2914ff1bf0371e17fc658808e9c355ddfd5` |
| `tests/test_management_v10_navigation.py` | `f742e05b8651efaa54855dee92e6dae08b178432a9402512a470a73edd5fc2c7` | `093917c821b73e2f45c307deb2753bd7059c1980` |
| `tests/test_management_option_b_scope.py` | `7d30ee89de6cdcfcb5185c63b91c5f823f7bccca4e8cdf60f186964b1d95b41e` | `5725bff70a3cfc890933e0f80e43985e2e441bdb` |
| `tests/test_public_status_html.py` | `3e1ff284a9b6aea55d7a5f7c56f5033c602c6eacc711f9dfcca8ec74239098cf` | `353327c0d392adc1ac72873b4a496d42a4145519` |
| `tests/test_public_status_style.py` | `3762471e7bc2144bcb5e762542e95e48c7fe8f303efb129c7523c4fb6d49b252` | `a26790fbb5f262968aa5c7faf78e826d2d5d31fc` |
| `docs/web-control-centre/option-b-workspace-harness-20261214.js` | `c3370f70247e68d9d7717f775d3e86ab681b8cd338be5bd71728bf9b74f67499` | `adfc99bdc28d3da789e55fbecb809bf91210d973` |

Coordinator-chat shorts verified against measured values: app `56112a8c…`, index `6ad2ed71…`, server `974a32da…` all match. The chat style string was 57 characters (not a valid 64-hex pin); the measured full pin `7537bb38d230cc34fd22c22efe60bb891a6bc5814a7b3aba2f08e8d8c88f01dd` (17616 B) is authoritative and equals the style receipt's recorded post-skip-link-repair pin.

### Evidence derivatives

`docs/web-control-centre/evidence/v10-interface-integration-20261214/` holds the final public derivative mapping (7 files: 6 sanitized derivatives of the independent-review machine captures + `provenance.json`, SHA-256 `e72bf47795645cb6dce183f66c57134cf765fb789f55b472851b50094d4c0b84`): campaign-nav-run.json (272 passed, native exit 0, guard []), campaign-nav-collect.json (per-file counts, exit 0), campaign-public-status-exit.txt (exit=0), campaign-public-status-run.txt (171 passed, guard []), source-pins-review-time.txt (review-time blobs), campaign-style-exit-gap-disclosure.txt (the 78-passed style run's exit was derived, not captured — empty original preserved locally, not copied). User paths are replaced with aliases (`<PYTHON312>`, `<REPO>`, `<TEMP>`); the raw captures remain local and are NOT part of the checkpoint.

Holds unchanged: H9 (no browser/DOM/render acceptance), H12 (no refreeze), durable-provider-asset 503 gap, Linux/native/live/GUI holds. Recorded full-suite state remains 11 failed / 4979 passed / 8 skipped / 4 deselected at `b5d39897` (LF4 repair) — NOT full green. Prior RED results preserved, none erased or retro-approved: the 3 review-1 visibility failures, the 2 review-2 library-focus failures, the style-scanner run-1 failure (1 failed, 73 passed), and the prototype-oracle mistakes. Outcome of this packet: STAGED_AWAITING_COORDINATOR.
