# ND-08 login-free status projection fixture seam — receipt 2026-12-09

Receipt NEXUS-ND08-STATUS-PROJECTION-FIXTURE-20261209-01. Branch
feature/web-control-centre-v01; slice worked from checkpoint HEAD 5f4e725a,
current HEAD f782b106 at receipt completion (intervening commit is docs-only:
CURRENT-STATUS.md +21 lines, verified via `git diff --stat`; slice files
unaffected). Slice output uncommitted; orchestrator commits after independent
review. Scope: one bounded development
slice — the ND-08 fixture-only, pure-python sanitized status projection seam,
including the specification-mandated delivery-design comparison. Fixture
evidence only; no live status page, no browser journey, no exposure claim.

## Outcome

**Completed, fixture-only.** A pure module projects caller-supplied structured
status observations into the bounded public status contract under
DEPLOYMENT-SPECIFICATION.md §0.6: one of five overall states
(operational/degraded/outage/maintenance/unknown), coarse components
(management, routing_ingress, routing_egress, conditional dns), per-component
last-observation evidence (observed/unavailable/stale), and all seven
authority flags False in every result. Sanitization is by construction: only
fixed vocabulary and bounded structure are emitted, so hostile observation
fields (endpoint IPs, internal hostnames, VPN profile names, user identifiers,
client IPs, credentials, traffic details, raw logs, stack traces, sensitive
config) are never echoed. Unavailable/stale probes never project green;
a management HTTP 200 or container uptime is never modelled as health
anywhere in the seam. The ND-08 comparison directive (§0.8 line 118) is
satisfied fixture-only across seven identical seeded faults. No acceptance is
inferred by this receipt.

## Boundary and owned paths

Owned (new, this slice): `scripts/management_status_projection.py`,
`tests/test_management_status_projection.py`, this receipt. Untouched
(read-only inputs): DEPLOYMENT-SPECIFICATION.md §0.6/§0.8,
DEVELOPMENT-UNITS.md, APPROACH-VALIDATION-20261204.md, deployment-profiles-v1.md,
`scripts/management_deployment_native_transaction.py` and its test (precedent
idiom), `scripts/safe_pytest.py`, `scripts/server-install-v1/**` (including
nexus-server-status). Known dirty tracked files at final verification (other
lanes, preserved as found, not touched): UX-ACCEPTANCE-REGISTER-v1.json,
UX-IMPLEMENTATION-PLAN-v1.md (became dirty during the slice window; not a
slice edit), nexus/management/configuration.py, nexus/runtime.py,
src/nexus/management/configuration.py, src/nexus/runtime.py.
Untracked `tests/test_applied_revision_boundary.py` assessed as another lane's
in-flight work; left untouched. No git commit/stage/push, no worktree/checkout/
stash by this slice. No live VPN, deployment, privileged operation or network
call (offline guard active throughout).

## Specification alignment (referenced, not re-qualified)

§0.6 (lines 79–97): login-free read-only status URL; five overall states;
coarse components with conditional DNS; last observation/freshness; brief
sanitized incident state; distinguish unconfigured/dry-run/not-measured/stale
from actual failures; never healthy from container uptime or HTTP 200 alone.
§0.8 ND-08 row (line 115) and comparison directive (line 118): compare
same-process status endpoint vs separate minimal responder under identical
seeded faults and exposure constraints; independent monitor considered only
if required. deployment-profiles-v1.md: ND-01 CONTRACT_ONLY; no local no-login
support invented. §0.6 measured detection/recovery time and seeded-fault
qualification remain unmeasured obligations (see Residual gates).

## ND-08 design comparison (fixture evidence, seven identical seeded faults)

| Seeded fault | same-process endpoint | separate minimal responder | Decision changed by experiment? |
|---|---|---|---|
| healthy | operational / answerable | operational / answerable | No |
| one component degraded | degraded / answerable | degraded / answerable | No |
| egress outage | outage / answerable | outage / answerable | No |
| DNS failure | outage / answerable | outage / answerable | No |
| management down | **unknown / NOT answerable** | **outage / answerable** | **Yes** — same-process cannot explain its own total failure; separate responder survives management failure |
| stale observation | unknown / answerable | unknown / answerable | No |
| total outage | **unknown / NOT answerable** | **outage / answerable** | **Yes** — same-process has no delivery path when management is down; separate responder reports outage but cannot survive host/network outage either |

Independent monitor: considered-but-deferred — it is the only design that
survives host/network outage, but deployment requires separate authorization;
recorded as deferred, not projected. Earliest cause of the design
divergence: delivery-path dependency on the management process itself (the
same-process endpoint is the component that fails in two of seven fixtures).
This is fixture-level evidence about delivery topology only; no exposure
scope, port forwarding or internet publication is qualified or implied.

## Test replay (exact commands, interpreter Python 3.12.10 at
J:\GitHub\nexus\.venv\Scripts\python.exe; PowerShell `;` separators;
`$env:PYTHONIOENCODING='utf-8'` set first; run from repo root)

1. `J:\GitHub\nexus\.venv\Scripts\python.exe scripts/safe_pytest.py -q tests/test_management_status_projection.py`
   — first run 28/31 (three failures), exit 1; corrected rerun **31 passed,
   exit 0** (see Approach validation for earliest cause).
2. `J:\GitHub\nexus\.venv\Scripts\python.exe scripts/safe_pytest.py -q tests/test_management_deployment_native_transaction.py`
   — **44 passed, exit 0** (sibling replay population). Combined: 75 tests.
3. Fixture sanity check (in-process, no I/O): one-off `python -c` evaluation of
   `compare_delivery_designs()` produced the exact table above.
   Known harmless noise: pytest-asyncio deprecation/config warnings; offline
   guard reported `blocked events: []`. Known unrelated baseline failure
   `test_connection_executor.py::test_probe_egress_identity_binds_interface`
   not in either population; not run, not fixed (out of scope).

## Oracle coverage (frozen before replay; 7 areas in test module docstring)

1. **Five-state deterministic aggregation** — fixed precedence: observed
   outage > observed degraded > any unavailable/stale probe > observed
   maintenance > all observed operational; overall always in the five-state
   vocabulary; no inferred healthy result.
2. **Component set incl. conditional DNS** — three core components always
   present; dns only when `dns_configured` is True; unconfigured DNS projects
   `unconfigured`, never healthy; missing component or non-boolean
   `dns_configured` fails closed (`missing_component` / `invalid_observation`).
3. **Per-component last-observation freshness** — stale/unavailable evidence
   projects `unknown`; never green; HTTP 200/container uptime not modelled as
   health.
4. **Sanitization against hostile seeded observations** — 12 hostile canaries
   (endpoint IP, client IP, VPN profile name, internal hostname, user id,
   credentials, token, raw log line, stack trace, secret config, traffic
   detail) asserted absent from the serialized projection on every layer.
5. **Read-only/idempotent/no state writes** — same input+design yields
   identical output; input not mutated (deep-equality snapshot); module
   performs no I/O by construction; unknown design refused
   (`unknown_design`).
6. **Design comparison across the seven seeded faults** — exactly seven
   fixtures compared through both designs; same-process unanswerable under
   management-down and total outage; separate responder survives management
   failure; independent monitor deferred with `deferred: true`, overall
   `unknown`, flag `independent_monitor_deployed` False.
7. **Sanitized incident summary only** — result keys bounded to the fixed
   contract vocabulary; no free-text, raw-log or identifier payload; canary
   absence over the serialized result. Fail-closed reason codes:
   `invalid_input`, `missing_component`, `invalid_observation`,
   `unknown_design`. Lifecycle/probe semantics owned by other units are not
   re-oracled here.

## Approach validation (APPROACH-VALIDATION-20261204.md fields)

- Increment ID: ND-08-status-projection-20261209-01.
- Target: ND-08 login-free sanitized status projection (DEVELOPMENT-UNITS.md;
  DEPLOYMENT-SPECIFICATION.md §0.6 + ND-08 row). Criticality: deployment
  product obligation; no gate closure by inference.
- Candidate/owner: pure projection module + frozen oracle, single agent (no
  independent-agent review claimed).
- Preflight: precedent seam idiom (`management_deployment_native_transaction.py`
  + test) and its receipt structure read in full before writing; spec lines
  re-read at frozen HEAD; no changed/unproven test family repeated.
- Execution: one retry inside the new family — first run 28/31, three
  failures with one earliest cause at the implementation layer (exception
  constructors were passed `REFUSALS` message values instead of reason keys,
  collapsing every refusal reason to `invalid_observation`); corrected the
  seam module only; oracle, expected reason codes and all negative controls
  unchanged; rerun 31/31. Pre-replay desk-review correction: one fixture was
  authored without actually seeding the fault its test name described
  (`test_observed_outage_beats_unknown_evidence`); fixture corrected to seed a
  real outage plus an unavailable probe before the first run — expectation
  (`outage`) unchanged, oracle not weakened.
- Product/validation/custody delta: +2 new files, +31 fixture tests, +1
  receipt; no runtime, default, credential, routing, mirror or live-behavior
  change; no existing doc/test modified.
- Active/wait elapsed: not instrumented (UNKNOWN). Token/provider cost:
  UNKNOWN. G12 HOLD for actual comparative cost data.
- Independent reviewer status: not engaged in this slice.
- Dependency unlocked: status projection seam available for later adapter and
  installed-app qualification work; does not unlock any host or exposure gate.
- Next decision/reopen trigger: orchestrator independent review and commit;
  real status-page qualification (browser, logged-out access, seeded faults on
  a real host) remains a separately authorized obligation.

## Residual gates (unchanged, non-compensatory)

- Live status page qualification — logged-out browser access to a real
  `/status`-class URL, actual seeded faults on a real host, configured
  reachability and exposure audience: **PENDING AUTHORIZATION / NOT_RUN**.
- Measured detection/recovery time: **NOT_RUN** — no SLO invented; §0.6
  measurement obligation open.
- G06/G07/G08/G09/G13/G14 unqualified on any host; no method certification or
  human acceptance by inference.
- No port forwarding, external publication, deployment, release publication,
  live-VPN operation or privileged operation in this slice.
- Independent-agent review: not performed; required before merge.

## Fixture vs host evidence

All evidence above is fixture evidence: caller-supplied structured observations
evaluated in-process through a pure module. No HTTP endpoint, browser render,
host probe, port exposure, detection-time measurement or seeded-fault replay
on any real system was captured. Prior deployment evidence (native-transaction
fixture slice, deployment-profiles ND-01 CONTRACT_ONLY) is referenced, not
extended or re-qualified here.