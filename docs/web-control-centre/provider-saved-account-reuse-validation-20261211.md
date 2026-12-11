# Exact saved-provider sample account reuse — frozen reviewer contract

2026-12-11. **CONTRACT_ONLY; NO_CANDIDATE_REVIEW; TESTS_NOT_RUN.**
Immutable committed baseline `317a43b849990f80b65f37c5592c39099764c8d5`.
Production source remains the integrated `23c6a619` source. No moving producer
design or implementation was inspected. This is a separate reviewer role from
the producer, same model; not model diversity or human acceptance.

## Authority, scope and exit

Rank1 of committed
`evidence/terminal-reconciliation-20261211/post-feature-frontier.md`, provider
journey/account requirements in `provider-libraries-v1.md:30–44`, and
`provider-account-binding-validation-20261211.md:269–312` govern this outcome:
reuse the exact saved sample-endpoint account through protected setup, without
re-entering secrets or pretending heterogeneous endpoint accounts are one
provider-global account.

Writes ONLY this NEW receipt and NEW
`evidence/provider-saved-account-reuse-validation-20261211/`.
No source/test/old receipt/status/register edits, collection/tests, credentials,
network, UI, Docker, workers/occupancy, commits/push or operational actions.
No repeated PAB/full suite. Existing seven H12 failures remain as integrated;
this contract does not repair or reclassify them.

Exit now: independently frozen semantic oracles and exact missing decisions.
Candidate review/execution waits for **an agreed committed producer contract
and an explicit exact committed source handoff**, within an authorized replay
boundary. No implementation recommendation below authorizes reviewer source edits.

## Committed observations, not candidate findings

- `AccountStore.save` persists encrypted endpoint entries with optional exact
  provider/version/manifest-digest metadata using the canonical configuration
  transaction and instance key. Reconstructed stores can read them. Binding
  validation alone is lexical, not library validation or sample-login proof.
- Different endpoints for one provider can legitimately carry different
  credentials/versions. A missing sample record cannot be supplied from another
  endpoint, provider name, region, first match or guessed provider-wide consensus.
- `load_credentials` returns a trusted transient store, never HTTP. Its
  `CredentialsStore.get_credentials` includes region-prefix/wildcard fallback;
  that resolution is **not an exact saved-provider lookup oracle**. Runtime
  fallback behavior itself must remain unchanged.
- `ProviderLibrary.descriptor()` supplies detached validated metadata plus the
  index-verified **raw manifest digest**. The normal sample consumer uses
  `manifest["profiles"][0]`; endpoint mapping elsewhere is
  `region + ":" + filename[:-5]`. Canonical reserialized JSON hash is not raw
  identity: noncanonical but valid manifest bytes must discriminate this.
- Setup's non-durable `_descriptor` currently hashes reserialized manifest JSON,
  while durable mode uses raw descriptor identity. Acquisition mode uses typed
  release/sample envelopes and can lack a full local collection entirely.
  No new feature may treat those representations as interchangeable.
- Existing `stage()` validates gates, obtains a **fresh** whole-configuration
  revision, encrypts a new `_Draft` with `accounts._key()`, then installs it.
  Blindly calling it after a saved lookup could silently rebase old credentials
  onto a newer document. Lookup→stage must carry/check the original evidence.
- `_Draft` is owner/provider scoped with encrypted fields,600s draft lifetime,
  separate300s sample proof and cancellation event. Explicit consent and typed
  verified results remain required. Staging is not verification.
- The protected route has strict operation-specific fields, unique JSON,
  same-origin/session/CSRF checks and final delivery authorization. Logout/revoke
  clears owned drafts. Current default has empty catalogue/unavailable verifier;
  durable/acquisition backend UI remains503.
- Canonical configuration reads can invalidate in-memory identity continuity
  after external changes. “No durable writes” must not be confused with the
  stronger, unsupported assertion that every legitimate config-read side effect
  is forbidden. Never mint lineage or refresh stale trust in this operation.

## Critical role-independent semantic oracles

All execution dispositions below are **NOT_RUN**. Names of future helpers or
operation spelling are not prescribed; actual production consumption is.

| ID | Required discriminating proof |
| --- | --- |
| SAR-01 Canonical consumed journey | Actual canonical encrypted save with trusted provider binding → reconstruct AccountStore/ConfigurationStore → exact trusted lookup → actual protected explicit saved-stage request → existing encrypted transient draft → separately explicit consented synthetic sample verification. A helper-only test, copied secret fixture, mocked lookup success or detached sample flow cannot close this. No account re-save to make reuse work. |
| SAR-02 Exact identity and sample derivation | Server/trusted library authority, not client fields, derives requested provider, exact provider manifest version, raw manifest digest and actual sample endpoint. Compare all binding fields and exact endpoint identity. Use valid noncanonical manifest bytes to distinguish raw digest from canonical JSON hash; same provider/version with changed raw bytes refuses. Sample-order/path/version/profile changes cannot silently reuse a previous sample identity. |
| SAR-03 Missing/foreign/ambiguous refusal | No entry, unbound legacy entry, foreign provider, same provider wrong release/raw digest, missing sample, duplicate/malformed identity or alias/collision cannot stage. No casefold/trim/name/prefix/wildcard fallback. Heterogeneous non-sample endpoints do not become a global account; no “first saved endpoint”, majority, equal-secret inference or automatic credential copying across endpoints. An exact valid sample can be selected independently of other endpoints' different accounts; unrelated malformed canonical state still follows existing fail-closed validation. |
| SAR-04 Original revision and account freshness | Freeze original whole-config revision and account evidence at lookup; carry unchanged through staging and proof. Unrelated config edit is stale even if account revision is unchanged. Account ciphertext/binding/credentials change is stale even if endpoint/provider names remain. Recheck after any await/lock wait and immediately at draft install; no read-current-and-retry, snapshot refresh, silent rebase or restamping old secrets with new revision. |
| SAR-05 Stale read→stage/authority interleaving | Controlled change after secret read but before staging must refuse rather than install an apparently current draft: config/account/release/sample/key change, owner/logout/cancel/revocation, transport closing, task cancellation, cleanup/provider hold, in-flight attempt and setup revision replacement. Capture phases and original/final identity facts. Canonical account lock and control-lock ordering must be explicit, without deadlock or new unsynchronized account authority. Existing external-process/undetected ABA limits must not be claimed solved. |
| SAR-06 Key/encryption failure atomicity | Missing/wrong/malformed/linked key, decrypt failure and first/second draft-encryption failure cannot publish a partial new draft or retain cleartext. Canonical config/key/profile/library bytes and durable accounts stay unchanged; no temp/account rollback artifacts or save/_transact/_replace calls. Prior-draft disposition follows the agreed decision below, not an improvised test expectation. |
| SAR-07 One authority/privacy | Exactly the existing AccountStore/configuration/key authority. No sidecar account store, provider credential map, schema/version/namespace change, new key, runtime default store mutation or key search/fallback. Closed HTTP success/error/GET projections expose no plaintext, ciphertext, key/path, secret fingerprints, exception reflection or trusted credential DTO. Trusted verifier alone may receive transient cleartext through existing hidden-repr context. Mutating returned metadata cannot alter accounts/drafts. |
| SAR-08 Protected explicit operation | Actual authenticated same-origin CSRF-protected unique-JSON handler consumes saved staging. No automatic reuse on GET/login/sample/complete/startup or ordinary credentials staging. Client cannot supply endpoint/release/digest/path/key/credentials/verified flag/lookup policy. Duplicate/nested duplicate fields, nonfinite constants, unknown fields/operation, wrong session/origin/Host/CSRF/query/duplicate security headers reject under existing gates before secret read where applicable. Exact API literal/body contract must be agreed before its tests are frozen. |
| SAR-09 Stage is not proof | Successful saved staging creates/reset-to existing sample-required encrypted draft semantics, with verified_until0 and no preexisting acquisition proof carried over. Does not call verifier, download full library, save account, complete setup or claim available/login-valid. A separate sample request requires consent is True, canonical current context, same attempt typed result and confirmed cleanup.200/static profile validity/metadata presence never establishes sample success. |
| SAR-10 Lifecycle and clearing | Owner isolation, capacity/in-flight/cleanup/provider holds,600s expiry, cancel/logout/revoke-other-owner behavior remain. Observe actual encrypted fields, cancellation and proof reset before/after restaging, expiry and cancellation; no secret response. Failed/expired/revoked attempts cannot resurrect old proof; no extension of draft/proof deadline by a lookup or projection. Preserve existing qualified retry/result semantics rather than imposing unrelated verifier changes. Clearing means dropping application references/fields, not a guarantee of Python memory zeroization. |
| SAR-11 Acquisition/mode boundary | Full local-library and no-full-library acquisition paths are explicitly distinguished. If excluded, saved operation refuses before lookup/stage/transport and current acquisition behavior is unchanged. If included, require agreed exact typed release/sample identity, original freshness/eligibility and real consumed sample bytes/hash checks. Do not fabricate manifest, reinterpret old saved binding as offered new release identity, infer saved proof, download full collection early, join durable/acquisition modes or activate production verifier. |
| SAR-12 Compatibility/negative effects | Ordinary user-entered credential staging, canonical account/runtime lookup, bound/unbound coexistence and protected completion remain unchanged. No binding stripping/downgrade fix, runtime wildcard/global behavior change, implicit durable save/import/selection/reconnect, UI enabling or fictitious nonempty default catalogue. Default verifier/catalogue remain unavailable/empty. Existing durable/acquisition503 UI gate and all no-live claims remain. |

Critical failures cannot be compensated by the positive reuse case. Future
fixtures must create legitimate saved synthetic records before the protected
read boundary, poison forbidden durable/runtime/transport effects afterward,
and observe actual handler inputs/draft state rather than only response200.
No synthetic values, keys or private DTOs need be published as evidence.

## Material decisions missing from the committed rank1 brief

These must be resolved in the agreed producer contract **before source approval**.
They are contract gaps, not demonstrated implementation defects.

1. **Mode/identity authority.** Is reuse admitted only with a real local
   `ProviderLibrary.descriptor` (and exactly which existing setup modes), or also
   acquisition where there is no full library? For inclusion, define typed
   provider-version/raw-manifest-digest/sample identity and its authority,
   eligibility and change fences. For exclusion, specify fixed refusal without
   transport activity. Do not invent an acquisition manifest or quietly use the
   non-durable canonical-JSON hash instead of raw digest.
2. **Original revision protocol and install boundary.** Specify whether the
   operation also asserts a caller-held config/account revision or freezes its
   own original canonical read, what evidence reaches stage, exact rechecks/
   lock ordering and stale refusal. Setup `expected_revision` currently names a
   draft revision, **not** a whole-config/account revision. Merely forwarding it
   to existing stage does not settle stale lookup→fresh-stage rebasing.
3. **Existing draft on rejected saved restaging.** Must failure preserve the old
   encrypted draft/proof, or invalidate/clear it? Specify per-phase behavior for
   stale/key/identity/authorization failures and atomic draft publication.
   Success must reset proof; a rejected attempt must never acquire new proof.
   Neither “always leave old proof usable” nor “clear on every malformed request”
   is inferred here. Distinguish authorized consumed restaging from unrelated
   unauthorized/bad requests that must not mutate another owner's draft.

Producer contract also needs an exact explicit operation/field allowlist, fixed
safe error/status expectations and supported mode summary so later literal
handler assertions are meaningful. API spelling alone is not a new product
policy; the three semantic decisions above are material. No broader provider-
global normalization/credential-consistency policy is requested or authorized.

## Gated review/replay plan and custody

After agreed contract + exact source handoff, review only affected canonical
account/setup/server/library seams, mirrors and focused new tests before running.
Use supported safe harness with generated collections/accounts, in-process
protected requests and explicit synthetic verifier. Reconstruct real stores;
do not mock away canonical save/decrypt/identity validation. Add only minimal
held-outs resolving a missing critical observation in SAR-01–12. No repeated
full PAB, acquisition permutation campaign or full suite.

Record exact source/test/harness identities/import owner, native exit/population/
guard, before/after durable bytes and draft/authority phase facts; keep real/raw
secret captures out of public evidence. Any product defect routes to BUILD with
a minimal reproducer; reviewer cannot fix source/original tests or soften oracles.
No execution authority or fixture-correction budget is inferred from this
contract-only phase.

Approach: committed source/authority recovery now, not polling producer work or
repeating already scoped tests. New product obligations closed0; test collection/
execution0; actual timing/provider/token costs UNKNOWN. Independent role evidence
is separate from model diversity. H12, full-green Q01/G17, native-method,
installed/UI/human/live/release and publication/readback gates remain unchanged.

Immutable manifest:
`evidence/provider-saved-account-reuse-validation-20261211/contract-inputs.json`.
Next action is agreement on the producer contract and exact committed candidate,
not tests or approval inferred from this document.

---

## Versioned producer-contract reconciliation — 2026-12-11

Reviewed ONLY the committed producer contract at
`882d35f179ec522d660e2a22a602761f57223917`,
`provider-saved-account-reuse-contract-20261211.md`,
blob `2f7a21995ffedbe7a2aa9916afce3be8235c8488`.
Source/test/script/config diff from the reviewer baseline317a43b8 is empty.
No moving design, candidate implementation, tests or requests inspected/executed.
The questions above remain the historical pre-design-read record.

**Disposition: CONTRACT_GAP — one manual-compatibility contradiction remains.**
The three previously identified decisions are now substantively resolved:

| Earlier decision / reviewer oracles | Committed resolution |
| --- | --- |
| Supported modes, SAR-02/03/11/12 | §2 admits only explicit synthetic verifier + durable True + exact ProviderLibrary + acquisition None. Default unavailable503, unsupported409, no transport/fake manifest. Exact sample identity uses raw descriptor digest, manifest version and exact derived endpoint; heterogeneous other endpoints are not account candidates. |
| Revision/install protocol, SAR-04/05/08 | §4 fixes saved_credentials exact fields, caller-held64-lowercase-hex whole-config revision from existing GET accounts, control lock→canonical RLock, no await under RLock, original locked lookup revision carried into encrypted draft, no delegation to refreshing stage(), final descriptor/CAS/auth/row/hold recheck. |
| Rejected restaging, SAR-06/09/10 | §5 distinguishes invalid/unauthorized/unrelated requests from captured matching rows: matching stale/key/identity failures clear affected draft/proof, late uncertainty clears new/affected row by identity, no new cleanup hold, no persistent write. |

SAR-01 canonical reconstructed-store→actual protected staging→separate consented
verification, SAR-07 single authority/privacy and SAR-12 default/schema/UI/runtime
preservation are otherwise retained explicitly by §§3–7. Producer SAR01–12 and
reviewer SAR-01–12 are complementary semantic contracts, not fresh test results.
No success, proof or current/live qualification is inferred from contract agreement.

### Exact remaining contradiction: ordinary manual override

Producer §5 first paragraph forbids changes to ordinary manual `credentials`
behavior, except the new branch's own staging/delivery cleanup and shared mapping.
§4 also explicitly forbids calling existing `stage()` for saved reuse.
However §5's table row **“Successful explicit manual or saved override”** requires
the old row's cancellation to be set and old secret fields/proof cleared for
**manual as well as saved** override.

The immutable baseline `ProviderSetup.stage()` creates a new encrypted row and
assigns it to `_drafts[(owner, provider)]`, then pops the acquisition proof entry.
It does **not** call `_invalidate` on the replaced row, set that old row's
cancellation event or clear that old object's encrypted fields. Its no-inflight
guard does not make those old-object state assertions true. Thus this table's
manual requirement is new behavior, not an unchanged baseline fact.

Requiring it for manual requests conflicts with both the producer's explicit
source/behavior boundary and reviewer SAR-12 manual-API preservation. This is
source-observed, not an executed defect, and does not challenge the agreed
saved-branch clearing/security oracle.

Required owner decision: either explicitly limit that old-row cleanup requirement
to **saved_credentials** replacement and state that ordinary manual staging is
carried unchanged, or separately authorize/freeze the intentional manual-stage
behavior change and its affected validation scope. This reviewer does not choose
or silently weaken either policy. No broader redesign or full PAB/integration
review is needed to resolve this single discrepancy.

**Not yet AGREED_READY_FOR_BUILD.** Await the exact committed clarification;
after agreement, source execution still needs explicit bounded BUILD authority
and candidate review/replay still needs an exact committed source handoff.
No source/test edits, collection, requests, execution, commits or push here.
Existing integrated7F/4281P and H12/Q01/G17 ceilings remain unchanged.

## Versioned clarification agreement — 2026-12-11

**AGREED_READY_FOR_BUILD.** Read the committed addendum
`provider-saved-account-reuse-contract-clarification-20261211.md` at
`f2e111c2b43713bd7b10d2fe655530e68b454434`,
blob `3b1abb57b7e6c191a5347eead33e005d732d296c`.
Original producer contract blob remains
`2f7a21995ffedbe7a2aa9916afce3be8235c8488`, unchanged.

The sole remaining contradiction is resolved: only the new saved-stage operation
owns replacement cleanup. Successful saved staging clears/cancels the captured
matching predecessor whether manually entered or saved-staged; ordinary manual
`credentials`/`stage()` remains unchanged, with no new manual-replacement cleanup
claim. Failed saved-stage phase-specific captured-row rules remain intact;
unrelated/newer rows cannot be selected for cleanup and no cleanup hold is added.
This preserves SAR-06/09/10 saved-stage atomicity/clearing and SAR-12 manual
compatibility without weakening either. No other resolved decision was reopened.

Agreement applies to original committed contract **plus this versioned
clarification**, not either document in isolation. Earlier questions and
CONTRACT_GAP disposition above remain historical. No material contract
contradiction remains identified in this bounded reconciliation.

This is contract agreement only, not source permission, implementation approval
or executed acceptance. Explicit integrator BUILD authority remains required;
reviewer candidate review/replay awaits an exact committed source handoff.
No tests, collection, requests, source changes, commits or push performed.

## Exact candidate validation — 2026-12-11

**PASS_SCOPED_SAVED_SAMPLE_ACCOUNT_REUSE** at explicit committed handoff
`e255d004fbba1faee206924330772a8afd64a3cc`, clean at recovery.
Earlier contract-only/gap/agreement statements above are historical, not replaced
by this execution record. Authority is original882d35f1 plus clarificationf2e111c2.

### Reviewed production and custody

Before tests, inspected the committed accounts/setup/server diff, all641 lines
of the new90-case tests, producer receipt/failure history, in-process HTTP fixture,
affected original test safety seams and canonical safe harness. Only six source
mirror files plus the new test changed from the agreed source baseline.
Existing configuration/Reader/acquisition/runtime credentials/key helpers,
harness/config and eight original test files are unchanged.

Account lookup uses canonical `_read`/CAS/section/key/decrypt under its shared
RLock, requires exactly one casefold-unambiguous **exact** sample entry and
complete matching binding, and selects a fresh exact map entry without runtime
prefix/wildcard lookup. Result fields hide secrets from repr. The handler
consumes this real lookup, not a fixture-only provider.

Saved staging is synchronous under control lock→canonical RLock, carries the
original lookup CAS into the existing encrypted draft, does not call manual
stage or await under the RLock, and compares descriptor/config/key/auth/current
row/revision/expiry/holds before installing. Delivery cleanup receives captured
row identity; it cannot select a newer row's proof marker for deletion.
All19 pre-existing setup method ASTs other than `_complete_binding` are exact
baseline matches, including ordinary manual stage and verification/lifecycle.
The only existing completion delta is the shared endpoint mapping expression.
No source defect requiring BUILD correction was found in this bounded review.

All three source mirror pairs are raw-byte equal. Actual checkout bytes differ
from committed raw source bytes by newline representation only; recorded both
SHA256 values and verified full AST equality for all six files. New test raw
identity/full-AST evidence is separate. No source normalization occurred:
this is canonical clean-checkout replay with exact raw-byte identities recorded,
**not a claim that CRLF checkout bytes equal LF Git-blob bytes or that a separate
LF-byte installation was executed**. Python source semantics match the reviewed
committed source. Final HEAD remained e255d004.

Before/after **5554 paths** unchanged: dispatch-tracked source/tests/harness/
dependencies/all prior sealed records, excluding this reviewer's own writable
receipt/evidence, plus the new held-out test. This includes the producer's failed
reproduction and earlier integration/contract records. No unrelated work edited.

### Fresh coherent execution

Supported Python `J:\GitHub\nexus\.venv\Scripts\python.exe`, Python3.12.10,
pytest9.2.0/pytest-asyncio1.5.0; `PYTHONIOENCODING=utf-8`.
One command using:

```text
-B -P scripts/safe_pytest.py -v -s --tb=short -o addopts= -p pytest_asyncio.plugin
```

Targets are the nine production test files below plus evidence-local
`test_independent_sar.py`. No separate baseline/PAB/acquisition/full-suite run.
The266 original cases are freshly exercised as the affected dependency closure,
not claimed new functionality or an additional full PAB campaign.

| File / population | Passed |
| --- | ---: |
| test_management_accounts.py |97 |
| test_management_accounts_review.py |19 |
| test_management_accounts_http.py |44 |
| test_management_accounts_integration.py |1 |
| test_provider_setup.py |32 |
| test_provider_setup_obligations.py |23 |
| test_provider_setup_http_integration.py |6 |
| test_provider_durable_completion.py |44 |
| test_provider_saved_account_reuse.py |90 |
| Four independent discriminating held-outs |4 |
| **Collected/passed** |**360** |

**360 passed,1 warning in23.51s; native exit0; wall25.179537s.**
No skips/deselections/failures; packaged imports `<repo>/src/nexus`;
offline guard blocked events `[]`. One existing aiohttp warning was reported
in pytest's summary; pre-session asyncio loop-scope deprecation output is
retained privately. The guard is defensive auditing, not an OS sandbox.
No reviewer fixture correction or test retry. An output population parser
initially counted a warning-context node twice; excluding warning context
reconciles the actual360 execution nodes, without rerunning any tests.

Producer history remains separate and sealed:266-pass baseline; first353-pass
candidate; targeted verified-predecessor/key-read cleanup-phase reproduction
**1 FAIL**; source correction; final356-pass producer replay22.26s/native0/guard[].
These overlapping runs are not additional independent populations. This review
freshly qualifies the final committed implementation and includes that regression.

### Per-oracle reached facts

All reviewer SAR-01–12 are **PASS_SCOPED**, with these evidence-backed ceilings:

| Oracle | Reached facts in this fresh replay |
| --- | --- |
| SAR-01 | Canonical encrypted fixture saves→reconstructed management/account objects→actual protected saved_credentials→encrypted draft→separate explicit-consent typed synthetic verifier receives exact sample pair/profile/original revision. No secret HTTP input for reuse, no save during reuse/sample. |
| SAR-02 | Real filesystem Reader, valid noncanonical raw digest distinct from normalized JSON, manifest version/exact first sample mapping. Wrong release/digest/foreign identity and changed descriptor/sample order refuse. No HTTP identity-selector authority. |
| SAR-03 | Missing/unbound/foreign/version/digest/case-alias/duplicate/corrupt/legacy/malformed samples refuse. Valid heterogeneous non-sample alpha and beta accounts coexist. Runtime fallback method poisoned in the consumed positive path and never called. |
| SAR-04 | Original whole-file CAS asserted at lookup/draft/verifier/separate completion. Unrelated config, same-plaintext new ciphertext and binding changes before/after read/after stage refuse, no recapture/retry. Separate stale completion makes no save. |
| SAR-05 | Loader asserts both actual locks owned; stage is synchronous. Post-read descriptor/key/cancel/row/holds/inflight/expiry/auth changes refuse. Held-out actual control-lock wait then row replacement returns409 with secret reads0 and newer row preserved. Existing expired-auth wait control returns401 before lookup. |
| SAR-06 | First/second encryption failure, wrong/missing/malformed/corrupt accounts and linked-key held-out503 clear captured matching state without new proof or durable write. Linked-key bytes/accounts/library remain unchanged, no new cleanup hold. |
| SAR-07 | Existing canonical instance key/helpers, encrypted transient fields, hidden repr/detached frozen result and closed sanitized response. Poisoned save/_transact/_replace/manual stage/control/complete/acquire remain uncalled in reused-stage/sample boundary. Synthetic config/key/library ciphertext hashes unchanged outside deliberate fault injections. No new namespace/schema/authority. |
| SAR-08 | Actual strict protected explicit operation with64-lowercase-hex config revision; extra secret/selector/consent/proof fields, duplicate/nested-duplicate/nonfinite JSON, queries, duplicate Host and session/origin/Host/CSRF/fetch-site negatives reject before trusted lookup. GET does not stage/read secrets. Existing account metadata/security population unchanged. |
| SAR-09 | Stage sample_required, verified_until0, no verifier/proof; False/1/None consent rejected, separate True produces typed same-attempt proof with confirmed cleanup. No staging-triggered completion/download/activation. |
| SAR-10 | Saved override clears old proof/fields/cancellation; held-out successful replacement of an actual manual predecessor gives distinct no-proof draft, original CAS, verifier calls0 and durable hashes unchanged. Ordinary manual replacement keeps original old-object behavior. Existing expiry/cancel/logout/revoke/result/proof fences pass unchanged. |
| SAR-11 | Default unavailable503 and acquisition/duck/non-durable409 before lookup/activity; no typed-acquisition bridge, invented manifest or transport. Existing default catalogue/verifier and durable/acquisition503 UI/source boundaries unchanged. No acquisition lifecycle suite repeated. |
| SAR-12 | Original266 account/setup/durable controls pass; all19 unchanged setup method ASTs confirm manual/verification preservation. No runtime fallback, key/schema/default/membership/UI changes. Held-out response-construction failure after newer row installation returns503, clears only captured candidate, preserves newer encrypted row and its marker, no durable changes/cleanup hold. |

Held-outs log only safe phase facts: manual replacement200, captured-delivery
failure503, post-wait stale-draft409, linked-key503. Their exact booleans/counts
are in `safe-replay-result.json`; no secret kwargs/private DTO dumps are needed.
Representative adverse seams plus source review are not exhaustive arbitrary
interleavings, external-process/ABA/key-rotation/crash proof or Python memory
zeroization. Mocked requests qualify the application boundary, not actual wire,
installed browser, UI usability or live login.

### Disposition, privacy and next frontier

Writes remain only this receipt and its evidence directory. Raw merged capture
stays in approved private temp storage; publication contains reviewed synthetic
held-out source and scanned structured identities/summaries, not generated
keys/accounts/raw logs. No source/original-test/oracle fixes, commits/push,
network/live/real credentials/UI/Docker/workers/occupancy actions.

No all-PAB/provider-global consistency, downgrade compatibility, acquisition
reuse/adoption, UI/installed/human/live/full-integration acceptance. Existing
7H12 integration failures/Q01/G17 holds and native-method limits remain.
This is independent producer review in the same reviewer session/model, not
model diversity. Publication/readback remains integrator-owned, NOT_RUN here.

Evidence: `source-identities.json`, `new-test-identity.json`,
`candidate-and-sealed-before.json`/`candidate-and-sealed-after.json`,
`preservation-result.json`, `replay-exit.json`, `safe-replay-result.json`,
`test_independent_sar.py`, `credential-scan.json`, `hash-manifest.json`.
Original contract-phase manifest fields and both agreement records are retained.

Approach: one coherent356-case affected closure plus four immediate critical
seam controls, not a permutation campaign or full regression repetition.
Actual test/wall cost recorded; active/token/provider cost/savings UNKNOWN.
Twelve scoped validator oracles reached, not twelve whole-product acceptances.
Next frontier: integrator exact-source/evidence publication and versioned product
handoff; remaining UI/provider-global/acquisition/deployment/H12 decisions stay
separate. No source defect is pending from this scoped review.
