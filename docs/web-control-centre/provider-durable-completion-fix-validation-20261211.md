# Durable completion fix — independent validation

Candidate: `57582cfa9be017ab9edce4461d4540cc5d9f54ec`, 2026-12-11.
Initial HEAD matched; worktree clean. This NEW receipt/evidence preserves the
sealed original PDC failure receipt/evidence without edits.

**Result: PASS_SCOPED_BACKEND** — fresh92/92,11.38s,native exit0,guard[].
This accepts the tested final-guard correction/backend-only consumed seam,
not complete PDC coverage, Settings/UI enabling, installed or live delivery.

## Frozen bounded replay contract

Outcome: validate the final precommit authority correction against unchanged
PDC-01–12, particularly the original late-cleanup zero-save oracle and peer
phase/provider-hold/inflight predicates. No test/source repairs or broader
feature claims. Same separate reviewer session/model, not model diversity.

Diff from `ee762047` changes only paired `management/provider_setup.py` final
guard and four parameterized regressions in `test_provider_durable_completion.py`
among runtime/tests. The final guard now checks phase, global cleanup hold,
provider setup hold and owner/provider inflight state after second mapping.
Existing row/raw identity/cancel/authorization/deadline checks remain.
The new tests delegate to the real canonical save if incorrectly reached and
require zero calls, exact config/key bytes, cleared secrets/proof, rejected state
and no persisted binding. Synthetic inflight cleanup touches only its test marker.

Immutable dependency diff is empty (native exit0) for library, server, accounts,
configuration, utilities/runtime, safe harness, provider library/setup/HTTP tests
and synthetic fixtures. Carry earlier55 reader passes and other unchanged closure;
do not rerun broad PAB internals or reader/curator cohort. New caller behavior is
not accepted from carried tests alone.

Planned fresh population:44 durable +32 setup +6 HTTP +the ORIGINAL independent10
controls =92, subject to actual collection. Existing safe harness, supported
Python, generated synthetic fixture state and in-process HTTP only. Original
test file is executed in place read-only, never copied/edited. Record native
exit/guard/counts, exact nodes and source/test/sealed-evidence hashes before/after.

Write boundary: this file and
`evidence/provider-durable-completion-fix-validation-20261211/` ONLY.
No source fixes, original receipt edits, commits/push, status/register, real
credentials/network/UI/browser/Docker/workers/occupancy or deployed actions.
Original142PASS/1FAIL remains a sealed failure; acceptance depends on fresh result.
Existing harness PermissionError best-effort cleanup limitation remains explicit:
no cleanup retries, deletion, permission changes or passing cleanup claim.
PDC-08 caller missing/wrong-key, PDC-10 DOM and PDC-12 UI/service-control ceilings
remain partial unless actually executed; no unrelated control/framework expansion.

Approach: smallest affected coherent replay rather than full143 repetition;
carry exact unchanged reader/account evidence, preserve the original negative
control. No measured-efficiency claim; active/wait/tokens/provider cost UNKNOWN.
Publication/readback remains integrator-owned.

## Exact execution and custody

Supported interpreter freshly observed:
`J:\GitHub\nexus\.venv\Scripts\python.exe`, CPython3.12.10/Windows AMD64;
pytest9.2.0, pytest-asyncio1.5.0, cryptography51.0.0, aiohttp3.14.5.
Existing harness reported packaged `src/nexus` imports and checked its import
boundary during collection. Fresh guard preflight native exit0; only the
unchanged Windows asyncio stdlib-internal socketpair exception is allowed.
No application bind/connect/DNS/process events occurred; guard is not an OS
sandbox. Synthetic state/collection/in-process request side effects were reviewed
as in the sealed prior validation; new regression cleanup only clears the
fixture-owned inflight marker and cleans its app.

From repository root:

```powershell
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py --check-guard
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q -vv --tb=short -o addopts= -p pytest_asyncio.plugin tests/test_provider_durable_completion.py tests/test_provider_setup.py tests/test_provider_setup_http_integration.py docs/web-control-centre/evidence/provider-durable-completion-validation-20261211/test_independent_pdc.py
```

**92 collected /92 passed /0 failed /11.38s /native exit0 /guard[]**.
No skips, xfails or deselections. Existing pytest-asyncio unset-loop-scope
deprecation retained. PowerShell's native-stderr `NativeCommandError` formatting
is not a failing exit; captured native exit0 is the actual result.

| Actual fresh population | PASS |
| --- | ---: |
| `tests/test_provider_durable_completion.py` | 44 |
| `tests/test_provider_setup.py` | 32 |
| `tests/test_provider_setup_http_integration.py` | 6 |
| ORIGINAL evidence-local `test_independent_pdc.py` | 10 |
| **Total, one combined replay** | **92** |

Full node identities/outcomes:
[node manifest](evidence/provider-durable-completion-fix-validation-20261211/node-results-exact.json).
Only file-path separators before `::` are normalized; parameter/test suffixes
are preserved. No parser correction, fixture change, source fix or test retry.
[Raw replay](evidence/provider-durable-completion-fix-validation-20261211/exact-candidate-replay-1.txt),
[guard](evidence/provider-durable-completion-fix-validation-20261211/guard-preflight.txt).
PowerShell captures/manifests are retained as UTF-16LE BOM
(`encoding="utf-16"`); authored receipt/JSON are UTF-8. No raw normalization.

### Source and sealed-evidence identity

`git diff --exit-code 57582cfa... -- src/nexus nexus tests scripts pyproject.toml`
returned0 before execution; after execution the same source scope plus the
sealed original receipt/evidence also returned0. Immutable dependency diff from
`ee762047` returned0 for the unchanged library/server/accounts/configuration/
utilities/runtime/harness and unchanged provider library/setup/HTTP fixtures.
No source writer or candidate drift observed.

| Changed input | Committed Git blob | Raw SHA256 |
| --- | --- | --- |
| `src/nexus/management/provider_setup.py` and root mirror | `ad5a41c7018ee290861b22d68dd07b92c16737e5` | `d360ab929a75d86da7a0d27106fcc6a1975cfee5755fc3943fb02b02b8ee8d94` |
| `tests/test_provider_durable_completion.py` | `af544db9ea5ccdd5592ac2d9b1dac5f62c4e7721` | `40ae60002d5b2b14d8d044401e824a4943b9b2cad7ea1252fcbfc3f56c7e4070` |
| ORIGINAL independent controls, unchanged | `2bcd2f3c5bdf4d2370db5a7b0ba3f7e8f92628cb` | `add29610fa185af33246d7b0bc942b767b24a6196b29f6f5a5b8952f5c42cac8` |

Both setup mirrors are raw-byte equal. All34 captured candidate/dependency/
consumer/evaluator hashes match before/after:
[before](evidence/provider-durable-completion-fix-validation-20261211/candidate-hashes-before.json),
[after](evidence/provider-durable-completion-fix-validation-20261211/candidate-hashes-after.json).
The exact library/server/account/configuration raw hashes remain as previously
validated; no new claim of freshly rerun55-case reader or174-case PAB coverage.

The sealed original receipt plus **all9 evidence files** were independently
hashed with exact byte lengths before and after replay:10/10 byte-identical.
Its historical142PASS/1FAIL/native exit1/guard[] and superseded observer
derivative remain untouched, not retrospectively converted into a pass:
[sealed before](evidence/provider-durable-completion-fix-validation-20261211/sealed-original-before.json),
[sealed after](evidence/provider-durable-completion-fix-validation-20261211/sealed-original-after.json).
Original receipt SHA256 remains
`123170fe876aef60457453298d1b4ce16759bc3435d9242f9ece23449ce87ef2`;
original failure capture remains
`6a661649d9f314d3d745961ea3668fc081c294340923c8fdc6ad5cb09e0ab79c`.
No file in that sealed scope was edited, recopied, normalized or deleted.

## PDC-05 corrected observations

The exact formerly failed independent cleanup-hold node now reaches:
two internal inventory calls, hold true after second mapping, handler200,
**zero canonical save calls**, exact unchanged configuration bytes and
`can_complete == false`. Its original zero-save oracle is unchanged.
This closes the previously unexecuted byte-preservation assertion for the
corrected candidate only, not for the original failed execution.

Each of the four new producer regressions was independently executed through the
actual protected handler and real canonical-save boundary:

| Late condition introduced at second inventory | Save calls | Config/key | Result/transient evidence |
| --- | ---: | --- | --- |
| Global cleanup hold | 0 | Exact preserved | `binding_rejected`, no persisted binding, secrets/proof cleared |
| Provider setup hold | 0 | Exact preserved | Same |
| Owner/provider inflight marker | 0 | Exact preserved | Same; only synthetic marker cleared in fixture cleanup |
| Phase changed from `sample_verified` | 0 | Exact preserved | Same |

They also assert no `can_complete`/staged credential flag and sanitized output.
These checks delegate to actual AccountStore.save if reached, rather than fake
a successful refusal. Existing held-out final-snapshot alias/duplicate/region,
final authority/time and consumed uncertainty/retry controls all pass alongside.
As before, this qualifies synthetic trusted-seam transitions, not a demonstrated
deployed race or hostile HTTP state injection.

## Per-oracle scope and residuals

The sealed PDC contract remains unchanged. Scope is explicitly limited:

| ID | Current disposition |
| --- | --- |
| PDC-01 | **PASS_SCOPED** raw-vs-canonical identity, detached descriptor and raw-only rewrite controls; fresh durable cases plus carried unchanged reader55 evidence. |
| PDC-02 | **PASS_SCOPED** whole-collection/static/hash mapping and final-snapshot alias/duplicate/region refusal; no privileged filesystem/config atomicity guarantee. |
| PDC-03 | **PASS_SCOPED** exact1/2/128 save and129 whole refusal, foreign ownership and invalid manifest controls; no chunk/subset widening. |
| PDC-04 | **PASS_SCOPED** original staged whole-document CAS, stale mutation after wait/mapping refused; account internals carried unchanged. |
| PDC-05 | **PASS_SCOPED_CORRECTION** original zero-save cleanup oracle plus all four late guard predicates and existing after-wait/final-map authority/proof controls now pass. |
| PDC-06 | **PASS_SCOPED_BACKEND** consumed real handler/canonical single save, restart and duplicate refusal. |
| PDC-07 | **PASS_SCOPED_IN_PROCESS** precommit cancellation/task/logout and postcommit cancellation/persistence; no wire-loss experiment. |
| PDC-08 | **PARTIAL, unchanged** completion mapping/ownership/encryption/replace preservation passes; new caller missing/wrong-key NOT_RUN, carried internal account key evidence is not that observation. |
| PDC-09 | **PASS_SCOPED_IN_PROCESS** real committed readback/serialization/delivery uncertainty, no retry after cancel/other owner, draft-independent persistence reconciliation; no real network/power-loss claim. |
| PDC-10 | **PARTIAL, unchanged** backend secret/proof clearing and safe errors pass; DOM/render/expiry UI NOT_RUN. |
| PDC-11 | **PASS_SCOPED_TESTED_HANDLER** protected admission/lock, no client mapping/proof authority, default unavailable and simulation unchanged. No exhaustive new JSON-parser audit claimed. |
| PDC-12 | **PARTIAL, unchanged BACKEND_ONLY** truthful distinct backend states, synthetic/runtime-unchanged metadata and document/asset503 gate observed; UI/consumer revision, rendered/installed acceptance and actual service-control attempt with durable sample proof NOT_RUN. |

Thus **PASS_SCOPED_BACKEND** is not full PDC acceptance or completion of the
Settings journey. The existing503 gate must remain until truthful UI/consumer
work and its actual-app gates qualify. True provider-keyed lookup, downgrade
compatibility, acquisition/download/update/recovery and real login/live operation
remain concrete separate work; no authority HOLD is invented for runnable gaps.

### Cleanup limitation and outcome

Producer fix evidence records best-effort temporary cleanup `PermissionError`
for its prior baseline/final83 runs. That limit is preserved, not fixed or waived.
This fresh92 replay printed **no** cleanup-incomplete message, but that absence
does not qualify deletion of producer-retained directories or general cleanup
reliability. No retained directories were removed; no permissions changed,
cleanup workaround or cleanup retry was performed.

One fresh guard and one coherent92-case replay;55 reader and unchanged account
internals carried with exact dependencies. Newly corrected critical obligation:
PDC-05 final fence, with unchanged independent negative oracle. No full suite,
new evaluator/framework, source/test edits, failures/retries or oracle repairs
in this fix validation. Pytest11.38s is observed test time, not measured savings;
active/wait/tokens/provider cost and comparative efficiency UNKNOWN.

Source/test/evidence writes remain within this NEW validation boundary only.
No real state/credentials/network, browser/UI/installed/live operation, Docker,
workers/occupancy, commits/push or status/register edits.
G06/G08/G09 have scoped correction/replay evidence; G10 retains both exact old
failure and new pass. Native-method, broad delivery, human/installed/UX and
integrated G17 limits remain; G16 remote publication/index not executed here.
Integrator owns publication/readback and any next separately authorized scope.

Machine summary:
[results](evidence/provider-durable-completion-fix-validation-20261211/results.json).
