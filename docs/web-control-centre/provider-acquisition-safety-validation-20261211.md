# Acquisition correction — independent safety validation contract

Date: 2026-12-11. **CONTRACT_ONLY; NO TESTS/CANDIDATE REPLAY.**
Committed fixture checkpoint:
`5e97be21442c0fe20be71030edfbf171b903833b`.
Production remains identical to `9f34746036b008ef9d14bde51b9b76ee4c6af585`.
BUILD's in-flight close correction was not inspected.

## Outcome, ownership and distinct corrections

Validate only the immediate proof/privacy/filesystem/transport-lifetime blockers
identified in the prior read-only triage, using real protected setup consumers
and existing fixtures. The original IAC-01–16 contract remains unchanged.
Do not claim all-IAC acceptance from this bounded correction cohort.

Write ONLY this NEW receipt and
`evidence/provider-acquisition-safety-validation-20261211/`.
Earlier IAC/PDC/PAB receipts, original tests and evidence are sealed/read-only.
No source/original-test fixes, commits/push, status/register edits, UI/browser,
live/network/real credentials, Docker, workers/occupancy or environment expansion.
Separate reviewer session, same model—not model diversity or human acceptance.

Two changes must retain separate attribution:

1. **Committed fixture-reference correction:** `5e97be21` changes only the
   `sample` branch of `test_actual_positive_file_size_boundary`. Its local
   verifier requires exact padded bytes, sample-only call order, redacted context
   and a matching typed successful result. Shared fixture helpers and other
   test bodies are unchanged. Test blob
   `988bf2ad2f0fd4e59e0648540e45f43c2109a772`;
   committed-byte SHA256
   `7a1a614676dab9d5162abfc03a799dc404dda29c20d005abbcb1025eabad4ab9`.
   This is not production repair or permission to erase the original red result.
2. **Pending production close-budget correction:** at `9f347460`,
   `providers/acquisition.py:263` bounds stream reads by remaining original
   lifetime, but line277 independently allows1s for `aclose`; line278 rejects
   expired authority afterward. The source-observed mismatch is the extra
   transport/cleanup wait, not demonstrated late readiness or an exploit.
   Contract lines132–136 require authority around every await;154–157 require
   remaining original lifetime, not a fresh timeout. A new grace period cannot
   be inferred from the fixture fix.

No execution/acceptance of either correction is claimed here. Committed
production/scripts/dependency diff from `9f347460` to `5e97be21` is empty
(native exit0). Do not inspect moving source or run until explicit integrator
handoff of an exact committed production candidate.

## Frozen minimum critical controls

Use the existing safe harness, generated synthetic collection/transport,
in-process Requests and actual canonical setup/Reader. Small local test controls
may live in this NEW evidence directory after handoff; no new harness/framework.
Every expected value below is independent of implementation convenience.

| ID / blocker | Discriminating observation and required outcome |
| --- | --- |
| ASV-B1 Remaining close budget | Complete valid bytes shortly before the **original** draft/proof cutoff; make close cooperative but pending. Observe actual remaining lifetime at close and the effective awaited close budget. It must not exceed that remainder or become a fresh1s. A close completed inside the budget may permit normal continuation only while all original authority remains current. No proof/readiness after cutoff. Cover sample and full consumers of the shared helper. |
| ASV-B2 Already-expired close boundary | Reach the close boundary with original budget exhausted. Observe stop/close handling without granting a fresh positive wait budget. No verifier promotion/proof/full fetch for the sample case, no ready publication for the full case. No background grace silently extends authority. Attempted stop/close is not by itself confirmed cleanup. Preserve reached facts separately from any unconfirmed cleanup. |
| ASV-B3 Unconfirmed close | Cooperative close stalls/raises or times out within the allowed original remainder. Require no success/proof/readiness or automatic retry; secrets/proof clear and uncertainty/failure is explicit. Do not falsely assert confirmed closure. Test sample/full where their state handling differs. No OS hard-timeout guarantee against an uncooperative arbitrary Python adapter is inferred. |
| ASV-P1 Concurrent consumed proof | After real sample proof, pause full transport. Observe exactly one full fetch and exact reserved attempt. While pending, send duplicate Continue at the consumed revision and independently acquire the actual control lock. Duplicate must refuse without replacing/removing the first attempt or refreshing deadlines; lock remains available. Release the first transport: it alone may complete normally under current authority. No repeated full fetch or destination reuse. |
| ASV-A1 Actual session revocation | Pause sample/full transport after real authenticated admission, then use actual logout to revoke that session; release the pause. No later proof/readiness, secrets/proof clear, stream closure/uncertainty observed and consumed revision cannot authorize retry. Do not restore a mocked session to pretend revocation passed. Trusted internal observations may inspect cleared state when HTTP is correctly401. |
| ASV-A2 Actual task cancellation | Pause sample/full transport and cancel the real pending request task. Observe cancellation propagation, stopped/closed or explicitly unconfirmed stream, cleared secrets/proof and no readiness/refetch/retry. For full acquisition retain the marked incomplete/unconfirmed candidate; no rollback/deletion. This is in-process cancellation, not an actual wire-loss experiment. |
| ASV-F1 Mandatory disjoint roots | At real server construction observe mandatory packaged/current-reader/state/imported-profile roots added even when injected acquisition omits them; additional trusted source root remains protected. Exercise containment using **isolated** state, profile, caller-supplied current-reader and additional-source roots. Refuse before transport/workspace mutation; preserve root bytes and no new child/marker. Checking only a supplied list or destination absence is insufficient. Never attempt a write trial against actual packaged data: assert its binding, use isolated stand-ins for mutation-risk controls. |
| ASV-F2 Linked candidate parent | One native temporary symlink/linked-ancestor parent pointing to another isolated private directory must refuse before transport/files/markers; both trees unchanged. If native symlink privilege/capability is unavailable, record **NOT_RUN**. No permission changes, new environment, mock substitution presented as native coverage or alternate unsafe route. |

The existing two full-consumer held-out deadline tests and preservation controls
are dependencies, not substitutes for measuring the close wait. A final guard
rejecting late success cannot compensate for granting a fresh transport budget.
Conversely, successful cancellation is not proof a verifier completed cleanup.

### Observation discipline

- Capture original cutoff, remaining budget at close, attempted wait budget and
  reached phase before combined assertions. Prefer deterministic event/clock/
  argument observations; do not infer correctness from a broad wall-clock
  tolerance that would admit1s. Record cooperative scheduling limitations.
- For concurrency/revocation, capture request/attempt identity, transport call
  count, control-lock availability, markers and byte comparisons at the relevant
  before/after phases. Login before whole-state snapshots; separately preserve
  pre-login config/key to avoid the sealed first-fixture attribution failure.
- Capture actual closure success versus uncertainty, not only a cancellation
  flag. Close failure must not be swallowed into sample_verified/candidate_ready.
- Use generated canaries only; no secret kwargs, raw key/ciphertext, private
  proof/session capability or filesystem path dumps in public evidence.
- Retain failure and stop affected acceptance. No source/test-oracle repair,
  recursive retry, xfail/deselection or policy reinterpretation to obtain green.

## Coherent replay/dependency closure after source handoff

1. Resolve exact new commit. Inspect minimal close correction and its tests,
   shared helper callers/exception cleanup and fixture diff against both pins.
   Confirm mirrors, packaged imports and unchanged mandatory-root/auth/proof
   dependencies. Record new exact source/test/environment hashes and sealed
   original receipt/evidence hashes before/after.
2. Freshly replay the ORIGINAL corrected
   `test_actual_positive_file_size_boundary[sample]` at its committed identity.
   Its pass would close only its expected-bytes fixture observation; original
   red216 execution remains immutable.
3. Include the existing five held-out IAC controls when the shared stream fix
   changes their source dependency—which is expected here. Do not edit/copy them
   to change their semantic oracles; execute the sealed file read-only.
4. Jointly execute the ASV controls above once using the same existing harness,
   fixture environment and actual consumed routes. Provisional compact population:
   six close cases (3 conditions×sample/full), one duplicate/lock case, four
   revocation cases (logout/task×sample/full), four isolated root-containment
   cases and one native linked-parent case, plus the corrected original node and
   five existing controls: **22 planned cases**. Confirm actual collection and
   adjust attribution only for concrete source dependency/capability findings,
   never by dropping a failing obligation.
5. Carry prior exact137 existing +73 passing acquisition +5 held-out observations
   only where their source/fixture/environment/oracle closure still applies.
   The new shared close helper affects acquisition paths: do not label all74
   acquisition cases “unchanged” merely because their test source is unchanged.
   Use the coherent close/consumer controls to qualify that correction; preserve
   remaining observations as carried, not newly executed. The five held-out cases
   are fresh if rerun, not counted twice. No automatic137/216/full-suite repeat.

Do not run this plan against in-flight BUILD files. Any wider production diff,
unexpected shared fixture change or newly exposed critical source defect reopens
only its actual dependency closure and routes to the owner. No expanded
resource/schema permutation campaign is part of this round.

## Exit criteria and remaining ceiling

Return scoped pass only for actually executed ASV controls plus correction
anchors, with exact node populations/native exits/guard/hashes and original red
evidence sealed. No all-IAC claim: earlier unexecuted archive/header/resource/
marker variants and PDC DOM/key/service-control/namespace/downgrade limits remain
explicit. If linked-parent or any critical control is NOT_RUN, preserve that
limitation rather than infer filesystem/proof/privacy safety.

Fixed close budget and corrected fixture have different causes and evidence;
neither one alone clears the other. No new cleanup grace, installer adoption,
production transport/catalogue/PIA rights, active update or live verification
authority is supplied by this plan.

Existing best-effort PermissionError cleanup limitation remains; no retained
directory deletion, cleanup retry or permission changes. All tests and candidate
review remain **NOT_RUN** for this plan. Product obligations newly closed:0.
Approach: one bounded dependency-aware safety round, not perpetual missing-case
enumeration. Active/wait/tokens/provider cost and savings UNKNOWN; publication/
remote readback integrator-owned and NOT_RUN.

Evidence:
[contract manifest](evidence/provider-acquisition-safety-validation-20261211/contract-inputs.json).

## Exact committed correction replay — PASS_SCOPED_ASV_BACKEND_CORRECTION

Candidate: `e3819d4f513cfcca4a150288e7e05f09c1467889`.
Initial HEAD matched and worktree was clean.
**22 collected /22 PASS /5.91s /native exit0 /guard[]**.
No skips, xfails, deselections, retries, reviewer fixture/oracle repairs or source
fixes. All planned controls, including the native linked-parent case, executed.
This accepts the frozen compact ASV correction scope—not all-IAC, installed,
UI, production-update, live or broad security qualification.

### Exact source/fixture changes and side effects

Reviewed the committed `5e97be21..e3819d4f` source/test diff and producer evidence.
Only both `providers/acquisition.py` mirrors change production behavior:
`_stream` recomputes original remaining budget before explicit close; positive
remainder is the only wait timeout, exhausted budget does not start explicit
close, close error/timeout fails uncertain and cancellation propagates. The later
authority guard remains. There is no new cleanup grace or proof/deadline refresh.
Four producer regressions are appended to the existing acquisition test file.

Independently verified the whole committed fixture-cut file is the unchanged
first28987 bytes of the extended test:
[prefix identity](evidence/provider-acquisition-safety-validation-20261211/fixture-prefix.json).
Prefix SHA256 remains `7a1a614676dab9d5162abfc03a799dc404dda29c20d005abbcb1025eabad4ab9`.
The expected-bytes correction and production close fix retain distinct causes:
the former fixes only a local verifier reference; the latter removes a fresh
one-second transport wait. Neither rewrites the original red216 result.

Before execution, reviewed unchanged setup/Requests/collection fixtures, the
new close regressions and the evidence-local ASV controls. All operate on
generated temporary keys/configuration, synthetic certificate/profile/ZIP data,
cooperative injected streams and actual in-process protected handlers/Reader.
Independent budget observation records arguments but delegates waits to genuine
`asyncio.wait_for`; it does not replace successful close with fabricated success.
Full controls use real setup proof consumption, candidate/readback and canonical
metadata observation. No account save/import/runtime activation is added.

Root controls supply an isolated real Reader root before actual app construction,
observe server-bound mandatory roots and put trial parents only under owned
temporary state/profile/reader/additional-source roots. The real packaged root
is checked for membership, never used as a write-trial destination. Native
symlink is between two private temporary paths. No permission changes or fallback
route was needed. No real credentials/state/network/sockets/browser/UI, Docker,
workers/occupancy or deployment operations.

### Source, mirror and sealed-evidence checks

Production/test/harness tree matched the candidate before and after replay;
the final diff also includes the sealed earlier IAC/PDC failure/fix scopes:
native exit0. Immutable dependency diff from `5e97be21` is empty (exit0) for
setup/server/auth/root binding, Reader/public gate/curator, accounts/configuration,
inventory/runtime, safe harness and unchanged affected fixture populations.

| Input | Committed identity / raw SHA256 |
| --- | --- |
| Acquisition source, both mirrors | Git blob `707dea07710517fc897d35a33afc90cbce94b25e`; raw `4109ca308050d868e09357c8401ff596a9121b74290a3814512ecf60069eaa85` |
| Extended original acquisition tests | Git blob `a7d84ad8cfb88ec24a381a83cb9d375f332c4745`; committed SHA256 `3b262b26769343c9cc0ac119d188b4980d096fd5a48582b082cbe1e12a486e6f` |
| New evidence-local ASV controls | Raw SHA256 `2ec66e880632a3132dd8f55ad26b378ab3248130cf9e8325e4467f9a5d82f222` |

Both changed acquisition mirrors are raw-byte equal. All36 captured candidate/
dependency/evaluator hashes remained identical before/after:
[before](evidence/provider-acquisition-safety-validation-20261211/candidate-hashes-before.json),
[after](evidence/provider-acquisition-safety-validation-20261211/candidate-hashes-after.json).
All38 captured earlier receipt/evidence files retain exact bytes/lengths:
[sealed before](evidence/provider-acquisition-safety-validation-20261211/sealed-before.json),
[sealed after](evidence/provider-acquisition-safety-validation-20261211/sealed-after.json).
This includes old red IAC/PDC evidence, fixture correction and producer budget-fix
receipts/results. No earlier record, original test or source was edited here.

Producer's old-source4FAIL and final160PASS remain separately sealed producer
observations, not independent results or replacements for this22-case replay.
No old-source reproduction, whole216 replay, broad resource permutations or
unrelated environment rebuild was performed. Shared gate AST/exact callable/
actual55 curator results and other unaffected137 observations remain carried,
not freshly claimed; the changed sample/full close consumers were replayed here.

### Actual command, environment and node population

Supported CPython3.12.10/Windows AMD64:
`J:\GitHub\nexus\.venv\Scripts\python.exe`;
pytest9.2.0, pytest-asyncio1.5.0, cryptography51.0.0, aiohttp3.14.5.
Harness freshly reported packaged `src/nexus` imports and enforced its collection
import boundary. Fresh guard self-check exit0; existing asyncio-internal Windows
socketpair exception only. The audit guard is not an OS sandbox.

```powershell
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py --check-guard
& 'J:\GitHub\nexus\.venv\Scripts\python.exe' -B -P scripts/safe_pytest.py -q -vv --tb=short -rA -o addopts= -p pytest_asyncio.plugin 'tests/test_provider_inactive_acquisition.py::test_actual_positive_file_size_boundary[sample]' docs/web-control-centre/evidence/provider-inactive-acquisition-validation-20261211/test_independent_iac.py docs/web-control-centre/evidence/provider-acquisition-safety-validation-20261211/test_independent_asv.py
```

| Actual population | PASS |
| --- | ---: |
| Original corrected128KiB positive node | 1 |
| Sealed original five independent IAC controls, executed read-only | 5 |
| New frozen ASV safety controls | 16 |
| **Collected/passed** | **22** |

Existing pytest-asyncio unset-loop-scope deprecation retained. No pytest warning
summary, cleanup-incomplete message or blocked guard events in this replay.
PowerShell's formatting of native stderr does not change actual native exit0.
[Raw replay](evidence/provider-acquisition-safety-validation-20261211/exact-candidate-replay-1.txt),
[guard](evidence/provider-acquisition-safety-validation-20261211/guard-preflight.txt),
[exact nodes](evidence/provider-acquisition-safety-validation-20261211/node-results-exact.json).
The16 new per-control fact rows are captured before critical conjunctions and
extracted without changing values:
[control atoms](evidence/provider-acquisition-safety-validation-20261211/control-atoms.json).
Generated PowerShell captures/manifests are UTF-16LE BOM (`encoding="utf-16"`).
Authored receipt/JSON/Python are UTF-8. No raw whitespace/encoding rewriting;
only node file separators before `::` are normalized in the derivative.

### Frozen ASV observations

| Control | Reached facts / disposition |
| --- | --- |
| ASV-B1 sample/full | **PASS_SCOPED:** actual remaining0.125s produces close timeout0.125s, never1s. Close genuinely awaits/cooperatively returns and is confirmed. Before original cutoff, sample reaches sample_verified; full reaches candidate_ready and actual Reader reconciliation. Sample proof remains bounded by original draft cutoff. |
| ASV-B2 sample/full | **PASS_SCOPED:** original remainder0 produces **no explicit close call and no close wait**, confirmation false, zero proof/readiness and no retry/refetch. Sample expiry prunes its draft and projects credentials_required with cleanup hold; retained draft reference proves secrets/proof were cleared. Full projects candidate_rejected. These outcomes do not claim cleanup was confirmed. |
| ASV-B3 sample/full | **PASS_SCOPED:** explicit close awaits then raises a synthetic error; timeout supplied remains0.125s, confirmation false. Source error text is not reflected, no proof/readiness or retry. Sample cleanup hold is asserted; full remains rejected. This independently tests the error path, not a hostile hard-timeout guarantee. |
| ASV-P1 | **PASS_SCOPED:** while full stream is genuinely paused, proof is consumed, duplicate Continue409, full fetch count1, exact reserved object unchanged and actual control lock independently acquired. After release only the first request reaches ready, using the same sample/full attempt; no repeated fetch or remaining proof/inflight slot. |
| ASV-A1 sample/full | **PASS_SCOPED:** actual logout200 revokes session (protected GET401), then resumed sample returns401/full returns503, no proof/readiness. Both cooperative streams close, draft secrets/proof clear, protected state unchanged; consumed retry401 and no refetch. Full retains an incomplete/unconfirmed candidate rather than rollback/delete. No mocked session restoration. |
| ASV-A2 sample/full | **PASS_SCOPED:** actual paused request task cancellation propagates CancelledError, no response is invented. Cooperative stream closure, zero proof/readiness, cleared secrets and protected state preservation observed. Authorized stale retry409 does not refetch; full candidate retained incomplete/unconfirmed. No wire-loss claim. |
| ASV-F1, four roots | **PASS_SCOPED:** actual server-added package/current-reader/state/profile roots observed alongside extra source root. Parent contained separately under isolated state/profile/current-reader/additional-source roots is refused: transport calls0, destination absent, all protected tree names/types/content hashes unchanged. Package membership only, no actual packaged-data write trial. |
| ASV-F2 | **PASS_SCOPED_NATIVE:** native directory symlink creation was available. Linked candidate parent was refused before transport/files/markers; target, source and state unchanged, destination absent. No skip, permission change, junction/mock substitute or unsafe alternate route. This is one native linked-parent case, not all filesystem aliases/platforms. |

All new controls also compare post-login protected trees and separately retain
pre-login configuration/key hashes. Captured data contain no raw key, ciphertext,
credentials, session/proof capability or private filesystem path dump.

The corrected original128KiB node now independently passes exact byte equality,
redaction/order/typed proof in this candidate. The separate original five controls
also pass: exact128KiB full membership, no proof at original draft deadline, no
readiness at original proof cutoff during final readback, configured foreign
provider refusal and marker-without-profile reconciliation as unconfirmed.
This closes current correction anchors only. The old215PASS/1FAIL/native1 IAC
execution remains immutable historical evidence.

### Scope ceiling and retained partials

**Immediate triaged ASV blockers are closed within the22 executed cases.**
This is scoped backend correction evidence, not all-IAC acceptance:

- IAC-04 gains concurrent duplicate/exact-attempt/lock evidence; no live Stop
  workflow or arbitrary scheduling guarantee.
- IAC-05 gains normal/expired/error close-budget evidence plus fresh original
  cutoff anchors; no fresh grace, confirmed-cleanup inference at expiry,
  uncooperative-adapter OS isolation or hard real-time guarantee.
- IAC-06 gains actual session logout/task cancellation through paused sample/full;
  exhaustive CSRF/transport-close/other private authority edge variants are not
  newly claimed.
- IAC-13 gains mandatory backend roots, four isolated containment relations and
  one real native symlink-parent refusal; other alias/junction/special/multilink
  and cross-process race/platform qualifications remain partial.
- Other prior IAC gaps—foreign-owner/private-proof permutations, metadata/key/
  eligibility failure variants, valid multi-provider/version-substitution
  combinations, remaining ZIP header/encryption/Unicode/resource boundaries,
  marker write/schema fault variants and nonempty installed-state preservation—
  remain explicit prior partials, not declared passes from these controls.
- PDC DOM/new-caller-key/service-control, provider namespace/downgrade, installed/
  UI/live and all seven production acquisition/adoption decisions remain separate.
  Markers never authorize installation or active reader/account/profile changes.

No new exhaustive test obligation/framework is invented by this result; the
integrator owns the next product/acceptance scope. Existing best-effort cleanup
PermissionError limit remains; absence of a message in this run does not qualify
general cleanup or removal of prior retained directories. No such removal,
permission change or cleanup retry occurred.

One guard and one compact22 replay; no source/original-test repair, reviewer
fixture correction, retries or new environment. Pytest5.91s is observed cost,
not comparative savings; active/wait/tokens/provider cost UNKNOWN. Original
sealed failures remain preserved. G06/G08/G09 gain the declared correction scope;
G10 retains versions/atoms; broader native/human/installed/UX/G17 ceilings remain.
G16 publication/readback/index not executed here; integrator-owned.
All writes remain in this NEW ASV receipt/evidence boundary.

Machine result:
[results](evidence/provider-acquisition-safety-validation-20261211/results.json).
