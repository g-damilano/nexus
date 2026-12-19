# DIRECT-SERVER composition seam receipt (2026-12-19)

Bounded slice: pure-source DIRECT-SERVER composition seam — the direct-server
analogue of the landed LOCAL-DOCKER bootstrap entry
(`scripts/local_docker_bootstrap.py` / `tests/test_local_docker_bootstrap.py`).
One new module composing the documented native command shape
(`docs/web-control-centre/direct-server-command-v1.md`:
`sudo apt install ./nexus-server_<ver>_all.deb` on Debian 12 amd64 + systemd;
readiness = service active + owned loopback listener + `/health`) into an
ordered preflight → deb_probe → install_probe → service_probe → first-access
handoff sequence. **Source + fixture evidence only. No live apt/systemd/Docker
execution. No deployment claims. All execution qualification stays HOLD.**

## HEAD

- Start: `0866e82e206654c494597bb23caef076b2a2e5c2` (feature/web-control-centre-v01).
- End: `903668ca379a620b3bf296c52d8935566411717e`. Two intervening commits
  (`241fba4b`, `903668ca`) landed from a concurrent docs-only lane during this
  slice (UX-ACCEPTANCE-REGISTER-v1.json execution history + CURRENT-STATUS.md);
  `git diff 0866e82e..HEAD` touches no scripts/, tests/, src/, nexus/ path and
  no consumed neighbor. **No commit/push/merge/stash/reset/checkout/clean was
  performed by this lane**; the orchestrator commits after independent review.
- Stash verified untouched at both checkpoints:
  `stash@{0}: WIP on feature/web-control-centre-v01: b2f44a8e`
  (password-first Docker candidate launcher). Left as-is.
- Pre-existing workspace modifications (`docs/web-control-centre/design-system/
  UX-ACCEPTANCE-REGISTER-v1.json`, `nexus_debug.log`, `nexus_info.log`, other
  untracked lanes) were present before this slice and were NOT touched.

## Deliverables (git hash-object)

- `scripts/direct_server_bootstrap.py` — `2331b197485b3198c5329b26b6c8f0930ae927a7`
  (post-review correction; original slice blob `5fcd1cec448dac475d1305747fd377a126ba9c82`,
  docstring-only change)
- `tests/test_direct_server_bootstrap.py` — `3efcd946c27b9d31bf451df4550580868f1a7239`
- `docs/web-control-centre/direct-server-bootstrap-receipt-20261219.md` — this receipt
- Evidence: `docs/web-control-centre/evidence/direct-server-bootstrap-20261219/`
  (`red-oracle-import-failure.txt`, `green-oracle.txt`,
  `replay-local-docker-bootstrap.txt`, `replay-consumed-neighbors.txt`) —
  sanitized; no secrets.

Placement: `scripts/` + `tests/` + `docs/` only. **No existing file was
modified**: `scripts/local_docker_bootstrap.py`,
`scripts/management_bootstrap_native_producer.py`,
`scripts/management_deployment_native_transaction.py`,
`scripts/management_deployment_lifecycle.py`,
`scripts/package_linux_server.py`, `tests/test_local_docker_bootstrap.py`,
`src/nexus/**`, `nexus/**`, `scripts/server-install-v1/**`, `nexus_debug.log`,
`nexus_info.log` are all byte-unchanged (git status clean for them across the
slice; the two log files carry only pre-existing modifications from before this
lane started). No mirror obligation created.

## Design summary (consume, never duplicate)

- Contract identity `nexus.direct-server-bootstrap/1`; delegates
  profile/invocation resolution and the OK/CONFLICT/UNKNOWN/BLOCKED taxonomy to
  the frozen `nexus.deployment-lifecycle/1` contract
  (`scripts/management_deployment_lifecycle.lifecycle_contract`, pinned pair
  DIRECT-SERVER/direct → adapter `native_systemd`; any other pair, including
  container-shaped invocations, is BLOCKED `unsupported_profile_or_invocation`).
  Neither frozen module was edited.
- Preflight native-target gate consumes
  `scripts/management_deployment_native_transaction.evaluate_native_transaction`
  (ND-06 seam): container-shaped targets are rejected there as
  `container_target_not_native`, never substituted by a Docker replay;
  unconfirmed native targets and absent systemd managers are likewise BLOCKED
  through the consumed seam before any planned command is issued.
- First-access handoff consumes
  `scripts/management_bootstrap_native_producer.project_access_handoff`; the
  obligations-map §2 gap (c) `install_to_first_access_handoff_projection`
  stays **OPEN** in every result and is never closable here. Unit-asset
  production is referenced through the consumed producer seam
  (`generate_unit_assets` delegate `native_unit_assets`); no unit text is
  re-declared.
- Candidate artifact: `scripts/package_linux_server.py` was **NOT imported** —
  it mutates `sys.path` and imports packaged modules at import time, which the
  pure-source boundary forbids. Instead the candidate deb filename
  `nexus-server_0.1.0+candidate.0a57c6885660_all.deb` is pinned as a documented
  constant (`CANDIDATE_DEB`) referencing the HELD local artifact (custody
  `G:/NexusQualification/direct-server-native-v1/artifact-v3/` per
  direct-server-command-v1.md). `candidate_provenance()` declares the held
  status, the prior package-phase replay failure, and the explicit non-claims
  (not supported, not published, not authorized). The candidate SHA256 is not
  embedded in the module (kept in the command-v1 receipt of record) so the
  module source stays free of key-shaped literals.
- Thin subprocess seam: every host interaction is one of five fixed PLANNED
  PLAN commands passed to an injected `runner` callable; tests replace it with
  a recording fake; unexpected commands are test errors. The module never
  constructs a real subprocess; no apt/dpkg/systemd/host/network/Docker access
  is attempted or qualified. PLAN contains four read-only status probes (apt
  version, systemd running-state, unit active-state, loopback /health) plus
  one documented install-command tuple (`sudo apt install -y
  ./nexus-server_<ver>_all.deb`, the command-v1 shape this slice exists to
  compose). The install tuple is passed only to the injected runner and is
  never executed by this module: no real subprocess is ever constructed,
  `apt_executed` stays False in every result including failures, and the
  candidate deb is a HELD artifact — a successful probe returncode claims only
  that the probe returned 0, never that installation is supported, qualified or
  authorized. The planned vocabulary contains no
  enable/start/restart/disable/remove/purge verb, so no probe unit is ever
  claimed enabled or installed.
- Authority flags hardcoded False in every result (including all failures):
  `apt_executed`, `systemd_invoked`, `deployment_authorized`,
  `native_host_qualified`, `no_login_enabled`, `routing_started`,
  `credentials_created`, `credentials_displayed` (same shape as
  `management_deployment_native_transaction.py`).
- No credential/key literal anywhere: no `NEXUS_CREDENTIAL_KEY=` assignment, no
  `nexus_config.json` reference, no key-shaped literals (pinned by an oracle
  scan test mirroring the LOCAL-DOCKER oracle).
- Legacy expert paths (nexus/ root mirror, docker/run-runtime.sh,
  scripts/start_docker.sh) are never invoked; the preflight guard blocks any
  fixture claim that they were referenced
  (`legacy_path_guard_violation`), and no PLAN command names them.
- The no-login profile is never enabled or simulated (ND-01 target, not a
  switch); routing is never started; no password is created; the handoff prints
  the loopback URL only and points at the existing protected first-access
  behavior (`src/nexus/management/bootstrap.py`), never displaying or resetting
  any credential.
- Fail-closed phase ordering: `run_phase` refuses any phase whose predecessors
  have not completed OK (`phase_order_violation`); `run_bootstrap` stops at the
  first non-OK phase with a typed result, `failed_phase`, and no partial
  success claim. Non-loopback bind intent and non-loopback listener are
  CONFLICT, never success; missing observations are UNKNOWN, never success.

## Oracle discipline

1. **RED first (honest):** `tests/test_direct_server_bootstrap.py` written and
   run BEFORE the module existed. Command:
   `$env:PYTHONPATH="H:\nexus-wcc-v01"; C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts/safe_pytest.py -q -o addopts= tests/test_direct_server_bootstrap.py`
   → `ModuleNotFoundError: No module named 'scripts.direct_server_bootstrap'`,
   **exit 2**, guard lines present (`red-oracle-import-failure.txt`).
2. **GREEN:** module implemented against the frozen oracle → **31 passed,
   exit 0** (`green-oracle.txt`), guard blocked events `[]`.
3. Negative controls included and passing: (a) container target_form → BLOCKED
   `container_target_not_native` (consumed ND-06 seam), unconfirmed native
   target / absent systemd → BLOCKED, zero runner calls; (b) non-loopback bind
   intent → CONFLICT `bind_intent_not_loopback`; legacy-path reference →
   BLOCKED `legacy_path_guard_violation`; unit collisions → CONFLICT; missing
   observations → UNKNOWN; (c) phase-order violation (install_probe before
   preflight pass; handoff before service_probe) → BLOCKED
   `phase_order_violation`, zero runner calls; unexpected runner command → test
   error (FakeRunner raises); flags False in every outcome including failures;
   credential-literal scan of the module source passes; planned probes never
   carry authority verbs (oracle-pinned PLAN).
4. **Disclosed corrections (no oracle weakening):** after the RED run and
   before the first test execution, two entries inside the
   `test_authority_flags_are_always_false_in_every_result` list were corrected:
   one entry used a result-less `FakeRunner` with valid observations, which
   would have raised the harness's own unexpected-command AssertionError
   instead of exercising a fail-closed result; it was replaced with an
   all-ok runner plus `systemd_manager_present=False` (a BLOCKED-at-gate
   outcome). No negative control was removed or weakened; the test count (31)
   and every frozen expectation are unchanged. The RED evidence was captured
   with the pre-edit oracle file (the import failure occurs at module import,
   before any of these entries run).
5. During GREEN iteration no oracle change was needed; all 31 tests pass as
   frozen.
6. Post-review correction (2026-12-19): coordinator direct review found the
   'read-only status probes' receipt characterization inaccurate for PLAN[2]
   (the documented apt-install tuple); receipt and _install_probe docstring
   corrected to state the install tuple is planned-but-never-executed by this
   module. No oracle expectation, test count or negative control changed.

## Replay commands and results (exact)

All via `$env:PYTHONPATH="H:\nexus-wcc-v01"; C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts/safe_pytest.py -q -o addopts= <path>`:

| File | Result | Exit | Guard lines |
|---|---|---|---|
| `tests/test_direct_server_bootstrap.py` | **31 passed** | 0 | present |
| `tests/test_local_docker_bootstrap.py` (sibling template, consumed neighbor) | **27 passed** (unchanged) | 0 | present |
| `tests/test_management_deployment_native_transaction.py` | **44 passed** (unchanged) | 0 | present |
| `tests/test_deployment_bootstrap_native_producer.py` | **49 passed** (unchanged) | 0 | present |
| `tests/test_management_deployment_lifecycle.py` | **50 passed** (unchanged) | 0 | present |

Every evidence file contains both guard lines:
`Packaged imports: <repo>/src/nexus; offline guard active` and
`Offline guard blocked events: []` (verified programmatically across all four
evidence files).

## Declaration outcome

**PASS_SCOPED** with explicit limits: the DIRECT-SERVER composition seam is
fixture-verified at source level only. It composes the declared phases,
consumes frozen declarations (lifecycle contract, ND-06 native transaction
gate, native producer handoff projection) and pins the held candidate filename
as data. It does not qualify any host, artifact, installation or live behavior.
No claim of one-command native installation on a real Debian host is made.

## HOLD list (restated, unchanged)

- ND-06 live gates — all **NOT_RUN / PENDING AUTHORIZATION**: real APT/systemd
  installation on an authorized Debian 12 amd64 systemd target, direct-SSH
  invocation route, remote browser access, client routing, reboot preservation.
- The candidate deb `nexus-server_0.1.0+candidate.0a57c6885660_all.deb` is a
  **HELD artifact**: its isolated-container replay previously failed at the
  package phase (earliest cause UNKNOWN within package prerequisites;
  installed/95-file/listener/health/401 checks NOT_REACHED); it is **not a
  supported artifact**; per the bounded-correction rule no further harness
  expansion or retry is permitted in that family.
- No release, publication, download URL or repository advertisement — none is
  authorized or implied by this slice.
- Obligations-map §2 gap (c) install→first-access handoff projection — **OPEN**;
  never closable by this seam.
- No-login profile enablement (ND-01 target) — **PENDING AUTHORIZATION**; not
  enabled or simulated by this slice.
- Legacy bash expert paths remain expert-only and unexecuted; this slice never
  executes bash, apt, dpkg or systemd.
- Routing scope, credential persistence and live behavior — untouched.
- G06 / G08 / G09 / G14 gates — **PENDING AUTHORIZATION**.

## Review disclosure

Single-agent lane (BUILD worker, subagent). **No independent-agent review was
performed for this slice.** The orchestrator commits after independent review;
this lane did not commit, push, merge, stash, reset, checkout or clean.
