# ND-05 routing-scope interoperability fixture seam — receipt 2026-12-09

Receipt NEXUS-ND05-ROUTING-SCOPE-FIXTURE-20261209-01. Branch
feature/web-control-centre-v01; slice worked from checkpoint HEAD b49e9354,
completion HEAD 847be676 at final replay (four intervening docs-only commits
from other lanes: f5eca930 records the L5 applied-revision boundary landing and
L9 launch in CURRENT-STATUS.md; 2b2b0cd5 refreshes the UX acceptance register,
UX implementation plan and adds the ux-register-reconciliation document;
08c7c995 records the L6 register reconciliation landing; 847be676 appends a
CURRENT-STATUS erratum — verified via `git diff --stat 2b2b0cd5..847be676`,
CURRENT-STATUS.md only; all slice files unaffected). Slice
output uncommitted; orchestrator commits after independent review. Scope: one
bounded development slice — the ND-05 fixture-only, pure-python
routing-scope/interoperability projection seam, including the
specification-mandated four-design adapter comparison. Fixture evidence only;
no live traffic, no real DNS/firewall inspection, no host probe.

## Outcome

**Completed, fixture-only.** A pure module projects caller-supplied structured
routing observations into the bounded routing-scope/interoperability posture
under DEPLOYMENT-SPECIFICATION.md §0.8: one of four outcomes
(BLOCKED/CONFLICT/UNKNOWN/PASS_SCOPED), deterministic conflict detection reusing
the ND-02 conflict-code vocabulary over routing-relevant domains only, and all
seven authority/readiness flags hardcoded False with
host_qualification=PENDING_AUTHORIZATION. Sanitization is by fixed vocabulary:
hostile payloads (VPN profile names, interface names, client IPs, credentials,
raw logs, stack traces, config blocks) can never appear in a projection.
Unknown or stale observations never project a conflict or a scoped pass;
malformed input fails closed to BLOCKED with a bounded reason code. The
ND-05 comparison directive (§0.8 line 118) is satisfied fixture-only across
matched workloads including four seeded coexistence faults. No acceptance is
inferred by this receipt.

## Boundary and owned paths

Owned (new, this slice): `scripts/management_routing_scope.py`,
`tests/test_management_routing_scope.py`, this receipt. Read-only inputs:
DEPLOYMENT-SPECIFICATION.md §0.8, DEVELOPMENT-UNITS.md,
APPROACH-VALIDATION-20261204.md, `scripts/management_topology_preflight.py`
(ND-02 vocabulary source), ND-08 fixture receipt (structure precedent),
`scripts/safe_pytest.py`. Known dirty tracked files at slice time (other lanes,
preserved as found, not touched): UX-ACCEPTANCE-REGISTER-v1.json,
UX-IMPLEMENTATION-PLAN-v1.md. No git commit/stage/push, no worktree/checkout/
stash by this slice. No live VPN, deployment, privileged operation or network
call (offline guard active throughout; module never inspects a host, runs a
process, opens a socket/HTTP connection, or reads/mutates files, state or env).

## Specification alignment (referenced, not re-qualified)

§0.8 ND-05 row (line 112): selected traffic scope and policy, safe
ingress/egress, Pi-hole and existing VPN/firewall coexistence, actionable
diagnostics/rollback; gate oracle G06/G08/G09/G10/G13 with authorised real
traffic/DNS/negative exposure and fault matrix. §0.8 comparison directive
(line 118): compare NO_CHANGE, selected-app proxy, supported system proxy and
only-if-needed approved wider routing adapter on matched workloads. This slice
covers the fixture-only projection and comparison seam; real traffic/DNS
qualification, endpoint qualification and shared-resource executor authority
(G06/G08/G09 product gates) remain PENDING AUTHORIZATION and are owned by other
units. No silent bypass, SSH loss or platform-specific qualification is claimed.

## ND-05 four-design comparison (fixture evidence, matched workloads)

Each row was generated in-process by `compare_delivery_designs(observed,
"DIRECT-SERVER", "direct")` on one matched fixture workload. Every design
entry carries the projected outcome/code for the matched fixture (self-
contained entries); on this fixture-only seam all four designs project the
same outcome on a given workload (per-design conflicts verified identical to
base on all four seeded-fault rows).

| Seeded fault | Base outcome / code | All four design entries | decision_changed_by_experiment |
|---|---|---|---|
| clean fixture | PASS_SCOPED / routing_scope_passed_scoped | PASS_SCOPED, no conflicts, posture scoped_coexistence; wider entry deferred | No |
| DNS-shadow (Pi-hole resolver shadowed by planned routing) | CONFLICT / routing_scope_conflicts_found | CONFLICT, conflict dns_resolver_shadowed_by_planned_routing on every design; wider entry deferred | **Yes** |
| VPN contention (two tunnels on same physical device) | CONFLICT / routing_scope_conflicts_found | CONFLICT, conflict vpn_tunnel_physical_device_contention on every design; wider entry deferred | **Yes** |
| ambiguous default route (multiple interfaces) | CONFLICT / routing_scope_conflicts_found | CONFLICT, conflict ambiguous_default_route on every design; wider entry deferred | **Yes** |
| unsupported firewall backend | CONFLICT / routing_scope_conflicts_found | CONFLICT, conflict unsupported_firewall_backend on every design; wider entry deferred | **Yes** |
| missing dns_topology domain | UNKNOWN / insufficient_observation | UNKNOWN, no conflicts, unknown_domains ["dns_topology"] on every design; wider entry deferred | **Yes** |
| invalid observation (non-dict) | BLOCKED / invalid_input | BLOCKED on every design; wider entry still deferred | No |

Wider adapter: considered-but-deferred — it is the only-if-needed design per
§0.8 line 118, marked `deferred: True` with trigger tuple
`("proven_traffic_scope_gap_with_authorized_endpoint_qualification",)`,
`deferral_reason: "defer_wider_adapter_until_proven_scope_gap"` and no
authority (all authority flags hardcoded False, including
`wider_adapter_authorized`). Deferral is recorded on every fixture row,
including conflict and invalid rows; the entry still projects the matched
workload's outcome alongside the deferral fields.

`decision_changed_by_experiment` is implemented exactly as: True when the base
outcome is neither PASS_SCOPED nor BLOCKED — i.e. True for CONFLICT and
UNKNOWN, False only for PASS_SCOPED and BLOCKED (module line 322). The flag
records that the routing decision under evaluation is re-evaluated on
contended, ambiguous or observation-insufficient fixtures; it is not a claim
of per-design outcome divergence — the four designs project identical
outcomes on a given fixture in this fixture-only seam (verified: per-design
conflict tuples identical to base on all seeded-fault rows). The earliest
cause on each seeded fault is the coexistence condition detected in the
routing-relevant domain set (same-process projection on the matched fixture).

## Test replay (exact commands, interpreter Python 3.12.10 at
J:\GitHub\nexus\.venv\Scripts\python.exe; PowerShell; `$env:PYTHONIOENCODING='utf-8'`
set first; run from repo root)

1. `J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_routing_scope.py`
   — **33 passed, exit 0**; offline guard reported `blocked events: []`.
2. `J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_topology_preflight.py`
   — **46 passed, exit 0** (sibling replay; ND-02 vocabulary source unchanged).
   Combined: 79 tests. Known harmless noise: pytest-asyncio deprecation/config
   warnings. Known unrelated baseline failure
   `test_connection_executor.py::test_probe_egress_identity_binds_interface`
   not in either population; not run, not fixed (out of scope).

## Oracle coverage (frozen before replay; 6 areas in test module docstring)

1. **Deterministic conflict detection** — ND-02 vocabulary and codes over
   routing-relevant domains only; clean fixture projects no conflicts and
   PASS_SCOPED; each seeded coexistence condition yields its exact ND-02 conflict
   code; unknown/stale observations never project a conflict or a scoped pass.
2. **Four-design mandatory comparison** — every design present with fixed
   vocabulary; each design projects exactly one scope posture; wider adapter is
   deferred-until-needed with an explicit trigger and no authority.
3. **Interoperability posture precedence** — conflicts > unknown observations >
   scoped coexistence; every posture result carries
   host_qualification=PENDING_AUTHORIZATION and all authority flags False.
4. **Fail-closed BLOCKED defaults** — invalid input, unsupported
   profile/invocation, missing design, and malformed domain entries yield
   BLOCKED, never a scoped pass; reason codes bounded to the fixed vocabulary.
5. **Sanitization by fixed vocabulary** — hostile canaries (VPN profile names,
   interface names, client IPs, credentials, tokens, raw logs, stack traces,
   host names, sensitive config) injected into every observation field are
   asserted absent from the serialized projection at every layer.
6. **Read-only/idempotent/no mutation** — repeated evaluation of identical input
   yields identical output; inputs not mutated (deep-equality snapshot); flags
   and vocabulary constants are immutable in place.

## Approach validation (APPROACH-VALIDATION-20261204.md fields)

- Increment ID: ND-05-routing-scope-20261209-01.
- Target: ND-05 routing-scope/interoperability projection and four-design
  comparison (DEVELOPMENT-UNITS.md; DEPLOYMENT-SPECIFICATION.md §0.8 + ND-05
  row). Criticality: deployment product obligation; no gate closure by inference.
- Candidate/owner: pure projection module + frozen oracle, single agent (no
  independent-agent review claimed).
- Preflight: ND-02 topology-preflight module read in full for vocabulary and
  conflict-code reuse; ND-08 fixture receipt read as structure precedent; spec
  lines re-read at frozen HEAD; no changed/unproven test family repeated.
- Execution: first run 28/33, five failures with one earliest cause at the
  module layer (missing/incorrect vocabulary constants and comparison entry
  fields); corrected the seam module only; oracle and expected reason codes
  unchanged; rerun 33/33. Two oracle-side first-replay corrections (same pattern
  as ND-08 receipt): (1) line 135 `set(result["domains"]) ==
  set(CONFLICT_DOMAINS)` — was comparing to a tuple, always False; corrected to
  set comparison, CONFLICT_DOMAINS unchanged. (2) hostile-canary refusal test
  rewritten to construct the refusal directly; bare constructor never raises, so
  normalization to `invalid_input` is the tested behavior. Pre-replay desk-review
  correction: one fixture was authored without actually seeding the fault its
  test name described; fixture corrected to seed a real conflict before replay,
  expected code unchanged.
- Product/validation/custody delta: +2 fixture tests files, +33 fixture tests,
  +1 receipt; no runtime, default, credential, routing, mirror or live-behavior
  change; no existing doc/test modified.
- Active/wait elapsed: not instrumented (UNKNOWN). Token/provider cost:
  UNKNOWN. G12 HOLD for actual comparative cost data.
- Independent reviewer status: not engaged in this slice.
- Dependency unlocked: routing-scope projection seam available for later
  adapter and installed-app qualification work; does not unlock any host,
  traffic or exposure gate.
- Next decision/reopen trigger: orchestrator independent review and commit;
  real traffic/DNS qualification, endpoint qualification and shared-resource
  executor authority (G06/G08/G09) remain separately authorized obligations.

## Residual gates (unchanged, non-compensatory)

- Live traffic qualification — real traffic/DNS/negative exposure and fault
  matrix on an authorised host: **PENDING AUTHORIZATION / NOT_RUN**.
- G06/G07/G08/G09/G10/G13 unqualified on any host; no method certification or
  human acceptance by inference.
- No port forwarding, external publication, deployment, release publication,
  live-VPN operation or privileged operation in this slice.
- Independent-agent review: not performed; required before merge.

## Fixture vs host evidence

All evidence above is fixture evidence: caller-supplied structured observations
evaluated in-process through a pure module. No HTTP endpoint, browser render,
host probe, port exposure, traffic measurement, DNS integration test or
seeded-fault replay on any real system was captured. Prior deployment evidence
(ND-02 topology-preflight fixture, ND-08 status-projection fixture) is
referenced, not extended or re-qualified here.
