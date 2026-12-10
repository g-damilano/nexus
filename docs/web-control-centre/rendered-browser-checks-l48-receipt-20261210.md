# L48 receipt — rendered browser checks (register case Q02), 2026-12-10

Lane: L48 (VALIDATE). Scope: evidence only. Q02 closure remains orchestrator-written; this lane does not close, weaken or re-judge the register case.

## Pin and environment

- Repository HEAD: `ae2fb7c345ba69417506a6c63bec2cdb3aed25ec` (branch `feature/web-control-centre-v01`), captured before checks.
- Pre-existing dirty file `docs/web-control-centre/remaining-slice-ledger-20261209.md` was left untouched.
- Target: running Docker preview `nexus-preview` at http://127.0.0.1:8765/ (ports `127.0.0.1:8765->8766/tcp`, container Up; `/health` → `{"management": "available"}`). The container and `nexus-state` volume were NOT stopped, restarted or modified.
- Browser: connected Chrome extension (`chrome-this-computer`, relay http://127.0.0.1:19988). Real rendered pages; CDP device-metric emulation for viewport sizing.
- Navigation constraint (observation): the app's security middleware (`src/nexus/management/server.py` ~lines 290–291) rejects cross-site `Sec-Fetch-Site`; relay direct navigation returned HTTP 403, resolved by same-origin in-page navigation.
- Rendered state: pre-login first-access "Initialise Nexus" screen. Post-login panels (`mode-nav`, settings, advanced; ~90 controls) are `[hidden]` until authentication and were NOT exercised in this lane (no login performed; no token used or needed for the sanitized first-access page). Scope note, not a failure.
- No commit, no push, no other file modified. Writes limited to this receipt and the evidence directory.

## Case definition (recovered)

`docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json` lines 988–1005: Q02, stage 09, findings UX01/UX02/UX03/UX05/UX07/UX10, invariants INV09/INV10, oracle "No page overflow, meaningful focus/labels/contrast/reflow, no unavailable action masquerading as working", prior status NOT_RUN. Judged against the design-system baseline (`docs/web-control-centre/design-system/README.md`, `tokens.css`) before judging deviations; directional approval of the prior visual concept treated as directional only.

## Per-check dispositions

| # | Check | Disposition | Exact observations |
|---|---|---|---|
| 1 | Viewport 320×640 dpr2 (mobile) | PASS | No horizontal overflow (`scrollWidth==clientWidth`); no visible element past viewport; h1 + access-code textbox + Sign in render. `q02-320-full.png`, `q02-320-viewport.png` |
| 2 | Viewport 768×1024 dpr2 (mobile) | PASS | No overflow; login form left=65 width=638, centered. `q02-768-viewport.png` |
| 3 | Viewport 1280×800 dpr1 | PASS | No overflow; main left=80 width=1120; form left=321 width=638. `q02-1280-viewport.png` |
| 4 | Viewport 1920×1080 dpr1 | PASS | No overflow; main left=400 width=1120; form left=641 width=638. `q02-1920-viewport.png` |
| 5 | 200% zoom | PARTIAL — see below | Actual browser zoom NOT achieved; zoom-equivalent emulation clean |
| 6 | Keyboard-only navigation | PASS (1 deviation) | Tab order skip-link → #token → #sign-in → wrap; 3px solid `#245A91` focus outline on all focusables; hidden controls never focused; skip link Enter sets `#main` but focus does not move (no `tabindex="-1"` on main — deviation); sign-in is `type=submit`, Enter blocked by native `required` validation, no submission, no masquerading |
| 7 | Accessibility snapshot | PASS | Snapshot: h1 "Initialise Nexus" level 1, labeled textbox "Installation access code", button "Sign in"; `lang=en`; viewport meta; landmarks header/main visible; contrast body 11.51:1, muted para 6.7:1, button white-on-`#276B65` 6.22:1 (all ≥ AA 4.5:1); live region `#message` role=status |
| 8 | Design-system token fidelity | PASS | Computed tokens match `tokens.css` exactly: action `#276B65`, text `#253746`, focus `#245A91`, navy `#193B56`, teal `#398B83`, muted `#526579`, line `#E0E6EB`, canvas `#F6F8FA`, surface `#FFFFFF`, danger `#B63F48`, page-max 1120px (measured), control 44px, radius-sm 6px; tokens scoped under `.nx` per design directive |
| 9 | Console | 1 minor error | `favicon.ico` → 401 on load (not in public-path list); no other errors |

## Check 5 detail (honest record)

- Attempted actual keyboard zoom: synthetic `Ctrl+=` ×5 via CDP; `innerWidth` (958), `innerHeight` (944), `devicePixelRatio` (1) unchanged before/after. Observation: CDP key events go to the page, not browser-chrome zoom. Actual 200% zoom was NOT triggered.
- Documented fallback: zoom-equivalent emulation — viewport 479×472 (half of the real 958×944 window) at deviceScaleFactor=2, reproducing 200%-zoom layout metrics. Result: no overflow (scrollWidth==clientWidth==479), no element past viewport, correct scaling. `q02-zoom200-equivalent.png`.
- This is NOT recorded as "actual 200% zoom qualified". `docs/web-control-centre/browser-zoom-qualification-20261203.md` already notes Q02 not qualified; unchanged.

## Deviations and findings for the orchestrator

1. Skip link sets `#main` hash but does not transfer focus (`#main` lacks `tabindex="-1"`). Minor a11y deviation; visible-focus and traversal otherwise correct.
2. `favicon.ico` returns 401 on every load (console error). Cosmetic/server-route finding.
3. Login form uses `.nx-stack` (grid, no max-width) measuring 638px centered at all viewports; `--nx-form-max` (680px) binds `.nx-form`, which this screen does not use. Observation only — not judged a deviation without fuller design-system form guidance.
4. Actual 200% browser zoom remains unqualified in this lane (synthetic keys cannot drive browser chrome zoom); zoom-equivalent emulation passed. Human/actual-browser confirmation still required for that oracle clause.
5. Post-login rendered UI was not exercised (pre-login first-access screen only). Any Q02 claim covering authenticated views would need a separate run.

## Observation vs inference

All table entries are direct measurements/reads (observation). Marked inferences: (a) served accessible name "Installation access code" vs cached markup label "Password or access code" attributed to first-access JS label rewriting; (b) the emulation reproduces 200%-zoom layout metrics — stated as method, not as actual zoom. No fabricated results; no rendered-only check was silently skipped except check 5's actual-zoom clause, which is recorded as not achieved.

## Paths written

- `docs/web-control-centre/rendered-browser-checks-l48-receipt-20261210.md` (this file)
- `docs/web-control-centre/evidence/rendered-browser-checks-l48-20261210/`: `checks.md`, `q02-320-full.png`, `q02-320-viewport.png`, `q02-768-viewport.png`, `q02-1280-viewport.png`, `q02-1920-viewport.png`, `q02-zoom200-equivalent.png`, `q02-958-baseline.png`

No token value was written to any file; none was used.
