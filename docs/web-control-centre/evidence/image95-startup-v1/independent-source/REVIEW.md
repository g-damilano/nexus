# Independent source/offline review — image95 binding v1

Verdict: **ACCEPT_SCOPED_IMAGE95_BINDING**.

Base verified locally: `d0273e3e8160f2a34a987db03c6575ff2d66b85d`.
Reviewed uncommitted candidate only; this verdict attaches to the exact raw-file SHA256 values below, not a future commit by inference.

## Findings

- Producer exact95 acceptance is reachable only through the existing pinned wheel digest/population/manifest/entry-metadata inspection and the exact new image ID. Old93 cannot describe new95. New95 cannot describe either old qualified image or an arbitrary immutable image. Manifest now records inspected wheel hash rather than the legacy constant.
- Core launch planner admits only the two previous exact IDs plus the supplied exact95 ID. Ordinal equality rejects uppercase, suffix whitespace/NUL and arbitrary IDs; plan remains PLAN_ONLY with no launch authority.
- Compose guard checks exact95 image/wheel conjunction and 95 package properties before loading the core script. Missing, malformed and mismatched counterparts refuse. This is a local binding/custody guard, not package-content requalification or publisher authentication.
- Compose wrapper now supplies the actual requested image to the original planner. Foreign manifests can no longer gain eligibility through the old033 placeholder.
- Legacy93 producer still accepts syntactically valid foreign immutable IDs, as before; launcher now refuses those IDs. This deliberate producer/launcher distinction is not a claim that generation grants launch eligibility.
- Port-preparation planning placeholder is unchanged and grants no launch authority. No runtime, app95, mirror, state schema, authentication, lifecycle, resource ownership, port allocation or subnet allocation change is present in this reviewed diff.

No scoped blocking counterexample found.

## Exact reviewed raw-file SHA256

| File | SHA256 |
|---|---|
| scripts/management_compose_bundle.py | b3e2681d6c7c06549647967dd7452dd73c06bff4d2687803acb74d419878b20a |
| scripts/Start-NexusManagementCandidate.ps1 | eb3798000e8e3c6a6e907c3fee022b4a953fdd1b12e066d1baa1eff68b0d04de |
| scripts/Start-NexusComposeCandidate.ps1 | 0c32f1b8f9784df3f68d4087e907f2b3c69c5e728e96596e3177c75ab6530b3c |
| tests/test_management_compose_bundle.py | 93475d174225fa14b1e8167d5c42fc901daf38b9c78e2e5f646887f60f2b2bea |
| tests/image95_binding_native_v1.ps1 | e19f2e9374b51cfea3739ff4a7dd036908694780148674dbaa0f2e9ecdabe56b |

## Executed evidence

1. Initial `python -B -m pytest ...` could not run: PATH Python312 lacks pytest. No installation or global configuration change made.
2. Supported existing `F:/GitHub/nexus/.venv/Scripts/python.exe`, Python 3.12.10:

   `-B -m pytest -q -p no:cacheprovider tests/test_management_compose_bundle.py -k 'qualified95_image_and_wheel_bundle or old_wheel_cannot_describe_new_image or native95_cannot_relabel_an_old_docker_image or package_manifest_mismatch_creates_nothing or mismatched_wheel_creates_nothing' --basetemp=G:/NexusQualification/image95-binding-independent-v1/pytest-temp`

   Exit 0; seven passing dots, no failures. Existing pytest-asyncio unset-loop-scope deprecation warning. These are 7 selected cases, not a broad-suite replay.
3. Windows PowerShell5.1 AST-only supplied test: `powershell.exe -NoProfile -File tests/image95_binding_native_v1.ps1 -Core scripts/Start-NexusManagementCandidate.ps1 -Adapter scripts/Start-NexusComposeCandidate.ps1 -Root G:/NexusQualification/image95-binding-independent-v1/native`: **18 PASS**, `native/results.json`.
4. Reviewer `counterexamples.ps1`: **12 PASS**, `counterexamples.json`; casing, whitespace, absent/null/array counterparts, non-object package populations, legacy guard-scope compatibility.
5. Reviewer `producer_counterexamples.py`, existing Python3.12.10 with `-B`: **14 PASS**, `producer-counterexamples.json`; 93/95 population cross-product against new, both old, foreign, uppercase, NUL and space image variants. Synthetic wheel pins patched in memory only, never actual artifact qualification. Rejected generation leaves no output.

All reviewer writes stayed in this directory. No full entrypoint execution, Docker, browser, network, private inputs, actual wheel/image inspection, application start, VPN, owner-file edits, global Git configuration, commit, push or publication.

## Scope, authority and frontier

Selected action: independent targeted review of changed binding/eligibility risks. Alternative broad55 replay rejected as unchanged and specifically excluded by delegated scope. Existing broader producer/installed-image evidence is supplied context, not independently rerun or reaccepted here. No summing overlapping evidence into product convergence.

Read public AGENTS/handoff/goal/deployment/approach requirements. Private directive/native method sources intentionally not accessed under delegation; G00/G17 and all separate product/native-method gates remain held. This is independent source review, not method certification or human acceptance. Actual cost/tokens and active elapsed unavailable; no measured efficiency claim.

**Fresh isolated startup: NOT_REVIEWED / NOT_AUTHORIZED by this verdict.** No startup recipe supplied in this review packet. Fresh `10.254.253.16/28` allocation, occupied/previous18898 resource disposition, exact source/recipe pins, old frozen19 HTTP/four-reader oracle applicability, secret-memory handling, fixture lifecycle and actual IPAM evidence require separate review before execution. No subnet availability, resource ownership, release permission or Docker authority inferred.

Parent may integrate only the scoped source binding after preserving these pins and its normal custody gates; any reviewed-file delta reopens the affected review.
