# Installed-App Browser Replay — L45 Receipt (2026-12-10)

Lane L45 (VALIDATE) · branch `feature/web-control-centre-v01` · written 2026-12-10 (UTC).
Scope: replay the U01–U08 installed-app/browser L03 cases against the owner-authorized running Docker preview at `http://127.0.0.1:8765/` (container `nexus-preview`), strictly read-only. Case substance is taken verbatim from [ux-l03-requalification-20261209.md](ux-l03-requalification-20261209.md) §3 (lines 63–78), which records the prior **NOT_REPLAYABLE_AT_HEAD** dispositions; the register entry (`design-system/UX-ACCEPTANCE-REGISTER-v1.json`, L03 row) is untouched by this lane.

## 0. Outcome in one paragraph

All eight U-cases are recorded **NOT_RUN** with one exact, evidenced blocker: the bootstrap admin token expired at `2026-12-10T10:44:41Z` — roughly 1h38m before this lane's first HTTP probe — and re-issue requires restarting `nexus-preview`, which the read-only lane constraint forbids; no `admin-auth.json` exists (no password path), and `/api/admin/initialise` is forbidden (durable state change). **No login was attempted anywhere**; the login-failure budget is intact (inferred, counter not directly observable — §5). Everything executable without authentication was executed and is recorded as scoped evidence: 29/29 unauthenticated HTTP probes matched, 5/5 fetch-site gate probes pinned the allowlist exactly, full provenance pinning (87/87 server-side `.py` files and 7/7 served static blobs byte-match the repo at lane-end HEAD), and a real browser render of the initialise screen with zero console entries. Full replay requires the owner actions in §6.

## 1. Boundary honored

- Container `nexus-preview` and volume `nexus-state`: **not stopped, restarted or modified**. Only read-only inspection (`docker exec ... cat/ls`). Container ran continuously since `2026-12-10T10:29:37.456416726Z`; no restart occurred during the lane.
- `/api/admin/initialise`: **never called** (would persist `admin-auth.json`, delete the token file, clear sessions — durable change beyond read-only scope).
- Token value: **never printed** into any file, receipt, log or report; referenced only as "token (redacted)". The `verifier` digest in `bootstrap-auth.json` was likewise deliberately not reproduced (security metadata; `expires_at` uniquely identifies the token instance).
- No speculative/bogus token POSTs to `/api/login`: zero token-bearing login requests were made; the malformed-shape probes in the HTTP suite were refused before token verification (§3.1), so no failure was burned.
- Writes confined to: `docs/web-control-centre/evidence/installed-browser-replay-l45-20261210/` and this receipt. No commits, no pushes, no edits to CURRENT-STATUS.md, ledger, register, source or tests. Other lanes' untracked evidence dir (`h14-image-qualification-l47-20261210/`) untouched.
- Browser: lane-dedicated fresh tab `1092375767`; the pre-existing tab `1092375716` (group `l48-q02`, another lane) was never touched.

## 2. Pins

| Item | Value |
|---|---|
| HEAD at lane start | `ae2fb7c345ba69417506a6c63bec2cdb3aed25ec` |
| HEAD at lane end (re-verified before writing this receipt) | `5a46ed34d68ce93243a55114d670736128b5b2df` |
| Chain between | 8 commits, all docs-only (`CURRENT-STATUS.md`, L46/L48/L49/L50 receipts + evidence, lane refills); zero `src/` or `tests/` changes anywhere in the chain |
| Container | `nexus-preview`, running, image `nexus-management:development`, cmd `["--container-gateway"]`, ports `127.0.0.1:8765->8766/tcp`, `NEXUS_STATE_DIR=/var/lib/nexus`, started `2026-12-10T10:29:37.456416726Z`, never restarted |
| State dir at lane end | `.management.lock` (1 B), `bootstrap-auth.json` (114 B), `bootstrap-token` (44 B), `configuration.json` (49 B), `credential.key` (45 B), `diagnostic-history/`, `profiles/`, `nexus_debug.log` (0 B), `nexus_info.log` (0 B); **no `admin-auth.json`** — all mtimes 2026-12-10 10:29, unchanged throughout the lane |

## 3. Evidence executed (scoped, unauthenticated)

### 3.1 Unauthenticated HTTP suite — 29/29 matched (`public-http-checks.json`)

Run `2026-12-10T12:22:31Z`→`12:22:32Z`, 29 probes, 0 mismatches. Highlights (exact expectations/observations in the file): `GET /` serves the app document with the full security-header set; security headers attach to **every** response including 401/400/403; `/api/auth` → `{"mode": "bootstrap", "remember_days": 0, "setup_required": true}`; query strings on `/api/*` → 400 (session-gate check precedes query handling); no query → 401. All `/api/login` probes were malformed-shape probes (bad content-type/parse/duplicate/object-shape/same-origin) refused **before** `state.consume_login` (server.py `_json` 954–974, `protect` 299–305) — zero failures burned (inference basis in §5).

### 3.2 Fetch-site gate suite — 5/5 matched (`fetch-site-probes.json`)

Pins the `server.py:290` allowlist `{None, same-origin, none}` exactly: no header → 200; `none` → 200; `same-origin` → 200; `same-site` → 403; `cross-site` → 403 (body: "Cross-site access is not permitted."). All probes are `GET /` (public route); no session, no login contact.

### 3.3 Provenance — full byte match at lane-end HEAD (`provenance.json`)

- **7/7 served static blobs MATCH** the repo (app.js 147476 B `36d077ef1ab4e67a`, index.html 29962 B `a27759480068d236`, style.css, tokens.css, components.css, nexus-mark.svg, icons.svg — sizes+digests in the file).
- **87/87 server-side `.py` files MATCH** (DIFF 0, NOT-IN-REPO-SRC 0, REPO-ONLY 0).
- Identical all-MATCH results at intermediate pins `9ada5bf1`, `90f56d3f`, `62b8b9fb`; the docs-only deltas cannot affect `src/nexus` bytes.
- Conclusion: the running preview serves exactly the bytes of the pinned repo checkout at `5a46ed34`; every observation below describes that code.

### 3.4 Browser render — achieved, initialise screen (`browser-observation.json`, `browser-initialise-screen.png`)

- Automation-initiated `navigate` to the app returned **403** "Cross-site access is not permitted." — network capture at `2026-12-10T12:41:28.695Z` proves the request carried `Sec-Fetch-Site: cross-site`, no Referer, no Origin. The server correctly refused it per the line-290 allowlist (whose correctness is independently proven by §3.2). **This is an automation-context artifact, not an app defect.**
- In-page `location.reload()` (same-origin) → **200**; the app renders: heading "Initialise Nexus", paragraphs, textbox "Installation access code", button "Sign in"; `document.title` = "Nexus · Local management". Screenshot `browser-initialise-screen.png`, 1920×945 px, 59060 B.
- Console capture across the reload window: **0 entries** — no uncaught errors, no CSP violations.
- Favicon request inside the capture: `Sec-Fetch-Site: same-origin` → 401 (passes the fetch-site gate, no session → session gate) — consistent with §3.2's gate-order reading.
- The access-code field was **deliberately left empty** and "Sign in" never clicked: an expired-token submission would reach `consume_login` and increment `login_failures` (server.py:426–430).
- Why the initialise screen (not the workspace): `/api/auth` reports `setup_required: true` (no `admin-auth.json`), and the app keeps the session gated behind initialisation (app.js:2424–2430, 2560–2564).

## 4. Per-case disposition, U01–U08

Case substance verbatim from the requalification receipt §3 (lines 69–76). **All eight: NOT_RUN**, same exact blocker chain — (a) no session possible: token expired `2026-12-10T10:44:41Z`, re-issue requires a forbidden restart, no `admin-auth.json` → no password path, `/api/admin/initialise` forbidden; (b) even with a session, `setup_required: true` keeps the app on the initialise screen (server.py:440–441/444–445; app.js:2424–2430/2560–2564), so workspace substance additionally requires an owner-authorized initialise (§6).

| Case | Carried coverage (requalification §3, verbatim substance) | Disposition | Reason |
|---|---|---|---|
| U01 | Carried existing/empty/error inventory, deliberate entry and exact dirty/Control context return. | **NOT_RUN** | Blocker (a)+(b) above; no authenticated workspace reachable. |
| U02 | Carried exact ordered mixed/managed/reselection/client-limit review; boundary 17 tests: 320/1440 geometry, 1MiB+2MiB, server 400/413/415/body/bytes. | **NOT_RUN** | Same. |
| U03 | Carried real partial/duplicate honesty, canonical publication/protected bytes and contextual return. | **NOT_RUN** | Same. |
| U04 | Carried unconfirmed/trusted suffix and controlled malformed/lost application-delivery variants; not real wire loss. | **NOT_RUN** | Same. |
| U05 | Carried trusted suffix/refresh recovery and explicit definite-nonwrite confirmed delivery. | **NOT_RUN** | Same. |
| U06 | Carried explicit contextual return and exact single-write delivery to live target, then exact readback. | **NOT_RUN** | Same. |
| U07 | Carried ordinary lifecycle, File clearing/history/fences and exact fresh single-file contract; secret sink qualification retained. | **NOT_RUN** | Same. |
| U08 | Carried focus/keyboard/AX subsets; validation and results focus at BOTH widths passed with strict containment and paint-aware occlusion plus frame inspection. | **NOT_RUN** | Same; focus/keyboard/AX at 320px/1440px on the authenticated workspace not runnable without a session. |

No disposition here upgrades the register: the prior HOLD stands, now with a **narrower, evidenced blocker** (expired token + restart hold) instead of "no running target". The requalification precondition (running preview at current HEAD bytes) is **satisfied and proven** (§3.3); what fails is credential/state access within this lane's read-only boundary.

## 5. Observation vs inference (honest separation)

**Observed:**
- Container identity, start time, no restart, state-dir listing, absence of `admin-auth.json` (read-only inspection).
- `expires_at = 1796899481.3202624` → `2026-12-10T10:44:41.320262Z`; read at `12:54:16Z`, 7776 s past expiry. Token file present (44 B), unattempted.
- HTTP suite results (29/29), fetch-site results (5/5), refusal texts, header sets, `/api/auth` body.
- Network capture: `Sec-Fetch-Site: cross-site` (no Referer/Origin) on automation navigations → 403 "Cross-site access is not permitted."; same-origin in-page reload → 200 render; favicon same-origin → 401.
- Rendered snapshot text, document title, screenshot bytes/dimensions, zero console entries in the capture window.
- Byte-match provenance (87/87, 7/7) at each pinned HEAD.
- This lane made zero token-bearing login POSTs (lane's own action record).

**Inferred (labeled as such everywhere in the evidence):**
- The login-failure counter is unchanged (0/5). The counter is not exposed by any endpoint; the inference rests on code order (`consume_login` reached only after the shape checks that refused every probe; server.py:423–431) plus observed refusal texts. Not directly observable.
- The 403 on automation navigations is an automation/CDP-context artifact, not an app defect — the header values are observed; the classification of the navigation context as cross-site is browser-side behavior inferred from the capture, and the gate rule itself is proven correct by §3.2.
- Token issuance at container boot (mtime 10:29 == start time 10:29:37Z; TTL 15 min per bootstrap code) — consistent, but issuance timing is inferred from metadata, not from an issuance log.
- Console "no errors" covers only the reload capture window, not the whole session.

## 6. What full replay requires (owner action, exactly)

1. **Restart `nexus-preview`** (re-issues a fresh 15-minute bootstrap token at boot; the server's own 401 text confirms restart is the only re-issue path: "Invalid, used or expired token. Restart management for a new local token.", server.py:431).
2. Retrieve the fresh token promptly and use it **once, in-memory only** — never written to any file/receipt/log.
3. **Decide the initialise question**: authorize exactly one `/api/admin/initialise` run (durable: persists `admin-auth.json`, deletes the token file, clears sessions) — or perform initialisation out-of-band. Without this the workspace stays gated behind the initialise screen and U-case substance remains limited even with a valid session (§4, blocker (b)).
4. Transfer session+CSRF into the lane tab via `sessionStorage['nexus.management.session']` (8 h TTL), keep the tab same-origin (use in-page reload; automation `navigate` sends `Sec-Fetch-Site: cross-site` → correct 403), then run U01–U08: inventory (U01), batch review with boundary POSTs (U02–U05), single-write delivery + readback (U06), lifecycle (U07), focus/keyboard/AX at both widths (U08).

## 7. Paths written (this lane only)

- `docs/web-control-centre/installed-browser-replay-l45-receipt-20261210.md` (this file)
- `docs/web-control-centre/evidence/installed-browser-replay-l45-20261210/public-http-checks.json` (29/29, 30857 B)
- `docs/web-control-centre/evidence/installed-browser-replay-l45-20261210/fetch-site-probes.json` (5/5, 2414 B)
- `docs/web-control-centre/evidence/installed-browser-replay-l45-20261210/provenance.json` (HEAD chain, container identity, 87/87 + 7/7 blob results)
- `docs/web-control-centre/evidence/installed-browser-replay-l45-20261210/browser-observation.json` (B1–B7: exact 403 headers, render evidence, zero console entries, safety notes)
- `docs/web-control-centre/evidence/installed-browser-replay-l45-20261210/browser-initialise-screen.png` (1920×945, 59060 B)
- `docs/web-control-centre/evidence/installed-browser-replay-l45-20261210/token-blocker.json` (expiry timeline, no token value, owner-action path)

Supporting scripts (outside the repo, per write boundary): `C:\Users\giaco\AppData\Local\Temp\opencode\l45_publicchecks.py`, `l45_fetchsite.py`, `l45_blobcheck.py`, `l45_server_blobcheck.py`, `l45_expiry.py`.

## 8. Non-claims

- No U-case is qualified, upgraded or closed by this receipt; the register L03 HOLD stands unchanged.
- No whole-product or human acceptance is implied; this is single-agent scoped validation evidence.
- No deployment, live VPN, or runtime change was performed or is implied; the preview container was only inspected read-only.
- The browser render proves the initialise screen loads cleanly at lane-end HEAD bytes; it does not prove the authenticated workspace, which was never reachable.
