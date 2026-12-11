# Interrupted lifecycle probe — lane L88 receipt (2026-12-11)

**Verdict: OBSERVED-CLEAN** (single-agent diagnostic slice; advisory only — no register disposition, no H02 closure).

## 1. Scope and non-claims

- ONE isolated local-Docker lifecycle scenario: SIGKILL mid-flight during `POST /api/admin/initialise`, then relaunch on the same volume (H02 "interrupted" element, L46 N3 interrupted-variant).
- Single-agent diagnostic slice. NO H02 closure. NO supported-uninstall-path conclusion. NO L46 N3 register disposition (advisory only, §8). NO deployment claims.
- No commits or pushes by this lane; orchestrator is sole committer. No credential literals written anywhere (§7).
- Hard exclusions respected: no live VPN, no real remote server, no host firewall changes, no bookings/sending, no auth'd HTTP calls against preview, no browser work.

## 2. Pin and provenance

- Lane pin: `eb49dfa96f6c98beec073c9a38b2f84d3747d30b` on `feature/web-control-centre-v01` (dispatch-expected HEAD).
- At precheck, current HEAD had drifted to `bc1d5c9a...` (concurrent docs-only lane commits); pin verified an ancestor (`git merge-base --is-ancestor` exit 0); commits between pin and current HEAD touched no build-relevant paths (`src`, `docker`, `pyproject.toml`: none). Build ran exclusively from the detached worktree at the pin; the live working tree was never used as build context.
- Image built from `docker/management.Dockerfile` (not edited): `nexus-management:l88-v1` = `sha256:eecd83436ebd7f46c69930d3478eb518ee819aed394e272e701f2da6ba8f9667` (evidence 02).

## 3. Scenario choice and rationale

- Target: SIGKILL the container mid-flight during `POST /api/admin/initialise` — the only management operation in the L60 bootstrap→login→initialise journey with a designed mid-flight window (asyncio job + scrypt-in-thread + shield, `server.py:479–544`).
- Three distinguishable commit-ordering windows (source: `admin_auth.py:130–140`, `bootstrap.py:183–235`):
  - **W1**: kill before any commit → nothing committed; restart regenerates a fresh bootstrap token (clean resume).
  - **W2**: marker `admin-password-required` written but `admin-auth.json` absent → `configured=True` but `load()` raises → startup blocked, "use local administrator recovery" (degradation candidate).
  - **W3**: commit complete → not an interruption.
- **Timing basis (measured this lane, disclosed):** in-image scrypt ≈ 58–61 ms (5-run calibration inside the built image); `docker kill` CLI delivery ≈ 1.1 s (dummy-container probe, exit 137). A send-then-kill would therefore land AFTER completion. Technique used: send initialize headers + first 8 body bytes, then drip the remaining 106 bytes at 8 bytes/250 ms so the handler stays inside request-body reading; issue the kill mid-drip. The kill deterministically lands mid-request, pre-scrypt, pre-commit. The post-kill state directory classification (evidence 04) confirms which window was actually hit: **W1**.
- **Disclosed limitation:** the W2 window (marker-only mid-commit state) is a few milliseconds wide (marker write → atomic temp+rename of `admin-auth.json`) and is NOT deterministically reachable with this harness given ~1.1 s kill delivery. W2 remains a source-level observation only (`admin_auth.load` raises; `admin_auth.py:195–196` admin-recovery path); it was not executed. W3 likewise not an interruption.

## 4. Isolation record (before/after proof)

Resources: container `nexus-l88-a` (own name), volume `nexus-l88-vol` (own), loopback port 18774→8766 (own; verified free pre-run), image `nexus-management:l88-v1` (lane-built, removed at teardown). Hardened flags per L60 convention: `--user 10001:10001 --read-only --cap-drop ALL --security-opt no-new-privileges:true --tmpfs /tmp:rw,noexec,nosuid,size=32m`. Probes used `Host: 127.0.0.1:8765` (advertised-port allowlist) per the L60 precedent.

**Preview untouched — before (evidence 01):** id `4e3fe5827e9c9309d47c9b3c8164239ef43c55405e6d82a3cef45551bd7f8e9a`, image `nexus-management:development`, `nexus-state` volume mount, StartedAt `2026-12-11T01:22:48.359897483Z`, `/health` 200.
**Preview untouched — after (evidence 06):** identical id, identical StartedAt (never restarted/stopped), `/health` 200. Protected images intact at teardown: `development c5796335857b`, `l60-v2 19d54e1969b1`. No broad prune; only l88 artifacts removed.

## 5. Timestamped observations (evidence 03/04/05)

All times local (+01:00), 2026-12-11:

- 12:20:54 volume created; 12:20:56 container started (`6a4ad2264590`); readiness /health 200 after 1005 ms.
- 12:20:57 bootstrap surface: `/api/auth` 200 `{"mode":"bootstrap","setup_required":true}`; `/api/inventory` 401; `/api/configuration` 401; `/` 200. State dir populated by `prepare_state` (instance-id, credential.key, bootstrap-token, bootstrap-auth.json, `.management.lock`, logs, profiles) — names/modes only recorded.
- 12:20:57 bootstrap-token read into memory (43 chars); `POST /api/login` → 200 `authenticated=true setup_required=true`; bootstrap verifier consumed (bootstrap-token/bootstrap-auth.json gone from state dir — by design, `consume_login`).
- 12:22:38.51 initialize headers + first 8 body bytes sent (socket kept open); drip 8 bytes/250 ms.
- **Interruption point:** 12:22:40.09 `docker kill` (SIGKILL) issued, 1576 ms after first chunk, mid-drip at step 6, 48 of 114 body bytes sent. Container exited 137 at 11:22:40.72Z (UTC), oom=false; drip connection aborted at offset 64; no HTTP response ever received.
- 12:22:46 post-kill state (read-only inspector containers): **MARKER_ABSENT, AUTHJSON_ABSENT, BOOTSTRAP_TOKEN_ABSENT (consumed at login, not by the kill), pending-file count 0**; instance-id sha256 `ab45a8e5...` identical to pre-kill. **Window hit: W1 — nothing committed.** No violation state produced.
- 12:24:47 `docker restart nexus-l88-a` on the same volume; exit 0; /health 200 after 713 ms. Startup did NOT fail: `prepare_state` saw admin unconfigured (no marker, no admin-auth.json) → preserved identity (`credential.key`, `instance-id` sha256 unchanged), regenerated a fresh bootstrap token (12:24:49 state dir shows bootstrap-auth.json + bootstrap-token back), acquired the flock released by the kill (`.management.lock` file persists, lock is advisory).
- 12:24:49 resume surface: `/api/auth` 200 `{"mode":"bootstrap","setup_required":true}` — the setup phase is correctly re-presented, not lost.
- 12:24:52 fresh token login → 200; retry `POST /api/admin/initialise` → 200 (`authenticated:true, setup_required:false`; session/csrf in response scrubbed from evidence per §7).
- 12:24:53 post-commit state: MARKER_PRESENT, AUTHJSON_PRESENT (351 bytes, mode 0600), bootstrap files gone; `/api/auth` → `{"mode":"password","remember_days":30}`; container running.

## 6. Resume behaviour vs spec lines 29/110

- **Line 29** ("Resume by exact installation identity and phase, not by blind rerun"): the interrupted operation did not require a blind rerun. Instance identity was preserved exactly (instance-id and credential.key sha256/metadata unchanged across kill and restart), and the phase was correctly re-derived from persisted state: admin unconfigured → bootstrap mode + fresh one-time token + `setup_required:true`. The retry completed the same operation idempotently from that phase. **Consistent with line 29 for the W1 window.**
- **Line 110 / ND-03** ("idempotent retry, restart and reboot; prior workloads unchanged"): kill→restart→retry succeeded with no residual corruption; prior workloads (preview container, protected images, other nexus volumes) were untouched throughout. **Consistent with ND-03 for this window.** Note: this exercised `docker restart` on an existing container only; real deployment upgrades would additionally exercise launcher/systemd paths, which are untouched here (disclosed).
- **Retry/resume semantics honesty (per dispatch):** the interruption was NOT recorded as a violation. Evidence shows the pre-commit kill left no partial state, and the restart path recovered cleanly. The W2 mid-commit window (where a marker-only state WOULD block startup and require local administrator recovery) was not exercised — it remains an open observation, not a finding.

## 7. Credential scan

All written files scanned (regex for 32+ char literals + explicit check for the scrubbed secrets): no credential literals persist. One inadvertent log of the retry-initialise response's session/csrf values in evidence 05 was caught and scrubbed to `[REDACTED-CREDENTIAL-LITERAL-SCRUBBED-BY-L88]` before receipt writing; disclosed in evidence 07. Bootstrap token, admin password, session and CSRF were held in memory only throughout. Driver scripts (temp dir) scanned and deleted. Details: evidence 07.

## 8. Cleanup verification and worktree removal (evidence 06)

- `nexus-l88-a` removed; `nexus-l88-vol` removed; `nexus-management:l88-v1` untagged+deleted. Residue checks: zero l88 containers, zero l88 volumes, zero l88 images; port 18774 no listener.
- Preview: same id, same StartedAt, `/health` 200. Protected images `development c5796335857b` and `l60-v2 19d54e1969b1` intact. No other nexus containers/volumes touched (historical exited containers left alone).
- Worktree `H:\nexus-l88-wt`: `git worktree remove` executed; directory verified non-existent; absent from `git worktree list`.
- No commits, no pushes, no register edits by this lane. Main working tree untouched by this lane (its HEAD drift is from concurrent lanes).

## 9. Advisory only — L46 N3 interrupted-variant (NO register disposition)

The interrupted-variant element now has one precedent non-preview execution path covered: SIGKILL pre-commit (W1) with clean identity-preserving resume and successful idempotent retry, consistent with spec lines 29/110. The mid-commit W2 window (marker-only state → startup blocked → "use local administrator recovery") is NOT deterministically reachable with a docker-kill harness (~1.1 s kill delivery vs ms-wide commit window) and remains unexecuted; it is a source-level observation only. Whether N3's interrupted element is fully covered, partially covered, or needs a different probe design for W2 is an orchestrator decision; this receipt makes no register change.

## 10. Boundary confirmation

Single-agent diagnostic slice on a feature-branch pin in isolated local Docker. No H02 closure, no uninstall-path conclusion, no L46 N3 disposition, no deployment claims, no live-VPN/preview/browser actions. Verdict OBSERVED-CLEAN applies to the exercised W1 window only.

## Evidence index

`docs/web-control-centre/evidence/interrupted-lifecycle-l88-20261211/`
- `01-precheck-and-preview-continuity.txt` — pin/ancestor proof, resource checks, preview before-state.
- `02-build-l88-v1.txt` — build log and image ID.
- `03-scenario-initialise-interruption.txt` — Phase A/B timestamped run, kill timing, container state/logs.
- `04-post-kill-state-and-window.txt` — post-kill state dir and W1/W2/W3 classification inputs.
- `05-relaunch-resume-and-retry.txt` — restart, resume surface, retry initialise, post-commit state.
- `06-teardown-and-continuity.txt` — removal of l88 artifacts, residue checks, preview/protected-image continuity, worktree removal.
- `07-credential-scan.txt` — credential scan record and disclosure of the scrubbed event.