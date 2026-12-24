# Install-to-first-access handoff composition declaration receipt (count-151, 2026-12-24)

Receipt: NEXUS-FIRST-ACCESS-HANDOFF-COMPOSITION-20261224-01
Date: 2026-12-24. Branch `feature/web-control-centre-v01`.

## Scope and authority

Declaration-only slice (slice-16): ONE pure declaration seam in `scripts/`
that composes the install→first-access handoff as fixed ordered data —
journey gap (c) `install_to_first_access_handoff_projection` — plus its
oracle-first test file and this receipt. NO installer, NO host access (no
SSH, no server, no network, no container), NO runtime change, NO journey
flag flipped, NO `installation.json` field, NO new config key/env var/CLI
flag, NO secrets (H13 honored: no credentials or key material anywhere in
this slice; quoted startup-banner text contains no secret). Journey gap
flags are NOT flipped here: the open fixed data stays open; closure is a
separate orchestrator decision and is never claimed by this seam.

HEAD pin at slice start: `0816ab0066659dd4495c306406309092e7ddbf8c`
(verified via `git rev-parse HEAD`; working tree held only the two
concurrent log files (`nexus_debug.log`, `nexus_info.log`) and unrelated
untracked evidence from other lanes, untouched by this slice; `stash@{0}`
intact).

## Gap definition (journey MISSING_PIECES row (c))

`scripts/management_bootstrap_journey.py` lines 87-92 enumerate
`MISSING_PIECES` row (c): `install_to_first_access_handoff_projection`,
stage `first_access`, `closed: False`. The same open gap is enumerated in
`scripts/management_bootstrap_native_producer.py` lines 176-180
(`{"gap": "(c)", "name": "install_to_first_access_handoff_projection",
"closed": False}`), cited in that module's comment as "Map §2 gap (c),
enumerated as open fixed data; never closable here." Both files are
byte-unmodified by this slice; the seam's own `JOURNEY_GAP_C.closed` is
False and mirrors the journey row without touching it.

## Grounding citations (exact line anchors)

Normative sources; every declared step cites its anchors, and the oracle
test re-verifies each cited file/line-range exists and pins the
bootstrap/spec-derived vocabulary per step:

- `src/nexus/management/bootstrap.py` lines 1-8 (module docstring): fresh
  instances open with browser-side administrator password setup; no
  bootstrap token is issued, printed or stored, and no token is ever
  accepted; configured administrator passwords and device sessions persist
  across management restarts; the encryption key is private instance state,
  not a browser credential or an environment-wide default.
- `src/nexus/management/bootstrap.py` lines 231-237 (`BootstrapState`
  docstring): token_path/auth_path are inert legacy references; current
  versions never write, read or accept them.
- `src/nexus/management/bootstrap.py` lines 249-292 (`prepare_state`):
  fresh unconfigured instances receive no bootstrap credential of any kind
  (lines 254-255); the first administrator password is created in the
  browser first-run screen; the instance identity/key pair is created
  create-only and incomplete/invalid identity-key is an error, never a
  silent rotation (lines 270-279); the config seed is loopback-only
  (`127.0.0.1`, lines 280-285).
- `src/nexus/management/bootstrap.py` lines 368-379 (`main` ready()): the
  loopback URL is printed only after listening sites have started (a failed
  bind never prints a seemingly usable entry point); configured instances
  get the sign-in banner ("Administrator password sign-in. Sessions survive
  management restarts. No VPN is started."), fresh instances the first-run
  banner ("First run: open the URL above and create your administrator
  password. No VPN is started.").
- `scripts/management_bootstrap_journey.py` lines 87-92 (MISSING_PIECES
  row (c), open fixed data), lines 52-58 (`STAGE_EVIDENCE["first_access"]`:
  FA-CHECK, FA-ISSUE95, FA-BOOT, GUI95, `src/nexus/management/bootstrap.py`
  — the seam's `EVIDENCE_VOCABULARITY`, references only, never
  re-qualified) and lines 29-37 (the FLAGS vocabulary the seam inherits
  unchanged).
- `scripts/management_bootstrap_native_producer.py` lines 176-180 (gap (c)
  open fixed data entry).
- `docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md` line 69 (ND-01):
  the qualified single-owner loopback mode opens the default web interface
  without routine account selection, password entry or bootstrap-token
  retrieval; protected first access is preserved for all other scopes and
  legacy deployments; host ownership plus loopback/origin/CSRF protection
  is the access boundary; no login-free remote admin.

Per-step anchors in the declared `HANDOFF_STEPS`:

- Step 1 `install_ends_with_service_running` — spec line 69; bootstrap.py
  254-255.
- Step 2 `operator_opens_printed_loopback_url` — bootstrap.py 368-379.
- Step 3 `fresh_instance_browser_password_setup` — bootstrap.py 1-8,
  231-237, 249-292, 368-379.
- Step 4 `identity_key_created_as_private_instance_state` — bootstrap.py
  1-8, 249-292.
- Step 5 `password_and_sessions_persist_across_restarts` — bootstrap.py
  1-8, 368-379.
- Step 6 `nd01_posture_statement` — spec line 69.

## Write boundary (exactly these files)

| Path | Role |
|---|---|
| `scripts/management_first_access_handoff.py` | New pure seam, contract `nexus.first-access-handoff/1`; fixed `HANDOFF_STEPS` (6 ordered steps, each with `evidence` vocabulary and `source` anchor tuple), fixed `JOURNEY_GAP_C` (closed False, closure authority `separate_orchestrator_decision`), fixed `EVIDENCE_VOCABULARITY`; `AUTHORITY = "PENDING_AUTHORIZATION"`; all seven FLAGS (journey vocabulary) hardcoded False; `handoff_projection()` takes NO caller input and returns a deepcopy of the fixed data; only import is `copy`; no filesystem/network/process surface |
| `tests/test_management_first_access_handoff.py` | Oracle-first suite, 16 tests: import purity (AST-pinned `copy`-only imports) 2, contract/authority posture 3, handoff shape 2, grounding (file/line-anchor existence + per-step vocabulary) 2, deepcopy isolation 2, no caller-echo surface 2, journey gap (c) open + journey/producer modules unchanged 3 |
| `docs/web-control-centre/first-access-handoff-composition-receipt-20261224.md` | This receipt (pure LF, UTF-8 no BOM) |
| `docs/web-control-centre/CURRENT-STATUS.md` | count-151 entry appended (pure CRLF, no BOM, no trailing newline) |

No file under `src/` or `nexus/` touched (scripts-only slice; mirror equality
untouched). Forbidden-set files untouched:
`management_bootstrap_journey.py`, `management_bootstrap_native_producer.py`,
`server.py`, `admin_auth.py`, `bootstrap.py`, `nexus_debug.log`,
`nexus_info.log` (pre-existing dirty, untouched), all untracked files from
other lanes (e.g. `scripts/management_native_replace_transaction.py`),
`stash@{0}`.

## Test results (exact harness, verbatim outputs)

Harness (PowerShell, repo root; never bare pytest):
`$env:PYTHONPATH="H:\nexus-wcc-v01"; C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts\safe_pytest.py -q -o addopts= <files>`

1. New suite `tests\test_management_first_access_handoff.py`:
   - Run 1 (oracle-first, before the module existed): collection error,
     `ModuleNotFoundError: No module named 'scripts.management_first_access_handoff'`
     — expected; the oracle was written and verified failing before the
     module.
   - Run 2 (after first module draft): `1 failed, 15 passed in 0.10s` —
     oracle failure: the step-6 action text used lowercase "no login-free
     remote admin" while the frozen oracle token pinned the spec sentence
     capitalization "No login-free remote admin". Fixed in the MODULE (not
     the oracle) by carrying the spec sentence verbatim.
   - Run 3 (final): `16 passed in 0.07s`,
     `Offline guard blocked events: []`.
2. Regression `tests\test_management_bootstrap_journey.py` (unchanged, no
   regression): `41 passed in 0.06s`,
   `Offline guard blocked events: []`.

All runs carried the retained pytest-asyncio fixture-scope deprecation
warning (known, unchanged) and the `Packaged imports: <repo>/src/nexus;
offline guard active` guard line.

## Explicit statements

- Journey flags NOT flipped: `scripts/management_bootstrap_journey.py` and
  `scripts/management_bootstrap_native_producer.py` are byte-unmodified;
  gap (c) `install_to_first_access_handoff_projection` remains OPEN fixed
  data (`closed: False`) in both. The seam's own `JOURNEY_GAP_C.closed` is
  False and its `gap_closed` projection field is False. Closure is a
  separate orchestrator decision.
- No runtime change: no file under `src/` or `nexus/` touched; no app,
  server, auth, bootstrap or UI file modified; nothing installed, started,
  stopped or restarted.
- No host contact: no SSH, no network, no server, no container, no Docker;
  the module has no filesystem/process/network imports (oracle-pinned) and
  the projection accepts no caller input (signature-pinned empty).
- No credentials: H13 honored — no secrets, tokens, passwords or key
  material in module, tests or receipt (quoted banner text carries no
  secret; hostile canaries in the oracle never appear in any projection).
- Authority posture: `AUTHORITY = "PENDING_AUTHORIZATION"`; all seven FLAGS
  (`launch_authorized`, `provisioning_authorized`, `state_written`,
  `authentication_change_authorized`, `migration_authorized`,
  `management_ready`, `routing_verified` — journey vocabulary, lines 29-37)
  hardcoded False in every projection.
- No push, no merge, no release publication; stash untouched.

## Byte evidence (CURRENT-STATUS.md append, 2026-12-24)

- Pre-append: 516,003 bytes; SHA-256
  `B8911B00DCB86BD1F3A21C38CC9FF75C9F4BDDF7B7B33F61B9A9B557A9C001DD`;
  CR count == LF count == 5570; last bytes `74 22 29 2E` ("t")." — no
  trailing newline); no BOM (first 3 bytes `23 20 4E` = "# N").
- Appended: 2,323 chars / 2,325 UTF-8 bytes (one em-dash E2 80 94, valid
  UTF-8) — separator (`\r\n\r\n---\r\n\r\n`) + H2 line + blank line +
  six bullets; every line ending CRLF, final byte NOT a newline (no
  trailing newline preserved).
- Post-append: 518,328 bytes; SHA-256
  `3416A920FD7844A257C5DEE14924FDD0554E367F6F72C654F045B1FB8AEEB4E3`;
  first-516,003-byte prefix verified byte-identical (prefix scan against
  the pre-append bytes: unchanged); CR count == LF count == 5581; last
  bytes `6D 69 74 22 29 2E` ("mit")." — no trailing newline); no BOM
  (first 3 bytes `23 20 4E` = "# N").
- The entry cannot embed its own post-append hash (slice precedent); these
  numbers live here.
- This receipt is written with pure LF, UTF-8 no BOM; CURRENT-STATUS.md
  remains pure CRLF, no BOM, with no trailing newline after the count-151
  entry.