# H02 upgrade / rollback / uninstall-residual qualification — lane L60 receipt (2026-12-11)

**Status: disposition only. This lane does NOT close H02.** No acceptance-register file was edited; H02 stays as-is. The orchestrator is sole committer: this lane made no commits and no pushes.

- Lane: L60 (VALIDATE) — H02 upgrade/rollback/uninstall-residual in isolated local-Docker scope.
- Date: 2026-12-11 (local, +01:00). Host: Docker Desktop (Windows), docker server 29.10.1, `desktop-linux` driver.
- Write boundary (exact): this receipt + `docs/web-control-centre/evidence/upgrade-rollback-h02-l60-20261211/`. Nothing else was written by this lane. No edits to register, CURRENT-STATUS, ledger, `src/nexus`, `nexus/`, tests, or scripts.
- Resource scope: names prefixed `nexus-l60-`, ports 18772 (v1) / 18773 (v2), volume `nexus-l60-vol`. Owner preview (`nexus-preview`, volume `nexus-state`, host 8765) was never touched; continuity re-verified at cleanup (file 07: `Up 3 hours`).

## 1. HEAD pin and worktree isolation record

- **Lane-start pin: `e17721d83705533ee6c299306d12dc20d26efd11`** on `feature/web-control-centre-v01`, recorded at lane start before any work.
- Precheck (04:24, file 01) observed HEAD `f0f52fa77fc86ce221b8e9e597864bc6d6f2fb48` — drift from concurrent docs-only lanes (`43cee469` docs L59, `f0f52fa7` docs L51r). At that time it was verified that the pin is an ancestor and the intervening commits touched nothing under `src/`, `docker/`, or `pyproject.toml`; the pin stood for the build.
- **Build context isolation:** scratch worktree `H:\nexus-l60-wt` created via `git worktree add --detach H:\nexus-l60-wt e17721d83705533ee6c299306d12dc20d26efd11`; HEAD verified equal to the pin at creation (lane record). The image build ran exclusively in that worktree context; the live working tree was never used as build context (concurrent lanes were editing it).
- Worktree removal at cleanup: `git worktree remove` exit 0; `H:\nexus-l60-wt` no longer exists; worktree list contains no l60 entry (file 07).
- **Post-lane drift disclosure (verified read-only at receipt time):** current HEAD is `55a84c24fad6c86df264303e2153282579d7b8fc`; the pin is an ancestor of it (`merge-base --is-ancestor` exit 0). Between pin and current HEAD, exactly one commit touches a build-relevant path: `838163b8` (fix(ui): favicon/icon link, concurrent lane L48) touches `src/nexus/management/static/index.html`. `docker/management.Dockerfile` and `docker/management.Dockerfile.dockerignore` are untouched in that range (blob hashes recorded in file 02: `bc0596c6011f04c1bb79dbd3ffd5f6b6d2c2d5fd` / `d6abeeb35e61263c440d3d069a00f4d49e17c412`). **Consequence:** the v2 image corresponds exactly to pin `e17721d8` and does NOT contain the later `index.html` fix; this qualification is valid for the pinned source pair only and must not be read as covering current-HEAD source. (Consistent with the observed 14-byte index.html length difference between v1 and v2 rendered pages, file 03/04.)

## 2. Image identities

| | v1 | v2 |
|---|---|---|
| Tag | `nexus-management:development` | `nexus-management:l60-v2` |
| Image ID | `sha256:c5796335857b5c7a288515eb587c7787687361477d2ec8987b48c1462c2c2ad3` | `sha256:19d54e1969b1200c7778af661a703c926c4eb8cef2ff6fe283675a3036ca35ca` (manifest list) |
| Provenance | pre-existing; built and qualified in the H14/L47 lane (see `h14-image-qualification-l47-receipt-20261211.md`); created 2026-12-10 11:15:43 +0100 | built by this lane at pin `e17721d8` from the scratch worktree; build log file 02 |
| Image manifest | — | `sha256:d7deb42c99b0b081ac3b7a39555be3284a4505a8e1fc388ef3489536dc6643ae` |
| Config | — | `sha256:cf0441a379a744a4a6abdf07467fcbaa5ef9d99cc559c391350adc88bebea84a` |
| Attestation manifest | — | `sha256:354ed7107d2a8ca09c95f4c5c821fa66cef48baf813d64977b5319c60f3eae2a` |
| Base | — | `python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db` |
| Wheel from pinned source | — | `nexus_router-0.1.0-py3-none-any.whl` sha256 `1327341faa31e0a9363a33e07d8006f1f2d53c9a90e9beb8f60503b75d03e0c1` |
| Config equivalence | entrypoint `[nexus-management]`, cmd `[--container-gateway]`, user `10001:10001`, `NEXUS_STATE_DIR=/var/lib/nexus`, working dir `/var/lib/nexus`, linux/amd64 — identical between v1 and v2 (file 02) | |

**H14 build-qualification note:** the v1 image was NOT rebuilt or re-qualified by this lane; it was consumed as-is from the prior build-qualification record. Only v2 was built here, at the pinned commit. Both images were retained (neither deleted), per dispatch.

## 3. Per-step results

Evidence files (all under `docs/web-control-centre/evidence/upgrade-rollback-h02-l60-20261211/`):

| Step | Result | Evidence | Key observations |
|---|---|---|---|
| 1. Precheck, pin, worktree isolation | PASS | `01-precheck-and-worktree.txt`, `07-cleanup-verification.txt` | docker 29.10.1; no pre-existing `nexus-l60-*` containers/volumes; ports 18772/18773 free; preview up and untouched; worktree created at pin, removed at cleanup (exit 0) |
| 2. v2 image build at pinned HEAD (worktree context) | PASS | `02-build-v2.txt` | build exit 0; all 7 Dockerfile stages completed; image created and named; identity block appended (file 02 lines 159–172) |
| 3. v1 baseline on fresh volume + exactly ONE authorised `/api/admin/initialise` | PASS | `03-v1-baseline.txt` | container `nexus-l60-v1` (v1 image, port 18772, hardened flags); readiness via `/health`; bootstrap surface: `/api/auth` = `{"mode":"bootstrap","setup_required":true}`; unauthenticated `/api/inventory` and `/api/configuration` = 401; all six static assets 200; bootstrap token read once into memory only; `POST /api/login` 200; `POST /api/admin/initialise` 200 (`authenticated=true`, `setup_required=false`); after init: `/api/auth` = `{"mode":"password","remember_days":30}`; `admin-auth.json` + `admin-password-required` present in volume; bootstrap-token/bootstrap-auth.json gone; authenticated GETs 200 |
| 4. Upgrade: v2 image on the SAME volume | PASS | `04-upgrade.txt` | v1 stopped and removed; `nexus-l60-v2` started from v2 image, same volume, port 18773, same hardened flags; readiness; `/api/auth` still `mode=password` (state preserved); rendered page 200; unauthenticated inventory 401; **pre-existing session from v1 phase still valid** (GET 200); `POST /api/admin/initialise` on existing state → 409 (no re-init); password login 200; `instance-id` sha256 identical across phases (`4dbb4fa8…3904`); `admin-auth.json` hash changed (expected: new session issuance mutates it) |
| 5. Rollback: v1 image on the SAME volume | PASS | `05-rollback.txt` | v2 stopped and removed; `nexus-l60-v1b` started from v1 image, same volume, port 18772; readiness; `/api/auth` still `mode=password`; rendered page 200; unauthenticated inventory 401; pre-existing session still valid (GET 200); password login 200; `instance-id` sha256 identical again; `admin-auth.json` hash changed (session issuance); state dir intact |
| 6. Uninstall residual | PASS (observation) | `06-uninstall-residual.txt` | after all containers removed: zero `nexus-l60-*` containers; volume `nexus-l60-vol` contents recorded (names/modes only): `.management.lock`, `admin-auth.json`, `admin-password-required`, `configuration.json`, `credential.key`, `diagnostic-history/`, `instance-id`, `nexus_debug.log`, `nexus_info.log`, `profiles/` — i.e. container removal leaves the full admin state in the volume; both images retained |
| 7. Cleanup verification | PASS | `07-cleanup-verification.txt` | volume removed; `docker ps -a` / `docker volume ls` filtered on `nexus-l60`: empty; ports 18772/18773: no listener; both images retained; preview still `Up 3 hours`; worktree removed (exit 0, path gone) |

No step failed; nothing was skipped. One mid-lane abort is disclosed in §5 (it produced no initialise on the final volume and left no resources behind).

## 4. Observed vs inferred

**Observed (direct evidence):**
- All HTTP status codes, JSON bodies, page lengths, state-dir listings, file hashes, container/image IDs, exit codes, timestamps as recorded in files 01–07.
- `instance-id` sha256 identical in v1 phase, v2 phase, and rollback phase: `4dbb4fa82ca2d542b54fb50b62aa6167427b98c5f7822d9a01f833f192413904`.
- `admin-auth.json` sha256 differs across phases (`e57a6dd5…` → `b97db06f…` → `f7f3f4fe…`); each phase's hash was taken after a session-issuing operation (initialise / password login), which by the persisted-session design mutates the file. Read-only GETs with the pre-existing session returned 200 BEFORE the mutating call in each phase, so session continuity across image swaps is directly observed.
- v2 rendered page length 29974 vs v1 29960 (14-byte difference).
- Re-initialise against existing state returned 409.
- After container removal, the volume retains all admin-state files; both images remain.

**Inferred (not directly verified, labelled as such):**
- The `admin-auth.json` hash changes are attributable to session issuance (the file also carries expiry bookkeeping); the lane did not diff file contents (credential-adjacent), only hashes.
- The 14-byte page-length difference is consistent with source drift between the v1 image's build source and the pin; not diffed at byte level here.
- `remember_days: 30` was reported by `/api/auth` although the initialise body sent `remember: false`; the lane does not interpret this field's semantics — recorded as an observation for H02 disposition, not a conclusion.
- The 409 on re-initialise is consistent with the no-downgrade/no-re-init design; the lane did not inspect the response body semantics beyond the status code.

## 5. Mid-lane abort disclosure (honest record)

The first sequence attempt (before the final run) was aborted by a harness defect, not by the product: PowerShell 5.1 mangled the quoted argument of a `python -c` hash helper passed through `docker exec`, and `ErrorActionPreference='Stop'` turned the resulting stderr noise into a fatal error. That attempt had completed v1 start, readiness, bootstrap surface, token read, login, and initialise **on the first volume instance**, then halted at the state-hash step before any image swap. Recovery: the aborted attempt's resources (`nexus-l60-v1`, first `nexus-l60-vol`) were removed and verified gone (`docker ps -a` / `docker volume ls` empty for the `nexus-l60` filter) BEFORE the final run; the hash helper was switched to in-container `sha256sum` (verified working), `ErrorActionPreference` set to Continue, and the whole sequence re-run from a fresh volume. **Consequences:** exactly one `/api/admin/initialise` exists on the final volume (file 03); the aborted attempt's initialise was destroyed with its volume; no container, volume, or port was left behind by the abort; no credential was ever written to disk by either attempt. The in-memory admin password of the aborted attempt was lost with the process (by design — never persisted).

## 6. Local-approximation disclosure

- All work ran on a local Docker Desktop host (Windows, docker 29.10.1, `desktop-linux` driver). **No live server deployment, no systemd, no real host installation** was performed or implied.
- Compose auto-networking is broken on this host, so containers were run with explicit loopback-only publishes (`127.0.0.1:18772/18773 → 8766`) and hardened flags per the L46 pattern: `--user 10001:10001 --read-only --cap-drop ALL --security-opt no-new-privileges:true --tmpfs /tmp:rw,noexec,nosuid,size=32m`.
- Probes sent `Host: 127.0.0.1:8765` (the advertised-port allowlist) regardless of host publish port; non-GET probes carried `Origin: http://127.0.0.1:8765` plus session/CSRF headers, per the server's middleware contract.
- "Upgrade" and "rollback" here mean: stop container on image A, start container on image B/C with the same volume. A real deployment upgrade would additionally exercise launcher/systemd/service-manager paths, which this lane did not touch.
- The uninstall-residual check observes post-removal state (containers gone, volume and images remain). No product uninstaller command was run; whether a supported uninstall path exists is out of this lane's scope and remains open for H02 disposition.

## 7. Non-claims

- **No H02 closure.** This receipt is disposition input only; the acceptance register was not edited and H02's status is unchanged.
- No claim about current-HEAD source: the v2 image is pinned to `e17721d8`; the later `index.html` fix (`838163b8`) is NOT in the tested image (§1).
- No claim about live-server, systemd, or multi-host upgrade paths (§6).
- No claim that the v1 image was re-qualified here; it was consumed from the H14/L47 record.
- No credential values appear in this receipt or the evidence directory (scan in §8); session tokens, the bootstrap token, and the generated admin password were held in memory only and never persisted.
- This lane made no commits and no pushes; the orchestrator is sole committer. Working-tree changes visible in `git status` belong to concurrent lanes and were not touched.

## 8. Credential scan

Scanned this receipt and all seven evidence files for: long urlsafe/base64-style strings (≥40 chars), credential-assignment patterns (`password|secret|bearer|api[_-]?key|credential` followed by a value), and JWT-shaped tokens (`eyJ…`). All hits are digests/hashes (image IDs, manifests, wheel sha256, git blob hashes, state-file hashes) or public base-image identifiers; no tokens, passwords, sessions, or CSRF values are present. Nothing required redaction; no evidence file was modified for this receipt (the only pre-receipt edits to evidence were the UTF-8 normalisation and the capture-note header in file 02, both recorded in-lane before this receipt).

## 9. Boundary confirmation

Writes by this lane are limited to:
- `docs/web-control-centre/upgrade-rollback-h02-l60-receipt-20261211.md` (this file)
- `docs/web-control-centre/evidence/upgrade-rollback-h02-l60-20261211/` (files 01–07, pre-existing; not modified after the orchestrator dispatch)

No register, CURRENT-STATUS, ledger, `src/nexus`, `nexus/`, tests, or scripts were edited. No docker operations were performed after the dispatch (cleanup was completed before it). No commits, no pushes.