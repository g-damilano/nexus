# S1 advanced pool settings — independent validation

**PASS_SCOPED / LOCAL_ONLY**, 2026-12-11. Exact candidate:
`847f5232b02b5cd12e42c040d8e09962b394e89d`.
No production defect demonstrated. This is independent delegated source/test
validation, not producer self-review, UI or installed/full-product acceptance.
Publication/readback/index remain the coordinator's responsibility; no commit,
push, status/register edit or source repair performed.

## Contract and custody

Recovered AGENTS, handoff, DEVELOPMENT-UNITS, execution-approach instructions,
method-authority recovery and the producer's
[frozen contract](advanced-pool-settings-receipt-20261211.md).
Candidate is later than the historical handoff checkpoint; no historical source
was restored. HEAD remained exact before/after all execution. Clean-at-dispatch
is supplied by the integrator, not a new working-tree cleanliness assertion.

Reviewed configuration/server pairs, runtime parser/defaults, dedicated43,
unchanged configuration51+review5, mock HTTP helper and offline launcher before
execution. [Manifest](evidence/advanced-pool-settings-validation-20261211/manifest.json)
records raw working bytes, committed bytes, Git blobs and LF-normalized candidate
equality for all source/mirror/test/harness inputs. Configuration, server,
runtime_config and config mirror pairs are byte-equal. Raw source hashes match
the producer manifest. [Final audit](evidence/advanced-pool-settings-validation-20261211/final-audit.json)
confirms unchanged inputs after the affected replay, exact node outcomes and
artifact hashes. Parser/default files and both configuration cohorts have the
same Git blobs as frozen base `c8b3a5494d83ea55d5ad001337d8d44eee5be29e`.
No remote readback was attempted in this validator's bounded authority.

Pinned orchestration source was read from existing approved local custody and
SHA256 verified:
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
No private bytes copied here; fresh authenticated Kairos retrieval was NOT_RUN.
Native methodology authority remains separately limited exactly as described in
method-authority-recovery.md. Actual substitute: structured contract/source
comparison and discriminating synthetic counterexamples, not native execution
or certification. G00/native and integrated G17 remain HOLD.

## Execution and failure accounting

All pytest executions used supported
`J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py
-o addopts= -vv`, with the paths below. Captures use Python subprocess byte pipes
and the actual child return code, avoiding PowerShell stderr exit attribution.
Only repository/interpreter roots are replaced in public logs; warning
whitespace/line endings remain as captured. No warning suppression, plugin,
production default, harness or committed test oracle changed.

| Run | Exact population | Native exit | Outcome | Guard |
|---|---|---:|---|---|
| cohort | tests/test_management_advanced_pool_settings.py43 + tests/test_management_configuration.py51 + tests/test_management_configuration_review.py5 | 0 | 99 passed, 1.70s pytest | packaged imports, blocked `[]` |
| independent initial | evidence test_independent_pool.py9 | 1 | 4 failed / 5 passed, 1.20s | packaged imports, blocked `[]` |
| affected fixture replay | evidence test_numeric_valid_fixture.py4 | 0 | 4 passed, 1.08s | packaged imports, blocked `[]` |

Commands, native exits and wall times: [capture manifest](evidence/advanced-pool-settings-validation-20261211/manifest.json)
and [affected result](evidence/advanced-pool-settings-validation-20261211/numeric-valid-result.json).
Verbose per-node stdout and separate raw-warning stderr are adjacent. No
deselection, skip or xfail in these populations. Dedicated43 and unchanged56
were freshly replayed together, not adopted from earlier producer results.
No account cohort executed; concurrent PAB validator owns that qualification.

**Retained reviewer fixture failure:** all four numeric cases failed on their
first snapshot, before a pool edit, because the fixture added a `future` field
inside a service record. Existing RuntimeConfig ServiceConfig.from_config
explicitly rejects unknown service fields (runtime_config.py197–207). Earliest
cause is the reviewer fixture, not S1. Original file and all failures remain
unchanged. Separate valid-fixture4 removes only that unsupported input and
strengthens the successful-write oracle to exact whole-document equality.
No production/test-oracle repair and no rerun of the already passing99 or5.
This does not claim successful preservation of invalid service records.

Initial held-out and affected runs also retained the launcher's best-effort
temporary-cleanup PermissionError notice. It occurs after pytest; native exits
are respectively1 and0. No broad temporary-directory deletion was attempted.
The existing pytest-asyncio unset-scope deprecation remains in all stderr logs.

Producer evidence is carried with a caveat, not promoted: its baseline records
56 passes but shell exit1 and unknown native child exit after a stderr warning.
Its later exit0 populations remain distinct. Producer manifest log hashes match
the current raw baseline/after-initial/after-final files; CRLF→LF changes those
hashes. Raw warning whitespace and source artifacts were not rewritten. This
validator's fresh99 supplies confirmed native-exit evidence independently.

## Critical conclusions

| Obligation | Observation / oracle |
|---|---|
| Protected allowlisted GET/PUT | Registered canonical handlers under existing middleware; exact field allowlist, authenticated session, Host/Origin and CSRF negative cases in43. Additional held-out GET/PUT duplicate mixed-case session headers reject400 before body; no-store/CSP/nosniff/frame/referrer headers retained. No claim of full wire/browser security acceptance. |
| Existing regions only | Whitespace/empty aliases and malformed pool state refuse with fixed errors; missing/default-only wildcard read-only. No first-region materialization policy introduced. |
| Numeric and wildcard equivalence | Valid-fixture4 compares every projected region against unchanged RuntimeConfig parsing for numeric wildcard/west, main edits and negative fractional rotation expansion. Nonempty roles without explicit wildcard retain parser-synthesized main1 and do not persist wildcard or revise fallback service on west edit. |
| Input boundaries | Dedicated strict main positive integer/not bool; finite rotation/not bool; zero/negative/fractional legacy meaning; unknown/per-port/backup/discovery request refusal; duplicate JSON keys and NaN/Infinity rejected. Existing saved-value coercion remains legacy parser policy, not a new strict runtime policy. |
| CAS/atomicity/rollback | Whole-byte revision, stale and final CAS refusal, replacement failure, exact rollback and prior-token retention on no-op exercised in43+56. Existing external-writer check→replace OS race and Windows directory-fsync ceiling remain unchanged, not claimed eliminated. |
| Preservation and impact | Dedicated whole-document oracle preserves opaque credentials, region/top-level unknowns, exact member lists/applied claims; shared-region desired revisions only. Numeric held-out whole-document oracle confirms wildcard fallback versus west affected service despite west service selecting east endpoint. No legacy service identity invented. |
| Snapshot attribution | Producer committed-candidate race passes. Independent changed/no-op cases compare returned revision to exact captured committed/observed bytes while a synthetic later external writer replaces current file. Neither response is falsely attributed to later external bytes; no-op returns no token, changed save uses store-local token. Not a promise the file remains current after return. |
| No rollback leak / runtime apply | HTTP returns snapshot only; dedicated helper asserts control act/plan/snapshot uncalled and runtime.json absent. Handler only takes shared control lock and calls canonical store. No runtime parser/default changes, apply/start/rebind/profile/network qualification or inventory action. |

Safety: temporary synthetic configuration/state only; mocked aiohttp dispatch,
no application listening sockets, real credentials/config reads, Docker,
deployment, occupancy checks or runtime workers. The unchanged CAS test uses
two short-lived Python test threads for file-only competing writes; this is not
runtime-worker acceptance. The guard is an audit defense, not an OS sandbox;
its existing Windows asyncio internal socketpair exception remains unchanged.
Application network/DNS/subprocess attempts within pytest would fail the guard;
all three runs report zero blocked events. Test launcher subprocesses are the
explicitly requested test execution, not application deployment.

## Approach / handoff

Selected committed-source independent validation to unlock this desired-state
seam; credible alternative was further UI implementation, rejected because it
would consume unreviewed semantics and exceed this role's write boundary.
Reused unchanged launcher and producer custody without another harness
self-check or broad regression. New held-out9 target numeric/wildcard
equivalence, exact snapshot-revision attribution and duplicate-session route
security; replay4 is solely the earliest-cause fixture correction. These are
overlapping discriminating witnesses, not twelve new product obligations.
Observed result delta: source-seam independent validation qualified; no product
source delta or specification-policy change. Extra fixture replay was avoidable
reviewer work, not a measured throughput improvement.

Active/wait time, tokens/provider cost and comparative efficiency UNKNOWN;
pytest durations are not whole-task cost. G12 measured-efficiency HOLD.
G16/publication HOLD here by explicit no-commit/no-push authority. Inherited
write policy, UI disclosure/impact wording, actual installed consumer,
accessibility, integrated full product, native-method, human acceptance and
live/deployment gates remain open. Next operation: coordinator evidence
publication/readback, then a separately contracted advanced-disclosure consumer;
reopen this validation if hashed source/dependencies or contract changes.
