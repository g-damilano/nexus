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
