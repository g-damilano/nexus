# LOG-R v1 — frozen contract

Owner `work/runtime-log-source-v1`; input exactly
`6bc96d67a04c45357b69531ff2c3a9d8807d2ea4`. Local commit only; parent owns
independent review, integration, publication and index. No browser/handoff work.

## Outcome and boundary (before implementation)

One explicit opt-in in-process Loguru observer, new
`src/nexus/observability/runtime_logs.py` and exact root mirror. Constructor is
inert; `attach(backend)` subscribes to an already configured canonical Loguru
backend; `close()` removes only its handle, idempotently. No Logger, executor,
default, retry, routing, configuration, API, management-event or UI changes.
No general log framework, file tail, export, persistence or cursor API.

Trust is the explicitly supplied existing Loguru process, NOT cryptographic
producer attribution. Module labels can be spoofed inside that process.
Accept only exact trusted Loguru message/level objects, bounded plain dictionaries
with plain string keys, exact module `ConnectionExecutor`, ERROR and exact
`Executor attempt failed`. Only project strict integer attempt 1..2147483647,
strict boolean dry_run, validated aware UTC-convertible producer datetime
(1970..9998, standard timezone only). Reject unknown dry_run; never infer live.
No arbitrary value equality/string/repr calls. Ignore foreign records, count
malformed records; no unbounded search or regex cleaning.

Rows contain only sequence, attach_generation, UTC timestamp, attempt, dry_run,
fixed severity/kind/message/source/scope and fixed execution_context
(`dry_run_test` or `non_dry_run_not_live_proof`). Fixed message explicitly says
retry failure is not proof of VPN outage, retry success, health or connectivity.
No raw message/error/extra/exception/endpoint/transaction/service/account/path/
URL/IP/profile/credential/ciphertext/body/revision/correlation fields survive.
This is closed-type projection, not universal secret recognition.

Fixed memory capacity256; snapshots newest up to64 fresh copied rows, limit1..64.
Instance-local increasing sequence and attach_generation; reattach clears old
window, reports discarded rows and window count. Counters saturate at signed
64-bit maximum; sequence exhaustion rejects. Snapshot discloses attached versus
detached, memory-only attach-window retention, evictions, truncation, rejected/
ignored records and observer failures; no empty/absent=healthy or durable audit.
Lock protects callbacks, lifecycle and snapshots across threads. Callback catches
ordinary observer exceptions without logging/reflecting them; no BaseException
swallow. `catch=False` prevents Loguru's raw-record fallback on observer failure.
No async, I/O or engine work in observer. Attachment errors propagate to owner.

## Acceptance and stop

R1 actual ConnectionExecutor inherited retry + actual Logger, controlled callable
only: StructuredError/general exception then success, terminal exception identity,
cancellation unchanged, exact calls/order/attempts; detached negative control.
R2 strict type/size/time/foreign negatives and private raw canaries absent from
JSON snapshots, no str/repr/eq callbacks.
R3 capacity, copy isolation, ordered sequences, honest loss/detached/reattach,
threaded delivery; own close leaves other sinks alive.
R4 controlled observer failure during real retry: unchanged result/calls and no
new stderr/raw fallback; old Logger records/writers and bytes unchanged.
R5 exact old93 inventory plus one hash-pinned new module/mirror; old immutable
UI-I projection untouched. Only directly affected closure test changes.
Baseline two reviewed offline executor cases, then new tests plus those cases
and the one closure case. No full/backend/UI/browser/platform replay.
Only routine fixture/locator corrections authorized; retain failures and stop on
new critical product/tool/safety failure. Installed shipping replay distinct;
decide minimal wheel cost after source qualification.

## Authority and selection

AGENTS, handoff, goal, DEVELOPMENT-UNITS, APPROACH-VALIDATION and management
events contract/decision recovered; Stage07 §3/D02 remains a separate obligation.
Pinned private directive recovered read-only and SHA256 verified against handoff;
CALR_ROUTE/RVR original hashes verified separately. Latest/standalone/native
applicability remains held: single-agent structured requirements, architecture
and counterexample review only, not native certification/independent review.
No private source in this repository.

Selected source adapter unlocks actual runtime evidence without touching held
viewer/auth scopes. NO_CHANGE preserves engine but cannot deliver this evidence.
API/viewer redesign rejected as unnecessary and held; broad replay rejected
because old paths unchanged. Canonical structured English suffices; no extra
representation/tooling. Actual cost unknown; no efficiency/convergence claim.
