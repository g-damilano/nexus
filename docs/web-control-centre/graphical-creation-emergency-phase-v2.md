# Emergency v2 — qualifier partial-report pipeline nonreturn, HOLD

Receipt 2026-12-04. Exact base
`962699b0acec20414459fee34d74c8f62685ce49`.
**One instrumented attempt; HOLD, not CA-GUI-01 closure.**
Production and original oracle unchanged. No repair implemented.

## Frozen inputs / exact observation scope

[`Source identities and phase facts`](evidence/graphical-creation-emergency-phase-v2/qualification.json).
All13 payloads match962 and38b exactly. Source-only ZIP:
`bce7cfc2419929fbcb4dccc3235f5409caf5369fb7fe24351bae03c72df55342`.
Original `ad2537439101f986556fd36396967b2e01b49d69e2e8ace9c57197f3c92d0671`
oracle is unmodified. Executed separate instrumented SHA:
`09747f86f34b2c816ed076abef225b293a70a5ef31ed6d552d57ea5f9980b82b`.
Both LF flags and before-execution freeze retained.

[`Oracle diff`](evidence/graphical-creation-emergency-phase-v2/oracle-phase.diff)
and [`runtime reference diff`](evidence/graphical-creation-emergency-phase-v2/runtime-phase.diff)
contain fixed synchronous phase appends only. V2 reverse-removal recovers v1;
v1 reverse-removal recovers original oracle/production bytes exactly.
No new handler/yield/sleep/close/exit override/catch policy/condition/state
injection. The original custody predicate is evaluated once; TRUE is logged
inside its original branch, not by another getter. This is an observed Boolean,
not a raw count or private job projection.

**Existing-oracle caveat:** ad253 already replaces the source final `exit 1`
with `Phase=9`. That original test behavior is preserved, not added/modified.
`WRAPPER_CATCH_TAIL_BEFORE_ORIGINAL_EXIT_SITE` therefore identifies the source
site; it does **not** prove an exit instruction executed.

## Discriminatory trace

One native `-File ... -Cohort Emergency` attempt, genuine desktop predicate.
All50 possible marker labels were frozen;43 were observed, each once.
The complete ordered trace is retained in JSON and `completed-phases.txt`.
The published list uses canonical LF; its hash and the raw native phase-log
hash are recorded separately.

Observed continuation:

- Original Dispose and primary modal returned; primary teardown and wrapper
  catch completed, as in v1.
- Emergency modal returned. Emergency finally entered, original custody-zero
  condition was **true**, poll Stop/Dispose and fallback Dispose each returned,
  and emergency finally exited.
- Source wrapper tail site and **ORACLE_AFTER_ENTRY** were reached.
- Oracle driver Stop/Dispose and finally each returned.
- Execution reached the AFTER markers for original critical-custody,
  event-population and attempt-population guards; none of their failure-branch
  markers appeared. No predicate or throw was suppressed.
- Event-file read and result-record Add returned.
- Last completed marker: **`ORACLE_BEFORE_PARTIAL_RESULT_WRITE`**.

The unmatched AFTER is around this **original test reporting pipeline**:

```powershell
@{outcome='PARTIAL_SYNTHETIC_GUI';results=$records.ToArray()}|ConvertTo-Json -Depth 10|
    Set-Content -LiteralPath (Join-Path $Root 'partial-result.json')
```

Thus this instrumented run's remaining nonreturn is within that pipeline,
**not** original Dispose, emergency-finally cleanup, entry return or driver
teardown. The phase-only constraint preserves the pipeline intact, so the
trace does **not** distinguish JSON conversion from the writer/provider.
No partial file existed at exact-host readback; no body was read.
No final result/host exit, release qualification or full oracle PASS is inferred
from the continuation markers. Source assertions remain what they were.
Observer30s HOLD and enclosing120s/background nonreturn retained; no retry,
increased timeout or process/UI mutation.

## Minimal next proposal — test data/report boundary, not production

Source-grounded hypothesis, **not confirmed cause**: the record stores
`Get-Content` event strings directly as `fixture_events`. Windows PowerShell5.1
can carry filesystem-provider ETS annotations on these objects; deep JSON
conversion may traverse more than the intended scalar event values.
No object/property dump or new metadata traversal was performed here.

Propose one bounded pure owned-file diagnostic first: compare only CLR types,
property **names** and scalar line equality/order between original Get-Content
and direct ReadAllLines, with no raw provider/job/state values or deep metadata
serialization. Separately verify primitive-only report serialization and
ordinary fresh G: writing. Do not lower JSON depth or skip a predicate.

**Only if supported, separate approval for the smallest test-only repair:**
replace the fixture event read with direct `IO.File.ReadAllLines` plus the same
nonempty-line filter, preserving the exact file/value/order and every event/
attempt/custody oracle. Prove value parity on synthetic events before replay.
Keep original ad253 and failed reporting pipeline immutable. No adapter/core/
release-policy fix is justified by this trace. Proposal not implemented/run;
do not normalize an unknown result into PASS.

## Host disposition and holds

Exact PID/path/CLI/creation was verified once; one direct `conhost.exe` child
was present. No original/native fixture PowerShell child was present at that
readback, but OS absence is not EOF/release proof. Host retained pending parent
authority; no Kill, tree/child stop, normal Close, managed stack or raw error
capture. Exact identities/CLI:
`G:/NexusQualification/creation-emergency-phase-v2-private-v1/run-v1/host-readback-private.json`.

Old35252 and its helper are absent by the parent's ONE-stop proof, retained
separately. That cleanup/observer exit is known parent test-host cleanup,
**not product release**. Current retained host is a different attempt.

Private root contains frozen raw source, package, generated probe/diffs,
phases and fixture hashes. All compiler/cache/runtime/output stays on G:.
PREFLIGHT/CREATE/four synthetic create/start labels only; no VERIFY/HANDOFF,
Docker/HTTP/socket/port/token/browser/clipboard/VPN/infrastructure/new image,
other-owner or old-lab action. No full/native114/old18/independent2 repeat.
No broader GUI/WSH or actual creation. Local commit only, no push; pause for
parent cleanup/review. CA-GUI-01, independent affected qualification, human/
shipping/installer/native-method/full-product gates remain held.
