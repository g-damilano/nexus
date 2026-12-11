# L120 independent-review audit record — rendered-UI recheck receipt (L66), 2026-12-11

Reviewer: L120 (VALIDATE), single-reviewer audit, advisory to the orchestrator.
Read-only file/git audit. No test runs, no docker, no network, no commits.

## Audit pin

- Audit-start HEAD: `9509d3a166149fa6b28782aa042cda49833a7fed` (docs(L113) review commit).
- HEAD moved mid-audit (orchestrator, docs-only): `26bf149d9531b254001e1762575c952cec25fe64`
  ("docs(status): fold L116/L117/L119 ... dispatch L121/L122/L123"). All custody checks
  re-run against the new HEAD; results identical.
- Reviewed artifact: `docs/web-control-centre/rendered-ui-recheck-l66-receipt-20261211.md`
  (landing commit `6a174d2e`, sole commit touching it + its evidence dir).
- Reviewed evidence dir: `docs/web-control-centre/evidence/rendered-ui-recheck-l66-20261211/`
  — 12 files enumerated on disk: 10 text (`pin-and-isolation.md`, `launch-output.txt`,
  `health-response.txt`, `root-headers.txt`, `root-body.html`, `dom-captures.md`,
  `network-capture.md`, `console-favicon-record.md`, `status-probe.md`, `teardown.md`)
  + 2 PNG (`l66-01-root-signin.png` 57275 B, `l66-02-skip-link-after-focus.png` 58644 B).
  Matches the receipt's own enumeration exactly.

## Custody / byte-identity

- `git log --oneline -- <receipt> <evidence dir>` → 1 commit (`6a174d2e`).
- `git diff --stat 6a174d2e..HEAD -- <receipt> <evidence dir>` → EMPTY, re-verified at
  both `9509d3a1` and `26bf149d`. Byte-identity landing→HEAD confirmed.
- L66's run pin `147923668f9ca32c94112780d7dec3f6349b0c1b` is an ancestor of current HEAD
  (`git merge-base --is-ancestor` exit 0). L54 `3922ed75` and L57 `838163b8` are both
  ancestors of the pin (exit 0 each) — the receipt's "both fixes predate the pin" holds.
- Current-state corroboration of teardown claims: `H:\nexus-l66-wt` does not exist
  (`Test-Path` false; absent from `git worktree list`); port 18775 has no listener
  (`Get-NetTCPConnection` count 0). Docker never queried by this lane.

## Source verification at HEAD (read-only)

| Receipt/evidence claim | Source check | Result |
|---|---|---|
| Sec-Fetch-Site gate at `server.py:291–292` | `src/nexus/management/server.py` lines 291–292: `Sec-Fetch-Site` not in `(None, "same-origin", "none")` → 403 `Cross-site access is not permitted.` | EXACT match |
| `<link rel="icon" href="/nexus-mark.svg">` in served DOM | `src/nexus/management/static/index.html` line 7 (both at pin-era content and HEAD; file unchanged by post-pin commits affecting this path) | VERIFIED |
| Skip link `href="#main"` + `#main tabindex="-1"` (L54) | index.html line 13 (`<a class="nx-skip" href="#main">Skip to content</a>`), line 25 (`<main id="main" ... tabindex="-1">`) | VERIFIED |
| h1 "Initialise Nexus" / textbox "Installation access code" (pre-login bootstrap phase) | `src/nexus/management/static/app.js` lines 108–109 rewrite `login-title`/`login-secret-label` to exactly those strings | VERIFIED (JS-driven phase, consistent with fresh temp state dir) |
| Served root 30020 bytes | index.html blob 29751 B (LF, `i/lf w/crlf` per `git ls-files --eol`); worktree checkout CRLF: 29751 + 269 lines = 30020 = `root-headers.txt` Content-Length | VERIFIED (arithmetic exact) |
| `GET /nexus-mark.svg` 200, 596 B | worktree file 596 B (blob 587 B LF + CRLF); network-capture row 596 | VERIFIED |
| All 9 network rows' sizes | worktree sizes: components.css 7731, style.css 2399, app.js 147476, icons.svg 5114, tokens.css 1450 — all match `network-capture.md` exactly | VERIFIED |
| `/favicon.ico` deliberately not public → 401 `Local login required.` | server.py lines 296–302: public set is `{/, /health, /status, /api/login, /api/auth}` + ASSETS; `/favicon.ico` not in either → 401 | VERIFIED |
| `/status` contract `nexus.status-projection/1` | `src/nexus/management/status_projection.py` line 27 `CONTRACT = "nexus.status-projection/1"`; server.py line 391 comment | VERIFIED |
| Status body matches L61 frozen oracle | L61 receipt line 134 describes identical shape (overall unknown, answerable true, management observed/operational, routing ingress/egress unknown/unavailable, dns unconfigured, fixture_only true, all flags false); L61 also covers POST 403 / HEAD 200 / `?probe=1` 400 (receipt's non-scope note accurate) | VERIFIED (cross-receipt) |
| L48 check-6 / check-9 quotes | L48 receipt lines 28 and 31 quote the deviation and the favicon-401 console error verbatim | VERIFIED (cross-receipt) |
| L57 option (a) + post-edit index.html 30020 B + Safari caveat open | L57 receipt lines 40–43, 67 (30020 bytes), 156–157 (Safari caveat) | VERIFIED (cross-receipt) |
| HEAD-drift note `2b687921` docs-only | `git show --stat 2b687921` → single file `docs/web-control-centre/CURRENT-STATUS.md` +58 | VERIFIED |
| PNG screenshots 1920×889 | IHDR decode of both files: 1920×889, valid PNG signature, sizes 57275 / 58644 B | VERIFIED |

No source drift found: every markup/asset/line citation in the receipt exists as stated
at the pin and remains valid at current HEAD.

## Evidence-fidelity findings (advisory, no fix applied)

1. **`root-body.html` is a re-encoded transcription, not a byte-faithful capture.**
   On disk: 30059 B, UTF-8 BOM present, all 270 line endings CRLF. The title region
   carries bytes `c3 82 c2 b7` ("Â·") where the source blob carries `c2 b7` ("·") —
   classic UTF-8-decoded-as-cp1252 double-encoding. 8 such mojibake sequences; 34
   non-ASCII characters total on both sides. ASCII-projection comparison
   (non-ASCII stripped, trailing whitespace trimmed): evidence 29984 chars vs source
   HEAD 29984 chars — IDENTICAL. Conclusion: substantive markup content matches the
   served source exactly; the file's byte length (30059) does not equal the claimed
   served length (30020, which is separately and exactly backed by `root-headers.txt`
   Content-Length + the CRLF arithmetic above). The receipt cites `root-body.html`
   under "Server: 200, 30020 bytes" — the length claim stands on the headers file;
   the body file is evidence of content/structure, with an encoding artifact.
2. **No HTTP status lines captured.** `health-response.txt` and `root-headers.txt`
   contain headers only (no `HTTP/1.1 200 OK` line). The 200 claims rest on
   Content-Length/body-shape corroboration (`{"management": "available"}` = 27 B =
   the recorded Content-Length) plus narrative record. Same class as prior-lane
   advisory A-3 (narrative-record vs raw-capture), non-load-bearing.
3. **Console/network captures are summaries, not raw captures** — the evidence files
   say so explicitly (`network-capture.md`: `bodies: false`, summarized; console
   record: 0 entries narrative). Accepted as recorded; zero-entry console claim is
   not independently re-derivable post-hoc.

## Credential scan (independent re-scan)

Pattern sweep (password/secret/bearer/api-key/private-key/token-value/40+ char
base64-ish strings) over all 10 text evidence files + the receipt:

- Hits: 4, ALL commit SHAs (`14792366…` ×3 incl. pin-and-isolation, `2b687921…` ×1) —
  the known false-positive class (git SHAs are 40-hex). Classified, not echoed as secrets.
- `launch-output.txt`: contains the *path* to `bootstrap-token` (a Temp-dir filename),
  never the value — matches the receipt's own classification.
- `network-capture.md`: `token=[redacted]` — the capture tool's automatic redaction
  placeholder, not a credential.
- `root-body.html`: "Password or access code" — static markup label string.
- PNGs: binary; signature + IHDR verified; no text-layer credential patterns applicable.

Result: **zero real credential hits.** The receipt's credential-scan section is accurate,
including its self-description of the false-positive classes.

## This lane's writes

Exactly two boundary paths:
- `docs/web-control-centre/independent-review-l120-receipt-20261211.md`
- `docs/web-control-centre/evidence/independent-review-l120-20261211/` (this file)

Scratch byte-comparison temp files were created under
`C:\Users\giaco\AppData\Local\Temp` (outside the repo) during the root-body fidelity
check and deleted afterwards (`Get-ChildItem -Filter l120-*` count = 0). No repo file
outside the two boundary paths was created, modified, staged or deleted
(`git status --porcelain` at audit start: clean; at audit close: only the two
untracked boundary paths).
