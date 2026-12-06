# Protected-access recovery and automated development sign-in

Base `03b336b92ddf0c3fddf5bc57557250252348581d`. One shared delivery batch;
no engine, image, configuration schema, routing or credential-policy change.

## Objective, directives and selection

The operator's actual creator reached `HANDOFF_CLOSED`, then left protected
access disabled. Closing or timing out the code dialog stranded the creator.
This is a production recovery defect, not a request for another qualification
micro-increment. User subsequently authorized automated code handling/submission
for development instances; do not export codes, session credentials or private
logs. This supersedes the earlier operator-only test restriction, not product
authentication, code expiry, desktop gates or live-VPN authority.

New priority: supported **direct Linux server deployment**, separate from Docker
Desktop qualification. It must cover installation, protected remote browser
entry, persistent identity/state and update/rollback without ordinary source
checkout/manual Python/JSON/container commands. Provisioning a live server,
public release, infrastructure startup and runtime merges to main remain outside
this batch. Next frontier after access recovery: inspect existing native
bootstrap/package adapters and implement the smallest direct-server slice.
User clarification: deployment needs no elaborate interface. Prefer a simple
version-pinned installer/service with concise status/errors and protected access;
do not build a separate graphical wizard. Protected installation/lifecycle
requirements still apply. Existing `nexus-management` bootstrap and packaged
systemd/sysusers assets are reuse candidates, not yet a qualified server installer.
Specifically: one well-structured command on the target system, ending with the
health-verified running web interface/access instruction; continue configuration
there. Recorded in the deployment specification, not a fabricated ready-to-run
download command.

NO_CHANGE keeps the demonstrated dead end. Automatically recreate/restart or
reissue is rejected: unnecessary state and credential-lifecycle risk. Selected:
restore the same explicit access action after a verified closed handoff, through
the same fresh source/capsule/owner/image/subnet/boot/health boundary. No automatic
Read or browser action, no old-instance picker, no additional control plane.

## Implementation and protected contract

Only production delta: `scripts/creation-v1/CreateNexus.ps1`, HANDOFF_CLOSED.
Require verified completion, restore VERIFIED state, enable **Reopen protected
first access (same instance)**, bind accessible name, return focus, explain
existing expiry and that creator does not observe browser sign-in.
Create/Check remain disabled; frozen input and single creation attempt remain.
Existing pending child custody, UNKNOWN fencing and all backend checks remain.
No timer, bootstrap reissue, token transport or authentication change ships.

## Baseline and focused verification

The existing actual-Form test `tests/creation_candidate_early.ps1` now exercises
two closed handoffs, explicit reopen, stable input identity, no automatic
handoff, no repeated Create, accessible label/focus and failed-recovery fencing.
Its original input/default/manifest/dual-pipe/pending-close assertions remain.

- Baseline package: original 13 committed files, ZIP
  `3ec0a469f9ee63a7592f7c2e4ef4bcc6b06a810f616d75e4df73f7209c36535e`.
  Enhanced test fails `closed_dialog_recovery_unavailable`, step4, after exactly
  PREFLIGHT/CREATE/VERIFY/HANDOFF. Original failure retained.
- Candidate package uses the existing staged-creation-source bundler; one file
  changed, remaining 12 exact base bytes. ZIP
  `93199c5a3e0901982ab9d0878bb4a1fb50e2aca8cd3cf5d0062dfc8aab06b698`,
  manifest `f440f0de39f932855ab6e088744ec1eca330fd6a30b736f60e118ddfecf9c478`.
  Same test passes four groups: two recovery offers, three explicit synthetic
  handoffs (third UNKNOWN), one Create/attempt, frozen input, failure fenced.
  Actual Form/native pipes; creation/authority projections synthetic, not Docker.
- Existing first-access source contract: 25 pass in this shared journey, unchanged
  source/dependencies. Actual owned dialog synthetic cancel/timeout: two pass,
  timeout 60.05s, cleared/remasked/disposed and workers drained. These are not
  actual-instance authentication or human-usability acceptance.
- New browser observer reuses `management_browser_smoke.CDP`, isolated Edge,
  explicit loopback origin and request filtering. Code arrives on private stdin,
  never argv/files. It submits the real DOM login form, requires authenticated
  workspace, cleared input, sole mutation POST `/api/login` 200 and all five
  workspace GETs 200. No service/profile/configuration mutation. Session storage
  cleared and only its owned browser closed. Ten pure oracle cases pass, including
  missing/failed reads, failed/duplicate login, extra runtime action and missing
  DOM proof. Private errors suppressed; any exception resets outcome HOLD.

Local evidence under
`G:/NexusQualification/launcher-firstaccess-journey-v1/`:
`recovery-before-v1/failure.json`, `recovery-after-v1/result.json`,
`recovery-package-v1.json`, `agent-dialog-replay-v1/result.json`.
Permitted public derivatives and combined final review will accompany this batch.

## Shared actual replay

Extend existing `tests/creation95_integrated.ps1`, not a second creator framework.
Opt-in `-QualifyRecoveryAndSignIn`, fresh loopback18916 and
`10.254.253.128/28`: canonical overlap/storage checks, real GUI consent/Create/
Verify, owned-PID/title cancel, explicit reopen, untouched production idle timeout,
explicit reopen/cancel again, same-boot canonical private reader, actual browser
form login/workspace, protected401 and exact authenticated Stop/final stopped.
No desktop/security bypass, retained-resource adoption, old-instance replacement
or automatic cleanup. Driver invokes Form entry, not normal WSH entry.

```powershell
& 'C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe' -NoProfile -STA -File tests/creation95_integrated.ps1 -Bundle 'G:\NexusQualification\launcher-firstaccess-journey-v1\recovery-package-v1\Create Nexus' -Root 'G:\NexusQualification\launcher-firstaccess-journey-v1\recovery-actual-v1' -AllocationHelper 'G:\NexusQualification\integrate-ux-docker-v1\docs\web-control-centre\evidence\owned-subnet-v1\live.ps1' -ApproveFreshQualification -QualifyRecoveryAndSignIn -Port 18916 -Subnet '10.254.253.128/28'
```

Independent source review initially held a harness-scope import, before any
actual creation. One bounded correction explicitly imports the verified
first-access helper at harness script scope; reviewer then accepted the source
and shared actual replay. Original HOLD retained; no product security bypass.

**PASS_SCOPED_GRAPHICAL_RECOVERY_AND_BROWSER_SIGNIN / exit0.**
The single fresh actual replay completed exactly the above journey:

- Two recovery offers, actual untouched idle timeout **60.17s**, and successful
  explicit reentry after cancel and timeout. No pending child custody.
- Same instance boot preserved throughout; exact current95/subnet bound.
- One canonical private read and one real browser form login, POST200 plus all
  five workspace GET200; token input cleared and authenticated workspace loaded.
- Separate unauthenticated configuration request returns401.
- Original authenticated Stop reports final stopped; all resources retained.
  Original18915 operator-created instance untouched.

[Actual result](evidence/first-access-recovery-v1/actual-results.json),
[browser request metadata](evidence/first-access-recovery-v1/actual-browser-results.json),
[actual parent Form](evidence/first-access-recovery-v1/actual-recovery-after-timeout.png).
The capture shows the reopened action and frozen fields; it is DrawToBitmap of
the parent Form, not a desktop/full-viewport/zoom/human-accessibility assessment.
Status below the viewport and other native layout/accessibility work stay open.
Actual dialogs were observed through exact owned PID/title; login uses the
canonical reader after the parent Form closes, not an asserted automated
Read/Reveal/copy sequence through the child dialog.

## Prior normal-launcher journey: retain attribution

Normal WSH opened the creator. External UI Automation stopped before creation:
`nonsecret_edit_not_found` (all controls exposed as panes). Preserve the draft
`tests/creation_launcher_journey.ps1` and original HOLD; no retry or automation-
layer expansion. Operator created18915. Agent later authenticated its original
authority/health and used its valid code to submit the real browser login:
POST login200 and five GET200, authenticated workspace, no runtime request.
This does **not** qualify fully automated WSH creation or fix the installed old
creator. Keep that original instance/resources/window untouched.

## Method, roles, gates and execution cost

Pinned private v0.3 source recovered/read from approved local custody, exact
SHA256 `8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
Original CALR_ROUTE/RVR_CALR hashes reverified against
[method recovery](method-authority-recovery.md), relevant source procedures read.
Apply scoped structured-English obligation/state representation and non-
compensatory counterexamples/earliest-cause repair. No extra diagram language
needed for this local transition. This is not full native execution/certification;
applicable missing authorities/G00 and whole-product G17 remain HOLD.
Coordinator/product/UX/developer roles performed sequentially by parent agent.
One [independent source-and-final-evidence review](evidence/first-access-recovery-v1/RECOVERY-REVIEW.md):
**ACCEPT_SCOPED_RECOVERY_DELIVERY_EVIDENCE**. Results/browser metadata, nonsecret
parent image, source13 and five frozen test hashes reconcile. Static review,
not an independent runtime replay. Initial harness HOLD/repair acceptance retained.
G16 exact feature readback and README-only main index pending.
Security/legacy/mirror requirements unchanged (no Python product files changed).

VALIDATE_EXECUTION_APPROACH: choose direct repair over broad redesign/another
standalone evidence checkpoint. Reuse13-source packaging, retained95 image,
existing Form/native/overlap/CDP harnesses; one fresh installed replay resolves
cancel, actual timeout, reentry, auth and ownership cleanup together. Baseline
failure is the product oracle, not a weakened threshold. No full regression
repetition for unchanged engine/backend. Active time/provider costs UNKNOWN;
actual timeout durations are observations, not human effort or efficiency claims.
Keep viewer-tool hold, direct-server clean installation, native/human,
accessibility/zoom and full VPN end-to-end acceptance separate and open.

## Verified publication and continuation

Feature/integration/owner `work/first-access-recovery-v1`:
`5dba81a7d985eea54761879da3d9136f5b2020b4`,27 exact GitHub blobs verified.
README-only main `745abb98ac89a32a79fd619e009a8a5726b89356`.
The subsequent [direct-server command](direct-server-command-v1.md) develops a
native package; its consumer/environment HOLD does not invalidate this scoped
actual recovery/browser result or authorize another replay of it.
