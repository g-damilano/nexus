# One cold Initialize-only case — actual desktop gate rejection

**Classification: `ACTUAL_FIRST_ACCESS_DESKTOP_GATE_REJECTED`**

Origin: `scripts/first-access-v1/FirstAccess.ps1:28`.

One fresh native PowerShell5.1-STA process dot-sourced the exact production
`CreateNexus.ps1` and called **only the real `Initialize-Creation`**. No mocks,
function rewrites or gate bypass. Dot-source entry guards were read and pinned
for CreateNexus, FirstAccess, manager and core before execution; none invokes
its product entry when dot-sourced.

## Actual Boolean stage facts

- PS5.1, STA, UserInteractive and both cold-type checks: **true**.
- CreateNexus dot-source returned; Initialize-Creation attempted: **true**.
- FirstAccess native type loaded: **true**.
- Actual FirstAccess desktop gate rejected: **true**; initializer returned: **false**.
- CreationNative Add-Type reached: **false**.
- Diagnostic completed normally, host exit0, both redirected EOFs, host absent
  and no retained direct children: **true**. This diagnostic exit0 is **not**
  initializer/product success.
- Production13, manifest/ZIP/package and diagnostic source bytes unchanged
  before/after: **true**.

The complete actual exception type/message, InvocationInfo and stack are
retained privately. No raw exception, private path, log, state or CLI payload
is published. The specific underlying reason that Desktop.Available rejected
this context is not established. Nor does this cold case establish the cause
of earlier WSH failures.

## Repair assessment / stop

**Proposed production edit: none justified by this evidence.** Preserve the
existing desktop gate. Satisfying its intended launch-environment prerequisite
is not equivalent to bypassing or rewriting it. The case establishes a real
initialization rejection, not a defect in the gate or authority to alter it.
No source repair, follow-on Form/WSH run or further probe was performed.

No ShowDialog/WSH/Check/Create/product-child/token/Docker/browser/clipboard/live
operation or earlier suite replay. All existing failure/owner history remains
unchanged. Actual creation CLOSED; no installation or human acceptance.

[Exact diagnostic/replay source identities, package pin and Boolean facts](evidence/graphical-creation-initialize-origin-v1/qualification.json).
External sources: `tests/creation_initialize_origin_v1.ps1` and
`tests/creation_initialize_origin_replay_v1.ps1`. Replay requires a fresh frozen
G: root, process-local G: TEMP/TMP/LOCALAPPDATA/cache and explicit authority;
the latter source accepts `-EvidenceRoot` rather than embedding private paths.

Stopped after the one case. Parent owns further decisions, integration/index;
main viewer work remains independent.
