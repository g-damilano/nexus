# DEP-REC — offline canonical-state recreation

Base `4941594c84140067866c8fe916bf0f3b3d96ae16`. Bounded new native/expert
recovery capacity, not Docker recreation, complete backup/restore or ordinary
installer acceptance. Source management must be stopped; destination must be
explicit, absent and disjoint from source. No retained qualification lab or
operator state is used in testing. No engine, VPN, browser or host provisioning.

## Frozen functional contract

Add one canonical backend, used by an opt-in bootstrap `--recreate-from` argument.
Existing CLI/default behavior is unchanged when absent. Recovery requires explicit
`--state-dir`/`--data-dir`, refuses container-gateway combination, and then uses
the existing lock/prepare_state/server startup path. No second engine/schema.

Copy only identity, encryption key, configuration and conservative canonical
profiles. Exclude login token/verifier, locks, incidents/history/logs and runtime
observations. Preserve identity/key/profile/ciphertext bytes and every configuration
value except the explicitly verified canonical credential-key path rebinding to
the new directory. Managed/unconfigured accounts only; unsupported legacy or
external-profile layouts HOLD instead of silent partial migration. Validate
source and recreated configuration/account decryption through canonical stores.
Do not transform ciphertext or export credential plaintext; canonical read-only
decryption verification is required. Configuration/account revision digests change
when their canonical key-path metadata changes; desired service values do not.

Use canonical source/destination native instance locks and protected create-only
writes. Never overwrite/delete source or existing destination. Marker blocks
ordinary startup of a partially copied destination. On failure retain protected
partial tree/marker for explicit custody, not automatic cleanup or unsafe resume.
No atomic publication/crash-recovery/adversarial-local-writer guarantee.

Bounds:128 profile files/regions,1MiB each,16MiB total; configuration1MiB,
identity/key128 bytes each. Reject symlinks/junctions/hardlinks, unsafe names,
nonregular objects, changing/oversized files and unsupported profiles. Source
canonical bytes are rechecked before completion. Native lock metadata/private
ACL application is not a claim of zero metadata activity; source canonical bytes
must remain exact.

## Oracles / selection

Baseline replay bootstrap tests with supported safe_pytest. New positive tests:
nonempty mixed canonical state, key-path-only rebinding, ciphertext preservation,
real account decryption, fresh login/old-token/session rejection and source
unchanged; explicit CLI selection/default compatibility. Negative family:
busy source, existing/overlapping/missing paths, incomplete identity, malformed
configuration/credentials, unsafe profile/link types, bounds, interrupted copy
and held partial startup. Retain failures; no weakened oracle/skip.

Select safe fresh-path recreation over in-place overwrite or Docker successor
authority redesign. Reuse bootstrap locks/private writes, configuration/accounts/
profile validation. Source/tests/mirrors together, independent review, installed
fresh-resource qualification, exact GitHub readback and README-only index.
Native/full G00/G17 and G12 cost evidence remain held; actual cost UNKNOWN.
Routine pre-resource test locator corrections allowed with retained prefix;
permission/product/security failures stop affected qualification.

## Implemented/source qualification

`recreate_state` uses a read-only canonical-shape preflight before acquiring a
source lock, so a mistyped unrelated folder gets no lock/ACL operation. Under
source lock it validates bounded critical files, canonical configuration/account
decryption and self-contained static profiles. Destination is absent/disjoint;
private marker precedes secret copies. A destination native lock covers protected
create-only copies, exact readback/source recheck and canonical account verification.
Marker removal is last. Subsequent normal bootstrap creates a new login capability.
Marker presence uses no-follow lexists, including broken-link markers.

Expert installed entry point:

```text
nexus-management --recreate-from <stopped-canonical-state> --state-dir <absent-private-destination>
```

It then uses the existing local management boot path; no VPN starts. Defaults,
port/host/first-access behavior without the new option remain unchanged.
This is not the normal-user guided installer/recovery workflow.

[Exact test populations/results](evidence/state-recreation-v1/source-results.json):
fresh baseline10 PASS/1 existing POSIX skip against verified old installed94
artifact; old bootstrap equals published base. Initial candidate draft preceded
that replay, but pristine installed SRC/import enforcement avoided candidate
contamination; do not describe it as clean-before-edit execution.
Source cohorts36/1skip, delta6, shape4 and marker2 PASS, guard[] throughout.
Overlaps retained:44 unique source passes +1 existing platform skip, not48
distinct passes. Windows native protection test passes; no new test skipped.

Initial runtime/file/auth test checks canonical API writes, mixed membership,
managed ciphertext equality and actual decryption, source byte preservation,
fresh token/old-token/session rejection and logout. Failure controls retain
partial marker and block bootstrap/resume. Bounds use actual129 files/regions
and17MiB total, not test overrides. Later source-shape and no-follow-marker
increments rerun only affected controls; unchanged cohorts carried explicitly.

Single-agent implementation review only so far. Independent source review and
one exact installed candidate qualification are required before publication.
Only new module + bootstrap integration change package source; engine/server/UI
unchanged. Historical mirror equality must be exact at Git blob level; checkout
CRLF diagnostic is retained, not a content mismatch or hash relaxation.
