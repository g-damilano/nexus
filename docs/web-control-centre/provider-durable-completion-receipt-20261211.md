# Durable provider completion — bounded backend BUILD

## Frozen contract (before edits)

Input HEAD `b4a6e47093117ee72ce93d2128bea3bbbaaf4a37`, initially clean.
AccountStore candidate `847f5232` has independent endpoint-binding acceptance;
PAB-03 full provider namespace and downgrade compatibility remain held.
Read queued terminal-reconciliation provider-completion contract and PAB residuals,
current AGENTS/goal/units. Earlier pinned local v0.3 recovery carries; native
method authority remains partial. Structured contract/source/oracles substitute,
not native certification. Integrator owns publication; no commits/push/worktrees.

Outcome: the existing protected `POST /api/provider-setup` Continue operation can,
under explicit trusted-Python **synthetic durable** injection only, save one
fully mapped already-imported collection through existing AccountStore.save.
Default empty catalogue/verifier/completion remain unavailable. Existing
synthetic finish callback behavior stays unchanged.

Boundary: paired providers/library.py, management/provider_setup.py, server.py;
authorized setup tests/fixtures and this receipt/evidence directory only.
No AccountStore/UI/static, import/downloader/runtime/worker changes.

Interface: library detached descriptor carries schema-validated manifest plus
exact SHA256 of index-verified **raw manifest bytes**, not normalized JSON.
Durable mode requires the actual generic ProviderLibrary reader and an explicitly
injected synthetic verifier, no arbitrary finish callback. Trusted server supplies
fresh internal ProfileInventory records rooted at its own profiles directory.
HTTP body allowlist remains operation/provider/revision only for completion:
no client endpoint IDs, digest, mapping or proof assertion.

Mapping: derive `region:filename-stem` for every verified manifest profile.
Whole collection unique (including casefold alias refusal), 1–128 records;
exact region, static_valid and profile hash against fresh internal inventory;
reopen/hash-check every library profile byte. Missing/blocked/changed/aliased/
foreign-provider ownership fails closed, no subset/chunked writes. Preserve
unselected ciphertext, services/membership and other provider entries.

Transition: await canonical control lock in existing route, then revalidate
session/owner/revision/proof/deadline/manifest/config revision/cancel/holds;
revalidate again after synchronous mapping immediately before one staged-CAS
save. No silent CAS refresh, await or automatic retry inside commit path.
Consume proof and clear draft secrets on completion attempt; precommit failure
preserves bytes, potentially postcommit readback/delivery failure is uncertain,
never rollback. Cancel after commit clears transient state only. Nonsecret GET
projects persisted endpoint bindings independently of any draft or session owner.
Binding metadata is not live verification, provenance authentication or import.

UI ceiling: existing labels lack `binding_saved` and would show unknown state,
not correctly describe real persistence. Required future wording:
“Account binding saved. Sample verification was simulated; runtime is unchanged.”
No shipping UI mode enablement or rendered acceptance in this slice; only explicit
injected backend mode is tested. Existing simulation text/contracts unchanged.

NO_CHANGE cannot complete consumed persistence; parallel store or callback-only
helper cannot meet the integrated route outcome. Chosen existing-store/lock/
inventory seam closes this gap without provider namespace or default redesign.
Stop for policy/authority ambiguity or required out-of-bound writes.

Oracle: fresh safe library/setup/HTTP baseline and affected replay; generated
temporary collections/keys/profiles/accounts only, offline guard and packaged
imports. Test positive route/restart/reconciliation and negative mapping,
raw-manifest drift, expiry/cancel/auth/CAS after lock, failure preservation,
postcommit uncertainty and forged fields. Preserve failures, no weakened oracles.
Dependencies/source hashes before/after; separate validator, no producer claim
of independent review. No live/installed/human/product completeness claim.

## Baseline / implementation / validation

Baseline side effects reviewed: existing library tests generate certificates/
profiles in temporary directories; setup/HTTP tests use generated state and
mocked in-process aiohttp requests, not sockets. New fixture reuses those owned
generated profile bytes and creates schema-valid temporary collections/imported
copies, never real data. Harness remains unchanged; guard preflight exit0.

Baseline command (repository root):

```
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py --check-guard
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_provider_library.py tests/test_provider_setup.py tests/test_provider_setup_http_integration.py
```

**93 passed / 3.70s / exit0 / guard[]**, packaged src imports; existing
pytest-asyncio unset-loop-scope deprecation. Baseline owned and dependency raw
hashes matched before/after; see evidence manifest. No broad PAB replay.

### First implementation replay — retained FAIL

Same command/flags plus `tests/test_provider_durable_completion.py`:
**120 passed / 3 failed / 8.89s / exit1 / guard[]**, 123 collected.
Three cardinality1/2/128 positive cases all reached one successful canonical save,
raw identity assertions and secret clearing. They then reproduced a source defect:
rejecting stale complete invalidated an already-consumed row and changed its
revision; subsequent cancel at the saved revision returned409 rather than200.
No later cancellation/restart/UI-gate assertions inferred in those three cases.

Earliest cause: production cleanup in the durable complete refusal path, not a
fixture/oracle problem. Bounded correction: only invalidate refusal drafts that
still hold staged secret fields; rejecting stale retry cannot mutate a consumed
saved row. Tests and required200 cancel/preservation oracle remain unchanged.
Production test candidate hashes before/after matched:
server `18ebc924cf693e3ce65d48bb4ac203adb086ccb63294cd42db2f4d1a2a216a79`,
setup `1ef0794dc92dd44253a40c0093c1e4bb35550d8f1b6423a1c5b3fd70afba9ab6`,
library `7cc1d04a0f6b4c971677b40dc36862cdefe4edbf904c6a0e22b652320828e505`,
new tests `994701ba02d0ad38216386e2fbb236fd16ed13f1b54febbd71be928e3103cdfe`.
Unchanged account/configuration dependencies retained their baseline hashes.

### Independent frozen contract reconciliation

Read PDC-01–12 from validator-owned
`provider-durable-completion-validation-20261211.md`; no validator files edited.
Added explicit server **backend-only enabling gate**: a durable-injected app
returns503 for its document/static assets instead of serving known misleading
Settings presentation. The protected API remains the consumed test seam.
No static/UI bytes changed. Shipping default remains unavailable, legacy
simulation retains its old labels and nonpersistence. This is NOT delivery of
the rendered Settings journey.

New durable states are `binding_saved`, `binding_rejected`, `binding_unconfirmed`;
never `setup_simulated`. GET reports `completion_scope:
encrypted_endpoint_binding`, `verification_scope: synthetic`, `runtime_applied:
false`, `presentation: backend_only_ui_held` and allowlisted persisted endpoint
bindings read from AccountStore, independent of draft/session owner. Account
read failure is unavailable, never a cached saved claim.

### Final affected replay / delivered source

```
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_provider_setup.py tests/test_provider_setup_http_integration.py tests/test_provider_durable_completion.py
```

**78 passed / 10.35s / exit0 / guard[]**. Population:32 unchanged setup +6
unchanged HTTP integration +40 new durable tests. The55 reader/curator cases
passed in the first candidate and remain carried, not freshly rerun after the
setup-only correction (library bytes unchanged). No account-internals/full-suite
repeat. No skips/xfails/oracle weakening. One production correction, zero
fixture/harness corrections. Populations overlap; do not sum them as unique cases.

Changed three source pairs are raw-byte equal. Exact environment, commands,
before/after source/dependency hashes, retained failure observations and per-PDC
coverage: [results.json](evidence/provider-durable-completion-20261211/results.json).
`git diff --check` exit0 (LF/CRLF advisories only).

Actual integration:

- `ProviderLibrary.descriptor(provider)` returns detached schema-validated
  manifest and its index-verified raw digest; cache hits still reread raw bytes.
- `ProviderSetup(..., durable=True, scope="synthetic", verifier=...)` requires the
  actual reader and an explicit synthetic verifier, forbids legacy finish
  callbacks in that mode. It keeps legacy simulation behavior distinct.
- Existing protected Continue awaits **manager.control.lock**, then invokes
  synchronous durable completion with fresh internal `Management.provider_inventory`
  rooted at canonical state.profiles_path. Browser projection/fields are not
  mapping authority. Whole collection hashes/IDs/static records are validated,
  then all library bytes and internal inventory are rechecked after mapping.
  Final owner/revision/raw identity/proof/draft/cancel/config/auth checks precede
  one save at the staged **original** configuration revision.
- Known mapping rejection makes zero saves. Once save is called, errors are
  conservatively consumed/unconfirmed (it may already have committed), clear
  staged fields/proof and hold against retry. Save-return, projection and
  authorization-delivery failures after a real commit preserve durable bytes.
  No rollback, automatic retry, alternate credential store or runtime action.
- GET independently projects persisted bindings even after cancel, empty drafts,
  another owner or reconstructed setup/accounts. These are endpoint binding
  claims using simulated proof—not authenticated provenance or provider-global
  account lookup. A persisted-state read failure is explicitly unavailable.

Final explicit before/after replay hashes matched for accounts/configuration,
server/setup/library and tests. Unchanged canonical dependencies:
accounts `145bc29fabec4c1ea0dcd3abe944202729809bac17801e853c60e072bbaeddc9`,
configuration `0b776eb6d0bd765f51ffaabaf03c291448c700041134c59478c59b847bf06349`.
No concurrent source contamination observed in this slice. No files outside the
write boundary changed by this worker; validator files remain untouched.

## Exit / holds / approach

Producer **PASS_SCOPED_BACKEND_ONLY**, LOCAL_ONLY pending independent validator
and integrator acceptance/publication. Backend protected-handler completion is
runnable; **rendered Settings journey NOT_DELIVERED**. Explicit gate refuses UI
document/assets503 whenever durable mode is injected. Do not remove that gate
or enable this mode in ordinary shipping UI until its current unconditional
nonpersistence/simulation labels and integration consumer are truthfully revised
and actual rendered/functional/accessibility baseline gates pass.

No real credentials/state/logs/network/downloader/import/routing, workers,
occupancy, deployment or live operations. Default catalogue empty; default
verifier/completion unavailable. No key/encryption/default/retention policy
change. Full provider-account namespace, safe downgrade, real sample verifier,
library acquisition/update/recovery and operational onboarding remain open.
Conservative uncertain holds do not implement a new retry/release workflow.
Existing privileged-filesystem race and ConfigurationStore process-race limits
remain; repeated fresh static reads are not an atomic profile/config transaction.

Single worker executed product/architecture/developer/source-review roles;
independent validator is separately assigned, no acceptance claimed here.
G06/G08/G09 scoped backend evidence only; PDC-12 UI enabling and G07/G14 actual
rendering, G00 native-method completeness, G13/G15 full delivery and integrated
G17 remain HOLD. G16 commit/exact readback/index solely integrator-owned.

Approach trial: selected consumed functional backend over NO_CHANGE or detached
callback. Existing state/store/reader/request harness/control lock reused; no new
infrastructure or broad unchanged PAB rerun. One guard, baseline93, first123
(three retained production failures), final78 affected replay; elapsed seconds
are execution observations, not comparative throughput. Active/wait/token/
provider cost UNKNOWN; no measured-efficiency claim. Next executable dependency:
independent exact-candidate review, then separately authorized truthful UI/
consumer implementation and actual-app replay before enabling durable Settings.
