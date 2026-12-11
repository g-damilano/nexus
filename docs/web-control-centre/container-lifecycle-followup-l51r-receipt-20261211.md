# Receipt — container-lifecycle follow-up (lane L51r, VALIDATE)

Date: 2026-12-11 (UTC 00:49–02:45 approx).
Branch: `feature/web-control-centre-v01`.
Lane-start HEAD pin: `f5ddc4f784544bcc1c8a5b7d12d97abb83ac98b2`.
HEAD at lane end: `e17721d83705533ee6c299306d12dc20d26efd11` — eight intervening commits by
other lanes landed mid-run (all docs/status except `3922ed75`, a UI skip-link change in
`static/index.html` + one test). None altered `server.py`/`bootstrap.py` auth-lifecycle code
(this lane's observation targets). This lane committed nothing; no files outside its boundary
were touched. No register closure is claimed.

Evidence directory: `docs/web-control-centre/evidence/container-lifecycle-followup-l51r-20261211/`
- `00-preflight.txt` — HEAD, docker 29.10.1, image id, pre-lane nexus-l51r* inventory (empty).
- `01-case-lockout.txt` — Case A raw sanitized outputs.
- `02-case-expiry.txt` — Case B raw sanitized outputs (phases 1–3).
- `03-cleanup.txt` — cleanup commands, post-checks, preview state, image retention.
- `case-log.md` — full observation/inference log.

## Scope and register mapping

Executes the two L46 NOT_RUN local-Docker items from
`docs/web-control-centre/container-lifecycle-qualification-l46-receipt-20261210.md`:
(1) 5-failure lockout on `/api/login`; (2) natural ~900 s bootstrap-token expiry. Uses the
retained qualified image `nexus-management:development`
(`sha256:c5796335857b5c7a288515eb587c7787687361477d2ec8987b48c1462c2c2ad3`) — no rebuild.
These observations inform register H01/H02 evidence but close nothing: register files were
not modified, and human/first-run acceptance and non-Docker paths remain outside this lane.

## Exact invocation pattern (L46-reproduced, hardened)

```
docker volume create nexus-l51r-lockout-state
docker volume create nexus-l51r-expiry-state
docker run -d --name nexus-l51r-lockout -p 127.0.0.1:18767:8766 --user "10001:10001" \
  --read-only --cap-drop ALL --security-opt no-new-privileges:true \
  --tmpfs /tmp:rw,noexec,nosuid,size=32m \
  -v nexus-l51r-lockout-state:/var/lib/nexus nexus-management:development
docker run -d --name nexus-l51r-expiry -p 127.0.0.1:18770:8766 --user "10001:10001" \
  --read-only --cap-drop ALL --security-opt no-new-privileges:true \
  --tmpfs /tmp:rw,noexec,nosuid,size=32m \
  -v nexus-l51r-expiry-state:/var/lib/nexus nexus-management:development
docker restart nexus-l51r-expiry          # Case B phase 2 (token reissue)
```

HTTP probes: `curl.exe` to `http://127.0.0.1:18767|18770/api/login` with `Host: 127.0.0.1:8765`
(advertised-port allowlist) and `Origin: http://127.0.0.1:8765` (same-origin POST requirement);
JSON bodies passed via temp files to avoid shell-quoting corruption. Token values were held
only in in-memory variables/temp files deleted immediately; never printed or persisted.
`bootstrap-auth.json` was read only for `expires_at` (never the verifier hash). Success
response bodies: only status codes, key names and booleans recorded; `csrf`/`session` REDACTED.

## Case A — five-failure lockout: PASS (observed)

| Step (UTC) | Result |
|---|---|
| 5× POST `/api/login`, foreign token (01:05:40Z) | 401 ×5, fixed text `Invalid, used or expired token. Restart management for a new local token.` |
| 6th attempt (01:05:40Z) | **429** `Wait one minute before trying local login again.` |
| Valid bootstrap token during block (01:05:40Z) | **429** (same text); token NOT consumed (file still present) — block precedes credential handling |
| Valid token after block expiry (01:06:52Z) | **200** `authenticated=true` — cooldown recovery ≈ 12 s after `failure5 + 60 s` |

Observed: threshold = 5 failures; cooldown = 60 s wall-clock; 429 applies to *valid*
credentials during the block; counter resets after lockout (single success post-recovery).
Inference (not directly observed): internal reset of `login_failures` to 0 (source
`server.py:415–431`); no exponential backoff beyond the fixed 60 s (only one block cycle
observed — longer repeat-lockout behavior NOT observed, not claimed).

## Case B — genuine ~900 s expiry: PASS (observed, real wall-clock)

- token1: container StartedAt 00:52:24.742Z; state `expires_at` 01:07:26.266Z (T0 + 901.5 s;
  ~1.5 s is listener-prep before `prepare_state`, `bootstrap.py:183` default 900 s).
  **Pre-expiry success**: login at 01:03:38.95Z → 200 `authenticated=true` (714 s after
  issuance, ~3 min 47 s before expiry). Token consumed (both state files absent after).
- token2 (post-restart reissue, observed): StartedAt 01:04:55.45Z; `expires_at`
  01:19:56.757Z (T1 + 901.3 s). **Post-expiry refusal**: at 02:20:10.36Z, with the token
  verified unused and `expires_at` in the past (margin 3613.4 s), login → **401** `Invalid,
  used or expired token. Restart management for a new local token.` Token not consumed by
  the refusal.
- The 401 text does not distinguish expired/used/foreign; expiry attribution rests on the
  observed state (unused token + `expires_at` in the past) — an inference from observed
  state, labeled as such.

## Deviations from L46 methodology

1. **Case B probe ran ~60 min late**: intended a probe ~13 s post-expiry; a PowerShell
   local-vs-UTC ticks bug in the wait computation slept ~4000 s instead of ~400 s. The
   refusal is still genuine (real-time expiry, unused token, `expires_at` in past), but no
   near-boundary observation exists. NOT_RUN sub-item: tight-boundary probe within seconds
   of expiry.
2. Case B used a `docker restart` mid-case to obtain a second token (L46 case 3 established
   reissue-on-restart; recorded here as methodology, not a deviation from product behavior).
3. A first pre-expiry probe attempt returned 400 `Invalid request body.` due to a shell
   quoting fault in the probe (not product behavior); the token was confirmed unconsumed and
   the corrected retry returned 200. Recorded in `02-case-expiry.txt`.
4. Case A's "repeated failed first-access/initialise attempts" was exercised as repeated
   failed bootstrap-token logins — the only path that increments `login_failures`
   (`server.py:427–431`). `/api/initialise-admin` failures use a separate busy-guard and are
   outside the L46 NOT_RUN item.

## Cleanup (observed — `03-cleanup.txt`)

```
docker rm -f nexus-l51r-lockout nexus-l51r-expiry
docker volume rm nexus-l51r-lockout-state nexus-l51r-expiry-state
Post-checks (02:41Z): docker ps -a / docker volume ls filtered nexus-l51r → both EMPTY.
Image retained: sha256:c5796335857b…
```

**External event (not this lane):** `nexus-preview` stopped 01:22:47Z (exit 0) and started
01:22:48Z (RestartCount=0, policy `no`) — a manual stop/start by an external actor during
this lane's idle window; this lane issued no mutating command against it. Preview health at
lane end: **HTTP 200**, `Up About an hour`, same port binding 127.0.0.1:8765→8766.

## Credential-scan status

Scan of all evidence files for 32+ char high-entropy strings and `token=/verifier=/…`
patterns: only commit SHAs (40 hex), the image ID (64 hex) and the fixed non-credential
bogus literal from Case A. No bootstrap token, verifier hash, csrf or session value present
anywhere. Temp files holding request bodies were deleted inline; a post-lane scan of the
user temp dir found no leftovers.

## Constraints honored

No commits/pushes (orchestrator is sole committer). No edits to register, ledger, src, nexus
mirror, or tests. Only this receipt and the evidence directory were created. No claim of
register closure.
