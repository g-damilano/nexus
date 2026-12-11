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
