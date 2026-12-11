# Saved provider sample account reuse — bounded consumed contract

**READY FOR BOUNDED BUILD, after full integration completes and an explicit
integrator source handoff. CONTRACT ONLY NOW.** No source activation or acceptance.
Scope is protected, explicit reuse of the **saved sample endpoint's account**
through the existing synthetic sample-verification flow. It is not a
provider-global account policy or complete provider onboarding.

## 1. Frozen inputs, authority and residual

Recovered HEAD/source freeze:
`23c6a619515e21b0a4b6d84ef89ea1d08899b41d`. Working source/test/script diff
against that commit was empty. Existing untracked integration-campaign receipt/
evidence were observed and left untouched. No test, collection, application,
credential, key, network or UI operation was performed for this phase.

Authority: `provider-libraries-v1.md`30–44, especially entering credentials once,
provider-specific coexistence, explicit sample consent and preservation of other
providers. Current constraints come from `provider-setup-state-v1.md`,
`provider-library-read-seam-v1.md`, the account-binding validation/receipt and
durable-completion/final-precommit correction contracts. Later source at the
frozen commit controls over historical descriptions of undelivered work.
Existing orchestration/native-method recovery limitations carry; this is
structured product/architecture review, not newly certified native execution.

PAB-03 remains explicitly partial in
`provider-account-binding-validation-20261211.md`271,284–320: encrypted accounts
are endpoint-keyed, different endpoints may have different credentials/releases,
and no provider-keyed read exists. Existing metadata is a binding claim, not
proof of login, installation or provider-wide consistency. This unit closes the
named **requested-provider/exact-release/sample read and consumed staging** gap,
not all PAB-03 or the full enter-once operational/Settings journey.

Committed source custody (both management mirrors have the same listed blob):

| Path under `src/nexus/` | Git blob |
| --- | --- |
| `management/accounts.py` | `c7b4f1d6ac71e0b6382c3b9409014f6f3eeddd5f` |
| `management/provider_setup.py` | `82f77215c2fcde29b140131690e32bc968721d22` |
| `management/server.py` | `6ad0f418fd621da423a7cb0cbb0f10b8dad9b965` |
| `management/configuration.py` | `5eec75d414f9c4a7cb3901c7ca263a41f2f6e560` |
| `providers/library.py` | `5cb06fa7ce27606e67e7719083f914204fc15e7e` |
| `providers/acquisition.py` | `707dea07710517fc897d35a33afc90cbce94b25e` |
| `utilities/credentials_store.py` | `e07d396d4107887e9a0128d6d7faa25df2d97fa6` |
| `providers/index.json` | `45896a2852107d7b41984d6826e2282d8e4dfaf6` |

Inspected existing synthetic fixtures and account/setup/durable/acquisition
tests as read-only contracts; their earlier pass counts are not fresh results.
The shipped catalogue is empty (`2026.12.06.1`); no verifier is enabled by default.

## 2. Observed seams and choice

- AccountStore shares ConfigurationStore's in-process RLock. `_read()` obtains
  exact file bytes and can invalidate process-local identity trust; this protected
  explicit operation is **not** the pure public-status boundary. Do not bypass
  `_read` or mint identity projections to manufacture a pure account read.
- `_section` rejects malformed managed shape/duplicate exact endpoint keys and
  admits optional exact provider/version/raw-manifest binding. `_decrypt` uses
  the existing instance key/helpers and validates bounded decrypted fields.
- `load_credentials` is trusted Python-only but returns an endpoint store with
  legacy prefix/wildcard lookup. Passing a provider name to that lookup is not
  provider resolution. Neither public snapshots nor endpoint misses close PAB-03.
- Reader `descriptor(provider)` supplies detached validated manifest metadata and
  the index-verified digest of **RAW** manifest bytes. Manifest `version`, not
  aggregate catalogue `library_version`, is the saved `library_version`.
  `profiles[0]` is already the normal sample. Durable completion maps a profile
  to `region + ":" + filename[:-5]`, checks exact/casefold uniqueness and maps
  imported bytes before its separate save.
- Durable `_descriptor` already binds drafts to the raw digest. Non-durable
  synthetic `_descriptor` instead hashes normalized parsed JSON. Acquisition
  returns its typed release, not a complete manifest. These cannot be silently
  treated as interchangeable release authorities.
- `stage()` captures `_account_revision()` itself. Calling it after a separate
  saved-account read could encrypt old credentials under a newly captured config
  revision. That delegation is forbidden for reuse: no check-and-refresh gap.
- Existing protected POST `/api/provider-setup` has strict operation fields,
  session owner, origin/CSRF and live `authorized()` checks. `sample` already
  requires `consent is True`; completion is a different explicit operation.
  Root/assets are503 for durable/acquisition adapters; those gates stay.

| Candidate | Decision |
| --- | --- |
| NO_CHANGE | Reject as delivery: repeated entry/endpoint-only read remains; no consumed saved-provider lookup. |
| Lookup helper only | Reject: no protected stage consumer, no revision-to-verifier guarantee. |
| Exact bound sample lookup + protected staged reuse | Select: smallest complete consumed backend improvement using current raw identity/draft/key. |
| Provider-global storage/credential selection | Out of authority: requires heterogeneous-account/ownership/namespace policy and potentially schema/migration/runtime changes. Do not implement. |

### Admitted mode; explicit unsupported cases

Reuse is supported only for the existing trusted Python injection with
`scope="synthetic"`, verifier present, `durable is True`, exact
`type(library) is ProviderLibrary`, and `acquisition is None`. No constructor,
default, catalogue, UI or live-authority switch is added.

Acquisition reuse is **explicitly unsupported for this unit**, even if a local
library happens to exist. Its sample envelope has useful typed identity, but a
new bridge to offered/not-installed samples is not required here. Never fetch a
sample/full release, construct a fake full manifest, or fall back to old-release
credentials to make reuse available.

Non-durable/duck-typed synthetic libraries are also unsupported for reuse:
their existing normalized binding/sample interface does not provide this unit's
single raw-bound durable authority. Existing manually entered stage/sample
behavior in those modes stays unchanged. A real Reader by itself does not turn
durable mode on. These explicit ceilings avoid changing existing `_descriptor`
semantics or adding a second identity field to drafts.

## 3. Canonical identity, mapping and trusted read interface

One lookup key, no provider credential namespace:

```text
(provider_id, provider_manifest_version, raw_manifest_sha256,
 exact_sample_endpoint_id)
```

The stage consumer obtains all four from the **actual current Reader**:
`descriptor(provider_id)`, manifest `profiles[0]`, and the existing profile-to-
endpoint mapping. Provider ID must match the validated descriptor. Use the same
mapping function in reuse and existing durable completion; extract only that
expression if needed, preserving completion's existing validation and results.
Do not derive an endpoint from a URL, request body, digest supplied by HTTP,
catalogue display row, first saved entry or fuzzy provider name.

The mapping is exactly `f"{profile['region']}:{profile['filename'][:-5]}"`,
case-sensitive, no prefix, suffix decoration, lowercasing or provider prefix.
The sample must be a validated `.ovpn` row and the derived key must pass existing
endpoint grammar. Detect multiple casefold-equivalent sample endpoint mappings/
saved entries and refuse ambiguity, even if their decrypted values agree.
There must be one exact sample entry, not merely one case-insensitive match.
No imported inventory/download is necessary merely to read a saved sample account;
existing sample byte verification and later completion mapping remain separate.

Proposed trusted Python seam on **existing AccountStore**:

```text
load_provider_sample(
    provider_id, library_version, manifest_sha256, sample_endpoint_id,
    expected_revision=<original whole-config revision>
) -> detached result(configuration_revision, username, password)
```

Names are implementation-local; these input/output semantics are frozen.
Provider/version/digest use existing binding grammar; endpoint uses existing
endpoint grammar; expected revision is the exact whole-file revision. The four
identity inputs are required, not optional selectors. Only the trusted stage
consumer constructs them from Reader. A Python caller's lexical tuple is not
independently certified provenance and does not become an HTTP capability.

Under `accounts.store._lock`, use one canonical `_read`, check its exact content
against `expected_revision`, and validate `_section` with current rules. Require
managed state and precisely one unambiguous exact sample entry whose complete
`provider_binding` equals all three requested identity fields. Missing/unbound,
foreign-provider, version/raw-digest mismatch or ambiguous sample refuses.
Do not search other entries for matching plaintext, any/latest provider match,
old version or apparent success.

Reuse existing key validation/decryption/secret validation; preserve current
full managed-section validation/decryption failure behavior. Select from the
fresh exact-key decrypted map (e.g. detached `list_credentials()[sample_key]`),
**not** `get_credentials` with prefix/wildcard fallback. Return only that pair
and `sha256(the same original content)`; never recapture through `snapshot`.
Different credentials at other otherwise valid endpoints are allowed, but never
become candidates, consistency votes or provider-global defaults. An unknown
provider/sample cannot fall back to another provider or unbound legacy entry.

Result containers are new and contain no references to stored entries or
mutable credential store. Secret fields must be excluded from repr, exceptions,
logs and public serialization. No HTTP secret-return endpoint or automatic
conversion of the result into a response. Drop local references when encrypted
staging is complete; do not claim guaranteed Python string zeroization.
No persistent write, save transaction, rollback token, identity projection,
key generation/rotation or repair is performed by the lookup.

## 4. Protected consumed operation and original revision

Add one explicit operation to the **existing** protected route:

```text
POST /api/provider-setup
{
  "operation": "saved_credentials",
  "provider_id": <requested provider>,
  "expected_revision": <current owner/provider draft revision or "none">,
  "expected_configuration_revision": <whole-config revision>
}
```

This is an additive operation-specific HTTP field, **not a persisted schema
change**. The caller can obtain the nonsecret config revision from existing
authenticated `GET /api/accounts`; no change to that route/projection is needed.
Reject any other fields, including endpoint/digest/version, supplied credentials,
proof, verifier/mode flags or consent on this staging operation. Validate the
config revision's64-lowercase-hex type/shape; do not coerce malformed values.
Existing `expected_revision` is still the draft CAS, not an account revision.

The operation itself is the explicit request to use saved credentials; it
**does not** invoke the verifier, make a connection or grant sample consent.
After successful stage, use the existing `sample` operation with the returned
draft revision and `consent: true`. No combined automatic stage/test/complete,
background retry, added endpoint or user-visible action is needed.

Actual consumer: new bounded `ProviderSetup.stage_saved(...)`, called by this
handler, consuming `AccountStore.load_provider_sample` and directly constructing
the existing encrypted `_Draft`. It must **not call `stage()`**, because `stage`
captures another `_account_revision`. No new credential authority, origin policy,
draft schema or second verification engine.

Required ordering:

1. Keep all existing Host/origin/duplicate-header/query/session/CSRF admission,
   owner hashing and operation-field checks. Unauthenticated/unauthorized calls
   do not reach trusted decryption.
2. For this branch acquire existing `manager.control.lock`; recheck
   `authorized()` and draft revision **after** the await. Use existing lock order:
   control lock then canonical ConfigurationStore RLock. Never await with the
   RLock held. No verifier/network callback under either staging lock.
3. Under the store RLock, reopen real descriptor and check existing draft CAS/
   prune/expiry and all current stage guards: verifier/mode, capacity64, owner/
   provider inflight, global cleanup hold and provider setup hold. An unsupported
   acquisition/fixture mode does not consume its existing draft/proof.
4. Obtain saved sample credentials with exactly the caller-captured original
   `expected_configuration_revision`. Any unrelated config edit, account edit,
   provider identity-only rebinding or malformed/uncertain read refuses; no retry
   with a newer revision. Do not substitute credential-section account_revision.
5. Encrypt that detached pair with the existing AccountStore key and helpers
   into a candidate `_Draft` bound to the raw descriptor digest and **the lookup
   result's same original config revision**. No plaintext in draft. Initial phase
   `sample_required`, no proof, fresh existing draft revision/creation lifetime.
6. Immediately before installation recheck real raw descriptor/sample identity,
   original config CAS, `authorized()`, row/revision identity and all mutable
   stage gates. This recheck may reopen bytes to **compare**, never to adopt a
   new baseline. Current in-process lock guarantees apply; external writer/
   filesystem/key replacement races retain existing limitations.
7. Atomically replace only that `(owner, provider)` draft after all checks pass.
   Invalidate/clear any replaced row's secrets/proof/cancellation authority and
   pop its proof-map entry; do not refresh or mutate its captured config revision
   in place. No other provider/session draft or saved data changes.
8. Return the existing sanitized setup snapshot, no credentials/new secret
   metadata. Recheck delivery authorization and handle response construction
   failure as §5. Existing durable/acquisition root/asset503 gates stay exact.

The explicit operation is a **new staging attempt**. A caller deliberately
supplying a freshly observed config revision may replace its matching old draft,
but every old proof is destroyed and a new consented sample is required.
A stale request cannot silently become such an attempt. After reuse, neither
verify nor complete may replace the captured revision with a newer read.
Existing `_context`, current raw descriptor/draft checks and durable save's
original CAS continue to enforce that boundary.

## 5. Refusal, override, cancellation, expiry and uncertain delivery

No changes to ordinary manual `credentials`, existing sample/result semantics,
cancel/logout/revoke, durable completion or inactive acquisition are authorized,
except the new branch's own staging/delivery cleanup and shared mapping expression.
In particular, a successful lookup/stage is not sample_verified and cannot
create/refresh a previous proof.

| Boundary | Frozen behavior |
| --- | --- |
| Invalid fields/revision type |400 through fixed operation/field error, no secret lookup or new draft. |
| Session/CSRF/origin refusal or auth lost while waiting for control lock |Existing401/403 posture; no new lookup/draft. No cross-owner mutation. |
| Default verifier unavailable |Existing `sample_verifier_unavailable`503; no lookup/encryption/test. |
| Unsupported acquisition/non-durable library mode |Fixed `provider_saved_account_unsupported`409; no download, manufactured manifest or existing acquisition-proof mutation. |
| Stale draft CAS, capacity, inflight, cleanup/provider hold |Existing fixed refusals/statuses; never bypass a hold or replace an active test. Existing `_check` expiry/library invalidation may still occur. |
| Stale original whole-config CAS |409, clear any matching affected draft/proof before it can be reused; never reload to accept the same request. |
| Missing/unbound/foreign/release-mismatched/ambiguous or unreadable/decrypt-failed saved account |Fixed `provider_saved_account_unavailable`503. No fallback/new draft or reflected key/path/exception/detail. Validly addressed existing affected row is invalidated and cleared; do not retain an apparently verified proof after a failed replacement request. |
| Library changed during authorized lookup/encryption |Fixed existing library/account-changed refusal; clear affected draft/proof; no installed candidate and no automatic retry. |
| Encryption/late authorization/snapshot or response-construction uncertainty after candidate preparation |Clear the new/affected row's encrypted fields and proof, rotate revision, set cancelled; fixed `provider_saved_account_unconfirmed`503, or existing401 for ended auth. No success and no retained consumable draft. |
| Successful explicit manual or saved override |New draft/attempt, old cancellation set and proof cleared; manual behavior otherwise unchanged. New saved stage always requires a new explicit sample consent. |
| Cancel/logout/session revoke/expiry |Existing cancellation/invalidation mechanisms clear saved-reuse draft secrets and proof just like entered credentials. Draft600s/proof300s policy unchanged. No account deletion or write. |
| Verifier uncertain cleanup/late result |Existing typed result/attempt/auth/cancellation/raw-binding/config checks and cleanup hold remain; reuse never clears holds or fabricates success. |

For new invalidation caused by reuse, use existing `_invalidate` with a bounded
phase (`account_state_changed` for stale config; `saved_account_unavailable` or
`saved_account_unconfirmed` otherwise) and remove any matching proof. Do not
invent expiry refresh, persisted uncertainty state or a cleanup hold where no
verifier/resource was started. Preexisting cleanup/setup holds remain sticky.
An invalid/stale/unauthorized request cannot target somebody else's new row;
cleanup acts on the captured matching row identity, not an unchecked provider
name after a concurrent replacement.

No account write occurs during saved stage or sample verification: configuration,
key, saved ciphertext, other accounts and library bytes remain unchanged.
An operator's **separate existing `complete`** still has its existing explicit
durable exact-endpoint save semantics, including its selected endpoint fanout
and independent mapping/proof/uncertainty guards. This contract neither invokes
it automatically nor changes that existing policy. Sample reuse does not assert
that heterogeneous other endpoints use the sample's account or are verified.
Provider-global consistency/updates or a different completion policy require
separate authority, not a fallback inside this reader.

## 6. Proposed future source/test boundary — not permission to start now

After explicit post-integration integrator handoff, smallest complete BUILD:

- `src/nexus/management/accounts.py` and `nexus/management/accounts.py`:
  trusted exact provider/sample lookup and secret-safe detached return only.
  Do not change `save`, stored schema, snapshot or root load-credentials policy.
- `src/nexus/management/provider_setup.py` and mirror: consumed `stage_saved`,
  existing `_Draft` encryption/captured revision, own cleanup and minimal shared
  profile-to-endpoint expression. Preserve existing verification/completion/
  acquisition behavior and raw-vs-normalized `_descriptor` contracts.
- `src/nexus/management/server.py` and mirror: strict new operation branch,
  existing control lock/post-await authorization and branch-local delivery
  cleanup. No route/auth/control-plane redesign or UI/default activation.
- NEW `tests/test_provider_saved_account_reuse.py`: actual trusted-store and
  protected-route/real synthetic verifier controls using generated owned files.
- NEW BUILD receipt/evidence, separately authorized. No edits to this frozen
  contract, prior validation/sealed records, indices/registers/status.

All other files read-only, especially configuration, library/reader/acquisition,
runtime credentials/wildcards, keys/default catalogue, UI/assets, packaging and
existing tests. If a fix needs those files or changes persistence/defaults,
stop the affected scope and return the concrete requirement; no inferred
permission from a product goal. Maintain exact byte-equal source mirrors.

## 7. Frozen non-compensatory validation oracles

All below are **NOT_RUN** in this phase. Future independent validation must bind
the exact committed candidate after BUILD, not these contract/source observations.

| ID | Required future observation |
| --- | --- |
| SAR01 Consumed saved account |Persist synthetic alpha/beta via canonical AccountStore; reconstruct stores. Actual authenticated saved_credentials POST obtains the sample's credentials through the new lookup, then existing consented sample POST passes that exact pair/profile/provider/original revision to the existing typed synthetic verifier. No HTTP username/password input or helper-only proof. |
| SAR02 Reader/release identity |Use actual filesystem ProviderLibrary with deliberately noncanonical raw manifest bytes. Derive first validated sample and exact mapping; normalized-JSON digest, aggregate catalogue version, HTTP endpoint/digest/version injection, changed raw bytes/reordering/version/foreign provider refuse. No forged manifest/duck-typed Reader acceptance. |
| SAR03 Sample/provider isolation |Unknown/missing/unbound sample, exact endpoint owned by beta, release mismatch, duplicate/case-alias sample credentials refuse with no fallback. Distinct valid credentials at alpha's other endpoints remain unchanged and do not block/select/replace the sample pair merely for being heterogeneous. No all-provider credential aggregation. |
| SAR04 Captured CAS |Lookup return uses hash of the same locked original content. Spy verifier/draft and later attempted durable-save CAS: original revision only. Inject unrelated config, credential and identity-only changes before lookup, between read/encryption/install, after stage and during sample; zero silent refresh/retry. Changed ciphertext with identical plaintext still conflicts. A distinct explicit restage using a new caller revision creates a new attempt/proof requirement, not continuation. |
| SAR05 Locks/authorization |Actual protected handler obtains control lock; suspend it, expire/revoke auth, cancel/change draft or add hold while waiting, then release. Post-await checks prevent decryption/install. Canonical read/selection/decryption/encryption/install use current RLock, no awaits beneath it. Assert wrong owner/revision and late auth cannot clear a different row. |
| SAR06 Default/unsupported/no activation |Default unavailable verifier and shipped empty catalogue cause no lookup/test/action; acquisition mode refuses even with a local library, without sample/download/transport calls. Non-durable/duck-typed library refuses reuse but old manual flow remains. Durable/acquisition `/` and assets still503; no UI source change. |
| SAR07 No saved writes/secret boundary |Poison accounts.save/_transact/_replace, runtime/control/import/acquisition/probes for saved stage and verification. Synthetic config/key/library and other account ciphertext remain byte-identical. Same canonical Fernet key/helpers encrypt the transient draft, no plaintext/repr/HTTP/log/path/ciphertext/raw document/rollback exposure. Returned trusted result detached. Existing `_read` trust invalidation is not misreported as whole-process purity. |
| SAR08 Holds/replacement/proof reset |Sample-required, failed and previously verified matching drafts can be explicitly replaced only under current gates. Old secret fields/cancellation/proof are cleared; fresh draft revision, original lookup CAS, no proof/can_complete until consented sample succeeds. Inflight/global cleanup/provider hold/capacity refuse with no unintended replacement. |
| SAR09 Uncertain read/delivery |Wrong/missing key, malformed/foreign/duplicate managed schema, corrupt ciphertext, lookup/encryption/readback/snapshot/response failure and ended delivery auth produce fixed refusal with no usable new draft/proof, no raw failure reflection and no saved writes. Matching old proof is invalidated where §5 requires; no false rollback/cleanup claim or new persisted hold. |
| SAR10 Lifecycle/result parity |Cancel/logout/revoke/600s draft expiry and existing300s proof expiry fences apply. Consent false/missing, stale/wrong attempt, typed credential/network/tunnel/profile failure, unclean/exception/cancel/late result never promote. Saved reuse cannot refresh a historical success or bypass existing `_context`/completion final fences. |
| SAR11 Legacy/API preservation |Root accounts request/projection field sets unchanged; provider_binding still not accepted from its HTTP save. Old unbound/managed/legacy/key behavior, load_credentials prefix/wildcard runtime semantics, selected/unselected ciphertext, service endpoint membership/defaults/retention all unchanged. No new provider credential keys or namespace. |
| SAR12 Exact consumer/security/mirrors |No-login/forged session/CSRF/Host/origin/query/duplicate header/extra field negatives use real handler, exact sanitized response/status and no-store/security headers. GET/status alone never stages/retrieves secrets or tests. All changed mirrors byte-equal; existing complete/acquisition proof/lock/503 tests stay strict. |

Suggested one bounded execution round after source release: inspect generated
fixtures and safe-harness side effects, fresh affected baseline of existing
account/setup/durable/HTTP closure, then coherent candidate with new tests and
unchanged applicable originals. Supported interpreter and
`scripts/safe_pytest.py`, packaged `src/nexus`, canonical plugin/guard settings.
Add only immediately affected obligations/security nodes; no acquisition or
full-integration campaign repetition merely because its module was read.
Use acquisition refusal poison controls without running transport/lifecycle.
Existing library raw-descriptor tests may be carried if no Reader changes; new
raw-identity seam cases must actually execute.

Preserve exact collected/pass/fail population, native exits/guard/events, source/
dependency hashes, original revisions and discriminating call counts without
publishing secrets. Compare NO_CHANGE and actual outputs; earliest-cause repair,
no weakened oracle or automatic fixture retry. Independent committed review,
installed/browser/human/live/all-PAB acceptance remain separate.

## 8. Exit and remaining authority

No unresolved permission decision is required for **this exact durable backend
sample-only candidate**: current AccountStore/Reader/draft/lock/handler seams
suffice without new persisted policy. Adding the operation/strict config-CAS
field is a proposed future source delta, not current execution permission.
Acquisition/fixture-mode support and provider-global account selection are
explicitly not delivered, rather than silently using a weak identity.

Only this new contract was written. No tests/source edits/worktree/commits/push,
real credentials/keys/private logs, network/UI/live/Docker/worker/occupancy work.
No new product acceptance closed; actual cost/comparative savings UNKNOWN.
Proceed only after full integration completes and integrator supplies explicit
bounded BUILD authority and exact source handoff; do not start source work while
`23c6a619` integration is in flight.
