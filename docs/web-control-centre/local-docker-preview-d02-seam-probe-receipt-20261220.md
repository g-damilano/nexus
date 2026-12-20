# LOCAL-DOCKER preview D02 log-source seam probe receipt (2026-12-20)

Bounded slice: H11-scope seam probe of the D02 real log-source seam on the
running owner-authorized local Docker preview (container `nexus-preview`,
image `nexus-management:development` = `96c9be8c5621`, rebuilt from HEAD
`29f0a5b8`). LOGIN-FREE, zero mutations. Records seam behavior only;
NOT a D02 closure; closes no HOLD gate.

## Scope and constraints

- H11 lane per the 2026-12-10 owner scope revision
  (remaining-slice-ledger-20261209.md line 81): login-free probe of the
  log-source seam. No credential created or reset; volume NOT re-initialised;
  no login/session established.
- Zero mutations: no repo file edited, no git command run, no container
  touched except read-only inspection (docker ps / docker inspect / docker
  logs), no volume touched. Audit lanes and stale artifacts untouched.
- HTTP legs via curl.exe against http://127.0.0.1:8765 (host publication of
  nexus-preview 8766/tcp).

## Actions executed

1. Preflight (01-preflight.txt): container `fc777e240479` Up, image
   `sha256:96c9be8c5621...` (matches the rebuild), ports
   127.0.0.1:8765->8766/tcp; stale/audit containers and volume untouched.
2. Leg 1 GET /status (02-status-public.txt): HTTP 200, contract
   `nexus.status-projection/2`, `Vary: Accept` present, 985-byte sanitized
   body - no log entries, no log-source fields, no paths, no secrets.
3. Leg 2 GET /health (02-status-public.txt): HTTP 200
   `{"management": "available"}`.
4. Legs 3-5 runtime-log routes unauth (03-runtime-logs-unauth.txt): GET
   /api/runtime-logs, GET /api/runtime-logs/export, POST /api/runtime-logs/query
   all -> HTTP 401 `Local login required.` before any handler logic.
5. Leg 6 container logs (04-container-logs.txt): `docker logs --tail 60` shows
   only the three expected startup lines; clean boot; no log-source attach
   error, no traceback; RestartCount 0.
6. Source-level seam proof (05-source-seam-proof.txt): 9 verbatim excerpts -
   container path `container_transport.py:98-115` and native path
   `bootstrap.py:359-367` pass no `runtime_log_source`/`runtime_log_backend`;
   `runtime_log_backend` referenced only inside `server.py` (5 matches:
   signature 802, docstring 819, exclusion 822, ownership 835, attach 1849);
   handler `server.py:1613-1629` / `1631-1657`.

## Result: seam present and honest

- Neither deployment path attaches a log source in HEAD, so the preview's
  `manager.runtime_log_source` is None; boot is clean with no attach error.
- The login-free public surface exposes only the sanitized projection/2.
- All three runtime-log routes reject unauthenticated callers with 401.
- Were a source attached and failing, the handler returns 503
  `{"error":"Runtime log source unavailable.","state":"unavailable",
  "coverage":"connection_executor_attempt_failure_only"}` with no exception
  text (proven at source level; the authenticated 503-leg was NOT exercised
  live - H11 scope is login-free and creating preview credentials would
  require an unauthorised volume re-init).

## Scope boundaries

- H11 seam probe only. D02 full closure remains HOLD/NOT_DELIVERED per
  UX-ACCEPTANCE-REGISTER-v1.json. No acceptance register entry qualified.
- The authenticated 503-leg behavior is proven at source level and covered by
  the existing offline contract test population
  (tests/test_runtime_log_ui_contract.py); not exercised live here.
- No source change; docs-only increment. No push, no merge, no release.