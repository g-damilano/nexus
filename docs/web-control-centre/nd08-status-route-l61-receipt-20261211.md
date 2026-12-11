# ND-08 Status-Route Integration — L61 Completion Receipt (2026-12-11)

Lane: **L61 (BUILD)** — wires the landed `nexus.status-projection/1` projection seam
into a read-only, login-free, sanitized `GET /status` route on the management
server. Orchestrator is sole committer; this lane made **zero commits**.

## 1. HEAD pin

- `git rev-parse HEAD` at lane start: **`43cee469035b50e7d518f069857eca09f87ce5cd`**
- Branch: **`feature/web-control-centre-v01`**
- HEAD at receipt time: **`55a84c24fad6c86df264303e2153282579d7b8fc`** — advanced
  during this lane by other lanes' landings (observed; this lane committed nothing
  and touched no file outside its write boundary, §8).

## 2. Spec basis (recorded for the endpoint-membership change)

- `docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md` §0.6 (lines 79–85): the
  mandated login-free sanitized status surface; §0.8 row **ND-08** (line 115):
  "login-free status (parallel design after ND-01; integrate after observed
  probes; UX/developer)".
- `docs/web-control-centre/nd-compliance-reconciliation-l59-20261211.md` §3 item 1
  confirms this slice (ND-08 row §1, row 3 §2).
- Seam contract: `nexus.status-projection/1` (fixture receipt
  `nd-08-status-projection-fixture-slice-20261209.md`, 31 tests landed).
- The public-surface membership change (`/status` added beside `/health`) is
  therefore **spec-mandated and explicit**, never a silent surface change.

## 3. Design notes (file:line refs, post-edit `src/nexus/management/server.py`)

1. **Packaged seam copy.** `scripts/management_status_projection.py` is pure but
   `scripts/` is **not packaged** (pyproject.toml ships only `nexus.*` from `src/`),
   so the production route cannot import `scripts.*`. Landed a byte-identical
   packaged copy `src/nexus/management/status_projection.py` (mirror counterpart
   `nexus/management/status_projection.py`). The fixture module and its 31 tests
   were **not touched**. SHA-256 of all three copies:
   `27EC7D57840EC3C85B4998058B842A090FB794018B784EF8D3FF60E12FF58715`.
2. **Import** — server.py line 28: `from .status_projection import project_status`.
3. **Public membership** — server.py lines 293–299: `"/status"` added to the
   public set with the same posture as `/health` (comment records the ND-08
   basis). Session gate (401) unchanged for every other path.
4. **Handler** — server.py lines 388–407: read-only GET served through
   `project_status` with **server-fixed observations**: management
   `observed/operational` (this serving process's own state — the only evidence
   this surface genuinely holds), routing ingress/egress `unavailable`,
   `dns_configured: False` (projects `unconfigured`, never green). Sanitization
   is by construction: fixed vocabulary only, **no caller input** reaches the
   projection; refusal paths are unreachable from hardcoded observations.
5. **Registration** — server.py line 946: `app.router.add_get("/status", status)`
   (GET-only; HEAD allowed by aiohttp convention). Non-GET follows the existing
   middleware conventions: 403 same-origin before session/CSRF, then router 405.
6. **Fail-closed posture.** Because routing evidence is absent, the projection
   aggregates to `overall: "unknown"` — absence of evidence never yields green
   (seam precedence, projection module lines 144–155). Every payload carries
   `fixture_only: true` and all seven authority flags `false`.
7. **Fence unaffected.** The ND-05 qualification fence is membership-based over
   `(method, path)` pairs (qualification_fence.py lines 14–19); `/status` is not
   a member, so no attestation requirement is introduced.

## 4. Before / after

| Surface | Before | After |
|---|---|---|
| Public login-free paths | `/`, `/health`, `/api/login`, `/api/auth`, static assets | + `/status` (spec-mandated) |
| `GET /status` | 401 `Local login required.` (session-gated) | 200 JSON projection, no session/cookie/origin needed |
| `GET /health` | 200 `{"management": "available"}` | unchanged (regression-tested) |
| `GET /api/status` (internal) | 401 without session | unchanged (distinct from public `/status`; regression-tested) |
| Non-GET `/status` | n/a | 403 same-origin (no origin) → 403 CSRF gate (no session) → 405 (authenticated, unregistered method) |
| Query string on `/status` | n/a | 400 (existing convention, projection module never sees it) |

## 5. Test results (exact harness, verbatim guard lines)

Harness (every run, from repo root):
`$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <nodeid>`

Guard lines (verbatim; the harness redacts the absolute path to `<repo>`):

```
Packaged imports: <repo>/src/nexus; offline guard active
Offline guard blocked events: []
```

Both lines present verbatim in **every test-capture file** in the evidence
directory (7 `after-*` + 4 `baseline-*` captures, verified); the probe/launch
captures are HTTP/process outputs and carry no guard lines by nature.

| Population | Baseline (pre-edit) | After | Delta |
|---|---|---|---|
| `tests/test_management_status_route.py` (new, L61) | n/a | **8 passed** | +8 (new oracle family) |
| `tests/test_management_status_projection.py` | 31 passed | **31 passed** | 0 |
| `tests/test_management_server.py` | 16 passed, 1 warning | **16 passed, 1 warning** | 0 |
| `tests/test_linux_server_package.py` | 28 passed | **28 passed** | 0 |
| `tests/test_management_batch_composition.py` | **5 failed, 37 passed** | **5 failed, 37 passed** | 0 — identical FAILED name set, pre-existing at HEAD (L54-era static-asset drift incl. the sealed 94-member inventory pin); recorded, not touched, not weakened |
| `tests/test_log_access_seam.py` | not run at baseline | **45 passed** | seam placement intact |
| `tests/test_management_bootstrap_journey.py` | not run at baseline | **41 passed** | journey declarations intact |

New-test oracle summary (`tests/test_management_status_route.py`, frozen before
replay): login-free 200 with exact frozen payload + `Cache-Control: no-store`;
fail-closed non-green (`overall: unknown`, unavailable routing probes, unconfigured
DNS, vocabulary containment incl. seam-defined `unconfigured`); hostile-canary
absence (same 12-canary vocabulary as the fixture family) + bounded key sets;
query-parameter 400; read-only non-GET conventions (403/403/405, HEAD 200);
health/internal-API regression + token unconsumed; packaged-copy/fixture-seam
byte equality; mirror parity + explicit source facts for the route registration.

**Endpoint-inventory tests:** no exhaustive enumeration pin required update.
`test_linux_server_package.py` line 228 is a positive assertion
(`add_get("/health", health)` still present — passes). The sealed
batch-composition inventory pin fails identically before and after (pre-existing;
recorded above rather than weakened). No NOT_RUN forced by this slice.

## 6. Mirror parity (SHA-256, byte equality verified)

| Pair | SHA-256 | Equal |
|---|---|---|
| `src/nexus/management/server.py` ↔ `nexus/management/server.py` | `A829EDBEAF66413BEC3AD6B2245FC6D9BBA070F184B9B43E39D3776C8FDD75FF` | yes |
| `src/nexus/management/status_projection.py` ↔ `nexus/management/status_projection.py` ↔ `scripts/management_status_projection.py` | `27EC7D57840EC3C85B4998058B842A090FB794018B784EF8D3FF60E12FF58715` | yes (all three) |

`server.py` CRLF convention preserved (1011 CRLF, 0 bare LF after edits);
projection copies keep the fixture module's LF bytes unchanged. Parity is also
asserted in-test (`test_status_route_server_slice_files_are_mirror_parity`,
`test_packaged_projection_copy_matches_fixture_seam_and_mirror_byte_for_byte`).

## 7. Isolated-run probe (port 18771, no docker, no preview touched)

Method (L52c-style): neutral cwd, `PYTHONPATH=<repo>\src`, import-path
qualification (`nexus.__file__` and `nexus.management.bootstrap.__file__`
resolve under `src/nexus`, not the root mirror or the foreign editable install),
`-B -u`, `NEXUS_LOG_DIR` redirected to a temp dir, fresh temp state dir,
`--port 18771` (verified free before and after; no LAN flags → loopback-only
bind; ready banner `Local management: http://127.0.0.1:18771/` observed).

| Probe | Expected | Observed |
|---|---|---|
| `GET /status` (no cookie, no origin) | 200 frozen payload | **200** — body byte-matches the frozen oracle (contract `nexus.status-projection/1`, `overall: unknown`, `answerable: true`, management observed/operational, routing ingress/egress unknown/unavailable, dns unconfigured, `fixture_only: true`, all flags false) |
| `GET /health` | 200 | **200** `{"management": "available"}` |
| `GET /api/status` (no cookie) | 401 | **401** `Local login required.` |
| `GET /` | 200 shell | **200**, contains `Sign in to Nexus` |
| `POST /status` (no origin) | 403 | **403** `A same-origin browser request is required.` |
| `HEAD /status` | 200 | **200** |
| `GET /status?probe=1` | 400 | **400** |

Bootstrap-token qualification: fresh state issued `bootstrap-token` (44 B) +
`bootstrap-auth.json` — **values never read or recorded**; `/status` was served
without any token interaction and the token file was verified present and
unconsumed after the probes.

Teardown (all verified): PID 28360 killed, not alive; **no LISTENING** on 18771
(only client-side TIME_WAIT entries from the probes' ephemeral ports, kernel
state that clears automatically — no listener residue); temp state+log dir
removed; redirected logs (`nexus_debug.log`, `nexus_info.log`) written **only**
inside the temp `NEXUS_LOG_DIR` and deleted with it; **zero `.log` files under
`src/` or `nexus/`**; **zero new `.pyc`** attributable to this lane (every
invocation `-B`; the probe imported `server`/`status_projection` yet no such
pyc exists — the two `src` pyc files timestamped 2026-12-11 02:10:45 predate
this lane's runs and belong to another actor's non-`-B` execution; mirror pyc
and repo-root logs are dated 2026-09-12, pre-existing; the three root logs are
tracked files, untouched). `*.pyc` is gitignored (`*.pyc` rule verified).

## 8. Write boundary confirmation

Changed by this lane only:
- `src/nexus/management/server.py` (modified), `nexus/management/server.py` (mirror)
- `src/nexus/management/status_projection.py` (new), `nexus/management/status_projection.py` (new)
- `tests/test_management_status_route.py` (new)
- `docs/web-control-centre/nd08-status-route-l61-receipt-20261211.md` (this file)
- `docs/web-control-centre/evidence/nd08-status-route-l61-20261211/` (evidence)

Preserved untouched: other lanes' working-tree artifacts observed at lane start
and during the lane (`scripts/management_topology_preflight.py`,
`tests/test_management_topology_preflight.py`,
`tests/test_management_no_login_posture.py`,
`scripts/management_deployment_transaction.py`,
`tests/test_management_deployment_transaction.py`, L45c/L60 evidence dirs).
No edits to `UX-ACCEPTANCE-REGISTER-v1.json`, `CURRENT-STATUS.md`, `index.html`,
`test_management_visual_contract.py`, ledger files, or any other lane's
receipts/evidence. No commits, no pushes.

## 9. Credential scan

Scan of every file written by this lane (source, mirror, tests, receipt, all
evidence files) against JWT/private-key/cloud-token/`password=`/`token=`
patterns: **zero credential values**. The only pattern hits are (a) pre-existing
code variable assignments in `server.py` lines 142/414 (outside this lane's
diff hunks — verified no added line matches), and (b) the intentional hostile
fixture canary `"password=hunter2-fixture"` in the new test file. Bootstrap
token value never read at any point.

## 10. Non-claims (held open)

- **No H7/D02/H14 closure claimed.** Live status-page qualification, logged-out
  browser qualification, seeded-fault qualification on a live host, detection
  timing and exposure scope remain authority-gated (G06/G07/G08/G13/G14); the
  payload itself declares `fixture_only: true` and all seven flags false.
- **Independent-responder and independent-monitor designs remain deferred**
  (separate deployment authority; seam lines 47–50, 115–126).
- **Preview unchanged:** the running preview image predates this change and will
  not serve `/status` until a future rebuild; no container was touched by this
  lane. Live deployment, live VPN operation and release publication are out of
  scope and untouched.
- The management component's `operational` state is the serving process's own
  observed state only — it is not a qualified health claim, and the overall
  projection stays `unknown` while routing evidence is absent.
- No method certification or human acceptance by inference; register untouched.
