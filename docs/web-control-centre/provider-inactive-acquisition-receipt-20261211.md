# Inactive acquisition — bounded BUILD receipt

## Frozen execution contract before production edits

Authority/input HEAD `52b352b3be8073b037cb548e1375b59269978d71`, initially
clean. Implement exactly the frozen
`provider-inactive-acquisition-contract-20261211.md` §§1–8; its singleton
envelopes, limits, ownership/readiness schemas and seven production UNKNOWNs
remain authoritative. Prior correction independent92 evidence is carried,
not replayed as new acquisition acceptance.

Outcome: protected existing ProviderSetup sample action fetches a separate
minimal sample, creates owner/release-bound synthetic proof with confirmed
cleanup; explicit Continue consumes proof, streams full singleton release into
a new marked-disjoint inactive workspace, consumes actual Reader descriptor/
profiles and publishes readiness only after all guards/readback. Default None
does nothing. Legacy simulation/durable endpoint binding remain separate.

Boundary exactly contract§8: new public_data/acquisition modules and mirrors,
setup/server mirrors, curator shared-gate import, new acquisition tests, this
receipt and its evidence only. Reader/accounts/config/runtime/UI/catalogue/
fixtures remain read-only. No network adapter, credentials in transport, active
reader replacement, import/accounts/profile writes, deployment/operations,
commits/push/worktrees. Backend-only serving gate retained.

NO_CHANGE leaves acquisition absent; multi-provider filtering invents identity/
download policy. Select explicit synthetic single-provider release + existing
schema, one shared packaged public-data gate, real consumed proof/Reader route.
No helper-only delivery or verification boolean. Preserve final authority guards
including exact inflight attempt after awaits and short control locks; never hold
control lock during transport. Distinguish incomplete vs published-but-uncertain
candidate, never cleanup/rollback or silently retry.

Preflight reviewed existing safe harness and generated library/setup/HTTP/durable
fixture side effects: temporary keys/profiles/ZIPs, injected synthetic verifier,
actual in-process requests and canonical account controls; no real state/network.
Source identities captured before baseline. Fresh command:

```
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_provider_library.py tests/test_provider_setup.py tests/test_provider_setup_http_integration.py tests/test_provider_durable_completion.py
```

**137 passed /10.32s /native exit0 /guard[]**, packaged imports; existing
pytest-asyncio unset-loop-scope deprecation. No failures/skips/xfails.
Baseline population55+32+6+44; no broad unrelated suite.

## Implementation / validation

Independent validator owns separate review, not producer acceptance.
Read its frozen IAC-01–16 contract; no validator files modified.

First acquisition-only replay (same canonical command/flags, new test file only):
**31 passed /25 failed /7.99s /native exit1 /guard[]**,56 cases.
All25 failed at the full-state preservation assertion: the before snapshot
preceded normal one-use bootstrap-token login, which legitimately removed
bootstrap handoff files. Ready/rejected/uncertain/guard observations before
those assertions reached their named values; preservation assertion did NOT pass.
No production defect is inferred from that auth-phase fixture mismatch.
Existing duplicate-ZIP-name warning and pytest-asyncio deprecation retained.
Intermediate candidate raw hashes were not captured for that diagnostic run;
final replay below will bind the recoverable source/test bytes.

One bounded fixture correction only: login first, then snapshot **all state
files before staging/acquisition**, with no exclusions; separately retain original
configuration/key bytes across login and the operation. Same full-state equality,
source-library equality and zero activation/account-write oracles remain.
This is phase attribution, not masking files or weakening persistence checks.

Shared packaged `public_profile` AST was compared to exact pinned curator
function and is identical. Curator imports/reexports that same callable.
All four production mirror pairs are byte-equal before final replay.
New source includes typed envelopes/streaming/candidate ownership/readiness,
mandatory backend root binding, private exact-attempt/original-deadline proof,
short shared locks and actual setup/Reader consumption; no existing Reader or
account/config/inventory/UI/catalogue/fixture module edits.

## Combined exact-candidate replay — STOP / retained failure

```
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q --tb=short -o addopts= -p pytest_asyncio.plugin tests/test_provider_library.py tests/test_provider_setup.py tests/test_provider_setup_http_integration.py tests/test_provider_durable_completion.py tests/test_provider_inactive_acquisition.py
```

**210 PASS /1 FAIL /24.70s /native exit1 /guard[]**,211 cases.
All137 existing curator/library/setup/HTTP/durable cases passed; new
acquisition73 PASS/1 FAIL. No skips/xfails. Existing deprecation and intentional
duplicate-ZIP-name warning retained. Eighteen source/test/dependency raw hashes
matched immediately before/after; no source changes after this run.

Failed node:
`tests/test_provider_inactive_acquisition.py::test_actual_positive_file_size_boundary[sample]`.
Required phase `sample_verified` for a safe exact131072-byte sample; observed
`cleanup_unconfirmed`, with no full fetch/readiness. Source diagnosis: this
new boundary case changes transport/envelope to padded131072-byte bytes, but
`fixture()`'s verifier still closes over the original shorter `raw_sample` and
asserts context.profile equals it. That test callback raises; production's
verifier failure correctly refuses proof and marks uncertain cleanup.
The positive-size verification/proof oracle has **not passed**. No outcome is
inferred from the size guard or other passing samples.

This is the **second fixture-side stop** after the one permitted correction.
No second correction/retry is performed; no production limit, verifier oracle or
cleanup policy is relaxed. Integrator/process decision required:
authorize a test-only correction that gives this boundary case its exact new
expected bytes in the verifier (retaining equality/attempt/call-order/cleanup
oracles), then replay only that affected boundary case at unchanged production
hashes; or retain it as an explicit integrated-round HOLD. Do not claim full
validation while it remains red. A full211 repeat is not justified solely by
that fixture-reference repair.

## Implemented consumed source and evidence ceiling

- New paired `providers/public_data.py`: exact extracted curator gate, shared
  callable import/reexport; no runtime import from scripts. AST identity against
  pinned curator verified, all55 existing curator/reader cases pass.
- New paired `providers/acquisition.py`: frozen typed sample/release/plan,
  injected streaming protocol, actual byte/hash/ZIP/member/expansion limits,
  singleton schema admission, shared safety, marked create-only disjoint
  workspace, fresh real Reader readback and strict separate readiness/failure
  formats. No transport credential/session/proof input, downloader or active
  reader selection. Failure never cleans/adopts/retries; a possibly published
  ready file is reconciled, not rolled back or described as no-write.
- Paired `management/provider_setup.py`: acquisition mode is distinct from
  simulation/durable binding. No present full catalogue/manifest/sample lookup
  needed. Existing protected sample action acquires minimal bytes then exact
  typed verifier proof. Private proof retains original draft/proof cutoffs,
  owner/release/sample/config revision, row/revision and authority; Continue
  consumes it once and reserves an exact attempt. Guards recheck every awaited
  stream/verifier/lock edge and pre-ready state, including cleanup/provider hold/
  phase/current attempt and original revision. No account writes. The setup
  itself consumes fresh candidate Reader descriptor and every profile.
- Paired `management/server.py`: mandatory package/current-reader/canonical-state/
  imported-profile roots are added from backend objects, never omitted by the
  caller's roots. Existing strict protected operations remain the consumer; no
  new authority fields from HTTP. Existing shared lock is held only for short
  proof consumption and final publication, never across transport awaits.
  Backend-only503 document/assets gate covers acquisition.
- New `tests/test_provider_inactive_acquisition.py`: generated owned curated
  release, separate sample/full chunk transport, actual protected Requests,
  canonical metadata and real Reader. Explicit positive complete journey passed
  through ready/reconciliation/cancel; sample and full negative/uncertain states
  preserve protected data. Actual profile expansion exceeds64MiB in a bounded
  fixture and is refused before excess profile write. No real data or network.

Snapshots distinguish offered-not-installed collection, sample acquisition,
simulated proof, candidate acquisition/ready/rejection/uncertainty and actual
candidate reconciliation. They expose only ID/allowlisted identities/status;
applied/runtime/import/accounts flags stay false. Current reader is never
replaced. Original state/profile/source-library byte comparisons pass after
proper login-phase attribution; pre-login config/key remain exact.
Configured-update fixture seeding is test setup only; acquisition performs zero
AccountStore.save calls or profile import.

Exact source/test/environment/command manifest and retained failure observations:
[results.json](evidence/provider-inactive-acquisition-20261211/results.json).
Four production pairs are raw-byte equal. Reader/accounts/config/runtime/UI/
catalogue/fixtures/harness remained outside writes. No changes to validator
files, sealed earlier evidence, register/index/status, dependencies or deployment.

## Exit and remaining decision

**BLOCKED_FIXTURE_GATE, LOCAL_ONLY**; consumed inactive functional source is
implemented and observed, but no clean/all-critical acceptance is claimed.
Independent validator remains separately gated until integrator hands off exact
candidate. This producer is not independent acceptance.

All seven production UNKNOWNs remain outside this synthetic inactive source.
No installed/update/rollback/onboarding, rendered UI, real credential/login,
network/download adapter, runtime/route/worker/occupancy operation or release.
No commits/push/worktrees. Default mode still has no acquisition task/files/
transport.10000 inactive collection bound does not widen128 durable accounts.
Injected Python transport/verifier remain trusted, cooperative interfaces:
closing/cancelling a stream is not verifier cleanup proof or an OS hard-timeout
guarantee. Privileged filesystem/process/crash atomicity is not claimed.

Approach: one fresh baseline137, diagnostic56 with25 phase-attribution failures,
one bounded fixture correction, exact combined211 with one new fixture-reference
failure. Existing productive/critical oracles retained, no second automatic retry
or framework expansion. Gate extraction/full consumer reuse, not parallel store
or helper-only publication. Actual active/wait/token/provider cost UNKNOWN;
test elapsed seconds are not efficiency or convergence evidence. G06/G08/G10
retain partial facts/failures, not acceptance; G00/native, G07/G14 UI, G13/G15
full delivery, G16 publication and integrated G17 remain separately held.
