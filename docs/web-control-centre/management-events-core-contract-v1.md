# A07 bounded management events — early backend contract

**LOCAL_ONLY, backend core PASS_SCOPED; D02/A07 full logs HOLD.**
[Preimplementation product/architecture decision](management-events-core-decision-v1.md).
No frontend changes. This is management operation evidence, **not** runtime,
process, traffic, host or Python log access. No continuous health/coverage claim.

## API / authorization / download

Fixed authenticated `GET /api/events` and `GET /api/events/export`.
Same original middleware: loopback peer, exact Host, optional matching Origin,
Fetch-Site and forwarded-header checks, explicit session header, expiry,
no-cache/CSP/frame/nosniff/referrer headers. No cookie/query authentication,
new remote exposure or security-policy option. Query strings remain rejected
everywhere. Mutations still require same Origin and CSRF; reads have only the
existing GET policy, not a new auth bypass. Session header is required for export;
ordinary cross-site navigation cannot download via an ambient cookie.

Export is one bounded JSON page with the same metadata/filter/cursor semantics,
not an unbounded archive. `Content-Type: application/json`,
`Content-Disposition: attachment; filename="nexus-management-events.json"`,
`X-Content-Type-Options: nosniff`, `Cache-Control: no-store`. No requested
filename/path/content type. No disk writes/eviction of external files.

Optional headers, exactly one value each:

| Header suffix after `X-Nexus-Events-` | Bounds / meaning |
| --- | --- |
| `Limit` | Decimal1–128, default64; no leading zero/sign/float |
| `Cursor` | Opaque generation/sequence reference, max80 characters; not capability |
| `Service` | Current canonical service ID, lowercase ASCII letter followed by lowercase letters/digits/underscore/hyphen, max48; unknown/unsafe400 |
| `Severity` | Exactly `info`, `warning`, or `error` (exact severity, not minimum) |
| `Since`, `Until` | Inclusive UTC `YYYY-MM-DDTHH:MM:SS.ffffffZ`, years1970–9998, valid calendar, since<=until |

Unknown prefixed headers, duplicates, oversize/malformed values fail400 fixed
`Invalid management event filters.` No input values/body/filter descriptions
echoed. Every request scans at most512 records; response/export max128 events.
Nonmatching rows advance cursor; a subsequent matching row is never skipped
when a page fills. Filters apply identically to history/export. No raw search
field in this core. Future UI must retain filter context with its cursor; changing
filters requires restarting the memory-window read, not claiming missed history.

## Event / retention fields

Each event: `event_id` (generation:sequence), monotonic `sequence`, actual UTC
completion `timestamp`, fixed `severity`, `kind` (`management.create/edit/plan/action`),
fixed `outcome/message`, canonical safe `service_id` or null, closed `action`
(`start/stop/reconnect` or null), actual `http_status`, `scope=management_operation`,
strict `runtime_applied`. IDs are independent random generation plus sequence,
never configuration hashes, tokens, correlation capabilities or session IDs.

| Outcome | Meaning |
| --- | --- |
| saved / info | Actual desired configuration transaction returned; runtime not applied |
| allowed / info | Actual plan allowed; no runtime action executed |
| blocked / warning | Actual plan blocked; no runtime action executed |
| applied / info | Actual action returned completed **and** canonical row confirms live execution scope and active admission/applied start/reconnect, or stopped/inactive Stop |
| uncertain / warning | Result lacks that application evidence, or operation wait cancelled; no runtime failure inferred |
| rejected / warning | Actual server400–499 response after operation boundary authorization |
| failed / error | Actual server500–599 result; runtime state not inferred |

`runtime_applied` means the named action result, not current availability.
Stop can be applied without an active service. HTTP200 alone, malformed or
legacy result, dry-run/non-live scope or page click cannot produce applied.
Cancellation propagates unchanged, emits one uncertain event with
`http_status=null` because no HTTP response exists; no invented status/retry.
Events record server completion, not successful client delivery or persistent
audit custody. Existing control ledger still governs effects/retries.

Response: `events`, `cursor`, `generation`, `has_more`, `gap`, `retention`,
`capacity`, `evicted`, `oldest_sequence`, `latest_sequence`, `delivery_failures`,
fixed `coverage=management_operations_only_not_runtime_logs_or_health`.
No raw query/request metadata. `gap` is null for a valid continuation,
`initial_memory_window` on initial read, `evicted` when requested history has
fallen out, `generation_changed` on an old/foreign process cursor. No cursor is
authorization; an unknown generation gets current bounded history plus explicit
loss, not old history or healthy-empty inference. Future same-generation cursor
fails400. Restart creates a new random generation; events are never persisted,
restored, recovered from diagnostic history or silently presented as continuous.
Initial read discloses memory-only bounds even with no events.

Append/clock/observation delivery failures are swallowed locally and increment
`delivery_failures`, visible even with no event. An append failure does not invoke
an operation again, change its HTTP response or imply VPN failure. It is not
proof of complete audit history; delivery-loss count is process-local/cumulative.
No logs are emitted by event reads/export/auth failures or by delivery failures.

## Redaction boundary / protected contracts

Only authenticated create/edit/control plan/action boundaries append, once per
request result. Login failures and CSRF/origin/auth rejects never enter the ring.
Profile/account/history/recovery and non-HTTP/runtime operations are **not**
instrumented in this core; expanding sources needs separate qualification.
Instrumentation does not add retries, start/stop/probe calls or mutate runtime/
configuration/controller policy. Existing HTTP/error/result projections remain
unchanged; event projection never copies an exception/error response body.

No raw logger sink/payload, stdin/stdout/stderr, host file, shell, profile bytes,
filename, endpoint/account input, secret/credential/key/ciphertext, revision,
IP/URL/traffic, error string or arbitrary stringified object enters events.
Templates/fields are allowlisted, not regex cleaning of raw messages.
Service IDs are resolved against the existing canonical store, never a raw
request value fallback; absent/unknown/unsafe legacy names become null. This
core deliberately omits IDs outside its narrower event grammar without changing
the existing service-ID policy. Safe canonical IDs are already visible authorized
configuration data, **not** a place for secrets: no content-based detector can
recognize a secret intentionally used as an otherwise valid canonical ID.
Private aliases/unknown IDs are not promoted to canonical identity. This explicit
trust boundary is for parent review, not a universal secret-recognition claim.
No dynamic body/error text is included in messages, even when existing error
responses contain it. Event API redaction is local; existing logger/error/config
contracts are not rewritten as a side effect.

## Actual core evidence / limits

[Exact source population and results](evidence/management-events-core-v1/core-validation.json).
Fresh unchanged-parent baseline:112 pass/17.24s; final core: **205 pass/28.50s,
exit0, zero offline guard events**, consisting of93 new tests plus all112
unchanged server/protection/control tests. Intermediate191 and201 passing
cohorts are retained separately, not added as unique coverage. One aiohttp
request-storage recommendation warning remains; no dependency/minimum API
change or warning suppression. No test skips/exclusions/xfails added.

Actual aiohttp parser/middleware/route dispatch (without listening socket),
actual desired transactions and actual ManagedServiceControl with existing
synthetic adapter/proof fixture: allowed/denied/failed start results, no plan
action, no GET action, stale request rejection, delivery failure, cancellation.
Ring tests512 eviction,128 pages, loss/cursor/restart/time/severity/service.
API tests protected GET/export, malicious filters and duplicates, canaries in
body/profile/filename/error details/raw duplicates/oversize/unknown aliases/
unsafe canonical service IDs, output session/CSRF exclusion, unchanged file
bytes during read/export. HTTP manager fixture's `scope=live` is **synthetic**,
not live execution/permission or current-host evidence.

Package population93 paired files (old92 plus `management/events.py`); only
`management/server.py` changes among old92. Old92/all5 receipts remain immutable.
A05, runtime, strict namespace, configuration/control/account/history/logger and
all seven frontend/assets retain parent raw Git content. Five console entries
unchanged. Supported F: Python, original offline guard and existing child cleanup,
all synthetic state/temp/cache/logs G:-owned. No real profiles/ports/VPN/Docker/
DNS/host network/new dependencies/global settings.

Next: commit this early core, freeze raw Git with both LF flags and compare all
blobs, minimal offline wheel/install/core replay only. No full2539/1194/native114/
browser suite or broad regression before parent review. Source contract stable
only in this scoped candidate, not whole-product/human/native acceptance.
UI filtering/search/pause/resume/export and runtime-redacted events remain
unimplemented, so **D02/A07 full logs HOLD**. Parent owns integration/publication;
no push/main changes. Actual VPN/live/human/ordinary-install/native/G00/G17 and
G16 remote publication holds remain separate.
