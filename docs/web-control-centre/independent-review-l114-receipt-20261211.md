# L114 Independent Soundness Review — ND-08 Status-Route L61 Receipt (2026-12-11)

Lane: **L114 (VALIDATE)** — independent single-reviewer audit of
`docs/web-control-centre/nd08-status-route-l61-receipt-20261211.md` and its evidence dir
`docs/web-control-centre/evidence/nd08-status-route-l61-20261211/` (23 files: 7 `after-*`,
4 `baseline-*`, 12 probe/launch/teardown captures). Read-only file + git audit; no tests run,
no docker, no network, no preview contact (port 8765 untouched), no register/status/ledger edits,
no commits. Orchestrator is sole committer; findings are **advisory**.

Auditor HEAD pin (self-pinned via `git log -1`):
**`97baf0b7d14f43786573200afbf7545a873f3fb6`** on `feature/web-control-centre-v01`.
Evidence: `evidence/independent-review-l114-20261211/l114-audit-20261211.txt`.

## Verdicts per review question

| # | Question | Verdict |
|---|---|---|
| 1 | Claim backing | **SOUND** (all substantive claims trace to cited evidence or re-derivation at HEAD; 2 non-blocking advisories A-1/A-2) |
| 2 | Source verification | **SOUND** (every line/file ref exact at HEAD; zero drift found) |
| 3 | No-closure framing | **SOUND** (explicit non-claims; no gate closure, no register change, no acceptance by inference) |
| 4 | Hygiene + custody | **SOUND** (scan clean modulo known false-positive classes; byte-identity landing→HEAD confirmed; boundary exact) |

## Q1 — Claim-backing table

| Claim (receipt §) | Verification | Backed by |
|---|---|---|
| §1 HEAD pins: lane-start `43cee469`, receipt-time `55a84c24`, lane committed nothing | Ancestry chain `43cee469 → 55a84c24 → 14792366 → HEAD` all verified ancestors; landing commit touches only L61 files + docs | git (re-derived) |
| §2 Spec basis: §0.6 lines 79–85; §0.8 ND-08 row at line 115; l59 reconciliation §3 item 1 | All three spot-checked exact: §0.6 heading "Mandatory server status page — login-free, read-only" at line 79; ND-08 row at line 115; reconciliation Sec.3 item 1 = "ND-08 status-route integration slice (BUILD)" | cited docs (read-only) |
| §2 Seam fixture `nexus.status-projection/1`, 31 tests | Fixture receipt exists; "31 passed" recorded in it; `tests/test_management_status_projection.py` capture shows 31 passed both baseline and after | cited evidence |
| §3.1 scripts/ not packaged; packaged copy landed; 3 copies byte-equal | pyproject.toml lines 48–52: `package-dir = src`, `include = ["nexus","nexus.*"]`; recomputed SHA-256 of all three copies = receipt's `27EC7D57…58715` exactly | git + recomputed hashes |
| §3.2 Import at server.py line 28 | Exact | source at HEAD |
| §3.3 Public membership lines 293–299, `/status` beside `/health`, ND-08 comment | Exact | source at HEAD |
| §3.4 Handler lines 388–407, server-fixed observations, no caller input | Exact: hardcoded `management observed/operational`, `routing_ingress/egress unavailable`, `dns_configured False`; `project_status(observations)` only | source at HEAD |
| §3.5 Registration line 946 `add_get("/status", status)` | Exact | source at HEAD |
| §3.6 Fail-closed `overall: unknown`; `fixture_only: true`; all 7 flags false | Projection precedence lines 144–155 verified (unavailable → unknown); `status-body.json` shows exactly 7 flags all false, `fixture_only: true`, `overall: unknown`, `answerable: true` | source + evidence |
| §3.7 Fence membership-based, `/status` not fenced | qualification_fence.py lines 14–19: `(method, path)` frozenset of 4 API ops; `/status` absent | source at HEAD |
| §4 Before/after table | Probe bodies/headers corroborate each row: 200 frozen payload; `/health` unchanged 200 `{"management": "available"}`; `/api/status` 401 `Local login required.`; `/` 200 shell with `Sign in to Nexus`; POST 403 same-origin; query 400 | probe evidence files |
| §5 Harness guard lines verbatim in every test-capture | Both guard lines present in all 11 test captures (2 hits each); 0 hits in the 12 probe/launch files (consistent with "by nature") | evidence (re-scanned) |
| §5 Test population table (8/31/16+1w/28/5f+37p/45/41) | Every total re-read from capture tails; matches exactly. FAILED name sets baseline vs after: 5 vs 5, identical (Compare-Object) | evidence |
| §5 New-test oracle summary | `tests/test_management_status_route.py` has exactly 8 `def test_`; names/assertions match the summary (frozen payload + `no-store`, fail-closed, canary absence, query 400, 403/403/405 + HEAD 200, health/internal regression, byte-equality, mirror parity) | source at HEAD |
| §5 Endpoint-inventory: linux package line 228 positive assertion; sealed 94-member pin fails identically | Line 228 exact (`assert 'app.router.add_get("/health", health)' in source`); the 94-member test is in both FAILED sets | source + evidence |
| §6 Mirror parity hashes (server pair `A829EDBE…75FF`; projection triple `27EC7D57…58715`) | Both recomputed, exact matches; CRLF count re-derived: 1011 CRLF, 0 bare LF | recomputed |
| §6 Parity asserted in-test (two named tests) | Both test names present in the new test file | source at HEAD |
| §7 Probe table (7 probes, statuses + bodies) | `probe-results.txt` statuses 200/200/401/200/403/200/400 match; each body file matches its expected text | evidence |
| §7 Bootstrap token: 44 B issued, value never read/recorded, file present+unconsumed | Value never appears anywhere (scan clean); launch-stdout shows only the token *path*; **the 44-B size and the post-probe unconsumed check are not in any evidence file** → advisory A-1 | partial (see A-1) |
| §7 Teardown: PID 28360 killed; no LISTENING on 18771; temp dirs removed; logs redirected+deleted; zero `.log` under src/nexus; zero new pyc attributable (two src pyc timestamped 2026-12-11 02:10:45 predate lane); root logs tracked; `*.pyc` gitignored | teardown.txt corroborates PID/TIME_WAIT-only/log-scoping; current filesystem still shows the two src pyc at 02:10:45 (re-derived); `git ls-files` confirms the three root logs tracked; `.gitignore` has `*.pyc` | evidence + re-derivation |
| §8 Write boundary (7 paths changed; others untouched) | Landing commit stat consistent with the listed paths; no other lane's files in the commit | git |
| §9 Credential scan claim (zero credential values; hits only at server.py 142/414 outside diff hunks + test-file fixture canary) | server.py hunks in landing commit are @@25/@@289/@@381/@@918 → lines 142/414 outside; canary present in test file only as fixture vocabulary; auditor's independent scan of receipt+evidence clean (see Q4) | git + independent scan |
| §10 Non-claims | See Q3 | — |

**Unsupported claims: none load-bearing.** Two items rest on lane-asserted observation rather than
recorded evidence (A-1 below); neither is load-bearing to any conclusion.

## Q2 — Source-verification findings (drift check at HEAD)

All ten line/file references in the receipt were checked against the working tree at auditor HEAD:
server.py lines 28, 293–299, 388–407, 946, 142, 414; qualification_fence.py 14–19;
status_projection.py 47–50, 115–126, 144–155; pyproject.toml packaging; test_linux_server_package.py
line 228. **Every reference is exact; no drift between receipt description and current code.**
The `/status` route exists in `src/nexus/management/server.py` exactly as described: public-set
membership, GET-only registration via `add_get`, read-only handler through the projection seam with
server-fixed observations, and the mirror counterpart is byte-identical.

## Q3 — No-closure framing

- §10 explicitly holds open H7/D02/H14-adjacent items (live status-page qualification, logged-out
  browser qualification, seeded-fault qualification, detection timing, exposure scope) under
  G06/G07/G08/G13/G14 authority gates.
- No register change claimed; receipt states register untouched; no gate-closure language anywhere
  in the receipt (checked full text).
- `fixture_only: true` + all-seven-flags-false framing is consistent across §3.6, §7 and §10.
- §10 correctly disclaims method certification / human acceptance by inference.
**Verdict: SOUND — the receipt is a pure BUILD-completion feed; nothing infers closure.**

## Q4 — Hygiene + custody

**Credential scan** (receipt + all 23 evidence files; patterns: JWT-shaped `eyJ…`, private-key
headers, cloud access keys, `password=`/`token=`/`secret=`/`api_key=` assignments, fixture canary):
- **Zero credential values.** Only 2 hits total, both in the receipt prose: line 181 (the receipt's
  own description of its scan pattern list — meta-reference) and line 185 (naming the intentional
  hostile fixture canary from the test file — adversarial fixture vocabulary, known false-positive
  class; value not echoed in this review). All 64-hex strings are SHA-256 digests (recomputed,
  matched) — known false-positive class. Evidence dir is entirely clean.

**Byte-identity (landing → HEAD):** landing commit `14792366`; `git log --oneline 14792366..HEAD --
<receipt path> <evidence dir>` is empty; `git diff --stat 14792366..HEAD -- <same paths>` is empty.
Receipt and evidence are byte-identical to the landing state; working tree copies match HEAD
(`git status` shows them clean). Custody **INTACT**.

**Boundary confirmation:** L114 wrote exactly two paths:
1. `docs/web-control-centre/independent-review-l114-receipt-20261211.md` (this file)
2. `docs/web-control-centre/evidence/independent-review-l114-20261211/l114-audit-20261211.txt`

No other file created or modified; L109/L111/L112/L115 artifacts untouched; CURRENT-STATUS/ledger/
register untouched; no commits/pushes/docker/network/test runs; preview container on 8765 not
contacted. Pre-existing working-tree state (modified CURRENT-STATUS.md, untracked L109/L110 dirs)
was observed and left exactly as found.

## Advisories (non-blocking, orchestrator's call)

- **A-1:** §7's "bootstrap-token (44 B)" size and the post-probe "token file present and
  unconsumed" check are asserted but not recorded in any evidence file (deliberately — the value
  must never be read; the *size* and post-state could have been recorded without the value).
  Not load-bearing; no correction requested.
- **A-2:** §7's pyc-timestamp claim ("2026-12-11 02:10:45 … belong to another actor's non-`-B`
  execution") attributes another actor's run by inference; the timestamps themselves re-derive
  correctly at audit time, but the attribution is observational. Directionally consistent with the
  `-B` discipline recorded elsewhere; advisory only.
- **A-3 (process):** test captures record summary lines but no exit codes; harness references an
  external interpreter path (`J:\GitHub\nexus\.venv`) that is not repo-resolvable. Consistent with
  prior lanes' receipts; noted for future receipt templates.

## Non-claims (this review)

Single-reviewer audit; not independent-agent qualified; no register change; no closure claims
(ND/H/Q gates untouched by this review); findings advisory to the orchestrator; preview and live
deployment untouched; no credential literals written.