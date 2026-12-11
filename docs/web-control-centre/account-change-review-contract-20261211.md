# Account change review — additive desired-only preview/confirm contract

**READY FOR BOUNDED BUILD after integration, independent contract agreement and
explicit source ownership. CONTRACT ONLY NOW.** The outcome is an actual
protected preview→confirmed canonical credential save, not an unused impact helper,
new setting, runtime apply or complete credential-verification journey.

## 1. Authority and exact source recovery

Input HEAD `d5d2552f0652e4a36084e76eeaf0ac225c9f3105`; source frozen during
LQ validation/planned integration. Existing untracked LQ validation evidence is
owned elsewhere and remains untouched.

Read AGENTS/goal, latest current-status LOG-Q landing/remaining ceilings, product
`docs/web-control-centre-v02.md`18,22 and
`evidence/terminal-reconciliation-20261211/protected-product.md`40. Existing direct
accounts save is useful persistence, not reviewed affected-service delivery.
No broad gap-map/historical audit or source/test execution repeated.

| Packaged path under `src/nexus/` | Input Git blob |
| --- | --- |
| `management/accounts.py` | `8b3adc65a140debc4833c2f4baa7b026c4d7dba6` |
| `management/server.py` | `74458ff6ecd2bece2850828f9c1242408ef6211d` |
| `management/configuration.py` | `5eec75d414f9c4a7cb3901c7ca263a41f2f6e560` |
| `management/history_recovery.py` | `27d1f939e49c1328d2734e8fb1fe0187f37692c5` |
| `management/archive_custody.py` | `7697a275bdfeb3e74258b1b11d8dc3105dd69195` |
| `management/service_control.py` | `f270ffe88a9b07cacf078ab4e1bec4fec2143553` |
| `utilities/profile_inventory.py` | `359ee8b7a85f16aae5625ae7270853970bbe0472` |

Source observations:

- Existing PUT `/api/accounts` validates its four-field body, waits for control
  lock, checks endpoint presence through inventory and calls AccountStore.save.
  It does not preview saved-service impact. Preserve this handler and its request/
  response/admission behavior exactly; do not silently strengthen its old scope.
- AccountStore.save uses whole-config CAS/shared RLock/canonical transaction,
  existing instance key/helpers and exact selected endpoint upserts. Omitted
  provider_binding preserves selected existing binding metadata. Unselected
  ciphertext/metadata remain unchanged; selected endpoints all receive the
  supplied new pair. Legacy-unmanaged state cannot be implicitly migrated.
- `_snapshot(content, document)` already supplies validated explicit saved
  service membership without credentials. No new config schema/projection API
  is needed to compute exact membership intersections from the same read.
- Internal `manager.provider_inventory()` returns fresh ProfileQualification
  evidence (including content/dependency fingerprints, managed-auth policy).
  Public `inventory()` lacks that complete evidence; do not bind the plan to
  display/configured flags or cached runtime state.
- Existing HistoryRecovery/ArchiveCustody previews have opaque random tokens,
  session binding,60s monotonic review expiry and consumed local plans. They are
  separate workflow-local authorities, not one generic token-store API.
  ServiceControl's deterministic impact hash is not expiring/one-use authority.

## 2. Choice and preview authority reuse

| Alternative | Decision |
| --- | --- |
| NO_CHANGE | No reviewed impact before credential persistence; fails this backend outcome. |
| Detached impact helper | Reject: cannot authorize/consume the reviewed exact save through HTTP. |
| Change existing PUT to require preview | Reject: incompatible existing callers/qualified behavior. |
| Add preview/confirm/cancel on existing accounts authority | Select: minimal complete optional reviewed path, same canonical save and serialization. |
| Generic token service/settings/provider-global account | Reject: new framework/authority/policy, unnecessary. |

Reuse the **existing preview authority conventions**, not an unrelated history
plan's live token or storage: one private, nonsecret, pending review slot on the
existing canonical AccountStore, with the same opaque token generation,
constant-time bounded comparison, owner/session binding,60s monotonic expiry and
one-attempt consumption idiom. The slot is the account review itself; no token
registry/map, persistent sidecar, new generic framework or second credential
store. Do not instantiate HistoryRecovery/read its key/history or repurpose its
`_plan` for account changes. Its and ArchiveCustody's code/behavior remain read-only.

This explicitly distinguishes pattern reuse from claiming a nonexistent shared
class was reused. One nonsecret account-owned plan is necessary state for this
outcome; a stateless hash cannot enforce failed-attempt one-use. No standalone
token-store abstraction is authorized.

The slot contains only immutable:

```text
purpose = account-change-review/v1
opaque preview token (hidden repr)
owner digest of existing session capability
session authority fingerprint (expiry + CSRF digest, no raw capability/CSRF)
canonical instance/account/store/profile-root scope
original whole-config revision
sorted exact selected endpoint tuple
detached saved explicit impact values
detached static inventory fingerprint
created monotonic tick
```

No supplied/new or existing plaintext credentials, ciphertext, key bytes, raw
document, profile bytes, rollback material, runtime objects or callable authority
is retained in the plan. No secret-derived credential comparison/hash in it.
Creation/expiry do not alter config identity trust beyond existing canonical
read effects or create persistence/worker/timer activity.

One active slot per AccountStore, not per-service/provider settings:
same owner may explicitly supersede its previous plan after new preview validation
succeeds; a different owner's live plan yields busy409 without replacement or
token disclosure. Expired slot can be retired lazily under the existing lock.
Malformed/unauthorized preview requests do not cancel a valid plan. Process
restart loses the slot and requires a new review.

## 3. Additive protected routes and literal requests

All new routes use existing session/Host/origin/CSRF/query/duplicate-header/client
scope and body-size rules. No new public route, cookie authority, operation
attestation bypass, management-event append, setting or role policy.
Use existing strict unique-object `_json(..., strict_constants=True)`.
Reject nonidentity encoding; keep existing16KiB cap and media/size conventions.

### POST `/api/accounts/preview`

Exactly:

```json
{"expected_revision":"<original whole-config revision>","endpoint_ids":["<exact endpoint ID>"]}
```

Revision must be plain64-lowercase-hex string. Endpoint list must be plain list
of1..128 distinct plain strings passing existing explicit endpoint grammar.
No prefix/wildcard, whitespace/case normalization, provider selector or implicit
expansion. Sort only for canonical **set** representation; input order carries
no overwrite policy. Reject casefold-ambiguous selected/inventory matches rather
than guessing identity. Missing/null/extra/type/duplicate JSON fields refuse.
In particular username/password are forbidden on preview, not ignored.

### POST `/api/accounts/confirm`

Exactly:

```json
{"preview_token":"<opaque token>","acknowledge":true,"username":"<new service username>","password":"<new service password>"}
```

No endpoint/revision/scope/inventory/binding/impact supplied by confirmation:
those are server-owned immutable plan facts. Acknowledgement must be exact True,
never truthiness. New fields follow unchanged AccountStore secret validation:
nonempty strings<=1024, no CR/LF/NUL; no stripping or coercion. New pair is used
only by this request and canonical encrypted save, never added to the plan,
echoed/hashed into a response/log or retained for retry.

### POST `/api/accounts/cancel`

Exactly `{"preview_token":"<opaque token>"}`. A valid matching owner/token cancels
only its account plan; returns200 `{"cancelled":true,"runtime_applied":false}`.
May clear an expired matching slot without needing profile/config reads.
Missing/wrong token/owner does not clear a different live plan.
No GET is added to expose/renew plans; existing GET/PUT accounts remain exact.

## 4. Truthful preview, impact and binding semantics

Under canonical serialization, obtain exact content/document through the existing
ConfigurationStore, check the caller's original whole-config CAS, validate saved
services and AccountStore state with existing rules. No new credentials are
available/accepted yet; canonical old-account/key validation may decrypt old
entries transiently through existing helpers, never into plan/response.

From the same saved document, report each named **explicit** saved service whose
exact endpoint membership intersects the selected set. Include its stable
service ID, port and exact intersecting selected endpoint IDs, sorted
deterministically. Every match appears once. No region heuristic, inferred
provider membership, runtime redistribution graph, applied claim or credential
fallback can stand in for saved explicit membership.

This means “saved services selecting these endpoints”, **not** proof that each
service currently uses these credentials, is active, needs reconnect, or will
have downtime. Legacy region/wildcard/anonymous services and runtime-only users
are not certified unaffected. Always disclose their impact as unknown; an empty
explicit-match list is not an unaffected installation.

Preview200 exact shape:

```text
{
  "contract": "nexus.account-change-review/1",
  "preview_token": <opaque bounded token>,
  "expires_in": 60,
  "configuration_revision": <original caller revision>,
  "endpoint_ids": [<sorted exact selected endpoints>],
  "affected_saved_services": [
    {"service_id": <saved ID>, "port": <saved port>,
     "selected_endpoint_ids": [<exact intersection>]}
  ],
  "impact_scope": "saved_explicit_membership_only",
  "legacy_region_impact": "unknown",
  "runtime_impact": "unknown",
  "credential_use": "not_inferred_from_membership",
  "effect": "replace_selected_saved_credentials_only",
  "provider_binding_effect": "preserve_metadata_without_reverification",
  "live_verification": "not_run",
  "runtime_applied": false
}
```

No existing usernames, secret presence/contents comparison, private paths,
ciphertext, source hashes, key/rollback bytes or provider release proof.
The operator reviews that **one supplied pair will replace credentials at every
selected endpoint**, even if their old pairs/providers differ. No provider-global
account is inferred or other endpoint enlisted.

**Binding decision (based on actual save source):**

- New reviewed save calls existing AccountStore.save with binding **omitted**.
  Existing selected provider_binding metadata is retained exactly; selected
  unbound entries remain unbound. Unselected entries/ciphertext/metadata remain.
- No bindings are stripped/cleared by this unit. No new provider_binding can be
  supplied over these routes. Metadata preservation is not exact-release,
  acquisition, login/sample or all-endpoint verification.
- Re-encryption changes account/config revision even if the operator entered the
  same plaintext. Existing proof consumers must continue applying their original
  whole-config/account freshness checks. Do not mint/refresh proof, proactively
  rewrite provider drafts or claim that preserving metadata preserves proof.
- Runtime prefix/wildcard consumption and old manual/provider save semantics
  stay unchanged. No migration, namespace/key/default/retention change.

## 5. Inventory and scope binding

Use fresh internal ProfileQualification inventory from the canonical installed
profile root with the existing managed-auth static policy. No client records,
cached public inventory or credential-configured flag as authority.
Every selected endpoint requires exactly one exact/case-unambiguous record and
`static_valid`. Missing/blocked/unsafe/uncertain selected scope refuses preview
and confirmation, not a preview of silently reduced targets.

Bind the plan to the complete detached canonical inventory identity: sorted
endpoint IDs/regions/status, profile/evidence fingerprints and credential
requirement, plus canonical scope. Exclude observation timestamps such as
checked_at (fresh reinspection must not automatically invalidate identical
evidence), live-connectivity assertions and mutable record references.
Unselected blocked entries may remain; they are not candidate credentials.
Any inventory membership/evidence change requires new review, including an
unselected addition: the plan's qualified snapshot is immutable, not refreshed
to a newer population at confirmation.

The internal scope binds this AccountStore/ConfigurationStore and canonical
config/key/profile-root identities; no HTTP path/key/root override. Revalidate
current scope and safe static evidence before save. Existing profile inspection/
external-file-writer/undetected-ABA limits remain; no atomic multi-file or live
qualification guarantee is inferred from two equal inspections.

## 6. Exact locking, take/confirm and uncertainty boundaries

Both preview/confirm enter existing `manager.control.lock` after parsing, then
AccountStore's existing path-scoped RLock. Recheck current authorization/session
fingerprint and caller/transport immediately **after** the control-lock await.
All account methods are synchronous: no await under RLock, no new task/thread/
timer/instance lock or runtime action. Existing canonical serialization applies,
not a second transaction mechanism.

### Preview

Check owner/scope/slot policy, original CAS and supported canonical account state;
capture saved impact and fresh internal inventory under this serialization.
Reopen original CAS/scope/static inventory and auth at the final publication
boundary. Failure never substitutes new revision/evidence or silently retries.
Only after successful checks install the immutable nonsecret plan.
Return its safe projection; response construction/late authority failure clears
only this captured new plan, never a later plan. Preview writes no config/key/
profiles/accounts and does not produce runtime/sample qualification.

### Confirm

1. Shared middleware and strict JSON shape/token bounds apply first; malformed
   unrelated requests do not consume another owner's plan.
2. After control-lock wait, check authorization/session/scope. Under RLock match
   owner/session/purpose/token to the one pending slot, constant-time bounded
   token comparison. Wrong owner/token/scope returns review-required409 without
   clearing another plan.
3. **Take the matching plan once**: clear its slot before subsequent validation/
   evidence/save. Token never becomes reusable, including rejected/expired/
   failed confirmation. Validate acknowledgement and new credentials at this
   consumed-attempt boundary; false/type-invalid acknowledgement or invalid
   secret fields produce400 and require a new preview. They cannot trigger save.
4. Require finite monotonic tick and `0 <= now-created <60`, unchanged original
   whole-config revision, exact scope/session and fresh identical canonical
   inventory/static-valid selected set. Recompute explicit saved impact from
   those same current bytes and require equality. No account-section-only CAS,
   current revision adoption, member widening or refreshed expiry.
5. Immediately before calling save, repeat original CAS, inventory/scope/auth/
   task/transport/time checks after any potentially costly static/key validation.
   No await between this boundary and the synchronous canonical save.
6. Call **exactly once** existing `accounts.save(expected_revision=plan.original,
   endpoint_ids=plan.exact_endpoints, username=..., password=...)`, omitting
   provider_binding. This reenters the same RLock and uses existing encryption/
   `_transact`/replacement/rollback-token disposal. It is desired-only.
7. Return safe success metadata only after valid canonical return and final
   delivery authorization. No username/password/plan/raw document/rollback.

Success200:

```text
{
  "contract": "nexus.account-change-review/1",
  "outcome": "saved_desired_only",
  "account_state": <exact existing account_metadata projection>,
  "runtime_applied": false,
  "live_verification": "not_run"
}
```

The same existing metadata GET may reconcile revisions/configured endpoints,
not reveal/compare submitted passwords or certify live behavior. No success
label “applied”, “verified” or provider setup completion.

### Cancellation, concurrent/inflight and delivery

- Two confirms serialize on existing control/store locks. The first matching
  attempt takes the slot; the second sees review-required, never two saves.
  No inflight token map/status worker. While first save is synchronous there is
  no cancellable await or secret-retaining background job.
- Cancellation/revocation while waiting causes zero save; matching owner plan
  can be cleared by the normal logout/revoke lifecycle hook in server. Another
  owner's plan must not be cleared. Natural auth expiry can leave only an inert
  nonsecret slot until lazy expiry; no renewed/changed session fingerprint can
  consume it. Never extend lifetime through GET/auth/read.
- A matching cancel before confirm takes the slot prevents save; cancel after
  confirm has taken it returns required409 and cannot undo an attempted commit.
- Once save is invoked, any ordinary exception/readback/serialization/late-auth
  delivery failure is conservatively **unconfirmed**: replacement may already
  have occurred. Token remains consumed. No retry, rollback, automatic re-save
  or false claim that old bytes survived. Cancellation after that boundary may
  propagate without delivery; document the same unknown outcome.
- An operator may explicitly refresh canonical metadata and request a new
  reviewed attempt, but no client/server automatic retry or hidden revision
  refresh is allowed. Metadata cannot prove the intended plaintext was saved.

## 7. Errors, cleanup and preservation

New workflow errors use fixed bounded ControlError-style JSON
`{"error":<reason>,"reason":<reason>}`, no echoed private values/details:

| Condition | Status/reason and disposition |
| --- | --- |
| Invalid strict JSON/fields/revision/endpoints/token syntax |400 `invalid_account_review_fields`; no new plan/save; do not target unrelated slot. |
| Unsupported media/size/encoding |Existing415/413 media/size convention; nonidentity encoding415; no account write. |
| Shared middleware admission/ended authorization before save |Existing401/403/400 posture, no save. No capability/CSRF reflection or bypass. |
| Other owner's active pending review |409 `account_review_busy`; no overwrite/disclosure. |
| Missing/wrong-owner/wrong-token/used/unknown-purpose plan |409 `account_review_required`; no unrelated plan mutation. |
| Matching expired/nonfinite/negative-age review |409 `account_review_expired`; matching attempt consumed; no save. |
| Stale original config or inventory/scope/impact drift |409 `account_review_changed`; matching confirm consumed; no refresh/save. |
| Selected inventory missing/blocked/ambiguous |409 `account_review_scope_unavailable`; no reduced-scope plan/save. |
| Key/account/read/validation uncertainty before save |503 `account_review_unavailable`; no false empty accounts/impact. Matching consumed confirm stays consumed. |
| Matching confirm acknowledgement/credential invalid |400 `account_review_confirmation_rejected`; consumed, zero save, no reflected secret. |
| Exception or delivery uncertainty once canonical save invoked |503 `account_change_unconfirmed`, or propagated cancellation without response; consumed, no automatic retry. No assumption of rollback. |

Preview failure before installation preserves any valid same-owner predecessor;
after new plan publication/delivery uncertainty, clear only the captured plan
if still current. Expiry prunes only plan state. Invalid unauthenticated requests
cannot clear another owner or create a persistence side effect.

No new audit/log/management-event message or credential fingerprint. Existing
framework request memory may temporarily contain the submitted pair; clear local
references on completion and never store it in preview state or telemetry.
No claim of Python/aiohttp memory zeroization.

## 8. Proposed exact future source boundary

After integration and independent agreement:

- Accounts mirrors: one workflow-local nonsecret immutable pending-review slot
  and bounded preview/take/confirm/cancel methods using the same canonical
  AccountStore/RLock/save. Private impact projection may reuse existing
  ConfigurationStore `_snapshot`/validation. Do not change existing save/load/
  snapshot/legacy/provider-binding/encryption behavior.
- Server mirrors: three protected additive POST handlers, strict fields,
  control-lock/post-await and precommit/delivery checks, existing metadata
  projection, owned-review clearing at logout/revoke. Preserve old PUT and
  middleware policy, all other workflow authorities and no implicit action.
- Configuration mirrors **not expected to change**: current pure `_snapshot`
  suffices. If shared projection is demonstrably impossible without a new
  read-only projection method, return a narrowly reviewed scope amendment before
  writing; no identity/transaction/schema changes inferred.
- NEW `tests/test_account_change_review.py`, NEW BUILD receipt/evidence only.

History/archive/service-control/provider-setup/profile-inventory/runtime/key/
default/catalogue/UI/harness and all old tests/contracts/receipts/status/register/
indices/sealed records remain read-only. No generic preview/token framework,
history-key dependency, persisted review or new settings. Maintain exact mirrors.
This is a proposed source boundary, not permission to work while frozen.

## 9. Independent critical oracles (all NOT_RUN)

- **ACR01 consumed:** real authenticated preview with no credentials → actual
  safe saved-service review → separate confirmed pair → exactly one canonical
  encrypted save. No helper-only assessment, repeated member input at confirm
  or invocation of old PUT as a bypass.
- **ACR02 exact impact:** shared/mixed selected subsets report every saved
  explicit membership intersection, no unselected service by region inference.
  Anonymous/legacy/runtime-only effects remain unknown, even with zero matches.
  Recorded applied claims/static validity do not mean actual credential use.
- **ACR03 immutable authority/CAS:** original caller whole-file revision,
  owner/session/CSRF/expiry/scope, exact endpoint set and fresh inventory survive
  every lock wait. Unrelated config edits, ciphertext-only changes and inventory/
  policy/dependency drift refuse; no rebase, plan mutation or silent refresh.
- **ACR04 one-use/time/concurrency:**60s exclusive expiry, invalid/nonfinite/
  negative clock, same-owner replacement/other-owner busy, wrong tokens,
  double confirm, confirm-vs-cancel, owner revocation and no secret inflight job.
  Observe actual call counts and consumed-slot disposition, not just HTTP200.
- **ACR05 secret boundary:** preview rejects username/password; no old/new pair,
  ciphertext/key/path/rollback/raw config/credential fingerprint in plans,
  projections/errors/logs. New secret validation uses canonical rules; transient
  secret input not retained in plan after400/409/503/cancel.
- **ACR06 binding/heterogeneity:** bound/unbound and multiple-provider selected
  endpoints retain existing per-entry metadata; unselected ciphertext exact.
  Only selected entries receive the new pair, with no global provider default,
  cleared binding, fabricated release/sample proof or runtime membership change.
- **ACR07 static scope:** actual fresh internal inventory, selected static_valid,
  exact/case ambiguity and content/dependency/policy fingerprints, complete
  inventory drift and scope replacement. No cached public flags, live probe or
  unknown==valid. Deliberate external-writer limits not hidden by equal hashes.
- **ACR08 final guard:** inject auth/CSRF/task/transport/expiry/config/inventory
  change after body await/control wait and during costly validation. Observe zero
  saves before authority fails; original CAS exactly at canonical call boundary.
- **ACR09 uncertainty:** pre-save failures preserve prior persistent bytes/key;
  canonical replacement/readback/response/post-save auth failure preserves actual
  commit boundary, consumes token and reports unknown delivery. No false rollback,
  repeat save or claim that metadata proves the intended password.
- **ACR10 compatibility/custody:** old PUT exact fields/body/security behavior
  and canonical save/wildcard/legacy semantics unchanged; new routes preserve
  admission/no-store/security headers and owned logout/revoke clearing only.
  Existing history/archive/service-control previews independent/unchanged.
  Actual source mirrors/import/test identities and sealed evidence preserved.
- **ACR11 no live effects:** poison runtime/control actions, qualification,
  reconnect/import/tasks/history/profile writes/probes/logging. Preview no
  persistent writes; confirm only expected canonical encrypted config change.
  No “apply”, healthy, verified or full guided/UI/deployed acceptance.

Future execution: inspect generated-account/profile fixtures and source effects,
one fresh minimal account/HTTP/save-preservation baseline plus coherent new-review
candidate and independent exact-commit round. Use supported canonical safe harness/
plugins/import custody. Reuse existing account/service membership/preview idioms;
no new framework, full history/archives/acquisition/runtime/log/full-integration
replay just because dependencies were read. Keep original failures/exact
populations/guard/native exits and at most one authorized bounded fixture
correction; repair earliest owned source defect, never weaken the oracle.

## 10. Exit and ceilings

No irreducible provider-global/live policy is needed for this exact desired-only
optional workflow. Existing AccountStore metadata/explicit intent/inventory/save
and preview conventions suffice without a new persisted authority. Review of
the explicit one-slot convention and strict per-phase take/error contract is
required before BUILD, not a claim of existing shared generic token code.

Only this NEW contract is written. No source/tests/old records/status/register,
commits/push/worktree/UI/browser/network/live/real credentials/private source/
Docker/workers/occupancy actions. Current source remains frozen for LQ and
integration; their outcomes are not inferred. Native-method recovery limitations
carry: source-informed contract/counterexamples are not full native certification.
No acceptance closed or measured savings/cost claimed. Next action is independent
contract agreement and post-integration explicit source handoff.
