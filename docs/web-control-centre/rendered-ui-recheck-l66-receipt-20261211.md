# L66 receipt — rendered-UI browser re-verification of L54 + L57 at current source, 2026-12-11

Lane: L66 (VALIDATE). Scope: evidence only — closes the gap L57 explicitly recorded
("browser re-verification vs the pinned preview without image rebuild: NOT possible")
by rendering the CURRENT committed UI from source in a real browser. Q02 / register
dispositions remain orchestrator territory; this lane closes nothing in the register.
No commits, no pushes, no docker — orchestrator is the sole committer.

## Pin, isolation, run

- Pin: `147923668f9ca32c94112780d7dec3f6349b0c1b` (L61 landing; matches the brief's
  expected `14792366...`). Both fixes predate the pin: L54 skip-link `tabindex="-1"`
  (`3922ed75`), L57 explicit icon link (`838163b8`).
- Isolation: detached scratch worktree `H:\nexus-l66-wt` at the pin — the app run saw
  only committed bytes; concurrent lanes' uncommitted `scripts/`/`tests/` edits were
  invisible to it. Import path qualified (`nexus.__file__`, `bootstrap.__file__`,
  `server.__file__` all under `H:\nexus-l66-wt\src\nexus`; neutral cwd, `-B`, temp
  `NEXUS_LOG_DIR`, temp state dir). Details: `evidence/…/pin-and-isolation.md`.
- Run: L52c/L61-style source run, `python -B -u -m nexus.management.bootstrap`,
  loopback port **18775** (verified free before/after). Ready banner observed:
  `Local management: http://127.0.0.1:18775/`. `/health` → 200
  `{"management": "available"}` before any browser work. Bootstrap token issued
  (expected); value never read or used; no login performed — pre-login first-access
  scope, same as L48.
- Browser: Chrome 158 via CDP extension (same browser family as L48). Navigation
  caveat reproduced and worked around exactly as L48 recorded: extension-initiated
  navigation hits the `Sec-Fetch-Site` gate (`server.py:291–292`); same-origin in-page
  navigation (`location.assign('/')` / `location.reload()` from within the origin)
  passes. All browser checks ran same-origin.
- HEAD drift note: main-tree HEAD moved `14792366` → `2b687921` (orchestrator
  docs-only dispatch commit) while this lane ran; pin remains valid ancestor.

## Per-check outcomes

| # | Check | Disposition | Evidence |
|---|-------|-------------|----------|
| 1 | Root page renders (HTTP 200, sign-in shell) | **PASS** | Server: 200, 30020 bytes, full security headers (`root-headers.txt`, `root-body.html`). Browser: h1 "Initialise Nexus", textbox "Installation access code", Sign in button; `l66-01-root-signin.png`; `dom-captures.md` |
| 2 | Skip-link focus (L54) | **PASS** | Tab → focus on "Skip to content" link; Enter → `document.activeElement.id === "main"` (`MAIN`, `tabindex="-1"`, hash `#main`). Before: `BODY`, no hash. L48 check-6 deviation closed in a real browser. `dom-captures.md`, `l66-02-skip-link-after-focus.png` |
| 3 | Icon link (L57) | **PASS** | `<link rel="icon" href="/nexus-mark.svg">` in served DOM, resolves to origin URL. Network: favicon honored — `GET /nexus-mark.svg` **200 `image/svg+xml`** (596 B) during reload; **no `/favicon.ico` request at all** in Chrome 158. Server probe: `/favicon.ico` still **401** (route deliberately not public — L57 design). Safari caveat untested (Chrome-only browser here). `network-capture.md`, `console-favicon-record.md`, `dom-captures.md` |
| 4 | Console clean | **PASS** | **0 console entries** (zero messages/errors/warnings) across the full reload. L48's single favicon-401 console error is gone. `console-favicon-record.md` |
| 5 | `/status` reachability (L61 bonus) | **PASS** | In-page same-origin fetch → **200** `application/json`, coarse contract `nexus.status-projection/1`, `fixture_only: true`, all flags false — matches L61's frozen oracle. Plain server-side GET → 200 identical body. `status-probe.md` |

No check was NOT_RUN within the lane's scope. (Deliberate non-scope, recorded:
POST/HEAD/`?probe=1` variants of `/status` — L61 covered them; post-login panels —
L48 scope note stands; Safari favicon caveat — no Safari available.)

## Observations vs L48 deltas

1. **L48 check 6 deviation (skip link focus not moving) — CLOSED in browser.**
   `#main` now carries `tabindex="-1"` (L54) and Enter on the skip link moves focus
   to it. Verified by `document.activeElement.id` evaluation, not inference.
2. **L48 check 9 error (`favicon.ico` → 401 console error) — GONE.** Chrome 158
   honors the explicit icon link (L57) and never probes `/favicon.ico`; console is
   completely clean. The 401 for the route itself persists by design (server probe).
3. Served root is 30020 bytes — byte-length match to L57's post-edit `index.html`;
   the Docker-preview-era gap L48 ran against is confirmed closed at source level.
4. Same-origin navigation constraint reproduced and worked around identically to L48
   (extension navigation → gate body; in-page navigation → passes). Not a regression.
5. No other deltas observed; page structure/snapshot matches L48's pre-login shell
   description.

## Caveats (honest limits)

- **Local source run ≠ qualified Linux/Docker route.** This verifies current committed
  source in a Windows loopback source run; the Docker preview image and native Linux
  installer routes were not rebuilt or re-tested here (no docker at all, per brief).
- **No H/Q register closure claimed.** Q02 disposition, the L48 check-6/check-9
  delta handling and any register edits stay orchestrator territory; the Q02
  disposition is unchanged by this receipt.
- Chrome-only observation: Safari's implicit-favicon caveat from L57 remains open.
- Single viewport (1920×889 background tab); L48's multi-viewport qualification was
  not repeated here (not required by this slice).
- Pre-login scope only; authenticated panels not exercised.
- Console capture is opt-in and was stopped after the run (tool guidance); network
  capture had `bodies: false` — statuses/headers/sizes are the evidence, not payloads.

## Teardown verification

All verified (`teardown.md`): tab closed; PID 16248 killed and confirmed dead; port
18775 free (no listener); zero `.log` under worktree `src/`+`nexus/` (logs only in
temp `NEXUS_LOG_DIR`, deleted); zero `.pyc` in worktree (`-B`); temp state/log/screenshot
dirs removed (bootstrap token deleted unconsumed, never read); `git worktree remove
--force H:\nexus-l66-wt` exit 0; main-tree porcelain unchanged by this lane except
this receipt + evidence dir; docker never touched.

## Credential scan

Scanned every text file this lane wrote (receipt + 10 of 12 evidence files; the 2
PNGs are binary) for password/secret/token/credential/API-key/bearer/authorization/
private-key patterns: **zero real hits**. All pattern matches were false positives:
static-markup label strings in `root-body.html` (e.g. "Password or access code"),
the *path* to the token file in the launch banner (never the value), the
`token=[redacted]` placeholder from the browse tool's automatic cookie redaction,
and this scan section itself. No credential literal was created, read or recorded.

## Paths written (write boundary)

- `docs/web-control-centre/rendered-ui-recheck-l66-receipt-20261211.md` (this file)
- `docs/web-control-centre/evidence/rendered-ui-recheck-l66-20261211/`:
  `pin-and-isolation.md`, `launch-output.txt`, `health-response.txt`,
  `root-headers.txt`, `root-body.html`, `dom-captures.md`,
  `network-capture.md`, `console-favicon-record.md`, `status-probe.md`,
  `teardown.md`, `l66-01-root-signin.png`, `l66-02-skip-link-after-focus.png`
