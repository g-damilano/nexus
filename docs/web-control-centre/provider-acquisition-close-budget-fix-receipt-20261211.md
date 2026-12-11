# Acquisition iterator-close budget — separate SOURCE correction

## Frozen contract before edits

Recovery HEAD `933b0457a147c40f03207a9e61eb802a702095ae` (later documentation;
production remains frozen9f347460 hashes). Prior authorized fixture-only cut is
FINISHED: original128KiB node **1 PASS /1.60s /native0 /guard[]**; production
unchanged. Its receipt/evidence stay sealed, test input SHA256
`7a1a614676dab9d5162abfc03a799dc404dda29c20d005abbcb1025eabad4ab9`.
This is a separate integrator-authorized source phase, not a retry or rewrite
of the sealed215P/1F independent round.

Concrete mismatch: `_stream` unconditionally supplies timeout1 to iterator close,
including after the original lifetime expired. Its subsequent guard prevents
readiness after expiry. This is NOT an exploit or readiness bypass.
Frozen contract requires remaining original lifetime around cleanup as well as
chunks; the1s value is an unauthorized extra budget, not a declared policy.

Outcome: compute remaining original lifetime immediately before explicit close.
If nonpositive, do not begin/await explicit close and fail unconfirmed rather
than claiming cleanup. Otherwise supply only that positive remainder to
`asyncio.wait_for`; close timeout/error propagates to existing fail-closed
consumer. Retain subsequent guard, source limits/defaults/phase/ready semantics.
No new grace period, fallback, timer policy or setup/UI/stream redesign.
Cooperative Python cancellation is not OS isolation or a hard hostile-adapter
time guarantee; interpreter finalization is not proof of confirmed cleanup.

Write boundary: packaged/root `providers/acquisition.py`, append minimal budget
regression to existing acquisition test file, this NEW receipt/evidence only.
Preserve the earlier test file bytes as an unchanged prefix, including the
fixture correction. No earlier receipt/evidence/validator edits or other source.

Oracle: use actual protected sample/full operations and existing valid fixture
streams, wrapping only explicit close to block cooperatively. Deterministically
record original cutoff, remaining budget and timeout supplied at the close
await (not elapsed time). Test positive small remainder and already-expired
cutoff for both sample/full; no proof/readiness, secret clearing and preserved
state. A narrow wait-for observer simulates deadline cancellation of the blocked
cooperative close, with no wall-clock benchmark or replacement stream framework.
Reproduce against old source before correction; retain failures/oracles.

Affected final closure: acquisition tests (shared helper sample/full, envelopes,
candidate/readback), existing setup/HTTP and durable controls (shared setup
consumer/defaults), one combined safe run. Curator/reader safety source untouched,
carry55 exact existing cases; no full216/PAB/recovery repeat. Supported canonical
interpreter/harness/plugins, synthetic temporary data only, hash before/after.
Same independent validator resumes after integrator commit; no acceptance claim.

## Reproduction / correction / replay

Integrator subsequently integrated the completed fixture cut at
`5e97be21442c0fe20be71030edfbf171b903833b` before source reproduction.
No fixture correction or standalone fixture replay repeated here.
The original corrected test file is retained as the exact first28987 bytes
of the extended regression file (SHA2567a1a6146…); fixture receipt/evidence
remain byte-identical. This phase adds four new parameterized cases only.

Side effects: existing generated valid sample/full stream fixture and real
protected in-process handler; a local close wrapper blocks on an asyncio Event.
Only the close await is observed. The observer records actual supplied timeout,
starts/cancels the cooperative blocked close at a deterministic deadline event
and raises TimeoutError. Other waits delegate to the original asyncio function.
No wall-clock benchmark, new environment/framework, network or live state.

Commands from repository root, common prefix:
`& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py`

```
-q --tb=short -o addopts= -p pytest_asyncio.plugin tests/test_provider_inactive_acquisition.py::test_close_budget_uses_original_remaining_lifetime
-q --tb=short -o addopts= -p pytest_asyncio.plugin tests/test_provider_inactive_acquisition.py tests/test_provider_setup.py tests/test_provider_setup_http_integration.py tests/test_provider_durable_completion.py
```

### Old-source reproduction

**4 FAIL /1.87s /native exit1 /guard[]**, two kinds × two cutoff states.
Before/after source/test hashes matched. Sample and full both supplied timeout1
when original remaining lifetime was0.25; both invoked/awaited explicit close
with remaining0. Required observations were timeout0.25 and no close initiation
at expiry. Tests failed at that exact supplied-timeout oracle; later preservation/
no-proof/no-ready assertions in the failed baseline cases were NOT_RUN.
No exploit/readiness bypass is inferred; the existing later guard remains.

### Correction and final affected replay

Both `providers/acquisition.py` mirrors now recompute original remaining budget
immediately before explicit close. Nonpositive budget does not invoke close;
it propagates cancellation if already cancelling, otherwise fixed
`transport_failed` uncertainty. Positive budget is the **only** timeout passed to
wait_for. Close error/timeout becomes fixed transport_failed uncertainty;
cancellation propagates. No grace allowance, changed chunk policy, original
deadline refresh, source-limit change or subsequent guard change.

**160 PASS /24.76s /native exit0 /guard[]**. Exact population78 acquisition
(74 existing+4 new),32 setup,6 HTTP integration,44 durable. One coherent final
round, not a216/full-suite repeat. Unchanged curator/public-gate/Reader55 are
carried; no safety extraction/source changed in this correction.
Existing pytest-asyncio deprecation and intentional duplicate-name ZIP warning
retained; no skips/xfails or weakened oracles.

New cases now observe for both sample/full:

- remaining0.25 → close called once with timeout0.25; observer's deadline
  cancellation yields uncertain/fail-closed result, no proof or readiness.
- remaining0 → no explicit close call or close await; uncertainty, cleared
  transient credentials and no proof/readiness.
- exact state bytes preserved; sample cleanup hold true; full candidate
  `binding` is not claimed—phase is candidate_rejected and fixed failure marker
  reason transport_failed. No ready marker published.

The old fixture positive node ran only as part of this newly affected shared-
source cohort, not as another fixture-only cut. Earlier standalone1P result and
unchanged-production promise remain separately sealed at their original phase.

Raw identities:

| Path | Before | After |
| --- | --- | --- |
| `src/nexus/providers/acquisition.py` and `nexus/providers/acquisition.py` | `bff55ac886ae0b57e2039da5d23f558842e387e44c3daff69deeb5550a5bb669` | `4109ca308050d868e09357c8401ff596a9121b74290a3814512ecf60069eaa85` |
| `tests/test_provider_inactive_acquisition.py` | fixture cut `7a1a614676dab9d5162abfc03a799dc404dda29c20d005abbcb1025eabad4ab9` | appended regression `3b262b26769343c9cc0ac119d188b4980d096fd5a48582b082cbe1e12a486e6f` |

Thirteen source/test/dependency/sealed-evidence hashes and the exact fixture
prefix matched before/after final replay. Root mirror raw bytes equal.
Complete identities, commands and observations:
[results.json](evidence/provider-acquisition-close-budget-fix-20261211/results.json).
Setup/server/public-data/curator/harness and earlier receipt/validator/evidence
files remain unchanged.

## Exit / limitations

**PASS_SCOPED_PRODUCER_CLOSE_BUDGET**, LOCAL_ONLY, pending same-validator exact
committed correction review. No independent acceptance, all-critical IAC,
rendered/installed/update/rollback/full-provider-onboarding or product claim.
Prior215P/1F remains sealed historical evidence; it did not cover this mismatch.
Production seven UNKNOWNs and earlier partial variants stay open.

This records deterministic argument/cutoff behavior over cooperative adapters,
not OS isolation, adversarial hard deadlines or interpreter-finalization
guarantees. Closing a Python stream is not verifier cleanup proof. The change
never adds cleanup grace or turns expired authority into readiness.

Read subsequently supplied frozen
`provider-acquisition-safety-validation-20261211.md`, especially ASV-B1–B3.
The remaining-budget/no-positive-expired-wait/unconfirmed-close semantics agree;
no source/oracle changes or extra replay followed. Its planned22-case independent
round, including concurrency/revocation/root checks, remains reviewer-owned and
gated. No copying its tests or widening this correction to those policies.

Only acquisition mirrors, appended regression and this new receipt/evidence
changed in the source phase. No commits/push, live/network/real credentials,
Docker, workers or occupancy. Integrator owns publication and validator resume.
One failing4-case reproduction and one affected160 replay; no per-case framework
or speculative expansion. Active/wait/token/provider cost UNKNOWN; test seconds
are not comparative savings or convergence.
