# Account change review — independent contract review

Date: 2026-12-11. **CONTRACT ONLY; all implementation/replay oracles NOT_RUN.**

**Disposition: NOT_AGREED — one material consumption-order contradiction
(D1) requires a narrow contract clarification.** The desired-only workflow is
otherwise feasible within the proposed accounts/server boundary. No request for
live authority, architecture redesign or broader qualification is necessary.
BUILD remains gated on integration, explicit ownership and contract agreement.

## 1. Independence, custody and scope

Exact dispatch/HEAD readback:
`a20e41933d9e51cd605a3a866fd6d5fe635892b2`.
The integrator identifies source unchanged from `0eade752`; the inspected source
blobs below also match the committed producer contract's source table.
No integration outcome is inferred. No test collection or execution.

This is a separate same-model reviewer role from the account-review contract
producer. This reviewer previously authored the **adoption architecture**
proposal, not this account-review contract. That earlier architecture is not an
input/dependency or authority to alter this workflow. Independence here is
contract/source review, not independent execution, model diversity or acceptance.

Only this NEW document is written. Source, tests, old records, status/register and
the concurrently running integration remain untouched. No commits/push, network,
UI/browser, real state/credentials, Docker, workers, occupancy or live actions.
Existing AGENTS/goal/unit constraints and native-method limitations carry.

Immutable Git blobs at dispatch:

| Input | Blob |
| --- | --- |
| `docs/web-control-centre/account-change-review-contract-20261211.md` | `115b996fe0e707208d403f9aebd1d03c3097c2cf` |
| `src/nexus/management/accounts.py` | `8b3adc65a140debc4833c2f4baa7b026c4d7dba6` |
| `src/nexus/management/server.py` | `74458ff6ecd2bece2850828f9c1242408ef6211d` |
| `src/nexus/management/configuration.py` | `5eec75d414f9c4a7cb3901c7ca263a41f2f6e560` |
| `src/nexus/management/history_recovery.py` | `27d1f939e49c1328d2734e8fb1fe0187f37692c5` |
| `src/nexus/management/archive_custody.py` | `7697a275bdfeb3e74258b1b11d8dc3105dd69195` |
| `src/nexus/utilities/profile_inventory.py` | `359ee8b7a85f16aae5625ae7270853970bbe0472` |

Necessary product input: UX specification §§3/4, especially desired credential
change with affected-service review, canonical persistence and no unauthorized
live change; protected-product mapping P10–P16 explicitly distinguishes saved
state from complete verification/recovery. No historical full-map audit repeated.

## 2. D1 — scope drift before or after token consumption

Producer contract §6 Confirm step2 (`267–270`) requires checking **scope** before
take and says wrong owner/token/**scope** returns409 review-required without
clearing another plan. Step3 then clears the matching slot. But §7 (`342`) says
stale config or **inventory/scope/impact drift** returns409 review-changed with
the matching confirm **consumed**. Step4 also lists exact scope as a post-take
condition. The current delegation explicitly requires consumption before
scope-drift validation.

Discriminating counterexample, not executed: one live slot, valid original
owner/session/purpose/token; after preview, the same account object's canonical
key/profile-root/config scope changes. A valid confirm arrives.

- The pre-take scope branch can return review-required while leaving the slot.
- The scope-drift branch must take the slot, return review-changed and reject
  replay. Both require zero saves but disagree about one-use authority.

This is not merely different error wording: a scoped failed attempt can leave a
reusable capability in one interpretation. It cannot be resolved by quietly
choosing whichever order BUILD implements.

**Minimal proposed clarification for producer/integrator agreement:**

1. Admission and owner/session/purpose/token matching identify whether a caller
   may take this account-owned slot. Wrong token/owner/session or an unrelated
   account object's slot cannot erase someone else's plan.
2. Once that matching live authority is identified, take/clear the slot **before**
   acknowledgement, secret, clock, original CAS, canonical scope, inventory or
   impact validation.
3. A change to the *captured plan's current canonical scope* is post-take drift:
  409 `account_review_changed`, consumed, zero save, new review required.
4. Authorization/session changes before take still deny authority and save;
   logout/revocation cleanup follows the existing owned lifecycle. Do not weaken
   session matching to make a revoked caller consume or save.

This review does not amend the producer's committed contract. A versioned narrow
clarification agreeing that distinction suffices; no new framework or broad
contract rewrite is requested. D1 is the only material blocking contradiction
identified in this review.

## 3. Reconciled source semantics and bounded interpretations

### Canonical persistence and provider-binding wording

`accounts.py:198–268` supports the proposal: exact selected endpoint upsert,
omitted binding retains existing selected per-entry metadata, selected unbound
entries remain unbound, and unselected ciphertext/metadata survive unchanged.
Selected entries are newly encrypted using the existing instance key and helpers.
The whole-file CAS, not account-section revision, is the canonical guard.

Preserving provider binding is safe **as metadata preservation**, with the exact
preview wording “preserve_metadata_without_reverification.” No trusted release
mapping, acquisition proof or provider-global credential inference is supplied
by these routes. Static inventory proves selected IDs/static evidence only.
Do not claim that credential replacement reverified a provider or that all
services selecting an endpoint actually use the saved pair. Whole-config/account
revision changes invalidate old proof freshness; metadata is not such proof.

Explicitly choosing endpoints from different providers means the operator
authorizes the same new pair for each selected endpoint. That is the declared
effect, not a new global-account policy. Reject inventing an additional
provider-equality rule or stripping bindings to make this workflow appear safer.

### Exact impact and complete inventory

`ConfigurationStore._snapshot(content, document)` validates saved explicit
memberships from the same bytes without returning credentials. Compute exact set
intersections once per saved service; no runtime, location or wildcard expansion.
Always retain legacy/runtime impact unknown, including empty match lists.

`manager.provider_inventory()` constructs a fresh internal registry/inventory
with managed-auth policy. Fingerprint the full detached sorted population,
including endpoint/region/status/profile/evidence/credential-requirement facts.
Profile evidence already binds parser policy/limits/dependency hashes/reasons.
No need to copy raw profile bytes into the plan. Exclude `checked_at` and
connectivity observations; a later timestamp alone must pass, whereas unselected
addition/removal/evidence change must fail. This conservative full-inventory
scope is explicit in the contract, not an accidental test overreach.

### Token, expiry and request phases

One local immutable account-owned slot is justified; no generic registry,
HistoryRecovery instance, token persistence or extra key dependency.
HistoryRecovery/ArchiveCustody supply conventions, not a reusable service:
their current take routines clear even before some matching checks, whereas
this new account workflow deliberately preserves unrelated owners' plans.
Do not change those older workflows or copy their take order blindly.

Review lifetime is **exactly60 seconds**, not120 or the archive export's300:
finite numeric creation/current monotonic ticks, exact numeric types excluding
bool, valid only at `0 <= now-created < 60`. No timer or GET-based extension.
At age60, negative age, NaN/infinity or invalid clock type: no save and matching
attempt consumed under the agreed ordering. Preview must refuse an invalid
creation tick rather than install an immortal plan.

Strict JSON/object/exact-key/token-syntax admission precedes matching/take.
For a correctly shaped matching confirm, acknowledgement value/type and secret
value/type validation occur **after take**; false/1/string acknowledgement and
empty/invalid secret values cannot leave a reusable token. A missing/extra field
is shape failure, not an acknowledgement-value attempt. Do not prevalidate
credential values in a way that defeats the explicit consumed-attempt rule.

### HTTP, session, cancel and result privacy

Existing `_json()` returns plain HTTP errors for some parse/media cases. New
route-local handling must implement the new workflow's fixed400 JSON
`error/reason` contract where specified, while retaining existing415/413
conventions and shared middleware errors. Do not alter `_json` defaults or old
PUT to obtain that result. Nonidentity encoding is a new-route refusal, not
permission to change all management requests.

Owner is derived from actual session capability, never request body. Bind
session expiry/CSRF fingerprint and recheck live authority after body await,
after control wait and before publication/save/delivery. A still-present session
digest alone is insufficient after expiry, rotation or revocation.
Cancel remains authenticated/CSRF-protected and owner/token-bound; may retire
an expired **review**, not bypass expired login authority. It reads no profile/
config merely to cancel. Cancel after take returns409, never rollback.

Success uses precisely existing `account_metadata`, which omits provider-binding
details and private fields. Results and errors belong only to the authorized
caller; after possible save and lost delivery authority do not return saved
success merely because persistence succeeded.

### Guard and uncertainty boundary

“Final guard” is immediately before **invoking canonical save**, after review's
costly static/key validation. Once save is called, its existing internal key/
encryption/CAS/replacement/readback work is the invoked-save uncertainty domain.
This contract does not insert a new callback into unchanged canonical encryption
or promise observation of an external writer at every internal instruction.

Before save is called: failed authority => zero calls, preserved persistence.
After save is called: exception/readback/serialization/late-auth/cancellation
=> consumed, unconfirmed/no delivery, never automatic retry or false rollback.
An unchanged file observed after one injected failure cannot justify claiming
all invoked-save errors are precommit. Existing GET can reconcile metadata,
not prove submitted plaintext or live credential use.

## 4. Frozen independent critical semantic oracles

All rows **NOT_RUN**. These are mandatory observable effects, not acceptance
claims, new test infrastructure or permission to implement during integration.

| ID | Required discriminating observation |
| --- | --- |
| ACR-I01 consumed route | Actual authenticated POST preview without secrets returns exact saved intersections; separate POST confirm with only token/ack/new pair calls real canonical save exactly once with original whole-config revision and stored exact endpoints. Then real metadata read/cancel/replay establish result and one-use behavior. A helper result or direct old PUT is not this outcome. |
| ACR-I02 impact truth | Mixed arbitrary subsets, overlapping services, disjoint same-location services and zero explicit matches produce exact stable service/port/intersection sets. Legacy/anonymous/runtime-only usage always unknown. Membership/order/desired/applied claims never mutate; no reconnect/downtime/use inference. |
| ACR-I03 slot admission | Same-owner successful preview supersedes only after validation; failed preview preserves predecessor. Foreign live slot is busy without disclosure. Wrong token/owner/session/shape cannot erase another slot. Publication/delivery cleanup targets captured new plan only. Restart does not recreate plans. |
| ACR-I04 consume first | Matching shaped confirm takes before invalid ack/secret, expiry, CAS/inventory/impact and canonical-scope drift checks. Reject/replay makes zero saves. D1 scope row remains agreement-blocked, not silently waived. Duplicate confirms/cancel-vs-confirm yield at most one save and no secret-holding background job. |
| ACR-I05 exact60 | At creation+less-than60 allow if all else valid; at exactly60 refuse. Finite typed clocks, negative age, invalid creation tick and expiry during costly validation are discriminating controls. Timestamp-only inventory change passes; no renewal on reads or retries. |
| ACR-I06 original CAS/scope | Unrelated service edit, ciphertext-only config change, key/config/profile-root identity change and current revision substitution all refuse without save/refresh. Observe actual original argument at canonical boundary, not just a response revision. |
| ACR-I07 full static evidence | Fresh internal managed-auth records; selected unique exact static-valid mapping. Selected missing/blocked/alias and dependency/policy/hash change refuse. Unselected addition/removal/evidence drift also invalidates full snapshot; detached records cannot mutate the plan retroactively. No public configured flags or live probe used as authority. |
| ACR-I08 authorization timing | Auth/session/CSRF/task/transport changes after parse, during control wait and during review validation prevent save; changes before preview publication prevent a usable delivered plan. Logout/revoke clear only applicable account slot, preserving another owner's slot and unrelated workflow authorities. |
| ACR-I09 encryption/bindings | Generated selected bound/unbound/multiple-provider entries decrypt to the one supplied pair via canonical key; selected existing binding metadata exact, unselected ciphertext/metadata exact. Key bytes/path/schema, services and profiles preserved. Omitted binding at save observed; no fabricated proof or global credentials. Same-plaintext entry still reencrypts/changes revision. |
| ACR-I10 uncertainty | Distinguish zero-call pre-save refusal from invoked-save failures before/after actual replace, readback failure and post-save serialization/auth failure. Token stays consumed; no rollback/retry. Actual persisted facts recorded without claiming intended plaintext from metadata or returning success to a revoked caller. |
| ACR-I11 privacy/admission/cancel | Reject preview secret fields, extra/duplicate keys, nonfinite JSON, bad token/revision/endpoint types and new-route encoding/media/size violations with specified safe outcomes. Shared Host/origin/CSRF/query/header/client posture stays exact. No pair/ciphertext/key/path/raw config/rollback or secret-derived comparison in plan/repr/errors/telemetry. Cancel requires current session and exact owner/token; no config/profile reads and no undo after take. |
| ACR-I12 compatibility/no effects | Existing GET/PUT semantics, canonical save/load/encryption/provider binding and other preview workflows unchanged. Poison runtime/reconnect/qualification/import/history/event/task/probe dependencies; preview/cancel write no persistence, confirm only canonical selected-account config. Mirrors/custody exact; no UI/installed/live acceptance from HTTP fixture evidence. |

Future fault injection must observe actual call count, token disposition, response
and protected state, not equate a particular HTTP status with preservation.
Late checks are tested at the review/canonical-call seam; failures injected
*inside invoked save* use ACR-I10, not a new zero-write guarantee.

## 5. Minimal future closure and current exit

Resolve D1 with a narrow versioned clarification and resume this same independent
contract review. All other reconciliations above are feasible source-bound
interpretations, not producer source acceptance. No broader audit/owner-unblock
or full-integration rerun is requested.

After agreement, integration result and explicit source handoff: inspect only the
authorized changed accounts/server composition and generated fixture side effects.
One affected baseline/candidate round plus exact-commit independent closure should
combine actual protected route journey, discriminating one-use/authority/uncertainty
seams and old accounts HTTP/preservation compatibility. Reuse canonical safe
harness, supported interpreter/plugins and existing synthetic account/profile
fixtures. No tests are collected here; no historical test count is reused as a
fresh result. Do not edit or commandeer existing review/test files owned elsewhere.

Keep proposed source boundary to accounts/server mirrors + authorized new test/
receipt/evidence. Configuration projection already suffices; do not change its
schema/identity/transaction behavior. No generic preview framework, source-pinning
refresh, provider-global policy, operational setup or per-case publication.
Any original failed run and one permitted fixture correction remain attributable;
do not weaken semantic oracles to close the lane.

**Exit: exact contradiction D1, otherwise feasible bounded contract.**
No BUILD, tests or acceptance performed. Native-method, installed/UI/human/live,
publication and integrated acceptance gates remain separate. Only this new review
document changed; actual cost/savings unknown.

---

## 6. Versioned agreement — D1 resolved

**Current disposition: AGREED_READY_FOR_BUILD**, subject to explicit integrator
source ownership. The initial NOT_AGREED disposition/counterexample above is
preserved as historical review evidence, not an outstanding contradiction.

Read the committed
`account-change-review-contract-clarification-20261211.md` at
`a0ab3725295ec01c29db82f2c58e9dac59c84742`; local path commit readback matches.
The original contract at `a20e4193` remains unchanged.

The addendum explicitly separates authenticated slot matching from canonical
scope validation: admission/body/control wait and renewed authorization precede
matching purpose/owner/session/token under the RLock; take/clear then precedes
acknowledgement, secret, expiry, scope, original revision, inventory and impact
validation. Canonical scope drift therefore consumes the matching attempt,
returns409 `account_review_changed` and makes zero saves. Wrong owner/session/
token, absent slot or mismatched purpose cannot consume another review.
No fallback authority, refreshed scope/CAS, client selector or retry is granted.
Final pre-save guards and invoked-save uncertainty remain unchanged.

This resolves D1 exactly. ACR-I04's agreement-blocked scope row is now frozen to
that post-take consumed-drift outcome; all other independent semantic oracles
and the minimal future closure in §§3–5 remain unchanged and **NOT_RUN**.
No remaining material contract gap is identified. No cosmetic review loop or
additional scope is requested.

Integrator reports the integration replay freeze released after the retained
`0eade752` result:7 failed/4466 passed/8 skipped/4 deselected, same failed set.
This is supplied context, not this reviewer's execution or a passing integration
claim, and grants no H12 repair/old-record rewrite authority.

Agreement covers the original contract **plus this committed clarification**,
not implemented source or product acceptance. No tests/collection, source,
other records, status/register, commits/push, network/UI/live credentials,
Docker/workers/occupancy actions were performed. Only this validation document
was appended; same-model independent contract-review ceiling is unchanged.
