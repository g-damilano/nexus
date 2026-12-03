# Launcher independent review — cleanup proof HOLD

Increment `NEXUS-DEPLOY-LAUNCH-IR01-20261203`.
Affected frozen owner `d1b4565e46e0d68b5de11f040c386fc8529f2f88`, integrated
as248dd8cf and published atf76d52c9. **LAUNCH-IR-01 HOLD** for cleanup custody;
do not treat the affected recovery branch as qualified.

Independent reviewer recovered exact committed source and ran all54 native
PowerShell mock cases: **54/54 pass**. An additional actual native counterexample
then reproduced a missing-proof acceptance. No Docker, socket, real browser,
clipboard or actual container operation was executed by the reviewer.
Original fresh launch and existing54 results remain valid in their recorded
scopes; they do not cover this branch.

## Finding and originating layer

The cleanup handler at script363–368 uses truthiness of
`current.State.Running`, then negation of `after.State.Running`. Unlike the
pre-start binding validator, it does not require a boolean value. A missing
property becomes null: cleanup skips Stop and accepts “nonrunning”.

The canary starts the mocked workflow normally, fails all40 mocked health polls
and omits `Running` only from subsequent exact-owned container inspections.
ID/image/nonce remain valid; the simulated container is still running and Stop
count is zero. The adapter truthfully returns blocked/unverified health but
falsely labels cleanup `owned_container_nonrunning_retained`.
Expected: `unknown_or_refused_requires_owned_resource_review`.
This is a false custody claim, **not** a false management-health success,
demonstrated operator-container incident or real daemon fault injection.

Exact [independent report](evidence/management-launch-review-v1/review.json)
and [executed native canary](evidence/management-launch-review-v1/cleanup-proof-canary.ps1)
are retained as original bytes. Local evidence-only attributes prevent Git
newline normalization of those two evidence formats; no application/global
attributes or execution policy changed. Private raw logs/snapshots remain at
`G:/NexusQualification/launch-adapter-review-v1`, with hashes indexed by the
report. They contain no reviewed live credentials/state.

## Required correction and replay

The deployment owner has been directed to require strict boolean liveness
before deciding whether to stop, then exact expected identity **and strict
boolean false** before claiming nonrunning. Missing/null/string/numeric state
must remain unknown/refused. Preserve all name/image/nonce/ID ownership fences,
no retries or deletion. Extend the native population with the original
counterexample, post-stop missing/wrong-type proof and positive strict-false
controls, while retaining all54 original protections.

If owned-instance lifecycle work is already in progress, preserve it; isolate
the minimal repair safely or bind the combined source explicitly. Do not
discard work or count unrelated success as remediation. An early immutable
repair is required for independent replay before qualifying affected cleanup/
lifecycle assurance. No repeated Docker or unchanged full-suite run is required
for this logical evidence correction. New lifecycle behavior still needs its
own actual qualification.

Replay the exact publicd1 script/test bytes in a fresh G: reviewer snapshot.
The canary expects a `frozen` subdirectory below its declared G: base containing
`Start-NexusManagementCandidate.ps1` and `management_launch_candidate_offline.ps1`
recovered fromd1. Run in Windows PowerShell5.1 with child-only G: temp. It imports
only mock definitions before the first `Run-Case` invocation. Every external seam
stays replaced. The original canary's exit expectation is defect reproduction;
it is not a repaired-artifact PASS oracle. Preserve that source/expectation and
record fixed expected/observed output separately.

## Scope and gates

G10/custody assurance for this branch remains HOLD. Ordinary installation,
simplified protected first access, actual browser display, adapter lifecycle/
persistence, current-stage03 image launch, real uncertain-daemon fault recovery,
native/full-product/human/live/release gates remain held. Stage03 scoped UX
qualification and unaffected stage04 work continue. Exact source/evidence and
README-only index readback are required for this blocker receipt too.
No runtime change, deployment, host configuration or live VPN operation here.
