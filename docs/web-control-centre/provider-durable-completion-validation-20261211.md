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
