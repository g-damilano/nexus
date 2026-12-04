# WSH initial-state diagnostics v3 — source-only proposal

Base `ebe12189db538d332bba45d80743654e0622e53d`.
**No new cohort, UI/native inspection, process query or old replay.**
Existing initial_EDIT HOLD/exit1/unproved internal EOF stays unchanged.
Its cause remains **UNKNOWN**, not evidence of a product fault.

## Narrow observability addition

Versioned external `tests/creation_wsh_initial_entry_v3.ps1` imports
`tests/creation_wsh_initial_diagnostics_v3.ps1`. Original/v2 files are untouched.

- Copy first/last snapshots from existing inspector returns only: four counts
  and ten Booleans, including the unchanged inspector-computed SafeEdit.
  No added Inspect call, arbitrary text, handle or CLI payload.
- On the same initial_EDIT failure branch, append `initial_EDIT_diagnostic`
  before the identical throw. Record own app/launcher HasExited/ExitCode only
  when readable; unavailable/null values stay unknown, never coerced to zero.
- Drain only already-existing internal reader tasks, **only if both owned
  processes are already terminal**. Each retains the existing5000ms bound.
  Capture stream text privately only. Pending/faulting/unavailable readers do
  not become EOF. No new process wait, reader, API, close or cleanup.
- Even readable exit0 plus both diagnostic EOFs leaves the original HOLD.
  Never set the original success/`both_EOF` fields from this failure diagnostic.
  Diagnostic collection failure preserves first/last snapshots and the original
  failure identity, rather than masking it.

All original guards, SafeEdit, timeouts, report serialization, success and
failure labels remain unchanged. Exact [entry diff](evidence/graphical-creation-wsh-diagnostics-v3/diagnostic-entry.diff)
reverses to v2 byte-for-byte. Production13, original/v2 guards, inspector,
oracle, outer wrappers and prior source/results remain untouched.

## Validation and cost

**14/14 pure controls PASS**, one attempt: snapshot allowlist/copy/serialization,
null views, live/missing/unreadable process states, zero/nonzero/null/unreadable
exit codes, fixed reader bounds, pending/faulting/missing readers and no HOLD
upgrade. Inputs are synthetic objects; mock waits return immediately.
No actual process, Windows/native/UI/WSH action or real reader wait occurred.
The versioned entry was parsed, **not executed**.

Three test-only source files; no framework/dependency/pytest/broad replay.
[Exact source hashes, frozen reverse-parity proof and control results](evidence/graphical-creation-wsh-diagnostics-v3/qualification.json).
No raw private logs/CLI or test-output fingerprints published.

**Concrete blocker:** the previous failure discarded the view and did not
retain readable app/launcher exit and internal EOF observations. This proposal
cannot retrospectively recover them or establish why the initial UI failed.
No source fix or future launch is authorized by these pure results.

Stopped for parent assessment; primary viewer work remains independent.
Actual creation CLOSED; no full-method, installation or human acceptance.
Owner branch only; parent owns feature integration/main index.
