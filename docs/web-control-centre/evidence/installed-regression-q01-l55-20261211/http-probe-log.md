# HTTP-only installed-app probe log — L55 Q01 (2026-12-11)

Target: live preview `http://127.0.0.1:8765` (installed `nexus-preview`). Read-only GETs only.
No login, no token, no credentials, no POST, no container/volume mutation, no stop/restart/exec.
Timestamps UTC. Records: status, selected headers, byte size only (P2 body exact per memo).

## P1 — GET http://127.0.0.1:8765/

- Request: `GET /` (no headers beyond curl defaults), 2026-12-11T01:52:47Z
- Status: **200 OK**
- Content-Type: `text/html`
- Server: `Python/3.12 aiohttp/3.14.5`
- Content-Length: 29962 bytes (downloaded size 29962)
- Security headers observed: `Cache-Control: no-store`, `Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`
- Doctype check: a follow-up ranged GET (`Range: bytes=0-14`) was issued to confirm the UI doctype
  without persisting the body; **the server ignored the Range header and returned the full body**
  (aiohttp dynamic response). The body was displayed in the lane console only and NOT persisted to
  any file. It begins `<!doctype html>` with `<title>Nexus · Local management</title>` — UI doctype
  confirmed. The body is the pre-login shell (login panel, hidden workspace/advanced panels); it
  contains no credential material, only form labels/fields.
- Matches L50 memo observation (200, text/html, 29,962 bytes, aiohttp/3.14.5) exactly.

## P2 — GET http://127.0.0.1:8765/health

- Request: `GET /health`, 2026-12-11T01:52:47Z
- Status: **200 OK**
- Content-Type: `application/json; charset=utf-8`
- Exact body: `{"management": "available"}` (27 bytes)
- Matches the deployment-spec login-free sanitized status expectation verbatim.

## P3 (negative) — GET http://127.0.0.1:8765/api/status, no session header

- Request: `GET /api/status` with no cookie/session/token, 2026-12-11T01:52:47Z
- Status: **401** (21 bytes body, not recorded per memo "status only")
- Management API auth-gated as expected (L46 case 1 precedent).

## P4 (negative) — GET / with cross-site Sec-Fetch-Site

- Request: `GET /` with header `Sec-Fetch-Site: cross-site`, 2026-12-11T01:52:47Z
- Status: **403** (35 bytes body, not recorded per memo "status only")
- Middleware cross-site block as expected (L48 precedent).

## Summary

| # | Probe | Expected | Observed | Verdict |
|---|-------|----------|----------|---------|
| P1 | GET / | 200, text/html, UI doctype | 200, text/html, doctype confirmed, 29962 B | MATCH |
| P2 | GET /health | 200, {"management": "available"} | 200, exact body | MATCH |
| P3 | GET /api/status (no session) | 401 | 401 | MATCH |
| P4 | GET / cross-site | 403 | 403 | MATCH |

No divergence from expectations → no case-log escalation required for probes (case log still
recorded per dispatch boundary). No credentials used or recorded.
