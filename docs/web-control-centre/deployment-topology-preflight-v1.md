# ND-02 — topology and interoperability preflight (declaration + read-only evaluator)

Base: `d7825bd44628cbfc2007ea23c5a3aac7f7f0bea9` (branch `feature/web-control-centre-v01`,
worktree clean at slice start).
Authority: [deployment specification ND-02 row](DEPLOYMENT-SPECIFICATION.md) (gates
G06/G08/G09; fixtures plus actual authorised host inspection; no mutation, no false
readiness, no secrets). Method: pinned Adaptive Role-Gated Development Orchestration v0.3
procedures and [approach validation](APPROACH-VALIDATION-20261204.md). This receipt is
append-only; ND-01 contract base: [deployment-profiles-v1.md](deployment-profiles-v1.md).

Scope of this slice: **source + fixture qualification only**. A pure declaration and a
pure deterministic evaluator over structured observation dicts, with thin injectable
collector seams. No host inspection was performed: **actual-host inspection is PENDING
AUTHORIZATION**. No runtime, deployment, state, credential, firewall, DNS, network or
file mutation outside this repo. Nothing committed or pushed by this slice.

## Frozen unit contract

Contract id: `nexus.deployment-topology-preflight/1`
(`scripts/management_topology_preflight.py`, blob
`cd59892a488594713102186e6b811af462ade953`).

- `topology_contract(profile, invocation)` declares, for exactly the three ND-01 pairs
  (`LOCAL-DOCKER`/`local`, `DIRECT-SERVER`/`direct`, `DIRECT-SERVER`/`ssh`), the
  read-only inventory domains a qualified collector must supply: interfaces/tunnels,
  listening ports (including management port 8766 and Docker published ports), DNS
  topology including Pi-hole detection, firewall backend presence (ufw/nftables/
  firewalld), default route, systemd presence, Docker presence and daemon
  reachability declaration, existing VPN workloads, and protected paths
  (management, ssh, local_network, unrelated_workloads, existing_dns).
  Declaration only: never inspection results, never readiness.
- `evaluate_topology(observed, profile, invocation)` maps a normalized observation dict
  to per-domain `OK` / `CONFLICT` / `UNKNOWN` plus overall codes
  `coexistence_conflicts_found`, `insufficient_observation`,
  `topology_preflight_passed_scoped`; unsupported pairs and malformed observations are
  `BLOCKED` (`unsupported_profile_or_invocation`, `invalid_observation`). Fail closed:
  unknown, missing or malformed data never becomes `OK`; caller values are never echoed.
- Concrete conflicts detected: management port 8766 bound by a non-Nexus listener; VPN
  tunnels contending for the same physical device; DNS resolver shadowed/blocked by
  planned routing; unknown/unsupported firewall backend; missing systemd for
  DIRECT-SERVER; Docker absent or daemon unreachable for LOCAL-DOCKER; ambiguous default
  route (multiple default routes); planned Docker subnet overlapping an existing network;
  invalid planned Docker subnet CIDR.
- Every result hardcodes `launch_authorized`, `authentication_change_authorized`,
  `migration_authorized`, `management_ready`, `routing_verified` and
  `actual_host_inspection_authorized` to `False`. No `ready`/`installed`/`deployed`
  claim is emitted anywhere.

## Verification (exact commands, exact results)

Interpreter: `python` = Python 3.12.10
(`C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`), PowerShell,
`$env:PYTHONIOENCODING='utf-8'` set before each run.

| Command | Result | Exit |
|---|---|---|
| `python -m pytest -q tests/test_management_topology_preflight.py` | 46 passed | 0 |
| `python -m pytest -q tests/test_management_deployment_preflight.py` | 49 passed | 0 |
| `python -m pytest -q tests/test_endpoint_selection.py tests/test_endpoint_selection_registry.py` | 15 passed | 0 |

Test population: 110 combined (46 new + 49 existing seam + 15 baseline regression).
The existing deployment-preflight seam and endpoint-selection baseline stay green; no
existing source or test was modified.

Source blob SHAs (`git hash-object`, pre-receipt):

- `scripts/management_topology_preflight.py` — `cd59892a488594713102186e6b811af462ade953`
- `tests/test_management_topology_preflight.py` — `a3e2a0abb0eac99f2f9ba33f763c262c23c31d24`

Iteration honesty: the first test run of the new suite was 43 passed / 3 failed
(exit 1). Earliest cause: the clean-host fixture bound port 8766 with
`process: None`, which the evaluator correctly treats as a non-Nexus occupant — a
fixture defect, not an evaluator defect. The fixture was corrected to a free management
port (sshd on 22); the evaluator and all assertions were not weakened. Re-run: 46
passed, exit 0. Two pre-test module corrections were also made during authoring (a dead
branch that could raise `TypeError` on non-dict `docker_presence`, and non-string
`active_backend` values returning `UNKNOWN` instead of crashing).

## Comparison vs existing preflight (no duplication)

`probe_supervisor._linux_preflight()` and `scripts/management_deployment_preflight.py`
check capability bootstrap and profile/authority declaration. ND-02 adds neither a
parallel engine nor a duplicate of those checks: it adds **host coexistence inventory
evaluation** — what already occupies the management port, DNS/Pi-hole topology,
firewall backend, default route, Docker/systemd presence and VPN workload collisions —
as a pure function over collector output. Collectors remain thin, injectable and
separately authorized; this slice ships fixtures only.

## Gates and holds (unchanged)

- **G06, G08, G09 remain product-acceptance HOLD.** This slice qualifies source and
  fixtures only; no gate closure by inference.
- **Actual-host inspection: PENDING AUTHORIZATION.** No live host was touched; the
  declaration names the domains a qualified, authorized collector must supply.
- All deployment/live/release holds, native-method hold and viewer hold remain
  explicit and untouched. No merge to main, no Docker, no live VPN, no credential
  changes.

## Approach-validation notes (APPROACH-VALIDATION-20261204.md)

- Increment: ND-02 bounded slice (declaration + evaluator + counterexamples + receipt).
- Frontier action taken: implement the smallest pure seam reusing the ND-01 profile/
  transport pair set, rather than a collector framework or live probing.
- Atoms captured: declaration resolution for all three pairs; pair rejection without
  input echo; scoped pass with all readiness flags `False`; seven conflict fixtures
  with distinct codes; docker-absent/daemon-unreachable/systemd-absent conflicts;
  malformed/missing observation fail-closed; secret non-propagation; input immutability
  (deepcopy compare); direct/ssh equivalence.
- Earliest cause of the only failure run: fixture bound 8766 to `process: None`
  (evaluator correct; fixture corrected; oracle not weakened).
- Actual cost: three pytest invocations plus authoring; no telemetry available
  (cost figures otherwise NOT_AVAILABLE). No speculative infrastructure added; no
  measured-efficiency claim.
- Pre-existing observation (report only, not fixed): pytest emits
  `PytestConfigWarning: ... asyncio_mode` unknown config option on every run in this
  repo — pre-existing configuration drift, unrelated to this slice.

## Next bounded obligations (not started here)

Qualified read-only collectors behind the declared domains; actual authorized host
inspection with PENDING AUTHORIZATION lifted explicitly; G06/G08/G09 product
acceptance; collector–evaluator integration tests against real (authorized) data.
