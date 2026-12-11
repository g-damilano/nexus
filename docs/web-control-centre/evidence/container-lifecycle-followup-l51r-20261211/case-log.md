# L51r container-lifecycle follow-up — case log (VALIDATE lane)

Date: 2026-12-11 (UTC 01:49–01:2x window).
Lane-start HEAD pin: `f5ddc4f784544bcc1c8a5b7d12d97abb83ac98b2`.
One intervening docs-only commit landed during the lane (`6bddbd4a`, CURRENT-STATUS.md
interruption-recovery text by another lane); no runtime source changed between the pin and
lane end at draft time. This lane committed nothing and touched no files outside its
boundary (receipt + this evidence directory).

Purpose: execute the two L46 NOT_RUN local-Docker cases with the retained qualified image
`nexus-management:development` (`sha256:c5796335857b5c7a288515eb587c7787687361477d2ec8987b48c1462c2c2ad3`).
No image rebuild. Raw sanitized outputs: `00-preflight.txt`, `01-case-lockout.txt`,
`02-case-expiry.txt`, `03-cleanup.txt` (this file).

## Isolation contract (observed and honored)

- Containers: `nexus-l51r-lockout` (host 127.0.0.1:18767), `nexus-l51r-expiry`
  (host 127.0.0.1:18770). Volumes: `nexus-l51r-lockout-state`, `nexus-l51r-expiry-state`.
- Run shape identical to L46: `docker run -d --name <n> -p 127.0.0.1:<port>:8766 --user
  "10001:10001" --read-only --cap-drop ALL --security-opt no-new-privileges:true --tmpfs
  /tmp:rw,noexec,nosuid,size=32m -v <vol>:/var/lib/nexus nexus-management:development`.
- Owner preview (`nexus-preview`, `nexus-state`, host 8765) never touched; health 200
  checked at lane mid-point and again at lane end.
- Probe shape: `Host: 127.0.0.1:8765` (advertised-port allowlist, server.py:245,280),
  `Origin: http://127.0.0.1:8765` (same-origin requirement for POST, server.py:299–301).
- Token values: read only into in-memory variables / temp files deleted immediately; never
  printed, never persisted in evidence. Success responses' `csrf`/`session` values are
  redacted; only status codes, key names and booleans recorded. `bootstrap-auth.json`
  `verifier` hash never read out (only `expires_at`).

## Case A — five-failure lockout on /api/login (bootstrap mode): PASS (observed)

Container `nexus-l51r-lockout`, fresh volume, no prior login attempts. Raw output:
`01-case-lockout.txt`.

Observed sequence (all attempts 01:05:40Z except cooldown-recovery):

| # | Attempt | HTTP | Body (verbatim) |
|---|---------|------|-----------------|
| 1–5 | bogus token `"bogus-lockout-probe-token-not-a-credential"` (not a credential; fixed literal) | 401 each | `Invalid, used or expired token. Restart management for a new local token.` |
| 6 | bogus token again | 429 | `Wait one minute before trying local login again.` |
| 7 | VALID bootstrap token during block | 429 | same 429 text — block is checked before credential handling; token NOT consumed (`bootstrap-token` still present afterward) |
| 8 | VALID bootstrap token after block expiry | 200 | `authenticated=true`, `setup_required=true` (csrf/session redacted) |

- Lockout threshold: 5 failed attempts (5th at 01:05:40.4Z) → blocked until 5th-failure time
  + 60 s = 01:06:40.4Z. First post-block success observed 01:06:52Z → recovery ≈ 12 s after
  block expiry (cooldown is wall-clock based, no residual penalty).
- Failure counter resets on lockout (source: server.py:415–431 — `login_blocked_until =
  time.time() + 60; login_failures = 0`); observed behavior is consistent: a single further
  failure after recovery did not re-lock within this lane's window (inference beyond direct
  observation is NOT claimed; only the observed 200 recovery is recorded).
- The 429 body is fixed text with no Retry-After/JSON detail; no per-attempt count is
  exposed to the client.
- Observation vs inference: threshold=5, cooldown=60 s, counter reset are OBSERVED
  (timing + responses). The mapping "401 body identical for bogus/expired/used token" is
  observed here; the server not differentiating causes is consistent with the single fixed
  message.

Interpretation note: "repeated failed first-access/initialise attempts" was exercised as
repeated failed bootstrap-token logins on `/api/login` (the guard that increments
`login_failures`, server.py:427–431). `/api/initialise-admin` uses a separate busy-guard
(`password_checks`, server.py:474–475) and was not part of the five-failure counter; not
exercised (recorded as scope note, not a deviation from the L46 NOT_RUN item, which
names `/api/login`).

## Case B — genuine ~900 s bootstrap-token expiry: PASS (observed; real wall-clock wait)

Container `nexus-l51r-expiry`, fresh volume. Raw output: `02-case-expiry.txt`.

Phase 1 (token1, natural issuance):
- StartedAt (T0) = `2026-12-11T00:52:24.742Z`; `/var/lib/nexus/bootstrap-auth.json`
  `expires_at` = 1796951246.266 → `2026-12-11T01:07:26.266Z` (= T0 + 901.5 s; the extra
  ~1.5 s is listener preparation after container start — `prepare_state` runs at app start,
  bootstrap.py:183 default `token_lifetime=900`).
- Pre-expiry success: login at 01:03:38.95Z with token1 → HTTP 200 (`authenticated=true`,
  `setup_required=true`; csrf/session redacted). Margin before expiry: ~3 min 47 s.
  Token1 consumed: `bootstrap-token` and `bootstrap-auth.json` absent afterward (observed).
- Probe fault (recorded honestly): the first pre-expiry attempt returned HTTP 400
  `Invalid request body.` caused by a PowerShell native-argument quoting fault in the probe
  (embedded JSON quotes mangled), not product behavior — the token file remained present
  after that 400 (observed), and the identical retry with a file-based body returned 200.
  The 400 was raised by `_json` parsing (server.py:970–971) before the login handler.

Phase 2 (token2, expiry waited out in real time):
- `docker restart nexus-l51r-expiry` → token reissued on start (L46 case 3 behavior,
  re-observed): new StartedAt (T1) = `2026-12-11T01:04:55.45Z`; token2 `expires_at` =
  1796951996.757 → `2026-12-11T01:19:56.757Z` (= T1 + 901.3 s).
- Post-expiry refusal (observed, `02-case-expiry.txt`): in-container state check before the
  probe showed token2 file present, never used, `expired: True` with margin 3613.4 s at
  probe time. POST /api/login with token2 at 02:20:10.36Z → HTTP 401 `Invalid, used or
  expired token. Restart management for a new local token.` Token NOT consumed by the
  refused login (both state files still present afterward — observed).
- Deviation (probe timing, recorded honestly): the wait was intended to probe ~13 s after
  expiry but a PowerShell tick-arithmetic fault (local-Kind target datetime vs UTC now) slept
  ~4000 s instead of ~400 s, so the refusal probe ran ~60 min after actual expiry. The
  observation is still genuine — expiry elapsed by real wall clock (no simulation, no
  shortening), the token was provably unused, and the refusal is attributable to expiry
  (`expires_at` in the past, verifier intact). What is NOT observed: a near-boundary probe
  within seconds of expiry, and any state at the exact 01:19:56.8Z moment.
- Elapsed-time evidence: token1 issued 00:52:24.7Z, used successfully 01:03:38.9Z (valid,
  714 s after issuance, 3 min 47 s before its expiry). token2 issued 01:04:55.5Z, refused
  02:20:10.4Z (expired). Both lifetimes derive from the same 900 s default
  (`bootstrap.py:183`); observed expiry instants match `expires_at` from the state files.

## Cleanup (observed — `03-cleanup.txt`)

`docker rm -f nexus-l51r-lockout nexus-l51r-expiry` and `docker volume rm
nexus-l51r-lockout-state nexus-l51r-expiry-state` (02:41 UTC); post-checks: `docker ps -a`
and `docker volume ls` filtered on `nexus-l51r` both empty. Image `nexus-management:
development` retained (same sha256:c5796335…). Temp files that transiently held token JSON
were deleted inline; a post-lane scan of `%TEMP%` found no leftovers containing token
bodies.

## External observation: nexus-preview restart mid-lane (not this lane's doing)

At lane start `nexus-preview` was `Up 14 hours`; at lane end `Up About an hour`. Read-only
inspect: stopped 01:22:47Z (exit 0), started 01:22:48Z, RestartCount=0, policy `no` — i.e.
a manual stop/start by an external actor during this lane's idle wait window. This lane
issued no mutating docker command against `nexus-preview`. Health 200 at lane end. (Inference
of attribution; the event itself is observed.)

## Credential handling

Token values, `csrf`/`session` response values and the `bootstrap-auth.json` verifier hash
were never written to any file. Credential scan over the evidence directory: only commit
SHAs, the image ID and the fixed non-credential bogus-token literal appear as 32+ char
high-entropy strings; no `token=/verifier=/csrf=/session=<value>` patterns matched.
