# ND-06 native target-side transaction fixture seam — receipt 2026-12-09

Receipt NEXUS-NATIVE-TXN-FIXTURE-20261209-01. Branch feature/web-control-centre-v01 at
HEAD 241396c7 (working tree, uncommitted; orchestrator commits after review). Scope:
one bounded development slice — the ND-06 fixture-only native target-side
transaction evaluation seam. Fixture evidence only; no host execution.

## Outcome

**Completed, fixture-only.** A pure module maps structured native
Debian/systemd fixture observations to per-phase OK/CONFLICT/UNKNOWN/BLOCKED
results under the frozen `nexus.deployment-lifecycle/1` contract, with all
seven authority flags False in every result and no observed-value echo.
Container-shaped observations are rejected (`container_target_not_native`);
no Docker substitution is offered. Phase semantics are delegated to the
frozen lifecycle evaluator, never duplicated. This receipt records fixture
evidence only and infers no acceptance.

## Boundary and owned paths

Owned (new, this slice): `scripts/management_deployment_native_transaction.py`,
`tests/test_management_deployment_native_transaction.py`, this receipt.
Immutable inputs (read-only, unmodified): `scripts/management_deployment_lifecycle.py`
(last touched 70b4083d, blob 035a567c3bdd7f58f1bb8966cceee68bbb24ea07);
`scripts/management_deployment_preflight.py`; `scripts/server-install-v1/**`
(clean in working tree; blobs as found: preinst 179a1b74, postinst d3948f40,
prerm 66555ea6, postrm 110f35d7, nexus-server-status 8e4ff2aa);
`scripts/package_linux_server.py`; all docs. Untouched: `src/nexus/`, `nexus/`
(L5 lane dirty elsewhere), UX register/plan (L6 lane dirty elsewhere),
`CURRENT-STATUS.md`. No git commit/stage/push performed by this slice.

## Native vocabulary alignment (referenced, not re-qualified)

Fixture keys align with already-read consumer assets: preinst live-manager
`UnitPath` query and per-unit/dash-prefix/global drop-in refusal,
non-Debian-12/13-amd64 and missing-`/run/systemd/system` refusal,
`/opt/nexus` and `/var/lib/nexus-management` state paths; prerm graceful
`systemctl stop` (SIGTERM); postrm purge state retention; postrm/postrm
readiness rules from nexus-server-status; fresh-install-only,
container-replay-does-not-qualify-host clause from direct-server-command-v1.

## Test replay (exact commands, interpreter Python 3.12.10 at
J:\GitHub\nexus\.venv\Scripts\python.exe; PowerShell `;` separators;
`$env:PYTHONIOENCODING='utf-8'` set first)

1. `J:\GitHub\nexus\.venv\Scripts\python.exe scripts/safe_pytest.py -q tests/test_management_deployment_native_transaction.py`
   — 44 passed, exit 0.
2. `J:\GitHub\nexus\.venv\Scripts\python.exe scripts/safe_pytest.py -q tests/test_management_deployment_lifecycle.py`
   — 50 passed (sibling smoke), exit 0. Combined collection 94 tests.
   Known harmless noise: pytest-asyncio deprecation/config warnings; offline
   guard reported `blocked events: []`. Known unrelated baseline failure
   `test_connection_executor.py::test_probe_egress_identity_binds_interface`
   not in either population; not fixed (out of scope).

## Oracle coverage

Happy path: fresh native observation → OK for all eight PHASES with prior-workload
preservation, contract id and fixture-only declaration in every result.
Counterexamples (each CONFLICT, flags False): existing-installation surprise
(fresh), state loss (existing/retry/restart), UnitPath collision across per-unit,
dash-prefix and drop-in dimensions, failure not recorded, failed install claiming
ready, non-idempotent retry, non-graceful shutdown signal (SIGKILL), reboot state
loss, reboot keeping sessions, prior workloads changed. Fail-closed: malformed
observations BLOCKED `invalid_observation`; unsupported profile/invocation/phase
BLOCKED; missing/invalid target form or manager flag BLOCKED
`native_target_unconfirmed`; absent systemd manager BLOCKED `systemd_manager_absent`;
missing phase fields UNKNOWN `insufficient_observation`. Contract integrity:
PHASES coverage via `evaluate_native_phases`; all seven FLAGS False in every
result; no observed-value echo asserted with canary strings. Lifecycle phase
semantics are not re-oracled (sibling file owns them).

## Approach validation (APPROACH-VALIDATION-20261204.md fields)

- Increment ID: ND-06-native-txn-fixture-20261209-01.
- Target: ND-03/ND-06 compatible native target-side transaction interface
  (DEVELOPMENT-UNITS.md; DEPLOYMENT-SPECIFICATION.md ND-06 row). Criticality:
  deployment product obligation; no gate closure by inference.
- Candidate/owner: pure mapping module + lean oracle, single agent (no
  independent-agent review claimed).
- Preflight: frozen lifecycle contract read in full before writing; sibling test
  style matched; no changed/unproven test family repeated.
- Execution: one retry inside the new family — first run 41/44, three failures
  with one fixture-layer earliest cause (base `failure_recorded` value made the
  `failed` phase CONFLICT); corrected fixture only, oracle and module unchanged;
  rerun 44/44. Negative controls preserved; no oracle weakened.
- Product/validation/custody delta: +2 new files, +44 fixture tests, +1 receipt;
  no runtime, default, credential, routing or live-behavior change.
- Active/wait elapsed: not instrumented (UNKNOWN). Token/provider cost:
  UNKNOWN. G12 HOLD for actual comparative cost data.
- Independent reviewer status: not engaged in this slice.
- Dependency unlocked: native transaction fixture seam available for later
  adapter qualification work; does not unlock host gates.
- Next decision/reopen trigger: orchestrator review and commit; real native
  host qualification remains a separately authorized obligation.

## Residual gates (unchanged, non-compensatory)

- Actual native-server qualification (real APT/systemd install, remote browser
  access, client routing, reboot) — **PENDING AUTHORIZATION**.
- G06/G08/G09/G13/G14 unqualified on real hosts; no method certification or
  human acceptance by inference.
- No Docker substitution performed or offered; container replay does not
  qualify a native host target.
- No deployment, release publication, live-VPN operation, live host access,
  apt/systemd/docker execution or network calls in this slice.

## Fixture vs host evidence

All evidence above is fixture evidence: caller-supplied structured observations
evaluated in-process. No host atom, package phase, dpkg/script execution,
service start or readiness observation was captured. Prior native packaging
evidence remains at its recorded HOLD (direct-server-command-v1); it is
referenced, not extended or re-qualified here.