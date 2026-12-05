# Combined graphical95 batch — cold verifier repair

Decision: **ACCEPT_SCOPED_COLD_VERIFIER_REPAIR_AND_FRESH_FLOW**.

Static repair review within the existing combined batch. Prior HOLD, repair disposition and failed actual scenario remain evidence; no prior actual PASS is implied.

## Finding and repair

Read the normalized repository evidence `initial-actual-results.json`, `initial-owned-stop.json` and `cold-verifier-diagnosis.json` under `docs/web-control-centre/evidence/graphical95-integrated-v1/`.

- Saved actual result is HOLD (`product_ui_reported_hold`), with no driver Read/browser/login requests.
- Saved recovery result reports one canonical state call, stopped observation and retained resources. This reviewer inspected that normalized record, not private authority or runtime state.
- The reported cold-process failure matches source: `Get-NexusFirstAccessBoot` calls `Get-NexusOwnedObservation`, whose Docker context query reaches `Write-NexusCandidateEvent`; with no evidence destination the logger calls `.Add` on `NexusEventBuffer`. v3 initialized that buffer only for PREFLIGHT, not cold VERIFY/HANDOFF.
- The exact v3→v4 packaged worker diff moves only the two evidence/buffer initialization lines immediately after manager dot-sourcing, before the stage branch. Both cold stages now have the required logging state. This corrects a normal production flow defect rather than weakening the failing oracle.
- NTFS, input/image/subnet validation, authenticated source/manifest checks, boot comparison, health and desktop gates are retained. No authorization, credential or lifecycle policy changes.
- Existing preflight test now statically requires initialization before the branch. No v4 test execution is claimed; prior eight-case mocked evidence and unchanged UI evidence retain their original ceilings.

## Exact custody confirmed

Bundle: `G:\NexusQualification\graphical95-integrated-v1\candidate-package-v4\Create Nexus`.

- ZIP SHA-256: `02e80f45e02a4725fd1d19800903ccb08f7f16f8a44bd2720e1702e70dbf75b0`.
- Source-manifest SHA-256: `1f6c8efba0c6bfa63c66730c6be099f1965e2b36ac024df1332fe862d8b1b949`.
- Worker blob: `0f682c411a96d5ce481fa65b24d30bd3001f916f`.
- All 13 packaged source hashes match the package record and manifest; all 13 recorded blobs match the current index. Only `CreationChecks.ps1` changes from v3; the other 12 source files, including UI/library/native child, are unchanged.
- Updated recipe `tests/creation95_integrated.ps1` SHA-256: `165ef67897e6c4c8463622081c92f0a1b4d27937cd8534999d661347ee34e408`.

## Fresh-flow disposition

No remaining static blocker found for one fresh v4 integrated scenario at `G:\NexusQualification\graphical95-integrated-v1\actual-v4`, port `18914`, subnet `10.254.253.96/28`, with new generated resource names. Do not reuse or re-sign the failed actual attempt. Its stopped, retained disposition does not turn its UNKNOWN GUI result into success.

Recipe changes are scoped: new allocation coordinates; additional phase/dialog facts; owned-form DrawToBitmap factored into a helper and used for Advanced and review captures. Neither screenshot captures the protected dialog, desktop or token controls. WM_CLOSE remains constrained by exact owned PID/title. Consent, overlap-helper pin, desktop gate, timeout/HOLD behavior, native child custody, authenticated verification, protected401 and canonical owned-stop assertions remain unchanged. Zero Read/browser/login claims remain driver-source-grounded, not OS tracing.

Fresh integration is justified by the concrete cold-verifier production defect. It is not an edge-case retry chain or permission to bypass a failed prerequisite. Record the actual outcome before claiming delivery. Update the existing parent receipt's stale v3 ZIP/port and pending-state text with final evidence; no separate publication is needed.

No application, GUI, Docker, network, token/key or runtime/private-file access, test rerun, source edit or new agent was performed in this review. Raw authority stays private on G:. Viewer, native-method/human, normal installer/public-trust, login/browser, live VPN and full accessibility/usability/whole-product holds remain separate and unchanged.
