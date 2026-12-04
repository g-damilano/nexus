# LOG-A v1 — authenticated runtime-log caller

2026-12-04. Input `0353059a00f8988bafe689def971bca686988673`.
[Frozen contract](runtime-log-api-contract-v1.md).
**PASS_SCOPED; closure requires exact remote readback and README-only index.**

## Implementation

Trusted optional `runtime_log_source` accepts only the exact qualified class.
GET `/api/runtime-logs` passes through unchanged management protection and returns
the source's fixed64 copied snapshot. No source is supplied by default:503 with
fixed unavailable state/coverage, not healthy-empty. Ordinary source failure also
returns fixed503. Detached and attached windows retain their explicit metadata.
Embedding owner retains source lifecycle; reads, logout and application cleanup
never attach/detach or reconfigure logging. Existing CLI remains unconfigured.

Only mirrored management/server.py changes in production. Qualified LOG-R,
Logger, retry producer, auth middleware, routing, configuration, UI and all other
93 package members stay unchanged. No runtime service, VPN, browser, Docker or
handoff operation. Source snapshots trust canonical in-process class integrity,
not arbitrary plugins or cryptographic producer identity.

## Baseline and first source run

Supported F:Python3.12 interpreter, real Loguru preload, original safe_pytest and
egress_diagnostic_test_cleanup; G:-owned LOCALAPPDATA/TEMP/cache, bytecode off.
Dependency readback: Python3.12.10, aiohttp3.14.5, Loguru0.8.0, pytest9.2.0,
pytest-asyncio1.5.0, cryptography51.0.0, httptools0.9.0.
Baseline at unchanged input: **4 passed/7.24s**, guard[]:
three existing management tests (public/protected shell, login/logout,
origin/CSRF/query) and existing event-read/no-feedback test.

Frozen production SHA256 (canonical LF):
`a57acde5d997a4b3bc4fbc7e25d9b68176c54266f6d5cdc1f0e28cb11627abee`.
New API tests SHA256:
`74cf3582a192e7ea751fc18abc5eb7734c8ce770f6e51932b68c184bc4e625a4`.
Current exact94 inventory delta is versioned and hash-pinned; original UI-I and
LOG-R authorities are unchanged, no wildcard or ignored extras in its oracle.

First combined source run stopped: **35 passed/1 failed/5.62s**, guard[].
All19 new API cases and16 existing server cases passed. Exact inventory closure
failed on one extra file:
`src/nexus/__pycache__/__init__.cpython-312.pyc`.
File created/modified2026-12-03T11:09:24.030870Z,1268 bytes, SHA256
`f3f404ff581f2c43990b7bf89bc34e4815e7704b334aff076c88c2664a04642d`.
It predates this unit and is not treated as permission to delete operator state.
No source hash failure, policy bypass or application failure was observed.
One preexisting aiohttp request-key recommendation warning remains.
Outer Loguru/closed-stream markers0. The event-read suffix was NOT_RUN.

Origin: qualification custody in this retained worktree, not an excuse to weaken
the exact file-set assertion. Selected recovery: commit frozen source/test/
receipt including this failure, then a fresh Git worktree at that immutable
candidate for only closure and the unrun event-read suffix. Original artifact
remains untouched. No repetition of the35 passing cases; no new environment or
dependency installation. This is a custody correction, not source/oracle repair.

## Replay

Private exact commands/results are retained at
`G:/NexusQualification/runtime-log-api-private-v1`; raw synthetic logs are not
published. Reproducible supported command from checkout, with external G: local/
Temp/opencode, TEMP/TMP/cache and PYTHONDONTWRITEBYTECODE=1:

```text
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P scripts/safe_pytest.py <absolute nodes>
  -q -x -o addopts= -o cache_dir=<fresh external G cache>
  -p loguru -p scripts.egress_diagnostic_test_cleanup
```

Original source population, in order: tests/test_runtime_log_api.py,
tests/test_management_server.py,
tests/test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed,
tests/test_management_events_http.py::test_no_query_credentials_no_mutation_CSRF_regression_no_poll_feedback.
Baseline uses original server nodes named in the preceding paragraph.
Fresh worktree replay selects only the last two nodes.

## Authority and remaining scope

AGENTS/handoff/goal/latest LOG-R receipts recovered; current branch is newer than
historical handoff. Pinned orchestration and recovered-original CALR_ROUTE/
RVR_CALR authority carry verified identities from the immediately preceding
increment. Limited structured comparison, frozen obligations and earliest-cause
counterexample review are substitutes, not full native execution/certification.
G00/native/G17 whole-product holds remain.

Approach: bounded borrowed-source route over NO_CHANGE, automatic global attach
or held viewer work. New family prerequisites exercised by original protection
baseline and actual canonical producer. One existing custody artifact was
detected; exact oracle retained and only affected/unrun checks reopen. Actual
cost/tokens/active/wait time UNKNOWN; no efficiency or convergence claim.
One installed caller seam and independent review remain pending, then coherent
publication/readback/README-only index. Full D02/viewer, default source startup,
ordinary handoff/installation, publisher/acquisition, lifecycle, broader
accessibility/security, final regression/end-to-end/human/live remain separate.

## Custody recovery and completed source population

Frozen source candidate `53fcfea39a4953cbf98b43292bbf8376eb63a45a`.
Fresh detached worktree `G:/NexusQualification/runtime-log-api-qualification-v1`
contains the exact committed package/tests without the retained worktree's ignored
artifact. Only closure and original unrun event-read suffix replayed:
**2 passed/8.46s, guard[]**. Exact94 inventory/hash/mirror assertion passed
unchanged. Original bytecode file was not moved/deleted or excluded by the oracle.

One additional negative strengthened cookie-only coverage: use an actual current
session capability in Cookie with no explicit header, observe401/no source read;
the same capability in the established session header returns200. This test
addition changes no original test assertions or production. **1 passed/6.82s,
guard[]**. Current API test-file canonical LF SHA256:
`0be96e0ee2edea8dc03ee012947e2aa4b3e34f6e605913604bfedf08dae0bb88`.
Original35 passing cases were not rerun. Affected unique population is38
(20 new API +16 existing server +1 exact closure +1 event read), with the failed
closure topology retained. Baseline4 overlaps and is not added to38.

## Installed caller seam

One wheel built offline from exact immutable Git53fcfea3 package blobs plus
pyproject/README, with existing read-only G:build backend, no global dependencies.
Install into fresh owned G:target used `--no-index --no-deps --no-compile
--no-cache-dir`. Wheel and target file sets/hashes are exact94; only server differs
from parent0353059a, all other93 members and five console entries unchanged.
Wheel SHA256:
`4d926804d11b02931b318b48f1fe3af603bf8b01d32bd911f567558c40d389f4`.

Replay original real retry→source→protected API case against the installed
target: **1 passed/6.50s**, guard[], outer Loguru/closed-stream markers0.
This repeats a seam from the38, not another unique obligation. Existing canonical
safe_pytest module's supported installed SRC binding was used; guard, import-owner
assertion and tests unchanged. Its literal packaged-source banner still names
src/nexus, but actual import ownership is asserted against installed SRC.
No capsys inter-case fixture issue or new logging activation was introduced.

[Runnable installed recipe](evidence/runtime-log-api-v1/installed-replay.py),
SHA256 `ebfcf106883b2de4b58cab7c0d6a30e188d59d96da26787618b87d35c9bf65fc`:

```text
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P
  docs/web-control-centre/evidence/runtime-log-api-v1/installed-replay.py
  --source <fresh checkout containing candidate53fcfea3>
  --output <new external G directory>
```

Supply the same G:-owned environment described above; backend
`G:/NexusQualification/ux-runtime/venv/Lib/site-packages` is reused read-only.
Do not reuse existing output directories. Recipe materializes exact Git bytes,
validates the sole changed member, builds one wheel, checks exact installed
inventory/entries, then invokes only the original installed caller node through
the canonical guarded launcher. No image or application-server provisioning.

[Allowlisted result atoms](evidence/runtime-log-api-v1/results.json) retain
failures, populations and hashes without raw synthetic logger output. Independent
source review is running against53fcfea3; later test/recipe/evidence additions
must not be misrepresented as independently replayed until reviewed. Production
bytes have not changed since that source candidate.

## Independent source review

At exact53fcfea3, independent reviewer executed **6 selected cases/7.17s**,
guard[], Loguru/closed-stream markers0: unconfigured unavailable, ordinary source
failure, exact class, actual retry-to-API, plus unauthorized and query refusals.
Verified exact94 mirror set, sole changed server, unchanged protection middleware
and qualified LOG-R. Source **PASS_SCOPED**; original review's shipping PENDING
is retained as its historical scope, not silently promoted.

[Independent source review](evidence/loga-independent-source-v1/REVIEW.md);
packet SHA256
`f79aebc6dd78ebc0134d92986254e1c2e25b9cdeb9d89ece54158db40b0ca04f`.
Coordinator verified and retained all10 manifest payloads byte-for-byte.
Final evidence-only disposition below reviews712bdd1e, which changes no
production bytes and adds the genuine-cookie case, installed recipe and results.

## Final independent disposition and publication contract

[Final independent addendum](evidence/loga-independent-disposition-v2/ADDENDUM.md)
recommends **ACCEPT_SCOPED**: independently qualified source plus producer-
qualified installed shipping, independently evidence-reviewed, NOT independently
replayed shipping. It verified exact four-file712bdd1e diff, unchanged production
and original assertions, genuine-cookie negative, fixed test counts and installed
recipe. No new execution in the addendum. Packet SHA256:
`cbc6ab04c252209284080226bb435b2fd3080d923052eb12e8c98bced23af44c`.
Coordinator verified and retained all10 payloads, separate from the earlier
source-PASS packet; historical failure and shipping-pending scope stay intact.

Coordinator accepts only the frozen LOG-A caller contract. Runtime-log source
ownership/startup still belongs to an explicit embedder; normal CLI/default
application has no source and truthfully returns503. No ordinary viewer or full
D02 delivery is inferred. API reads cannot attach/detach logging, choose sources,
control runtime or serve arbitrary raw log files. No backend health/liveness or
universal-secret-recognition claim.

One coherent remote publication includes source/tests/receipt and independent
packets on feature/integration refs, owner source at712bdd1e, then exact commit/
tree/parent/blob readback and README-only main discovery. External readback is the
G16 closure evidence; until it succeeds custody remains pending. This checkpoint
does not close whole-product G17/native authority or integrated final acceptance.
No runtime main merge, release, real provisioning or live VPN operation.
