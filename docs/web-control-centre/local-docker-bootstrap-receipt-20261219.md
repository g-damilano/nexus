# LOCAL-DOCKER ordinary-install bootstrap entry receipt (2026-12-19)

Bounded slice: fixture-verified LOCAL-DOCKER ordinary-install bootstrap entry —
a single operator-facing script composing the already-landed compose artifacts
into an ordered preflight → build/pull → compose up → health/readiness →
first-access handoff sequence. Closes the repo-local install-stage composition
gap named by the 2026-12-06 author delta (DEPLOYMENT-SPECIFICATION.md §0:
LOCAL-DOCKER route = "one simple local installation script"; obligations-map
2026-12-09 §3 item (b) "ordinary_install_procedure_composition"). **Source +
fixture evidence only. All execution qualification stays HOLD.**

## HEAD

- Start: `b6b3e83c50fcd3212595f1e8da30d112b89e6b71` (feature/web-control-centre-v01, as required).
- End: `b6b3e83c50fcd3212595f1e8da30d112b89e6b71` (no commit/push/stash/reset/checkout/clean
  performed by this lane; the orchestrator commits).
- Stash verified untouched: `stash@{0}: WIP on feature/web-control-centre-v01: b2f44a8e`
  (password-first Docker candidate launcher). Left as-is.

## Deliverables (git hash-object)

- `scripts/local_docker_bootstrap.py` — `95e6b29c7312316c0f1b0b567cbcbe1c883782a8`
- `tests/test_local_docker_bootstrap.py` — `d966b1a6c0c05ea31bcb3c53e7c6e94aea0f25a5`
- `docs/web-control-centre/local-docker-bootstrap-receipt-20261219.md` — this receipt
- Evidence: `docs/web-control-centre/evidence/local-docker-bootstrap-20261219/`
  (`red-oracle-import-failure.txt`, `green-oracle.txt`, `replay-lifecycle.txt`,
  `replay-release-context-audit.txt`, `replay-bootstrap-journey.txt`,
  `replay-legacy-path-separation.txt`) — sanitized; no secrets.

Placement: `scripts/` + `tests/` only. **No `src/nexus` or `nexus/` file was
touched** — no mirror obligation. `docker/compose.management.yaml`,
`docker/management.Dockerfile`, `docker/entrypoint.sh`, `docker/run-runtime.sh`,
`scripts/start_docker.sh`, fence files (`qualification_fence.py`, `server.py`)
and both frozen consumed modules are byte-unchanged (git status clean for them).

## Design summary (consume, never duplicate)

- Contract identity `nexus.local-docker-bootstrap/1`; delegates profile/
  invocation resolution and the OK/CONFLICT/UNKNOWN/BLOCKED taxonomy to the
  frozen `nexus.deployment-lifecycle/1` contract
  (`scripts/management_deployment_lifecycle.lifecycle_contract`, pair
  LOCAL-DOCKER/local → adapter `local_docker`). Neither frozen module was
  edited.
- Compose publish declaration parsed via the canonical frozen parser
  `scripts/management_legacy_path_separation.parse_compose_service` — no
  re-implementation. The landed compose file declares the host port as
  `${NEXUS_MANAGEMENT_PORT:-8765}` → container 8766; the module binds that
  declaration (loopback-only enforcement, host-port default resolution) and
  never edits or re-declares it.
- Thin subprocess seam: every docker interaction is one of five fixed PLAN
  commands passed to an injected `runner` callable; tests replace it with a
  recording fake. The module never constructs a real subprocess runner;
  no docker engine, daemon, host, network or socket is contacted.
- Authority flags hardcoded False in every result: `docker_executed`,
  `deployment_authorized`, `image_gate_qualified`,
  `live_operation_authorized`, `no_login_enabled`, `routing_started`,
  `credentials_created`, `credentials_displayed` (same shape as
  `management_deployment_native_transaction.py` /
  `management_legacy_path_separation.py`).
- No credential/key literal anywhere: the fixed key material in historical
  expert files is never read, sourced, echoed or packaged; the module source
  contains no `NEXUS_CREDENTIAL_KEY=` assignment, no `nexus_config.json`
  reference, and no key-shaped literals (pinned by an oracle scan test).
- The no-login profile is never enabled or simulated (ND-01 target, not a
  switch); routing is never started; no password is created; the handoff
  prints the loopback URL only and points at the existing protected
  first-access behavior (`src/nexus/management/bootstrap.py`), never
  displaying or resetting any credential.
- Fail-closed phase ordering: `run_phase` refuses any phase whose predecessors
  have not completed OK (`phase_order_violation`); `run_bootstrap` stops at
  the first non-OK phase with a typed result, `failed_phase`, and no partial
  success claim.

## Port note (disclosed interpretation)

The task packet text said "127.0.0.1:8766:8766"; the landed compose file
(which must not be touched) declares `127.0.0.1:${NEXUS_MANAGEMENT_PORT:-8765}:8766`.
Per the governing clause "exactly as the landed compose file declares", the
module binds the landed declaration: container port 8766 pinned and enforced;
host port resolved from the declaration (default 8765); handoff URL
`http://127.0.0.1:8765/`. The port-availability preflight checks the declared
host port via the caller-supplied observation.

## Oracle discipline

1. **RED first (honest):** `tests/test_local_docker_bootstrap.py` written and
   frozen BEFORE the module existed. Run:
   `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts/safe_pytest.py -q -o addopts= tests/test_local_docker_bootstrap.py`
   → `ModuleNotFoundError: No module named 'scripts.local_docker_bootstrap'`,
   **exit 2**, guard lines present (`red-oracle-import-failure.txt`).
2. **GREEN:** module implemented against the frozen oracle → **27 passed,
   exit 0** (`green-oracle.txt`).
3. Negative controls included and passing: (a) missing Docker engine →
   BLOCKED `docker_engine_absent`, no later commands; (b) compose file absent →
   BLOCKED `compose_file_absent` with zero runner calls; non-loopback publish →
   CONFLICT; (c) phase-order violation (`compose_up` before preflight pass;
   `handoff` before health) → BLOCKED `phase_order_violation`, zero runner
   calls; (d) credential-literal scan of the module source passes.
4. **Disclosed corrections (no oracle weakening):**
   - Before freeze completion, one dead assertion (`... or True`) was removed
     from the source-scan test, and the sanitization test was fixed to allow
     the pinned always-False flag NAMES (`credentials_created`,
     `credentials_displayed`) while still forbidding any secret-like material.
     Both edits were made before the module was implemented and did not weaken
     any negative control.
   - During GREEN iteration the first module run failed 11 tests due to
     **implementation** bugs only (compose `${VAR:-default}` regex missed the
     `:-`; phase-runner signature arity). Fixes were made in the module, never
     in the oracle; the frozen expectations were not altered.
   - The oracle was never weakened after freeze; all 27 tests pass as frozen.

## Replay commands and results (exact)

All via `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P scripts/safe_pytest.py -q -o addopts= <path>`:

| File | Result | Exit | Guard lines |
|---|---|---|---|
| `tests/test_local_docker_bootstrap.py` | **27 passed** | 0 | present |
| `tests/test_management_deployment_lifecycle.py` | **50 passed** (unchanged) | 0 | present |
| `tests/test_management_release_context_audit.py` | **19 passed** (unchanged) | 0 | present |
| `tests/test_management_bootstrap_journey.py` | **41 passed** (unchanged) | 0 | present |
| `tests/test_deployment_bootstrap_legacy_path_separation.py` | **23 passed** (unchanged) | 0 | present |

Every evidence file contains both guard lines:
`Packaged imports: <repo>/src/nexus; offline guard active` and
`Offline guard blocked events: []` (verified programmatically across all six
evidence files).

## Declaration outcome

**PASS_SCOPED** with explicit limits: the bootstrap entry is fixture-verified
at source level only. It composes declared phases and consumes frozen
declarations; it does not qualify any image, host, deployment or live
behavior. No claim of ordinary-install completion on a real Docker-capable
host is made.

## HOLD list (restated, unchanged)

- Image-level docker build/run qualification — **PENDING AUTHORIZATION**.
- Live deployment (any Docker-capable host) — **PENDING AUTHORIZATION**.
- No-login profile enablement (ND-01 target) — **PENDING AUTHORIZATION**; not
  enabled or simulated by this slice.
- G06 / G08 / G09 / G14 gates — **PENDING AUTHORIZATION**.
- Legacy bash expert paths remain expert-only and unexecuted (L20 residual
  HOLD); this slice never executes bash.
- Routing scope, credential persistence and live behavior — untouched.

## Review disclosure

Single-agent lane (BUILD worker). **No independent-agent review was performed
for this slice.** The orchestrator commits; this lane did not commit, push,
stash, reset, checkout or clean.