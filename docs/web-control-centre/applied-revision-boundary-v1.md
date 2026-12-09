# APPLIED-REVISION BOUNDARY v1 — fail-closed claim at the managed success point

Date 2026-12-09. Branch `feature/web-control-centre-v01`, final HEAD at
receipt close `42147d02`. Recovered from checkpoint `f782b106`; intervening
commits during this slice — `46f4e535` (ND-08 login-free sanitized status
projection: ND-08 receipt, `scripts/management_status_projection.py` and its
test), then `41a1bc8e` and `42147d02` (ND-08 owner status records touching
only `docs/web-control-centre/CURRENT-STATUS.md`) — touch no slice file or
import path, so this slice's working-tree edits and replay remain valid at
the new HEAD (blob SHAs re-verified after the last move, below). The slice
does NOT commit or push; all changes exist only in the working tree. Parent
owns independent review, integration and readback. No canonical/main writes,
no deployment or live action.

## Contract

A service with an explicit endpoint selection that activates successfully
through the managed lifecycle persists `applied_revision = desired_revision`
through the transactional config write path (`expected_revision` CAS). The
claim is written only at the managed success boundary, after
`_managed_active_service_ids.add(service_id)` and before the success return.
Legacy services (`endpoint_ids=None`) are byte-unchanged by every path.
Fail closed: a writer exception propagates through the existing
`except BaseException` path (`_finish_service_stop` → teardown → re-raise),
and a CAS conflict raises `RevisionConflict` without writing. When the saved
claim already equals the desired revision, `record_applied_revision` returns
`{"snapshot": before, "rollback_token": None}` with no transaction — an
idempotent no-op write would otherwise discard a pending rollback token.

Disclaimed / held (not claimed by this slice): atomic apply across process
restart, restart-rollback semantics, live edits during activation, migration
of pre-existing config files, live connectivity or VPN operation, UI display
of the applied revision (deferred to L6), provider/account persistence,
shared-tunnel lifecycle changes, and all deployment/live work.

## Changed files and mirror equality

Strict write scope, nothing else touched:

| File | src blob | mirror blob | State |
|---|---|---|---|
| `runtime_config.py` | `1446fea3dab64fa90a578af21d112d198316d829` | same | UNCHANGED (no schema change needed; `ServiceConfig` already carries `applied_revision`) |
| `runtime.py` | `dc9af70cbae04f4dfc76bda315511b09f0a5a438` | same | writer param (line 63), storage (line 140), invocation (lines 292–296), teardown (297–299) |
| `management/configuration.py` | `ee393413d73b302baaec095e920283a1ae948538` | same | `record_applied_revision` (lines 385–423) |
| `tests/test_applied_revision_boundary.py` | `a27a2f868a1d9f8dc9c6f532a21e34e297c188a1` | n/a | new, 17 collected items |

Blob SHAs verified after the HEAD move via `git hash-object`; each src/mirror
pair is byte-equal. Bare `import nexus` resolves to the root mirror
(`nexus-router` is not pip-installed), so mirror equality is load-bearing.
`git diff --stat` at the checkpoint: 4 files, 100 insertions, 2 deletions.

Mutator guards, verbatim strings: `"Applied revision claim requires a
positive integer."` (strict `type(desired_revision) is int and > 0`),
`"Service was not found."`, `"Legacy services do not record applied
revisions."`, `"explicit service selection is empty; activation is unsafe"`,
`"Saved desired revision changed; discard the activation claim."` Each raises
without writing. The mutation rebuilds only the target row via
`ServiceConfig(...).to_dict()`, preserving legacy numeric port-key spelling
for untouched entries. Runtime side: `_managed_service` validates the
activation before the try block, so an empty draft selection raises
`ValueError` and the writer never fires. Teardown correction: after
successful teardown following a writer failure the incomplete set is empty —
tests assert `18080 not in runtime._listeners and 18080 not in
runtime._controllers`. Invariants `applied ≤ desired` and positive-int
`applied` are enforced by existing `ServiceConfig.__post_init__` (unchanged).

## Environment provisioning (not a repo change)

The mandated interpreter
`C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe` (3.12.10)
was missing declared test dependencies. Installed from `pyproject.toml`
declarations only: loguru 0.8.0, aiohttp 3.14.5, httptools 0.9.0,
pytest-asyncio 1.5.0 (versions match the ND-02 receipt record), plus pytest.
No repo file changed by this provisioning; no live system touched.

## Test populations — fresh replay, verbatim

All runs use only the mandated interpreter. `-o addopts=` overrides the
pyproject `addopts = "-q"` for full header/summary visibility; earlier
default-`-q` runs in this session exited 0 with identical dots. Synthetic
fixtures only, no network, no live calls, `bounded()` =
`asyncio.wait_for(..., 2)`. `test_connection_executor.py` was never run.

```text
python -m pytest tests/test_applied_revision_boundary.py -o addopts=
============================= 17 passed in 0.41s ==============================   exit 0

python -m pytest tests/test_endpoint_selection.py tests/test_endpoint_selection_registry.py -o addopts=
============================= 15 passed in 0.11s ==============================   exit 0

python -m pytest tests/test_service_config.py -o addopts=
============================= 44 passed in 0.10s ==============================   exit 0

python -m pytest tests/test_service_routing.py -o addopts=
============================= 10 passed in 0.37s ==============================   exit 0
```

Population (a) is the new file: 14 test functions → 17 collected items after
parametrize expansion (4 invalid-int cases: `True`, `"1"`, `0`, `-1`). Store
cases cover roundtrip write/read, legacy port-key spelling preservation,
unknown service, non-positive int, stale desired, CAS conflict, idempotent
short-circuit (pending rollback token preserved), empty-selection guard,
legacy never mutated, and `applied ≤ desired` after edit. Runtime cases prove
the writer fires exactly once at the managed success boundary, propagates a
writer failure with teardown clearing the incomplete set, never fires on
listener startup failure, and stays silent for an empty draft service.
Retained known noise: the harmless `PytestDeprecationWarning` about
`asyncio_default_fixture_loop_scope` unset; all async tests carry explicit
`@pytest.mark.asyncio` (strict mode).

Deviation recorded: the stale expectation of 15 for `test_service_config.py`
was wrong — the actual fresh run collects and passes 44. Reported actual
counts above, not the stale figure.

## Gates statement

This slice is scoped source review plus synthetic tests only. No independent
execution, no independent-agent review, and no human acceptance are claimed
or inferred. G00 native method authority HOLD is retained for CALR/AKSA/DoE/
INCREMENTAL; private directive source not recovered or re-verified in this
slice, so no method certification applies. G12 comparative-cost HOLD stands
(see cost below). G16/G17 not evaluated — nothing published. Existing
acceptance obligations outside this slice are unchanged; `test_service_routing`
still asserts `applied_revision is None` after a plain `runtime.start()`,
confirming the claim is boundary-scoped, not global.

## Holds retained

UI display line for the applied revision (L6, deferred); live qualification
of any kind; shared-lifecycle changes; provider/account persistence;
deployment/live/Docker work; independent review and integration (parent
scope). The slice changed no default, credential handling, routing scope or
live behavior.

## Approach validation (per APPROACH-VALIDATION-20261204.md)

Increment ID: applied-revision-boundary-v1. Selected alternative A (bounded
slice with targeted preflight and affected-population replay) over NO_CHANGE;
B ineligible (single write scope, no parallel authorized capacity in this
session); C/D rejected. Preflight qualified the changed/unproven prerequisite
first: the dependency environment (install above) and baseline populations
(b)(c)(d) replayed green before/after edits. Only interruption in this
increment: environment layer (missing aiohttp/loguru), earliest cause
diagnosed and repaired at that layer; no product-layer failure observed.
Atoms: 17+15+44+10 passed, all exit 0, first attempt after environment fix.
Product delta: one backend persistence boundary, contract-preserving;
validation delta: one new synthetic test file; custody delta: none (no
commit/push, mirrors byte-equal). Active/wait elapsed and token/compute cost
UNKNOWN; no measured efficiency claim. Dependency unlocked: the applied-
revision read points in `configuration.py` now have a real writer, unblocking
later UI display (L6) once independent review accepts this slice. Next
decision: parent review of this scope; L6 display and live qualification
remain held.

## Git state and attribution

Final `git status --porcelain` at receipt close (HEAD `42147d02`), slice-owned:
`M src/nexus/runtime.py`, `M nexus/runtime.py`,
`M src/nexus/management/configuration.py`, `M nexus/management/configuration.py`,
`?? tests/test_applied_revision_boundary.py`,
`?? docs/web-control-centre/applied-revision-boundary-v1.md` (this receipt).
`git diff --stat` slice-only: 4 files, 100 insertions, 2 deletions.
Foreign in-flight files are attributed to their owners and NOT included in
this claim: UX owner — `M docs/web-control-centre/design-system/
UX-ACCEPTANCE-REGISTER-v1.json`, `M docs/web-control-centre/design-system/
UX-IMPLEMENTATION-PLAN-v1.md`, `?? docs/web-control-centre/
ux-register-reconciliation-20261209.md`; ND-08 owner — the three previously
untracked projection files were committed by the owner as `46f4e535`, and
the CURRENT-STATUS.md working-tree entry observed mid-slice was committed by
the owner in `41a1bc8e`/`42147d02` (it is clean at receipt close). No commit
or push was performed by this slice.

APPLIED-REVISION BOUNDARY v1: **PASS_SCOPED / LOCAL_ONLY**.