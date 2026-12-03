# Stage05 follow-up — opt-in canonical same-store incarnation fence

Status: **LOCAL_ONLY producer scoped PASS evidence; stage/integration HOLD**.
Parent `db6c3a89aff000a2b1485217bd43d6e40cab40d9`.
This follows the explicit parent approval of the bounded proposal, not an
inferred authorization. Original candidate2/proposal/receipt remain historical.
No merge/rebase/reset/other-owner edit, push, Docker/live VPN/operator-state/
release/global dependency change. Parent owns full raw source, zoom, Docker,
acceptance and publication. Native/G00/G17/human/full-product holds remain.

## Contract implemented

- One map on the existing canonical ConfigurationStore instance holds only
  stable IDs and opaque UUID tokens; one digest records trusted observation.
  No file schema/tombstone/migration or credential/config bytes in that map.
- Initial opted-in observation mints; ordinary canonical edits and same-store
  AccountStore `_transact` changes retain tokens. Successful canonical remove
  drops a token; create mints a new one even with identical fields/digest.
- Actual edit checks both whole-file CAS and optional original incarnation
  **inside the canonical transaction/lock, before mutation**. Fresh CAS with old
  incarnation receives409 `service_identity_changed`, no write.
- Unchanged-file failed validation/replace/400/409 does not rotate tokens.
  A read that observes unknown external bytes (including default or malformed
  reads) invalidates trust, without minting tokens in a failed transaction.
  Restoring an earlier digest cannot resurrect trust. Projection/successful
  commit later mints fresh tokens. Successful rollback always invalidates
  continuity; it restores bytes, never old token history.
- No invented identity for anonymous legacy listeners. New store/process has
  independent tokens; restart retains existing401/draft-clearing policy.

The additive protocol is deliberately explicit:

```
X-Nexus-Configuration-Protocol: incarnation-v1
```

Only opted-in configuration GET/service POST/PUT use it. GET/response projection
adds `identity_protocol` and `incarnation` for managed stable IDs.
Default `snapshot()` and unversioned HTTP shapes remain exact; direct legacy
calls remain optional-proof expert behavior. PUT requires original
`expected_incarnation`; POST requires explicit null (new identity, not adoption).
Missing/malformed/unsupported declarations reject before mutation; valid foreign/
stale tokens reject distinctly. The proof is not an authentication capability:
session, CSRF, Origin and existing admission checks remain unchanged.

Browser B captures the token immutably. Every new-client native write declares
the protocol and sends the original proof (or explicit creation null).
Missing/unavailable/foreign metadata locks Save; L mismatch, observed deletion
or revision regression is sticky-held, never silently rebound. Explicit discard
then Configure is a genuinely new target/draft, not restoration of old D.
Ordinary edit/account continuity allows explicit B/D/L review and current CAS;
acceptance is still not Save. Tokens are not rendered in the normal/comparison
ledger; exact region/selection/order and old body fields are preserved.

## Second-race base meaning

Parent's discriminating example was executed on immutable candidate2 before
changing presentation: original8001, draft8002, accept latest8003, then writer8001.
Actual CAS/persistence passed but the displayed base disagreed with the base
used to classify the row. The first counterexample remains.

The comparison now labels original B as context when a prior acceptance exists,
and separately displays **Comparison base (last accepted saved settings)**.
Conflict states/proposals and exact additions/removals use that displayed
effective base. Original B is not rewritten. Actual second409/review/accept/
separate Save persists8001 with the exact reviewed CAS; rendered screens and
native focus were checked, not a screenshot-only repair.

## Candidate custody and failures retained

- Candidate2 remains the original db6 artifact/HOLD, not retrospectively qualified.
- [Candidate3 custody](candidate3-custody.json): core/source and installed1194
  passes retained, but superseded after two source counterexamples demonstrated
  observed external default/malformed reads + restored digest could resurrect
  the old proof. No candidate3 global acceptance claimed.
- [Candidate4 custody](candidate4-custody.json) is the final unchanged application.
  Wheel SHA256
  `b2f0e97f9874f3b1ac14bc48092a4749416ec93e93c51d8209d7099114b429b5`;
  package manifest
  `a63804d2ecc4e5637df2072247d54cbc75b8c99ccbc3e613ab3c44e803c4409a`.
  Root `G:/NexusQualification/ux-stage05-runtime`, `candidate4-source`,
  `candidate4-installed`, wheel
  `candidate4-artifacts/nexus_router-0.1.0-py3-none-any.whl`.
- All92 exact raw-LF source/root/wheel/installed pairs and five entries verified;
  working mirrors binary-equal, normalized working package equals frozen bytes.
  Candidate4 announced after core259/seven installed tasks, before broad replay.
  Final harness/test refinements are separately attributed, not silently inserted
  into the immutable application/source snapshots.

The first candidate3 old five-field body expectation failure and original
stage04 POST/PUT body failures are retained. The old native body now has one
authorized proof field; the actual network request is never rewritten.
The new producer-only compatibility adapter samples protocol/original B proof,
requires all six fields and correct original proof, then provides the old
five-field *assertion view*. Every old field/status/CAS/persistence assertion is
unchanged; separate proof and exact native-write-count checks are mandatory.
Negative unit controls reject absent, malformed, rebound or unbound proof.
Legacy expert forged400/409 requests remain explicitly legacy, not claimed
protected by the opt-in fence.

The first new-protocol unrelated fixture failed correctly because it performed
an unknown raw external write before AccountStore. It is retained as an identity
hold, not bypassed. Known-account R03 now uses actual same-store AccountStore
alone and retains original unrelated fields/encrypted values; unknown external
change is separately tested and held.

The first population72 compatibility extension incorrectly demanded a mutation
from a no-save task. Retained failure; the adapter now requires exact native
write populations (mixed2/single1/empty0/large0) and validates every native proof.
No product change or old oracle relaxation. One diagnostic-only byte comparison
command had a Python parenthesis typo after passing source256; no application
result inferred from that command.

## Actual validation

[Metadata validation](producer/metadata-validation.json) provides allowlisted
case dictionaries, command/environment and exact private G log/report/screenshot
hashes/locators. Prior [validation](producer/validation.json) stays immutable.
No config, credential envelope, raw private log, key/token authentication value
or private method source is published; opaque proof values are redacted in the
new public derivative.

| Final candidate4 scope | Actual result |
| --- | --- |
| Core source | 259 passed,8.73s |
| Scoped source18 files (old populations retained) | 622 passed,20.48s |
| Exact installed historical population | 1194 passed,125.77s |
| Port / member draft / member latest / known-account change | 12/12;12/12;12/12;13/13 |
| Second reviewed race / effective accepted-base meaning | 15/15;7/7 |
| Canonical byte-identical remove/create / higher desired revision reuse | 8/8;7/7 |
| Observed external / rollback / missing proof / foreign proof | 4/4;5/5;4/4;4/4 |
| Observed default-read restore / malformed-read restore | 5/5 each |
| Lost response matching/different/unknown/delivered502 | 9/9;9/9;10/10;9/9 |
| Confirmed save then GET failure | 5/5 |
| Observed deletion/reuse; create/port collision | 4/4 each;5/5 each |
| Missing member; unreadable/inconsistent latest | 5/5;6/6 each |
| Auth; retained Stop/cancel/exact focus/Resume; actual V8 controls | 4/4;9/9;11/11 |
| Original stage03 with already-qualified visible layout adapter | 48/48 |
| Original stage04 + mandatory protocol proof | 35 original +1 pass |
| Original inventories0/1/72 + mandatory protocol proof/count | 7+1;8+1;9+1 pass |
| Original control/action/accounts/onboarding | 16/16;29/29;7/7;5/5 |
| Original six auth-operation tasks | 6/6 each |

Source622 includes the prior602 semantic cases plus20 added producer metadata/
adapter controls, not removed tests or altered guards. Producer file now29 cases;
existing original9 remain. Source256/620 and candidate3 installed1194/90.89s are
distinct intermediate cohorts, not final candidate4 evidence. Existing known
full Windows egress-interface failure is outside this scope and remains open.
No full source/Docker/zoom replay by producer.

Supported F: Python, existing G: offline build backend and child-only G: state/
temp/Chrome remain as before. Guard/page-request/page-error checks pass in
completed diagnostic runs; report-absent fields are not called zero.
No new dependency or weakened process/socket/CDP permission.
All runtime starts are declared synthetic fixture setup; comparison/save sends
no activation. Cleanup can legitimately send a Stop *plan*, cancel sends no
action; exact focus and B/D are retained.

## Exact assurance ceiling

This qualifies producer facts for **canonical same-store/process lineage** only.
Unobserved byte-identical external ABA, another store/legacy expert/custom raw
writer, full interprocess locking, durable incarnation/operator/instance
continuity, post-auth restoration and request causal identity are not inferred.
Tokens do not establish live readiness or runtime ownership. Ordinary
installation, live operation, human accessibility/usability and native method
certification remain held. No persisted schema/auth/engine/default/credential
policy change.

Only R01–R07 execution metadata advances to candidate4 observations, still HOLD
for independent candidate review, parent combined qualification and publication.
Global identity limits remain named, not used to block qualification of the
explicitly authorized canonical same-store case. Next: parent reviews the local
follow-up commit and independently qualifies candidate4; no push/readback claim.
