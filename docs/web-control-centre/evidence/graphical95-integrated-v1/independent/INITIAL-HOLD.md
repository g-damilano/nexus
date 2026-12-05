# Combined graphical95 source, tests and actual-recipe review

Decision: **HOLD** — one bounded production regression must be corrected before the proposed actual scenario.

Independent reviewer: separate subagent; static/read-only inspection only. No GUI, qualification cohort, Docker, network, token/key operation, source edit, publication or additional agent was run. This is not native-method certification or human acceptance. Private methodology was not recovered in this review; existing G00/G17 and viewer holds remain unchanged.

## Exact reviewed inputs

- Repository HEAD: `d17a85dbbb3830c96f2b1d17d8ab43769eb6f95a`, confirmed locally.
- Four staged production files only: `scripts/creation-v1/{CreateNexus.ps1,CreationLibrary.ps1,CreationChecks.ps1,CreationNative.cs}`.
- Candidate: `G:\NexusQualification\graphical95-integrated-v1\candidate-package-v2\Create Nexus`.
- Archive SHA-256: `22b6f9ceea6085588ad847644a30bfc819a838a3a82f9af4af2495789e5522a7`.
- Source-manifest SHA-256: `7d6a0ba8c02faea9f2241e3a9fffde26c06bda0c7eb85c9f63d24b202445429a`.
- All 13 packaged source-file SHA-256 values matched the package record; all 13 recorded Git blobs matched the current index. These are local byte-custody checks, not publisher authentication.
- Actual recipe: `tests/creation95_integrated.ps1`, SHA-256 `ddc2ea9b395be0071d1cc72c1c8326c2eaad5220952d941b636286d438517540`.
- Read saved `baseline-early/result.json`, `candidate-early-v2/result.json` and `candidate-preflight/result.json` beneath `G:\NexusQualification\graphical95-integrated-v1`. No closed tests were replayed. Each early result actually has four records (including the real-form/synthetic-creation record); preflight has eight passing records. Their mocked/synthetic ceilings remain explicit.

## Blocking finding: removed NTFS gate

`CreationChecks.ps1` formerly required `(New-Object IO.DriveInfo('G:\')).DriveFormat -ceq 'NTFS'` during PREFLIGHT. The staged refactor removes this assertion while the UI still promises “G: NTFS only.”

The replacement `Test-NexusCandidatePrerequisites` (`scripts/Start-NexusManagementCandidate.ps1:305-331`) delegates storage to `Test-NexusCandidateStorage` (`:177-220`). That function checks Windows/architecture, G: placement, parent/reparse state, space and Docker storage location, **not filesystem format**. `Test-CreationPath` likewise does not check format. Thus the formerly fail-closed filesystem prerequisite is no longer enforced by this preflight. This contradicts the stated unchanged-gates scope; a later ACL failure is not an equivalent NTFS gate.

**Earliest bounded fix:** retain the original explicit NTFS assertion in `CreationChecks.ps1` alongside the canonical prerequisite reuse. Do not redesign storage or introduce a new guard framework/cohort. Repackage the changed worker with the existing packager, retain the old candidate/failure history, and bind the integrated run to the resulting exact manifest/archive. This review does not authorize executing the currently reviewed candidate.

## Other reviewed seams — no additional blocker found

- Defaults remain legacy033 and blank subnet; current95 is explicit and Advanced begins collapsed. `Get-CreationInput` captures image/subnet at Check; controls become frozen and the review and attempt record use the captured object. The local `$currentImageId` fixes the timer-closure review-label issue without a new policy.
- Six-argument native overloads propagate both selected values through PREFLIGHT/CREATE/VERIFY/HANDOFF; old four-argument entry points retain legacy defaults. Arguments use the existing quoting implementation; blank subnet is omitted.
- Worker input is saved before manager dot-sourcing, the two creator images are compared Ordinally, and canonical launch-plan validation precedes storage/Docker checks. VERIFY/HANDOFF compare authenticated image and subnet presence/equality against the requested plan before existing boot/health and explicit protected access.
- Existing saved tests cover defaults, current choice, review text and frozen controls; the eight preflight records include current95 and invalid-public-subnet rejection before storage/query calls. This is not actual Docker qualification. Their scope does not establish full fault-matrix/a11y acceptance.
- Normal candidate creation uses actual GUI controls and the existing canonical creator, not operator CLI/JSON editing. This is a restricted source-free candidate workflow, not ordinary installation or public-trust delivery.
- Recipe uses the real form and fixed owned native children; explicit consent precedes mutation. Review capture is only owned-form DrawToBitmap. Handoff uses the real protected-dialog gate; the helper sends only WM_CLOSE after matching the owned PID and exact title. No Read, Reveal or browser action is requested.
- Recipe timeout records HOLD and does not kill a mutating child or drop its custody. Failure waits for the existing registry to release before parent close; no blind cleanup, adoption or retry. On success it checks authenticated image/subnet, protected HTTP 401 without redirects/body consumption, canonical owned Stop with one state call, and fresh authority/observation.
- Zero token-read/browser/login counters are driver-source-grounded, not OS-wide tracing. No live VPN, login or browser-handoff success may be inferred.

## Disposition

After the single gate restoration, continue the same combined batch and one integrated actual scenario, not another micro-qualification project. Preserve the prior rejection and the newly reported permitted desktop context separately; do not bypass or alter the desktop gate. Keep all raw actual authority private on G:. Publication, ordinary installer/publisher trust, broader usability/accessibility, human/native acceptance, viewer and whole-product claims remain outside this decision.
