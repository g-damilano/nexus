# Final independent static public driver/evidence review

Verdict: **ACCEPT_SCOPED_FIRST_ACCESS95_EVIDENCE**

Freeze resolved locally: `aaa9fbefc90cbbaea580ac76501b3fa6b5dfbdb6`; base `1fb379e7e5068088b7871b352fa2b9da31883fbd`. Review date 2026-12-05. Static/local reads only: no Docker, network, private inputs, desktop, owner edits, additional agents, CLI replay or test replay. Only this report written.

## Reconciliation

- Clean status observed; scoped working-tree diff against freeze empty. Production-path diff against base contains only `scripts/first-access-v1/New-FirstAccessCandidate.ps1`.
- Creator worktree SHA256 remains `3e75c2625ee3cc5e2a11ebe7beacb2c0ff5b55ada362a568c99f4030f003b0fb`, matching original acceptance. LF-normalized SHA256 `89ad0bdcdba4d3a79ed05572994f5c90869e1f3e2dbb43c0c95df39532043d54` independently recomputed. Manager/core LF variants also match the finite public pins (`86b80e09fbf06a720e969360438d84a4461eba311c5ce78ff7d9f23e99deb691`, `da78060a4059e83b271e31e734cb97da14440705caed0ff956a6603daa30463e`).
- Public independent REVIEW is byte-identical to my original report: SHA256 `2290b1fe0bddec7514c8d540c1148435200e0815c56656dbf20f2e9d2d6cc708`.
- Public independent results, public native results and my original replay results are byte-identical: SHA256 `36000e44ff86d31b40e470b377607f5337ba683420a601c8096d5e72694dbe05`. Receipt correctly discloses overlapping 23-case populations, not 46 unique cases. Prior report's synthetic-seam and oracle qualifications remain applicable.
- Public CLI result digest independently matches `1eff77333c8888cf0eb30b35a833f01d421bbbda45b031cb5b710ceb9a4e0877`. Its three cases/source hashes align with the driver. Python 25/25 results remain implementer-supplied facts, not independently rerun in this review.

## Negative-only public driver

Read `docs/web-control-centre/evidence/first-access95-binding-v1/cli_refusals.py` in full (worktree SHA256 `41675eee0b7295a57f9271a4a29d1923fb7a1589b652f60f487aaaf1ccac660e`). Repository resolution is correct for its committed location. Pins cover creator, manager and core before any child execution, with equality recheck afterward. Only three fixed loop entries construct child commands: current95 without consent, approved unsupported image, approved current95 with invalid instance descriptor. No valid approved positive creator invocation is constructed.

Parent audit guard permits only active exact PowerShell executable/serialized argv/cwd/environment and at most three subprocess starts; socket audit events and os.system/os.posix_spawn are rejected. This is a Python-parent guard, not an OS sandbox or descendant trace. Pinned source inspection places each intended failure at consent/image/canonical descriptor validation before storage/bundle/authority writes. Result assertions require generic UNKNOWN/first_access_bundle_unverified, exit 1, empty stderr and absent requested bundle/evidence; captured public result is consistent. No assertion of exact internal refusal code or observed child-wide nonactivity is warranted.

Operational limitations are nonblocking for this historical static receipt: Python assertions require optimization disabled (documented ordinary command supplies no -O); inherited environment and PowerShell descendants are not comprehensively sandboxed; timeout records uncertainty and raises rather than proving child termination. Do not promote this driver to a general safe positive-execution harness. The public receipt accurately bases no-signing/no-Docker/no-shortcut/no-token reachability on pinned source plus filesystem absence, expressly not OS-wide tracing.

## Scope and handoff

No blocking discrepancy found in public receipt, original independent provenance, source identity, or negative-only guard. Existing schema, source/host/provenance checks, old image/GUI defaults and desktop/viewer gates are unchanged. Public command is explicitly syntax only, not execution release. Direct creator default bridge allocation remains held and is not Compose's explicit-subnet seam.

Acceptance does not establish actual95 positive capsule issuance/private IO, normal GUI/installation, human/security/accessibility acceptance, G00/native certification, full G17 or MVP. No original operator-burden reduction is inferred. Existing holds remain. Remote G16 exact publication/readback, owner approval and README-only main update remain parent responsibilities; no remote state was checked or changed here.
