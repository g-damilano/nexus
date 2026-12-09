# ND-07 Role Boundary Fixture Slice Receipt (2026-12-09)

- Receipt: `nd-07-role-boundary-fixture-slice-20261209`
- HEAD: `06b04ebb` (feature/web-control-centre-v01); slice left uncommitted — orchestrator commits/lands.
- Scope: one bounded slice — pure fixture-only role-boundary projection seam (contract `nexus.role-boundary/1`) over DEPLOYMENT-SPECIFICATION.md §0.8 ND-07 row. No authentication, sessions or HTTP; consumes already-authenticated identity facts only (log-access precedent). Never inspects hosts, runs processes, opens sockets, or reads/writes files/state/env.

## Owned paths (this lane only)

- `scripts/management_role_boundary.py` — 260 lines
- `tests/test_management_role_boundary.py` — 405 lines (frozen oracle written before module)

## Exact replay (PowerShell, from H:\nexus-wcc-v01)

`$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_role_boundary.py; "EXIT=$LASTEXITCODE"`

- This lane: **31 passed, EXIT=0**, offline-guard blocked events: `[]`
- Combined with `tests/test_management_routing_scope.py`: **64 passed, EXIT=0**, guard `[]` (routing-scope alone unchanged at its established **33 passed**, EXIT=0)
- `tests/test_management_local_journey.py` (other lane; present at completion): **28 passed, EXIT=0**, guard `[]` — no in-flight failures to ignore.

## Coverage (frozen oracle areas)

Admin full management capability (all actions, all-endpoint selection, per-user routing/preference read-write); user limited to own endpoints and own preferences/routing; BLOCKED on unknown identity, unauthenticated identity, revoked grant, stale/absent grant (fail-closed, no capability on any denial path); elevation requires an explicit admin fact (never self-granted from role facts); two-concurrent-identity isolation (own-only visibility, no cross-subject preference/routing leakage; blocked joint projection fails closed for both subjects); adversarial inputs (embedded credentials, arbitrary strings, unicode canaries) sanitized to fixed vocabulary and absent from results and refusal messages; determinism and input non-mutation; every projection carries `host_qualification = PENDING_AUTHORIZATION` and all authority flags hardcoded False.

## PENDING_AUTHORIZATION gates

G06/G07/G08/G09 — two real concurrent identities, live revocation, real routing/egress, real elevation authority remain separate authorized obligations owned by other units.

## Fixture-only note

ND-07 flow-level task-flow comparison (spec comparison directive, line 118) is deferred to qualified runs; this seam projects capability/isolation decisions only — no task flows, no static screenshots.

## Next frontier

Wire qualified Admin/User identity facts into the management control plane under separate authorization; qualify G06–G09 with real concurrent identities, live revocation and observed egress evidence.

## Review posture

Single-agent implementation; orchestrator reviews — no independent review claimed.
