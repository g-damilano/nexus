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

## Installed candidate freeze

Source candidate `a7737eb5e8dd289056d6427362cbc068f112e94d`.
Bootstrap raw Git SHA256 `0b123a27221feb8d8243084df69716ecfbe438aefe9cde817665df7cdc191d5c`;
new module `3e28b1be628426e47f4579da2463889d7ed41d4ca81dcd252097424ba96ed351`.
Both paired raw Git blobs equal. Other93 app members unchanged; servercc671
still carries qualified SEC-H.

[Installed binding](evidence/state-recreation-v1/installed-replay.py) reuses raw
LOG-A recipeebfcf106... with counted binding changes and explicit population
proof:95 candidate paths versus94 base; exactly one new module, only bootstrap
changed among old paths; no removals. Strict full95 wheel/target equality and
all5 unchanged console entries retained, not a relaxed closure. Both changed/new
source digests and unchanged server digest asserted before build.

One offline wheel/target install using existing read-only build backend,
no-index/no-deps/no-compile/no-cache, fresh G: output. Select only the full new
recreation/auth/account test against installed target through canonical SRC
binding/import ownership. No new environment/global install, image or socket.
Fresh source/destination/files/locks are real; request dispatch is in-process,
not a listening HTTP server or ordinary installer/handoff proof. Prior source
cohorts are not repeated except this necessary one-case installed seam.

## Initial installed positive and independent containment HOLD

Initial offline artifact95 wheel SHA256
`495a5aca55c886acc201d1dbd11e714eb5634ae6c6ce46ef5a2f1e9a3daffe26`.
Selected installed case1 PASS/exit0/guard[]; exact95 closure verified after replay,
other93 and entries5 unchanged. Actual checkout test/launcher ASTs equal candidate.
[Original positive facts](evidence/state-recreation-v1/installed-initial-results.json)
and [custody](evidence/state-recreation-v1/installed-custody.json).
This **does not** qualify the candidate because independent source review found
a critical counterexample. Artifact remains untouched, not silently patched.

[Independent HOLD](evidence/state-recreation-independent-hold-v1/REVIEW.md):
five cases PASS, parent-traversal case FAIL, then STOP, guard[].
Packet SHA256 `c5797080a746aef6b560df0b4e126f2b180867f945cb6ff856544d93295006b5`.
`detour/../source/nested-recovery` passes lexical absolute/is_relative_to checks
and creates a completed copy inside source. No links or external writer required.
Original a773 source and independent witness retained. Critical containment
failure cannot be compensated by source/installed positive populations.

Authorized smallest repair: refuse parent-traversal components and compare
resolved physical containment after checking raw paths for links. Preserve
operational path/key binding semantics, all private-write/marker/state/auth
requirements and normal CLI defaults. Run the unchanged witness first, then
affected path and managed/partial-state controls. Re-review source and rebuild
only because this code dependency invalidates the initial installed artifact.

## Containment repair and first regression

New module SHA256 `e9a7fc9b2a71e4a2055a32d09d5b1a902f01d78abac7e19a4f56a08c78110301`.
Parent traversal is explicitly unsupported in either path. After raw link checks,
resolved containment and ancestor samefile checks reject filesystem aliases before
source lock or destination creation. Operational paths remain unchanged for
canonical credential metadata; no normalization hides a raw linked component.
Bootstrap/defaults/private copy/state/auth logic unchanged from a773.

The **exact retained independent test** runs first (only ROOT relocated to fresh
pytest resources):1 PASS. Then the complete affected recreation family37 PASS,
guard[], no skip. It includes that same first test, not38 distinct tests.
Added parent-component variants require refusal before native source lock.
Existing bootstrap10/POSIX skip carry from unchanged bootstrap source; broad
engine/UI/wire populations remain closed. [Results](evidence/state-recreation-v1/containment-repair-results.json).
Independent source re-review and a new installed artifact remain mandatory.

## Repaired installed freeze

[V2 installed wrapper](evidence/state-recreation-v1/installed-replay-v2.py)
reads exact immutable v1 wrapper26deb31a... from `788c4d68`, changes only
candidate518760cb and modulee9a7fc9b pins, and adds the retained independent
regression **before** the canonical positive node. Same strict95-member/new-one/
changed-bootstrap/other93/entry5, build/install/import guard and crypto/state
oracles. No original artifact/target change; fresh v2 output required.
This second build is necessary because the production containment repair
invalidates the first artifact, not a new unit's redundant setup.

## Repaired source acceptance and installed result

[Independent source re-review](evidence/state-recreation-independent-v2/REVIEW.md)
accepts518760cb: unchanged original witness first, seven additional controls,
**8 unique observed passes**, no failure/skip, guard[]. Raw source/mirror pins
verified. Initial first PowerShell wrapper status1 disagreed with retained pytest
1-PASS output due to Git stderr/NativeCommandError handling; this discrepancy
is retained, not rewritten as a zero process exit. Remaining run succeeded.
Filesystem-specific untested aliases remain UNKNOWN; no universal race/alias claim.
Packet SHA256 `efa3daea5539ac25b9ffd98405ae0a1448966b6863eb5da486834f99cd8d4ba4`.

V2 installed wrapper9beaf515... ran once on a new artifact/root:
**2 passed/exit0/guard[]**, exact regression first then full recreation/auth/
account case. [V2 result](evidence/state-recreation-v1/installed-v2-results.json)
and [full custody](evidence/state-recreation-v1/installed-v2-custody.json).
Wheel SHA256 `302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33`.
Exact95 target rehashed after tests, no extra caches; other93 and all5 entries
unchanged. Actual checkout test/launcher ASTs match source candidate.
Both artifacts report0.1.0; no released-semver/install transaction claim.

Source containment repair is independently accepted. Installed result is producer
execution; independent installed driver/evidence review remains pending, not a
second rebuild/replay. Original HOLD/candidate/first artifact/witness stay exact.

## Independent installed evidence acceptance and operator ceiling

[Installed driver/evidence review](evidence/state-recreation-installed-independent-v1/REVIEW.md):
**ACCEPT_SCOPED_INSTALLED_EVIDENCE** at
`238b19f6ca18decaecdc31c693466d91e7a482f5`.
Packet SHA256 `4f344cab23662b0304d2fc2820da574f0a6cb9d3b9babf7051c20f6f924fbb4b`;
four public payload hashes verified. Reviewer reconstructed counted bindings,
checked exact95 Git map/mirrors, entries5, test/launcher ASTs, witness-first order,
and source/result correspondence. Private wheel/target execution/post-rehash are
producer observations, not independently rebuilt or replayed. Reviewer's initial
static AST-locator IndexError and correction are retained in its packet; no
production execution or oracle reduction occurred in that static correction.

Qualified scope is **Windows/Python3.12.10 native/expert fresh-directory critical
state recreation**, not complete backup, corrupt-source repair, Docker recreation,
normal GUI installer/handoff, atomic failure recovery or actual service operation.
Keep the preserved source installation stopped while using its recovery copy.
If recreation completes but management bind/start fails, retain the destination
and retry ordinary `--state-dir <destination> [--port ...]` startup **without**
`--recreate-from`. Never erase a partial marker or automatically reuse a failed
destination. No real server/VPN operation was used in this qualification; installed
requests are in-process. Earlier HTTP32 belongs to the preceding94-member artifact.

Pinned private v0.3 authority SHA256
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`
and recovered original-method custody carry from verified session recovery.
Private source is not published. Bounded structured comparison, non-compensatory
gates and earliest-cause repair are the actual substitute, not native certification.
Parent product/architect/developer review is single-agent; independent source and
installed-evidence review are separately attributed. Native/full G00/G17 and G12
remain held; active/wait/tokens/provider/compute costs UNKNOWN. No measured
throughput or cost superiority inferred from cohort reuse or test elapsed.

No source engine/server/UI/configuration schema/default change beyond the explicit
bootstrap option and partial-state guard. One new backend95, other93 unchanged.
Original source containment failure invalidated promotion and required a new
artifact; old positive observations remain historical only. Exact feature/owner
readback and README-only default-branch discovery are the remaining publication
operations; no runtime main merge, release or live VPN action.

### Publication completed and startup seam

Source/evidence feature145778115ac5e207b8ec99d7f634066a5c2cb0b3 and
owner238b19f6ca18decaecdc31c693466d91e7a482f5 read back exactly:47 path
records/41 distinct blobs. Main05b5b9446722f70b63eb241dfbba84a17c04707a
changes README only; exact bytes verified. This is custody, not full acceptance.
Subsequent [actual installed CLI startup qualification](recovery-cli-http-v1.md)
reuses the same artifact without reopening the source/installed component cohorts.
