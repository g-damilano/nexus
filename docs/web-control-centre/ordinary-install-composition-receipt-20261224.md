# Ordinary-install composition declaration receipt (count-150, 2026-12-24)

Receipt: NEXUS-ORDINARY-INSTALL-COMPOSITION-20261224-01
Date: 2026-12-24. Branch `feature/web-control-centre-v01`.

## Scope and authority

Declaration-only slice (slice-15): ONE pure declaration seam in `scripts/`
that composes the QUALIFIED ordinary install procedure for the direct/native
server route as fixed data — journey gap (b)
`ordinary_install_procedure_composition` — plus its oracle-first test file
and this receipt. NO installer, NO host access (no SSH, no server, no
network, no container), NO runtime change, NO journey flag flipped, NO
`installation.json` field, NO new config key/env var/CLI flag, NO secrets
(H13 honored: no credentials or key material anywhere in this slice).
Journey gap flags are NOT flipped here: the open fixed data stays open;
closure is a separate orchestrator decision and is never claimed by this
seam.

HEAD pin at slice start: `02018570384ae62a9e1c3686219cb6ea7fa967f7`
(verified via `git rev-parse HEAD`; working tree held only the two
concurrent log files and unrelated untracked evidence, untouched by this
slice; `stash@{0}` intact).

## Gap definition (obligations map §2 install row, item (b))

`docs/web-control-centre/deployment-bootstrap-obligations-map-20261209.md`
line 56 (§2 Install row, missing piece (b)): "One documented
ordinary-install procedure per route that starts from an installed artifact
(retained wheel/image) rather than a checkout — currently split across
DEP-CHECK/DEP-ART/DEP-IMG95/DEP-START95 receipts, not composed into a
single journey projection." The journey module
(`scripts/management_bootstrap_journey.py`, lines 81-86) enumerates the gap
as `MISSING_PIECES` row (b), `ordinary_install_procedure_composition`,
stage `install`, `closed: False`. This seam composes the procedure text for
the direct/native server route from the QUALIFIED runbook; it does NOT touch
the journey module and does NOT flip any flag.

## Grounding citations (runbook line numbers)

Normative content: `docs/web-control-centre/LIVE-UPGRADE-RUNBOOK.md`
(STATUS: QUALIFIED, line 3 — qualified by the live drill of 2026-12-22,
user acceptance 2026-12-22). Every declared step cites its runbook line
range; the oracle test re-verifies each cited range exists in the runbook
file and pins the runbook-derived vocabulary per step:

- Step 1 `preflight_environment_checks` — runbook lines 16-29 (preconditions
  and preflight; nonmutating; record every observation before any write;
  recheck after any pause, line 29).
- Step 2 `build_wheel_from_pinned_commit` — lines 35-38.
- Step 3 `verify_wheel_hash` — lines 39-42 (local vs `sha256sum`,
  programmatic compare, MATCH; wheel SHA-256 names the release dir).
- Step 4 `stage_release_directory` — lines 43-47 (collision rule: STOP,
  never overwrite/rename/force).
- Step 5 `create_fresh_venv` — lines 48-51.
- Step 6 `write_installation_manifest` — lines 52-55 (`installation.json`
  UTF-8 no BOM; `upgrades_qualified` stays false; `publisher_authenticated`
  stays false).
- Step 7 `lockstep_unit_dropin_switch` — lines 56-59 (`.bak-<date>` backups;
  lockstep sed; never edit the state dir).
- Step 8 `daemon_reload_and_restart` — lines 60-63.
- Step 9 `health_check` — lines 64-67 (`/health` 200).
- Step 10 `api_smoke_check` — lines 68-71 (existing authenticated session;
  no credentials recorded, H13).
- Step 11 `state_dir_hash_comparison` — lines 72-75 (byte-identity).
- Step 12 `grep_readback` — lines 76-79.
- Step 13 `release_inventory_readback` — lines 80-83.
- Step 14 `rollback_transaction` — lines 87-96 (target agreement rule,
  lockstep switch-back, health/grep/state verification, releases never
  deleted; `evaluate_rollback` remains a projection only, line 96).
- Failure rules — global failure rule line 33; idempotent retry (resume by
  exact phase) line 85.

## Write boundary (exactly these files)

| Path | Role |
|---|---|
| `scripts/management_ordinary_install.py` | New pure seam, contract `nexus.ordinary-install-procedure/1`; fixed `PROCEDURE_STEPS` (14 ordered steps, runbook-grounded with line citations), fixed `FAILURE_RULES`, fixed `JOURNEY_GAP_B` (closed False, closure authority `separate_orchestrator_decision`); `AUTHORITY = "PENDING_AUTHORIZATION"`; all six FLAGS hardcoded False; `procedure_projection()` takes NO caller input and returns a deepcopy of the fixed data; only import is `copy`; no filesystem/network/process surface |
| `tests/test_management_ordinary_install.py` | Oracle-first suite, 16 tests: import purity (AST-pinned `copy`-only imports) 2, contract/authority posture 3, procedure shape 3, runbook grounding 2, deepcopy isolation 2, no caller-echo surface 2, journey gap (b) open + journey module unchanged 2 |
| `docs/web-control-centre/ordinary-install-composition-receipt-20261224.md` | This receipt (pure LF, UTF-8 no BOM) |
| `docs/web-control-centre/CURRENT-STATUS.md` | count-150 entry appended (pure CRLF, no BOM, no trailing newline) |

No file under `src/` or `nexus/` touched (scripts-only slice; mirror equality
untouched). Forbidden-set files untouched: `management_bootstrap_journey.py`,
`server.py`, `admin_auth.py`, `bootstrap.py`, `app.js`, any frozen test, any
existing receipt, `pyproject.toml`, acceptance register, `installation.json`.

## Test results (exact harness, verbatim outputs)

Harness (PowerShell, repo root; never bare pytest):
`$env:PYTHONPATH="H:\nexus-wcc-v01"; C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts\safe_pytest.py -q -o addopts= <files>`

1. New suite `tests\test_management_ordinary_install.py` (final run):
   `16 passed in 0.11s`, `Offline guard blocked events: []`.
   Recorded honestly: the FIRST run failed at collection (oracle-file bug:
   `Path / tuple` in the test's module-path construction) and the SECOND
   run had 1 failure (`1 failed, 15 passed in 0.13s`, oracle bug: the test
   appended to the projection's `steps` tuple). Both fixed; the projection
   now returns `list(deepcopy(...))` for `steps`/`failure_rules` (journey
   `MISSING_PIECES` list pattern) so mutation-isolation is exercisable.
2. Regression `tests\test_management_bootstrap_journey.py` (unchanged, no
   regression): `41 passed in 0.10s`, `Offline guard blocked events: []`.

All runs carried the retained pytest-asyncio fixture-scope deprecation
warning (known, unchanged) and the `Packaged imports: <repo>/src/nexus;
offline guard active` guard line.

## Explicit statements

- Journey flags NOT flipped: `scripts/management_bootstrap_journey.py` is
  byte-unmodified; `MISSING_PIECES` rows (a)-(d) all remain `closed: False`;
  gap (b) `ordinary_install_procedure_composition` remains OPEN fixed data in
  the journey module. The seam's own `JOURNEY_GAP_B.closed` is False and its
  `gap_closed` projection field is False. Closure is a separate orchestrator
  decision.
- No runtime change: no file under `src/` or `nexus/` touched; no app,
  server, auth, bootstrap or UI file modified; nothing installed, started,
  stopped or restarted.
- No host contact: no SSH, no network, no server, no container, no Docker;
  the module has no filesystem/process/network imports (oracle-pinned) and
  the projection accepts no caller input (signature-pinned empty).
- No credentials: H13 honored — no secrets, tokens, passwords or key
  material in module, tests or receipt.
- Authority posture: `AUTHORITY = "PENDING_AUTHORIZATION"`; all six FLAGS
  (`install_authorized`, `host_contact_authorized`, `runtime_changed`,
  `procedure_qualified_here`, `gap_b_closed`, `deployment_authorized`)
  hardcoded False in every projection.
- No push, no merge, no release publication; stash untouched.

## Byte evidence (CURRENT-STATUS.md append, 2026-12-24)

- Pre-append: 514,216 bytes; SHA-256
  `A770CD7075E3FBBDC04BA81DF1238C873B2DBDF294C00F556C8141DBAA29F78D`;
  CR count == LF count == 5559; last bytes `72 67 65 2E` ("rge." — no
  trailing newline); no BOM (first 3 bytes `35 32 78` = "52x").
- Appended: 1,787 chars — separator (`\r\n\r\n---\r\n\r\n`) + H2 line +
  blank line + six bullets; every line ending CRLF, final byte NOT a
  newline (no trailing newline preserved).
- Post-append: 516,003 bytes; SHA-256
  `B8911B00DCB86BD1F3A21C38CC9FF75C9F4BDDF7B7B33F61B9A9B557A9C001DD`;
  first-514,216-byte prefix verified byte-identical (prefix SHA-256 equals
  the pre-append SHA-256 above); CR count == LF count == 5570; 5,571 lines;
  last bytes `6f 6d 6d 69 74 22 29 2E` ("ommit")." — no trailing newline);
  no BOM (first 3 bytes `23 20 4E` = "# N").
- The entry cannot embed its own post-append hash (slice precedent); these
  numbers live here.
- This receipt is written with pure LF, UTF-8 no BOM; CURRENT-STATUS.md
  remains pure CRLF, no BOM, with no trailing newline after the count-150
  entry.
