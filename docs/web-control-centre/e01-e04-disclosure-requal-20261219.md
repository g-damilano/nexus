# E01/E04 disclosure requalification — 320px SUMMARY Enter counterexample (2026-12-19)

## Scope statement

This slice requalifies ONLY the first 320px disclosure-state extension of the A02
stopped-extension counterexample (register rows E01/E04): native Enter on the focused
"Selection scope and eligibility" SUMMARY at 320x800 must expand the disclosure with zero
non-GET calls. It does NOT close the E01/E04 independent disclosure hold, claims NO
keyboard or native-SUMMARY acceptance beyond the single recorded check plus the existing
E04 checks executed in the completed harness flow, and the CSS focus-clearance repair
(hold doc `a02-independent-disclosure-hold-20261204.md` lines 77-80) remains
UNAUTHORIZED and was not implemented. No commit, no push, no git state changes beyond
working-tree edits to the three files listed below.

## Execution identity

- Date: 2026-12-19
- HEAD at execution: `90e95b8e36c43b3db21e0c7157b6141a9c4ec390` (branch `feature/web-control-centre-v01`)
- Interpreter: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe` (Python 3.12.10; aiohttp 3.14.5; no installs performed)
- Browser: Chrome/158.0.8127.108, `--headless=new`, owned profile, remote debugging on loopback (`C:\Program Files\Google\Chrome\Application\chrome.exe`)
- Served bytes: staged HEAD candidate `C:\Users\giaco\AppData\Local\Temp\opencode\e01e04-requal-staged\nexus\` (copied from `src\nexus\`); staged `app.js` SHA256 re-verified equal to the repo bytes during the runs. `src/nexus` and `nexus/` mirrors untouched and byte-identical; mirror equality preserved.
- Harness invocation: `$env:PYTHONPATH="H:\nexus-wcc-v01"; <interpreter> -B -P scripts\management_workspace_browser.py --installed <staged candidate> --browser <chrome>`

## Files changed (exact)

1. `scripts/management_workspace_browser.py` — new check, four disclosed harness-client accommodations, two stale-check corrections (details below). No temporary debug code remains; the only `DEBUG-` strings in the file are disclosure comments naming the removed run-7 probes.
2. `docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json` — append-only `execution_history` entries for rows E01 (4th entry) and E04 (3rd entry) describing this requalification. Row `status` fields and all other row fields untouched (both rows remain `PASS_SCOPED`; census 34 PASS_SCOPED / 2 HOLD / 5 NOT_RUN over 41 rows; JSON parse validated after edits).
3. `docs/web-control-centre/e01-e04-disclosure-requal-20261219.md` — this receipt (new).

Pre-existing dirty working-tree files (`nexus_debug.log`, `nexus_info.log`, evidence
directories, `tests/test_management_native_replace_transaction.py`) were NOT touched; the
two logs' last-write times remain 2026-12-14 16:34:23, verified before and after the runs.

No production code (`src/nexus/**`, `nexus/**`), no test files, no other scripts, and no
`CURRENT-STATUS.md` changes were made. The frozen functions `servicePresentations`,
`controlBlocker` and `requestControl` (app.js 1859/1905/1928 region) are byte-identical:
the served bytes ARE the HEAD bytes under the SHA256s below.

## New check

- Name: `E04_summary_Enter_at_320_expands_without_write`
- Result: **TRUE** (final run 8; also true in the run-4 diagnostic capture before the accommodations).
- Mechanism (scripts/management_workspace_browser.py, adjacent to the existing E04 Enter checks): `Emulation.setDeviceMetricsOverride` 320x800; focus `details:has(#selection-help) > summary` via scroll+focus; assert summary focused AND `details.open===false` before; dispatch native Enter through the existing `key("Enter")` helper (`Input.dispatchKeyEvent` keyDown/keyUp, windowsVirtualKeyCode 13); assert `details.open===true`; assert zero non-GET calls via `window.__workspaceCalls` count invariance; `Emulation.clearDeviceMetricsOverride` restores the viewport.
- The earlier CDP trusted-Enter caveat is resolved: the native Enter DID expand the summary at HEAD; the pre-accommodation runs' failure was the unrelated ND-05 fence refusal downstream (runs 3-4).

## Disclosed harness-client accommodations (all test-side; server/production untouched)

1. **Synthetic password-first auth** (`WorkspaceFixture.__init__`): HEAD (a97f0b5f, 2026-12-13) never issues `state/bootstrap-token`, which the unmodified shared `login()` helper reads. The fixture creates a synthetic administrator password through the supported `AdminAuthentication.set_password(..., create_only=True)` API and mirrors it to the inert token path. Synthetic data only; this exceeds a strict "add check only" reading and is disclosed as such.
2. **v10 rail navigation selectors**: three stale `#mode-nav`-era activations replaced with rail equivalents (`#nav-control`, `#nav-activity`) carrying the same `showMode(..., true)` semantics, with disclosure comments (v10 rail consolidation, 2026-12-14).
3. **ND-05 routing-scope attestation header** (recorder fetch wrapper): at HEAD the shipped `app.js` never sends `X-Nexus-Routing-Scope-Attestation`, so the qualification fence (`qualification_fence.py`, landed d354dfe7) refuses every fenced operation (POST/PUT `/api/services`, POST `/api/service-control/plan|action`) with 403 `routing_scope_attestation_missing`. Following the L43 cohort pattern (`attestation-fix-followup-receipt-20261210.md`: qualified client side adds the header; CURRENT-STATUS L41/L43: "the fence itself must not be weakened"), the harness client adds `X-Nexus-Routing-Scope-Attestation: nexus.routing-scope/1` to fenced operations only. The fence remained fully enforced throughout — the unattested 403 refusals of runs 3-4 are retained as live fence evidence. The recorded entry shape is unchanged (recorder projects only path/method/body/status).
4. **v10 collapsed-region expansion** (endpoint selection): v10 groups endpoint rows into per-location collapsible sections; a fresh draft starts collapsed, so the pre-v10 direct member-checkbox click was unavailable ("Control unavailable": no client rects). The harness now expands each needed location (`east`, `west`) through its real bound `expand:<region>` toggle first — identical selection semantics; the member checkbox remains the individual-endpoint control.

## Observed product gap (recorded, NOT fixed — outside slice authority)

The shipped `app.js` (HEAD 90e95b8e, SHA256 below) never sends
`X-Nexus-Routing-Scope-Attestation`, so a real browser user's fenced mutations would be
refused 403 by the ND-05 fence. This slice records the observation only; the fix belongs
to the product side and is not authorized here.

## Stale-check diagnosis and correction (no oracle weakened)

Two pre-existing checks evaluated false at HEAD. Both were classified **stale harness
drift** by git archaeology plus measured DOM probes (run 7), then corrected with
same-oracle accommodations; result keys were retained for population continuity:

- `E04_contextual_library_hides_editor_and_overview`: the harness was last changed at
  `94a0bebb` (2026-12-03 16:40), when `openLibrary` had no task parameter and the
  account form WAS the visible library surface. `ecbfa80e` (2026-12-03 21:01, later the
  same day) introduced the task-switching library (`renderLibraryTask`) with an
  "overview" default that hides `account-form`. Run-7 probe (`DEBUG-LIB-STATE`) measured
  at HEAD: `library-tasks` open+visible, task title visible, `account-form` hidden,
  editor hidden, services hidden — the disclosure oracle itself holds. The stale proxy
  was replaced by the v10-accurate library-surface assertion; the editor/services hidden
  clauses are unchanged.
- `E04_import_return_focus_visible_search`: at `94a0bebb`, `#return-to-selection` ran
  `resumeEditor("endpoint-search")` unconditionally; `ecbfa80e`/v10 replaced it with
  `closeLibrary`'s origin-exact return (`libraryReturnFocus {id:'editor-import'}`;
  `endpoint-search` is the fallback when the origin is unusable). Run-7 probe
  (`DEBUG-RETURN-FOCUS`) measured at HEAD: activeElement `#editor-import`, visible;
  editor and `#endpoint-search` visible; library hidden. The E04 register oracle reads
  "exact origin/fallback return"; the assertion now tests exact-origin visible focus
  plus the visible selection surface — strictly more clauses than the prior
  single-target check.

## Run log (evidence paths under `C:\Users\giaco\AppData\Local\Temp\opencode\`)

- Runs 3-4 (diagnostic): temporary debug dump; run-4 dump `nexus-diagnostics-browser-sgr6d3xo\debug-save.json` — 30 checks captured, 28 true, 2 false, new check true; first fenced PUT refused 403 `routing_scope_attestation_missing`; crash `KeyError: '19092'` (write never persisted). Debug block removed afterwards.
- Run 5 (`e01e04-harness-run5.txt`): fence header applied; failed at the v10-collapsed endpoint checkbox (`Control unavailable`).
- Run 6 (`e01e04-harness-run6.txt`): region expansion applied; full exercise reached the non-compensatory gate — `workspace.json` in `nexus-diagnostics-browser-63fs1nnr`: 49 results, 2 false (the two stale checks), exit 1.
- Run 7 (`e01e04-harness-run7-probe.txt`): DOM probes for the two stale checks (values above); debug removed before final.
- Run 8 FINAL (`e01e04-harness-run8-final.txt`): **exit 0**; evidence `nexus-diagnostics-browser-p2quj7nl\workspace.json` + `report.json`.

## Final harness result (run 8)

- Exit 0. **49/49 checks true**, zero false. Families: E01 9/9, E02 19/19, E03 7/7, E04 14/14 (the E04 count includes the new `E04_summary_Enter_at_320_expands_without_write`).
- 8 viewport captures (320/360/768/1440 phases) — no page overflow, no unnamed controls, no small targets (runner assertions passed).
- Zero page errors, zero safety-guard events, zero blocked page requests.
- `qualify_cases` passed (BASELINE=False); `report.json` written (success-only path).

## Served-asset SHA256 (from run-8 report.json; staged bytes = repo bytes)

| Asset | SHA256 |
|---|---|
| app.js | `737ac5ae2fee498bb4615e2e4eca1ca941fd0340f909ab372eb6b4a02fee216a` |
| index.html | `ae167a0da0e1c339c838181913c0c142ee9c1070728b1d58964aa407672deeec` |
| style.css | `6639e775f208678d66d7e994177107830c8c4c542544874d663e024147cd9f9f` |
| tokens.css | `773e50bd40a699ef2bf3d0145505e3f3a6585a835d421b096b0a631865840386` |
| components.css | `f60bc7f87ea6be0e072f838cfb09522869144c3d4ffb00b1f9d9e2680e58a3c8` |
| icons.svg | `72ccca089b92d5655c2addba8ca802f873a73d7b76bb60109fd23b5be003615a` |
| nexus-mark.svg | `00cb3151f86a3f71d47968a765dedb39287f76cfd71649b34f3733394e5df88c` |

Note: the task's `e080593e...` value is a git hash-object, not SHA256; the served
SHA256 of app.js is `737ac5ae...fee216a` as above.

## Test evidence

- `tests\test_management_workspace.py` + `tests\test_management_composition.py` via `scripts\safe_pytest.py -o addopts= -q`: **84 passed**, exit 0; "Offline guard blocked events: []". (Population split: 75 workspace + 9 composition.)

## NOT_RUN markers (explicit)

- Accounts flow: **NOT_RUN** in this slice.
- Subsequent T6 states (beyond the first 320px disclosure state): **NOT_RUN**.
- Genuine 200% qualification: **NOT_RUN**.
- Installed-app qualification: **NOT_RUN** (this slice exercised the staged HEAD candidate, not an installed application).

## Custody gap

`docs/web-control-centre/workspace-disclosure-guard-result-v1.md` does NOT exist in the
repository; it is cited only at `a02-independent-disclosure-hold-20261204.md:68`. The
custody chain for the original disclosure-guard result is therefore unverifiable from the
repo, and this receipt does not repair or substitute for it.

## Hold statement

The E01/E04 independent disclosure hold is RETAINED. This slice closes nothing. No
keyboard or native-SUMMARY acceptance is claimed beyond the recorded checks. The
CSS focus-clearance repair remains unauthorized. The shipped-UI attestation gap
(section above) is recorded for the product owner, not fixed.