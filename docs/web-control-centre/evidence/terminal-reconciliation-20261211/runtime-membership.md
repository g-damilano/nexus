# Runtime membership/shared-lifecycle carry-forward

Returned read-only protected-product report at `847f5232`. Seventeen named
paths mapped, zero unmapped within this finite matrix. No tests, live actions,
state writes or newly confirmed bug. Mapping is not fresh full acceptance.

Immutable evidence: R03 `c7ef2f74` round-03-service-routing.md:96–121,126–156;
R08 `f9825ce2` round-08-shared-lifecycle.md:31–61,129–175 and round08
publication-population.json/publication-installed.log; R09 `c9dfbc0c`
round-09-managed-control.md:63–89,129–183 and round09 final population,
installed log and HTTP supplement. Paths are under docs/web-control-centre.
Earlier/final-repair/supplement populations are distinct, not summed.

CC = controllers/connection_controller.py; RT = runtime.py;
PC = proxy/proxy_controller.py; EX = executors/connection_executor.py;
AD = management/runtime_adapter.py; CT = management/service_control.py.
All are under src/nexus. Tests below under tests/.

| Path | Enforcement | Immutable test/evidence |
|---|---|---|
| Initial seed | CC463–495 scoped candidates | R03 test_service_connection_controller explicit seed/backfill/refresh/high-score exclusion |
| Backfill/rebalance | CC499–546 prune/fill scoped | R03 same plus unselected-cache prune |
| Runtime warmup | RT507–509,526–529 re-resolve; CC105–113 identity | R03 test_service_routing warmup saved scope/missing no fallback; R08 same capability warmup |
| Managed warmup | RT265–278 explicit/empty refusal; CC warm | R09 test_managed_runtime_adapter legacy/empty/start rollback; R08 unselected warmup |
| Retry/final dispatch | CC185–196 identity recheck | R03 retries/promotions/exhaustion and selection-to-dispatch identity |
| Failure promotion | CC572 prune,599 scoped refill | R03 selected backup success/removal-during-failure |
| Rotation/discovery | CC644–648→601–639 scoped refresh | R03 direct refresh and disjoint mixed same-location tests |
| Redistribution | PC406–414,275–287,359–372 route subset | R03 incompatible/compatible subset/wrong ingress |
| Shared cache lookup | PC323–327 executor/revision/exact tuple | R08 one controller/stale generation; R09 inactive target/cache refresh |
| Removed/replaced/empty/small/legacy | CC469–478 prune and None-vs-explicit scope | R03 removed identity/registry refresh/empty missing/single roles/legacy wildcard |
| Shared Stop | CC shutdown queue then EX owner close/use pins | R08 inflight peer retention/independent overlapping owner close |
| Queued Stop/restart | Queue settles before claim release; generation token | R08 stop/restart/incomplete stop/graceful drain |
| Scoped failure reset | CC327–338→EX1174–1183 release | R08 scoped recovery cannot physically reset another owner |
| Managed Stop/redistributed peers | RT345–370 target listener/transactions/owner | R09 peer inflight/shared tunnel/failed cancelled stop/cache cases |
| Managed reconnect late claimant | AD110–149,CT352–358 actual ReleaseResult | R09 late/active/pinned/legacy claimant tests and no fake reconnect |
| Final unpin/close retry/legacy mix | EX pending release before unpin, close retry | R08 final-unpin repair, failed/cancelled close retries/mixed claims |
| CONNECT bypass | Explicit scoped ingress/target refused before direct socket | R03 explicit CONNECT/redistribution target tests; VPN-bound CONNECT remains missing capability |

CC identical to R08, blob `b69a30de3788df7785da051ea241fce1c4fad7df`.
Registry/resolver identical to R03 blobs `47f792c5`/`b8fe9a7f`.
Relevant R03 controller/routing tests and R08 ownership/queue tests unchanged.
Executor later changes concern live provenance/egress classification, not cited
owner methods. Runtime/proxy later managed lifecycle, diagnostics and applied
revision writing prevent whole-artifact carry-forward. AD/CT preserve shared
checks despite later auth/diagnostic fences. R09 adapter/control tests unchanged.
Current HTTP routing-attestation amendment `bd7145e9` means old HTTP acceptance
is not current request-boundary replay.

## Precise unresolved scope

- Q1: no located warmup integration test mutating registry between attempts;
  re-resolution/identity checks exist. Possible synthetic test gap, no defect.
- Q2: no located timer tick plus registry mutation test; direct guarded refresh
  is tested and called synchronously by rotation. No mandatory standalone
  test increment without affected risk/integrated-round need.
- Q3: current auth/HTTP/shared composition lacks fresh complete replay.
- Q4: physical sharing/teardown/traffic/cancellation peer proof remains live
  authority-gated; fake process results do not substitute.
- VPN-bound CONNECT is a functional transport gap, not a membership leak.
  It needs its own scoped contract, not a wholesale resolver rewrite.

No new resolver implementation or immediate source repair justified by this
inspection. Source fixes remain permissible if a concrete counterexample is
subsequently found. No terminal condition asserted.
