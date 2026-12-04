# Outer ancestry preparation HOLD — bounded read-only diagnosis

Checkpoint `4c4bf769fd8611acc939fa9e022c95cabc6091bf` remains accurate.
No new process query loop, entry/GUI/native/WSH launch, cleanup or test replay.

## What is established

Frozen private `observe_one.ps1` still matches SHA256
`020c6b075defc9b5a058f37f3e58d14fad47cc792749ca18020d6273ca99ae02`.
Its only explicit `parent_identity_unavailable_no_launch` throw follows a
false/empty CIM lookup inside the upward ancestry walk (lines17–23).

- The loop starts at the outer wrapper's own `$PID`, then follows parents.
- PID0 is excluded by the loop condition; it was not queried.
- An exception from CIM is distinct from the explicit empty-result throw.
  The saved failure supports **empty lookup**, not an established access error.
- The partial chain is assigned only in memory, and written only after the
  whole walk. No partial-chain file, observer identity or attempt marker exists.
  The wrapper has returned; its transient local variables were not retained.
- Consequently the failed PID, iteration, immediate-parent versus older-
  ancestor distinction, and reason for disappearance are **UNKNOWN**.
  A terminated ancestor is plausible, not proven. No historical reconstruction
  from a new query is attempted.
- The walk also has a16-iteration cap without asserting root reached: it is not
  a qualified complete-ancestry proof even on its success path.

[Verbatim lookup excerpt](evidence/graphical-creation-outer-ancestry-diagnosis/original-lookup.txt)
contains only parameter/variable references, no substituted private paths or
CLI values. Full source remains frozen privately.

## Ownership boundary and smallest proposal — NOT APPLIED

Complete ancestry above the outer wrapper was an **unnecessary ancillary
context gate introduced by the outer procedure**, not a requirement of the
frozen v2 entry. Older ancestors neither supply the wrapper's launched
`Process` handle nor own its redirected stream reader objects. Missing older
ancestry alone cannot establish loss of ownership of that direct child.

Propose replacing only the upward context walk with **one lookup of the
current outer wrapper**, immediately preserving its identity. Missing,
ambiguous or incomplete self identity must still HOLD before launch.
Do not enumerate older ancestors. This is an explicit proposed replacement
of the former hard preparation gate, not a silent relaxation or an applied fix.
Keep the existing record shape/destination, source hash checks, one-attempt
marker, direct launch/handle custody, child checks, stream drains and all
observation bounds unchanged. No implemented source/report change here.

The wrapper's own directly launched frozen observer remains the ownership
boundary; its identity/source/creation/full CLI must be retained. The actual
frozen v2 entry still requires its immediate WScript parent/child relation,
exact original WScript fullCLI, exact app source/path/creation/CLI, existing
graph and guarded initial no-job UI state. Actual exit0 and **both internal**
EOFs remain necessary. Outer stream EOFs cannot substitute for internal EOFs.
The proposal does not modify or certify any of those existing checks.

The tiny [pure proposal model](evidence/graphical-creation-outer-ancestry-diagnosis/proposal-controls.py)
has three positives (self only, parent0, unavailable older parent) and seven
negatives (missing/wrong/ambiguous self or unavailable identity fields).
It tests only the proposed preparation decision on synthetic values, not
Windows lookup behavior, the original observer, ownership integration or
launch capacity. No new framework, native adapter, pytest or timeout.

## Stop / preserved state

[Evidence and control results](evidence/graphical-creation-outer-ancestry-diagnosis/qualification.json).
Original preparation HOLD/unknown record is untouched. Production13,
original/v2 guards, inspector, oracle, reports and timeouts are unchanged.
Affected4/4 and pure761/761 are not replayed; original WSH HOLD/exit1/missing
internal EOF remains. No raw CLI/logs or test-output fingerprints published.

**Concrete blocker:** no safely recorded failed ancestry identity exists;
the frozen outer gate remains unchanged and cannot be approved from this
diagnosis. Parent must assess the narrow proposal before any preparation or
launch. No new launch authority assumed; actual creation CLOSED. This hold
does not require blocking independently authorized product work.
