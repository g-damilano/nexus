# Live upgrade drill receipt (Scenario A) (2026-12-22)

## Header

- Date: 2026-12-22 (transaction window 22:03:33Z to 22:04:30Z UTC).
- Host: 192.168.1.16 — Debian GNU/Linux 13 (trixie), x86_64, Python 3.13.5 (`/usr/bin/python3.13`), service `nexus-management` (port 8766), ActiveState=active, MainPID 1865015 at receipt time; disk `/dev/sda2` 226G total, 181G used, 34G free, 85% on `/`.
- Scenario: A — forward upgrade, live rollback, re-apply, all executed and observed on the live host.
- Authority: standing live-server authority; procedure per `docs/web-control-centre/LIVE-UPGRADE-RUNBOOK.md` (DRAFT). No firewall, DNS, VPN, state-dir or container changes were authorized or made; only the release directory, the unit file, the drop-in file and the service restart were touched.
- Purpose: evidence record for the runbook's "Qualification evidence required" items 1–7. This receipt records evidence; it does not itself qualify anything. The runbook remains DRAFT and `installation.json` keeps `upgrades_qualified: false` pending authority acceptance of this evidence.

## Build and artifact (upgrade steps 1–2)

- Wheel `nexus_router-0.1.0-py3-none-any.whl` built from HEAD `e296949465e343145e12fc7fce60a1d31cf02014` via `git archive --format=zip HEAD` + `pip wheel --no-deps` (Python 3.12).
- Wheel SHA-256: `f17e250303e2660aa1db7aec65cde7869add8982cb368083adfa43fc229c3e6d`.
- Local `Get-FileHash` vs remote `sha256sum`: compared programmatically — MATCH.
- Collision check against existing releases (`958c3837…`, `dd0f9fd6…`, `ac97df09…`): no collision — the forward leg proceeded; the collision-rule safety valve was not needed.

## Qualification evidence (runbook items 1–7, lines 129–136)

### Item 1 — Executed transaction transcript summary: RECORDED

Scenario A legs, each with its observed result:

- Forward `958c3837… → f17e2503…`: health 200 `{"management": "available"}`, `is-active`, MainPID 1863062, running cmdline `f17e2503…/venv`.
- Rollback `f17e2503… → 958c3837…` per `installation.json` `previous_release`, cross-checked against the `.bak-drill-20261222` backups: health 200, MainPID 1864137, cmdline `958c3837…/venv` (confirmed via ps).
- Re-apply `958c3837… → f17e2503…`: health 200, MainPID 1865015, cmdline `f17e2503…/venv` (confirmed via ps).
- Grep readback on every leg: target hash exactly 1 occurrence, other hash 0 occurrences, in BOTH `/usr/lib/systemd/system/nexus-management.service` and `/etc/systemd/system/nexus-management.service.d/lan-access.conf`.

### Item 2 — Hashes before/after: RECORDED

- `credential.key` `757e1fc1f31ec926317a63de1c26b41e2884be03f171812eb9a2ef45a71a6262`: unchanged in preflight and all three post-leg snapshots.
- Unit file: `add720d9ba419083387ff30c8b1a4d926a5e1a98783f6ad9bceef1f7f4e4244e` pre-switch → `af00c453b0c2e88feced8a6af72d6aca077624e3be2fdd27f3649974a19d634e` post.
- Drop-in: `ab83187c84a36c678653d3993c4afc080fdd7923bacb3b18dc32abb3763d6c16` pre → `5fad4dcb68c64381162693c2e5c62b4bd77032b7e64502c69ddd71cd4e3888f1` post.
- Backup chain: `.bak-drill-20261222` = add720d9/ab83187c (pre-switch ✓); `.bak-drill-rb-20261222-220413` = af00c453/5fad4dcb (new-referencing ✓); `.bak-drill-re-20261222-220429` = add720d9/ab83187c (old-referencing ✓ — rollback consistent).

### Item 3 — State-dir hash equality: RECORDED

- `/var/lib/nexus-management/`: 10-file inventory re-hashed after every leg. Protected files byte-identical in all legs: `admin-auth.json` (984bc4c7…), `admin-password-required` (da10a762…), `configuration.json` (c60b272b…), `credential.key` (757e1fc1…), `instance-id` (6e1b3683…), both `.management.lock` (6e340b9c…), `logs/nexus_info.log` (empty, e3b0c442…), `profiles/` (empty dir).
- Service-owned runtime writes change at restart by design (NEXUS_LOG_DIR): `diagnostic-history/history.json` and `logs/nexus_debug.log`. No drill command wrote to the state dir. Recorded as a runbook step-10 wording gap (transaction writes vs service-owned writes) — see Deviations.

### Item 4 — Health/API results: RECORDED

- Unauthenticated probe → 401 "Local login required." (expected; H13 — no credentials in the worker packet).
- Per-venv catalog load proof, from each release's own venv python: f17e2503 venv → "services: 7 version: 2026.12.20.1"; 958c3837 venv → same; f17e2503 venv (re-apply) → same.
- Coordinator browser verification (runbook item 4's authenticated smoke check; existing session, no credential material recorded): pre-drill session (localStorage prefix `-z4FWWZv`, established 2026-12-22, predates the drill) → GET /health 200; GET /api/auth 200 (mode password); GET /api/provider-catalog 200, 7 services (Private Internet Access, ProtonVPN, NordVPN, IVPN, Windscribe, AirVPN, Mullvad), catalog version 2026.12.20.1.
- Post-drill (after forward + rollback + re-apply restarts): same session still valid — /health 200, /api/auth 200, /api/provider-catalog 200 with 7 services and version 2026.12.20.1. Session survived restart = state-dir session store persisted intact.
- UI reload on f17e2503: dashboard renders; Providers view renders all 7 services with metadata, catalog 2026.12.20.1, retrieval consent (7 checkboxes), custom profile pre-qualification (7-option dropdown).

### Item 5 — Rollback leg result: RECORDED

- The rollback transaction was executed at least once, live: `f17e2503… → 958c3837…` per the recorded `previous_release`, health 200 after rollback, state untouched (item 3), then re-applied back to f17e2503 with health 200 (item 1).
- The `evaluate_rollback` projection was NOT exercised (optional per item 5); the observed rollback is recorded instead.

### Item 6 — Human interaction burden: RECORDED

- 0 human interventions mid-transaction; 4 service restarts; server-side elapsed staging→final verified ≈ 1.5 min (22:03:33Z → 22:04:30Z); 0 errors; no recovery paths exercised; all fail-closed traps stayed idle.

### Item 7 — Exact host identifiers: RECORDED

- OS/architecture: Debian GNU/Linux 13 (trixie), x86_64 (per `/etc/os-release` PRETTY_NAME and `uname -m`).
- Host identity: 192.168.1.16-class LAN server; service name `nexus-management`, port 8766; Python interpreter for the venv `/usr/bin/python3.13` (Python 3.13.5).
- Prerequisite/permission scope: standing live-server authority (root SSH); read-only preflight; Nexus-owned changes limited to the release directory, unit file, drop-in and service restart.

## Deviations and observations

- H13: no credentials, session tokens or passwords appear in this receipt or the drill transcript; the authenticated smoke check used an existing browser session and is described without secret material.
- `installation.json` of f17e2503 records BOTH `built_utc` (runbook field name) and `built_at` (task field name) with identical value `2026-12-22T22:03:33Z`, mirroring the existing manifest schema (purpose, branch, wheel_filename, note, release). Recorded fields: `release`/`wheel_sha256` = f17e2503…, `previous_release` = `958c3837f478c58f59e3a06f32248b3df0d66c40b89dd3c17816d49a077593df`, `source_commit` = e2969494…, `upgrades_qualified` false, `publisher_authenticated` false.
- Runbook step-10 wording gap: the state-dir step says hashes stay byte-identical, but service-owned runtime writes (`diagnostic-history/history.json`, `logs/nexus_debug.log` under NEXUS_LOG_DIR) legitimately change at restart. The drill's protected-file inventory (item 3) is byte-identical across legs; the wording should distinguish transaction writes from service-owned writes.
- The runbook remains DRAFT; no qualification is claimed by this receipt. `upgrades_qualified` stays false in `installation.json` pending authority acceptance of this evidence; `publisher_authenticated` stays false; journey flags untouched.
- The .deb route and the Docker route are out of scope.
- No host-side upgrade executor exists; this was a manual operator transaction per the runbook procedure (known gap, runbook line 120).

## Final state

- Service `nexus-management` active on release f17e2503 (MainPID 1865015), health 200.
- All 4 releases intact in `/opt/nexus/releases/`: `958c3837…`, `ac97df09…`, `dd0f9fd6…`, `f17e2503…`; backup chain complete (`.bak-drill-20261222`, `.bak-drill-rb-20261222-220413`, `.bak-drill-re-20261222-220429`).
- Transcript reference: drill scripts preserved at `C:\Users\giaco\AppData\Local\Temp\opencode\drill-{stage,switch-forward,rollback,reapply}.sh` (local) and `/tmp/drill-*-r.sh` (host); each `set -euo pipefail` with fail-closed rollback traps.
