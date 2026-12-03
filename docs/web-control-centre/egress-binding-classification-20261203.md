# A05 — egress binding consumer classification and counterexample

**Diagnostic-truth defect reproduced; no live leak or admission failure observed.**
Follow-up to [audit A05](design-system/UX-VERIFICATION-AUDIT-20261203.md).
No production code, default routing, credentials, runtime policy or original
test assertions were changed in this increment.

## Source classification

Exact current packaged source search finds `_probe_egress_identity` called only
by `ConnectionExecutor.run_leak_test`; its only internal caller is runtime
post-warmup diagnostics (`runtime.py`581). That consumer builds/logs a leak
summary, not the strict management namespace admission proof.
External callers of the public diagnostic API are not exhaustively known.

`connection_executor.py`1437 checks SO_BINDTODEVICE support, with explicit
default-route fallback when unavailable/broken. A matching returned IP can
subsequently yield `leak_detected=False` and log “VPN leak test verified tunnel
egress” even though no interface-bound connector was used. The fallback's
traffic/legacy behavior is not changed here, and absence of detected indicators
must not be mistaken for verified tunnel-bound evidence.

Strict management uses `LinuxNamespaceProbe`/`namespace_worker`, not this
diagnostic result. Worker `_route`66 verifies exact interface; `_bound_socket`73
sets SO_BINDTODEVICE and treats failure as fatal without unbound retry.
This is source separation, not a new supported-host/live strict-path execution.
Do not classify all namespace qualification as affected merely from the legacy
diagnostic's fallback or the known Windows test failure.

## Actual new file-only/mocked test

[Exact counterexample](evidence/egress-binding-classification-v1/test_unbound_diagnostic_truth.py)
ran against immutable raw Stage06 full source
`7f1bb6cef8744a7af7fd0737f043970fb83665e5`; runtime/executor bytes are unchanged
in Stage07. It explicitly removes the binding capability for this test only,
uses an existing synthetic endpoint/connection and a fake HTTP session returning
the matching reserved documentation IP, and asserts that the actual
`run_leak_test` does not log verified tunnel egress.

**1 failed in13.17s, zero offline guard events.** The final log-truth assertion
failed after matching-IP/default-route assertions passed. No socket, DNS, process,
VPN, real traffic or actual leak was exercised. Capability removal is a test
branch, not a global setting or skip. Original failing
`test_probe_egress_identity_binds_interface` remains unchanged/history retained.

Two recorder/cleanup failures are separate: safe launcher's own Windows debug
log cleanup raised PermissionError after the failed test summary; the outer
recorder then hit cp1252 UnicodeEncodeError while printing its already-retained
log, before writing its planned execution JSON. Child return code was not
retained; do not infer a clean completion from the outer tool exit. No duplicate
test run was made to repair reporting. Original private log:
`G:/NexusQualification/egress-binding-observation-v1/first-run.log`.
[Recovered log-only result](evidence/egress-binding-classification-v1/result.json).

Command shape:
`python -P scripts/safe_pytest.py <OWN_G_TEST> -o addopts= -q -ra --tb=short`.
Test source and retained-log hashes bind the actual failure. Raw host/log text
is not published.

## Bounded next correction, not silently implemented

Separate best-effort observed IP from explicit interface-binding/verification
scope in diagnostic output and logs; default-route/missing/denied binding must
not produce verified-tunnel or clear-qualified claims. Preserve legacy routing
and observation behavior unless a separate policy change is justified. Trace
runtime summary compatibility and external-result contracts before changing them.
The old binding test must explicitly exercise supported capability with real
socket-factory assertions; unsupported/denied/failed/mismatched branches need
separate strict oracles, not a skip-only or connector-count relaxation.
Actual Linux route-bound proof still requires separately authorized host scope.

Keep this correction separate from frozen Stage07 artifact replay. Live release
and operational qualification remain HOLD. G06 diagnostic truth FAIL/HOLD,
G10 evidence retained; G16 source/evidence/index custody only. Native G00/G17,
whole-product/human/installation/live gates unchanged. No security vulnerability
or real exposure claimed solely from this synthetic logger failure.
