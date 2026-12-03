# A05 — early diagnostic-truth correction

**LOCAL_ONLY core;30/30 source cases PASS_SCOPED.**
Owner `work/egress-binding-truth-v1`, parent
`805d1bae6426b358fe0b2c37fcb4637d690f1dc8`. No push, merge/rebase/reset,
global settings/dependencies, shared graph repair, operator state, first-access/
creation/Stage07 owner, Docker, live VPN, release or main operation.

[Preparation](egress-binding-truth-preparation-v1.md),
[exact core evidence](evidence/egress-binding-truth-v1/core-validation.json),
[original collected binding fixture](evidence/egress-binding-truth-v1/original-collected-binding-test.py.txt),
[original fixture custody](evidence/egress-binding-truth-v1/original-binding-test-custody.json).

## Minimal implementation and additive contract

Only mirrored `executors/connection_executor.py` and `runtime.py` change package
content. All92 source/root pairs remain binary equal; all5 registrations remain
unchanged. The other90 files, including strict namespace worker/probe and all
seven UI/assets, retain parent raw-LF content. AST comparison limits executor
changes to connector evidence, diagnostic probe/result and one pure verification
helper; runtime changes only its post-warmup diagnostic summary method.
Selection, warmup order/connect calls, ownership/shared lifecycle, admission,
credentials, namespace route/binding enforcement and routing defaults are not
rewritten.

The existing best-effort requests/fallbacks remain: same URL ordering and retries,
timeouts, redirects disabled, IP extraction/first-observed IP, HTTPS stop rule,
legacy mismatch/error behavior and public result fields. **No new unbound
fallback** is added for the legacy connector-TypeError exception path.

Additive result fields:

| Field | Meaning |
| --- | --- |
| `identity_verified` | Strict boolean, true only for the diagnostic evidence below |
| `binding_status` | `bound`, `unbound`, `failed`, `unknown` or `not_attempted` |
| `verification_scope` | `interface_bound_identity` or `unverified_diagnostic` |
| `unverified_reason` | None only when verified; otherwise fixed diagnostic reason |

Per existing probe-result entry, additive `binding_status`, `binding_attempts`
and `http_success` distinguish actual successful fake/real socket-factory binding
from mere connector creation. Attempts carry fixed status/reason and actual
successful/failed setsockopt counts; same-URL binding fallback remains within
the existing probe entry, preserving legacy probe-result cardinality/order.

Verification requires known matching expected/observed identity, no conflicting
observed identities, complete bound-attempt evidence with positive successful
socket counts/no failed counts, and a successful HTTP200–299 response carrying
that identity. HTTP error+matching IP, missing binding capability/interface,
uninvoked socket factory, unsupported/denied/failed binding/fallback and missing
expected identity cannot log verified. Mixed default/fallback evidence cannot be
promoted by an earlier matching bound observation.

The original `leak_detected`, indicators, warnings, observed/detected IP,
probe `success`, skipped/dry-run and error fields keep their legacy meanings.
In particular, a default-route matching IP still gives legacy
`leak_detected=False`, **not** a newly invented leak. The explicit verification
fields qualify its evidential limits. External callers are not exhaustively
known; consumers needing actual verification must inspect the new contract.
This is an additive Python diagnostic result, not a persisted/schema migration.

Executor logs now say **unverified diagnostic / best-effort IP observation**
unless the evidence qualifies. The runtime consumer recomputes the same single
verification rule, requires every explicit result field, rejects truthy nonbool
flags and skipped/legacy-only results, and reports `leak=identity_verified` or
`leak=unverified[:indicators…]`, never an unqualified `leak=clear`.
Original indicator fields remain visible. No new secret, session, file-content,
stdout or traffic-body fields are added. Existing logging/redaction policy is
not expanded.

`interface_bound_identity` is only this bounded HTTP identity diagnostic. It is
not DNS leak prevention, routing qualification, strict management admission,
continuous tunnel proof or evidence that the test host supports Linux binding.
Strict `LinuxNamespaceProbe`/namespace_worker route/fatal-binding path remains
untouched and retains no unbound retry.

## Actual core outcomes and retained failures

Fresh selected original baseline: **2 failed/6 passed in7.36s**, reproducing the
known Windows fixture and unchanged actual log-truth counterexample. The
original13.17s observation and raw failure-log hash remain separately retained.
Baseline cleanup subsequently failed on an optional dummy logger `complete`;
the guard footer was not reached and is not invented.

The original collected binding fixture now explicitly simulates supported
SO_BINDTODEVICE, retains its IP/diagnostics/connector/socket_factory assertions
and adds actual fake-socket setsockopt device evidence. It is not skipped/
xfail'ed or weakened, and simulation is not advertised as host capability.
An earlier duplicate same-name definition is preserved untouched; Python
collected the last definition before and after. Exact original body/hash retained.

**Final core:30 passed in8.40s; zero offline guard events.** This is28 new cases
plus the corrected original fixture and **unchanged external counterexample**.
Tests execute the actual executor and actual runtime warmup consumer with only
socket/HTTP/connection/DNS/latency I/O stubbed:

- Missing option/interface, unsupported connector, eager denied binding,
  request-time binding failure and default fallback; matching IP remains legacy
  observation but unverified, with exact request/fallback order.
- Connector constructed but factory not invoked; HTTP500+matching IP; unknown
  expected identity; supported positive actual fake setsockopt/HTTP match.
- Request error, legacy connector-TypeError and mismatch preserve old flags;
  no-probe/no-connection/dry-run remain explicit nonverification.
- Mixed HTTP/HTTPS conflict and later binding fallback preserve first IP and
  probe cardinality/order but cannot claim verification.
- Actual warmup consumer positive plus missing mandatory fields/probe binding/
  HTTP success, zero socket count, truthy1, skipped and legacy-only negatives.
  Warmup still connects once; only diagnostic summary scope changes.

All state/temp/regions/credentials/logs are synthetic G:-owned and tests use
supported F: Python with unchanged safe_pytest guards. Child-only cleanup closes
its owned logger sinks/stdlogs before temp removal, without modifying the original
predicate or global/host logging policy. First relative-node collection error,
cleanup adapter error,28 “no running event loop” fixture setup errors and one
readonly-dry_run fixture error are retained, not product failures erased by
reruns. Fixture repairs use async lifecycle and the existing public setter.

## Early freeze and next scope

Commit this source/tests/receipt locally before broad affected regression.
Then materialize that exact commit with **both**
`core.autocrlf=false` and `core.eol=lf`, verify every archived file against Git
blobs before building from a separate disposable copy, and install one minimal
own-core wheel. Replay only the own core/counterexample against that immutable
installed package, recheck all92/all5 before/after, announce exact artifact.
No browser/1194/full/Docker/native114/old GUI replay.

After early artifact/source handoff, run justified affected legacy executor/
runtime/shared lifecycle/strict-probe tests without weakening old assertions or
skipping away the original history. Parent/reviewer own independent evaluation,
merge after Stage07 qualification and final integration population. The one old
unsupported-fixture outcome is intentionally repaired, not claimed unchanged.
Actual supported-host binding/strict operational proof remains **HOLD/NOT_RUN**;
no socket, DNS, process, real probe/traffic/VPN or live leak was exercised.
Native/full-method/G00/G17, whole-product/human/ordinary-install/live/G16
publication holds remain separate. No independent-agent certification claimed.
