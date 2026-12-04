# LOG-A independent review — PASS_SCOPED_SOURCE / SHIPPING PENDING

Candidate `53fcfea39a4953cbf98b43292bbf8376eb63a45a`;
base `0353059a00f8988bafe689def971bca686988673`.
New explicit LOG-A API caller scope only, not held viewer/handoff work.

## Independent result

**6 passed,13 deselected/7.17s, exit0, offline guard[]**; one execution, no
retry/repair. Outer elapsed8.875s is not active time/cost. Outer Loguru error
headers0 and closed-stream markers0. Outer stderr nonempty: existing
pytest-asyncio unset fixture-loop-scope deprecation warning observed, not
suppressed. Raw outputs/private synthetic values stay outside the packet.

Unmodified tests selected from frozen `tests/test_runtime_log_api.py`:

- `test_real_retry_to_authenticated_snapshot_no_control_or_secret_flow`
- `test_unconfigured_is_unavailable_not_healthy_empty`
- `test_source_failure_fixed_503_without_raw_exception_or_events`
- `test_exact_type_only_no_duck_or_subclass_callbacks`
- `test_protection_precedes_source_read`: headers0 (empty explicit session) and
  headers12 (query refusal).

Actual canonical executor controlled retry → actual facade → explicitly owned
source → authenticated aiohttp dispatch preserved result identity/calls, closed
schema, private-value exclusion, copied snapshot equality and unchanged source
handle. Real test also proves detached-empty vs attached vs detached retained
window, no config snapshot lookup, no event feedback and borrowed source survives
application cleanup. No listening socket or VPN/connection operation.
Protection negatives assert the source callback was never invoked.

Exact command/env/cwd and pre-execution input-manifest SHA are in
`replay-plan.json`; results in `execution.json`. Invocation from owned root:

```powershell
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/loga-independent-v1/recover.py
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/loga-independent-v1/run.py
```

Unchanged safe_pytest, real `-p loguru` preload, standard cleanup; fresh external
G-owned LOCALAPPDATA/Temp/opencode, TEMP/TMP/cache, bytecode off before imports.
Launcher establishes synthetic library/log/state cwd. Six-case selection frozen
before replay; original test assertions/oracles/guards unchanged. No new general
framework, fixtures, source patches, global-handler override or dependencies.

## Source and custody review

Only production change is paired `management/server.py`. Canonical LF SHA256:
`a57acde5d997a4b3bc4fbc7e25d9b68176c54266f6d5cdc1f0e28cb11627abee`.
New API test SHA256:
`74cf3582a192e7ea751fc18abc5eb7734c8ce770f6e51932b68c184bc4e625a4`.
Inventory delta SHA256:
`ece0f185c51bc3a5e346d53c04cdef723fd4678f52d4508eff435f1e99d88bb2`.
Source and test bytes frozen before execution. Binary immutable Git recovery
uses command-local trust for exact parent path and core.commitGraph=false.
`custody.json` proves exact94 source/root blob equality, only server replaced,
other93 unchanged, byte-identical protection middleware, and unchanged LOG-R pin:
`883aa59568f9814450086876d67944e79484a0201054e776d7571db204c96230`.

Constructor exact-type check occurs before reading source or constructing its
normal stores/control. Conditional local import avoids adding source import for
default None. It borrows the source; no attach/close/startup policy changes.
Route has fixed snapshot64, no request-controlled selector/filter/limit/export,
no reshape of raw records, no configuration/history read, no ring append or
control call. None and ordinary snapshot/serialization failure produce fixed
503 unavailable; configured detached window is honest200, not health evidence.
Exact-class validation is trusted canonical in-process integrity, NOT universal
host tamper protection: trusted embedder instance/class monkeypatching is outside
that guarantee. Snapshot data/schema/copy/capacity trust the unchanged LOG-R.

Protection middleware is byte-unchanged; it rejects proxy/query/Host/Origin/
Fetch-Site and invalid/expired session before invoking handler. Explicit session
header, existing GET policy and mutation CSRF checks unchanged. This route is
not public and creates no authentication channel. No cookies/query credentials,
response header policy changes or security-policy options. Source errors are not
reflected/logged. Existing CancelledError handling remains propagating and its
operation-event map excludes this read. Cleanup calls existing control shutdown,
never the borrowed source. No engine/retry/Logger/routing/default/UI changes.

aiohttp add_get normally includes authenticated HEAD and rejects unsupported
methods via routing; this is not an implemented export. HEAD/method dispatch and
cancellation were source-reviewed, NOT independently executed here. No speculative
new infrastructure or architectural redesign is needed by this bounded caller.

## Carried evidence and preserved custody failure

Producer baseline4 pass/7.24s is carried, not added to affected unique counts.
Original combined producer run **35 pass/1 fail/5.62s** remains failed in that
topology: exact inventory found preexisting ignored
`src/nexus/__pycache__/__init__.cpython-312.pyc`. Receipt pins its earlier timestamp
and SHA; it was not deleted. This is a custody limitation, not an observed API
product defect, and the exact oracle was not weakened.

Parent reports fresh Git qualification at the SAME immutable candidate ran only
closure plus unrun event-read/no-feedback suffix: **2 pass/8.46s, guard[]**.
This parent-provided result is carried producer evidence; the immutable receipt
has not yet appended that result. Independent review did not inspect private raw
outputs or rerun those nodes. Producer affected population is37 unique passes
across retained failed/fresh topologies, NOT another35 rerun or baseline4 sum.
Fresh independent static exact94 custody proof is separately recorded here.

Prior independent LOG-R14 and evidence-reviewed producer isolated shipping
disposition remain carried unchanged. Its original critical failure and retained
reporter/combined-process limitations are not erased. No LOG-R internals replay.
New server shipping is **PENDING**: no build/install/wheel/installed-caller replay
performed by this reviewer, and no new parent artifact was polled or inferred.
An unchanged-byte shipping addendum can be reviewed later without broad replay.

## Scope ceiling / frontier

Selected six changed caller seams rather than37/full UI/backend replay.
Unselected expiry/logout, cookie/cross-origin/proxy/Host protection matrix and
fixed64 eviction/read-feedback case are producer evidence plus unchanged-source
reasoning, not fresh independent executions. Prior methods/authority recovery
carried; no newly accessed private directive or native certification. Source-based
structured review substitutes only within this bounded unit; G00/G17/native held.
Active/wait/compute/tokens/provider cost UNKNOWN; no efficiency claim.

No actual network, VPN, Docker, GUI/browser, new agents, auth handoff or held
viewer context; no owner/canonical writes or push. Parent owns shipping evidence,
coherent integration/publication/readback. No default activation, full D02,
viewer/handoff, ordinary deployment, broader security/accessibility, human/live
or whole-product acceptance. No critical product/tool/safety failure observed in
this independent six-case execution.
