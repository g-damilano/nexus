# A07 core review — unfiltered diagnostics depend on unreadable configuration

**Reproduced FAIL; backend core not integrated into the feature application.**

Candidate source `ca232ca3b3ac746d3326d710ff2cffcd95047755`,
artifact receipt owner `df7b2a286c9e0c2da1f85a7996c505844ff53aa0`,
branch `work/management-events-core-v1`. This independent owner checkpoint is
preserved for recovery, not approved as complete Advanced logging.
Producer112 baseline/205 source/205 installed and93-file/five-entry custody
remain their actual scopes, not invalidated or relabelled as parent acceptance.

## Original purpose and actual counterexample

Diagnostic event history must remain useful while desired configuration cannot
be read. Unfiltered process-memory history does not require a fresh service filter.
Current handler always reads `manager.store.snapshot()` before serving the ring.

[Exact parent test](evidence/events-config-read-v1/test_events_during_configuration_failure.py)
and [command/source/log identity](evidence/events-config-read-v1/execution.json).
Two actual aiohttp parser/middleware routes, `/api/events` and
`/api/events/export`, execute without listening sockets:

1. Authenticate in the owned synthetic state.
2. Submit an invalid service body: actual400 creates one rejected operation event.
3. Read unfiltered history/export:200, one event.
4. Make only that test's configuration file unreadable JSON.
5. Read the same unfiltered history/export: **actual400, expected200**.

**2 failed in9.34s;exit1;zero offline-guard events.**
No actual runtime action, socket, profile, Docker, token export or live traffic.
The generic400 is not an authentication failure or evidence of lost ring contents.
Original test/source/log hashes are retained; raw traceback stays private.

## Bounded correction authorized, not claimed implemented

Serve unfiltered authenticated bounded ring history without a configuration
dependency. Service filtering still needs trusted canonical current context;
unreadable context must have a fixed explicit unavailable response, never unsafe
identity adoption, raw error text, silent empty history or new authority.
Keep original auth/origin/query ban/CSRF/read-only/no-feedback/cursor/redaction/
retention semantics, core205 predicates and the original parent two-case test.
No new writer, raw log sink or runtime action. Produce a fresh immutable repair
candidate and affected replay before integration/UI expansion.

## Parent cache error and exact recovery

The parent external test omitted explicit pytest cache placement, adding its
own `.pytest_cache` under the frozen candidate1 source. The node list contained
only these two new parent cases. Only that owned cache was moved—not deleted—to
`G:/NexusQualification/events-config-failure-observation-v1/source-cache-retained`.
[Recovery evidence](evidence/events-config-read-v1/cache-recovery.json).
Every original2756 path/hash and exact source file population was then reverified
with no extra source paths. No source/test file was changed.

This is disclosed contamination/recovery, not an untouched-source claim.
The producer's original pre/post-installed custody remains its historical cohort.
All future replays require `-o cache_dir=<fresh G outside immutable source>` and
PYTHONDONTWRITEBYTECODE. No attempt was repeated to hide a failure.

Full D02/A07, independent repaired-candidate review, UI/runtime event sources,
ordinary installation/live/human/native/full-product and feature integration
remain HOLD. G16 for owner source/blocker receipt needs exact GitHub readback/
default index; documentation cannot satisfy the failed functional obligation.
