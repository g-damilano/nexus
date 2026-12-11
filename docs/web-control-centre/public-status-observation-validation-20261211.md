# Public canonical observation — independent frozen validation contract

Date: 2026-12-11. **CONTRACT_ONLY; CANDIDATE_REVIEW/TESTS_NOT_RUN.**
Immutable baseline `a1f17bcd8e4840e2e763f7277eeaabc06fd43b5e`.
Only committed contract/source objects were inspected, not BUILD's in-flight files.
No clocks, requests, history operations, test collection or application execution.

## Outcome, authority and boundary

Governing design:
[`public-status-observation-contract-20261211.md`](public-status-observation-contract-20261211.md),
blob `b6072dd60e67863036ba24ed7f30e6babcfd46d8`.
Freeze consumed logged-out `/status` v2 over bounded canonical in-memory passive
observations, with **null currentness**, unknown current health, coarse actual
event time/fixed incident metadata and DNS configuration **None**, not False.
Use one shared pure evaluator without changing authenticated diagnostics effects,
private v1 projection behavior or public access/security posture.

BUILD owns its separately authorized source/test boundary. Reviewer writes ONLY
this NEW file and `evidence/public-status-observation-validation-20261211/`.
No source/original-test/status/register/sealed-evidence edits, commits/push,
real credentials/network, UI/browser, Docker, workers/occupancy or live actions.
Same separate reviewer session/model, not model diversity or human acceptance.
Earlier acquisition/account evidence stays sealed; no unrelated replay/re-review.
Recovered orchestration/native-method limits carry, not new method certification.

Exit now: critical semantic oracles and baseline hazards. Explicit exact committed
source handoff is required before candidate inspection or affected replay.
No all-ND-08/release, current health, installed/live/detection or independent
monitor qualification is inferred.

## Source observations and immediate route-purity blocker

1. Diagnostics begin/completion captures source **and redistribution target**
   intent/profile/controller/epoch binding. It records passive completed-request
   available/degraded evidence, not continuous VPN/DNS/component health.
2. `diagnostics.snapshot` can retain/persist, reopen binding/profile dependencies,
   invalidate records and change open incidents to coverage_lost. Manager
   `service_status()` also snapshots configuration and changes diagnostics.
   Neither can be called by the public read.
3. Configuration `_read()` can invalidate `_identity_revision`; management
   snapshot may mint incarnation trust. Read-only filesystem access alone does
   not establish side-effect-free current intent capture.
4. Restore loses binding/tick, changes epoch and historical incident coverage.
   A recently restored wall timestamp cannot establish current public evidence.
5. Baseline v1 pure projection rejects DNS None; the current hardcoded handler
   supplies False without a configuration source. The frozen explicit v2
   literal-route delta corrects this, not v1's fixture semantics.
6. **Whole-route hazard:** baseline `server.py:312` unconditionally calls
   `manager.session(request)` even for public GET/HEAD. `Management.session`,
   lines139–150, removes expired in-memory sessions; in admin mode it calls
   `AdminAuthentication.session`, which loads the private authentication file.
   A pure observation helper alone therefore does not prove pure public access.

Item6 is source-observed, not an executed incident or a request for source
changes by this reviewer. It blocks any claim that the **whole public route**
has unchanged memory/no private dependency access until addressed and tested.
The governing no-login contract need not change: `/status` GET/HEAD already
requires no session. Any correction must retain security-header/Host/origin/
query checks and leave authenticated APIs/non-GET behavior unchanged.
Do not silently exempt middleware effects or test only empty session headers.
If the owner considers session effects unavoidable, return that exact conflict
for contract resolution rather than weakening the purity oracle.

No other blocking privacy expansion/contradiction was found in the stated
historical/unknown scope. Coarse event-minute/incident-presence disclosure is
explicitly authorized by this frozen contract; it is **not** anonymity or
traffic-correlation resistance, nor authority for extra public telemetry.

## Critical implementation-independent oracles

Use generated synthetic canonical events/keys/state and existing in-process
request fixtures only. Real begin/completion may create observations **before**
the public-read boundary; poison effects and capture state afterward.
Names of future helpers may differ, but semantic checks cannot be weakened.

| ID | Required positive/negative proof |
| --- | --- |
| PSO-01 Consumed exact v2 | Actual logged-out GET/HEAD consumes `ServiceDiagnostics.observation_view`, not a detached fixture or authenticated snapshot. Literal exact v2 top-level/component/request_path/incidents/flags schema, types and values; no opportunistic acceptance of v1/v2. No data gives null time/unavailable evidence+freshness/unknown binding+incidents. Route passes DNS None, exact currentness facts null and all qualification flags false. Serving-process management alone is operational/observed; overall, routing and request-path health remain unknown. |
| PSO-02 Whole-route no-effects/no-private-dependencies | Poison configuration `_read`/snapshot/management identity projection, manager.service_status, diagnostic snapshot/_binding/_retention/_persist, adapter validate/profile/binding/runtime/control snapshots, history load/save, observer/probe/persist and task/timer creation. GET/HEAD must call none. Include effectful session lookup/private auth-file load from middleware, with nonempty/expired synthetic capabilities; public reads cannot retire sessions or gain private-file dependency. Clock access is the one permitted explicit wall/monotonic pair, not an observer/task. Keep shared public security checks and protected APIs unchanged. |
| PSO-03 Complete state and detachment | Repeated GET/HEAD preserves ordered records/history/incidents/gaps, dropped/truncation flags, binding reference identities, invalidation, sequence/epoch/storage state, runtime/controller values, session map, configuration `_identity_revision`/incarnations/rollbacks/tokens and all synthetic state-file bytes/metadata as applicable. Capture meaningful identity/reference facts plus copied value state without invoking live binding objects' methods. Direct mutation of returned view/nested summaries cannot mutate canonical memory or later views; merely mutating decoded HTTP JSON is insufficient. |
| PSO-04 Shared pure evaluator/null currentness | One source-defined pure evaluator is actually used by both authenticated snapshot and public view. Spy/assert public supplies None for current intent/binding facts—not False, cached binding=True or a previous approval. Evaluator itself has no store/adapter/profile/observer callbacks or mutations. Authenticated path supplies exact structured intent/revision and all existing fresh source/target route/profile/controller facts. Public cannot synthesize them from hashes/lifecycle/cached fingerprints. Restore/foreign/reverted bytes or controllers cannot resurrect current/green public evidence. |
| PSO-05 Canonical passive evidence/unknown health | Seed real synthetic begin/completion outcomes before GET: latest available/degraded, only success, mixed services, newer success after older failure, source-to-target redistribution. Admit only canonical passive kind and valid outcomes. All leave overall/routing/request state unknown, never operational/degraded/outage inferred from passive outcome; no independently measured ingress/egress/DNS assertion. Event presence/time is outcome-neutral. Missing adapter/evidence does not trigger construction/probes or green fallback. |
| PSO-06 Shape/bounds/fail-closed | At most128 records/64 samples/32 incidents per record; unsupported shapes/overflow fail closed without partial DTO leakage, traversal of live objects or mutation. Exact numeric types reject bool, missing/negative/nonfinite/out-of-bound wall/event times (canonical history bound0..10**12). Invalid kind/outcome cannot masquerade as a sample. Clock/view/dependency failure yields fixed unknown/null metadata, no reflected exception/canary or response-time timestamp. Do not salvage malformed newest/future evidence into an apparently current older sample. |
| PSO-07 Time/TTL/history eligibility | Actual wall/event scalars finite/nonnegative/bounded; future event/rollback gives unknown freshness/null minute, not older apparent current data. Public uses canonical monotonic age:59.999→unverified;60→stale; negative/nonfinite/missing→unknown, never fresh/operational. Valid actual event minute may remain known if only monotonic age fails. Restored/prior-epoch/unbound/already-invalidated eligible record is historical before ordinary TTL classification. Seven-day eligibility is inclusive at cutoff, excludes older copies even memory-only; never deletes/increments truncation/saves or changes private store/no-store retention semantics. |
| PSO-08 Actual minute/time stability | Choose greatest eligible actual observed_at across all retained samples regardless of outcome/record order; floor to60s UTC Unix-seconds integer anchor, bounded and divisible by60. It represents the interval, not a fabricated request at the anchor. Repeated reads with no new event cannot move it. No HTTP clock/saved_at/mtime/config revision/newest-success substitution, age/remaining-TTL/series/request-rate/count disclosure. Event0 is valid, not false/missing by truthiness. |
| PSO-09 Ties without identity | Equal latest event times use unknown > historical > stale > unverified; historical binding only if all tied samples historical, otherwise unknown. Permuting record/service names/order/sequence and changing tied outcome alone cannot leak identity or change outcome-neutral selection. No hidden service-name/sequence “winner” or arrays/counts. |
| PSO-10 Fixed incident privacy | Eligible canonical open/resolved/coverage_lost incidents use seven-day last_observed_at, independently of the chosen sample. At most fixed `{current:unknown, previous:unknown|request_issue_observed}`. No eligible incident means unknown, not resolved/incident-free. No current outage, counts, IDs, raw reason/text, timestamps/resolution chronology, or open→coverage_lost mutation by public read. Expired/invalid incident does not fabricate absence of past issues or delete private evidence. |
| PSO-11 DNS tri-state/versioned route delta | Pure v2: None→unknown/unavailable; exact False→unconfigured/unavailable; True without qualifying evidence→unknown. Reject invalid falsy/type values rather than coercing to False. Actual route always passes None, no DNS/config read or new source for True/False. Keep v1 None refusal/seeded-fault/design-comparison results exact. New literal route expected body explicitly removes fixture_only for observation_scope, adds closed request_path, and preserves strict exact-body/canary/never-green assertions. No production DNS health authority added. |
| PSO-12 AUTH matched parity | Identical synthetic private inputs/request sequences preserve baseline authenticated output schema/values/reasons, generation/before_restart labels, TTL predicate, currentness prerequisites, sticky invalidation, open→coverage_lost, retention/persist calls and storage state. Public reads inserted before authenticated snapshot must change neither later private result nor effects. Include valid/expired/restored/foreign/changed-then-restored intent/member/profile/controller cases, store/no-store retention and private negative-clock/malformed behavior. New public sanitization must not silently “fix” private behavior or remove checks to make a shared evaluator look pure. |
| PSO-13 Exact privacy allowlist | Hostile canaries in service/endpoint/region/address/port/profile/path/user/client/credentials/log/exception/config/revision/generation/epoch/controller/fingerprint/storage/event/incident fields cannot appear. Construct closed public object; no dict-update with private DTO. No private arrays/counts/chronology even if every entry is redacted. Mutating returned view is detached. Only the authorized greatest-event minute and fixed previous-issue presence may cross the boundary. |
| PSO-14 Access/security and consumers | GET/HEAD remain no-login/no-cookie/no-CSRF, no-store and existing Host/origin/query/security-header rules; non-GET403/405 conventions retained, no protected API bypass. Existing `/health`, authenticated `/api/status`/diagnostics and UI contracts unchanged. Packaged/root diagnostics/server mirrors and projection's packaged/root/script copies match. No runtime import from scripts, alternate control plane, optional unused public-provider hook or new polling/monitor path. |

All14 execution dispositions are **NOT_RUN**. Every negative, parity and privacy
obligation is critical; a fresh-looking minute or passing happy-path route cannot
compensate for mutation, dependency access, semantic drift or leakage.

## Interpretation boundaries before BUILD approval

- **Middleware is inside the purity boundary.** The existing session lookup
  hazard must not be overlooked because the logged-out empty-header case passes.
  Removing a session dependency only for the already-public status read is
  different from relaxing authenticated API gates; verify both independently.
- **Public and private policies differ intentionally.** Public seven-day filtering,
  nonnegative bounded clocks and null currentness must not silently replace
  private malformed/negative-clock handling or effectful retention/invalidation.
  In baseline `snapshot`, age subtraction precedes its guarded validity block;
  even exception behavior can be part of matched private parity.
- **Future evidence is not older freshness.** For a rollback/future latest
  observation, do not simply discard it and display an older apparently valid
  minute. Fail closed as frozen in §5.2; no response-time anchor is allowed.
- **No arbitrary new DNS observation authority.** This route supplies None.
  A pure known-False fixture is not proof of actual unconfiguration; True alone
  cannot establish health. Any attempt to add a production source/cached boolean
  or DNS component success from passive requests is outside this contract.
- **Bounds and copies are semantic, not wholesale deepcopy.** Do not traverse/
  serialize/deepcopy live controller/binding objects merely to summarize them.
  Preserve bounded canonical value evidence and reference identity without
  invoking adapters or private dependency callbacks.
- **HEAD is qualified at the existing in-process handler boundary.** Check
  public access, headers/semantics and no effects; do not fabricate actual wire/
  browser evidence from a mocked request object.

These are not permissions to widen scope or redesign private diagnostics.
If owner implementation needs an incompatible auth/privacy/currentness change,
return the exact discrepancy before acceptance; no oracle weakening.

## Gated exact-candidate review/replay plan

After explicit committed source handoff: read the exact authorized diagnostics/
projection/server diff and all changed tests/side effects, source/mirror and
dependency hashes. Freeze original/sealed evidence before/after. Review genuine
fixture begin/completion setup effects separately from the poisoned public read.
Use existing supported Python/safe harness and mocked in-process request family;
no application sockets/network, real credentials, acquisition/account/full-suite
or installation replay.

Affected coherent population:
`test_management_status_projection.py`, `test_management_status_route.py`,
`test_service_diagnostics.py`, `test_service_diagnostics_review.py`,
`test_diagnostic_history.py`, `test_diagnostic_history_review.py` and new
`test_public_status_observation.py`; add only discriminating evidence-local
controls for missing immediate PSO observations. Inspect before execution and
confirm actual node populations; no new framework/permutation campaign.

Record per-phase actual view/evaluator inputs (null fact explicitly), dependency
call counts, state/identity/file hashes and public literal schema before combined
assertions. Retain native exits, counts/guard/elapsed, exact source/test/import
identity and first failures. Do not dump synthetic keys/secrets/private DTOs as
public evidence. Route real defects to BUILD; no reviewer source fixes,
unversioned fixture adjustment, repeated unchanged stop or softened literal body.

Approach: committed-baseline contract/effect-boundary recovery now rather than
inspect mutable implementation or repeat unrelated closed cohorts. New product
obligations closed:0. All test/collection/candidate/public-route operations
NOT_RUN. Active/wait/tokens/provider cost and comparative savings UNKNOWN.
Native-method, installed/browser/human/all-ND-08/live/release/G17 ceilings remain;
publication/readback integrator-owned and NOT_RUN here.
Next operation: explicit exact committed candidate handoff for PSO-01–14 replay.

Evidence:
[immutable inputs](evidence/public-status-observation-validation-20261211/contract-inputs.json).

---

## Explicit candidate review and fresh replay — 2026-12-11

**PASS_SCOPED_PSO_BACKEND** at explicit handoff
`d189dea212e9eca524280d0fe5f0b709008b7de5`. The contract-only statements above
remain the frozen pre-candidate record; this section records the subsequent
authorized review/replay, not a retroactive change to those oracles.

### Source review and custody

Reviewed the committed baseline-to-candidate production diagnostics/shared pure
evaluator/view, v2 projection, middleware/route and exact literal route-test delta,
and all503 lines of the new80-case test file before execution. Reviewed affected
diagnostics/history fixture/review populations and supported harness dependencies.
The v1 projection AST is an unchanged prefix of candidate projection; the private
test reference's snapshot AST equals the actual baseline snapshot after removing
only its test-function name/docstring. This avoids trusting an independently
rewritten paraphrase of private behavior.

The whole-route blocker is **closed within this scoped replay**: session lookup
is skipped only for GET/HEAD `/status`, after shared request admission checks.
Protected API/non-GET session gates remain. The handler consumes the real
diagnostics view with one wall/monotonic read pair and DNS None; failures return
fixed unknown metadata, not exception text or request-time event evidence.
The view is bounded in-memory classification without binding/identity/storage
callbacks. Both production consumers call the same pure currentness evaluator;
the public caller supplies explicit None, while authenticated extraction retains
fresh binding capture, retention/persistence and invalidation effects.

The exact-body route delta versions the contract to v2, removes fixture_only,
adds closed observation_scope/request_path and changes unsupported DNS False to
unknown. It neither accepts both versions nor replaces exact equality with a
subset assertion. No source defect requiring owner correction was found.

Raw diagnostics bytes (both mirrors) and projection copies equal committed
bytes. Server workspace mirrors are byte-identical to each other, with mixed
newlines (1060 LF bytes/970 CRLF pairs); committed server blobs are LF-only.
CRLF-to-LF normalization proves content equality, **not raw-byte equality**.
The reviewed/executed checkout SHA256 values are retained separately from Git
blob/raw committed SHA256. No source normalization or other source edit occurred.
Thus the producer's post-replay diagnostics normalization is independently
qualified on the final actual raw diagnostics bytes; server custody is explicitly
reported as checkout-vs-blob newline difference.

One pre-test custody assertion incorrectly assumed uniformly CRLF server
checkout bytes and exited1. Recorded the empty stdout/no capture file, assertion
failure and corrected mixed-newline diagnosis; no application tests had started, no
source/test oracle was changed. No reviewer test fixture correction was needed.

### Fresh execution, exact population and failures

Supported Python3.12.10, pytest9.2.0/pytest-asyncio1.5.0,
aiohttp3.14.5/cryptography51.0.0. Executed once using
`J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py`
with `-v -s`, the seven listed affected test files and evidence-local
`test_independent_pso.py`. Harness enforced packaged `src/nexus` imports and
isolated temporary state; this is a defensive audit guard, not an OS sandbox.

| Population | Passed |
| --- | ---: |
| Existing projection | 31 |
| Versioned route | 8 |
| Service diagnostics | 20 |
| Service diagnostics review | 25 |
| Diagnostic history | 19 |
| Diagnostic history review | 34 |
| New producer public observation closure | 80 |
| Minimal independent held-outs | 3 |
| **Total collected/passed** | **220** |

**220 passed in7.63s; native exit0; wrapper elapsed8.3948586s; guard events `[]`.**
No failures, deselection or fixture corrections in this reviewer replay.
Retained the environment's unset asyncio fixture-loop-scope deprecation warning;
it did not change native exit or test population.

Producer history remains distinct and sealed: baseline137 passed; initial
215 passed/2 failed due to redistribution fixture setup before GET; one
producer fixture correction; final217 passed. This reviewer did not erase those
failures, count them as fresh reviewer results, or repeat their failed setup.

### Reached critical facts

All PSO-01–14 are **PASS_SCOPED**, based on source review plus these fresh
assertions; no conclusion is inferred solely from the aggregate test count.

| Oracle | Reached fact in fresh replay |
| --- | --- |
| PSO-01 | Actual GET/HEAD literal v2 consumes real completed passive requests, including qualified redistribution and both200/503; DNS unknown, null currentness and false qualification flags. |
| PSO-02 | Whole-route poisoned manager/config/control/adapter/profile/binding/history/observer/task dependencies not called. Real admin held-out: four GET/HEAD reads, session calls0/private admin load calls0, four wall and four monotonic reads. |
| PSO-03 | Canonical value state and binding identities, runtime controllers/active membership, sessions and file bytes/mtime preserved. Held-out additionally populated incarnation/rollback identity state and retained file mode/hash facts; all unchanged. Nested returned incident mutation cannot affect later views. |
| PSO-04 | Public evaluator spies observed explicit context=None; held-out private caller reached the same evaluator once with non-null context. No public fresh binding producer/cached approval hook. |
| PSO-05 | Successful/degraded passive source/target requests leave overall/routing/request health unknown; latest event is selected regardless of request outcome. Only management process is operational. |
| PSO-06 | Wrong shapes,128/64/32 overflow, boolean/negative/nonfinite/over-bound/missing event clocks and bad kind/outcome/incident metadata fail closed; poisoned/missing view and clock dependency fallbacks emit no private failure. |
| PSO-07 |59.999/60 TTL boundary, negative/nonfinite/missing monotonic age, historical precedence and inclusive seven-day memory-only cutoff reached without mutation. Held-out newest future event with an older still-valid event returns unknown/null, not older evidence. |
| PSO-08 | Event0 retained; greatest actual outcome-neutral event floored to60s; repeated later reads leave event minute unchanged. Rollback held-out minute=null; returning to valid wall yields actual newer minute1020. |
| PSO-09 | Tied unknown/historical/stale/unverified cases respect conservative precedence across reversed private record order/outcomes; historical binding requires all tied samples historical. |
| PSO-10 | Open/resolved/coverage_lost fixed previous-issue metadata independent of chosen sample; expiry/malformed incident filtering and complete state preservation. No counts/chronology/current incident health. |
| PSO-11 | Exact DNS None/False/True classification and invalid falsy-type refusal; literal actual route remains unknown. Existing v1 refusal/design-comparison population passes; unchanged v1 AST confirmed. |
| PSO-12 |15 matched original-snapshot cases compare output, exception class, complete diagnostic state and retention/persist counts after inserted public read. Include store/no-store expiry, binding/profile/member/controller changes, restore, malformed tick/event and negative clocks. Held-out negative event+wall preserves private available result while public rejects it, with shared evaluator reached. Existing review regressions preserve sticky invalidation and restored/foreign/reverted-intent ceilings. |
| PSO-13 | Hostile private field canaries and extra DTO fields cannot cross closed public projection; detached nested copies verified. Event minute/fixed previous-issue presence are the explicitly authorized disclosures, not anonymity. |
| PSO-14 | Host/origin/query/forwarded/fetch-site/duplicate case-insensitive security-header gates reached for GET/HEAD. Protected API401 and POST403 still resolve sessions; real expired admin capability remains rejected by protected API. Existing route/diagnostic consumers pass and mirror equality is preserved. |

Mocked in-process HEAD assertions cover the existing application handler
boundary, not real HTTP wire/body suppression or installed browser behavior.
Bounded source review plus representative adverse tests are not exhaustive
arbitrary-object fuzzing or a general security proof.

### Preservation and disposition

Before/after **28** candidate/test/dependency/held-out hashes unchanged;
**57** sealed producer/prior receipt/evidence files unchanged.
No account/acquisition/full-suite rerun; no source/original-test/oracle/status/
register edits, commit, push, UI, real network/credentials, Docker, workers,
occupancy or live actions. Synthetic admin setup occurred solely inside an
isolated fixture before the public-read boundary. This same-model separate
review is not model diversity or independent human acceptance.

Evidence in `evidence/public-status-observation-validation-20261211/`:
`reviewer-replay.txt`, `reviewer-replay-result.json`,
`test_independent_pso.py`, `reference-and-raw-identities.json`,
`server-line-ending-diagnosis.json`, `custody-observer-stop.json`,
`candidate-hashes-before.json`/`candidate-hashes-after.json`,
`sealed-before.json`/`sealed-after.json`, `preservation-result.json`.
The original `contract-inputs.json` remains the frozen contract-phase record.

Approach validation: inspected prerequisites before execution; one coherent
217-test affected cohort plus three discriminating controls, no broad reruns.
Recorded immediate custody-assumption cause and actual runtime cost above;
no measured efficiency/provider-cost claim. Fourteen scoped validator
obligations now reached; this is not fourteen whole-product acceptances.
No all-ND-08, current public health, installed/live/release or native-method/
G17 qualification. Publication/remote readback remains integrator-owned,
NOT_RUN. No source bug handoff is pending.
