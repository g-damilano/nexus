# Catalog live deployment and packaging-fix receipt (2026-12-22)

## Scope

Two live-server deployment transactions on 2026-12-22 to the LAN server 192.168.1.16 (service nexus-management, port 8766), the packaging fix between them, and their verification evidence. Manual deployment following deployment specification section 0.2/section 4; no runtime code changes are part of this receipt transaction.

## What happened

- Earlier on 2026-12-22, release `dd0f9fd6152c1b1b49e6fa97165fc11470615ebfea84ffa021a59b25a494eeea` (built from commit `2c3407a5b7dda8fffae3e378ff761f62a31752e4`) was deployed to the live LAN server 192.168.1.16 at `/opt/nexus/releases/dd0f9fd6.../`; service active, /health 200, catalog UI sections present, but authenticated `GET /api/provider-catalog` returned the fixed 503 `provider_catalog_unavailable`.
- Fix commit `9312e2b1364c95cd5accc905a63df14cb3215cd7` (packaging allowlist + regression test) landed, and a second transaction redeployed the fix as release `958c3837f478c58f59e3a06f32248b3df0d66c40b89dd3c17816d49a077593df`, restoring the catalog end-to-end (API 200, 7 services, full Providers view rendering).

## Diagnosis

`pyproject.toml` `[tool.setuptools.package-data]` for `"nexus.providers"` omitted `catalog.json`, so the wheel shipped without the bundled catalog; the installed distribution raised CatalogError("catalog_file_unavailable"). Source-tree tests passed because they read the repo file, not the installed distribution. The Dockerfile build path (`pip install .` from source) had the same latent gap.

## Fix (commit 9312e2b1364c95cd5accc905a63df14cb3215cd7)

- Files: `pyproject.toml` — added `"catalog.json"` to the `nexus.providers` package-data allowlist; `tests/test_management_packaging.py` — appended regression test `test_provider_catalog_is_declared_package_data`.
- Verification: 40 passed (`test_management_packaging.py` + `test_provider_catalog.py`), offline guard 0 blocked events; throwaway wheel build confirmed `nexus/providers/catalog.json` present.

## Redeployment (release 958c3837...)

- Wheel built from `9312e2b1` via `git archive --format=zip` + `pip wheel --no-deps`; wheel SHA-256 `958c3837f478c58f59e3a06f32248b3df0d66c40b89dd3c17816d49a077593df`; local Get-FileHash and remote sha256sum compared programmatically: MATCH.
- Installed to `/opt/nexus/releases/958c3837.../` with fresh venv (`/usr/bin/python3.13 -m venv --system-site-packages`); `installation.json` provenance manifest written (source_commit 9312e2b1..., wheel_sha256 958c3837..., previous_release dd0f9fd6..., upgrades_qualified false, publisher_authenticated false, built_utc 2026-12-22T09:47:49Z, UTF-8 no BOM).
- Catalog load proof from the NEW venv's python against the installed distribution: `services: 7 version: 2026.12.20.1`.
- Unit `/usr/lib/systemd/system/nexus-management.service` and drop-in `/etc/systemd/system/nexus-management.service.d/lan-access.conf` updated in lockstep via sed of the old hash; timestamped backups `.bak-20261222b` created before editing (earlier `.bak-20261222` backups also exist).
- `systemctl daemon-reload && systemctl restart nexus-management.service`: is-active `active`, MainPID `103877`. `curl http://127.0.0.1:8766/health` -> 200.
- Grep readback: new hash present once in each file; old hash `dd0f9fd6...` zero occurrences in both.
- `/opt/nexus/releases/` contains all three releases (958c3837..., dd0f9fd6..., ac97df09...). `/var/lib/nexus-management/` untouched (admin-auth.json, admin-password-required, configuration.json, credential.key, diagnostic-history, instance-id, logs, profiles all present).

## Browser verification

- Coordinator browser verification (logged-in session survived the restart): `GET /api/provider-catalog` -> 200 with `catalog_version` `2026.12.20.1` and 7 services (Private Internet Access, ProtonVPN, NordVPN, IVPN, Windscribe, AirVPN, Mullvad).
- Providers view renders: VPN services catalog (status "Catalog 2026.12.20.1 — informational metadata bundled with this build."), provider retrieval consent with 7 checkboxes, custom profile pre-qualification with 7-option service dropdown, catalog update evaluation section. The earlier "VPN service catalog unavailable. Nothing was retried." message is gone.
- Screenshot evidence saved outside the repo (temp), not committed.

## Rollback targets

`/opt/nexus/releases/` holds all three releases: the active `958c3837...`, plus `dd0f9fd6152c1b1b49e6fa97165fc11470615ebfea84ffa021a59b25a494eeea` and `ac97df09...` intact as rollback targets.

## Outstanding

- `upgrades_qualified` remains false; no qualified upgrade runbook exists; this was a manual spec section 0.2/section 4-compliant transaction. Formal upgrade qualification remains outstanding.

## Constraints honored

- No firewall, other-service, container, DNS, VPN or state changes; no push, no merge; no release publication.
- No credentials, session tokens or passwords appear in this receipt (H13).

## Byte evidence (CURRENT-STATUS.md append, 2026-12-22)

- Pre-append: 499,064 bytes; SHA-256 8805FFAD85318C0BC46C967A41325187A4CEF5254C1D3B69CB0BD4E58839ABE4; CR count == LF count == 5476; last two bytes 0D 0A; heading counts: all-H2 203, dated "^## 2026-" subset 198.
- Appended: 3,655 bytes - heading line, one blank line, four bullets, each line ending CRLF, final bytes CRLF.
- Post-append: 502,719 bytes; SHA-256 167DE6E57B81A09FAFE5FA147D266B1EDACCEEDD5CF22CB39328FBD8CCDB5B30; first-499,064-byte prefix verified byte-identical (prefix SHA-256 equals the pre-append SHA-256 above); CR count == LF count == 5482; last two bytes 0D 0A; heading counts: all-H2 204, dated subset 199.
- The entry cannot embed its own post-append hash (slice-6/7/8/9/10 precedent); these numbers live here. Receipt written with pure LF, UTF-8 no BOM; CURRENT-STATUS.md remains pure CRLF.

