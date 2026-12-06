# GUI95 — graphical current-image creation through protected-access dialog

Base `d17a85dbbb3830c96f2b1d17d8ab43769eb6f95a`; retain prior runtime checkpoints.
Apply the goal's anti-fragmentation rule: one usable graphical delivery batch,
one source-free package/setup, existing focused checks, combined independent
review and one eventual publication. Deferred key-custody edge cases stay deferred.

## Immediate product blocker and implemented outcome

The graphical creator still hard-coded legacy033/default-pool allocation, despite
qualified current95 and explicit-subnet support below it. Normal GUI operators
could not select that existing working backend path without expert CLI editing.
Expose the two choices under explicit Advanced disclosure, freeze them on Check,
show them before consent, and bind them through creation/verification/handoff.
Legacy033 and blank/default allocation remain unchanged defaults.

Production scope: four existing `scripts/creation-v1` files only.

- `CreateNexus.ps1`: collapsed Advanced, current95 opt-in, optional private IPv4
  `/28` text field, accessible names, canonical colors/fonts, frozen controls and
  selected image/network in the review. No new technical controls in normal mode.
- `CreationLibrary.ps1`: input snapshot and attempt evidence carry image/subnet;
  all four stages forward that same selection.
- `CreationNative.cs`: preserve existing four-argument APIs/defaults; additional
  overloads pass exact quoted image/subnet arguments through the existing fixed
  owned-process/drain/custody machinery. Blank subnet is omitted.
- `CreationChecks.ps1`: capture intent before dot-sourcing; exact two-image gate
  and canonical launch-plan/subnet validation. Reuse canonical prerequisites
  instead of duplicate context/image/resource checks. Fresh Root is the storage
  slot before approval (its child evidence parent does not yet exist). Verification
  binds actual authenticated image/subnet presence/value, then existing boot/health.

No image rebuild/pull, app/wheel/mirror change, default retarget, new signing or
credential policy, arbitrary old-instance selection, cleanup or live VPN.
The Advanced subnet is expert configuration, not automatic network discovery or
reservation. Complete normal installation/acquisition remains unqualified.

## Desktop prerequisite and custody

After new explicit user approval, one actual unchanged first-access initializer
returned in session1/interactive STA with input-desktop available. No dialog or
token read in that check. Prior rejection is historical evidence, not erased or
rewritten; no desktop gate change/bypass. Its facts remain in
`G:/NexusQualification/desktop-resume-authorized-v1/facts.json`.
Viewer tooling restriction is separate and untouched.

Existing source packager produces13 actual flat files with Git blob/SHA256
manifest and ZIP. Candidate uses its supported staged-creation overlay, not
arbitrary source replacement or publisher authenticity. Exact base/staged blobs,
ZIP/manifest identities in [custody](evidence/graphical95-integrated-v1/source-custody.json).
Final candidate ZIP SHA256:
`02e80f45e02a4725fd1d19800903ccb08f7f16f8a44bd2720e1702e70dbf75b0`.
No repeated app/dependency build or retained Docker-instance use.

## Focused baseline, regression and actual integration contract

Reused `creation_candidate_early.ps1`: baseline PASS, corrected candidate PASS.
Four groups include pure input/defaults, manifest mismatch refusal, two real
synthetic native pipe children, and actual Form with synthetic create/verify.
Candidate adds selected image/subnet, Advanced initially collapsed, review accuracy
and frozen-control assertions to the same setup; no new guard-control cohort.

Initial candidate failed `advanced_review_missing`. A single diagnostic
improvement preserved the actual identifier/step instead of hiding it under a
generic oracle message. Earliest product cause: `$script:CreationCurrentImage`
inside a dynamic closure referred to that closure's module scope. Capture the
constant in a function-local variable for the timer closure. Same review oracle
then passes; no weakened expectation. Initial candidate artifact and failure
retained by immutable hashes/[failure facts](evidence/graphical95-integrated-v1/initial-ui-failure.json).

Existing `creation_candidate_preflight.ps1`: six legacy cases plus two directly
affected cases, **eight PASS**. Current95/subnet survives the real native argument
and dot-source boundaries; public subnet refuses before storage/daemon queries.
External Docker/storage/port seams are mocked in this cohort, not real readiness.
Baseline/candidate groups overlap; do not sum them as distinct acceptance gates.

Combined source review held the deduplication because canonical prerequisites did
not replace the GUI's explicit NTFS assertion. Restore that unchanged invariant;
the existing preflight test also now prevents its accidental omission. Same eight
cases pass on final v3 package. The v2 actual-Form synthetic result carries forward
only for its unchanged UI/library/native bytes; the changed worker's NTFS predicate
is separately rechecked, not called a new UI replay.
[Original review HOLD](evidence/graphical95-integrated-v1/independent/INITIAL-HOLD.md)
and earlier package identities are retained; no actual creation preceded repair.

The first actual v3 journey then reached reviewed/approved fresh creation, wrote
its authorities and shortcut, but failed in the cold VERIFY worker. One read-only
diagnostic on that same new attempt confirmed `Write-NexusCandidateEvent` at
core line102: the GUI worker initialized its event buffer only for PREFLIGHT.
Move the same initialization before the stage branch, covering VERIFY/HANDOFF
without changing any security/health/source check. Existing preflight test also
checks that ordering. This is a normal-flow production defect, not an expanding
edge-case/harness exception chain.

[Initial actual HOLD](evidence/graphical95-integrated-v1/initial-actual-results.json)
and [diagnosis](evidence/graphical95-integrated-v1/cold-verifier-diagnosis.json)
remain. The new failed instance was stopped through its exact original
authenticated owner after image/container/subnet proof; all resources retained,
not adopted or re-signed. [Stop confirmation](evidence/graphical95-integrated-v1/initial-owned-stop.json).
Final source package v4 is fresh; UI/library/native bytes unchanged from the
passing UI replay. Do not resume the UNKNOWN attempt or repeat closed negative
cohorts; replay the affected normal journey once after combined source review.

[Actual integrated driver](../../tests/creation95_integrated.ps1) uses only real
application UI/owned backend processes for one fresh current95 instance:
Check → explicit consent/Create → authenticated Verify → protected dialog → Cancel.
Parent driver clicks controls without changing production callbacks. No Read,
Reveal, Browser or login action. A test-only window-close helper accepts only the
owned child PID plus exact protected-dialog title and sends WM_CLOSE.

Allocation prerequisites reuse the pinned existing read-only Docker/host overlap
helpers. Fresh v4 uses `10.254.253.96/28`, new volume/container/network,
loopback18914 (initial retained attempt used `.80/28`/18913). Advanced/review
screenshots draw only the owned parent Form, not the user's desktop or token box.
Require protected401, actual image/subnet/capsule/owner binding, authenticated Stop,
final stopped state and zero pending child custody. Never kill a creator or drop
live custody on a timeout. No retry/adoption/cleanup on uncertain creation.

## Actual installed graphical journey

Combined review accepted the NTFS repair, then the cold-verifier repair and one
fresh flow; [reviews](evidence/graphical95-integrated-v1/independent/COLD-REPAIR-REVIEW.md)
preserve the earlier HOLD. The final actual journey completed:

```powershell
& 'C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe' -NoProfile -NonInteractive -STA -File tests/creation95_integrated.ps1 -Bundle 'G:\NexusQualification\graphical95-integrated-v1\candidate-package-v4\Create Nexus' -Root 'G:\NexusQualification\graphical95-integrated-v1\actual-v4' -AllocationHelper 'G:\NexusQualification\integrate-ux-docker-v1\docs\web-control-centre\evidence\owned-subnet-v1\live.ps1' -ApproveFreshQualification
```

**PASS_SCOPED_ACTUAL_GRAPHICAL95_CREATE_AND_DIALOG/exit0**. Real application
controls and owned processes, not projected success/mocked backend:
selected current95/private `.96/28`, Check, explicit consent/Create, cold
authenticated Verify, actual protected dialog observed by owned PID/title and
cancelled, source/owner/image/network bound, protected401 and authenticated Stop/
final stopped. Child custody released. Driver Read/Browser/login requests0;
these are scoped actor facts, not OS-wide secret-access counters.
The driver invokes the real Form entry function from the source-free bundle;
it does not qualify double-click/WSH/Start Menu installation or shortcut launch.

[Exact result](evidence/graphical95-integrated-v1/actual-results.json), SHA256
`703a5746517b601e1ccb7b6cf2adb1b0e2f97699027e8343974a65e1534b8ae6`.
Source manifest SHA256
`1f6c8efba0c6bfa63c66730c6be099f1965e2b36ac024df1332fe862d8b1b949`.
One [live-Form selection/review capture](evidence/graphical95-integrated-v1/actual-selection-review.png)
published; two capture points produced identical bytes, so no duplicate image.
This is DrawToBitmap of the actual owned application Form, not a desktop screenshot,
static reference, full viewport/zoom/accessibility or human-usability qualification.
New fields/review are readable in that captured viewport; vertical scrolling and
existing minimum-window constraints remain, not a new responsive-platform claim.

Raw authorities, diagnostic exception and both consumed actual roots remain
private/retained. The failed `.80` instance and successful `.96` instance were each
stopped only with their original authenticated authority; no unrelated resource
changed. Do not resume UNKNOWN state or re-sign it. No per-case builds, additional
guard cohorts or standalone publications; normal-path defects were corrected in
this same functional batch.

[Final independent evidence review](evidence/graphical95-integrated-v1/independent/FINAL-REVIEW.md):
**ACCEPT_SCOPED_ACTUAL_GRAPHICAL95_EVIDENCE**. Static reconciliation of result,
manifest/archive/all13 sources, driver and readable no-secret capture; not an
independent runtime replay. Exact publication pending. This is not
signed installation, automatic token/browser handoff, 200% zoom/full accessibility,
human/native-method acceptance or end-to-end VPN delivery. All such gates remain.
Actual effort/cost totals UNKNOWN; no measured-efficiency or whole-stage claim.

## Verified publication and continuation

Published `03b336b92ddf0c3fddf5bc57557250252348581d`, 29 exact GitHub blobs;
README-only main `c7bddda829727836fbf5c21847b6e4500610d715`.
Later [protected-access recovery](first-access-recovery-v1.md) records the
closed-dialog defect, same-instance correction and actual browser login.
Original no-Read GUI95 scope is not retroactively expanded.
