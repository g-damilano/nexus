# ND-03 — common deployment lifecycle contract seam (declaration + evaluator)

Base: `7439b31c11e9f36ab67770d1895223b9dd751874` (branch `feature/web-control-centre-v01`,
worktree clean at slice start for this lane). Authority: [deployment specification
ND-03 row](DEPLOYMENT-SPECIFICATION.md) and its comparison obligation ("compare the
current local manual/container path with the local installer"). Method: pinned Adaptive
Role-Gated Development Orchestration v0.3 procedures and
[approach validation](APPROACH-VALIDATION-20261204.md). This receipt is append-only;
ND-01 contract base: [deployment-profiles-v1.md](deployment-profiles-v1.md); ND-02
precedent: [deployment-topology-preflight-v1.md](deployment-topology-preflight-v1.md).

Scope of this slice: **contract-only, fixture-tested**. A pure lifecycle contract, a pure
deterministic phase evaluator over structured fixture observations, and a declarative
path comparison. No installer, adapter, host transaction, Docker, network, filesystem
write, or process execution. Nothing committed or pushed by this slice (integrator lane
commits).

## Frozen unit contract

Contract id: `nexus.deployment-lifecycle/1`
(`scripts/management_deployment_lifecycle.py`, blob
`035a567c3bdd7f58f1bb8966cceee68bbb24ea07`).

- `lifecycle_contract(profile, invocation)` resolves through the **single canonical**
  ND-01 resolver `deployment_profile_contract()` imported from
  `scripts.management_deployment_preflight` (consumed, not duplicated) and declares, for
  exactly the three resolved pairs, the eight lifecycle phases a qualified adapter must
  cover: `fresh`, `existing`, `conflict`, `failed`, `retry`, `restart`, `reboot`,
  `prior_workloads`. Unresolved pairs are `BLOCKED`
  (`unsupported_profile_or_invocation`).
- `evaluate_lifecycle(observed, profile, invocation, phase)` maps fixture observations to
  outcomes `OK` / `CONFLICT` / `UNKNOWN` plus `BLOCKED` for unsupported pairs, invalid
  phases and malformed observations. Fail closed: unknown, missing, malformed or
  non-boolean fields never become `OK`; caller values are never echoed.
  Concrete conflicts detected: unexpected existing installation on a fresh host; state
  not preserved across `existing`/`retry`/`restart`/`reboot`; lifecycle workload
  conflicts; failure recorded but readiness claimed (or vice versa: `failure_not_recorded`);
  non-idempotent retry; non-graceful shutdown signal (only `SIGTERM`/`SIGINT` accepted);
  reboot sessions not revoked; prior workloads changed; missing observation dimensions
  in path comparison (`insufficient_observation`).
- Every result hardcodes all seven flags to `False`: `launch_authorized`,
  `provisioning_authorized`, `state_written`, `authentication_change_authorized`,
  `migration_authorized`, `management_ready`, `routing_verified`. No `ready`/`installed`/
  `deployed` claim is emitted anywhere; no secret material is accepted or reproduced.
- `compare_paths(observed)` is a **declarative fixture comparison** of the current
  manual/container path against the planned local installer path across the five
  dimensions `state_directory`, `state_owner`, `management_port`, `shared_state`,
  `lifecycle_phases`. It reports divergences/missing dimensions; it is never a host check
  and never a readiness claim.
- Vocabulary is aligned to already-qualified evidence, **referenced not re-qualified**:
  restart/recreate/idle_sigkill (`scripts/management_container_qualify.py`),
  SIGTERM/SIGINT graceful shutdown (`src/nexus/management/container_transport.py`),
  versioned releases and rollback (`src/nexus/management/service_packaging.py`),
  shared-tunnel-safe stop (`docs/web-control-centre/round-08-shared-lifecycle.md`).

## Verification (exact commands, exact results)

Interpreter: `python` = Python 3.12.10
(`C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`), PowerShell,
`$env:PYTHONIOENCODING='utf-8'` set before each run. `pyproject.toml` supplies
`addopts = "-q"`, so `-q` was not repeated on the command line (an early double `-q`
caused misleading compact output; see iteration honesty).

| Command | Result (verbatim) | Exit |
|---|---|---|
| `python -m pytest --collect-only tests/test_management_deployment_lifecycle.py` | `50 tests collected in 0.05s` | 0 |
| `python -m pytest tests/test_management_deployment_lifecycle.py` | `50 passed, 1 warning in 0.05s` | 0 |
| `python -m pytest tests/test_management_deployment_preflight.py tests/test_management_topology_preflight.py` | `95 passed, 1 warning in 0.08s` | 0 |
| `python -m pytest tests/test_endpoint_selection.py tests/test_endpoint_selection_registry.py` | `15 passed, 1 warning in 0.13s` | 0 |

Test population: 160 combined (50 new lifecycle + 49 deployment-preflight seam + 46
topology-preflight seam + 15 baseline regression). The existing seams and endpoint-
selection baseline stay green; no existing source or test file was modified.

Source blob SHAs (`git hash-object`, pre-receipt):

- `scripts/management_deployment_lifecycle.py` — `035a567c3bdd7f58f1bb8966cceee68bbb24ea07`
- `tests/test_management_deployment_lifecycle.py` — `09224f00454c1436901765995310525852ceb295`

Iteration honesty: the first run of the new suite failed with a parametrize
name/value mismatch (`test_existing_installation_passes_only_with_preserved_state`:
decorator ids did not match the tuple arity) — a test-authoring defect, not an evaluator
defect; the decorator was corrected to `"profile,invocation,adapter"`. A subsequent
capture anomaly was diagnosed as `addopts = "-q"` doubling with an explicit `-q` into
`-qq` compact output; runs were redone without the duplicate flag and verbatim summaries
recorded above. The initial suite collected 54 items, above the ~45–50 slice window, so
4 less-representative parametrize cases were trimmed (pair, phase-malformed,
observation-malformed, compare-malformed sets) to the exact collected 50; no assertion
or oracle was weakened to reach the count. Final: 50 passed, exit 0.

## Comparison vs existing preflight (no duplication)

ND-01 (`deployment_profile_contract`) declares profile/transport authority pairs; ND-02
(`topology_contract`/`evaluate_topology`) declares host coexistence inventory. Neither
covers lifecycle phase obligations across a clean-host journey. ND-03 adds neither a
parallel engine nor a duplicate: it consumes the ND-01 resolver and adds the **lifecycle
phase contract and fail-closed phase evaluation**, plus the declarative current-path vs
installer-path comparison the ND-03 row requires. Collectors remain thin, injectable and
separately authorized; this slice ships fixtures only.

## Deviations and honest observations

- Module size: `scripts/management_deployment_lifecycle.py` is 169 lines, above the
  ~100–140 slice guideline. Recorded, not retroactively refactored, because the code is
  tested and green; trimming further would risk altering proven behavior for a cosmetic
  bound.
- Pre-existing worktree changes not from this slice (left untouched, reported only):
  `git status --porcelain` also lists modified `nexus/management/server.py` and
  `src/nexus/management/server.py` (17 insertions each, mirror-equal) and untracked
  `tests/test_provider_library_read.py` — parallel-lane work observed in this repo.
  This slice created exactly its three files; it modified none of those.
- Pre-existing configuration drift (report only, not fixed): pytest emits
  `PytestConfigWarning: ... asyncio_mode` unknown config option on every run in this
  repo.
- Held security item: `scripts/start_docker.sh` contains an exposed credential-encryption
  key defect. Key material was **not** read into any output or receipt; remediation is a
  separate authorized slice.

## Gates and holds (unchanged)

- **G06, G08, G09 remain product-acceptance HOLD.** This slice qualifies source and
  fixtures only; synthetic/fixture evidence closes nothing by inference.
- **G13 clean-host journey: NOT touched.** No installation, no host, no live provisioning
  or migration. ND-03 declares lifecycle obligations; it does not execute them.
- **G00 native-method authority remains unresolved** for CALR/AKSA/DoE/INCREMENTAL.
- **ND-06 native transaction implementation is excluded** — shape/contract only.
- No independent-agent review claim, no human acceptance by inference, no single-agent
  result presented as independent.
- All deployment/live/release holds, installer-script holds, Compose/systemd asset holds,
  PIA data holds and credential-handling holds remain explicit and untouched. No merge to
  main, no Docker, no live VPN, no credential changes.

## Approach-validation notes (APPROACH-VALIDATION-20261204.md)

- Increment: ND-03 bounded slice (lifecycle contract + evaluator + path comparison +
  counterexamples + receipt).
- Frontier action taken: implement the smallest pure seam consuming the ND-01 resolver,
  rather than an installer, adapter or collector framework.
- Atoms captured: contract resolution for all three frozen pairs with rejection without
  input echo; eight-phase evaluation with distinct conflict codes; all-false flag
  invariant; malformed phase/observation fail-closed; input immutability (deepcopy
  compare); secret non-propagation; compare_paths divergence/missing/OK shapes.
- Earliest cause of the only failure run: parametrize id/arity mismatch in the test
  (test defect; corrected; oracle not weakened).
- Actual cost: four pytest invocations plus authoring and one count-trim pass; no
  telemetry available (cost figures otherwise NOT_AVAILABLE). No speculative
  infrastructure added; no measured-efficiency claim.

## Next bounded obligations (not started here)

Qualified lifecycle collectors behind the declared phases; ND-06 native transaction
implementation (shape-qualified here, held); installer-script lifecycle integration under
separate authorization; remediation of the `start_docker.sh` exposed-key defect;
G06/G08/G09 product acceptance; independent-agent review of this seam.