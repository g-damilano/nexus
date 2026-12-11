# Durable provider completion — independent frozen validation contract

Date: 2026-12-11. Phase: **CONTRACT_ONLY; CANDIDATE_REVIEW/TESTS_NOT_RUN**.
Committed baseline `b4a6e47093117ee72ce93d2128bea3bbbaaf4a37`.
Runtime/consumer inspection used that immutable Git input only, not BUILD's
in-flight files. No BUILD progress polling. Await explicit integrator resume
with an exact committed candidate before candidate review or replay.

## Unit, governing outcome and ownership

**Outcome:** independently freeze critical consumer, proof, mapping, CAS,
cancellation, uncertain-commit and secret-clearing oracles for protected explicit
Continue saving canonical accounts for an **already imported, fully mapped
synthetic collection**. No download, import, live verification or route activation.

Authority is the integrator's consumed-completion contract:
[`evidence/terminal-reconciliation-20261211/provider-completion-contract.md`](evidence/terminal-reconciliation-20261211/provider-completion-contract.md),
blob `afdbbd967fe70129e8a7ecaa970ea4e1bd62b74b` at the baseline. It refines the
provider-specific persistent-credentials objective without relaxing AGENTS,
DEVELOPMENT-UNITS or previous safety contracts. Pinned orchestration authority,
partial native-method recovery and actual structured-contract substitute remain
as recovered in the preceding validation; no new native method execution or
certification is claimed.

**Write boundary:** this receipt and
`evidence/provider-durable-completion-validation-20261211/` only.
BUILD owns library/setup/server mirrors and provider tests. UI is outside its
current write boundary; an unmet presentation requirement must be routed to its
owner, not silently fixed here. No source fixes, production/test-tree writes,
commits, push, register/status edits, real credentials/state, network, Docker,
deployment, worker or occupancy actions. This is a separate reviewer session
independent of producer implementation, using the same model, not model diversity.

**Preserve:** one canonical AccountStore/key/configuration transaction, exact
endpoint membership and legacy persistence/encryption/defaults, other providers,
same HTTP security/input admission and control serialization, empty shipped
catalogue and default unavailable verification. Durable completion must be trusted
backend opt-in; existing synthetic simulation must not silently become persistence.

**Exit now:** frozen semantic contract and source-grounded pitfalls only.
No runnable missing work is relabelled an authority HOLD. Missing descriptor,
mapping, consumed completion and presentation are concrete implementation gaps.
Testing is deliberately gated until the explicit exact-candidate handoff, not
blocked by PIA rights or live-operation authority.

## Baseline observations and carried evidence

1. `ProviderLibrary._manifest()` validates a raw manifest against the index's
   SHA256 and schema; `manifest()` returns a detached parsed dictionary only.
   `profile()` separately checks the requested profile bytes/hash/version.
   No trusted returned raw manifest identity or whole-collection imported mapping
   descriptor exists at this baseline.
2. `ProviderSetup._descriptor()` hashes canonicalized parsed JSON for draft
   invalidation. That digest is **not** the raw-manifest digest indexed by the
   library. Formatting/key-order changes can preserve canonical JSON while
   changing raw bytes and their release identity. The two identities must be
   distinguished in code, fixtures and assertions.
3. Baseline setup encrypts session-owned transient drafts with AccountStore's
   instance key and records the **whole-document configuration revision** when
   staging (despite the `_account_revision` helper's name). It has bounded proof
   and draft lifetimes, cancellation events, cleanup/setup holds and attempt-bound
   typed synthetic results. Its synchronous `complete()` only calls a synthetic
   finish adapter; `durable_provider_accounts` is always false.
4. Baseline `/api/provider-setup` allows operation/provider/draft revision plus
   only operation-specific credentials or consent. It checks fresh session,
   CSRF, transport and task cancellation; logout invalidates owner drafts.
   Completion does not yet await the shared control lock or call AccountStore.
5. Canonical endpoint identity is `region:filename_without_.ovpn`, used by
   ProfileLibrary and VPNRegistry. ProfileInventory supplies internal fresh
   profile hashes/static records; `static_valid` is not credential, compatibility,
   tunnel, DNS or traffic qualification. Bare managed-auth admission is existing
   explicit policy, not a reason to relax profile safety.
6. Management's HTTP/UI inventory projection omits profile hashes and cannot
   authorize mapping. Fresh internal records from the canonical installation
   profiles root are required. A matching name or canonical naming formula alone
   proves neither import nor content identity.
7. Existing synthetic fixture manifests are intentionally small mock metadata
   and lack the real manifest's region/filename/schema/provenance. They cannot be
   promoted into durable identity/mapping evidence. Use an owned valid synthetic
   collection through the real reader, never real copied provider material.
8. Shipped `providers/index.json` has `providers: []`. The default factory creates
   an unavailable ProviderSetup, not a verifier or durable installer.

**Carry, do not replay unchanged account internals:** independent PAB validation
at `847f5232b02b5cd12e42c040d8e09962b394e89d` executed174 synthetic cases, native
exit0/guard[], including canonical account consumers and eight held-out controls.
That evidence is bounded by its exact hashes, environment and endpoint-keyed scope,
not a fresh completion pass. Immutable diff between that commit and this baseline
is empty (exit0) for both AccountStore mirrors, ConfigurationStore, RuntimeConfig,
CredentialsStore, secret helpers, safe harness and account/account-review tests.
AccountStore blob remains `c7b4f1d6ac71e0b6382c3b9409014f6f3eeddd5f`;
configuration blob remains `5eec75d414f9c4a7cb3901c7ca263a41f2f6e560`.
Carry those closed internals unless a relevant candidate dependency changes;
exercise the **new caller/commit/reconciliation seam**, not the entire old cohort.

The previous provider-keyed lookup gap and old-application strict-schema
downgrade incompatibility remain residuals. Endpoint-keyed account binding is
allowed for this consumed completion; neither adding a provider namespace nor
qualifying an application downgrade is a prerequisite invented for this unit.
Do not claim either residual is solved by saving endpoint bindings.

## Critical semantic oracles frozen before candidate inspection

Every row is independently critical. Tests use generated fixture keys, synthetic
secret canaries and isolated profiles/configuration; no real state, credential
or live proof is admissible. API/field names may evolve under BUILD ownership;
the semantic observations below must not be weakened to match implementation.

| ID | Required observations and discriminating counterexamples |
| --- | --- |
| PDC-01 Trusted raw identity | Real reader returns detached provider/version/raw manifest SHA256 bound to validated index/raw bytes. Fixture manifest serialization intentionally makes raw digest unequal to canonical-JSON digest; assert actual persisted raw digest, not just equality with a value supplied by the system under test. A raw-byte-only rewrite with matching updated index changes collection identity and invalidates an old draft/proof even when parsed JSON is unchanged. Modified index/raw mismatch and mutated returned descriptor must not authorize completion. |
| PDC-02 Entire collection and exact mapping | Derive every endpoint from validated manifest region/filename using the canonical rule; validate **all** collection profile bytes against manifest hashes and fresh internal static-valid imported records with exact corresponding hashes. One good sample cannot stand for later profiles. Missing, blocked, changed, linked/unsafe, aliased, duplicated or ambiguous mappings fail before save. Matching names with wrong content, stale cached inventory and client/UI-projected records are negative controls. Extra installed profiles are not enrolled. No automatic import/profile rewrite/parser relaxation. |
| PDC-03 Atomic cardinality/ownership | Exactly1–128 unique mapped endpoint IDs, never wildcard/provider fallback. Positive boundary1 and128, negative empty/129 and mapping collision/partial collection. Oversize collection refuses as a whole before any save: no truncation, batching, chunks or subset success. Existing explicit cross-provider ownership conflict preserves all records; same-provider/unbound behavior must remain within the qualified AccountStore contract. |
| PDC-04 Staged CAS, not refreshed CAS | Persist using the whole-document revision captured with those staged encrypted credentials. A config/service/advanced-settings or account mutation after staging/verification makes completion stale; do not resnapshot and silently adopt the new revision, even if accounts or mapping seem unchanged. Assert expected_revision delivered to the real canonical save and exact preserved bytes on stale failure. Failed/expired proof cannot become fresh by rebinding metadata or restaging revision without explicit credential/test steps. |
| PDC-05 Proof and dynamic authority after wait | Matching current owner/provider/draft revision, successful typed sample result/attempt, current manifest/sample, unexpired proof **and draft**, no cleanup/setup/cancel hold, and live session/CSRF/transport/task authorization must all be checked immediately before write. Hold the actual shared control lock, queue Continue, then separately revoke/logout/cancel, expire proof/draft, change raw library/profile/mapping or config before releasing it. Each must prevent write. Admission-only or captured boolean authority before an await is insufficient. Revalidation after mapping must also cover dependencies changed during mapping. |
| PDC-06 One canonical consumed write | Protected explicit Continue with valid synthetic proof and fully mapped imported collection calls canonical AccountStore.save **once**, using staged secrets, exact mapped endpoints and trusted provider/version/raw digest. Exercise actual AccountStore/ConfigurationStore, then reconstruct stores and recover the exact credentials/bindings. No direct JSON/sidecar/second key, callback-only simulated save, two authority paths, credential cache or runtime activation. Consume completion/proof so duplicate/current/stale requests, another owner or response retry cannot write again. |
| PDC-07 Cancellation boundary | Cancel/logout/task/transport cancellation **before commit**, including while waiting, prevents save. Cancel arriving **after commit** clears transient state only and never deletes/rolls back saved accounts. Preserve reached phase/actual write count and bytes; cancellation during/after an irreversible synchronous save is not fabricated as an uncommitted outcome. No late verifier result or competing owner's request can promote the cancelled proof. |
| PDC-08 Known precommit failure | Missing/blocked/stale mapping, stale CAS, credential/key/encryption or replacement failure before replacement leaves previous exact configuration, key, other accounts/providers and service membership intact. Exercise failures through consumed completion, carrying qualified internal account controls where unchanged. No secret/exception/path reflection or retry loop. Retain actual phase and bytes rather than assuming every caught exception precedes commit. |
| PDC-09 Uncertain commit and durable reconciliation | Inject failure **after actual save/replace** (postcommit readback, returned projection or response delivery/authorization loss). Record durable bytes and the one save separately from delivery outcome. Report consumed/unconfirmed/uncertain, clear staged secrets/proof, forbid automatic completion retry and do not roll back. Nonsecret GET reconciliation derives saved binding from canonical persistence independently of a surviving draft, cancellation, expiry or reconstructed setup/store objects; it must not merely re-read a cached success phase. A later explicit newly authorized workflow is distinct from retrying consumed proof. |
| PDC-10 Secret lifecycle and disclosure | Existing submit/provider-switch/dialog-close/sign-out/expiry boundaries clear relevant DOM/transient credentials; success and consumed-uncertain completion clear encrypted draft fields and proof. Old request/error/metadata/projection bodies contain no cleartext canaries, ciphertext, key/path or arbitrary raw exceptions; trusted context repr is redacted. No secret payload is retained for hidden retry. Early nonconsumed refusal and consumed failure must be distinguished, not accidentally treated as durable success. DOM/render assertions are separately gated if their owner/artifact is unavailable. |
| PDC-11 HTTP admission/serialization/defaults | Real in-process management handler retains authentication/origin/CSRF/transport and strict unique bounded JSON. No HTTP-supplied endpoint list, manifest digest, library version, imported mapping, proof, verifier, durable flag or authority accepted. Owner identity is session-derived; ordinary provider choice is not trusted mapping input. Continue shares actual canonical control serialization, then dynamically rechecks. Unavailable default stays unavailable; opt-in simulation stays nonpersistent unless explicitly configured for durable completion by trusted backend. Empty shipped catalogue/network behavior unchanged. |
| PDC-12 Truthful consumer/proof ceiling | Successful opt-in state means “saved canonical endpoint account binding using simulated verification, runtime unchanged”, not live login, installed acquisition, provider-global account availability or full operational setup. Simulated sample/proof cannot populate live qualification or bypass service-control fences. HTTP snapshot and canonical consumers must reflect actual persisted binding with durable/nonpersistent distinctions; presentation must not claim no accounts were saved after a real commit, nor label uncertainty success. Preserve legacy simulation behavior distinctly. |

**All PDC observations are NOT_RUN at this contract phase.** No mapping/CAS/
security counterexample can be compensated by a happy-path save or polished UI.
No isolated descriptor/helper test substitutes for consumed real handler/store
integration, and no canonical digest oracle substitutes for raw release identity.

## Presentation/enabling gate — source-observed baseline

UI files were read only at the immutable baseline to identify consumer risk,
not rendered, modified or accepted. Current `static/app.js`:

- Knows `setup_simulated` as “No durable provider account … was created” and
  defaults unknown phases to “Provider state is unknown”.
- Uses a simulation-wide statement that no persistent provider setup is verified;
  Continue is enabled from `row.can_complete`, independent of durable capability.
- Clears form fields on submit/provider change/dialog close/sign-out; this is
  source evidence, not rendered proof of all expiry/late-response boundaries.

`static/index.html` unconditionally says persistent provider accounts are not
connected. `provider_settings_integration.py` mirrors the old phase labels and
decisions. Reusing `setup_simulated` for a durable write would therefore assert a
false negative; adding an unknown success phase alone would fail to communicate
saved binding, and existing unconditional copy would still conflict.

This is a **concrete consumer/presentation gap**, not a claimed current-default
false success or authority limitation. Until the actual durable candidate and
consumer contract are reviewed, durable enabling through the existing UI cannot
be accepted. If it exposes misleading claims or enabled actions, flag an
**ENABLING/UX ACCEPTANCE HOLD** and route to the integrator/UI owner. Do not add
out-of-scope UI fixes, weaken PDC-12, silently suppress the required consumer
outcome, or infer installed/rendered acceptance from Python composition tests.
Source-only backend completion may still be reported under an explicitly
bounded scope, without declaring the protected Settings journey delivered.

## Exact-candidate resume plan and stop rules

After explicit resume, read the candidate's committed source/tests/diff and
side effects before execution; verify mirrors and all changed dependency hashes,
including canonical profiles-root/mapping source and any consumer labels.
Confirm the existing supported Python/harness/import boundary when replay starts.
Reuse synthetic collection fixtures through the real ProviderLibrary and existing
in-process Requests harness; no HTTP sockets/network, invented infrastructure,
default overrides or weakened safety parser. Pin actual expected raw bytes/hash
independently in the fixture.

Affected populations are new descriptor/completion/mapping cases and directly
affected provider-setup HTTP/security/proof/consumer cases. Select only changed
library-reader seam tests rather than requalifying all unchanged account internals.
Use existing account/proof qualification evidence where its exact closure is
unchanged. Independent held-out controls, if necessary, stay in this evidence
directory and run via the existing safe harness.

For every replay retain exact commit, source/test/dependency/import identity,
command, counts/native exit/elapsed/guard, per-oracle phase/save-count/byte facts
and failures. Distinguish never attempted, failed precommit, committed but
uncertain and reconciled durable states. Stop affected acceptance at a critical
failure and report it; do not fix BUILD code, retry unchanged stops or alter
critical oracles. Unexpected persistence-policy/default/authority changes route
to the owner. Runnable code gaps remain NOT_IMPLEMENTED/FAIL as applicable,
not unavailable-authority excuses.

## Approach check and handoff

Selected frontier: independent committed-baseline seam/oracle freeze while BUILD
owns implementation. Credible alternative: defer contract recovery until landing;
selected action reduces independent-oracle drift without exercising mutable code.
Carried account evidence replaces broad unchanged replays, not new seam tests.
One immutable account-dependency diff, source inspection, no test/collection run.
No source change, new product obligation closure, independent candidate acceptance,
installed artifact, browser/render, full-suite, live or human outcome claimed.

Actual active/wait time, tokens/provider cost and comparative savings UNKNOWN.
Native-method authority remains partial; candidate functional/integration evidence
NOT_RUN; publication/readback remains integrator-owned and NOT_RUN here.
Next executable operation: explicit exact committed candidate handoff for
PDC-01–12 source review and affected independent replay; UI enabling and
installed/rendered evidence retain their separate gates.

Evidence: [immutable baseline manifest](evidence/provider-durable-completion-validation-20261211/contract-inputs.json).

## Phase 2 — exact-candidate independent execution: critical FAIL

Candidate `ee7620470e84c1835d2ca5e49f79f07eb1880f0b`, explicitly supplied by the
integrator. Initial HEAD matched and worktree was clean. **Acceptance stopped:
PDC-05 FAIL** on a held-out late cleanup-hold counterexample. No source fix,
test-oracle relaxation or test retry was performed. The passed cases below are
retained scoped evidence, not compensation for the critical failure.

### Candidate custody, side effects and carried closure

Read committed baseline-to-candidate library/setup/server diff and the current
tests/producer receipt. The working source/test/harness tree matched the candidate
before and after execution (`git diff --exit-code <candidate> -- src/nexus nexus
tests scripts pyproject.toml`, native exit0 both). All34 captured source,
dependency, consumer and test/evaluator SHA256 values matched before/after:
[before](evidence/provider-durable-completion-validation-20261211/candidate-hashes-before.json),
[after](evidence/provider-durable-completion-validation-20261211/candidate-hashes-after.json).

Changed mirrors match both committed blobs and raw bytes:

| Pair | Git blob, both copies | Raw SHA256, both copies |
| --- | --- | --- |
| `providers/library.py` | `5cb06fa7ce27606e67e7719083f914204fc15e7e` | `7cc1d04a0f6b4c971677b40dc36862cdefe4edbf904c6a0e22b652320828e505` |
| `management/provider_setup.py` | `d9ec7a50045f1a0afa7a2fd28f0a8e7d887b31f0` | `8ad59c355965b4a2dd14c1912a80831cbe80ba3dea70987d182ac4716f58274f` |
| `management/server.py` | `57afe9c9d6b0de24d8034b1f757b48472e91a7e5` | `18ebc924cf693e3ce65d48bb4ac203adb086ccb63294cd42db2f4d1a2a216a79` |

Unchanged account/configuration/runtime credential helpers, safe harness and
account/account-review tests match `847f5232` by immutable diff (exit0).
AccountStore remains SHA256 `145bc29f...`; ConfigurationStore `0b776eb6...`.
Their previous174-case evidence is **carried**, not freshly replayed or credited
as completion coverage. No broad PAB-internals or full-suite repetition.

Side-effect review: library cases generate owned certificates/CRLs/profiles,
archives and output files in isolated temporary storage; they read the shipped
empty catalogue but no provider source or installation. Setup/HTTP cases generate
synthetic state and use mocked in-process aiohttp request dispatch. Durable cases
create schema-valid owned collections and already-imported synthetic profile
copies, inject typed synthetic verification, and exercise real AccountStore
transactions. Held-out controls use those same fixtures and actual protected
handler/store; monkeypatches model named failure/state transitions, not a parallel
credential authority. No real credentials/key/state, application sockets, VPN,
network, subprocess, Docker or installed/browser actions were used.

Fresh supported environment: Windows AMD64, CPython3.12.10 at
`J:\GitHub\nexus\.venv\Scripts\python.exe`; pytest9.2.0, pytest-asyncio1.5.0,
cryptography51.0.0, aiohttp3.14.5. Existing safe harness freshly reported packaged
`src/nexus` imports and enforced its collection import checks. Guard self-check
native exit0; existing Windows stdlib asyncio-internal socketpair exception only.
No guard changes or bypasses. The audit guard is not an OS sandbox.

### Fresh exact replay and node population

```powershell
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py --check-guard
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q -vv --tb=short -o addopts= -p pytest_asyncio.plugin tests/test_provider_library.py tests/test_provider_setup.py tests/test_provider_setup_http_integration.py tests/test_provider_durable_completion.py docs/web-control-centre/evidence/provider-durable-completion-validation-20261211/test_independent_pdc.py
```

**143 collected:142 PASS /1 FAIL /12.72s /native exit1 /guard[]**.
No skips, xfails or deselections. Existing pytest-asyncio loop-scope deprecation
retained; PowerShell formats native stderr as `NativeCommandError`, but the
captured pytest result/native exit1 is the actual product-test failure.

| Exact file population | PASS | FAIL |
| --- | ---: | ---: |
| `tests/test_provider_library.py` | 55 | 0 |
| `tests/test_provider_setup.py` | 32 | 0 |
| `tests/test_provider_setup_http_integration.py` | 6 | 0 |
| `tests/test_provider_durable_completion.py` | 40 | 0 |
| Evidence-local `test_independent_pdc.py` | 9 | 1 |

The10 held-out cases test consumed uncertainty/retry after real commit, actual
AccountStore final readback failure and response serialization failure (3);
ambiguity/region changes at the **second** mapping snapshot (3);
authorization/proof/draft changes there (3); late cleanup hold there (1 FAIL).
No extra framework, collection-only rerun or repeated test family was introduced.

Evidence:
[raw full node/result capture](evidence/provider-durable-completion-validation-20261211/exact-candidate-replay-1.txt),
[guard](evidence/provider-durable-completion-validation-20261211/guard-preflight.txt),
[exact node/result derivative](evidence/provider-durable-completion-validation-20261211/node-results-exact.json),
[held-out controls](evidence/provider-durable-completion-validation-20261211/test_independent_pdc.py).
All generated PowerShell `Tee-Object` captures/manifests retain UTF-16LE BOM;
read with `encoding="utf-16"`. Authored JSON/Python/receipt use UTF-8.
Raw capture bytes/whitespace were not rewritten.

One **observation-only derivative correction**: initial `node-results.json`
replaced backslashes across whole nodeids, corrupting literal `\n`/ZIP fixture
escapes. It is retained as superseded, not exact node authority.
`node-results-exact.json` normalizes the path before `::` only, preserving the
captured test/parameter suffix;143 nodes and a literal fixture escape were checked.
This did not change any test, source, raw capture, population or outcome and
required no application/test replay.

### PDC-05 reproduction and earliest cause

Failed node:
`test_independent_pdc.py::test_cleanup_hold_arising_during_final_mapping_prevents_commit`.

Minimal sequence implemented in that retained test:

1. Use the real synthetic collection, protected credentials/sample requests and
   typed verifier to obtain a current completion revision.
2. Wrap trusted `Management.provider_inventory`, returning its real fresh records
   unchanged but setting `setup._cleanup_hold = True` during its second invocation.
   This models the separately critical hold changing during final mapping.
3. Wrap `AccountStore.save` only to count invocations, delegating to its real save.
   Send the real protected Continue request.
4. Required: no save while cleanup is uncertain. Observed assertions reached:
   handler status200, two inventory calls, cleanup hold true; save counter
   **`[True]`**, not required `[]`. Test failed at line199.

Source cause: `src/nexus/management/provider_setup.py:341–346` checks cleanup/
setup/inflight/phase authority before a second full-library/inventory pass.
After that pass, lines363–366 recheck row identity, raw binding, cancellation,
authorization and proof deadline, **but omit cleanup hold**, then lines372–375
invoke canonical save. That final guard is not equivalent to the earlier guard.
Related late phase/provider-hold/inflight transitions were not executed and are
not independently reported as failures.

This is a **synthetic state-transition contract counterexample at a trusted
internal seam**, not a demonstrated normal event-loop race, untrusted HTTP
injection, live exploit or deployed incident. Completion is synchronous after
the lock; ordinary asynchronous interleaving at that exact point has not been
demonstrated. The frozen PDC-05 explicitly required late mapping revalidation
of cleanup/setup/cancel holds; no reachability assumption is substituted for it.
The source omission and observed forbidden save invocation are real for this
declared test contract.

Scope reached in the failed case is precise: the byte-preservation and final
`can_complete` assertions **after** the failed save-count assertion were NOT_RUN.
Do not claim independently captured post-failure durable bytes, success phase,
rollback, restart or cleanup assertions for this case. Other positive/uncertain
cases separately measured their own commit/reconciliation bytes. No further
execution was made after diagnosis. Route the reproduction to BUILD/integrator;
reviewer made no fixes.

### Per-oracle actual disposition

| ID | Observed result / remaining limitation |
| --- | --- |
| PDC-01 | **PASS_SCOPED**: real descriptor raw digest differs explicitly from canonical JSON; detached mutation, index mismatch and raw-only rewrite with updated index refuse old proof; actual saved digest matches raw bytes. |
| PDC-02 | **PASS_SCOPED**: all collection bytes/static/hash identities checked; non-sample failures, wrong/missing/blocked/linked/library content and stale imported mapping refuse; extra profile not enrolled. Held-out final-snapshot case alias, duplicate and wrong region refuse before save. Privileged filesystem races remain outside atomicity guarantees. |
| PDC-03 | **PASS_SCOPED**:1/2/128 exact positive boundaries,129 whole refusal/no save, schema-level empty/duplicate manifest refusal, explicit foreign ownership atomic refusal. No subset/chunk/namespace widening. |
| PDC-04 | **PASS_SCOPED**: actual one save receives staged original whole-document revision; mutations during lock wait/initial mapping refuse without refreshing it. Unchanged account CAS internals carried. |
| PDC-05 | **FAIL**: late cleanup hold does not prevent save after second mapping. Other queued cancellation/logout/task/transport/revocation/time/config/raw/profile tests and held-out final auth/proof/draft tests pass, but do not compensate. |
| PDC-06 | **PASS_SCOPED positive consumed flow**: actual protected handler/canonical store saves once and reopens credentials/bindings for1/2/128, excludes extra endpoints; stale/current consumed requests do not repeat save. No acceptance of the whole precommit fence because PDC-05 failed. |
| PDC-07 | **PASS_SCOPED**: real queued cancellation/logout/task refusal and late verifier fencing; postcommit HTTP cancel/owner cancellation/cleared drafts preserve separately measured durable bytes. No real wire disconnect or scheduler-precise mid-replacement experiment. |
| PDC-08 | **PARTIAL**: mapping/ownership refusal and consumed encryption/replace failures preserve measured bytes/key; other internal account key/rollback controls carried unchanged. Missing/wrong-key through the new completion caller was not separately executed, so no full new-caller key-failure claim. |
| PDC-09 | **PASS_SCOPED in-process**: postcommit save-return/projection/auth-delivery failures plus held-out real AccountStore final-readback and response-serialization failures become consumed/unconfirmed; one write, cleared secrets, no retry after cancel/other-owner attempt, and persisted GET/reconstructed snapshot independent of drafts. Actual network response loss/power failure NOT_RUN. |
| PDC-10 | **PARTIAL**: backend draft/proof clearing and safe projections/errors observed for tested success/refusal/expiry/cancel/uncertainty; no raw secret/key/ciphertext/error reflection. DOM/expiry/dialog/render observations NOT_RUN; durable app intentionally refuses UI. |
| PDC-11 | **PASS_SCOPED tested in-process handler**: shared actual lock, protected security legacy controls and forged endpoint/digest/version/proof/durable/mapping/verifier fields refused; unavailable default and legacy nonpersistent simulation pass. All malformed JSON variants were not freshly exhaustively replayed; strict parser/input source unchanged. |
| PDC-12 | **PARTIAL, BACKEND_ONLY gate observed**: distinct binding saved/rejected/unconfirmed states and synthetic/runtime-unchanged metadata; durable document and `/app.js`503 in actual protected harness. Rendered Settings/consumer labels and actual service-control attempt using durable sample proof NOT_RUN, no live proof inferred. |

### Backend-only enabling ceiling and retained earlier failures

The503 document/static gate prevents this explicitly injected durable app from
serving the known misleading Settings surface; it is a valid **scope boundary**
for backend-only testing, not a waiver of PDC-12. Default and legacy simulation
remain distinct/nonpersistent. Their ordinary document-delivery behavior is
source-inspected, not freshly browser-qualified. Existing static copy and
`provider_settings_integration` labels remain unchanged and unsuitable for
durable enabling. Truthful UI/consumer work and actual rendered/installed/
accessibility gates remain NOT_DELIVERED/NOT_RUN, not implicitly approved.
The gate cannot compensate for the backend PDC-05 failure either.

Producer's retained earlier evidence is preserved unchanged:
[results](evidence/provider-durable-completion-20261211/results.json),
[receipt](provider-durable-completion-receipt-20261211.md).
Its first120PASS/3FAIL was a real consumed-revision cleanup defect, not a
fixture problem; no later assertions are inferred for that failing prefix.
The producer's final78PASS was not substituted for this143-case execution.
Here all three corrected1/2/128 positive cases reached their later cancel/
reconciliation/gating/restart assertions successfully. This newly found late-hold
failure is separate; neither historical failure is deleted or relabelled.

### Exit, economics and next bounded operation

Decision: **FAIL_CRITICAL_PDC05; NO_INDEPENDENT_CANDIDATE_ACCEPTANCE**.
PAB provider-keyed lookup and downgrade residuals remain unchanged, not blockers
invented for this allowed endpoint-bound backend seam. Concrete missing UI/key/
runtime-fence observations remain named gaps, not authority excuses.

One guard preflight and one affected143-case replay; zero test retries, fixture/
oracle corrections or production edits. One derivative-observer correction only.
Measured pytest time12.72s; active/wait time, tokens/provider cost and comparative
savings UNKNOWN. New full critical-oracle closures/clean convergence: none.
No full suite, real credentials/network, live/installed/browser acceptance,
deployment, workers/occupancy, commits/push or register/status changes.
G06/G08 critical scope FAIL; G10 retains exact negative evidence; G00 native
authority partial, broader delivery and G16/G17 remain separately unqualified.
Next operation belongs to BUILD/integrator: diagnose/correct the final authority
guard within owner scope and return an explicit exact committed candidate for
smallest affected revalidation, retaining this test and original failure.

Machine summary:
[exact-candidate-results.json](evidence/provider-durable-completion-validation-20261211/exact-candidate-results.json).
