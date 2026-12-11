# Runtime-log filtered read/export — independent frozen validation constraints

2026-12-11. **CONTRACT_ONLY; CANDIDATE_REVIEW/TESTS_NOT_RUN.**
Immutable baseline `07b4dad48e510ed32a66b268ae2a5f9e3faa8f04`;
production source unchanged from e255d004.
No moving `runtime-log-query-contract-20261211.md` inspected.
Independent producer/reviewer roles, same agent/model; not model diversity.

## Authority and hard scope

Committed `evidence/terminal-reconciliation-20261211/log-query-boundary.md`,
LOG-R/LOG-A/LOG-E contracts and their actual source/handler govern the additive
backend outcome. **Read and retain viewer STOP**
`events-ui-review-blocked-20261204.md:24–34`: no retry, alternative tool/model
route, browser/viewer/installed combined qualification or full D02 claim.
This backend contract is not a means around that block.

Only this NEW receipt written. No source/tests/old-record/status/register edits,
collection/tests/requests, commits/push, network/live/real credentials/UI/Docker/
workers/occupancy. No source activation, dependency installation, source
requalification campaign, new test framework or full suite.
Source/contract inspection uses committed Git objects only.

## Source facts that constrain the new consumer

- Qualified exact RuntimeLogSource accepts one closed executor-retry ERROR event,
  not arbitrary log messages. Production rows exclude service/correlation/search
  data. `scripts/log_access_seam.py` fixture ingestion is not this authority.
- Canonical ConnectionExecutor inherits BaseExecutor retry, which logs the exact
  failure through the existing Logger facade/real Loguru. The source accepts
  exact trusted Loguru types and emits fixed safe rows; module labels are not
  cryptographic producer authentication.
- Source capacity256; `snapshot(64)` returns newest up-to64 copied rows in retained
  sequence order. `truncated` counts ring rows omitted by snapshot, not query
  nonmatches; `oldest_sequence` describes the ring, which can predate the first
  retrieved row. Counters and detached/attach-generation metadata have their own
  existing meanings. Reattach clears prior window and reports discarded rows.
- Source timestamps are aware UTC, canonical microsecond ISO strings ending Z,
  from bounded1970..9998 producer datetimes. Severity is exactly lowercase error.
  No independent source of info/warning/service/text-search records exists.
- Existing GET read/export share exactly one handler and fixed snapshot64 body.
  Export adds only fixed successful attachment header
  `attachment; filename="nexus-runtime-retry-logs.json"`.
  None/ordinary snapshot exception gives fixed503 unavailable; detached is
  configured, not unavailable. Ordinary GET has no attachment.
- Middleware rejects query strings and ambiguous security headers, validates
  Host/origin/fetch-site/forwarded/client scope/session, and requires same-origin
  CSRF for POST. `_json` supports duplicate-key rejection and strict constants.
  Source reads have no configuration/history/control/logging ownership role.
  Existing session/authentication effects are not redefined as whole-route
  session-free purity: these are authenticated endpoints, unlike public status.

## Frozen semantic oracles

All LQ-01–12 execution dispositions: **NOT_RUN**.
Exact future operation/response literals await the committed producer contract.

| ID | Required positive/negative proof |
| --- | --- |
| LQ-01 Actual consumed producer | Controlled inherited retry on canonical ConnectionExecutor→actual Logger/real Loguru→explicitly attached exact qualified source→actual protected additive handler→filtered read/export. Observe actual result/call order/attempt/exception/cancellation parity. Helper-only fixtures, direct arbitrary row ingestion, fake logger fallback or management events cannot establish this seam. Real network/VPN/process behavior remains mocked/excluded. |
| LQ-02 Exactly one retrieval | Each accepted new read/export calls actual source.snapshot exactly once with literal64, irrespective of requested result limit. Filter only that returned detached snapshot; no second read to refill matches, source limit substitution, ring/private-state traversal, cursor/persistence/history read or source refresh. Reject malformed requests before source call. Concurrent source append/close/reattach after retrieval cannot mix another generation into that response. |
| LQ-03 Aware inclusive times | Compare parsed aware instants at the agreed precision, inclusively at both bounds; from==to can match that exact instant. Equivalent offsets, if admitted, compare after UTC conversion, never lexical string ordering. Invalid/naive/impossible/out-of-range/malformed/non-string bounds and reversed intervals refuse; no local timezone inference, now defaults, truncation/rounding that widens a query, coercion or arbitrary tzinfo callbacks. One-microsecond edge cases must discriminate inclusivity. |
| LQ-04 Severity/limit strictness | Only the authorized exact severity error is meaningful; unsupported severity/aliases/case/numbers/objects are refused rather than fabricated empty evidence. Limit exact int1..64, not bool/float/string/null or coerced input. Match first, then apply the agreed result-limit selection while preserving source order. Requested limit never increases scanned coverage or changes source.snapshot64. |
| LQ-05 Closed copied rows | Returned rows retain only existing allowed field types/values, fixed message/kind/source/scope and execution_context. No service/correlation/endpoint/account/profile/path/URL/IP/raw-message/error/exception/ciphertext/capability fields. Unsupported service/correlation/search selectors refuse, never silently ignore or invent attribution. New/nested returned containers cannot mutate snapshot/source/later results; do not invoke hostile value repr/str/eq to sanitize or classify. |
| LQ-06 Honest coverage/loss | Clearly identify filtering coverage as only the retrieved up-to64 snapshot, NOT all256 ring entries or complete history. Preserve upstream eviction/truncation/rejected/ignored/observer-failure/attach-discard counts, capacity/state/generation/sequence bounds/retention semantics even when no row matches. Do not substitute result counts/bounds for upstream counts/bounds or reset truncation after filtering. Any added scanned/matched/returned/limited count must have distinct exact definitions. |
| LQ-07 Empty/detached/unavailable | Attached empty, attached nonmatching, detached retained rows and reattached-cleared window remain distinct from no source or source failure. No empty=healthy/no-errors/all-history-scanned claim. Missing/ordinary failed snapshot yields agreed fixed sanitized unavailable response, not empty success or exception reflection. No attachment header on failure. Malformed returned shape/value cannot expose private DTOs or silently become a trusted complete result. |
| LQ-08 Protected strict POST | Actual additive POST route uses existing session/Host/origin/client/forwarded/fetch-site/query/duplicate-header admission plus CSRF; no cookie-only authentication or URL capability. Strict bounded unique-object JSON, nested duplicate rejection, nonfinite/type/unknown-field/operation rejection and media/body-size policy. Session/revocation and transport/request authority after any body-read await must not permit unauthorized source disclosure; new handling must not relax old GET behavior. Exact error/body/status/allowed fields freeze before tests. |
| LQ-09 Export/read identity | For the same captured source state and normalized request, filtered read/export select the same rows and coverage/query metadata. Successful export is application/json with one fixed literal attachment filename, never request/path/header-selected or interpolated. Ordinary read has no attachment; failures have none. Preserve no-store/security headers. No file creation, download history, archive, export persistence or client-save qualification. |
| LQ-10 Existing routes exact | Existing GET `/api/runtime-logs` and `/export` retain their literal snapshot64 JSON/schema/metadata, fixed export header and unavailable503 behavior. Query strings still reject on old AND new routes. No optional query mode reshapes old GET responses, changes CSRF posture, broadens source class acceptance or adds headers/metadata by accident. Compare exact bodies on unchanged source states, not subset assertions or dual-version acceptance. |
| LQ-11 Read noninterference | New requests do not attach/close/reconfigure source/logger, change sinks/counters/ring/sequence/generation, append events, mutate retry/runtime/control/config/history, create task/timer/probe or persist. Capture meaningful pre/post source/handler/dependency facts; distinguish explicitly authorized fixture setup from the poisoned read boundary. Owner's existing startup/cleanup and borrowed-source semantics stay unchanged, not newly activated by filtering. |
| LQ-12 Privacy/custody/ceilings | Hostile raw producer/request/exception values and session/CSRF canaries never appear in rows, metadata, errors, response headers or new logs. Preserve source/mirror identities, packaged imports and canonical query consumer. No Source policy rewrite, fixture LogWindow bridge, silent ingestion source, source activation/default logging change, health inference or viewer/STOP bypass. Existing source qualification carries only at exact applicable identities; new caller seam needs fresh proof. |

These are non-compensatory: one canonical happy-path row cannot compensate for
expanded coverage claims, secret leakage, repeated snapshots, weakened auth,
old-route changes or source-lifecycle effects.

## Genuine producer-contract decisions not yet committed to this review

No policy is invented here; settle these in the versioned producer contract:

1. **Transport and representation:** exact additive POST path(s)/field allowlist,
   required fields/defaults and exact closed success/error schema. Is filtered
   output a new envelope containing unchanged source metadata, or explicitly
   labelled separate source/query fields? Fix export filename literal and
   unchanged GET semantics; do not overload fixture grants/completeness metadata.
2. **Time syntax/precision:** accepted aware timestamp grammar, UTC-only versus
   permitted offsets converted to UTC, range, fractional precision and handling
   of excess digits/leap seconds/unknown offsets. Source precision is microseconds;
   accepting higher precision by silently rounding could change inclusive matches.
   Define omitted lower/upper bounds separately from explicit null/empty values.
3. **Severity/default/null and limit selection:** required/optional severity and
   limit, omission defaults, whether any explicit null is admitted, and which
   matches survive a smaller limit (e.g. newest matches in original order).
   Preserving order alone does not choose first versus last matching rows.
   No admitted value may invent absent severities or widen source coverage.
4. **Metadata/count meaning:** exact distinction between original upstream ring
   bounds/loss and retrieved/filtered result facts. If adding counts, specify
   scanned versus matched-before-limit versus returned/omitted-by-query-limit;
   no implied count of matching rows outside retrieved64. Preserve upstream
   truncated even when requested limit or filter returns zero.
5. **Unavailable/invalid shape and late auth:** exact fixed response on absent/
   failed/malformed snapshot and request error versus source failure; detached
   remains configured. Specify source-call ordering and authorization recheck
   after request-body awaits, plus no raw-value reflection/attachment on failure.

These are narrow representation/precision/null/coverage/admission questions,
not requests for source expansion, a new logging framework, viewer work or a
standalone assessment campaign. No contract contradiction is inferred before
the committed producer document is handed off.

## Minimal gated future validation

After committed producer-contract agreement and exact source handoff, inspect
changed implementation/new tests first. One coherent caller round should reuse
existing canonical retry/Logger/source and in-process authenticated fixtures,
with existing `test_runtime_log_api.py`/`test_runtime_log_export.py` regressions,
new filtered handler cases and only directly affected representative security/
ownership seams. Do not replay full LOG-R source qualification/prefilter/owner/
installed populations by default or run the full suite.

Include one real producer journey, discriminating time/limit/metadata controls,
one actual snapshot64 truncation/eviction plus detached/reattach case, poison
forbidden effects, and matched old GET/new export/read literal results. High
volume coverage setup must not be mislabeled canonical executor provenance.
Reuse exact-version source evidence for unchanged internals. Freeze actual node
population after source review; no standalone tests/framework or guessed count
now. Use existing supported safe harness/qualified real-Loguru dependency,
packaged imports and synthetic temporary state; no application sockets.

Record source/test/harness hashes, native exit/population/guard, snapshot call
count/argument and each reached critical fact. Keep raw producer/private logs and
generated credentials out of published evidence. Route source defects to BUILD;
no reviewer source/original-test/oracle fixes or automatic retry authority here.

## Immutable inputs and exit

| Committed input | Git blob |
| --- | --- |
| log-query-boundary.md under terminal-reconciliation evidence |bba62d8f840424574b8ac376ecb88dce8d657727 |
| runtime-log-source-contract-v1.md |b2f9a4b91adabfcc85340b85b7bb178bbd955043 |
| runtime-log-api-contract-v1.md |f8363f9bd44b2620229da5fb7f6f82c2c045e2f0 |
| runtime-log-export-contract-v1.md |7e3cb2e3250df517b76dc782299ffb95592cf0ec |
| events-ui-review-blocked-20261204.md |371037613e4256732a1b63b61f2a5fb7fbd70208 |
| src/nexus/observability/runtime_logs.py |5408f510ed24aa521fd3093bce7c4dab2c274ae6 |
| src/nexus/management/server.py |5513544155f53e4a7f175b7392da9f589320303e |
| src/nexus/executors/base_executor.py |8f72d40b2cf369acfc734ba85a64034a13d0462a |
| src/nexus/logger.py facade |5a96523cdaa2e7f0108862f52f76875fa65a8f2d |

Also inspected committed ConnectionExecutor and actual utilities.logger facade
path to distinguish real producer flow from dummy fallback. An optional lookup
of nonexistent `stage-07-contract.md` yielded no input; no requirement/result is
inferred from it. Governing recovered source/API/export requirements above remain
the authority; native-method recovery limitations carry, not new certification.

**Exit: LQ-01–12 frozen; await committed producer contract, agreement and exact
source handoff.** No tests/collection/execution, current acceptance, source
qualification replay or new viewer result. Existing integration7H12/Q01/G17,
installed/human/live/native and full D02 gates remain separate. Product
obligations closed0; actual costs/savings UNKNOWN.

## Versioned producer-contract agreement — 2026-12-11

**AGREED_READY_FOR_BUILD.** Reviewed committed
`runtime-log-query-contract-20261211.md` at
`1027a55cb2b6737718abcfa2f4d6ddb8729f8dc7`,
blob `51d60faab04952574f0ea266fbee8e45f153fc7b`.
Earlier questions above remain the historical pre-design-read record.
No material contradiction with reviewer LQ-01–12 or the qualified snapshot
semantics was identified.

| Earlier question | Committed resolution / agreement |
| --- | --- |
| Transport/representation | POST `/api/runtime-logs/query`; exactly five required fields; explicit export boolean. Exact versioned envelope, fixed query export filename, old GET/HEAD bodies/headers/query rejection untouched. |
| Time syntax/precision | Exactly27 ASCII UTC characters with six fractional digits,1970..9998 Gregorian range; inclusive comparison, equal bounds valid. Only bounds admit null; offsets/rounding/coercion/variable precision refused. Matches actual canonical source timestamp representation. |
| Severity/default/limit | Exact error, strict integer1..64 and boolean export, no omitted defaults. Filter every retrieved row, take newest matching tail in original sequence order; nonmonotonic producer times do not reorder rows. |
| Coverage/counts | One snapshot64; N retrieved, M matched, R returned, query_truncated=M-R. Original14 source metadata fields copied separately, including ring-wide oldest/latest and upstream truncated/evicted counts; no unfiltered rows duplicated or all-ring/history completeness claim. |
| Unavailable/admission/late authority | Exact sanitized400/503/401 behavior, existing415/413/admission conventions, type-safe validation before callbacks/serialization, post-body and post-serialization authorization checks plus final source-reference identity check. No await from capture through response; same-source lifecycle drift serves the one captured state, replacement refuses without another read. |

The proposed snapshot coherence checks admit actual source states: empty detached
generation0, attached empty, retained detached rows, reattached-cleared windows,
and full256-row windows returning64 with truncated192. Full-ring oldest may
precede the first returned row; query filtering never rewrites that metadata.
Closed11-field rows and fixed severity/message/context remain the existing
source contract, not a new sanitizer or raw-message channel.

Together the real producer-to-handler requirement, exact-one retrieval, strict
UTC/filter/limit rules, detached closed copies, loss/coverage metadata, matched
export/read bodies, old-route literal preservation and narrow noninterference
constraints cover reviewer LQ-01–12. Producer LQ01–09 labels are its grouping,
not a renumbering or replacement of this reviewer's twelve critical obligations.

Agreement is limited to mirrored server source plus new tests/BUILD evidence
under explicit ownership. Source/Logger/executor/lifecycle/default activation
remain read-only. Viewer STOP and all full-D02/installed/human/live ceilings
remain unchanged. No cosmetic amendment, source-scope expansion or additional
architecture loop is required by this review.

This is **contract agreement, not execution/implementation acceptance**.
BUILD still requires integrator source release; reviewer source inspection/tests
await an explicit exact committed candidate handoff. No tests, requests, source/
other-record/status/register changes, commits/push or operational actions here.

## Exact committed validation — 2026-12-11

**PASS_SCOPED_RUNTIME_LOG_QUERY** at
`d5d2552f0652e4a36084e76eeaf0ac225c9f3105`, clean at recovery.
Earlier contract questions/agreement remain historical. Reviewed the committed
server diff, all new95-case tests, original API/export tests/dispatcher, producer
receipt, original real-Loguru plugin and cleanup/harness dependencies before tests.
No moving implementation or viewer counterpart was inspected.

### Source and dependency findings

The actual POST consumer implements the agreed ordering: strict request before
source access; post-body authority; one exact source.snapshot64; complete closed
snapshot validation; inclusive time match then newest matched tail in sequence
order; response serialization; final task/session/CSRF/transport and source
reference checks. No await after capture, ring traversal, follow-up retrieval,
source construction/activation or response-time generation polling.
All captured rows are validated even if they fail the requested filter.
Original14 upstream metadata fields remain separate from N/M/R/M-R query facts.

Only server mirrors and new query tests differ in the source/test/script scope
from the agreed contract checkpoint. Existing `protect`, `runtime_logs`, `_json`,
`runtime_log_lifecycle` and `cleanup` function ASTs are exact baseline matches.
Qualified source, Logger/executor, original API/export tests and source ownership
remain unchanged. No source defect requiring BUILD correction was found in this
bounded review.

Original plugin resolved read-only from
`H:\nexus-fullsuite-wt\zt_real_loguru.py`, exact before/after SHA256
`c56915f7e8765fe99f28c3dafcc5607464f39e7070696e6806aed7c45a279934`.
No replacement/install. Actual real Loguru0.8.0 module resolution is retained in
`source-and-dependency-identity.json`; the real canonical producer journey reaches
the exact qualified source, not dummy fallback ingestion.
Canonical cleanup plugin only finishes/removes this test process's sinks after
execution; it does not change product/request lifecycle.

Both server checkout mirrors have identical raw SHA256
`da21185fb8beb76ef61db816faa5515d8387d9b9663450798b7bc15d65ed11fb`.
Committed raw server SHA256 is
`24c259a8e4a884d6f44782d7bc87a2149058199b6e3f878b9487769e45b51908`.
Difference is newline representation only; normalized bytes and full ASTs match.
The new test's raw bytes equal the committed blob. No source normalization:
replay qualifies the canonical clean checkout with both raw identities recorded,
not a separate LF-byte installed replay.
Producer content identity ac864a58… is a manifest digest, **not** the handoff
commit or an independent test result.

### Fresh coherent execution

Supported Python `J:\GitHub\nexus\.venv\Scripts\python.exe`,
CPython3.12.10/pytest9.2.0/pytest-asyncio1.5.0/aiohttp3.14.5.
PYTHONIOENCODING=utf-8, original plugin directory/repository on PYTHONPATH;
TEMP/TMP and raw capture in approved OpenCode temp.
One fresh execution using:

```text
-B -P scripts/safe_pytest.py -v -s --tb=short -o addopts=
-p pytest_asyncio.plugin -p zt_real_loguru -p scripts.egress_diagnostic_test_cleanup
```

Targets and actual passed populations:

| Target | Passed |
| --- | ---: |
| tests/test_runtime_log_api.py |20 |
| tests/test_runtime_log_export.py |9 |
| tests/test_management_server.py::test_mutations_need_origin_and_csrf_and_no_query_tokens |1 |
| tests/test_runtime_log_query.py |95 |
| evidence-local test_independent_lq.py |4 |
| **Collected/passed** |**129** |

**129 passed in9.91s; native exit0; wrapper wall10.8546739s.**
No failed/skipped/deselected cases or fixture corrections/retries.
Packaged imports `<repo>/src/nexus`; offline guard blocked events `[]`.
Pre-session existing asyncio fixture-loop-scope deprecation output is retained
privately; no pytest warning count appears in the outcome summary.
Harness is a defensive audit guard, not an OS sandbox.
No extra guard qualification, standalone baseline, LOG-R/prefilter/owner campaign,
installed test or full suite was run. Producer baseline30/candidate125 pass
results remain carried and separate, not counted as fresh independent execution.

### Reached reviewer LQ-01–12

All twelve are **PASS_SCOPED**, with the following reached evidence:

| Oracle | Fresh observed fact |
| --- | --- |
| LQ-01 | Actual ConnectionExecutor inherited retry→Logger/real Loguru→fixture-attached qualified source→protected POST. Failure/success result and call order, terminal exception identity and cancellation preserved; returned closed rows are real source observations. |
| LQ-02 | Source spy exactly once with64 per valid request regardless of output limit. Held-out retained matching rows15..206 are not refilled into a query of retrieved207..270: N64/M0/R0, evicted14/truncated192 retained. No replacement-source read. |
| LQ-03 | Inclusive/equal/null-sided microsecond bounds and strict invalid calendar/year/offset/naive/precision/type rejection. Held-out exact1970 and9998 endpoints each retrieve/match/return one row with one snapshot. |
| LQ-04 | Exact error/int1..64/bool-export semantics, refusal before source on invalid values. Match-before-limit and newest matching sequence tail; nonmonotonic timestamps do not sort or reverse output. |
| LQ-05 | Literal closed envelope/11-field copied rows; malformed/hostile keys/values/types/messages/context/generation/time/sequence fail503 even when nonmatching, without str/repr/eq callbacks. Output mutation cannot alter source or later reads. |
| LQ-06 | Actual facade-volume source produces honest64 retrieval/14 evictions/192 upstream truncation; source sequence continuity across prior events/reattach retained. Exact upstream metadata untouched on zero match; query N/M/R/M-R have separate meanings. Facade volume is not mislabeled executor provenance. |
| LQ-07 | Attached empty, detached retained and reattached-cleared state/discard counters preserved. None/duck/subclass/source/serialization/malformed snapshots give fixed503, no attachment/partial rows/retry. Same-source drift serves captured state, never a merged current state. |
| LQ-08 | Actual protected POST rejects session/cookie/origin/Host/CSRF/fetch-site/forwarded/query/duplicate headers; strict required/unknown fields, nested duplicate/nonfinite/nonobject JSON, media/size/encoding/time/type checks. Revocation during body await produces401 before any source read. |
| LQ-09 | Same captured state gives byte-identical new read/export bodies, fixed query attachment only on success; errors have none. Final session/CSRF/transport/cancellation controls discard rows or propagate cancellation. Held-out source replacement during serialization yields503, one old snapshot, zero replacement reads, no attachment. |
| LQ-10 | Original GET read/export exact unwrapped snapshot body, no ordinary attachment, original filename and query refusal remain; original30 regressions pass and unchanged handler/middleware ASTs independently verified. No new envelope/POST policy is applied to old GET. |
| LQ-11 | Poisoned attach/close/config/control/event/task paths not called during query; source ring identity/values/counters/generation/sequence/handle, event sequence and synthetic file hashes unchanged. Existing authenticated session/auth effects are explicitly outside this narrower no-feedback claim. |
| LQ-12 | Producer/request/exception/capability/key-path canaries excluded from success/error/export; trusted exact source and unchanged privacy/default policy. Actual packaged-server path and raw mirror equality asserted. No fixture LogWindow ingestion, source activation, viewer operation or STOP workaround. |

Four minimal held-outs close immediate caller gaps only: retained-but-unretrieved
matches, serialization-time source-reference replacement, and two supported
timestamp-year extremes. No expanded source qualification/permutation framework.
Assertions plus source review are not exhaustive hostile-object/race proofs,
cryptographic producer identity, all-ring/history coverage or live health.

### Custody, privacy and exit

**31 scoped paths** have unchanged before/after SHA256: source/test/harness/
dependency inputs, exact external plugin, producer receipt/sealed evidence,
governing LOG contracts/STOP and held-out source. Historical source qualifications
are referenced by immutable identities, not copied into another5554-path ledger.
Final HEAD remains d5d2552f. No source/original-test/oracle repair or other-record/
status/register change, commit/push, UI/network/live/real credentials/Docker/
workers/occupancy action. Raw producer/test capture stays private; only reviewed
synthetic held-out source, safe facts and scanned identity summaries are published.

Evidence under `evidence/runtime-log-query-validation-20261211/`:
`custody-before.json`, `custody-after.json`, `source-and-dependency-identity.json`,
`preservation-result.json`, `replay-exit.json`, `safe-replay-result.json`,
`test_independent_lq.py`, `credential-scan.json`, `hash-manifest.json`.
No arbitrary raw rows, generated keys/accounts or raw log dumps are copied.

**VIEWER STOP remains absolute.** No installed/browser/client-save/full D02,
human/live/native/full-product or integrated acceptance. Existing H12/Q01/G17
holds remain; this same-agent/model independent producer review is not model
diversity. Publication/remote readback is integrator-owned, NOT_RUN here.

Approach: one affected125-case closure plus four discriminating caller controls,
cost above; active/token/provider cost/savings UNKNOWN. Twelve scoped validator
oracles reached, not twelve whole-product acceptances. Next frontier is
integrator exact-version publication/handoff of this additive backend capability;
no source defect is pending from this review.
