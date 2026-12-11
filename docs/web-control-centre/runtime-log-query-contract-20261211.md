# LOG-Q v1 — protected bounded runtime-log time query/export

**READY FOR BOUNDED BUILD after integrator agreement, independent contract review
and explicit source ownership. CONTRACT ONLY NOW; no implementation/acceptance.**

## 1. Authority, frozen source and continuing STOP

Recovered HEAD `fe3ca01c5aeee9a2be36fdfa6eac57a755907272`; source/test/script
diff from `e255d004` is empty. Existing untracked provider-adoption review belongs
to another lane and is untouched.

Product authority: `docs/web-control-centre-v02.md`15 and UX implementation
plan130,133 require actual authenticated bounded redacted backend support before
logs/time/severity/export UI delivery. This closes one backend consumer gap,
not all those compound requirements.

Read `evidence/terminal-reconciliation-20261211/log-query-boundary.md`: production
LOG-R is not `scripts/log_access_seam.py`/LogWindow injection. Read LOG-R/A/E
contracts, current source, protected GET handlers/middleware and existing
source/prefilter/API/export tests. Reuse their source qualification and custody;
do not repeat a broad historical audit.

| Exact input | Committed blob |
| --- | --- |
| `src/nexus/observability/runtime_logs.py` | `5408f510ed24aa521fd3093bce7c4dab2c274ae6` |
| `src/nexus/management/server.py` | `5513544155f53e4a7f175b7392da9f589320303e` |
| `tests/test_runtime_log_api.py` | `0c7f67d35d76e81b674c9c84120dbc6cab4dbdef` |
| `tests/test_runtime_log_export.py` | `fadbff9089b9c952dd32411d21be0d94c271c6f3` |
| `tests/test_runtime_log_source.py` | `6315e936816fc53534e11d4575260033f9532cbd` |
| `tests/test_runtime_log_prefilter.py` | `6574f6a7e3d61d8ed8011ee8c07421fa27174449` |

**VIEWER STOP remains absolute:** `events-ui-review-blocked-20261204.md`24–34.
No retry, alternate tool/model/browser route, graphical/installed/full viewer
qualification or full D02 claim. The boundary report explicitly permits this
independent source-consumer design; it is not a workaround for that STOP.

One initial source lookup used nonexistent `management/runtime_logs.py`; corrected
to the existing `observability/runtime_logs.py`. No application operation occurred.
No tests/collection, browser, source attachment, clocks, real credentials/private
logs, network/live/Docker/workers/occupancy or source writes in this phase.

## 2. Smallest complete consumed candidate

| Candidate | Decision |
| --- | --- |
| NO_CHANGE | Existing protected snapshot/download work, but no consumed time filter. Cannot count fixture LogWindow filters as production delivery. |
| Standalone filter helper/fixture seam | Reject as delivery: lacks real protected handler and source coverage authority. |
| Add filters to existing GET/query strings | Reject: changes LOG-A/E exact bodies/query-rejection contract and shared admission. |
| Fixed protected POST query, one existing snapshot64 | Select: additive consumer, strict JSON/session/CSRF, existing copied closed rows and explicit retrieved-window coverage. |
| New source/search/ingestion/stream or viewer changes | Unnecessary/out of scope; would reopen privacy/source qualification or violate STOP. |

This document is the explicit **additive LOG-A/LOG-E transport/response amendment**
for the NEW route only. Existing GET `/api/runtime-logs` and
GET `/api/runtime-logs/export` (including their HEAD registration behavior) retain
exact handlers/bodies/metadata/query-string rejection and fixed export filename.
Do not route their responses through the new envelope or loosen their admission.
No qualified source, backend, logger, settings or lifecycle change.

## 3. Exact new request

```text
POST /api/runtime-logs/query
Content-Type: application/json
{
  "from_utc": null | "YYYY-MM-DDTHH:MM:SS.ffffffZ",
  "to_utc":   null | "YYYY-MM-DDTHH:MM:SS.ffffffZ",
  "severity": "error",
  "limit":   integer 1..64,
  "export":  true | false
}
```

All five keys are required, no others accepted. Missing is distinct from explicit
null: only the two time bounds accept null. No inferred/default filter/limit/
export values. No source/provider/path/filename/content-type/cursor/service/
correlation/search/regex/message/stream selector, arbitrary ingestion, request
credential field or verifier setting.

Validation, before any source read:

- Plain JSON object, unique string keys at every nested object, strict JSON
  constants. Reuse `_json(request, strict_constants=True)`; do not change it or
  create another body-decoder framework.
- Time strings must be exactly27 ASCII characters, uppercase `T`/`Z`, four-digit
  year, exactly six fractional decimal digits, and valid Gregorian UTC date/time.
  Year1970..9998, hour00..23/minute00..59/second00..59. Leap seconds, offsets
  (including `+00:00`), naive/date-only/space-separated timestamps, lowercase z,
  varying precision, whitespace, numeric epochs, datetime-like objects and
  out-of-range/invalid dates refuse. No coercion, truncation or timezone guessing.
  Parse into standard aware UTC datetime values only after exact format/type
  validation; no arbitrary `tzinfo`, user callback or locale interpretation.
- Null lower/upper means unbounded on that side **inside the retrieved64 only**,
  not a request for older history. Two finite bounds require `from <= to`.
  Equality is valid and selects that exact microsecond. No “until end of day”.
- Severity must be exactly the plain string `"error"`. LOG-R currently has no
  other qualified severity; reject null, other casing, lists or invented levels,
  rather than return a misleading empty result or coerce names.
- Limit must be exact JSON integer1..64: bool, float/exponent-number, numeric
  string, null,0,65 and larger values refuse. Export must be exact JSON boolean;
  no0/1/string/null/truthiness coercion.
- Existing application16KiB request cap remains. New branch rejects nonidentity
  Content-Encoding rather than introducing decompression or another size budget.
  Query strings remain rejected by middleware, including on this POST.

## 4. Authentication, one capture and drift

The route is **not public**. Existing protection middleware remains unchanged:
peer/exposure restrictions, exact Host, optional-origin rules and fetch-site,
forwarded/duplicate security-header refusal, query rejection, explicit unexpired
session header, and same-origin plus CSRF for POST. Cookie-only access is not
authority. Do not add it to the public set or management-event operation map.

Capture caller/task before awaiting body parsing. After parsing/validation,
recheck the current session and matching CSRF, transport present/not closing and
caller not cancelled, immediately before source access. A body-read await cannot
carry an expired/revoked authority into a log snapshot. Reuse current session
policy, not a new token/grant/cache/role system. Cancellation propagates through
the existing middleware; do not swallow CancelledError as source unavailability.

Hold the current source reference locally; require exact qualified RuntimeLogSource
type (or None), as the existing trusted embedding authority specifies. A source
replaced with a duck/subclass cannot gain snapshot callbacks through this route.
No HTTP attachment/backend selection; no source construction if absent.

For an authorized valid request with qualified source:

1. Call **exactly once** `captured_source.snapshot(64)`, regardless of query limit.
   Source's own lock provides one copied capture. No separate counter/state reads,
   private ring traversal, snapshot256, callback installation or follow-up page.
2. Validate/copy that closed result (§5), filter and serialize only that capture.
   No await between capture and response construction; no control/config lock
   or source private lock held by the handler.
3. Recheck authorization immediately before returning the response and after
   serialization, including CSRF/transport/cancellation. If authority ended,
   discard the constructed response. Never deliver an attachment on error.
4. If `manager.runtime_log_source is not captured_source` at final delivery,
   discard and return fixed503. Do not read/retry the new source.

Attach/detach/reattach/new log records on the **same source** after its snapshot
are normal snapshot drift. Serve the captured generation/state/counters, not a
fabricated merge with later private state. The response asserts “this capture”,
not continued attachment or a current complete stream. No source-generation
poll/retry or dynamic annotation. A detach before capture returns detached200;
a reattach before capture returns its new cleared window and discard metadata.

Session resolution can perform its existing expiry/auth-file work: this is a
protected read, not PSO's whole-route no-private-auth purity boundary. Apart from
that existing authorization behavior, query/export has no write/control/log
feedback, session renewal/cookie issuance or new management-event effect.

## 5. Snapshot validation, selection and exact response

The source remains unchanged and trusted under LOG-R, not replaced by a second
log sanitizer. New handler must still fail closed on malformed/hostile returned
objects: inspect exact plain dict/list/string/int/bool types and bounded key/
row counts **before** equality, conversion, formatting or serialization.
No str/repr/default JSON encoder, broad dict passthrough, reflected unknown
fields or “repair” of rejected rows.

Require the source's exact current top-level field set: `rows` plus the14
metadata fields listed below. Maximum64 rows, plain detached row dictionaries
with exactly these11 fields:

```text
timestamp, attempt, dry_run, execution_context, severity, kind,
message, source, scope, sequence, attach_generation
```

Validate timestamp using the same exact UTC-microsecond syntax/range as §3;
attempt exact int1..2147483647; dry_run exact bool; sequence/row generation exact
positive int up to2**63-1. Require strict increasing sequence in source append
order, row generation equals snapshot generation, and the existing fixed LOG-R
values for severity/kind/message/source/scope and execution_context determined
by dry_run. Reuse the qualified fixed message literal/constant; do not permit a
new “redacted free text” channel.

Metadata types/fixed values:

- `coverage="connection_executor_attempt_failure_only"`
- `retention="volatile_attach_window_not_continuous_or_durable_audit"`
- `state="attached"|"detached"`, `capacity=256`, `snapshot_limit=64`
- `attach_generation`, `evicted`, `discarded_on_attach`, `rejected`, `ignored`,
  `observer_failures`: exact integers0..2**63-1
- `truncated`: exact integer0..192
- `oldest_sequence`, `latest_sequence`: both null for an empty source window,
  otherwise exact positive integers0<oldest<=latest<=2**63-1.

Check window coherence: empty retrieved rows imply null sequence endpoints and
truncated0; nonempty retrieved rows end at latest_sequence, start at or after
oldest_sequence, and have positive matching generation. If fewer than64 rows are
retrieved, truncated is0 and oldest equals first retrieved sequence; nonzero
truncated requires64 retrieved rows. Validate before filtering; a malformed
nonmatching row is not silently hidden as an honest empty match.

Selection:

1. Inclusive time bounds and exact severity predicate apply to **all retrieved
   rows**, not just an early limit-sized prefix. Do not assume timestamps are
   monotonic with sequence; clock-skewed producer times remain legitimate rows.
2. Keep source append/sequence order. Of the matched rows take the newest up to
   request limit, preserving their relative order. Do not sort by timestamp,
   reverse results, invent service joins or scan older source rows to fill a page.
3. Return fresh dictionaries/containers. Changing query output cannot mutate
   retained source rows or later responses.

Success200, `application/json`, exact top-level shape:

```text
{
  "contract": "nexus.runtime-log-query/1",
  "rows": [<selected unchanged closed LOG-R row values>],
  "query": {
    "from_utc": <validated string or null>,
    "to_utc": <validated string or null>,
    "severity": "error",
    "limit": <request integer>
  },
  "query_coverage": "retrieved_snapshot64_only_not_complete_window_or_history",
  "retrieved_count": <N>,
  "matched_count": <M>,
  "returned_count": <R>,
  "query_truncated": <M-R>,
  "source_snapshot": {
    "coverage": ..., "retention": ..., "state": ...,
    "attach_generation": ..., "capacity": 256, "snapshot_limit": 64,
    "truncated": ..., "oldest_sequence": ..., "latest_sequence": ...,
    "evicted": ..., "discarded_on_attach": ..., "rejected": ...,
    "ignored": ..., "observer_failures": ...
  }
}
```

`0 <= R <= min(M,limit)`, `0 <= M <= N <=64`; query_truncated counts matches
omitted **only by the requested output limit**. source_snapshot metadata are
copied exactly from the one source capture, including full-ring oldest sequence
and original truncation/evictions. Never recompute those from filtered rows.
These counts derive only from already authorized retrieved rows; no additional
private counters/IDs are introduced. Do not return original unfiltered rows
again inside source_snapshot.

`source_snapshot.truncated=192` can coexist with returned_count0: this is an empty
match over retrieved64, not absence of earlier failures. Even all truncation/
eviction counters zero never means durable audit, all runtime history, healthy,
qualified live or complete requested interval. No completeness boolean, false
zero placeholders for unavailable data, generated observed_at, cursor or chronology
outside existing authorized row fields.

## 6. Export, errors and unavailable/detached semantics

`export` changes delivery headers only, not selection or JSON envelope. Two
otherwise identical requests at the same capture produce identical body bytes
for true/false; export is deliberately not echoed in query metadata.

Successful export200 adds exactly:

```text
Content-Disposition: attachment; filename="nexus-runtime-retry-log-query.json"
```

Successful nonexport has no Content-Disposition. This is one UTF-8 JSON document
with the exact closed envelope, not JSONL/CSV/ZIP/raw log text/disk export. No
user filename/path/content type or new writer/framework. Add attachment only
after successful validated response construction and final authority checks.
Existing GET export filename remains `nexus-runtime-retry-logs.json`.

| Condition | Fixed behavior |
| --- | --- |
| Invalid query fields/types/format/range/order/encoding; malformed/duplicate/nonfinite/nonobject JSON |400 JSON exactly `{"error":"Invalid runtime log query.","reason":"invalid_runtime_log_query"}`; zero source calls, no attachment/reflected field or value. New handler locally translates `_json`'s400 only; no global middleware change. |
| Unsupported content type or request too large |Existing415/413 response convention and app cap; no source call or attachment. Do not catch/soften these into successful empty data. |
| Shared admission failure |Existing401/403/400 status/body/security headers, before body/source as applicable; no new auth bypass or reflected request. |
| Auth ended after await/capture/serialization |401 with fixed text `Local login required.`, no rows/attachment. Task cancellation propagates; no retry. |
| None/wrong dynamic source, snapshot exception, malformed snapshot/metadata/row, source-reference replacement, ordinary processing/serialization failure |503 JSON exactly `{"error":"Runtime log source unavailable.","state":"unavailable","coverage":"connection_executor_attempt_failure_only"}`; no attachment, private exception logging/reflection, second source read or fabricated empty rows/counters. |
| Valid detached or attached empty/nonempty capture |200 with honest captured state/window metadata; empty matches allowed, never health/completeness. Export can download an honest detached capture. |

All responses retain existing no-store/CSP/nosniff/frame/referrer posture and no
CORS/secret cookie renewal. No new log messages about request validation/errors,
raw body, source failure or exported values.

## 7. Precise future BUILD boundary and scoped replay

After integrator/reviewer agreement and shared-source release:

- `src/nexus/management/server.py` and `nexus/management/server.py` only:
  register the fixed POST handler; small private strict-query/time/snapshot
  validation/selection functions may stay in this file and must be consumed by
  that handler. Reuse existing `_json`, source injection and protection; no
  general query framework, scripts seam or middleware policy refactor.
- NEW `tests/test_runtime_log_query.py`: production consumer, real qualified
  source and generated synthetic producer records/in-process protected requests.
- NEW BUILD receipt/evidence, separately authorized then.

RuntimeLogSource/Logger/retry/executor/lifecycle/owner/source class qualification
is read-only. All old tests/LOG contracts/receipts/sealed package pins/status/
register/indices, other APIs, UI and provider/account/control/config/history
files are read-only. No source attachment/default activation/ingestion/persistence/
producer-message, endpoint/service/correlation/privacy-field changes. Source
mirrors must remain byte-equal. A necessary extra source/old-test edit stops
affected BUILD for explicit scope resolution; no silent “compatibility fix”.

Future one fresh affected baseline plus coherent candidate/independent replay:
reuse existing API/export tests and their actual retry/borrowed-source fixtures,
new query controls, immediately affected protected-POST/strict-body nodes.
No full source/prefilter/lifecycle/permutation/full suite merely because reviewed;
carry unchanged LOG-R qualification and execute the new real source-to-query seam.
Use canonical supported interpreter/safe_pytest/plugin/guard with inspected
synthetic side effects. New real retry case must use actual controlled canonical
ConnectionExecutor→existing Logger→explicitly attached exact source, never direct
ring injection as the sole producer proof. Attachment occurs in owned test setup,
not by a query. No sockets/browser/installed/host work.

## 8. Independent frozen non-compensatory oracles

All **NOT_RUN**; names are future test suggestions, not acceptance or a new
framework. Preserve first failures/exact populations/exits/guard/hash custody;
diagnose earliest layer, at most one authorized bounded fixture correction,
never relax the source/privacy/coverage oracle.

- **LQ01 Actual consumed path:** real controlled retry then protected POST consumes
  one snapshot64, strict filters and returned rows/metadata. Literal empty/nonempty
  envelope/key/type assertions; no helper-only or mocked-source-only delivery.
- **LQ02 UTC precision:** both inclusive microsecond boundaries, equal bounds,
  null-sided/unbounded range, calendar/year/offset/naive/precision/leap-second/
  whitespace/wrong-type/null distinctions. Nonmonotonic row timestamps preserve
  source order. Unsupported severity is400, not an empty invented level.
- **LQ03 Strict input/admission:** all five required, unknown/service/correlation/
  search/credential fields, duplicate/nested duplicates/nonfinite/nonobject JSON,
  limit bool/float/string/0/65, export0/1/null, content-type/cap/encoding.
  Session/cookie-only/expired/CSRF/origin/Host/query/duplicate security-header
  refusals precede source calls. Test auth revocation during body-read await.
- **LQ04 Correct selection/counts:** snapshot64 independent of request limit,
  filter-before-limit, newest matching tail preserving order, exact N/M/R/M-R.
  A matched old row outside64 cannot appear. Real270 producer records retain
  source evicted14/truncated192/oldest15/latest270; matching zero is not complete
  history. Do not reuse private full ring or attach-generation counts as results.
- **LQ05 Unavailable/hostile:** None/snapshot failure/wrong dynamic source and
  malformed plain shape/types/fixed values/sequences/time/extra keys fail503
  without any hostile str/repr/eq callback, raw reflection, partial rows or retry.
  Source-returned rows that would not match still must pass validation.
- **LQ06 Capture/drift:** one snapshot call per valid source request; detach/
  reattach before vs after capture have explicit captured-state semantics.
  Replaced source reference refuses503 without reading replacement. Final expired/
  revoked auth/closing transport/cancel cannot deliver captured rows/attachment.
- **LQ07 Export:** true/false same captured body bytes; exact fixed query filename/
  JSON content type on successful true only. Every error lacks attachment.
  Existing GET/export bodies/headers/filename/query refusal remain exact.
- **LQ08 No effects/privacy/detachment:** source rows/order/counters/generation/
  handles, unrelated sinks, management-event sequence, configuration/history/
  runtime/control/files unchanged by reads. Existing auth effects excluded from
  that narrower claim explicitly. No attach/close/producer/runtime/control/log
  callback; mutating returned query data cannot change source/later results.
  Canary raw exceptions/endpoints/transactions/accounts/capabilities/key/path/
  unsupported attribution never reach success/error/export.
- **LQ09 Preservation/custody:** current closed row/source qualification and
  both server mirrors; old GETs/other API/middleware semantics and original sealed
  evidence unchanged. Package closure/install remains separately governed;
  no stale inventory/pin refresh or viewer qualification to make source pass.

No invented service/correlation/search support, default live logs, complete
time-history access, full D02/installed/browser/human/product acceptance.
Pinned orchestration/native-method recovery remains scoped as existing receipts;
no fresh private/network recovery or native certification here. Substitute is
structured source-informed contract and non-compensatory independent oracles.
Actual execution/cost/comparative savings UNKNOWN; new acceptance0.

Only this NEW contract was written; no source/tests/old records/status/register,
commits/push/worktree/network/browser/live/real credentials/Docker/workers/
occupancy operations. Next: integrator agreement + independent contract review,
then exact bounded BUILD handoff. VIEWER STOP remains unchanged.
