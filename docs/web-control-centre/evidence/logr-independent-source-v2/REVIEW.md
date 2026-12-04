# LOG-R v2 independent source review

**PASS_SCOPED_SOURCE / SHIPPING HOLD.** Applies ONLY to immutable
`162e6857f0be6c42a76870b8ef4c1f65c913f9d4`, not v1.
Parent owns integration, repair/publication and any shipping follow-up.

## Immutable custody

Frozen before any v2 application/test execution in `frozen-inputs.json` and
`replay-plan.json`; binary LF Git recovery used command-local exact parent
safe.directory and core.commitGraph=false. Source/mirror exact94 blob equality,
all old93 unchanged from `6bc96d67a04c45357b69531ff2c3a9d8807d2ea4`,
sole addition `observability/runtime_logs.py`. No extra-member allowance.
V2 inventory extension and original immutable UI-I authority separately verified.

- Repaired module/mirror:
  `883aa59568f9814450086876d67944e79484a0201054e776d7571db204c96230`
- V2 inventory extension:
  `ebf0999ae52691f4c39fffb35e410b31641518c044aabad2dbede25b97fa6b91`
- Original independent differential evaluator, verified byte-identical:
  `9c8d16821d8bd6466d690891ca07e1bf80c021ef1cc974a09c1b8f74cc0ab86b`
- Affected prefilter tests:
  `38ffd1ebe81127147352d24bd7e11262c39878fea424c446d000e2e8ecb58694`

Original FAIL packet remains unchanged, SHA256
`07b2727b25c8d3e37d35e14dbad1ee88ee8c6b5caf38eb23a9be2d157b224572`.
Its v1 str3→4/repr3→3 counterexample is not erased or reclassified.

## First execution: unchanged original counterexample ALONE

No preliminary smoke/application replay. Only immutable candidate/root binding
changed. Same original equality assertions and benign private exception:

| Persisted atom | Detached | Attached |
|---|---:|---:|
| `__str__` | 3 | 3 |
| `__repr__` | 3 | 3 |
| captured stderr nonempty | true | true |

Additional str0/repr0; rows0, ignored1, observer_failures0.
**1 passed /1.36s, exit0, guard[]**. Outer Loguru error headers0 and closed-stream
diagnostics0. This is a baseline-difference pass, NOT universally clean logging.
Captured stderr content, length, cause and equivalence remain UNKNOWN; no private
raw record or synthetic value is exported. Both emissions returned normally.

## Selected changed-risk replay

Every capture-bearing case used a distinct fresh child process; pure controls and
the no-capsys ownership seam shared one process. No known-broken multi-case
capture-lifetime invocation, stable-stream override, remove-all override, oracle
change or stderr-check relaxation was used.

| Stage | Exact selected scope | Result |
|---|---|---|
| matching | Original canonical matching-exception differential | 1 passed/2.08s |
| pure | Missing/attached exception; hostile record/extra keys; oversize record/extra; hostile timezone; non-record; no-mutation/no-double-count/stale-generation; threaded delivery/close owns only own handle | 10 passed/1.60s |
| retry | Actual original ConnectionExecutor retry projection/noninterference `[True]` | 1 passed/6.59s |
| filter_failure | Injected ordinary shared-validator failure before real retry | 1 passed/8.05s |

Including first: **14 unique cases passed, five processes, all exit0/guard[]**.
Every outer Loguru error-header count0 and closed-stream diagnostic count0.
Matching differential asserted callback and stderr-nonemptiness equality plus
rows0/rejected1/ignored0/observer_failures0; its individual numeric callback
counts and stderr booleans were NOT persisted by that unchanged producer test.
Do not infer missing atoms from its pass.

Real retry exercised actual facade/inherited retry and controlled callables only:
structured/general failures then success preserve calls/order/result identity,
legacy fields, reattach and own-close behavior. Filter failure test retained
result23/calls2, failures2, rows0/ignored0/rejected0 and asserted empty captured
stderr. No VPN connection, real profile, probe or network execution.
Separate process lifetime was chosen before replay from the documented source
seam: Logger captures sys.stdout during first configuration; capsys closes its
temporary stream on fixture teardown. Handler stream identity was NOT instrumented
here; the owner's installed failure attribution remains a separate open gate.

## Source inspection

Actual pinned Loguru0.8.0 `_handler.py:127–147` checks the filter at132–134 before
formatter execution and exception formatting; its sink write occurs later.
The repaired module's `attach` installs `_accept` as that preformat filter.
Foreign records return false; canonical records require explicit `exception`
field exactly None. Actual BaseExecutor retry uses extra.error rather than an
attached Loguru exception. No raw exception reaches this source's formatter.

Shared `_source_fields` uses exact built-in/container/Loguru types, bounded
string-key dictionaries, fixed primitive comparisons and standard timezone.
It rejects hostile callbacks without str/repr/equality reflection; validator
does not mutate the original record. Callback revalidates the same contract.
Ordinary filter and callback failures are locally counted without logging;
BaseException is not swallowed. Single-count rejection/ignore and generation
behavior are explicitly exercised.

Filter runs outside Loguru's sink lock; its source lock is released before sink
delivery. Lifecycle lock serializes attach/close; source lock is not held while
adding/removing backend handlers. Close removes only the stored handle; tested
legacy handler survives concurrent delivery/close/reattach. This is a bounded
seam check, not an exhaustive deadlock proof.

Constructor remains inert; ordinary Loguru import initialization is distinct.
No default logger activation, producer, retry policy, API/UI/auth/config/routing
or management-event expansion. Ring256/snapshot64, copy isolation, counters,
detached retention and lack of continuous/durable/health claims remain unchanged
source observations/carried component evidence, not freshly replayed full rings.
`attached` is internal state, not proof against external backend reconfiguration.
No backend-reset probe or broader security audit. Private-class compatibility
outside pinned Loguru0.8.0 remains HOLD.

## Exact commands, carried evidence and unrun scopes

`recover.py`, `run.py`, `replay-plan.json` and each `*-execution.json` retain all
commands, selected node IDs, env overrides, cwd, timings and sanitized summaries.
Original execution order from the owned root:

```powershell
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/logr-independent-v2/recover.py
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/logr-independent-v2/run.py freeze
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/logr-independent-v2/run.py first
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/logr-independent-v2/run.py matching
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/logr-independent-v2/run.py pure
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/logr-independent-v2/run.py retry
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/logr-independent-v2/run.py filter_failure
```

F: existing interpreter, Loguru0.8.0; unchanged safe_pytest and cleanup plugin,
qualified `-p loguru` preload. Fresh G-owned LOCALAPPDATA/TEMP/TMP/cache per
process, bytecode off; launcher synthetic library/state/log cwd before imports.
No source/oracle changes after freeze or reruns. Only new owned review files.

V1's four independent passing cases remain historical; they are not all relabeled
v2 acceptance. Its two existing executor baseline cases have byte-unchanged
production dependencies and tests, carried only for that original behavior.
Real retry `[True]` was freshly replayed here. Prior callback-injection `[projection]`
was not rerun and has no new independent-v2 qualification. Terminal identity and
cancellation, six unselected malformed variants, full27/47/ring/backend/UI213,
current94 executable closure and shipping are NOT_RUN independently in this turn.
Static exact inventory proof above is fresh; producer current94 closure is carried.

Owner's v2 source results and exact94 wheel/five entries/old93 preservation are
carried producer evidence. The combined installed replay's two assertion passes
and six closed-stream logging errors remain an actual **shipping fixture HOLD**.
No build, target install, shipping replay or later owner progress polling occurred.
Independent source pass does not close that hold or authorize default activation.

## Approach, authority and residual gates

Selected smallest real counterexample replay and filter seams over NO_CHANGE or
broad unchanged-cohort repetition. Closed one bounded source preformat defect;
no new product/default behavior accepted beyond explicit opt-in adapter.
Total pytest-reported stage duration19.68s; outer elapsed values are separate
process proxies, not active time. Active/wait/tokens/provider/compute UNKNOWN;
no measured efficiency claim. Shared prior authority/lean-unit recovery remains
carried; no additional private-source/native authority access or certification.

Parent-authorized source review only. Original safety/viewer/auth/handoff holds
untouched. Shipping, full D02/A07 coverage, GUI/zoom, human/security/native/G00/G17,
ordinary deployment/live VPN and whole-product acceptance remain NOT_RUN/HOLD.
No owner/canonical/parent write, push, browser, Docker, network, new agent or live
operation. Parent owns coherent publication and any separately authorized minimum
shipping follow-up; no broad replay is required by this source finding alone.
