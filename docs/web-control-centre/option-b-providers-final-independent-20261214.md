# Option B providers residual repair â€” final independent review (2026-12-14)

**Verdict: bounded REJECT (source-only).** One reachable, user-visible defect found in the
residual repair under review (R2 marker lifecycle); all other gates pass. No commit, no
stage, no merge, no browser/network/Docker execution. This review does not supersede the
prior PASS_SCOPED for P1â€“P5 (`option-b-providers-independent-retest-20261214.md`); it
reviews the residual layer on top of it and finds a bounded defect in that layer.

## 1. Scope and basis

- HEAD `f07d1bfef2436f5bd1bafed4cbb6512790beca64`, branch `feature/web-control-centre-v01`.
- Reviewed source: `src/nexus/management/static/app.js` post-patch, SHA-256
  `180AB3413E3CC2EFCACAB57EF67E54FC9632ACC12A68A88239E7A496AABC35DA` â€” machine-verified this review (both trees
  byte-equal). `index.html` both trees `3AC2DBB55A9A3A927BF2D80B19F8E85E4472F0AB36347B27E0E5DA7B0A2F86B9`.
- Residual layer under review: R1 (session fence in `cancelProviderDraft` catch) and R2
  (`providerOperationAbandoned` marker + late-branch extension) per
  `option-b-providers-residual-receipt-20261214.md`.
- Uncommitted/unstaged diff vs HEAD: 4 tracked files in the provider layer
  (`app.js`/`index.html` in both trees, 614 insertions / 150 deletions total; 327 changed
  lines per `app.js` tree) plus the pre-existing workspace-slice changes
  (`option-b-workspace-harness-20261214.js`, `tests/test_management_option_b_workspace.py`).
  `git diff --cached` empty. Native-replace untracked work untouched.
- Single-agent review. No method certification, no human acceptance by inference.

## 2. Fresh test batteries (all replayed this review, not carried)

| Battery | Result | Exit | Capture |
|---|---|---|---|
| Residual harness (33 gates) | 33/33 | 0 | `residual-harness-run.txt` |
| Repair harness current | 53/53 | 0 | `repair-harness-green-run.txt` |
| Repair harness `--prefix` | 33P/53, 20F | 1 | `repair-harness-prefix-red-run.txt` (matches recorded baseline) |
| Frozen providers harness (60, unedited) | 58/60 | 1 | `frozen-providers-harness-run.txt` |
| Workspace harness | 66/66 | 0 | `workspace-harness-run.txt` |
| Workspace repair harness | 30/30 | 0 | `workspace-repair-harness-green-run.txt` |
| Workspace repair `--prefix` | 18/30, 12F | 1 | `workspace-repair-harness-prefix-red-run.txt` |
| Structural contracts (2 Option B files) | 50 passed, guard `[]` | 0 | `structural-contracts-run.txt` |
| Visual contract | 16 passed, guard `[]` | 0 | `visual-contract-run.txt` |
| Event-isolated oracle (NEW, this review) | 39/39 | 0 | `event-isolated-oracle-run.txt` |

Python invocation: `python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin`
(packaged imports from `<repo>/src/nexus`, offline guard active, guard `[]`). Node v24.22.3.

The 17-file population was NOT re-run (no dependency change since the residual slice);
the H12 sealed-pin 10-node RED set is recorded, not resolved (see Â§7).

## 3. R1 â€” verified

`cancelProviderDraft` (app.js 714â€“728): the hold and its message are inside
`if (session === capability)` (724â€“727). All three `providerUncertain.add` sites are
session-fenced: 724â€“727 (fence present), 903â€“906 (`if (session === capability)`), 913
(behind the `capability !== session` early return at 912). The residual harness R1-a/R1-b
gates pass fresh; the event-isolated oracle's sign-out event (E) confirms the marker and
all four provider collections clear on sign-out and that an old session's late result
never cancels or holds in a new session.

## 4. R2 success path â€” verified (event-isolated)

Event A (oracle, isolated frozen-section-4 event): pending alpha â†’ explicit switch to beta
(no mid-flight cancel, marker set) â†’ alpha's own held sample result arrives in the same
view. Post-repair: exactly ONE cancel for alpha at the response's own revision
(`alpha-rev-2`); marker consumed once (891); no stranded pending, no unconfirmed hold;
beta never cancelled and keeps working. This is the legitimate R2 reconciliation and is
the source of the frozen harness's cumulative-count delta (see Â§4).

## 5. Frozen 58/60 disposition â€” stale cumulative assertions, additive oracle supplied

The frozen harness's two failures (lines 459/465) are the cumulative cancel-count
assertions: `providerPosts()` counts every cancel POST in the session, so section 4's
legitimate R2 reconciliation cancel (alpha, `alpha-rev-2`) is still counted when section 10
asserts "exactly one cancel â€¦ at its revision" and "never retried" (observed 2, expected 1).

The event-isolated oracle decomposes this with evidence:

- **Event B (isolated section-10 event):** leaving with alpha selected at `a9` with a
  refused cancel issues exactly ONE cancel at `a9`, a visible unconfirmed hold, the refusal
  is reported, and it is never retried. Event-local count = 1. The assertion's intent holds.
- **Event C (section 4 then section 10 in one session):** cumulative cancels = 2,
  decomposed as (1) the earlier explicitly abandoned alpha operation's reconcile at
  `alpha-rev-2` and (2) the leave compensation at `a9`. The leave event still issues
  exactly one at `a9`; the extra cancel belongs to the earlier abandoned operation, not to
  any newer session or newer operation.

Disposition: the two old assertions are recorded as **stale cumulative-count assertions**
â€” they interpret a session-cumulative count where R2's legitimate reconciliation cancel now
also belongs to the same session. The frozen harness is NOT edited and NOT waived; the
additive event-local oracle (`event-isolated-oracle-20261214.js`, NEW file in this review's
evidence directory) is the replacement oracle for the per-event exactly-once invariant.
The 58/60 delta is accepted as a documented stale-cumulative artifact with this evidence.

## 5a. NEW DEFECT â€” bounded REJECT trigger (R2 marker lifecycle leak)

**Finding (source-grounded, oracle-confirmed):** the `providerOperationAbandoned` marker is
id-only and is consumed only by the late branch of the SAME row's operation result (891).
Three gaps make it leak:

1. **Failed abandoned operation never consumes the marker.** The catch path (911â€“917)
   returns before the late branch, so when an abandoned operation's request FAILS (server
   refusal, network error), the marker survives. The failure path holds the row uncertain
   (visible) but never consumes the marker.
2. **Refresh/re-entry does not clear the marker.** `loadProviderSetup` clears
   `providerUncertain` on a successful refresh but never touches `providerOperationAbandoned`
   (grep: the marker has exactly 5 references â€” declaration 18, sign-out clear 243, switch
   add 752, late check 889, late consume 891). A stale marker therefore survives navigation
   and refresh.
3. **The supersession claim is not implemented.** The source comment (887â€“888) states "A
   newer operation issued for this row supersedes the abandonment marker (a mid-flight
   cancel or fresh staging owns the row now)." Nothing clears the marker at issue time
   (873â€“877), and the late-branch gate (889) does not distinguish the response's operation
   from the abandoned one â€” it fires on `providerOperationAbandoned.has(row.id)` for ANY
   operation's own result on that row id.

**Reachable user-visible consequence (oracle Event F, defect-present probe PASS = defect
confirmed):** sample in flight on alpha â†’ user switches to beta (marker set) â†’ server
rejects the sample (catch path, marker leaks) â†’ user returns to alpha â†’ stages FRESH
credentials â†’ the new operation's own successful response is consumed by the stale marker
â†’ because the response reports `can_cancel`, a cancel of the user's FRESH staging
(`alpha-rev-3`) is issued. The user never asked for it; the cancel succeeds silently (no
hold, no message). This directly violates the code's own invariant comment (884â€“885:
"never a naive cancel that could drop credentials staged by a newer operation") and the
exactly-once-cancel core invariant of the Option B design.

**Control (oracle Event G):** with the marker explicitly removed, the identical new
operation issues NO cancel â€” confirming the stale marker is the sole cause.

**Reachability assessment:** realistic. The sequence requires only a transient server
failure on the abandoned operation (a normal failure mode) plus the user returning to the
row. No exotic state is needed. The defect is entirely introduced by R2 (the marker is new;
pre-R2 code had no marker and the late branch fired only on view change).

**Bounded fix scope (for the next increment, not applied by this review):** consume the
marker when the abandoned row's operation reaches a terminal state other than the late
reconcile â€” minimally, clear it in the catch path (the failure path already holds the row
visibly, and a later successful refresh reconciles that hold), OR scope the late branch to
the abandoned operation's own response (e.g., record the marker per operation/owner rather
than per id), OR implement the comment's claimed supersession by clearing the marker when a
newer operation is issued for the marked row. Whichever is chosen, add an additive
event-local gate for the failed-abandoned-operation â†’ return â†’ re-stage sequence and keep
the frozen harness unedited.

## 6. Prior layers â€” intact

- **P1â€“P5:** repair harness 53/53 current, `--prefix` 33P/20F exit 1 (recorded baseline).
  Anchors #6/#7 were updated to post-residual text and still match verbatim (proven by
  `--prefix` exiting 1, not 2 â€” the post-repair fragments are present in the source).
- **F1/F2/F3 (workspace):** workspace harness 66/66; workspace repair 30/30 + `--prefix`
  18/30 exit 1. Unaffected by the residual layer.
- **Mirror equality:** `app.js`/`index.html` byte-equal across both trees (hash-verified).

## 7. Holds recorded (not resolved by this review)

- **H9 in-browser qualification:** absolute. This review is source-only (stub-DOM Node
  harnesses + source reading); no browser, DOM engine, network, Docker, or live provider.
  Actual application screens remain unqualified.
- **H12 sealed-pin:** the 10-node RED set
  (`test_only_reviewed_workspace_delta_is_projected` Ã—3,
  `test_exact_both_parent_projections` Ã—6,
  `test_all_94_composed_package_members_and_mirrors_are_closed`) is recorded, not fixed.
  The oracle was not re-frozen or weakened.
- **Pre-patch RED reconstruction (limitation):** the recorded pre-patch hash
  `31ECD5CA736E6CFB42A371C8ADA49E0E170893462F0FC15828EB063610049BFA` (203,334 B) could NOT
  be independently reconstructed byte-exact. HEAD's `app.js` (192,900 B, no marker) is the
  pre-repair state; the pre-residual state was never committed; the producer's
  reconstruction copy was deleted; the exact pre-residual comment wording is unrecorded
  (receipt Â§1 confirms no findings document exists on disk). The `--prefix` 7-pair mutation
  is a behavioral RED only, NOT a historical byte-exact RED. The residual harness's 33 gates
  independently reproduce R1/R2 behavior, but the recorded RED capture
  (`red-run-pre-patch.txt`, 27/33, 6 failures at R1-a Ã—2, R2-a Ã—1, R2-b Ã—3) is accepted on
  the producer's hash claim plus the gate design, not on an independent byte-exact replay.

## 8. Verdict rationale

Every population passes, R1 is verified, R2's happy path is verified, the frozen 58/60
delta is dispositioned with event-local evidence, and P1â€“P5/F1â€“F3 are intact. However, the
review found a genuine, reachable, user-visible defect in the residual layer under review:
the abandonment marker leaks past a failed abandoned operation and causes an unrequested
cancel of the user's fresh staging â€” exactly the silent-discard-of-user-work the Option B
design forbids, and contradicting the source's own supersession comment. A review that
returned PASS_SCOPED here would pass code whose stated invariant (887â€“888) is not
implemented. The defect is bounded and has a bounded fix scope (Â§5a), so this is a bounded
REJECT, not a broad redesign demand. No commit; the next increment applies the bounded fix
and re-runs the batteries plus an added event-local gate for the failed-abandoned sequence.

## 9. Evidence index (this review)

- `event-isolated-oracle-20261214.js` â€” NEW additive event-local oracle (events Aâ€“G,
  39 assertions; defect-present probe labelled as such). NOT a producer harness; no
  producer harness or oracle edited or weakened.
- `event-isolated-oracle-run.txt` â€” 39/39, exit 0 (defect-present probes pass = defect
  confirmed; all invariant probes pass).
- `residual-harness-run.txt`, `repair-harness-green-run.txt`,
  `repair-harness-prefix-red-run.txt`, `frozen-providers-harness-run.txt`,
  `workspace-harness-run.txt`, `workspace-repair-harness-green-run.txt`,
  `workspace-repair-harness-prefix-red-run.txt`, `structural-contracts-run.txt`,
  `visual-contract-run.txt` â€” fresh replays (Â§2).

All evidence UTF-8 without BOM, CRLF. No edits to source, tests, old receipts, or existing
harnesses. `git diff --cached` remains empty.