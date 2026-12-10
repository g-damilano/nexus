# L46 container lifecycle qualification — case log

Date: 2026-12-10 (UTC container timestamps 11:15–12:05 approx).
Branch: feature/web-control-centre-v01. Receipt HEAD pin: `90f56d3f8117bb5d8df3132f3c2a154556751ef2`.
Note: at session start HEAD was `ae2fb7c345ba69417506a6c63bec2cdb3aed25ec`; four intervening
docs commits (9ada5bf1, 0ba68447, a8b2d9a5, 90f56d3f) from other lanes landed during the run.
None touched runtime source; this lane did not modify or commit anything.

## Isolation contract (observed and honored)

- Container names: `nexus-l46-*` only. Volume: `nexus-l46-state` only.
- Host binds: 127.0.0.1:18765 only. Owner preview (`nexus-preview`, volume `nexus-state`,
  host 8765) never touched; verified `Up 2 hours` after cleanup.
- Image `nexus-management:development` (id `c5796335857b` / sha256:c5796335857b...) retained.
- Bootstrap token values: read only into in-memory process variables; never printed, never
  written to any file or this receipt. All references below are "token (redacted)".
- Docker Compose auto-networking is broken on this host ("all predefined address pools have
  been fully subnetted"), so `docker run` with explicit loopback binds was used throughout.
- Run shape: `docker run -d --name nexus-l46-case1 -p 127.0.0.1:18765:8766 --user
  "10001:10001" --read-only --cap-drop ALL --security-opt no-new-privileges:true --tmpfs
  /tmp:rw,noexec,nosuid,size=32m -v nexus-l46-state:/var/lib/nexus nexus-management:development`

## Case 1 — fresh start, bootstrap surface, state creation: PASS (observed)

Startup log (verbatim, no secrets):

```
Container listener ready; requires host publication 127.0.0.1:8765:8766.
One-time login token file: /var/lib/nexus/bootstrap-token. Token values are never printed.
Host reachability must be checked by the launcher. No VPN is started.
```

HTTP surface (probe via 127.0.0.1:18765 with `Host: 127.0.0.1:8765`, the advertised-port
allowlist):

- `GET /` -> 200 (login page)
- `GET /health` -> 200 `{"management": "available"}`
- `GET /api/auth` -> 200 `{"mode": "bootstrap", "remember_days": 0, "setup_required": true}`
- `GET /api/inventory` unauthenticated -> 401 "Local login required."
- `GET /api/configuration` unauthenticated -> 401 "Local login required."

State directory `/var/lib/nexus` (names + modes only; contents not dumped):

```
drwx------ nexus/nexus
-rw------- 1 byte   .management.lock
-rw------- 114 bytes bootstrap-auth.json
-rw------- 44 bytes bootstrap-token      (value redacted)
-rw------- 49 bytes configuration.json
-rw------- 45 bytes credential.key
drwx------ profiles/
drwx------ diagnostic-history/
-rw------- instance-id, nexus_debug.log (0), nexus_info.log (0)
```

Token leak check: homepage HTML fetched into memory and compared against the token value —
does not contain the token (checked in-memory, not printed). Inference: no direct token
leakage through the served HTML on this surface.

## Case 2 — foreign / valid / reused / expired token: PASS (observed; expiry = controlled simulation)

Probes against `POST /api/login` (all with correct Origin; a 403 "same-origin" middleware
rejection during exploratory curl attempts did not reach the login handler and charged no
failure count — confirmed by the subsequent successful login):

Foreign/reused sequence (fresh token after restart):

```
A) foreign token          -> 401 "Invalid, used or expired token. Restart management for a new local token."
B) valid bootstrap token  -> 200 {"authenticated": true, "csrf":"<redacted>", "session":"<redacted>", "setup_required": true}
C) replay same token      -> 401 (same message)   [single-use consumption confirmed]
D) foreign token again    -> 401 (same message)
E) body without token     -> 401 (same message)
```

After B, `bootstrap-token` and `bootstrap-auth.json` were consumed (subsequent file
presence checks reflect re-issuance only after restart). Failure count stayed below the
5-failure lockout threshold between successes; the 429 lockout path was NOT exercised.

Expired-token branch (CONTROLLED SIMULATION, recorded as such): `docker exec` python rewrote
`expires_at` in `/var/lib/nexus/bootstrap-auth.json` to a past value inside the container,
then posted the still-present valid-shape token:

```
expires_at moved into the past
expired valid-shape token -> 401 "Invalid, used or expired token. Restart management for a new local token."
```

Observation: expiry is enforced server-side. Inference: natural 900 s expiry not waited out;
simulated via state-file edit. One earlier incidental observation consistent with expiry:
probes run >10 min after container start returned 401 for the same token shape (token had
aged past its lifetime).

## Case 3 — restart persistence, session invalidation, token reissue: PASS (observed)

Verified in one scripted sequence:

```
login -> 200 (session value redacted)
/api/inventory unauthenticated            -> 401
/api/inventory with session header        -> 200   (session carried via X-Nexus-Session header)
instance-id sha256 before restart: 30440ba57b144d18c73afc9c7eab1cb10178616971aa4333ee0ca931268e7e03
docker restart
new bootstrap-token file re-issued after restart: True
/api/inventory with SAME session after restart -> 401
GET /health after restart -> 200
instance-id sha256 after restart: 30440ba57b144d18c73afc9c7eab1cb10178616971aa4333ee0ca931268e7e03
```

- State survives restart (identical instance-id hash; credential.key/configuration.json persist).
- In-memory sessions are cleared by restart (old session -> 401).
- A new bootstrap token is issued on each start.
- Sessions are conveyed via the `X-Nexus-Session` request header (server.py:37, 141), not a
  Set-Cookie; earlier Cookie-based exploratory probe returning 401 was a probe bug, not
  observed product behavior. Two extra restarts occurred while locating this mechanism.

## Case 4 — occupied port: PASS (observed)

Second `docker run` with `-p 127.0.0.1:18765:8766` while case1 held the port:

```
docker: Error response from daemon: failed to set up container networking: driver failed
programming external connectivity on endpoint nexus-l46-case4 (...): Bind for
127.0.0.1:18765 failed: port is already allocated
exit=125
```

Stray container `nexus-l46-case4` (Created, never started) removed; case1 remained Up and
`GET /health` -> 200 afterwards. Failure is at the daemon level — no partial service.

## Case 5 — read-only root filesystem: PASS (observed)

Case1 ran with `--read-only` throughout. Verified:

```
touch /testfile-should-fail -> "Read-only file system" (exit 1)
/tmp writable: yes          (tmpfs rw,nosuid,nodev,noexec,size=32768k)
/var/lib/nexus              (volume, drwx------ nexus:nexus)
/proc/mounts: overlay / ... ro,relatime; tmpfs /tmp rw,noexec,nosuid; volume mount rw
```

Only /tmp and the state volume are writable; the image filesystem is read-only.

## Case 6 — wrong container UID: PASS (observed; generic error branch)

Throwaway container `nexus-l46-case6` with `--user "10002:10002"` (uid mismatched vs the
10001-owned volume), no port publication:

```
stderr: "Cannot start local management. Check private storage permissions and whether the
port is occupied; retry with --port <unused-port>."
Exited (1)
```

Honest note: the printed message is the generic OSError branch (bootstrap.py:320–325), not
the specific `BootstrapError("Management state must be owned by the current user.")`
(bootstrap.py:33). Observation: a uid-mismatched container refuses to start, exits 1, serves
nothing. Inference: the failure hit an OSError (state dir not accessible/owned by uid 10002)
before the ownership BootstrapError text was reached; the precise internal cause was not
proven from the container surface.

Honest sequencing note: case6 briefly ran (≈15 s) concurrently with the live case1 against
the SAME owned volume before it exited. Case1 stayed Up and healthy throughout (health 200;
state intact per subsequent instance-id-independent observations). The volume was deleted at
cleanup, so any transient writes by case6 are gone. A cleaner design would have given case6
a private volume; recorded as a deviation, not hidden.

## Cleanup performed (observed)

```
docker rm -f nexus-l46-case1 nexus-l46-case6    (case4 stray already removed in Case 4)
docker volume rm nexus-l46-state
Post-check: docker ps -a shows no nexus-l46-* containers; nexus-preview Up 2 hours (untouched);
image nexus-management:development retained.
```

## NOT_RUN items

- 5-failure lockout (429/60 s) on /api/login: not exercised (would risk tripping the guard
  mid-evidence; failure counting confirmed only indirectly via source at server.py:414–431).
- Natural 900 s token expiry: simulated (see Case 2), not waited out.
- Interrupted upgrade/rollback/uninstall (H02): not attempted in this lane.
- Clean-host installation journey (installer/bootstrap path, non-Docker): out of this
  lane's scope; only the local Docker route was qualified.