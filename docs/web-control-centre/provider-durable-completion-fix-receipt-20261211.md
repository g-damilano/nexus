# Durable completion — final precommit authority correction

## Frozen bounded correction contract (before source/test edits)

Recovery HEAD `e1159c50171b976ab1794a42bfb8afaa787e9557`; blocked source
candidate `ee7620470e84c1835d2ca5e49f79f07eb1880f0b`.
Validator-owned receipt/evidence are existing uncommitted work and remain
untouched. Original BUILD receipt/evidence remain sealed. No commits, push,
worktrees, network, real credentials/state, deployment or operational work.

Retain independent observation verbatim in scope: **143 collected,142 PASS /
1 FAIL /12.72s /native exit1 /guard[]**. Failed node:
`test_independent_pdc.py::test_cleanup_hold_arising_during_final_mapping_prevents_commit`.
During the second real internal inventory snapshot, `_cleanup_hold` becomes
true; canonical save was still called once. That test stopped at its required
zero-save assertion; later preservation assertions were NOT_RUN.
This is a synthetic trusted-seam transition counterexample, not a deployed race
or untrusted exploit. No independent candidate acceptance exists.

Outcome: correct the final pre-save guard after the second mapping read to
revalidate **all existing mutable completion gates**, not just cleanup hold.
Missing final checks are phase=`sample_verified`, global cleanup hold, provider
setup hold and owner/provider inflight status. Retain existing current-row,
revision/raw identity, cancellation, authorization, proof/draft expiry and staged
configuration-CAS checks; no CAS refresh, policy or state-machine redesign.
Failure must make zero saves, preserve bytes/key/membership/other accounts,
clear consumed transient secrets/proof and never claim saved success.

Write boundary: packaged/root `management/provider_setup.py`, existing
`tests/test_provider_durable_completion.py`, this NEW receipt/evidence only.
No library/server/account/UI changes, original receipt edits or validator writes.
New discriminating regression injects each omitted authority at the **second**
real inventory read and observes the actual protected route/real save boundary.
Existing proof/auth/cancel/mapping/uncertainty oracles stay unchanged.

NO_CHANGE repeats a known forbidden save; checking only cleanup would leave the
same final-guard omission for three peer authorities. Selected minimal complete
correction repeats the existing policy at the actual last precommit boundary.
No helper/framework or speculative cleanup.

Validation: review retained fixture/harness side effects, fresh offline baseline
of exact held-out failing node, then changed durable cohort + existing setup/HTTP
closure and the unchanged held-out node. Supported interpreter/harness/plugins,
synthetic temporary state, source/dependency hashes before/after. Preserve
failures and compare exact guard/save/byte facts. Read-only test execution is
producer reproduction, **not** independent acceptance. Same validator resumes
only after integrator commits. G00/native/UX/UI-enabling/full delivery and
publication holds remain separate; prior governing authority/contract carries.

## Fresh baseline / correction / final replay

Side-effect review: unchanged evidence-local reproduction and new regressions
use the existing owned valid collection, generated key/accounts and temporary
imported copies. Actual in-process protected aiohttp handler and canonical save
are used; the wrapper counts attempted writes without retaining secret kwargs.
No sockets, process, real state, import/download or runtime execution. Synthetic
inflight marker is removed in test cleanup; no operational work affected.

Immutable source diff from `ee762047` to recovered HEAD was empty for affected
setup/tests and canonical server/library/accounts/configuration/harness inputs.
Validator's uncommitted report/evidence were preserved, not reset or published.

Commands from repository root:

```
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py --check-guard
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q --tb=short -o addopts= -p pytest_asyncio.plugin docs/web-control-centre/evidence/provider-durable-completion-validation-20261211/test_independent_pdc.py::test_cleanup_hold_arising_during_final_mapping_prevents_commit
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q --tb=short -o addopts= -p pytest_asyncio.plugin tests/test_provider_durable_completion.py tests/test_provider_setup.py tests/test_provider_setup_http_integration.py docs/web-control-centre/evidence/provider-durable-completion-validation-20261211/test_independent_pdc.py::test_cleanup_hold_arising_during_final_mapping_prevents_commit
```

Guard fresh exit0. **Before correction:** unchanged held-out regression
**1 FAIL /1.43s /native exit1 /guard[]** at the exact zero-save oracle;
actual `[True]`. Same reached/NOT_RUN ceiling as independent failure; not a new
independent run and not a full143-case repeat.

**After correction:** **83 PASS /11.03s /native exit0 /guard[]**, packaged
`src/nexus` imports. Exact population:44 durable cases (40 original +4 new),
32 unchanged setup,6 unchanged HTTP integration,1 unchanged held-out regression.
No skips, xfails, oracle changes, retries or broad PAB/library repeats.

Both runs retain existing pytest-asyncio unset-loop-scope deprecation and the
existing harness best-effort cleanup message: isolated tempdir cleanup incomplete
`PermissionError`; harness explicitly preserves actual pytest result. Retained
temporary directories were not deleted; no harness workaround, cleanup retry or
permission change. This is a cleanup limitation, not a passing cleanup claim.

Minimal production delta adds the omitted phase/global-cleanup/provider-hold/
inflight checks to the **final** guard, retaining current row/draft revision/raw
binding/cancellation/live authorization/time checks. `_check` still enforces
draft/proof expiry and staged configuration freshness; the real save still uses
the originally staged CAS. No policy, persisted schema, context, account/library,
server/UI, default behavior or uncertainty handling changed.

Four new discriminating cases introduce the omitted conditions at the second
real mapping inventory read. Each now observes status200 with **binding_rejected,
zero saves, exact configuration/key preservation, cleared encrypted draft fields/
proof, no can_complete, empty persisted bindings and no secret projection**.
Existing after-lock/after-mapping proof/auth/cancel/config/raw-identity and
postcommit uncertainty/reconciliation tests pass in the same affected run.

Before/after hash captures matched at both replay cuts; final exact identities:

| Path | Raw SHA256 |
| --- | --- |
| `src/nexus/management/provider_setup.py` | `d360ab929a75d86da7a0d27106fcc6a1975cfee5755fc3943fb02b02b8ee8d94` |
| `nexus/management/provider_setup.py` | `d360ab929a75d86da7a0d27106fcc6a1975cfee5755fc3943fb02b02b8ee8d94` |
| `tests/test_provider_durable_completion.py` | `40ae60002d5b2b14d8d044401e824a4943b9b2cad7ea1252fcbfc3f56c7e4070` |

Changed mirrors are exactly byte-equal. Unchanged dependencies, validator
report/test and sealed BUILD receipt/evidence match before/after; full captured
identities and results:
[results.json](evidence/provider-durable-completion-fix-20261211/results.json).

## Exit / approach / residuals

Producer **PASS_SCOPED_CORRECTION, LOCAL_ONLY**. This is not independent acceptance
or erasure of the original critical failure. Same validator must resume at the
integrator's exact committed correction. Integrator owns commit/readback/index;
worker made no commits or pushes. Backend-only UI503 gate and all earlier
rendered/installed/live/namespace/downgrade/native-method limitations remain.
No source outside the two setup mirrors and authorized test changed.

Earliest-cause repair only: final fence did not match its earlier authority
predicate. One cheap failing baseline and one coherent affected83 replay, using
existing fixtures/harness/real consumer, no new infrastructure. Test times are
observations, not efficiency claims; active/wait/token/provider cost UNKNOWN.
Original independent142P/1F and producer baseline1F remain retained.
No new publication, clean convergence or full PDC acceptance claim.
