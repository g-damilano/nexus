# L48 rendered browser checks — per-check observations (Q02)

Date: 2026-12-10. Lane L48 (VALIDATE), register case Q02. Evidence only; Q02 closure remains orchestrator-written.

Target: http://127.0.0.1:8765/ (container `nexus-preview`, Up, ports `127.0.0.1:8765->8766/tcp`; `/health` → `{"management": "available"}`). Container and nexus-state volume were not stopped, restarted or modified. No commit/push was made by this lane.

Browser: connected Chrome extension (`chrome-this-computer`, relay http://127.0.0.1:19988). Real rendered pages; CDP device-metric emulation used for viewport sizing. Navigation note (observation): the app security middleware (`src/nexus/management/server.py`, ~lines 290–291) rejects cross-site `Sec-Fetch-Site`, so relay direct navigation returned HTTP 403; same-origin in-page navigation via `location.href`/reload worked.

Rendered state checked: the first-access "Initialise Nexus" screen (pre-login). Mode nav, settings and advanced panels are `[hidden]` until authentication; ~90 other controls hidden. No login was performed in this lane; post-login rendering was NOT exercised (scope note, not a failure).

## 1. Viewport renders — PASS (no overflow at any tested width)

| Viewport | dpr | docScrollWidth vs docClientWidth | Visible element past viewport | Layout observations | Screenshot |
|---|---|---|---|---|---|
| 320×640 (mobile) | 2 | equal (no horizontal overflow) | none | h1 + access-code textbox + Sign in render; form fits | `q02-320-full.png`, `q02-320-viewport.png` |
| 768×1024 (mobile) | 2 | equal | none | login form left=65, width=638, centered | `q02-768-viewport.png` |
| 1280×800 | 1 | equal | none | main left=80 width=1120; form left=321 width=638 | `q02-1280-viewport.png` |
| 1920×1080 | 1 | equal | none | main left=400 width=1120; form left=641 width=638 | `q02-1920-viewport.png` |

Reflow: single-column stack at narrow widths; content column capped at 1120px (`--nx-page-max`) at wide widths. Observation, not inference.

## 2. 200% zoom — PARTIAL (zoom-equivalent emulation; actual browser zoom NOT achieved)

- Attempted actual keyboard zoom: synthetic `Ctrl+=` pressed 5× via CDP. Observation: `innerWidth` (958), `innerHeight` (944) and `devicePixelRatio` (1) unchanged before/after — CDP key events are delivered to the page, not to browser-chrome zoom. Honest result: actual 200% browser zoom was NOT triggered by synthetic keys.
- Fallback (documented method): emulation of the zoom-equivalent layout — viewport 479×472 (half of the real 958×944 window) at deviceScaleFactor=2, which reproduces what 200% zoom does to layout metrics. Result: no horizontal overflow (scrollWidth==clientWidth==479), no visible element past viewport, content scales correctly. Screenshot `q02-zoom200-equivalent.png` (479×472, 44400 bytes).
- This is recorded as an observation of the emulation method, NOT as "actual 200% zoom qualified". The prior `docs/web-control-centre/browser-zoom-qualification-20261203.md` already notes Q02 not qualified; that status is unchanged by this lane.

## 3. Keyboard-only navigation — PASS with one recorded deviation

- Tab order from top: skip link ("Skip to content") → `#token` (textbox) → `#sign-in` (button) → wraps to BODY. Correct order; hidden controls never received focus across traversal.
- Focus visibility: every focusable element shows `outline: solid 3px rgb(36, 90, 145)` = `#245A91` = `--nx-focus` token. Visible focus indicator confirmed.
- Skip-link activation (Enter): hash changed to `#main`, but `#main` has no `tabindex="-1"`, so focus did not move to the main region (activeElement stayed BODY/link). Deviation recorded (minor): skip link scrolls but does not transfer keyboard focus.
- Sign-in activation: `#sign-in` is `type=submit`. Enter activation was blocked by native `required` validation (validationMessage present; form not submitted; no network request; `#message` status region unchanged/hidden). No unavailable action masquerading as working on this path. Note: validation message rendered in Italian ("Compila questo campo") — browser UI locale, not app text; the app sets `<html lang="en">`.

## 4. Accessibility snapshot — PASS (structure), with notes

Snapshot at 1920px (fresh tab after relay-403 retry, reload same-origin):

```
- heading "Initialise Nexus" [level=1]
  - p "Configure your services without starting VPN routing."
  - p "Open the protected first-access entry supplied by your installation. Once access is approved, create your administrator password here."
  - textbox "Installation access code" [ref=e1]
  - button "Sign in" [ref=e2]
  - p "Installation approval is needed only for first setup. Normal sign-in uses your administrator password, not an installation code."
```

DOM-level checks (eval):
- `<html lang="en">`; viewport meta present.
- Landmarks: `header` visible, `main#main` visible, `nav#mode-nav` hidden pre-login.
- Headings: DOM contains 3 h1 ("Initialise Nexus", "Control", "Service status") but only one is visible pre-login; full heading order observed (h1→h2→h3→h4 sequence, no skips in visible tree).
- Textbox: label "Password or access code" (`id=login-secret-label`, `for=token`), `required`, `maxlength=256`, `autocomplete=off`, `aria-describedby=login-help`. Observation: the served page's accessible name in the snapshot is "Installation access code" while the cached static markup label reads "Password or access code" — inference: the first-access mode rewrites the label via app JS (consistent with the "Initialise Nexus" screen). Not flagged as defect.
- Brand mark: `alt=""` with `role=img` (decorative) — acceptable for a decorative logo; noted.
- Live region: `#message` with `role=status` + `aria-live`, hidden pre-login.
- Contrast (computed, WCAG ratios): body text/h1/label `#253746` on `#F6F8FA` = 11.51:1; paragraph (muted) = 6.7:1; Sign-in button white on `#276B65` = 6.22:1. All ≥ 4.5:1 (AA) for normal text.

## 5. Design-system token fidelity — PASS (exact match)

Computed custom properties in the running app vs `docs/web-control-centre/design-system/tokens.css`:

| Token | tokens.css | Rendered app | Match |
|---|---|---|---|
| `--nx-action` | #276B65 | #276B65 (button bg rgb(39,107,101)) | exact |
| `--nx-text` | #253746 | #253746 | exact |
| `--nx-focus` | #245A91 | #245A91 (focus outline rgb(36,90,145)) | exact |
| `--nx-navy` | #193B56 | #193B56 | exact |
| `--nx-teal` | #398B83 | #398B83 | exact |
| `--nx-muted` | #526579 | #526579 | exact |
| `--nx-line` | #E0E6EB | #E0E6EB | exact |
| `--nx-canvas` | #F6F8FA | #F6F8FA | exact |
| `--nx-surface` | #FFFFFF | #FFFFFF | exact |
| `--nx-danger` | #B63F48 | #B63F48 | exact |
| `--nx-page-max` | 1120px | 1120px (measured main column 1120) | exact |
| `--nx-control` | 44px | 44px | exact |
| `--nx-radius-sm` | 6px | 6px | exact |

App CSS uses `var(--nx-*)` tokens scoped under `.nx` (design-system directive "Import tokens once, scope app under .nx" — satisfied). Observation: the login form carries class `.nx-stack` (grid, no max-width) and measured 638px centered at every viewport; the `--nx-form-max` 680px token binds `.nx-form`, which the login screen does not use. Recorded as an observation for the orchestrator; not judged a deviation without the full design-system form guidance.

## 6. Console — one minor error

After starting console capture and reloading: single error `Failed to load resource: 401 (Unauthorized)` for `http://127.0.0.1:8765/favicon.ico` (favicon not in the server's public-path list). No other errors, no warnings. Minor finding; no functional impact observed.

## Baseline screenshot

`q02-958-baseline.png` (958×944 css scale) — real-window render after zoom attempts, pre-login screen.

## Observation vs inference discipline

Everything in tables above labelled "observation" was directly measured/read from the live page or DOM. The two inferences are explicitly marked: (a) label text differing between cached markup and served accessible name is attributed to first-access JS rewriting; (b) the zoom-equivalent emulation is stated as reproducing 200%-zoom layout metrics, not as actual browser zoom.
