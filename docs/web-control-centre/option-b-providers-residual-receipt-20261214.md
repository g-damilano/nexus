# Option B providers slice — residual repair receipt (2026-12-14)

**Status: repaired/offline-validated; NOT accepted; handed off for independent re-test.**
This is the bounded repair of the two residuals (R1, R2) found in review of the repaired
Option B providers slice AFTER the `PASS_SCOPED` re-test of 2026-12-14
(`option-b-providers-independent-retest-20261214.md`). The prior PASS_SCOPED verdict
covered P1–P5 against app.js `31ECD5CA…` only; it does not cover these residuals and is
not rewritten. No commit/stage/push/merge, no live/network/Docker/deploy/browser
execution, no acceptance-register or CURRENT-STATUS edit, no native-replace files
touched. Single-agent work only; independent re-test is the next authority. This receipt
does not supersede the repair receipt's claims about P1–P5; it adds the residual slice
on top of it.

## 1. Binding

- HEAD `f07d1bfef2436f5bd1bafed4cbb6512790beca64`, branch `feature/web-control-centre-v01`.
- All slice changes remain uncommitted and unstaged against that HEAD
  (`git diff --cached` empty — verified this increment).
- Residual basis: post-repair review findings R1/R2 (no separate findings document was
  produced on disk for them; this receipt and the residual harness header are the durable
  record). Original findings basis remains
  `docs/web-control-centre/evidence/option-b-providers-independent-20261214/probe-findings-20261214.md`.

## 2. The two residuals and the minimal repair

**R1 — phantom uncertain hold across sessions.** `cancelProviderDraft`'s `.catch` added
`providerUncertain` and emitted the unconfirmed message BEFORE the session fence, so a
cancel refused under an OLD session held the NEW session's provider uncertain. Repair:
the hold and its message are moved inside `if (session === capability)`
(app.js lines 724–727). All three `providerUncertain.add` sites are now session-fenced
(catch fence 724–727; late-reconcile conflict fence 903–906; the refusal path 913 sits
behind the `capability !== session` early return at 912).

**R2 — silent discard of pending-row staging on switch.** Switching away from a PENDING
provider issued no cancel (the pending fence blocks mid-flight cancels — correctly) and
marked nothing, so when the in-flight operation's own result arrived in the SAME view the
late-reconcile branch (epoch-change-only) never fired and the row stayed
staged/unreconciled. Repair, minimal and fence-preserving:

- New standalone `const providerOperationAbandoned = new Set()` (line 18).
- `selectProvider` keeps its pinned compound condition (line 743) UNCHANGED and adds a
  separate marking `if` (lines 746–753) that marks the abandoned row.
- The late branch (lines 889–891) now fires on
  `(view !== providerViewEpoch || providerOperationAbandoned.has(row.id))` with the
  session and ownership fences intact; it deletes the marker once BEFORE issuing the
  cancel (consumed once — a CAS conflict leaves the visible hold, no retry), reconciles
  with the response's OWN `closed.revision` (never over newer staging: the ownership
  fence plus the newer operation's owner replacement govern), and the `finally` cleanup
  remains ownership-scoped.
- `signedOut()` clears the marker alongside the other provider state (line 243).

## 3. RED→GREEN evidence (genuine, against byte-exact pre-patch reconstruction)

Method: the 33-gate residual harness was run against a byte-exact REVERSE reconstruction
of the pre-patch app.js — the five residual edits were reverse-applied to a copy, and the
reconstruction's SHA-256 was verified equal to the recorded pre-patch hash
`31ECD5CA736E6CFB42A371C8ADA49E0E170893462F0FC15828EB063610049BFA` (both trees,
`app-js-sha256-pre-patch.txt`).

- RED: 27/33 passed, 6 failures, exit 1 — failures exactly at R1-a (×2), R2-a (×1),
  R2-b (×3). Capture: `red-run-pre-patch.txt`. The patched app was then restored and
  re-verified against the same hash.
- GREEN: 33/33, exit 0. Capture: `residual-harness-green-run.txt`.
- R2-b gate design note: the gate asserts the honest hold lifecycle — with the same-view
  refresh unable to produce evidence (new `providerGetFails` fixture flag), a CAS conflict
  on the abandoned-row reconciliation leaves a visible, session-scoped unconfirmed hold
  (never a silent discard, never retried), and a later successful refresh reconciles it.
  Basis: the frozen harness's "refresh reconciles the uncertain state" (line 379) is the
  documented contract; the repair harness's P5-c covers the hold only in the view-change
  case, so the same-view refresh path needed its own gate.

## 4. Replayed populations (fresh this increment, not carried results)

Invocation: system Python 3.12.10 (`python.exe -B -P scripts/safe_pytest.py -q -o addopts=
-p pytest_asyncio.plugin`), packaged imports from `<repo>/src/nexus`, offline guard active,
guard `[]` on every passing run. Node harnesses via direct `node` runs (node v24.22.3).

- **Residual harness** (new, 33 assertions): 33/33, exit 0 (section 3).
- **Frozen providers harness** (60 assertions, UNMODIFIED): **58/60, exit 1** — accepted
  documented delta. The two failures are exactly the cumulative cancel-count assertions at
  harness lines 459/465 ("leaving the view issues exactly one cancel…", "failed
  compensation is never retried"): an earlier harness section switches away from a pending
  row, and R2 now marks that row, so its late reconciliation adds a second cancel to the
  cumulative count (expected 1, observed 2). The harness is frozen and was NOT edited; the
  delta is recorded here, not hidden. Capture: `frozen-providers-harness-run.txt`.
- **Providers repair harness**: current mode **53/53, exit 0**
  (`repair-harness-green-run.txt`); `--prefix` **exit 1, 33/53 with 20 failures** —
  identical to the previously recorded prefix-red baseline, so reconstruction semantics are
  preserved. Anchors #6/#7 (lines 134–138, 144–167) were updated to track the evolved
  post-repair text (with evolution comments); the pre-repair fragments are unchanged.
  Captures: `repair-harness-green-run.txt`, `repair-harness-prefix-red-run.txt`.
- **Workspace harness**: 66/66, exit 0 (`workspace-harness-run.txt`).
- **Workspace repair harness** (the planned "workspace-replica" suite — no replica harness
  exists; the actual affected suite is this one): **30/30, exit 0** current mode
  (`workspace-repair-harness-green-run.txt`); `--prefix` 18/30 with 12 failures, exit 1
  (`workspace-repair-harness-prefix-red-run.txt`) — its anchors are unaffected by the
  residual edits, so its reconstruction still works. A misnamed duplicate capture
  (`workspace-replica-harness-run.txt`, which was accidentally a second workspace-harness
  run) was deleted and replaced by the correctly named captures above.
- **Structural contracts, standalone** (the two Option B contract files): **50 passed,
  guard `[]`, exit 0** = 47 prior + **3 new residual contracts**
  (`tests/test_management_option_b_providers.py`: late-branch pin at lines 203–206;
  `test_residual_r1_cancel_uncertain_hold_is_session_fenced`,
  `test_residual_r2_pending_switch_marks_abandonment_and_reconciles_once`,
  `test_residual_r2_abandonment_is_not_a_global_epoch_bump`).
  Capture: `structural-contracts-run.txt`.
- **Visual contract**: 16 passed, guard `[]`, exit 0 (`visual-contract-run.txt`).
- **Full 17-file population** (15 tracked static-consuming files + the two Option B
  contract files, same definition as the repair slice): **10 failed / 326 passed, exit 1**.
  The 10 failing nodes are exactly the recorded H12 sealed-pin baseline set —
  `test_only_reviewed_workspace_delta_is_projected[app.js/index.html/style.css]`,
  `test_exact_both_parent_projections[parent-/batch- app.js/index.html/style.css]` (6),
  and `test_all_94_composed_package_members_and_mirrors_are_closed`. +3 passes vs the
  repair slice's 323 are exactly the 3 new residual contracts. The oracle was NOT
  re-frozen or weakened; H12 stays OPEN. Capture: `population-run.txt`.

## 5. Custody hashes (freshly computed this increment)

| Asset | src/nexus/management/static | nexus/management/static |
|---|---|---|
| app.js pre-patch (both trees) | `31ECD5CA736E6CFB42A371C8ADA49E0E170893462F0FC15828EB063610049BFA` | same |
| app.js post-patch (204,909 B) | `180AB3413E3CC2EFCACAB57EF67E54FC9632ACC12A68A88239E7A496AABC35DA` | same — byte-equal |

Captures: `app-js-sha256-pre-patch.txt`, `app-js-sha256-post-patch.txt`. Mirror equality is
asserted by hash and by the mirror-equality contract in the structural run.

Supporting artifacts (untracked):

- `option-b-providers-residual-harness-20261214.js` —
  `5DB5920AA290A477D1257D3FA29977E71225DA82CBB29C1C463CBD560E5C5624` (23,755 B).
- `option-b-providers-repair-harness-20261214.js` (anchor-edited this slice) —
  `3E53853BDD2695E163505598D8D79BF9053C11031C4471687A01E18E201C8AFC` (37,949 B).
- `tests/test_management_option_b_providers.py` (29 contracts: 26 prior + 3 new).

Evidence convention: UTF-8 without BOM, CRLF line endings, header lines
`Command / Population / Mode / Captured / Exit code`, matching the prior slices.

## 6. Limitations (stated exactly)

- H9 in-browser qualification is absolute: no browser, no DOM engine, no network, no
  Docker, no live execution. All provider snapshots are synthetic fixtures in the harness
  and test files only; no real VPN login or provider account was touched.
- The frozen-harness 58/60 delta is a behavior-count change caused by the new R2
  reconciliation cancel; it is recorded as an accepted delta with the frozen harness
  unedited, and is for the independent re-tester to judge, not for this receipt to waive.
- H12 sealed-pin HOLD: the 10 population RED nodes are recorded, not resolved. Deployment/
  live and native-method holds remain separate and untouched.
- Simulation-scope labelling is asserted in code contracts and harness text, not visually
  qualified. Backend reconciliation/CAS behavior is exercised only through synthetic
  fixtures.
- Single-agent work; no method certification, no human acceptance by inference, no
  acceptance-register entry. Independent re-test is the next authority.
- No commit/stage/push/merge was performed; all changes remain uncommitted and unstaged.

## 7. Evidence index

All under `docs/web-control-centre/evidence/option-b-providers-residual-20261214/`:

- `red-run-pre-patch.txt` — 27/33, 6 failures, exit 1 (byte-exact reconstruction).
- `residual-harness-green-run.txt` — 33/33, exit 0.
- `frozen-providers-harness-run.txt` — 58/60, exit 1 (accepted delta, lines 459/465).
- `repair-harness-green-run.txt` — 53/53, exit 0.
- `repair-harness-prefix-red-run.txt` — 33/53, 20 failures, exit 1 (matches prior baseline).
- `workspace-harness-run.txt` — 66/66, exit 0.
- `workspace-repair-harness-green-run.txt` — 30/30, exit 0.
- `workspace-repair-harness-prefix-red-run.txt` — 18/30, 12 failures, exit 1.
- `structural-contracts-run.txt` — 50 passed, guard `[]`.
- `visual-contract-run.txt` — 16 passed, guard `[]`.
- `population-run.txt` — 10 failed / 326 passed, guard `[]` (H12 set exact).
- `app-js-sha256-pre-patch.txt` / `app-js-sha256-post-patch.txt` — custody hashes, both trees.

All new docs/evidence are untracked and unstaged per the no-commit constraint of this
slice series.