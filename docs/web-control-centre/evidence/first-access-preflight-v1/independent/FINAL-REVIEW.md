# Final independent static evidence review — FA-CHECK

Date: 2026-12-05.

## Verdict

**ACCEPT_SCOPED_SOURCE_FREE_FIRST_ACCESS_PREFLIGHT_EVIDENCE**

The public evidence is consistent with the previously accepted source/recipe and supports the six-case, non-creating installed flat-distribution qualification. This is independent static evidence review of producer execution, not an independent runtime replay.

## Evidence identity and checks performed

Read the receipt `docs/web-control-centre/first-access-preflight-v1.md`, public installed/source/native/legacy-native results, previous independent review, and relevant index statements. Used read-only file hashes and JSON comparison only. No tests, recipe, Docker, application, network, key/token/private reader, raw child stdout/stderr, desktop or browser operation was performed.

Independently verified:

| Artifact | SHA-256 |
| --- | --- |
| Accepted creator, unchanged | `86bfb892bde488511a67df3f6eccc5b88880f542abae927c981a09326322ee9b` |
| Accepted replay.py, unchanged | `35002944ca3983978f7d233c2999130eb6102deda8fbf0053f478a89ec970834` |
| Accepted source-pins.json, unchanged | `830a336ed8b33158635858d5b5568a805fa88facba47ed1adae255756fd05b14` |
| Published-candidate installed-results.json | `505ff138a52fe872c55dcd44d4903d0c916f16fd037128aa5c7a0d7f4d3ae554` |
| Linked prior independent REVIEW.md | `84907a900049150bd66c1f32b2c26e54661a9a2e23c99b1c2244cb60dceae7be` |

The original lab's **public-results.json only** has the exact same hash as the copied installed-results.json. All eight current source hashes match the accepted manifest and all eight reported flat-distribution hashes. No universal LF/publisher-origin assurance is inferred from these exact worktree-byte pins.

## Findings

Public result status is `PASS_SCOPED_SOURCE_FREE_FIRST_ACCESS_PREFLIGHT`; six case records match the accepted recipe:

| Case | Code | Child exit |
| --- | --- | --- |
| Check + approval | preflight_creation_conflict | 1 |
| Ready check | snapshot_only_review_then_approve | 0 |
| Occupied-port check | prerequisite_port_failed | 1 |
| Existing-bundle check | first_access_prerequisite_bundle_failed | 1 |
| Missing NativeFirstAccess check | first_access_prerequisite_sources_failed | 1 |
| Approved missing NativeFirstAccess | first_access_bundle_unverified | 1 |

All six records assert the requested **new** bundle and evidence absent. In the existing-bundle case this does not mean the selected existing flat distribution is absent: the receipt correctly explains new-target absence and unchanged existing distribution. Reported counts are six parent-launched PowerShell entries and one parent fixture bind, not total OS-wide processes/listeners.

The final success report is written only after the unchanged recipe has checked child exit codes, stderr, JSON outcomes, false creation/resources/health fields for check entries, ready protected-first-access false and selected image/subnet, unchanged source/distribution bytes, and the exact parent counts. The receipt reports recipe exit0; the normalized result does not itself contain a separate parent-exit field. Raw stdout/stderr were deliberately not read in this review. No contradiction or evidence/recipe mismatch found.

The ready case is actual canonical storage/Docker prerequisite execution from copied files, not mocked readiness. It proves neither management health nor protected first access. Canonical known-folder Add-Type/cache/temp effects and read-only daemon inspection are explicitly allowed and not hidden by the non-creation claim.

The approved missing-source entry is an early refusal, not positive creator execution. Its generic `first_access_bundle_unverified` code retains the old UNKNOWN catch behavior; this is not misrepresented as successful creation. Missing-eight helper coverage remains distinct from the full CLI missing-NativeFirstAccess case. Manager/core bootstrap errors outside the catch remain explicitly unqualified.

The zero token/desktop values are source-grounded scope declarations, not OS-wide observed counters. The parent audit hook is not a child sandbox/trace. The source-path analysis supports no valid creator, Docker resource creation, ownership/key/capsule issuance, shortcut/COM, private reader, token, desktop, browser or VPN action for these six entries; this review does not claim independent OS-wide absence measurement.

The accompanying source/native/legacy-native summaries preserve 25 baseline/25 candidate Python controls, final23 new native controls, earlier22 overlap, and legacy23 synthetic verifier controls. Prior independent23 overlaps producer23. No summation into new independent obligations or method certification. No private host identities, key/token values or private events were present in the public files read.

The three-increment pilot reassessment is appropriately qualitative: retain targeted prerequisite checks and version-bound reuse; do not claim measured savings, comparable denominators or convergence rounds.

## Holds and handoff

No blocking defect found within the declared evidence scope. Existing source-review limitations remain unchanged. This acceptance does not authorize additional runtime operations or any gate bypass.

Publication/exact owner-feature readback and README-only default-branch indexing remain the coordinator's next custody task, not performed here. Receipt/index pending-review language may now be updated to this verdict; publication must remain pending until verified.

G00 native/latest authority and G17 integrated continuity remain HOLD; G16 publication/readback NOT_RUN here. G12 comparative cost/active-time evidence remains unavailable. Ordinary installation, publisher trust, valid positive first-access creation/capsule, protected handoff/desktop, viewer restrictions, human acceptance, Linux-server qualification, live VPN, full security/accessibility/end-to-end and whole-product acceptance remain open.

Next product work should address the remaining authorized installation/handoff obligation, not repeat the accepted six cases or infer closure from this prerequisite evidence. Reopen affected review on changed pinned bytes, recipe, oracle, environment dependency or operational scope.
