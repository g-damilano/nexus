# Independent SOURCE/OFFLINE review — installation prerequisite mode

**Verdict: ACCEPT_SCOPED_INSTALLATION_PREFLIGHT_SOURCE**

Base: `8b8ad40c2e7bbab8dc4a6e1709eb185a14639d0b`.
Independent reviewer; no implementation changes, subagents, Docker commands,
network/bind operations, real host prerequisites, desktop/GUI execution, private
inputs, token/state reads, or owner-file writes. All reviewer artifacts are under
`G:/NexusQualification/installation-preflight-independent-v1`.

This verdict accepts only the frozen source below and its offline contracts.
It does not accept a future recipe, issue a resource-gate release, certify
installed behavior, or close ordinary installation/protected first access.

## Frozen source identities (SHA-256, actual worktree bytes)

| Source | SHA-256 |
|---|---|
| `scripts/Start-NexusManagementCandidate.ps1` | `a2d8fd9a56ac0f96b8de3ef42d27a9547e4695f004e09f5682efe641bb4744fd` |
| `scripts/Start-NexusComposeCandidate.ps1` | `53a15b55084311c189813a5fd3017b8e060b829c18bc62133711a011e8808aba` |
| `scripts/management_compose_bundle.py` | `ce0e8ab092c21b70100e0c056a037bec68318b523112e9cdd0de023f4ccbb7f4` |
| `tests/installation_preflight_native_v1.ps1` | `664e91f3479cfedfb14fc8b4c1fcb3b1db3a10b9d22d04423553ff1beb8897e2` |

Raw Git baseline core exported locally from the exact base:
`ca671da0ec42319e247b31bf14e9c7678bc8e2f14e5824fb9c56c66b3895c7e3`.
Frozen copies are in `source/`; `source-hashes.json` records the same identities.
The independent Python hash witness verified all four against the owner checkout.
Later owner receipt/evidence/attribute edits observed in status are not reviewer
work and are not covered by these source pins.

## Findings

1. Shared precreation checks preserve the original validation text modulo
   whitespace and the phase assignments. Existing approved creation still calls
   these checks before creating evidence or Docker resources. The complete
   existing creation/cleanup tail from `New-Item` onward is unchanged after only
   LF/CRLF normalization. No new creation authority is derived from readiness.
2. The new ninth Boolean defaults false. No-consent calls without the new mode
   remain plan-only, without host/Docker checks. Combining mode and approval
   refuses before even planning; invalid qualified-image plans cannot reach
   external checks.
3. Snapshot success has explicit false creation/resource/health/protected-access
   facts, retains a non-authorizing plan, and states that it reserves nothing.
   No nonce, ownership, token, or state material is returned. A subsequent
   approved call reruns prerequisites and refuses newly failed storage.
4. Failure phase is selected from a fixed allowlist. Recovery is fixed text,
   not raw exception/daemon output. Actual event-buffer writes using the real
   event function were exercised behind fake external seams: success and
   malformed/null/exception failure paths clear the buffer and do not persist it.
   A previous evidence sink is reset before the snapshot.
5. Compose captures the new switch before core dot-sourcing and forwards that
   captured Boolean. Its existing version interception checks Compose
   availability. Direct core execution is not newly represented as a separate
   Compose check. The exact-image allowlist, local-context predicate, image
   contract, freshness checks, and exclusive loopback bind/release implementation
   remain the existing predicates; actual host execution is NOT_RUN here.
6. Generator README exposes the source-free PowerShell command and the
   non-authorizing snapshot boundary. Synthetic generated bundle witnesses verify
   byte-exact launcher copying, matching manifest hashes, unchanged qualified95
   population/image binding and least-privilege loopback-only contract.

No blocking source defect found within this scope.

## Replay and retained failures

- Supplied `installation_preflight_native_v1.ps1`: **22 PASS** against the frozen
  core and exact exported baseline, external storage/Docker/port seams fake.
  Result: `supplied-native/results.json`.
- Additional independent AST/fake-seam witnesses: **19 PASS**.
  Script: `independent-native.ps1`; result: `independent-native-results.json`.
- Independent Python generated-bundle/custody witnesses: **3 PASS / 0.40 s**,
  supported Python **3.12.10**, `safe_pytest.py`, guard blocked events **[]**.
  Inputs are synthetic wheel/manifest and an inert adjacent port-helper fixture,
  not private artifacts or a real installation.
  Script: `test_independent_preflight.py`; outputs: `pytest-output.txt`,
  `pytest-results.xml`.
- Initial independent native attempt failed at the first unchanged-tail
  comparison because raw Git LF was compared to worktree CRLF. Retained in
  `initial-failure.json`. Reviewer oracle corrected only newline normalization;
  no application edit or altered semantic expectation. Subsequent 19 witnesses
  pass. No product failure inferred from this reviewer custody issue.
- Parent-reported baseline57/candidate57 are NOT independently rerun or
  represented as this review's before-edit evidence. The review uses the frozen
  exact baseline extraction and focused independent witnesses instead of another
  broad repetition. Test families overlap; counts are not additive product credit.

Commands:

```powershell
powershell.exe -NoProfile -NonInteractive -File .\source\installation_preflight_native_v1.ps1 -Core .\source\Start-NexusManagementCandidate.ps1 -Baseline .\baseline-core.ps1 -Root .\supplied-native
powershell.exe -NoProfile -NonInteractive -File .\independent-native.ps1
```

From the owner checkout, with `LOCALAPPDATA` set to this review root and
`TEMP`/`TMP` set to its `Temp/opencode` (review-owned synthetic test storage only):

```powershell
& 'F:/GitHub/nexus/.venv/Scripts/python.exe' -B -P scripts/safe_pytest.py G:/NexusQualification/installation-preflight-independent-v1/test_independent_preflight.py -q -o addopts= -p no:cacheprovider -p loguru -p scripts.egress_diagnostic_test_cleanup --junitxml=G:/NexusQualification/installation-preflight-independent-v1/pytest-results.xml
```

PowerShell: **5.1.26100.9818**. Existing pytest-asyncio fixture-scope warning retained.
Reruns need fresh destinations for the supplied test's exclusive root creation.

## Boundaries and next frontier

Existing `scripts/creation-v1/CreationChecks.ps1` already has an older GUI-child
PREFLIGHT path. It was not edited or executed. This is consolidation of canonical
current-Compose precreation validation with an explicit pre-consent, phase-specific
API/CLI, not the first prerequisite check ever or a duplicate GUI framework.
The older source capsule and its held creation gate remain separate.

No packaged application95, root mirror, manager, backend/auth/schema/default or
credential-persistence change is in the inspected diff. No zero-OS-writes claim:
the unchanged actual storage check's Add-Type may use canonical compiler temp.
The accepted claim is no Docker/state resource mutation by the new snapshot path,
not that the OS cannot perform incidental writes.

The parent's proposed actual source-free positive/occupied-port/conflict cases
and one fresh canonical95 create/health200/protected401/final-Stop composition
remain **NOT_RUN / NOT_RECIPE_REVIEWED** here. They need their own exact driver,
artifact pins, fresh allocation/freshness checks and explicit one-attempt release.
No 19-auth/private-read replay is requested by this review.

Desktop gate `b6f...`, viewer restrictions, ordinary protected handoff, publisher
trust, Linux-server/full product/security/accessibility/human/live VPN acceptance
remain open. Private directive and native authority were not recovered under the
explicit no-private-input scope; bounded source review substitutes only, no native
method certification or G00/G17 closure.

Approach choice: focused source/failure/custody witnesses selected over another
broad unchanged regression or touching the held GUI. Dependency unlocked:
independent source acceptance for a separately reviewed current-Compose CLI
qualification recipe. Active/wait time and provider/token/compute cost unavailable;
no comparative-efficiency claim and G12 measurement remains held.
