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
