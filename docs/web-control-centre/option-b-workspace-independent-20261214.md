# Independent Review — Option B Workspace Slice (2026-12-14)

Role: independent review subagent of the producer session. Source-only, offline,
read-only toward all producer artifacts. No source/test/record/register/status
edits, no commits, no staging, no browser/container/preview/deploy/network/SSH.
New artifacts only: this report plus
`docs/web-control-centre/evidence/option-b-workspace-independent-20261214/`.
No private holdout was created — nothing in scope requires withholding (all
evidence is synthetic/offline; no credentials, private logs or raw conversation
material).

## 1. State and custody (exact)

- HEAD `48d6feb68dc4ceebe0893faa6c4be277f9e341d4`, branch
  `feature/web-control-centre-v01` — matches the producer receipt. All producer
  changes uncommitted/unstaged against that HEAD; index empty.
- Exactly 6 modified tracked files (the three asset pairs, `src/nexus` +
  `nexus/` mirror): app.js/index.html/style.css. Diff totals
  558 insertions / 226 deletions — matches the receipt. Asset set remains
  exactly `{index.html, app.js, style.css, tokens.css, components.css,
  nexus-mark.svg, icons.svg}`.
- Pre- and post-review SHA-256 for all 12 reviewed files recorded in
  `evidence/.../hashes.txt`; every reviewed file's last-write time precedes the
  first reviewer evidence capture (01:55:15), so nothing was touched during the
  review. Mirror pairs byte-equal at post-review hashes.
- Untracked native work (`native-replace-*` docs/evidence,
  `scripts/management_native_replace_transaction.py`,
  `tests/test_management_native_replace_transaction.py`) preserved untouched.
- Receipt evidentiary discrepancy: receipt line 60 records the app.js hash as
  `...DBF264A048FE251153` — 65 hex characters, not a valid SHA-256. Measured:
  `...DBF264A048FE25153` (64 chars). Confirmed typo (extra `1`), not a content
  mismatch; the receipt should be corrected. index.html/style.css hashes match
  exactly.

## 2. Fresh replays (not carried results)

Invocation: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`
(3.12.10), `-B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin`,
packaged imports, offline guard active. Population exactly as the receipt
defines it (15 tracked static-consuming files + the new contract file).

- **Baseline** (15 files, detached worktree
  `C:\Users\giaco\AppData\Local\Temp\opencode\nexus-optionb-baseline-20261214`,
  verified clean at HEAD): **7 failed / 279 passed**, guard `[]`, exit 1 — the
  same 7 known AMBIGUOUS-H12 sealed-pin nodes. Capture:
  `evidence/.../baseline-run-15files.txt`.
- **Current** (16 files, primary checkout): **10 failed / 294 passed**, guard
  `[]`, exit 1 — the 7 baseline nodes plus exactly 3 H12-family sealed-pin
  drift nodes caused by the mandated style.css edit (`a02[style.css]`,
  `batch_composition[parent-style.css]`, `batch_composition[batch-style.css]`).
  Capture: `evidence/.../current-run-16files.txt`. The +3 are sealed-pin drift,
  **not functional closure**; H12 stays HOLD. No refreeze, no oracle weakening,
  no skip waiver observed.
- **Behavioral harness** (producer's 63-assertion node/vm harness, unmodified):
  **63/63 passed, exit 0**, Node v24.22.3. Capture:
  `evidence/.../harness-result.txt`.
- **New structural contracts, standalone**: `tests/test_management_option_b_workspace.py`
  — **18 passed**, guard `[]`, exit 0 (an earlier exit-1 reading was a PowerShell
  pipeline artifact; a direct run confirmed exit 0).
- **Sealed-slice integrity**: brace-matched function slices for
  `servicePresentations`, `controlBlocker`, `requestControl`, `renderEndpoints`
  are byte-equal between HEAD and the working tree after CRLF normalization
  (working tree is CRLF, git blobs LF — the raw comparison "differs" only by
  line-ending convention; content identical). Check:
  `evidence/.../pin-slice-check.js` → `pin-slice-result.txt`. The producer's
  intermediate 11F/293P episode is history, not re-verified; the current state
  matches the receipt's final numbers.

## 3. Independent counterexamples (new harness, producer files untouched)

`evidence/.../counterexamples-20261214.js` — same vm/stub-DOM pattern as the
producer harness, driven through the real boot path against the real app.js.
**35/35 expectations met, 0 harness errors** (capture:
`counterexamples-result.txt`). One documented stub-fidelity seam: removal of a
subtree containing `document.activeElement` now drops focus to `<body>`,
matching real browser behavior; the producer stub left focus on the detached
node, which would mask exactly the focus-loss class below. "FINDING" lines are
assertions that confirm a defect's presence (they pass because the buggy
behavior exists).

### Material findings (reproduced; locators at the post-review app.js hash)

**F1 — `renderScopedService` removal branch runs BEFORE the mode guard; the
removal warning surfaces over the editor and library panels.**
- Locator: `src/nexus/management/static/app.js:393-401` (removal branch) vs
  `:402` (guard `controlView !== "overview" || mode !== "control"`). The
  branch's early `return` makes the guard dead for the removed-selection case,
  contradicting the section's own stated invariant (visible only in
  overview/control mode).
- Repro (counterexample F1/F1b): select a service, enter editor mode (guard
  correctly hides the section while the selection exists), then refresh with the
  service removed from configuration → `#control-service` becomes visible
  **above the editor panel** carrying the "no longer available" warning; same
  via library mode. Status mode is not user-affected (`#control` itself hidden;
  stale `hidden=false` state underneath noted).
- Reachability: normal multi-admin path. The `#refresh` "Refresh evidence"
  button lives in the workspace header (`index.html:41`) and is visible in every
  mode; a service removed out-of-band (another admin/tab/config reload) plus a
  manual refresh lands exactly here. Draft state is preserved (no data loss),
  but the warning block and its "Back to overview" clear button compete with
  the editor/library navigation the user is in.
- Smallest fix boundary: move the `controlView !== "overview" || mode !==
  "control"` guard ahead of the removal branch (hide the section in
  editor/library mode), or state the cross-mode intent explicitly and re-test;
  keep the no-auto-reselection behavior either way.

**F2 — `renderObjectRail` `replaceChildren()` loses keyboard focus on every
re-render.**
- Locator: `src/nexus/management/static/app.js:351-354` — no focus capture or
  restore, unlike the app's own established pattern in `renderServices`
  (1159-1160/1189-1194), `renderScopedService` (386-387/425-428, restored via
  `data-presentation-key`) and `renderStatus` (2052-2056).
- Repro (counterexample F2): focus a rail chip, trigger `refresh()` → chips are
  new nodes and `document.activeElement` falls to `<body>`. Control case proves
  the asymmetry is rail-specific: the scoped body DOES restore focus by
  presentationKey across the same refresh.
- Reachability: real-browser semantics (documented above, not browser-measured —
  see scope limits): Chrome does not move focus to a button on mouse click, so
  a keyboard user who tabs to a rail chip and then clicks "Refresh evidence"
  (or any action that triggers refresh) loses focus to the document top and
  must re-tab. `selectWorkspaceObject` itself is safe — it explicitly moves
  focus to the scoped title (line 348).
- Smallest fix boundary: capture the focused chip's identity (label/key) and
  restore focus to the rebuilt chip when it still exists, mirroring the scoped
  body's presentationKey pattern.

**F3 (latent, defense-in-depth) — `selectionKeys` has no uniqueness count for
saved/runtime ids.**
- Locator: `src/nexus/management/static/app.js:324-336` — only anonymous ports
  get an ambiguity count. Two saved services sharing a `service_id` (requires
  out-of-band config; the editor enforces uniqueness on save) produce duplicate
  rail keys: counterexample F3 shows both identically-labelled chips marked
  `aria-current="true"` and the selection binding to the first presentation.
- Not a normal-path bug; record for hardening (extend the uniqueness count to
  saved ids, or disable ambiguous saved entries like the legacy case).

### Concerns verified as NOT defects

- **Busy-guard coverage of rail entries**: every rail action flows through the
  `button()` helper (`app.js:86-94`), which no-ops while busy; `openLibrary` /
  `openSettings` carry their own `busy || !session` guards. Counterexample P1
  confirms Providers, VPN library, status-mode entry and service selection are
  all blocked while busy. Consistent with the existing app pattern.
- **Removal without auto-reselection in overview**: counterexample P2 confirms
  the explicit note ("Nothing was selected automatically"), stale key retained,
  no chip current while unmatched — correct on the guard-passing path.
- **Scoped/overview duplication**: one `serviceCard` builder; scoped and
  overview card text identical; overview grid hidden-but-retained; scoped
  reason ids disjoint from overview ids (no DOM id collision) — P3.
- **Advanced/runtime-log reachability while selected**: `showAdvanced` keys on
  `controlView === "overview"`, which selection preserves; the advanced panel
  (with runtime-log inside) stays reachable — P4.
- **Residual "Your services" heading row** while a selection is active: by
  design (grid hidden, heading row + Add/Library buttons remain); not a defect.
- **No fake provider readiness**: the rail Providers entry reuses the real
  settings path; the harness's 404/catalogue-unavailable handling is unchanged
  (verified in the 63-assertion replay).
- **`api()` untouched**: session header, incarnation-v1 protocol header, 401
  `session === sentSession` binding unchanged (source inspection + harness
  stale-401/fresh-401 cases).
- **`signedOut()` selection clearing** (receipt's claimed bug fix): present in
  source; consistent with the harness replay.

## 4. Verdict

**REJECT — bounded, no redesign required.**

- All producer validation claims were independently confirmed: population
  counts (7F/279P baseline, 10F/294P current, guard `[]`, identical known H12
  nodes), harness 63/63, 18 structural contracts, byte-equal sealed slices,
  mirror equality, asset-set closure, unchanged `api()`. The receipt is
  accurate except the line-60 hash typo (65 hex chars).
- However, the slice's own new code contains two reproduced defects against
  its stated invariants: F1 (removal warning over editor/library, guard dead
  for the removed-selection case) and F2 (rail focus loss, breaking the app's
  own focus-preservation pattern). A source-only pass would certify code with
  reproduced invariant violations, so the slice should not proceed to any
  acceptance step until F1/F2 are fixed (and the receipt typo corrected). F3
  is recorded as a latent hardening item, not a blocker.
- Fix boundaries above are bounded edits inside `renderScopedService` /
  `renderObjectRail` plus new counter-contract tests; no architectural change.

## 5. Scope limits (stated exactly)

- **Source-only review**: no browser, container, rendered or live run. No
  layout, pixel, responsiveness or real-browser focus/accessibility claims are
  made or certified. F2's browser impact rests on documented browser semantics
  (Chrome mouse-click focus behavior) and the emulated stub seam, not measurement.
- The 720px collapse, 44px targets and token-only styling are CSS-contract
  level only (H9 gap absolute; unchanged from the receipt's own limitations).
- H12 sealed-pin HOLD stands; the 3 new drift nodes are recorded, not resolved.
- Single reviewer (this subagent); the producer receipt already disclaims
  independent review. This report is the independent check requested.
- No commit, no staging, no register/status edit, no deployment authority
  inferred; all artifacts synthetic/offline.

## 6. Evidence inventory (all new files)

`docs/web-control-centre/evidence/option-b-workspace-independent-20261214/`:

- `baseline-run-15files.txt` — fresh baseline population replay (7F/279P, guard []).
- `current-run-16files.txt` — fresh current population replay (10F/294P, guard []).
- `harness-result.txt` — fresh 63-assertion harness capture (63/63, exit 0).
- `counterexamples-20261214.js` + `counterexamples-result.txt` — independent
  counterexample harness and capture (35/35; F1/F1b/F2/F3 reproduced).
- `pin-slice-check.js` + `pin-slice-result.txt` — sealed-slice byte-equality
  vs HEAD (CRLF-normalized; 4 slices byte-equal).
- `hashes.txt` — SHA-256 custody (12 reviewed files, pre/post, mtime evidence,
  receipt-typo confirmation).
- `git-hygiene.txt` — git status, staged-diff (empty), numstat, HEAD capture.
