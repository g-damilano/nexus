# Independent source/offline review

Verdict: **ACCEPT_SCOPED_FIRST_ACCESS95_BINDING**

Reviewed 2026-12-05, independently of implementation, against working tree HEAD `1fb379e7e5068088b7871b352fa2b9da31883fbd`. Only production modification observed: `scripts/first-access-v1/New-FirstAccessCandidate.ps1`; new test: `tests/first_access95_binding_v1.ps1`. No repository edits, publication, network, Docker, live authority, desktop initialization, application-key or token access performed by this reviewer.

## Findings

- No blocking source defect found in this bounded change. Default remains exact old033; appended optional ImageId does not retarget existing GUI/default callers.
- Request captures image before manager/core dot-sourcing resets parameter variables. Inspected both dot-source parameter blocks: neither overwrites `$request`. Launch reads `$request.Image`, including after the second bundled manager dot-source.
- New pure gate admits exactly old033 and current95 using Ordinal comparison; EF93 remains excluded from fresh first-access creation. Canonical descriptor validation is reused before storage probing or bundle writes, after explicit approval.
- Existing real manager dispatch passes selected image to canonical launcher and ownership-plan construction. Existing schema-1 ownership authenticates image as part of complete manifest bytes; first-access capsule authenticates ownership manifest digest and eight file digests. No new signing policy, adoption, re-signing of existing resources, key persistence or token behavior is introduced.
- Reader uses broader pre-existing canonical allowlist; this change does not tighten or expand existing reader policy. Creator's EF93 exclusion is not a claim of a new reader-level EF93 prohibition.
- All source differences outside the bounded insertion/parameter/capture/dispatch changes were absent in the inspected production diff. Desktop/private-pipe/browser gates remain unchanged.

## Independent replay

Command (PowerShell executable, NoProfile, NonInteractive):

```text
powershell.exe -NoProfile -NonInteractive -File tests/first_access95_binding_v1.ps1 -Creator G:/NexusQualification/integrate-ux-docker-v1/scripts/first-access-v1/New-FirstAccessCandidate.ps1 -Core G:/NexusQualification/integrate-ux-docker-v1/scripts/Start-NexusManagementCandidate.ps1 -Manager G:/NexusQualification/integrate-ux-docker-v1/scripts/Manage-NexusManagementCandidate.ps1 -Helper G:/NexusQualification/integrate-ux-docker-v1/scripts/first-access-v1/FirstAccess.ps1 -Root G:/NexusQualification/first-access95-independent-v1/replay
```

Exit 0; **23 PASS**, exact case results retained in `replay/results.json`. Real AST-extracted creator launch expression reaches real owned dispatcher and intercepted launcher for both image choices. Real MAC/schema/capsule verifier functions execute over synthetic metadata and in-memory random test key, with copied actual eight assets. No positive creator execution or real authority creation occurs. Test key cleared in finally.

Oracle limitations: expected-negative cases accept any thrown exception, not exact failure codes; AST ordering checks are textual and not full creator execution. These are limited refusal/structure evidence, strengthened here by direct code review and successful paired valid fixtures, not proof of runtime launch or host ACL behavior. The reported zero-call counters are fixed report fields, not general runtime instrumentation; safety judgment rests on inspected extracted-function/stub call graph and no complete creator entry. Python baseline results supplied by implementer were not independently replayed in this review; no Python source changed.

## Exact reviewed bytes (SHA-256)

| Path | SHA-256 |
|---|---|
| scripts/first-access-v1/New-FirstAccessCandidate.ps1 | 3e75c2625ee3cc5e2a11ebe7beacb2c0ff5b55ada362a568c99f4030f003b0fb |
| scripts/Start-NexusManagementCandidate.ps1 | a2d8fd9a56ac0f96b8de3ef42d27a9547e4695f004e09f5682efe641bb4744fd |
| scripts/Manage-NexusManagementCandidate.ps1 | 314ab91148bc5bdaba3428894578f4bf06acb6b6dc9a10d05f8336714fa787cb |
| scripts/first-access-v1/FirstAccess.ps1 | c25a9a2df11a073fc941b14f4065988aa6aead9fc9f0422d8751c877d5ff65b4 |
| tests/first_access95_binding_v1.ps1 | a6bdc7d4fcb49d210a79db0d1f72f2766dbc49ca1f14a272e9e407dc12d8fffe |

## Qualification ceiling / handoff

Acceptance is source/offline image/request/authenticated-schema compatibility only, not actual current95 first-access IO, token viewing, graphical creation, human acceptance, full MVP or normal installation. Direct owned creator still lacks explicit subnet interface; actual fresh-launch default-pool path remains held. No existing resources may be retargeted using this acceptance. G00/G17 native-method, human, desktop/viewer and integrated installed replay holds remain open. Private directive/native authority was not recovered in this offline review; no native-method certification claimed. Initial Git ownership refusal was handled using command-local safe.directory only, without global configuration change. Commit/publication/readback belong to parent session and were not performed here.
