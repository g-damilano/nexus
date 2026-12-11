# Inactive acquisition — independent frozen validation contract

Date: 2026-12-11. **CONTRACT_ONLY; ALL NEW ORACLES NOT_RUN.**
Immutable baseline: `52b352b3be8073b037cb548e1375b59269978d71`.
Source inspection used committed Git objects only. No in-flight source inspection,
test collection/execution or BUILD progress polling.

## Unit, authority and outcome

Governing frozen design:
[`provider-inactive-acquisition-contract-20261211.md`](provider-inactive-acquisition-contract-20261211.md),
blob `2b8426b9b3a3e8bd61c3f6d94679a473f726273a`.
The queued frontier is a dependency, not permission for active installation.
AGENTS, DEVELOPMENT-UNITS, protected provider requirements and recovered
orchestration authority carry; no native-method certification is claimed.

**Outcome:** real protected setup stages a synthetic account draft, separately
acquires and verifies only the minimal sample, consumes matching server-owned
proof on explicit Continue, then streams/validates one complete curated release
into a fresh disjoint inactive candidate and actually reads it through the generic
reader before readiness. No account save, profile import, active reader switch,
endpoint selection, runtime operation or automatic adoption.

**Ownership:** BUILD owns only its authorized §8 paths. This reviewer writes ONLY
this receipt and `evidence/provider-inactive-acquisition-validation-20261211/`.
Earlier receipts/evidence remain sealed/read-only. No source/fixture fixes,
commits/push/status/register edits, real credentials/state/network, Docker,
workers/occupancy, UI/browser, deployment or live activity. Separate reviewer
session, same model as producer/parent; not model diversity or human acceptance.

**Exit now:** freeze implementation-independent semantic oracles and report
source-bound pitfalls. Await explicit integrator handoff of an exact committed
candidate before source review/replay. Runnable gaps are NOT_IMPLEMENTED, not
blanket authority HOLDs. Production origin/distribution/activation decisions,
PIA rights and live verification remain separate and cannot be inferred here.

## Carried closure and observed baseline

Immutable diff from accepted `57582cfa` to this baseline is empty for
`src/nexus`, root mirror, tests and safe harness. Carry the prior independent
**92/92 /11.38s /exit0 /guard[]** correction/consumed-backend evidence and
unchanged PAB/account/reader closure within their original exact identities and
limits. Do not re-review or count them as fresh acquisition evidence.
Provider setup blob remains `ad5a41c7...`; reader `5cb06fa7...`;
accounts `c7b4f1d6...`; configuration `5eec75d4...`;
curator `6dff1dc6...`. Source custody manifest is linked below.

Committed baseline observations relevant to the new caller:

- `snapshot()` enumerates `self.library.catalogue()`; `_descriptor()` reads its
  manifest; `_context()` picks `manifest["profiles"][0]` and calls its profile
  reader. This is an **already-present-full-library** path, not acquisition.
  Stage/status/sample must not accidentally invoke it to manufacture partial
  metadata or fetch the full collection before sample proof.
- Existing `SampleContext` contains provider/version/original revision/attempt,
  redacted credentials/profile/cancellation/authorization. It need not assume an
  installed manifest to carry verified **sample envelope** bytes.
- Existing proof expiry300s/draft expiry600s and final phase/global-cleanup/
  provider-hold/same-owner inflight checks are necessary precedents. Acquisition
  introduces awaits after consumption; zeroing the public proof field must not
  discard or refresh original private deadlines.
- Current curator `public_profile` gates OpenVPN-profile bytes with conservative
  directives/arguments and whole PEM certificate/CRL parsing. The exporter checks
  every profile and produces curated index/README/manifest/profile ZIP members;
  its generic multi-provider export is not acquisition's singleton policy.
- The raw manifest digest and curated release archive digest differ from
  canonical parsed-JSON identity and upstream `source.archive_sha256`.
  Distinct fixture values are required to detect accidental substitution.

No current acquisition implementation was inspected or presumed delivered.

## Critical independent oracles

All observations use owned generated collections/transports, fresh synthetic
secrets and isolated temporary roots through the existing safe harness.
Semantic outcomes below are frozen; future class/phase names may differ only
without changing meaning. Every row is non-compensatory.

| ID | Required observation and negative controls |
| --- | --- |
| IAC-01 Default and mode separation | Without trusted acquisition/envelope/transport injection, existing default creates no acquisition task, request, directory, marker, stream or catalogue refresh. Legacy simulation and durable binding stay distinct. Acquisition requires synthetic verifier and cannot combine with durable=True/finish callback. Protected HTTP cannot enable mode or inject envelope/path/intent/eligibility/proof/digest/transport. Document/assets remain503 in acquisition mode, not misleading UI. |
| IAC-02 Genuine sample-first consumer | Drive existing protected credential/sample/Continue operations, not a detached ZIP helper. Stage records encrypted draft, full release+sample envelope and original revision without preparing workspace. Sample action calls sample transport only after exact consent; observe calls/bytes and forbid full release/index/manifest/profile-tree access. Existing full-reader sample lookup must be a negative control, not a prerequisite. Transport receives opaque attempt/cancel only, no staged credentials/session/proof. Only validated exact sample bytes reach the redacted verifier context. |
| IAC-03 Typed proof and identity | No full fetch for rejected/network/tunnel/unsupported/uncertain result, unconfirmed cleanup, boolean/dictionary/truthy result, wrong attempt, forged proof, foreign owner/provider, expired/cancelled/replayed draft or changed release. Matching exact typed success+cleanup creates private server proof bound to entire release+sample, acquired bytes/hash, owner/session, original config revision, draft incarnation/revision/attempt, cancel event and deadlines. Fixture canonical-JSON/raw-manifest/curated archive/upstream archive/sample digests differ. A byte-only raw-manifest identity change invalidates proof even if normalized JSON would match. |
| IAC-04 Consume once, reserve same attempt, short lock | Explicit Continue checks/consumes proof under actual shared control lock and reserves the exact owner/provider acquisition attempt before release. A duplicate request/current or stale consumed revision cannot fetch full twice. Presence of any inflight entry is insufficient: replacement/removal/wrong attempt must stop readiness. During a stalled sample/full transport, unrelated canonical control lock acquisition remains possible; no lock spans awaited transport or blocks unrelated Stop admission. Final readiness check/publication reuses the short shared lock. No private proof ticket accepted from caller. |
| IAC-05 Original deadlines around every await | Sample uses remaining original600s draft lifetime; full uses min(original300s proof, original600s draft) remainder. Preserve absolute cutoffs through consumption, waits, chunks, iterator cleanup and final readiness. At/after expiry reject; do not reset to now+300/600, refresh staged revision or create a new operational timeout. Test expiry during sample stream/verifier, lock wait, full stream, validation/readback and final readiness; late bytes/results cannot create proof/readiness. A stalled stream must be stopped/closed at remaining lifetime, not merely checked if it eventually returns. |
| IAC-06 Dynamic authority and original CAS | Before/after every await and immediately before readiness, recheck current session/CSRF/transport/task, owner/provider/draft revision, exact release/sample, original config revision, cancellation, cleanup/provider holds, phase and same reserved attempt. Change each authority while waiting and during final validation; no successful ready publication. No silent resnapshot-CAS adoption. Carry existing final-guard predicate, including the previously missed global cleanup/phase/provider/inflight obligations, across the new asynchronous transition. Read-only revision comparison is not an AccountStore mutation. |
| IAC-07 Canonical configured eligibility | synthetic_initial is explicit fixture-only choice, not a configured/provider-installation claim. configured_update requires requested provider in valid actual canonical AccountStore binding metadata before **any** transport and at every freshness check. Missing/foreign/legacy-unmanaged/unavailable metadata, mid-attempt removal/key failure/config change refuse; HTTP/catalogue/name/wildcard account cannot supply eligibility. Configured A/requested B never fetches/writes B or bulk-updates peers. Distinct synthetic bindings and observed transport calls prove attribution. No true provider-keyed credential lookup invented. |
| IAC-08 Streaming types/length/hash/cancellation | Exact envelope types/fields and grammars, bool≠int, nested immutable/detached sample identity, matching provider/version/raw digest, declared1–32MiB archive and1–128KiB sample. Nonempty bytes chunks≤65536; actual cumulative bytes equal declared size and hash. Reject empty iterator/chunk, nonbytes, oversize chunk, truncation/overflow/hash mismatch and changed trusted envelope; close/cancel stream on limit/failure/deadline/revocation. No credential forwarding or transport metadata trust. Sample safety runs before verifier, archive hash/length before ZIP interpretation. |
| IAC-09 Complete singleton archive/read identities | Admit exact requested singleton index with catalogue version distinct from provider version, exact raw manifest/version/count and all declared profile hashes; sample row/path/region/filename/hash/bytes must belong to that exact release. Multi-provider, wrong provider/catalogue/raw digest/count, missing/extra file/foreign metadata, index disagreement, malformed/duplicate-key/nonfinite JSON all refuse without filtering/rewriting. No subset/chunks: full acquisition supports1–10000 profiles, distinct from durable binding's128-endpoint limit. |
| IAC-10 ZIP path/type/header safety | Validate orig_filename before normalization: NUL/backslash/absolute/drive/UNC/empty/dot/parent/reserved/malformed Unicode and casefold aliases/duplicates refuse. Member set exactly index, README, provider manifest and declared profiles: no directory/marker/extra metadata. Reject encryption, symlink/special/nonordinary types, contradictory directory/local/central header metadata and unsupported compression; allow only stored/deflated and exporter unspecified regular type. No extractall or overwrite. Header/hash-valid input cannot bypass safety. Fixtures must preserve the actual original spelling, avoiding the prior Windows ZIP normalization trap. |
| IAC-11 Actual resource bounds | Enforce declared compressed≤32MiB, profiles≤10000/members≤10003, each profile/sample≤128KiB, manifest≤4MiB, index/README≤64KiB, profile expansion≤64MiB and total expansion≤72MiB on actual bounded reads, not metadata alone. Positive/negative boundaries and deceptive sizes/counts/compressed payloads fail before excess publication. Unsupported/compression expansion must not create an unbounded read or allocation. No relaxed limits or parser oracle to pass fixtures. |
| IAC-12 Shared public safety, unchanged authority | Packaged public_data exposes the same callable that curator/import-name/export and acquisition use; no runtime import from scripts or copied divergent validator. Preserve exact existing allowlist/arguments/private-key/executable rejection, whole PEM cert/CRL parsing/fixed errors. Hash-valid executable/private/opaque inline material is rejected in the sample and a non-sample full profile. Reader hash validation alone is insufficient. Reader/curator affected55 cases must replay when the gate is extracted. ProfileInventory remains unchanged; public safety never means compatibility or live login. |
| IAC-13 Disjoint create-only ownership | Candidate parent is explicit existing private trusted path; backend-generated32-hex ID yields exactly absent parent/ID. Obtain protected roots from backend objects: package data/current reader/canonical state/imported profiles/additional read sources. Parent AND destination cannot equal/contain/be inside them, including lexical/canonical aliases. Existing/unmarked/linked/junction/special/multilink or linked-ancestor inputs refuse without adoption/mutation. Create private ordinary directories/files, no overwrite/resume/automatic cleanup. New candidate markers must not touch existing install/recreation/startup markers. POSIX modes do not qualify Windows ACLs. |
| IAC-14 Actual reader consumption and readiness | Incomplete ownership precedes spool/extraction; archive is fully hash-bound before interpretation. Real fresh ProviderLibrary(candidate/library) singleton descriptor and **every** profile are actually consumed by setup completion, with shared safety and sample/full agreement. Readback/corruption failure cannot return writer-callback success. Readiness is create-last only after final identity/authority/deadline checks. Test sabotage reader/profile/public-safety readback, not only writer exceptions. Candidate reader is never assigned to setup.library/active selector/runtime. |
| IAC-15 Incomplete/uncertain/cancel/reconciliation | Pre-ready error/cancel retains unusable marked incomplete candidate with fixed failure reason if writable; no readiness success, deletion, overwrite, retry or failed-path reuse. Initial ownership failure is unconfirmed/unowned, not adoptable. Fault immediately before/after readiness publish/return and late cancellation: postpublication may be unconfirmed, never falsely “nothing happened” or rollback. Reconcile ownership/readiness identities, absence of failure marker **and actual reader/profile/public-safety data** independently of cached draft/result. Forged/mismatched/partial/unknown/oversize markers fail; marker alone earns no authority. Stream-close/cleanup uncertainty cannot become confirmed success. |
| IAC-16 Preservation, disclosure and scope | Compare synthetic account/key/config/service/membership/imported profile/current-library/reader state bytes before/after ready, failure and cancellation; zero AccountStore.save/import/runtime activation, including actual setup consumption. Clear draft credentials at consumption/cancel/logout/expiry/failure; no retained decrypted retry context. Transport/markers/snapshots/errors have no username/password/ciphertext/key/path/session/proof/raw exceptions. HTTP returns only candidate status/ID/allowlisted identities; trusted path only on Python result. Backend states report applied/runtime/import/accounts false and synthetic verification, never installed/live/full setup success. No auto-discovery/adoption after reconstruction/restart. |

All16 rows are **NOT_RUN**. A matching typed envelope is expected-content
identity, not authenticated origin, redistribution permission or release
availability. Synthetic proof never populates live qualification.

## Contract review: hidden assumptions, interpretations and limits

No unsafe or contradictory **blocking** condition was found for the frozen
synthetic inactive scope, provided the following source-bound interpretations
are preserved. This is not implementation approval; a candidate that violates
them fails the contract rather than earning a weakened oracle.

1. **No full library presumption:** current snapshot/descriptor/context helpers
   must not force full catalogue/manifest/profile reads for acquisition stage or
   sample. Build from injected immutable envelope and separately fetched sample,
   not a fabricated incomplete full manifest or proof inferred from existing
   imported profiles. Only later real candidate readback may use the full reader.
2. **Purpose-specific public checks:** §3.7's “safety for every file” must cover
   every profile with shared public_profile, and index/manifest/README with their
   specified schema/size/text/member rules. Literal OpenVPN parsing of JSON or
   README would contradict their required format; skipping non-sample profile
   safety would contradict §5. This interpretation follows the stated types,
   not producer implementation convenience.
3. **Proof consumption must retain authority:** a consumed public phase with
   `verified_until=0` cannot erase the original private cutoff. A reservation is
   an exact attempt identity, not an inflight boolean or generic slot.
   Final-ready checks must remain meaningful after awaited archive/reader work;
   acquisition cannot just reuse the old synchronous complete() authority check.
4. **Cancellation/timeout is not cleanup proof:** closing or cancelling a stream
   cannot by itself establish confirmed verifier cleanup. A hung/raising close
   or late result must retain uncertainty/no readiness without silently extending
   original deadlines. No claim of OS-enforced transport isolation or bounded
   malicious adapter execution follows from an injected Python protocol.
5. **Admission roots are backend authority:** an acquisition object's supplied
   protected-root list cannot omit canonical state/profile/reader/package roots.
   A caller-provided path/marker or absent-path check alone does not establish
   disjoint private ownership. No existing installation ownership parser may
   start recognizing these new markers by inference.
6. **Resource policy is distinct:** this candidate's10000-profile archive ceiling
   does not widen durable credential binding's128-endpoint transaction limit.
   Actual byte checks and complete set validation apply even to trusted-hash
   generated fixture ZIPs; ZIP central metadata is not allocation authority.
7. **Ready/uncertain is not installation:** proof permits an inactive trial;
   readiness means complete validated data, not selection/credential ownership/
   update adoption. A readiness file written before a return failure may exist:
   retain/reconcile actual data and report uncertainty rather than delete it,
   return definitive no-write, or count a marker as installer authority.
8. **No hidden policy additions:** retry/resume/failure-path reuse, retention/
   deletion, active selection/cache, production transport/catalogue/signature/
   release availability and initial production eligibility remain outside scope.
   Missing these later capabilities is concrete future work, not an excuse to
   omit runnable fixture transport/proof/readback now.

If implementation exposes a real contradiction requiring policy expansion,
stop affected scope and return the exact conflict; do not alter producer source,
invent authority or relax a frozen critical condition.

## Exact-candidate resume and evidence plan

After explicit integrator resume: read the exact committed §8 diff/tests and
side effects, recover original sealed hashes, verify mirrors/import/dependencies,
then run only the affected coherent acquisition/curator/setup/HTTP/durable
closure through the existing supported safe harness. Gate extraction reopens
its actual safety/curator dependency, not all account/ownership/runtime internals.
Use real protected Requests dispatch, generated sample/release streaming fixtures,
real Candidate reader and canaries; no network adapter or real credentials.
Independent controls, if needed, live in this evidence directory only.

Before conjunctions capture exact attempt/phase, call order/sample/full counts,
original deadlines versus clock, lock availability, identity hashes, observed
bytes/markers/readback and failed/not-reached facts. Record exact source/test/
dependency hashes, native exit, collection/populations, guard and elapsed time.
Retain first failures; no automatic retry, test-oracle weakening, generic success
callback substitution or “marker exists” delivery claim. Keep private paths and
secret state out of ordinary projections and public evidence.

Existing PermissionError best-effort cleanup limit remains; no cleanup workaround,
permission change or removal of retained directories. Shared safety extraction
requires unchanged curator behavior, not a new acquisition-only evaluator.
The previous92 completion/PAB results are carried to avoid redundant re-review;
changed callers/await semantics still require fresh seam tests.

Approach: independently freeze committed-baseline sample/proof/workspace
oracles rather than inspect moving implementation or re-run closed populations.
Credible alternative is waiting for landing then recovering both contract and
candidate; selected action reduces oracle drift without overlapping writes.
New product obligations closed:0. Tests/collection/native candidate review,
browser/installed/live/human acceptance and publication/readback: NOT_RUN.
Active/wait/tokens/provider cost and measured savings UNKNOWN.
Next operation: explicit exact source commit for IAC-01–16 review/replay.

Evidence:
[immutable inputs](evidence/provider-inactive-acquisition-validation-20261211/contract-inputs.json).

## Phase 2 — exact integrated candidate: RED, no all-critical acceptance

Explicit candidate `9f34746036b008ef9d14bde51b9b76ee4c6af585`; initial HEAD
matched and worktree was clean. **215 PASS /1 FAIL /216 collected /25.53s /
native exit1 /guard[]**. The sole failing node is the original known sample-size
fixture mismatch; it was neither edited, deselected, xfailed nor relabelled green.
Five new evidence-local independent controls passed. No source defect was
confirmed by this execution; required unexecuted variants remain PARTIAL.

Decision: **HOLD_RED_FIXTURE_AND_PARTIAL_CRITICAL_COVERAGE**.
This is not all-IAC acceptance, production acquisition/update support or a clean
convergence round. No further tests/controls or recursive repair followed this
round; the owner must choose the next bounded gap/fixture action explicitly.

### Scope, side effects and exact custody

Reviewed committed §8 diff, all491 acquisition-module lines, setup/server
consumer changes, shared99-line public gate, producer receipt and all74 new
acquisition cases before execution. Existing setup/HTTP/durable/library tests
and Requests fixtures are unchanged from the prior reviewed safe populations.
New cases create generated certificate/profile data, singleton fixture ZIPs,
temporary canonical state/keys, a private candidate parent and injected async
sample/full streams; actual in-process HTTP handlers and actual Reader are used.
One bounded fixture expands just over64MiB of generated profile data to test the
real profile expansion guard. No real credentials/state, network adapter,
sockets, browser/UI, VPN, Docker, installed app or operational workers are used.
No test/environment framework or dependencies were installed.

Unchanged dependency diff from the frozen baseline returned exit0 for Reader,
AccountStore, ConfigurationStore, inventory/importer/runtime, safe harness and
all137 existing cases/fixtures. Their internal closures are carried where
unchanged; the affected137 cases were freshly run because shared public-gate
extraction and setup/server caller changes require this joint seam replay.
No broad PAB/ownership/runtime/full-suite repeat.

Working source/tests/scripts matched the exact candidate before/after (exit0).
All35 captured source/dependency/test/evaluator hashes remained unchanged:
[before](evidence/provider-inactive-acquisition-validation-20261211/candidate-hashes-before.json),
[after](evidence/provider-inactive-acquisition-validation-20261211/candidate-hashes-after.json).
All four production mirror pairs match committed blobs and raw bytes:

| Pair | Git blob, both copies | Raw SHA256, both copies |
| --- | --- | --- |
| `providers/acquisition.py` | `f5aa76bb3e119e733f033cbaf0573c0daf821dcc` | `bff55ac886ae0b57e2039da5d23f558842e387e44c3daff69deeb5550a5bb669` |
| `providers/public_data.py` | `86271a2b96fc46af55e807cff4b51cc8e8668116` | `ff1ff5a06f9bbf816975a8d137c27deb6a0d057d9167664902b05184ef93bbb1` |
| `management/provider_setup.py` | `82f77215c2fcde29b140131690e32bc968721d22` | `7c1a19179a17591c39b25266167e199ac52ae3a19c67457c0ab012dc0e02f0f7` |
| `management/server.py` | `024101d7c1b05f430b08a658e1869470c12f9038` | `4170929e2787231d16f7de4a11874c1f62d0afdcca4506a83f3d61868a9afdc8` |

Curator blob `8afcb5e1...`, raw SHA256
`fd62a3a7a3bffdebc3d0ff92042202add7cb1d344edb72be93425ff1bf636cea`.
Original acquisition test blob `62a5a4e7...`, raw SHA256
`0211c805452cb1fa6febb4acd7b81040d8f7c234871a42764ffdf4c60aca82af`.
The producer receipt, its retained results and original test file were sealed
with byte lengths and SHA256 before/after:3/3 byte-identical:
[sealed before](evidence/provider-inactive-acquisition-validation-20261211/sealed-producer-before.json),
[sealed after](evidence/provider-inactive-acquisition-validation-20261211/sealed-producer-after.json).
An after-run candidate diff also confirms earlier PDC failure/fix receipt and
evidence scopes are untouched. No source, original test or sealed evidence edit.

### Shared gate: independent extraction and real regression evidence

Independently compared the AST of packaged `public_profile` with that exact
function at frozen baseline `52b352b3:scripts/curate_provider_library.py`:
**identical**, excluding source locations:
[static identity](evidence/provider-inactive-acquisition-validation-20261211/shared-gate-ast.json).
This is static identity, not a test substitute. Actual joint execution passed
all55 existing curator/reader cases, including private/executable input refusal,
whole certificate/CRL parsing, fixed errors, reserved paths, exporter safety and
original-byte handling. The consumed acquisition positive also asserts
`curator_gate is public_profile`. Runtime acquisition imports packaged
`public_data`, never `scripts`. No AST-only safety acceptance.

### Fresh joint command, environment and exact populations

Supported interpreter freshly observed:
`J:\GitHub\nexus\.venv\Scripts\python.exe`, CPython3.12.10/Windows AMD64;
pytest9.2.0, pytest-asyncio1.5.0, cryptography51.0.0, aiohttp3.14.5.
Existing safe harness reported packaged `src/nexus` imports and checked imported
module paths during collection. Guard self-check native exit0; existing Windows
asyncio-internal socketpair exception only. The audit guard is not an OS sandbox.

```powershell
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py --check-guard
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q -vv --tb=short -o addopts= -p pytest_asyncio.plugin tests/test_provider_library.py tests/test_provider_setup.py tests/test_provider_setup_http_integration.py tests/test_provider_durable_completion.py tests/test_provider_inactive_acquisition.py docs/web-control-centre/evidence/provider-inactive-acquisition-validation-20261211/test_independent_iac.py
```

| Exact fresh population | PASS | FAIL |
| --- | ---: | ---: |
| `tests/test_provider_library.py` | 55 | 0 |
| `tests/test_provider_setup.py` | 32 | 0 |
| `tests/test_provider_setup_http_integration.py` | 6 | 0 |
| `tests/test_provider_durable_completion.py` | 44 | 0 |
| `tests/test_provider_inactive_acquisition.py` | 73 | 1 |
| Evidence-local `test_independent_iac.py` | 5 | 0 |
| **216 collected** | **215** | **1** |

No skips/xfails/deselections. Native exit1/guard[] is preserved; one intentional
duplicate-ZIP-name warning and existing pytest-asyncio loop-scope deprecation.
PowerShell native-stderr formatting is not the root failure; the pytest/native
result is explicitly red. No cleanup-incomplete message appeared in this run;
the existing PermissionError best-effort cleanup limitation remains unqualified.
No retained directories deleted, cleanup retry or permission changes.

[Raw node/result capture](evidence/provider-inactive-acquisition-validation-20261211/exact-candidate-replay-1.txt),
[exact node manifest](evidence/provider-inactive-acquisition-validation-20261211/node-results-exact.json),
[guard](evidence/provider-inactive-acquisition-validation-20261211/guard-preflight.txt).
Generated PowerShell captures/manifests retain UTF-16LE BOM; read with
`encoding="utf-16"`. Authored Python/JSON/receipt are UTF-8. Only file separators
before `::` are normalized in the node derivative; parameters/escapes are intact.

### Known fixture failure, not a newly demonstrated source defect

Failed unchanged node:
`tests/test_provider_inactive_acquisition.py::test_actual_positive_file_size_boundary[sample]`.
At lines530–533 it changes stream/envelope to131072-byte padded profile data.
Its factory verifier at line83 still requires equality with the original shorter
captured `raw_sample`. That callback raises; setup catches it and returns
`cleanup_unconfirmed`, cleanup hold true, credentials cleared, completion false,
candidate absent. The expected positive `sample_verified` assertion at line117
therefore fails. No later positive-size proof outcome is inferred for this node.
This agrees with the producer's retained diagnosis, now independently inspected
and replayed at exact source/test hashes.

The original test and required equality/cleanup/phase oracles were **not fixed**.
No second producer correction, reviewer fixture repair, test deselection, xfail
or timeout/limit relaxation occurred. Producer baseline137PASS, diagnostic56
(31PASS/25FAIL before-login snapshot mismatch), one permitted login-phase fixture
correction and combined211 (210PASS/1FAIL) remain unchanged historical evidence.
This independent216 result is not substituted for or added to overlapping runs
as unique coverage.

### Five independent observations, no erasure of red gate

All use the actual protected setup consumer and existing fixture infrastructure:

1. **Exact128KiB reference, real full membership:** a separate held-out test
   constructs exact131072-byte expected sample bytes, matching profile hash,
   raw manifest/index and complete release envelope/archive. Its own verifier
   asserts full equality against that independent reference, typed matching
   success and sample-only call order. It observes sample_verified, no workspace
   before Continue, exactly sample→full with the same attempt, candidate_ready
   and actual reader/profile equality. Raw manifest digest explicitly differs
   from canonical JSON. This positive is valid **additional evidence**, not a
   repair or pass conversion of the still-failing original fixture.
2. **Original draft deadline after verifier await:** return typed success exactly
   at `draft.created +600`; no server proof/completion/full fetch/workspace.
3. **Original proof cutoff at final publication readback:** set the clock exactly
   to the retained original proof cutoff during the real second `_reader_check`
   (publication pass). Observe zero readiness writes, no readiness file, rejected
   phase and cleared draft secrets after sample→full. Consuming public proof did
   not reset its private deadline.
4. **Configured foreign provider:** canonical binding for another provider does
   not admit the requested provider; zero transport/workspace/config mutation.
5. **Marker is insufficient:** after real ready publication, remove a candidate
   profile; protected GET reports unconfirmed while ready marker still exists.
   Actual current reader identity/config/key/runtime/import/account flags remain
   unchanged, no hidden refetch or activation.

No codebug was confirmed by these five controls. They deliberately cover
substantive consumed/proof/readback behavior, not exhaustive negative permutation
infrastructure. No further control expansion or automatic retry was performed.

### Per-oracle execution and explicit missing observations

**PASS_SCOPED** below means the named sub-observations, never all permutations.
**PARTIAL** rows retain critical missing execution even where source checks exist.

| Oracle | Actual outcome / critical limits |
| --- | --- |
| IAC-01 | **PASS_SCOPED tested defaults/mode/HTTP gate**: default has no acquisition; legacy cases unchanged, HTTP authority fields rejected, acquisition document/assets503. Exhaustive constructor combinations or task/filesystem instrumentation for an untouched ordinary default are not newly claimed. |
| IAC-02 | **PASS_SCOPED**: actual protected stage/sample/Continue call order, no full reader lookup, no workspace before proof, exact verifier bytes and real full-reader completion. Protocol carries no credential/session argument; typed context is redacted. |
| IAC-03 | **PARTIAL**: typed rejection/truthy/dict/wrong-attempt/unclean/close cases never enable full, changed release/attempt during sample/full refuses. Acquisition-specific foreign-owner proof consumption and every stale/replayed/forged private-state variant NOT_RUN; legacy owner tests are not that new caller observation. |
| IAC-04 | **PARTIAL**: sample/full hook can acquire actual control lock; exact attempt replacement refuses, normal consumed retry refuses. Concurrent duplicate Continue while full stream is pending and actual unrelated Stop-admission request NOT_RUN; no live Stop executed. |
| IAC-05 | **PARTIAL with strong cutoff observations**: stalled sample/full, expiry during awaits, success exactly at600 and final readiness exactly at original proof cutoff refuse; original deadlines retained. Precise final-lock queue expiry and stalled/late iterator-close against original remaining budget NOT_RUN. `_stream` uses a separate1s cooperative close wait; no hard-timeout/cleanup-proof guarantee inferred. |
| IAC-06 | **PARTIAL**: config/release/plan/cancel/phase/cleanup/provider-hold/same-attempt changes across sample/full await and final cleanup/readiness check refuse. Acquisition-specific session/CSRF/transport/task revocation during each new awaited edge NOT_RUN; source uses current authorization callback but this is not execution evidence. |
| IAC-07 | **PARTIAL**: requested provider absent/present canonical metadata and independently configured foreign provider controls pass. Unavailable/legacy metadata, key loss and configured-provider removal during an acquisition await NOT_RUN through this new mode. |
| IAC-08 | **PARTIAL, original size case RED**: sample empty/type/chunk/size/hash/safety refusals and iterator closure pass; independent exact128KiB/full-membership positive passes. Original producer exact-size node remains failed. Complete malformed full-stream size/hash/close variants not separately executed merely because both paths use `_stream`. |
| IAC-09 | **PARTIAL**: actual singleton descriptor/full profiles/sample membership, raw mismatch/missing/extra/foreign entry/duplicate JSON rejection pass. A fully schema-valid two-provider archive and distinct catalogue-vs-provider/upstream-vs-curated archive substitution permutations NOT_RUN; main fixtures reuse equal version strings. |
| IAC-10 | **PARTIAL**: actual backslash/traversal/absolute/drive/reserved/alias/duplicate/symlink/special/directory/extra cases pass. Encrypted entries, unsupported compression, raw NUL/UNC/malformed Unicode and local/central header inconsistency variants NOT_RUN. Header/type source checks alone do not close them. |
| IAC-11 | **PARTIAL**: actual sample128KiB (held-out), README64KiB positive/overflow and expanded profile total>64MiB refusal pass; envelope oversize/bool limits pass. Actual compressed32MiB, manifest4MiB, total72MiB, member10003/profile10000 boundary populations NOT_RUN. No blanket archive-bomb/limit qualification. |
| IAC-12 | **PASS_SCOPED shared authority extraction**: identical pinned function AST, same callable reexport, actual55 safety/curator cases and unsafe non-sample hash-valid profile rejection. Inventory/parser/live authority unchanged. |
| IAC-13 | **PARTIAL**: canonical-state parent overlap and existing/unmarked destination refusal observed, mandatory backend roots bound in source. Workspace-specific linked/junction/alias/ancestor/multilink and every protected-root containment direction NOT_RUN; prior Reader link tests do not substitute for new workspace admission. |
| IAC-14 | **PASS_SCOPED consumed readback**: actual setup consumer descriptor/profiles, writer/readback sabotage refusal, late cleanup zero ready and marker-without-profile unconfirmed. Current reader not replaced. Not a10000-profile consumer/performance guarantee. |
| IAC-15 | **PARTIAL**: before-ready failure/cancel, write/readback failure, after-publish return failure reports unconfirmed while valid candidate may remain ready; real reconciliation rejects missing profile despite marker. Marker schema/type/size/partial-write faults, failure-marker-write failure and post-ready cancellation at every boundary NOT_RUN. No resume/adoption tested or permitted. |
| IAC-16 | **PARTIAL**: all synthetic state files equal after login plus separate pre-login config/key preservation, source bytes/current reader preserved, no account save/runtime action, cleared drafts and safe projections observed. Nonempty pre-existing imported-profile/service state preservation and exhaustive secret/transport/marker/error canaries NOT_RUN; no installed startup/adoption claim. |

The table is intentionally not an all-green contract matrix. Existing PAB and
PDC partial DOM/key/service-control/namespace/downgrade residuals persist; none
is solved by acquisition markers. All seven production decisions remain unknown/
out of this inactive synthetic scope.

### Exit and next bounded decision

No all-critical acceptance while the required original test remains red and
critical variants are unexecuted. Independently demonstrated working subflows
are retained, not relabelled a finished installer/update journey. No confirmed
production source defect is returned from this round; known fixture mismatch
and execution gaps are distinguished from defects.

Integrator/process owner may authorize a narrowly versioned **test-only** repair
of that original expected-bytes reference followed by its smallest exact-hash
affected replay, without erasing this red result or repeating the whole216 suite
solely for it. Missing critical observations require separate prioritized scoped
controls before any all-IAC claim; no new framework/environment or recursive
permutation expansion was undertaken here.

Actual cost: one static AST check, fresh guard and one216-case joint replay,
25.53s pytest time. Zero reviewer fixture/oracle/source corrections or test retries.
Active/wait/tokens/provider cost and measured savings UNKNOWN. Earlier sealed
evidence unchanged. No commits/push/status/register, real credentials/network,
UI/browser/Docker/workers/occupancy or live activity. G06/G08 acceptance remains
red/partial; G10 retains failures and exact versions; native, installed/UI/human,
full product and publication/readback gates remain unqualified/integrator-owned.

Machine result:
[results.json](evidence/provider-inactive-acquisition-validation-20261211/results.json).
