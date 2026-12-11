# H01 Non-Docker Local Journey — L52c Completion Receipt (2026-12-11)

Lane: **L52c (VALIDATE)** — completes the cancelled L52 (H01 PARTIAL, non-Docker local journey on this Windows host).
Window: 2026-12-11 ~01:13–01:37 UTC. Orchestrator is sole committer; this lane made **zero commits**.

## 1. HEAD pin

- `git rev-parse HEAD` at lane start: **`f5ddc4f784544bcc1c8a5b7d12d97abb83ac98b2`**
- Branch: **`feature/web-control-centre-v01`**
- Note: HEAD advanced to `4fdb39ef37a6745eea1fe7300553ad5d4a524fc7` during this lane by other lanes' landings (observed at teardown). This lane committed nothing and edited no tracked source.

## 2. Interruption context (cancelled L52 recovery)

The cancelled L52 left **8** evidence files in `docs/web-control-centre/evidence/native-journey-h01-l52-20261210/` (task text said 9; only these 8 exist on disk — recorded honestly): `launch-stderr.txt` (0 B), `launch-stdout.txt` (0 B), `launch2-stderr-unbuffered.txt` (0 B), `launch2-stdout-unbuffered.txt` (0 B), `get-health-response.txt`, `get-root-body.html`, `get-root-headers.txt`, `state-dir-listing.txt`. No receipt was written. It also left two 0-byte runtime logs in `src/` (`nexus_debug.log`, `nexus_info.log`), which the orchestrator deleted before this lane (verified absent at lane start).

**Assessment of cancelled-lane progress (from its evidence):** the app launched from repo source and bound loopback 18768; `/health` returned 200 `{"management": "available"}`; `/` returned 200 text/html, Content-Length 29962, with full security headers (CSP `default-src 'none'`, nosniff, DENY, no-referrer, no-store); bootstrap state was issued (`bootstrap-token` 44 B, `bootstrap-auth.json` 114 B, `credential.key`, `instance-id`, `configuration.json`, `profiles/`, `diagnostic-history/`). The four launch log captures were 0 bytes (buffering/kill artifact; no error text). **Not reached by L52:** any protected-endpoint probe, `/api/auth` observation, first-run reachability analysis, or receipt. This lane completed those steps (§4) with a fresh isolated run rather than reusing the cancelled run's process.

## 2a. This lane's run — exact invocation

```
$env:PYTHONIOENCODING='utf-8'
$env:NEXUS_LOG_DIR='C:\Users\giaco\AppData\Local\Temp\opencode\nexus-l52c-logs'
$env:PYTHONPATH='H:\nexus-wcc-v01\src'
cwd = C:\Users\giaco\AppData\Local\Temp\opencode   (neutral cwd, NOT repo root)
J:\GitHub\nexus\.venv\Scripts\python.exe -B -u -m nexus.management.bootstrap
    --state-dir C:\Users\giaco\AppData\Local\Temp\opencode\nexus-l52c-state --port 18768
```

Interpreter: `J:\GitHub\nexus\.venv\Scripts\python.exe` (Python 3.12.10, aiohttp 3.14.5, cryptography present — matching the cancelled lane's `Server: Python/3.12 aiohttp/3.14.5`).

**Import-path qualification (important):** the venv holds an *editable* `nexus-router` install pointing at a **different repository** (`F:\GitHub\nexus`), and the repo-root `nexus/` historical mirror shadows any neutral-cwd import. Verified before launch that from the neutral cwd with `PYTHONPATH=H:\nexus-wcc-v01\src`, `nexus.__file__` → `H:\nexus-wcc-v01\src\nexus\__init__.py` and `nexus.management.bootstrap.__file__` → `H:\nexus-wcc-v01\src\nexus\management\bootstrap.py`. The run therefore executed **packaged source `src/nexus`**, not the root mirror and not the foreign editable install. `-B` prevented bytecode writes into the source tree.

Binding: `bootstrap.main` binds `127.0.0.1` only (no LAN flags passed); ports 8765/8766 never touched by this lane.

## 3. Journey step table

| # | Step | Outcome | Evidence |
|---|------|---------|----------|
| 1 | Launch from repo source, isolated state dir | **OBSERVED** — stdout: `Local management: http://127.0.0.1:18768/` + token guidance; stderr 0 B; exit 1 only from teardown kill | `launch-stdout.txt`, `launch-stderr.txt`, `teardown.txt` |
| 2 | Loopback-only bind, port 18768 | **OBSERVED** — ready banner 127.0.0.1:18768; no WARNING LAN line (no LAN flags) | `launch-stdout.txt` |
| 3 | Bootstrap/first-access token issuance | **OBSERVED** — state dir issued `bootstrap-token` (44 B) + `bootstrap-auth.json` (113 B, verifier hash present — value never recorded), `expires_at` 2026-12-11T01:31:51Z (~900 s lifetime), `credential.key` (45 B) + `instance-id` (37 B) created, `admin-auth.json` absent, stdout: "Copy the one-time login token from: …bootstrap-token / Token expires in 15 minutes" | `token-issuance.txt` |
| 4 | Service-health endpoint | **OBSERVED** — `GET /health` → 200 `{"management": "available"}`, JSON content type, no-store, security headers | `health-response.txt` |
| 5 | Root page served | **OBSERVED** — `GET /` → 200, Content-Length 29962 (identical to cancelled lane), CSP/nosniff/DENY/no-referrer/no-store | `root-headers.txt`, `root-body.html` |
| 6 | Protected first access | **OBSERVED** — unauthenticated `GET /api/inventory`, `/api/configuration`, `/api/session`, `/api/status`, `/api/service-control`, `/api/accounts` → **401** "Local login required."; `POST /api/login` invalid token **without** Origin → **403** (same-origin fence); **with** same-origin Origin → **401** "Invalid, used or expired token…"; **cross-origin** Origin → **403**. 2 deliberate invalid-token attempts total (lockout threshold 5; no lockout observed) | `protected-probes.txt`, `protected-probe-bodies.txt` |
| 7 | Guided first-run screen reachability | **OBSERVED at HTTP level** — served root HTML contains the sign-in screen (`Sign in to Nexus`, `login-form`, `login-guidance`) and the first-run admin-initialise affordances (`initialise-confirm`, `confirm-password`); `GET /api/auth` → 200 `{"mode":"bootstrap","remember_days":0,"setup_required":true}`; static assets served (`/app.js` 147729 B, `/style.css` 2399 B, `/components.css` 7731 B, all 200). **Browser rendering NOT_RUN in this lane** (HTTP-only; browser-level first-run render is qualified elsewhere, e.g. L45/L48) | `root-body.html`, `auth-mode-response.txt`, `protected-probes.txt` |
| 8 | Successful login / session establishment | **NOT_RUN** — would require reading and consuming the bootstrap token; token values were deliberately never read (credential-handling boundary) | — |
| 9 | Admin initialise execution | **NOT_RUN** — not in this lane's task scope; would create durable admin state and consume the one-time token | — |
| 10 | Installer/packaged first-run journey (no source checkout) | **NOT_RUN** — this is a source-tree run with `PYTHONPATH` pinning, not the productized installer path | — |
| 11 | Linux native + systemd route | **NOT_RUN** — see caveat §5 | — |
| 12 | Docker/Compose route | **NOT_RUN** — qualified elsewhere (L46 et al.); out of this lane's scope | — |
| 13 | Admin-only milestone (protected first access qualification) | **NOT_RUN** | — |
| 14 | Upgrade / rollback / uninstall lifecycle | **NOT_RUN** | — |
| 15 | Live server provisioning / live VPN operation | **NOT_RUN** — requires separate authority; nothing live was touched | — |

## 4. Evidence index (this lane)

`docs/web-control-centre/evidence/native-journey-h01-l52c-20261211/`:
`launch-stdout.txt`, `launch-stderr.txt` (0 B), `health-response.txt`, `root-headers.txt`, `root-body.html`, `auth-mode-response.txt`, `protected-probes.txt`, `protected-probe-bodies.txt`, `token-issuance.txt`, `teardown.txt`.

Capture note: `root-body.html` was saved through a PowerShell string round-trip (on-disk 29996 B vs header Content-Length 29962 B; multibyte characters re-encoded — the cancelled lane's copy shows the same `Â·` artifact). Authoritative size evidence is the header (29962 B, matching the cancelled lane exactly); the HTML body is for marker inspection only.

## 5. Windows-vs-Linux approximation caveat (mandatory)

The deployment specification's **qualified routes are Linux native (systemd) and Docker/Compose**, with platform installers/adapters to follow on evidence. This lane is a **Windows-host approximation only**: Python venv + source-tree run on `feature/web-control-centre-v01`, no installer, no systemd unit, no service packaging, no container. It exercises the bootstrap→loopback-bind→protected-first-access→health→root/first-run-markup journey on the actual `src/nexus` code, but **qualifies nothing on the Linux native or Docker routes**, and no H01 closure is claimed (no closure claim of any kind is made here — H01 remains for the orchestrator/register to disposition). The cancelled lane's residue problem (logs in `src/`) is a Windows-cwd artifact specific to this approximation; on qualified Linux routes logging is directed by the deployment packaging.

## 6. Residue cleanup record

- `NEXUS_LOG_DIR` was honored by `src/nexus/utilities/logger.py` (`DEFAULT_LOG_DIR = Path(os.getenv("NEXUS_LOG_DIR", Path.cwd()))`), so the two loguru sinks (`nexus_debug.log`, `nexus_info.log`, both 0 B — no records emitted by the management run) were created **only** in the isolated temp log dir, never in `src/`. No post-run deletion of `src/` logs was needed; verified `src/*.log` absent before and after.
- Repo-root pre-existing logs untouched (byte sizes identical to baseline: `nexus.log` 0, `nexus_debug.log` 9475515, `nexus_info.log` 29521957, two 2025 rotated logs unchanged).
- `-B` prevented `__pycache__` writes into the source tree.
- Isolated dirs removed at teardown (below).

## 7. Teardown verification

- Listener PID 26212 (python) killed; background command exited 1 (expected from forced kill; stderr was 0 B — no lost error text).
- Port 18768: **0 listeners** after kill. 8765/8766 never bound by this lane.
- `C:\Users\giaco\AppData\Local\Temp\opencode\nexus-l52c-state` → removed (Test-Path False); `…\nexus-l52c-logs` → removed (Test-Path False).
- `nexus-preview`: `/health` **200 before and after** this lane; no container/volume touched by this lane. (Observed: its uptime read "Up 14 hours" at first check and "Up 14 minutes" at teardown — consistent with the separately authorized L45c preview restart; not caused by this lane.)
- Parallel lanes' containers (`nexus-l51r-*`) untouched.
- Working tree at teardown showed `M src/nexus/management/static/index.html` + `M nexus/management/static/index.html` — **not from this lane** (this lane wrote no files under `src/` or `nexus/`; the parallel L54 skip-link lane is the attributable writer, its evidence dir present untracked). Orchestrator to reconcile; nothing reverted by this lane.
- Credential scan of this lane's evidence: no 40+ char alphanumeric runs, no credential assignments; token/verifier/key values were never read or recorded (only file names, sizes and the expiry timestamp). Probe token literal `invalid-probe-not-a-real-token` is a deliberate invalid placeholder, not a credential.

## 8. Boundary confirmation

Written by this lane, exactly:
1. `docs/web-control-centre/native-journey-h01-l52c-receipt-20261211.md` (this file)
2. `docs/web-control-centre/evidence/native-journey-h01-l52c-20261211/` (10 new files, listed §4)

Untouched by this lane: `UX-ACCEPTANCE-REGISTER-v1.json`, `CURRENT-STATUS.md`, all ledger files, `src/`, `nexus/`, the cancelled lane's evidence dir, all containers/volumes, git history (no commits, no pushes).

**H01 closure: not claimed. Any kind of closure claim: not made.**