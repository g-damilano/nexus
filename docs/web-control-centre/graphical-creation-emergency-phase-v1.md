# Emergency transition — one phase-only diagnostic, HOLD

2026-12-03. Base `7bce069c398604be79273e483f28eb2a8a8b3f05`.
**HOLD. CA-GUI-01 is not closed. No production repair/change.**

## Original authority and exact observer diff

[`Source/freeze/phase facts`](evidence/graphical-creation-emergency-phase-v1/qualification.json).
All13 packaged payloads remain exact7b/38b source. New source-only ZIP:
`3fff01a59059c682cb3725c6dfb4ed101b0ddb58e9938ce2498918dca4bb5d89`.
Original oracle SHA-256 remains
`ad2537439101f986556fd36396967b2e01b49d69e2e8ace9c57197f3c92d0671`.
It is retained unmodified; the executed phase copy is explicitly separate.

`tests/creation_emergency_phase_probe.py` generates fixed synchronous
AppendAllText statements at an absolute fresh owner-private G: path. Exact
[`oracle diff`](evidence/graphical-creation-emergency-phase-v1/oracle-phase.diff)
and [`runtime reference diff`](evidence/graphical-creation-emergency-phase-v1/runtime-phase.diff)
are preserved. Removing the observer additions recovers original oracle and
production bytes exactly, checked before execution.
Instrumented oracle SHA-256:
`0d8a12bbb138956a8f6780bc0a269a8b0aa4ce5252732c1101a36a155d615323`.

Runtime function/wrapper extraction, original disposal, predicates, assertions,
factory, desktop gate, timers/intervals, exception handling, Close policy,
native release and source authority remain unchanged. No new native pending
query; the original pending guards remain. No new UI handler, yield, sleep,
message pumping, private job/state injection, raw input/error payload or
exception swallowing. File appends still impose observation overhead; absence
of explicit scheduling changes is not a zero-perturbation claim.

## One execution and exact completed sequence

Source/test/phase copy/diffs were frozen unexecuted using both Git LF flags.
Only one native `-File ... -Cohort Emergency` phase attempt was made.
Original executable package is never overwritten by the runtime reference.
The generator initialized an empty phase file before execution.

The recorded sequence is exactly:

1. `PRIMARY_BEFORE_MODAL`
2. `TEST_BEFORE_ORIGINAL_DISPOSE`
3. `TEST_AFTER_ORIGINAL_DISPOSE`
4. `PRIMARY_MODAL_RETURN`
5. `PRIMARY_FINALLY_ENTER`
6. `PRIMARY_BEFORE_CALLBACK_STOP`
7. `PRIMARY_AFTER_CALLBACK_STOP`
8. `WRAPPER_CATCH_ENTER`
9. `EMERGENCY_BEFORE_FORM_CREATE`
10. `EMERGENCY_FORM_CREATED`
11. `EMERGENCY_BEFORE_MODAL`
12. **`EMERGENCY_MODAL_RETURN`**

This locates completed operations in this instrumented run: original Dispose
returned, primary modal returned, primary callback teardown completed, wrapper
catch executed, emergency Form was constructed, and its modal call returned.
It does **not** locate the later blocking instruction. In particular, do not
attribute this run's nonreturn to original Dispose or the primary transition.
The before/after emergency-call markers are not a substitute for the original
visibility/responsiveness/release assertions.

Observer30s bound reported retained-host HOLD; enclosing shell exceeded120s.
No oracle final result/partial PASS is claimed. PREFLIGHT/CREATE and the four
synthetic create/start event labels are retained, not real Docker events.
No VERIFY/HANDOFF recorded. No raw exception type/id was captured; no raw
error/stack/managed dump was collected.

## Retained host and minimal next proposal

Exact PID/path/CLI/creation was verified once from the private host record.
One direct child was present, `conhost.exe`; no process/UI mutation, normal
Close, Kill or tree operation was made. Exact identities/CLI are retained in
`run-v1/host-readback-private.json` for parent disposition.
The old47480 cleanup proof now confirms parent and console helper absent after
ONE parent-only stop. That known cleanup is **not** product release/EOF proof.

**Proposal only, not implemented/run:** extend the same fixed-phase diagnostic
immediately inside emergency finally, around its unchanged poll Stop, poll
Dispose and fallback Dispose, then immediately after original oracle entry
returns and around original driver teardown/assertion continuation. This
discriminates emergency-finally cleanup from qualifier continuation before
proposing any test or production repair. Preserve all predicates/oracles and
the observation bound. Current evidence is insufficient to declare an inline
timer/Dispose deadlock or authorize a lifecycle/cancellation change.

## Scope and reproduction

Private immutable inputs/diffs/phase file:
`G:/NexusQualification/creation-emergency-phase-private-v1`
(`freeze-v1.json`, `raw-v1`, `package-v1`, `probe-v1`, `run-v1`).
Developer reproduction is the frozen generator with original oracle and
CreateNexus source, followed by the existing external observer using the
instrumented copy's SHA, fresh G: result root, native Windows PowerShell5.1
`-NoProfile -NonInteractive -STA -ExecutionPolicy Bypass`, all compile/cache/
runtime locations explicitly process-local G:. Do **not** reproduce while the
retained host awaits parent cleanup/next authority.

No Docker/HTTP/socket/port/token/login/browser/clipboard/VPN/new image/release/
old lab/other-owner operation. No broad/native114/full/old18/independent2 replay.
No original oracle replacement, production edit, shipping acceptance or
CA-GUI-01 PASS. Independent review, broader GUI/WSH and actual creation remain
closed. Local commit only, no push. Previous cohorts and failures remain intact.
