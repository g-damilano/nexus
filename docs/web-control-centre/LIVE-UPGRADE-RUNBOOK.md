# Live upgrade runbook (direct/native server) — QUALIFIED

Status: QUALIFIED — qualified by the live drill of 2026-12-22, which executed this runbook end-to-end; see the drill receipt `docs/web-control-centre/live-upgrade-drill-receipt-20261222.md` (forward leg 958c3837→f17e2503, rollback and re-apply executed, all legs healthy, state-dir byte-identical). The drill evidence was accepted by the user on 2026-12-22. The host file `/var/lib/nexus-management/installation.json` keeps `upgrades_qualified` false pending a separate decision on live-file semantics; this qualification changed no host state.

Route: direct native systemd server (192.168.1.16-class host; service `nexus-management`, management port 8766).

Out of scope:

- Docker route (not the direct/native server route; no container operations).
- .deb route: `scripts/server-install-v1/preinst` refuses upgrades — it exits 1 with "Nexus server upgrades are not yet qualified; existing installation preserved." for any configure action other than `install`/`abort-upgrade`.
- Any live VPN routing operation.
- Firewall, DNS, state-dir and container changes of any kind.

Grounding: every procedure step below comes from the two real manual deployment transactions recorded in `docs/web-control-centre/catalog-live-deployment-receipt-20261222.md` (releases `dd0f9fd6...` then `958c3837...`), the lifecycle and state/update requirements of `docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md` (§0 lifecycle paragraph; "State and updates" paragraph; development-order item D; acceptance-gate paragraph), the pure packaging API `src/nexus/management/service_packaging.py`, the rollback projection `evaluate_rollback` and service unit template in `scripts/management_bootstrap_native_producer.py`, and the first-install-only refusal in `scripts/server-install-v1/preinst`. The 2026-12-22 deployment receipts recorded that `upgrades_qualified` remained false and that formal upgrade qualification was outstanding at that time; qualification of this runbook followed the 2026-12-22 drill and the user's acceptance (status above), and the host flag stays false pending a separate live-file decision.

## Preconditions and preflight

All preflight steps are nonmutating (deployment specification §0: "Support a nonmutating preflight, a reviewable change set..."). Record every observation before any write.

1. Service active: `systemctl is-active nexus-management.service` must report `active`. Expected observable: `active`. Failure: stop; do not proceed; bounded manual recovery only.
2. Management health: `curl http://127.0.0.1:8766/health` must return HTTP 200. Failure: stop; the host is not a valid upgrade baseline.
3. Releases-dir inventory: list `/opt/nexus/releases/`. Expected observable: the currently active release directory named by its wheel SHA-256 (for example the 2026-12-22 state: `958c3837...` active, with `dd0f9fd6...` and `ac97df09...` retained as rollback targets). Failure: stop; release inventory must be established before any change.
4. State-dir inventory and hash snapshot: inventory `/var/lib/nexus-management/` and record SHA-256 of every regular file. The inventory must include at least: `admin-auth.json`, `admin-password-required`, `configuration.json`, `credential.key`, `diagnostic-history`, `instance-id`, `logs`, `profiles`. This snapshot is the byte-identity baseline for the post-transaction comparison. The state dir is never written by this runbook.
5. Unit and drop-in current hashes: record SHA-256 of `/usr/lib/systemd/system/nexus-management.service` and of `/etc/systemd/system/nexus-management.service.d/lan-access.conf`, and record the old release hash each currently references. The unit `ExecStart` is release-addressed (`/opt/nexus/releases/<release>/venv/bin/python -I -m nexus.management.bootstrap --state-dir /var/lib/nexus-management`, per the unit template in `scripts/management_bootstrap_native_producer.py`, which substitutes the `@RELEASE@` placeholder). Failure: stop if either file is missing or references an unknown release.
6. Wheel hash match: compute the candidate wheel SHA-256 locally (for example `Get-FileHash` on the build host) and compute `sha256sum` on the host copy of the transferred wheel; the two digests must match programmatically (the 2026-12-22 transactions compared local and remote hashes this way: MATCH). Failure: discard the transfer; never install an unverified wheel.
7. Disk space: confirm sufficient free space under `/opt/nexus/releases/` for a new release directory (wheel plus fresh venv). Failure: stop with a repair proposal; do not prune unrelated content.
8. Pinned source commit: record the exact 40-character commit SHA the wheel was built from (the 2026-12-22 fix transaction pinned `9312e2b1...` and recorded it in `installation.json`). This value is written into the release manifest in the upgrade transaction.

Recheck the environment immediately before applying (deployment specification §0: "Recheck environment immediately before applying"). Steps 1–2 and 5 must be re-run after any pause between preflight and the transaction.

## Upgrade transaction

Ordered steps, exactly as grounded in the 2026-12-22 receipt transactions. For every step: action, expected observable, and failure behavior. Global failure rule (deployment specification §0): on failure undo only Nexus-owned changes using the `.bak-*` backups taken in step 6; never touch `/var/lib/nexus-management/`; no silent direct fallback; if automatic rollback cannot be verified, provide bounded manual recovery and stop.

1. Build wheel from pinned commit.
   - Action: from a clean export of the pinned commit, `git archive --format=zip` the tree and run `pip wheel --no-deps` on the export.
   - Expected observable: one `nexus_router-<version>-py3-none-any.whl` artifact.
   - Failure: stop; no host writes have occurred yet.
2. Verify hash.
   - Action: compute the wheel SHA-256 locally; transfer to the host; compute `sha256sum` there; compare programmatically.
   - Expected observable: digests equal (MATCH). The wheel SHA-256 becomes the release directory name (release `958c3837...` was named by its wheel SHA-256).
   - Failure: discard transfer; stop before any host write.
3. Stage release directory.
   - Action: create `/opt/nexus/releases/<wheel-sha256>/` (mode per the existing releases; the 2026-12-22 transaction installed to `/opt/nexus/releases/958c3837.../`).
   - Expected observable: directory exists; prior release directories are untouched (releases are never deleted or overwritten).
   - Failure: remove only the newly created directory (Nexus-owned); stop.
   - Collision rule: the release directory is named by the candidate wheel's SHA-256. If that hash equals an existing directory under `/opt/nexus/releases/` (possible when the pinned source is unchanged and the build is reproducible), STOP and record the collision; do not overwrite, rename, or force. The forward leg then cannot produce a new release identity, and qualification falls back to the recorded same-procedure transaction (the 2026-12-22 deployment receipts) plus the live rollback leg below.
4. Fresh venv.
   - Action: `/usr/bin/python3.13 -m venv --system-site-packages` inside the new release directory.
   - Expected observable: `/opt/nexus/releases/<wheel-sha256>/venv/` exists with its own `bin/python`.
   - Failure: remove only the new release directory; stop.
5. Write `installation.json` provenance manifest.
   - Action: write `installation.json` inside the release directory, UTF-8 no BOM, with every field: `source_commit` (the pinned 40-char commit), `wheel_sha256` (the release hash), `previous_release` (the hash of the release being replaced, e.g. `dd0f9fd6...`), `upgrades_qualified` (stays `false` until a drill qualifies this runbook — it is not flipped by a deployment), `publisher_authenticated` (stays `false`; no publisher signing evidence exists), `built_utc` (build timestamp, e.g. `2026-12-22T09:47:49Z`).
   - Expected observable: manifest present and parseable; `upgrades_qualified: false` and `publisher_authenticated: false` recorded verbatim.
   - Failure: remove only the new release directory; stop.
6. Lockstep unit + drop-in switch, with backups.
   - Action: create timestamped backups `.bak-<date>` of both `/usr/lib/systemd/system/nexus-management.service` and `/etc/systemd/system/nexus-management.service.d/lan-access.conf` (the 2026-12-22 transaction produced `.bak-20261222` and `.bak-20261222b`); then update both files in lockstep via sed of the old release hash to the new release hash.
   - Expected observable: both backups exist; both files reference only the new hash.
   - Failure: restore both files from the `.bak-*` backups (Nexus-owned changes only); stop. Never edit anything under `/var/lib/nexus-management/`.
7. Daemon reload and restart.
   - Action: `systemctl daemon-reload && systemctl restart nexus-management.service`.
   - Expected observable: `systemctl is-active` reports `active` with a new MainPID (the 2026-12-22 transaction observed `active`, MainPID `103877`).
   - Failure: restore unit and drop-in from the `.bak-*` backups, `daemon-reload`, restart; if the service does not return to `active`, stop with bounded manual recovery; no silent fallback to another release beyond the recorded previous release, and no state-dir repair.
8. Health check.
   - Action: `curl http://127.0.0.1:8766/health`.
   - Expected observable: HTTP 200.
   - Failure: execute the rollback transaction below; do not retry indefinitely.
9. API smoke check.
   - Action: authenticated read-only API check against the restarted service (the 2026-12-22 fix transaction verified `GET /api/provider-catalog` returned 200 with the bundled catalog — 7 services, `catalog_version` `2026.12.20.1` — after the wheel was missing `catalog.json`). Use an existing authenticated session; this runbook records no credentials (H13).
   - Expected observable: the smoke endpoint returns 200 with the expected payload shape for the pinned commit.
   - Failure: execute the rollback transaction below.
10. State-dir hash comparison.
    - Action: re-hash every file in `/var/lib/nexus-management/` (inventory from preflight step 4) and compare against the preflight snapshot.
    - Expected observable: byte-identical; all entries present (`admin-auth.json`, `admin-password-required`, `configuration.json`, `credential.key`, `diagnostic-history`, `instance-id`, `logs`, `profiles`).
    - Failure: stop immediately; escalate. Any state-dir difference is a conflict that this runbook does not resolve; it is never "fixed" by writing to the state dir.
11. Grep readback.
    - Action: grep both unit and drop-in for the new and old release hashes.
    - Expected observable: new hash appears exactly once per file; old hash has zero occurrences in both files (the 2026-12-22 readback: new hash once per file, old `dd0f9fd6...` zero occurrences in both).
    - Failure: restore from `.bak-*` backups, `daemon-reload`, restart, and re-verify; if still inconsistent, stop with bounded manual recovery.
12. Release inventory readback.
    - Action: list `/opt/nexus/releases/`.
    - Expected observable: the new release plus all previous releases present (the 2026-12-22 post-state: all three releases `958c3837...`, `dd0f9fd6...`, `ac97df09...` present).
    - Failure: stop; a missing prior release breaks the rollback guarantee.

Idempotent retry: if a step fails after partial completion, resume by exact phase (deployment specification §0: "Resume by exact installation identity and phase, not by blind rerun"), never by re-running the whole transaction blindly.

## Rollback transaction

1. Determine the target: read `previous_release` from the new release's `installation.json`, or from the `.bak-<date>` backups of the unit/drop-in taken in upgrade step 6. Both must agree; if they disagree, stop — do not guess.
2. Switch unit and drop-in back: sed the current release hash to the `previous_release` hash in `/usr/lib/systemd/system/nexus-management.service` and `/etc/systemd/system/nexus-management.service.d/lan-access.conf`, in lockstep, creating fresh timestamped `.bak-*` backups of the current files first.
3. `systemctl daemon-reload && systemctl restart nexus-management.service`.
4. Verify: `systemctl is-active` reports `active`; `curl http://127.0.0.1:8766/health` returns 200; grep readback shows the previous hash once per file and the failed release's hash zero occurrences.
5. State untouched: re-hash `/var/lib/nexus-management/` and compare against the preflight snapshot; it must be byte-identical. The rollback transaction never writes the state dir.
6. Releases are never deleted: the failed release directory remains on disk as evidence; `/opt/nexus/releases/` retains every release (the 2026-12-22 receipt treats all prior releases as intact rollback targets).

Rollback projection reference: `evaluate_rollback(observed)` in `scripts/management_bootstrap_native_producer.py` projects a rollback plan from observations `previous_release_intact`, `current_release_recorded` and `state_preserved`. It returns `OK`/`rollback_plan_clean` with steps `restore_previous_release`, `restart_management`, `preserve_state_directory` only when the previous release is intact and state is preserved; missing or malformed observations yield `UNKNOWN`; a missing previous release or unpreserved state yields `CONFLICT`; an unresolved current release yields `BLOCKED`. This function is a projection only, not an executor: nothing in the shipped tree calls it to perform a host rollback, and conflicts are declared, never resolved by the module. The human operator executes steps 1–6 above; the projection may be used to pre-check that a rollback plan is clean before starting.

## Applied vs verified

The deployment specification's "State and updates" paragraph requires distinguishing update available, downloaded, applied and verified, and making runtime impact explicit. Mapping onto this runbook:

- Update available: a wheel built from a pinned commit exists with a known SHA-256 (upgrade steps 1–2). Recorded by: the build operator, as wheel filename plus SHA-256 plus pinned source commit. No host impact.
- Downloaded: the wheel exists on the target host and its remote `sha256sum` matches the local digest (preflight step 6). Recorded by: the operator, as the local/remote digest pair. No host impact beyond the file transfer.
- Applied: the release directory, fresh venv and `installation.json` exist (steps 3–5), and the unit plus drop-in reference the new release with the service restarted (steps 6–7). Recorded by: the operator, as the transaction transcript plus grep readback. Runtime impact: the service process restarts; a logged-in management session is expected to survive (observed in the 2026-12-22 transaction).
- Verified: `/health` 200, API smoke check 200 with expected payload, state-dir hash byte-identity, and grep readback clean (steps 8–11). Recorded by: the operator, as the post-transaction observable evidence. Only this state may be described as verified, and even then `installation.json` keeps `upgrades_qualified: false` until a formal drill qualifies the upgrade path itself.

There is no automation today that records these states on the host; each state is recorded by the human operator in the drill receipt. The pure workspace API in `src/nexus/management/service_packaging.py` tracks its own candidate markers (`applied: False` in `selection()` and in `stage_release` manifests) inside a candidate workspace, not on the live host.

## Authority and holds

- No firewall, DNS, VPN, state-dir or container changes are authorized by this runbook. Only the release directory, the unit file, the drop-in file and the service restart are Nexus-owned changes.
- H13: no credentials, session tokens, passwords or API keys may appear in this document, in the drill transcript, or in any receipt derived from it. The live admin password must not be recorded anywhere; authenticated checks use existing sessions and are described without secret material.
- A live drill requires the standing live-server authority (the 2026-12-22 transactions were executed under it). This runbook is procedure text; drafting it authorizes nothing on the host.
- The .deb route is unqualified: `scripts/server-install-v1/preinst` exits 1 on any non-install configure action with "Nexus server upgrades are not yet qualified; existing installation preserved." The .deb upgrade path stays out of scope until separately qualified.
- The Docker route is out of scope for this runbook.
- No live VPN routing operation is part of any step. The API smoke check is a read-only catalog/API observation; it does not activate routing.

## Known gaps

- No host-side upgrade executor exists. `src/nexus/management/service_packaging.py` is a pure workspace API: `stage_release(path, wheel, *, source_commit)` stages candidate artifacts under a marked candidate workspace, `verify_release(path, release)` re-verifies them, `selection(path)` reads the candidate selection pointer, and `select_release(path, release, *, expected_revision)` selects a candidate — its own docstring states "Select candidate artifacts only. An applied/verified host update is NOT implied." Nothing in `src/nexus` imports or calls this module today (verified by search: no references under `src/nexus`). The live upgrade performed in the 2026-12-22 receipt was a manual operator transaction; there is no code path that would perform or verify it automatically.
- Journey gap (a): the tooling half now exists — `scripts/management_release_member_audit.py` (contract `nexus.management-release-member-audit/1`) cross-checks declared pyproject package-data against on-disk members and closes the tooling half of the 2026-12-22 catalog.json 503 defect class — but the journey flags are untouched (ND-04 journey flags remain False/PENDING_AUTHORIZATION). The end-to-end journey is not enabled by this tooling.
- `upgrades_qualified` flag semantics: the field in `installation.json` records that a release was deployed without upgrade qualification. It stays `false` for every deployment performed under this runbook, including a drill deployment, until the drill's evidence (below) is accepted and the flag semantics are separately changed by authority. `publisher_authenticated` likewise stays `false` absent publisher-signing evidence.
- Live-drill qualification is closed: the 2026-12-22 drill executed this runbook end-to-end and its evidence was accepted on 2026-12-22 (receipt: `docs/web-control-centre/live-upgrade-drill-receipt-20261222.md`). `upgrades_qualified` stays `false` on the host pending a separate decision on live-file semantics.

## Qualification evidence required

The 2026-12-22 drill recorded all of the following to qualify this runbook (deployment specification acceptance-gate paragraph: record supported OS/architecture, exact artifact hash/version, host/environment, prerequisite/permission scope, upgrade/recovery result and human interaction burden; qualified flows must be tested on actual declared hosts, not generic mocks):

1. Executed transaction transcript summary: every upgrade-transaction step above, executed in order, with its observed result and timestamp — OR, if the collision rule stopped the forward leg, a recorded collision (candidate hash equals an existing release) plus qualification of the forward leg by the 2026-12-22 same-procedure transactions recorded in the deployment receipts, with the rollback leg executed live in this drill.
2. Hashes before/after: preflight state-dir hash snapshot, unit/drop-in hashes and referenced release hash before; post-transaction hashes, new release hash, and grep readback results after.
3. State-dir hash equality: `/var/lib/nexus-management/` byte-identical before vs after, with the full inventory listed (including `credential.key`, `instance-id`, `configuration.json`, `profiles`, `logs`).
4. Health/API results: `/health` 200 before and after; the authenticated API smoke check result (status and payload shape), without any credential material.
5. Rollback leg result: the rollback transaction executed at least once (to the previous release and back, or to the previous release with the failed release retained), with health 200 after rollback and state untouched; optionally the `evaluate_rollback` projection result recorded alongside the observed rollback.
6. Human interaction burden: number of human interventions, commands executed manually, elapsed time, decisions required, errors encountered and their recovery (per the acceptance-gate evidence requirements; task success and elapsed time, not click counts alone).
7. Exact host identifiers: supported OS and architecture (for example Debian 12/13 amd64 per the preinst target matrix), the actual host identity (192.168.1.16-class), service name and port, Python interpreter version used for the venv (`/usr/bin/python3.13` in the 2026-12-22 transactions), and the prerequisite/permission scope used.

All seven items were recorded from the real 2026-12-22 drill on the declared host (see `docs/web-control-centre/live-upgrade-drill-receipt-20261222.md`); this runbook is QUALIFIED. `installation.json` keeps recording `upgrades_qualified: false` for deployments performed under it, pending a separate live-file decision by authority.
