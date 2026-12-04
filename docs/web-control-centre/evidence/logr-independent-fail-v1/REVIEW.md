# LOG-R independent review — critical counterexample / HOLD

Immutable owner `9cc6cf4dd4f87506b79ffc36b3f5d62d4a7b5d67`;
base `6bc96d67a04c45357b69531ff2c3a9d8807d2ea4`.
Read-only Git recovery through the explicitly trusted parent repository; all
independent writes are in `G:/NexusQualification/logr-independent-v1`.
No owner/parent edits, push, new agents, browser, Docker, network or live VPN.

## First counterexample

`src/nexus/observability/runtime_logs.py:109–113` adds a level-zero sink with
static `format=""`, `catch=False`. Using the actual already-configured canonical
backend and actual `get_logger("IndependentForeign").error(..., exception=...)`
route, an instrumented benign synthetic exception produced:

| Observation | Detached control | Attached |
|---|---:|---:|
| exception `__str__` calls | 3 | 4 |
| exception `__repr__` calls | 3 | 3 |
| stderr nonempty | true | true |

Same backend, legacy handlers, facade, exception object and emission in both
phases. No global handler mutation by the independent test. The attached source
retained zero rows, counted one ignored record, and zero observer failures.
It nevertheless added one exception string-conversion callback for a record
outside its projection. This violates frozen contract R2 / lines23–24 and the
noninterfering closed-projection boundary. **Not PASS_SCOPED. Parent gate required.**

Earliest cause is handler preformatting, not `_project`:
Loguru0.8.0 `_logger.py:1010–1012` appends the exception field to a static format;
`_handler.py:139–147` formats the exception before constructing the Message and
calling the sink at197–206. `_better_exceptions.py:469` invokes
`traceback.format_exception_only`. `_observe`'s catch therefore cannot protect
this preceding work. Reading `_handler.py` also shows exception formatting before
both static/dynamic branches: **a dynamic empty formatter alone is not a
qualified repair**. No production or oracle repair attempted.

No additional formatting exception, unbounded rendering, data exfiltration, VPN
effect or newly introduced stderr fallback is claimed. Both phases had stderr;
only nonemptiness was captured, not content/length/classification. Its cause and
equivalence are UNKNOWN. The decisive observation is the additional callback,
not a speculative interpretation of stderr. Both emissions returned normally.
Synthetic private values and captured raw output are excluded from this packet.

## Independent execution

`run.py` records exact executable, arguments, cwd and environment in
`execution.json`. Reproduce from this owned directory:

```powershell
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/logr-independent-v1/recover.py
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/logr-independent-v1/run.py
```

The single original replay used fresh G-owned LOCALAPPDATA/TEMP/TMP/cache,
bytecode off, unchanged `scripts/safe_pytest.py`, installed `-p loguru` preload,
and unchanged `-p scripts.egress_diagnostic_test_cleanup`. The standard facade
does its original configuration; the standard cleanup removes child-process
handlers at shutdown. No independent remove-all/teardown override was added.
The launcher establishes synthetic library/log/state cwd before package imports.

Ordered population (absolute paths and full flags in execution.json):

1. Existing executor dry-run structure — PASS.
2. Existing executor non-dry-run credentials with stubbed connection — PASS.
3. Original real retry projection/noninterference `[True]` — PASS.
4. Original injected observer failure `[projection]` — PASS.
5. New real foreign-exception formatting differential — FAIL.

**4 passed, 1 failed / 7.14s, exit1, offline guard events[]**.
Outer elapsed9.031s; not active time or total cost. `-x` was set before execution.
This is the first and only execution; no retry or suffix followed the critical
counterexample. Additional adversarial cases and remaining independent checks
are NOT_RUN. The test freezes equality of baseline/attached callbacks; its
detached measurement is the control. No separate evaluator framework.

## Read review and carried evidence

Reviewed the exact181-line module, original373-line test source, frozen78-line
contract, receipt, relevant facade, guard and cleanup. Strict exact types,
dictionary bounds, timezone checks, allowlisted row fields and copied snapshots
avoid reflection inside `_project`; the failing work precedes that boundary.
Lifecycle uses separate lifecycle/callback locks; close releases the callback
lock before removing only its stored handle. Retention256, snapshot64, eviction,
discard, rejection and observer counters are explicit. These source observations
are not new concurrency/lifecycle execution claims.

Snapshot `attached` is internal subscription state, not backend liveness. External
handler reconfiguration is not tracked; the contract/receipt expressly deny
continuous coverage. No external-reset probe was executed. Constructor is inert;
module import loads Loguru and does not establish universal import inertness.
Labels are process trust, not authentication. Private Loguru classes and versions
other than0.8.0 remain unqualified.

Source pins/mirror and exact inventory tree proof are in custody.json. The sole
addition is this module; old93 production blobs are unchanged from base, canonical
and root inventories are exact94 paired members. The inventory extension and old
UI-I authority are separately hash-bound; the old proof is not rewritten and
there is no wildcard allowance for future additions.

Producer's **47 unique** source cases (44 new,2 existing,1 current94 closure),
one installed producer replay, wheel94/old93-preserved/five unchanged entries
remain **carried producer evidence only**, not independently replayed shipping
acceptance. This review replays four original cases, adds one differential and
invalidates the scoped noninterference claim. No full/backend213/UI/Docker replay.

## Authority, frontier and limits

Recovered AGENTS, handoff, goal, lean units, approach trial and management-events
contract (management operations are explicitly NOT runtime logs). The immutable
owner is newer than the handoff checkpoint; no intervening work overwritten.
Private directive/native authority were not independently accessed: no authorized
local location was supplied here and network recovery is prohibited. The owner's
authority recovery is carried, not relabeled independent/native execution.
G00/G17/native applicability remain HOLD.

Selected bounded real-backend differential over NO_CHANGE (would leave an unproven
pre-sink boundary) or full replay (unnecessary unchanged coverage). Newly resolved:
one concrete failing preformat obligation; no new product capability accepted.
Active/wait time, tokens/provider cost UNKNOWN; no measured-efficiency claim.
Parent owns repair, affected requalification, integration and publication.
No default logging activation authorized by this review.

Viewer/auth/handoff safety holds remain untouched. Full D02/A07/runtime sources,
GUI/zoom, ordinary deployment, human/security/live VPN and whole-product acceptance
are NOT_RUN/HOLD. No independent review of the held viewer is implied.
