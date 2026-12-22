# H14/ND-01 declaration seam receipt (count-149, 2026-12-22)

Receipt: NEXUS-H14-ND01-DECLARATION-20261222-01
Date: 2026-12-22. Branch `feature/web-control-centre-v01`.

## Scope and authority

Declaration-only slice: ONE pure declaration/composition seam in `scripts/`
that declares the H14 config-present runtime leg as gated-with-reason and
composes the ND-01 no-login posture read-only, plus its oracle-first test
file. NO auth flip (live posture untouched), NO live leg executed, NO host
contact (no Docker, no container, no server, no network), NO runtime change,
NO journey-flag change, NO `installation.json` field, NO new config key/env
var/CLI flag that could enable no-login. H13 honored: no credentials or
secrets anywhere in this slice (fixture canaries only).

HEAD pin at slice start: `36cc8d36211c4284b45e2f7735798edb5b940b2d`
(verified via `git rev-parse HEAD`; working tree held only the two
concurrent log files and unrelated untracked evidence, untouched by this
slice).

## Ledger definition (H14 dual-meaning resolved)

Ledger `docs/web-control-centre/remaining-slice-ledger-20261209.md`:

- Line 62 (§1 H14 row): "Image-level `docker build/run` qualification; bash
  execution of `run-runtime.sh` | Out of authority (DEP-IMG95-style host
  unit); structural parsing only stands".
- Line 79 (§2a owner revision, H14 row): image-level build/run and
  in-container `run-runtime.sh` execution owner-authorized on this host for
  the preview; "formal qualification record pending. Not yet an H14 closure
  claim."

This slice addresses the §1 image build/run + `run-runtime.sh` sense of H14
(NOT the 2026-12-11 reproducibility sense recorded elsewhere). The declared
leg disposition:

- Config-present runtime leg: GATED, reason `would_attempt_vpn_operation`.
  `docker/run-runtime.sh:23-26` exports `NEXUS_CONFIG_PATH`/`NEXUS_LOG_DIR`
  and execs `python -m nexus.runtime_service "$CONFIG_PATH"`;
  `src/nexus/runtime_service.py:11-28` builds `NexusRuntime.from_config`
  and `run_forever()` — ACTUAL VPN runtime execution. The H14 leg receipt
  (`docs/web-control-centre/local-docker-preview-h14-runtime-leg-receipt-
  20261220.md:81-83`) records verbatim: "The config-present runtime leg
  (actual `nexus.runtime_service` execution) REMAINS GATED — it would attempt
  VPN operation and was explicitly out of scope; it was not run."
- Guard legs A (missing config -> exit 1, `run-runtime.sh:8-11`) and B
  (regions-dir guard -> exit 1, `run-runtime.sh:15-21`): PASS as observed in
  the H14 leg receipt (count-124 evidence); recorded as fixed data, never
  re-qualified.

## Spec gates honored

- `docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md:108` (ND-01 row gate):
  "no unintended login removal" — flipping auth is a protected change
  requiring explicit qualification, never by inference.
- `docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md:69`: qualified
  single-owner loopback mode without routine account gate; host ownership +
  loopback/origin/CSRF as the boundary; no login-free remote admin.
- `docs/web-control-centre/deployment-profiles-v1.md:74`: "Installer code
  must not consume `target_access` as a runtime auth switch." Nothing here
  does; the resolver's denials stand.

## Write boundary (exactly these files)

| Path | Role |
|---|---|
| `scripts/management_h14_nd01_declaration.py` | New pure seam, contract `nexus.h14-nd01-declaration/1`; fixed `H14_OPEN_OBLIGATIONS` (config-present leg GATED, reason `would_attempt_vpn_operation`), fixed `H14_GUARD_LEGS` (A/B PASS, count-124, `requalified_here: False`), fixed ledger/spec references; `declaration(profile, invocation)` composes the posture read-only; all authority flags hardcoded False; `HOST_QUALIFICATION = "PENDING_AUTHORIZATION"`; fail-closed on unrecognized input; caller text never echoed (bounded CODES) |
| `tests/test_management_h14_nd01_declaration.py` | Oracle-first suite, 23 tests: authority denial 3, protected server path 2, fixed leg data 4, posture composition 2, adversarial sanitization 4, fail-closed 2, vocabulary/surface/determinism 3, non-mutation regression pins 3 |
| `docs/web-control-centre/h14-nd01-declaration-receipt-20261222.md` | This receipt (pure LF, UTF-8 no BOM) |
| `docs/web-control-centre/CURRENT-STATUS.md` | count-149 entry appended (pure CRLF, no BOM, no trailing newline) |

No file under `src/` or `nexus/` touched (scripts-only slice; mirror equality
untouched). Forbidden-set files untouched: `management_deployment_preflight.py`,
`management_no_login_posture.py`, `management_bootstrap_journey.py`,
`server.py`, `admin_auth.py`, `bootstrap.py`, `app.js`,
`tests/linux_server_package_replay.py`, `pyproject.toml`, acceptance
register, `installation.json`.

## Read-only consumption

- `scripts.management_deployment_preflight.deployment_profile_contract`
  imported and consumed read-only, exactly as the journey and posture seams
  do; the resolver was NOT edited; its denials (launch/auth-change/migration/
  readiness/routing all False) are carried forward, never overridden.
- `scripts.management_no_login_posture.project_no_login_transition` consumed
  read-only for the trusted LOCAL-DOCKER/local pair with an empty declaration
  — the posture's own fail-closed BLOCKED denial (`invalid_declaration`)
  stands: this seam declares no fixture satisfaction and never qualifies the
  transition. Server pairs keep `PROTECTED_PATH_GATE_REQUIRED` (the posture
  module's own server-pair outcome); no posture projection is composed for
  them.
- `scripts/management_bootstrap_journey.py` is NOT consumed: its service-stage
  evidence is `management_deployment_lifecycle` + `docker/entrypoint.sh` +
  `docker/compose.management.yaml` and does NOT include `run-runtime.sh`, so
  this slice claims no journey-stage evidence and never touches
  `MISSING_PIECES` or any journey flag.

## Test results (exact harness, verbatim outputs)

Harness (PowerShell, repo root; never bare pytest):
`$env:PYTHONPATH="H:\nexus-wcc-v01"; C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts\safe_pytest.py -q -o addopts= <files>`

1. Baseline before writing the module —
   `tests\test_management_bootstrap_journey.py`: `41 passed in 0.07s`,
   `Offline guard blocked events: []`.
2. New suite `tests\test_management_h14_nd01_declaration.py` (final run):
   `23 passed in 0.09s`, `Offline guard blocked events: []`.
   Recorded honestly: the FIRST run of the new suite had 2 failures
   (`2 failed, 21 passed in 0.18s`), both oracle-file bugs in the new test
   file only (`dict()` applied to the posture `FLAGS` tuple; a substring
   assertion that caught the `no_login_enabled_claimed` key name). Both
   fixed in the test file; the seam module was NOT modified.
3. Regression population (combined run, five files):
   `tests\test_management_no_login_posture.py`,
   `tests\test_management_deployment_preflight.py`,
   `tests\test_management_bootstrap_journey.py`,
   `tests\test_management_lan_http.py`,
   `tests\test_password_first_setup.py`:
   `179 passed in 3.32s`, `Offline guard blocked events: []`.

All runs carried the retained pytest-asyncio fixture-scope deprecation
warning (known, unchanged) and the `Packaged imports: <repo>/src/nexus;
offline guard active` guard line.

## Deviations

- None beyond the recorded first-run test-file corrections above. No scope
  expansion; no forbidden file touched; no host contact.

## Outstanding

- H14 config-present runtime leg REMAINS GATED — it needs separate live
  authority plus a VPN-safe config before any `nexus.runtime_service`
  execution; no H14 closure claim is made here.
- ND-01 no-login enablement REMAINS PENDING AUTHORIZATION (posture gates
  G06/G07/G09/G13/G14 open; `transition_authorized` False everywhere).
- Journey flags untouched (`MISSING_PIECES` (a)-(d) all still `closed:
  False`); journey module byte-unmodified.
- `installation.json` untouched (no host file read or written);
  `upgrades_qualified`/`publisher_authenticated` semantics unaffected.
- No push, no merge, no release publication.

## Constraints honored

- No production behavior change: the seam is declaration/composition only;
  every readiness/realization/authority flag hardcoded False;
  `HOST_QUALIFICATION = "PENDING_AUTHORIZATION"`; `live_posture_changed:
  False`; `h14_closure_claimed: False`; `no_login_enabled_claimed: False`
  in every result.
- No process, filesystem, network or mutation surface in the new module
  (pinned by the oracle's surface test).
- Caller values never echoed: bounded reason codes only; unknown inputs
  normalize to fail-closed codes (posture CODES pattern).
- H13: no credentials/secrets in source, tests or docs (fixture canaries
  only; diff-grep clean).
- Two exact-path commits; no `git add -u`/`-A`/`commit -a`; stash, origin
  and remote untouched.

## Byte evidence (CURRENT-STATUS.md append, 2026-12-22)

- Pre-append: 511,642 bytes; SHA-256
  `6F11035A9F3E1D058115EC7C2681A3193B79EE557E86D47AE87B0C72CFEE8CAB`;
  CR count == LF count == 5547; 5,548 lines; last bytes `75 73 68 2E`
  ("ush." — no trailing newline); heading counts: all-H2 210, dated
  "^## 2026-" subset 203.
- Appended: 2,574 bytes — separator (`\r\n\r\n---\r\n\r\n`) + H2 line +
  seven bullets, each line ending CRLF, final byte NOT a newline (no
  trailing newline preserved).
- Post-append: 514,216 bytes; SHA-256
  `A770CD7075E3FBBDC04BA81DF1238C873B2DBDF294C00F556C8141DBAA29F78D`;
  first-511,642-byte prefix verified byte-identical (prefix SHA-256 equals
  the pre-append SHA-256 above); CR count == LF count == 5559; 5,560 lines;
  last bytes `72 67 65 2E` ("rge." — no trailing newline); no BOM; heading
  counts: all-H2 211, dated subset 203.
- The entry cannot embed its own post-append hash (slice precedent); these
  numbers live here. This receipt is written with pure LF, UTF-8 no BOM;
  CURRENT-STATUS.md remains pure CRLF, no BOM.

## Commits

- Commit 1 (source + tests, exact paths `scripts/management_h14_nd01_declaration.py`,
  `tests/test_management_h14_nd01_declaration.py`):
  `f1b08acd79ad748bdf9cdfc4e043fe50ec7d70a2` —
  `feat(scripts): H14/ND-01 declaration seam + oracle-first tests`.
- Commit 2 (docs, exact paths
  `docs/web-control-centre/h14-nd01-declaration-receipt-20261222.md`,
  `docs/web-control-centre/CURRENT-STATUS.md`):
  `docs: H14/ND-01 declaration receipt + count-149` — hash not known at
  write time (count-147 precedent); recorded in the count-149 entry and the
  session return.
- Neither commit is pushed; neither is merged; origin ref
  `128a7f7c79c69981f6bc9debd4345071f71b62d7` and stash
  `b65b6e51b1017b8def735b2ce14e880f2581a358` untouched.
