# L120 independent-review receipt — rendered-UI recheck receipt (L66), 2026-12-11

Lane: L120 (VALIDATE). Scope: independent soundness review of
`docs/web-control-centre/rendered-ui-recheck-l66-receipt-20261211.md` + its evidence dir
(`docs/web-control-centre/evidence/rendered-ui-recheck-l66-20261211/`, 12 files
enumerated). Read-only file/git audit only: no test runs, no docker, no network, no
commits, no register edits. Findings are advisory to the orchestrator. Single-reviewer
audit; no closure claims of any kind. Detail: `evidence/independent-review-l120-20261211/audit-record.md`.

## Pin

- Audit-start HEAD: `9509d3a166149fa6b28782aa042cda49833a7fed`; HEAD moved mid-audit
  (orchestrator docs-only) to `26bf149d9531b254001e1762575c952cec25fe64`. All custody
  checks re-run at both; results identical.
- L66 run pin `14792366…` (L61 ND-08 /status landing) confirmed as ancestor of HEAD;
  L54 `3922ed75` and L57 `838163b8` confirmed as ancestors of the pin.

## Per-question verdicts

### Q1 — Claim backing: **SOUND** (3 advisories, none load-bearing)

Every substantive claim in the L66 receipt was traced to cited evidence or source; the
full claim-backing table is in the audit record. Summary:

- All 5 check dispositions (root render, skip-link focus, icon link, console clean,
  /status 200) are backed: header captures, DOM captures, network summary, console
  record, status probe, PNG screenshots (valid, 1920×889, exact byte sizes as claimed).
- Cross-receipt claims verified verbatim against L48 (check-6 deviation, check-9
  favicon-401), L57 (option (a), 30020-byte post-edit index.html, Safari caveat open),
  L61 (frozen-oracle shape; POST/HEAD/`?probe=1` coverage justifying L66's non-scope).
- The 30020-byte served-root claim is exactly reproducible from source arithmetic
  (blob 29751 B LF + 269 CRLF conversions = 30020 = recorded Content-Length).
- No unsupported substantive claim found. Advisories:
  - **A-1**: `root-body.html` is a re-encoded transcription (UTF-8 BOM + 8 cp1252
    double-encoding artifacts, 30059 B on disk vs 30020 B served). Its ASCII projection
    is character-for-character identical to HEAD `index.html`, so content claims stand;
    but the file is not byte-faithful and the receipt cites it alongside the length
    claim. Length claim is independently backed by `root-headers.txt`; artifact is
    evidence hygiene, not a false claim.
  - **A-2**: no HTTP status lines captured in `health-response.txt`/`root-headers.txt`;
    200 claims rest on Content-Length/body-shape corroboration + narrative (prior-lane
    A-3 class, non-load-bearing).
  - **A-3**: console/network captures are explicit summaries (`bodies: false`), not raw
    captures; the zero-entry console claim is not post-hoc re-derivable. Recorded as
    such by L66 itself — honest, but weak as raw evidence.

### Q2 — Source verification: **SOUND** (no drift)

Spot-checks at HEAD (read-only), all exact: `server.py:291–292` Sec-Fetch-Site gate
(line-for-line match); `index.html:7` icon link, `:13` skip link, `:25` `#main
tabindex="-1"`; `app.js:108–109` "Initialise Nexus"/"Installation access code"
(JS-driven pre-login phase — consistent with the fresh temp state dir); `/favicon.ico`
absent from the public set (server.py:296–302) → 401 by design;
`status_projection.py:27` contract string; all six static-asset worktree sizes match
the network capture exactly (596/7731/2399/147476/5114/1450). No described markup or
asset is missing or altered. The only fidelity finding is the A-1 evidence-file
encoding artifact (evidence drift, not source drift).

### Q3 — No-closure framing: **SOUND**

The receipt explicitly states it "closes nothing in the register", claims "No H/Q
register closure", keeps Q02 disposition unchanged, and assigns register handling to
the orchestrator. Its "closed" language is strictly check-level (L48 check-6 deviation
closed *in browser observation*), not gate-level (H9/UX gates untouched). No
acceptance-by-inference: the visual comparison ("matches L48's pre-login shell
description") is descriptive, and the receipt's caveats correctly bound the result
(source run ≠ Docker/Linux route, Chrome-only, single viewport, pre-login only).
Directional-evaluation rule respected. Suitable to feed the H9 UI-chain picture as
directional evidence only.

### Q4 — Hygiene + custody: **SOUND**

- Credential scan independently re-run over all 10 text evidence files + receipt:
  zero real hits. The only pattern matches are the known false-positive classes,
  classified not echoed: 4× 40-hex git SHAs, the token-file *path* in the launch
  banner (never the value), the `token=[redacted]` tool placeholder, and the static
  "Password or access code" markup label. No credential literal created, read or
  recorded by this lane.
- Byte-identity: L66 receipt + evidence dir touched by exactly one commit (`6a174d2e`);
  `git diff --stat 6a174d2e..HEAD -- <paths>` empty at both audit HEADs — byte-identical
  landing→HEAD.
- Teardown corroboration from current state: `H:\nexus-l66-wt` gone (not in worktree
  list), port 18775 has no listener. `nexus-preview` (8765) never touched by this lane.
- This lane's writes are exactly the two boundary paths (receipt + evidence dir).
  Byte-comparison scratch files were created under the OS temp dir (outside the repo)
  and deleted (verified count 0); repo porcelain at close shows only the two boundary
  paths as untracked additions.

## Boundary confirmation

Written: `docs/web-control-centre/independent-review-l120-receipt-20261211.md` and
`docs/web-control-centre/evidence/independent-review-l120-20261211/audit-record.md`.
Nothing else created, modified, staged or deleted. No commits, no pushes, no register
edits, no test runs, no docker, no network. L116/L117/L118/L119 artifacts untouched.

## Non-claims

Single-reviewer audit. No register change. No gate-closure or acceptance claim — the
L66 receipt is assessed as SOUND-with-advisories for the orchestrator's UI-chain
reframe; any disposition of H9/UX gates remains orchestrator territory.
