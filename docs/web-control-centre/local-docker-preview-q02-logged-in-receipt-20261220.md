# Local Docker preview — Q02 logged-in browser qualification receipt (2026-12-20)

Lane: owner-authorized local Docker preview (`nexus-preview`). Evidence-level results only; NOT a HOLD closure; no register disposition changed by this receipt.

## Target

- URL `http://127.0.0.1:8767/`; container `nexus-preview-q02-20261220` (ID `680d2d8ac790`); image `nexus-management:development` (`sha256:96c9be8c5621…`); fresh volume `nexus-state-q02-fresh`.
- Recreated with `--port 8767` after the Q02 root cause (`--advertised-port` does not exist; `--port` flows into `allowed_hosts` only) — evidence `04-container-recreate-port-8767.txt`.
- Fills the "post-login not exercised" gap in the L48 rendered-browser-checks precedent.

## Evidence

`H:\NexusQualification\local-docker-preview\preview-h10-q02-logged-in-20261220\`: prep/recreate files `00-*`–`04-*` + `run-q02-preview.ps1`; `05-logged-in-browser-checks.txt` (4,278 B); `06-teardown-postflight.txt` (5,651 B); 8 screenshots (`q02-logged-in-{1920,1440,768,360,320}-control.png`, `q02-logged-in-zoom-equiv-720dsf2.png`, `q02-logged-in-status-view.png`, `q02-logged-out-state.png`). Secret scans clean (8 PNGs binary-safe 0 hits; both text files 0 credential literals).

## Results (all PASS)

1. Login via real keyboard: Tab×2 → `#token` (skip link first) → typed password → Enter → `#workspace-nav` visible. Session in `sessionStorage` key `nexus.management.session`; survives reloads.
2. Width sweep — no document-level overflow (scrollWidth ≤ innerWidth): 320 (305), 360 (345), 768 (768), 1440 (1440), 1920 (1920).
3. 1920 accessibility: 30 visible controls all accessible names; 20 visible buttons ≥44px (INV09); contrast 6.31 body / 11.51 h1 (≥4.5:1); landmarks main/banner/4 nav; `#status-summary` = "Unconfigured — no services saved" with `.nx-unknown`.
4. Honest empty states: "No services configured"; "0 existing profiles inspected · 0 blocked or missing · 0 account setup required · all connectivity unverified"; "Signed in. No runtime action was sent. Service availability remains unknown."; "Runtime control unavailable".
5. Zoom-equivalent leg: CSS viewport 720×450 at DSF=2 (represents 1440×900 at 200% zoom); no horizontal overflow (705 ≤ 720); `#workspace-nav` display:none by responsive design ("Menu" control replaces it) — observed, not a session issue. Recorded as zoom-equivalent emulation, NOT "actual 200% zoom qualified".
6. Keyboard-only flow: Tab order skip-link → `#nav-control` → `#nav-services`; all `:focus-visible` with 3px solid outline rgb(36,90,145).
7. Reduced-motion guard: `prefers-reduced-motion: reduce` matches; sampled elements (button/nav/#workspace-nav/.nx-btn/a/input) transitionDuration 0s, animationDuration 0s; 0 active animations document-wide.
8. UX05/INV10 honest anchors (Status view, h1 "Service status"): `#status-summary` = "Unconfigured — no services saved"; history panel = "History and incident coverage: not collected. Empty records do not establish an incident-free or available service."; 2 `.nx-unknown` markers. The checklist's expected string "No uptime or outage duration can be inferred" did NOT appear verbatim; the semantic equivalent above was observed instead — recorded as an observation, not a failure.
9. Logout leg: `#logout` → login screen restored (h1 "Administrator sign in"), workspace nav hidden, message "Signed out. Local drafts and temporary inputs were cleared. Sign in again with your administrator password."
10. Favicon re-check: `/favicon.ico` returns 401 (cosmetic, persists from L48 precedent); console capture showed 0 entries (capture ended early during an autofill-popup episode; 401 resolved via direct fetch).

## Deviations

- Narrow-width screenshots capture content area (viewport minus ~15px scrollbar): 305px at 320, 345px at 360 — valid evidence.
- Zoom leg recorded as DSF=2 emulation, not actual 200% zoom qualified.
- Console capture ended early (Chrome detached during autofill-popup episode); favicon 401 resolved via direct fetch.
- Session in sessionStorage survives reload; reload-based viewport changes do not log out.

## Teardown (postflight)

- Removed ONLY `nexus-preview-q02-20261220` + `nexus-state-q02-fresh` (ID verified `680d2d8ac790…` before removal). Docker diff: containers 135→134 (exactly the Q02 container), volumes 85→84 (exactly `nexus-state-q02-fresh`), images 42/42 byte-identical. `nexus-state`, `nexus-preview-h17`, `nexus-preview`, both `nexus-audit-*` containers, all images untouched. Zero out-of-scope differences.
- Chat-only admin password destroyed with container + removed volume; no other persistence surface. Evidence `06-teardown-postflight.txt`, secret scan clean.

## Scope

Evidence-level PASS for the Q02 logged-in browser leg only. NOT a Q02 register closure, NOT an H10/H14/H17 closure, no HOLD gate closed, no disposition authored by this lane. Q03 human-owner paired review unclaimed. ND-06 client-routing leg remains NOT_RUN (product gate); G06–G15 holds remain.

Lands as two exact-path commits on top of `e6e4609f` (this receipt; then the CURRENT-STATUS count-128 entry). Local commits only; no push, no merge, no release publication.