# Option B providers slice — marker owner-scoping repair receipt (2026-12-14)

**Status: repaired/offline-validated; NOT accepted; handed off for independent re-test.**
This is the bounded repair of the REJECT issued by the final independent report
(`option-b-providers-final-independent-20261214.md`, §5a): the id-only
`providerOperationAbandoned` marker leaked past a FAILED abandoned operation and let a
NEWER operation's own result fire a mistaken cancel of fresh staging. The repair converts
the marker to an owner-scoped Map per the settlement's explicit disposition ("Map
providerId → exact operation owner, not id Set"). No commit/stage/push/merge, no browser,
no DOM engine, no network, no Docker, no live execution, no acceptance-register edit, no
method certification, no human acceptance by inference. Independent re-test is the next
authority; nothing here is certified.

## 1. Binding

- HEAD `f07d1bfef2436f5bd1bafed4cbb6512790beca64`, branch `feature/web-control-centre-v01`.
- All slice changes remain uncommitted and unstaged against that HEAD
  (`git diff --cached` empty — verified this increment).
- Defect basis: `option-b-providers-final-independent-20261214.md` §5a (Event F/G oracle
  evidence under `evidence/option-b-providers-final-independent-20261214/`). No separate
  findings document exists on disk for this defect; this receipt and the new harness header
  are its durable record.
- Untouched by this slice: the frozen 60-assertion harness, the event-isolated oracle, the
  review oracles, all old test files, and the pre-existing uncommitted workspace-harness
  slice modifications (left exactly as found).

## 2. The defect and the repair

**Defect (Event F).** An abandoned pending row's in-flight operation FAILING (e.g. status
500) took the catch path, which returns before the late-reconcile branch — so the
id-only abandonment mark was never consumed. A refresh cleared the uncertain hold but not
the mark. Returning to the row and performing a NEW successful operation then met the late
branch via the stale mark, and when that operation's own response reported the row
cancellable, it issued a cancel of the NEWER staging — a mistaken new cancel. Event G
(the oracle's control) proved the mark was the sole cause: deleting the mark manually made
the same new operation issue no cancel.

**Repair (owner-scoped Map; eight sites in `src/nexus/management/static/app.js`, mirrored
byte-identically in `nexus/management/static/app.js`):**

1. Line 22 — `const providerOperationAbandoned = new Map();` keyed by provider id → the
   exact owner token of the operation the mark belongs to.
2. Line 247 — `signedOut()` clears the map with the rest of the provider state.
3. Line 758 — `selectProvider` marks the abandoned row with the CURRENT owner token:
   `.set(previous.id, providerOperationOwner.get(previous.id))`.
4. Line 884 — issue-time supersession: every issued operation deletes any stale mark for
   its row immediately after `providerOperationOwner.set(row.id, owner)`. Behavior-
   equivalence analysis: once a newer operation supersedes ownership, the old operation's
   late result can never cancel anyway (the ownership fence at line 902 blocks it), so
   removing the stale mark at issue time is safe and additionally prevents the leak.
5. Line 901 — the late branch now fires on
   `(view !== providerViewEpoch || providerOperationAbandoned.get(row.id) === owner)`;
   the session fence and ownership fence are unchanged.
6. Line 903 — the mark is consumed once by the reconciling result (unchanged semantics).
7. Lines 940–941 — the `finally` block consumes the mark when it belongs to THIS
   operation's owner, on both the success and the rejection path: a failed abandoned
   operation resolves its own mark and can never fire for a later operation.

Net effect: a failed abandoned operation leaves no mark; a superseded mark can never fire
for a newer operation; the genuine abandonment reconciliation (R2-a) and every prior
fence are preserved.

## 3. RED→GREEN (NEW additive harness; frozen source preserved)

New harness: `option-b-providers-marker-owner-harness-20261214.js` (40 assertions;
SHA-256 `B8C7D884…`, full value in the §5 table; 30,765 B). It accepts an optional
source-path argument (default: live `src/nexus/management/static/app.js`) and reproduces
the oracle's Event F/G mechanics with synthetic fixtures only (node + vm + stub DOM; no
browser, no network).

- **RED** against the frozen pre-patch copy
  (`evidence/option-b-providers-eventf-g-20261214/pre-patch-app-frozen.js`, SHA-256
  `180AB341…`, 204,909 B — byte-exact copy of the post-residual-slice source retained for
  review; do not delete): **33/40, 7 failures, exit 1** — exactly
  F-1 (mark leaks past the failed abandoned operation), F-2 (stale mark survives a fresh
  view), F-3 (new operation issues a mistaken cancel), O-1 (no owner-token binding — the
  pre-patch mark is id-only), O-3×3 (issue-time supersession absent; the superseding
  cancel/late-result sequence misbehaves). Every preservation gate (G control, R2-a,
  R2-b, R3, S) PASSES on the frozen source, so the failures are precisely the defect and
  nothing else. Clean FAIL lines; no harness errors. Capture:
  `marker-owner-harness-red-run.txt`.
- **GREEN** against the live patched source (default path): **40/40, exit 0**
  (`marker-owner-harness-green-run.txt`).
- Gate structure: F-1/F-2/F-3 assert the post-repair invariants of Event F; G is the
  control proving the marker was the sole cause (passes on both source shapes);
  R2-a/R2-b/R3/S are preservation gates (pass on both); O-1/O-2/O-3 plus the S section
  cover the four required owner-cleanup scenarios — pending mark with exact owner token
  (O-1), return-to-same-provider without mid-flight cancel or spurious marks (O-2),
  cancel-operation supersession at issue time with the ownership fence intact (O-3), and
  the new-session boundary where the old session's late result never cancels and no mark
  leaks (S). The old abandoned operation still cancels exactly once at its own returned
  revision when its result succeeds (R2-a); a CAS conflict leaves a visible session-scoped
  hold, never a silent retry (R2-b).

## 4. Replayed populations (fresh this increment, not carried results)

Invocation: system Python 3.12.10 (`python.exe -B -P scripts/safe_pytest.py -q -o addopts=
-p pytest_asyncio.plugin`), packaged imports from `<repo>/src/nexus`, offline guard active,
guard `[]` on every passing run. Node harnesses via direct `node` runs (node v24.22.3).

- **33-residual harness** (unedited): 33/33, exit 0 (`residual-harness-green-run.txt`).
- **53-repair harness**: current mode **53/53, exit 0** (`repair-harness-green-run.txt`).
  `--prefix` mode **exits 2** (`repair-harness-prefix-stale-anchor-run.txt`): its
  reconstruction anchors #6/#7 (lines 126–167) encode the pre-Map Set text
  (`.has`, `new Set()`, `.add`) and are stale by construction under the Map design — the
  reconstruction cannot find its post-repair anchors in the patched source. Disposition:
  documented stale anchors, NOT a behavior regression — the 53 behavioral gates contain no
  marker-internals assertions and all pass in current mode; the marker semantics they
  covered are re-asserted behaviorally by the NEW harness (R2-a, O-1..O-3, S). Old harness
  NOT edited.
- **66-workspace harness** (unedited): 66/66, exit 0 (`workspace-harness-run.txt`).
- **30-workspace-repair harness**: current mode **30/30, exit 0**
  (`workspace-repair-harness-green-run.txt`); `--prefix` **18/30 with 12 failures,
  exit 1** (`workspace-repair-harness-prefix-red-run.txt`) — exactly the previously
  recorded prefix-red baseline, so reconstruction semantics are preserved (its anchors are
  unaffected by this slice).
- **50-structural contracts** (the two Option B contract files, unedited): **48 passed,
  2 failed, exit 1** (`structural-contracts-run.txt`). The 2 failed nodes carry exactly
  the 4 stale Set-internal pins: `test_provider_operation_guards_pending_uncertain_and_closed_view`
  (lines 205–206: the late-branch condition text `.has(row.id)`) and
  `test_residual_r2_pending_switch_marks_abandonment_and_reconciles_once` (lines 422
  `new Set()`, 427 `.add`, 431 `.has`). Lines 432/434 (`.delete`/`.clear`) survive as
  identical text under the Map design. Disposition: these are stale IMPLEMENTATION pins
  (source-text assertions on Set internals), not behavior regressions — every semantic
  invariant they guarded is re-asserted behaviorally by the NEW harness, and no old test
  was edited, weakened, or re-pinned. The mirror-equality contract now PASSES (mirror is
  byte-equal). For the independent re-tester to judge.
- **16-visual contract**: 16 passed, guard `[]`, exit 0 (`visual-contract-run.txt`).
- **Frozen 60-assertion harness** (unedited): **58/60, exit 1**
  (`frozen-providers-harness-run.txt`) — the two failures are exactly the documented
  stale-cumulative cancel-count assertions ("leaving the view issues exactly one cancel
  for the selected provider at its revision"; "failed compensation is never retried"),
  with labels identical to the previously recorded runs. The documented delta is preserved
  as-is for the independent re-tester to judge; the harness was NOT edited and the delta
  is NOT waived here.
- The full 17-file population was NOT run in this slice (bounded slice scope); the H12
  sealed-pin set remains OPEN exactly as previously recorded, untouched.

## 5. Custody hashes (freshly computed this increment)

| Asset | SHA-256 | Size |
|---|---|---|
| app.js pre-patch (frozen copy, both trees' pre-Map state) | `180AB3413E3CC2EFCACAB57EF67E54FC9632ACC12A68A88239E7A496AABC35DA` | 204,909 B |
| app.js post-patch (src tree) | `523C59553CF7BD1AD51061522C26F0DA60C8516310C5E470F51F07AB85E31C36` | 206,163 B |
| app.js post-patch (nexus mirror) | same value — byte-equal | 206,163 B |
| NEW harness `option-b-providers-marker-owner-harness-20261214.js` | `B8C7D884E2000468DC079666555F45AFCEF0214C833B2B6E539B33EEBB93CB0E` | 30,765 B |

Hash chain: pre-patch `180AB341…` (204,909 B) → post-patch `523C5955…` (206,163 B), both
trees byte-equal.

Capture: `app-js-sha256-post-patch.txt` (exact full hashes). Mirror equality is asserted by
hash and by the mirror-equality contract in the structural run (now passing). The frozen
pre-patch copy under `evidence/option-b-providers-eventf-g-20261214/` is retained for
review and must not be deleted.

Evidence convention: UTF-8 without BOM, CRLF line endings, header lines
`Command / Exit code / Mode|Population / Captured / separator`, matching the prior slices.

## 6. Limitations (stated exactly)

- H9 in-browser qualification is absolute: no browser, no DOM engine, no network, no
  Docker, no live execution. All provider snapshots are synthetic fixtures in the harness
  and test files only; no real VPN login or provider account was touched. Backend
  reconciliation/CAS behavior is exercised only through synthetic fixtures.
- The 4 stale Set-internal pins (2 test nodes) are recorded as stale implementation pins
  for the independent re-tester to judge; they were NOT edited, and no oracle was re-frozen
  or weakened. The NEW harness only ADDS gates.
- The frozen-harness 58/60 delta is unchanged and recorded, not waived; it is for the
  independent re-tester to judge, not for this receipt to waive.
- H12 sealed-pin HOLD remains OPEN (10 population RED nodes from the prior record are not
  re-run in this bounded slice). Deployment/live and native-method holds remain separate
  and untouched.
- Single-agent work; no method certification, no human acceptance by inference.

## 7. Evidence index

All under `docs/web-control-centre/evidence/option-b-providers-marker-owner-20261214/`:

- `marker-owner-harness-red-run.txt` — 33/40, 7 failures, exit 1 (frozen pre-patch source).
- `marker-owner-harness-green-run.txt` — 40/40, exit 0 (live patched source).
- `residual-harness-green-run.txt` — 33/33, exit 0.
- `repair-harness-green-run.txt` — 53/53, exit 0.
- `repair-harness-prefix-stale-anchor-run.txt` — exit 2 (stale anchors #6/#7 under the Map
  design; disposition in §4).
- `workspace-harness-run.txt` — 66/66, exit 0.
- `workspace-repair-harness-green-run.txt` — 30/30, exit 0.
- `workspace-repair-harness-prefix-red-run.txt` — 18/30, 12 failures, exit 1 (matches the
  previously recorded prefix-red baseline exactly).
- `structural-contracts-run.txt` — 48 passed / 2 failed, guard `[]` (4 stale Set-internal
  pins; disposition in §4).
- `visual-contract-run.txt` — 16 passed, guard `[]`.
- `frozen-providers-harness-run.txt` — 58/60, exit 1 (documented stale-cumulative delta,
  harness unedited).
- `app-js-sha256-post-patch.txt` — custody hashes (both trees byte-equal; frozen pre-patch
  copy hash).

All artifacts above are untracked and unstaged, per the no-commit constraint of this slice
series.