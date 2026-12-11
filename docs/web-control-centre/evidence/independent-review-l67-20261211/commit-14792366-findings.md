# L67 independent review — commit 14792366 (ND-08 login-free /status route)

Reviewer: L67 (VALIDATE), single-reviewer independent code review of committed blobs only.
Review pin: HEAD `d1fa5461689d734dc3064270b91b45cb0c530300` (branch `feature/web-control-centre-v01`);
commit under review: `147923668f9ca32c94112780d7dec3f6349b0c1b`.
All source references below are to `git show 14792366:<path>` blobs, never the dirty working tree.

## Verdict: CLEAN (2 advisory observations, no findings requiring action)

## Evidence

### Boundary (f)
`git diff --name-only 14792366^ 14792366` → exactly:
- `src/nexus/management/server.py`, `nexus/management/server.py` (mirror)
- `src/nexus/management/status_projection.py`, `nexus/management/status_projection.py` (new)
- `tests/test_management_status_route.py` (new)
- receipt `docs/web-control-centre/nd08-status-route-l61-receipt-20261211.md`
- 22 evidence files under `docs/web-control-centre/evidence/nd08-status-route-l61-20261211/`

All declared. No stray writes. No register/CURRENT-STATUS/other-lane files touched.

### Public-set membership and no other surface widened (b)
Committed blob `1f46d30fa5ca83f2417a22b9f8e41e26e152481b` (src and nexus server.py, identical):
- line 297: `request.path in {"/", "/health", "/status", "/api/login", "/api/auth"}` or
  `request.path.removeprefix("/") in ASSETS` — exactly the claimed membership plus static assets.
- The full diff of server.py contains only: import (line 28), public-set addition with ND-08
  comment (lines 293–297), the `status` handler (lines 388–407), and registration
  `app.router.add_get("/status", status)` (line 946). No other route, middleware or session
  logic changed. Internal `/api/status` remains session-gated (test asserts 401 at
  tests/test_management_status_route.py lines 224–225).

### Handler cannot reflect request input (b)
Blob lines 388–407: handler body constructs a literal `observations` dict
(`management: observed/operational`, `routing_ingress/routing_egress: unavailable`,
`dns_configured: False`) and returns `web.json_response(project_status(observations))`.
No `request` attribute (path, query, headers, body) is read anywhere in the handler.
GET-only registration; query strings are rejected upstream with 400 by existing middleware
(test line 178–185).

### Sanitization by construction (a, b)
Blob `6f3160884d3791df05b3ce29bd2aefb53251c251` (status_projection.py):
- Output contains only keys/values from fixed tuples (`CORE_COMPONENTS`, `OBSERVED_STATES`,
  `EVIDENCE_STATES`, `STATES`, `DESIGNS`); unknown/extra observation fields are never iterated
  (loop is over `CORE_COMPONENTS` only, lines 129–131); free-text and hostile payloads cannot
  be echoed because nothing caller-supplied is copied into the result.
- Fail-closed: non-dict input and malformed observations raise `StatusProjectionRefusal`
  (lines 111–112, 141–142); unavailable/stale never aggregate green (lines 144–155).

### Flags / fail-closed (c)
- All seven FLAGS emitted `False` in every projection result (lines 125, 171, 241);
  test asserts `payload["flags"] == {flag: False for ...}` (test line 136) and the frozen
  oracle literal includes all-false flags (test lines 65–69).
- Route response carries `fixture_only: true` and `overall: "unknown"` — absence of evidence
  never green.

### Mirror parity at commit (d)
Blob IDs at 14792366 (via `git rev-parse`):
- `src/nexus/management/status_projection.py` = `nexus/management/status_projection.py` =
  `scripts/management_status_projection.py` = `6f316088...` → three-copy parity holds.
  (The scripts copy pre-existed from 46f4e535 with the identical blob; the commit did not
  modify it — parity preserved, claim accurate.)
- `src/nexus/management/server.py` = `nexus/management/server.py` = `1f46d30f...`.
- SHA-256 cross-check: projection blob bytes hash to
  `27EC7D57840EC3C85B4998058B842A090FB794018B784EF8D3FF60E12FF58715` — matches receipt §3/§6.
  server.py blob bytes hash to `2741861D...` (LF-normalized index form); the receipt's
  `A829EDBE...` matches the working-tree CRLF file (`git ls-files --eol` shows `i/lf w/crlf`,
  `core.autocrlf=true`, `.gitattributes text=auto`). Receipt is accurate; the two digests are
  the same content under the repo's newline policy, not a discrepancy.

### Oracle strength (a)
8 tests in `tests/test_management_status_route.py` (static count = 8; runtime replay = 8 passed):
- `test_status_route_is_public_login_free_and_matches_frozen_oracle` (line 112): asserts the
  response equals a LITERAL frozen payload `EXPECTED_STATUS` (lines 53–70), no cookie/CSRF/origin.
  Strong: removing `/status` from the public set yields 401 (fail), any projection drift breaks
  exact equality (fail). Not tautological.
- `test_status_route_is_fail_closed_and_never_green` (line 126): overall unknown, all flags
  false, vocabulary containment, routing components unknown/unavailable. Strong.
- `test_status_route_response_contains_no_hostile_canaries` (line 160): 12 canary strings absent
  from the serialized body + bounded key sets. Advisory: the canaries are not injected into the
  request (input cannot reach the projection by construction), so this is a leakage-absence
  check, not an injection test; the real sanitization oracle is the frozen-payload equality
  above plus the query-400 test. Would still pass if the canary list were emptied — the
  guarantee it checks is carried by the stronger tests. No action needed.
- `test_status_route_rejects_query_parameters_like_every_other_route` (line 178): 400.
- `test_status_route_is_read_only_get_head_and_preserves_non_get_conventions` (line 188):
  HEAD 200, POST 403 same-origin, POST 403 CSRF, authenticated POST 405, PUT 405. Strong.
- `test_existing_health_and_session_gated_apis_are_unchanged` (line 215): /health 200 unchanged,
  /api/status + /api/inventory + /api/configuration + /api/session all 401, token file present
  and unconsumed, token value absent from /status body. Strong.
- `test_packaged_projection_copy_matches_fixture_seam_and_mirror_byte_for_byte` (line 237):
  byte equality of all three copies. Strong.
- `test_status_route_server_slice_files_are_mirror_parity` (line 245): byte equality + source
  facts. Advisory: the final assert `'"/status"' in source` (line 252) is weakly tautological
  (the route-registration line alone contains the string), but public membership is
  functionally proven by the login-free 200 test at line 112. No action needed.

### Receipt accuracy (e)
Every claimed number reproduced from the committed evidence directory:
- new route suite: `after-test_management_status_route.txt` → "8 passed", both guard lines verbatim.
- regression: status_projection 31, server 16 (+1 warning), linux_server_package 28,
  log_access_seam 45, bootstrap_journey 41; batch-composition baseline and after both
  "5 failed, 37 passed" with the identical FAILED name
  (`test_all_94_composed_package_members_and_mirrors_are_closed`) — pre-existing, recorded not weakened.
- Line refs in receipt §3 verified against the blob: import line 28 ✓, public block lines
  293–299 (membership at 297) ✓, handler 388–407 ✓, registration 946 ✓.
- Credential-scan §9 claim verified independently: server.py lines 142/414 are pre-existing
  assignments (`token = request.headers.get(...)`, `password = body.get("password")`) outside
  the diff hunks; the only test-file pattern hits are the declared fake canaries. No added line
  in the commit matches a credential pattern. No credential literals anywhere in the commit.
- Runtime replay at the pin from detached worktree `H:\nexus-l67-wt`: 8 passed exit 0;
  adjacent 31 passed and 16 passed exit 0 (see test-captures.txt).

### Advisory observations (not findings)
1. The management component is hardcoded `observed/operational` in the route handler. The
   response self-labels `fixture_only: true` and overall stays `unknown`; receipt §10 explicitly
   disclaims a qualified health claim. Consistent and honest, but when real probes land, this
   literal must be replaced by actual observation — worth tracking so the hardcode is not
   mistaken for a wired source.
2. Cosmetic: the committed `after-test_management_status_route.txt` capture includes PowerShell
   NativeCommandError noise from stderr redirection around the result lines; counts and guard
   lines are intact.
