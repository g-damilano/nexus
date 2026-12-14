# Option B providers marker-owner fix — final independent re-test (2026-12-14)

**Verdict: PASS (source-only, conditional).** The §5a marker-owner defect bounded-REJECTED by
the prior final independent review is fixed and independently verified: genuine RED 33/40 on
the preserved pre-patch copy replays to GREEN 40/40 on the patched source; the prior 39-event
oracle's three DEFECT-PRESENCE probes now fail appropriately (defect gone) while every
independent invariant probe passes; a NEW event-local correct-behavior gate (Event H, 16 gates)
confirms the old-failed-after-newer-owner interleaving never clears the newer op's state, never
mistakenly cancels, and leaves only a visible reconcilable hold. Condition: the four stale
Set-internal pins in the two uncommitted structural tests (§6 packet) must be updated and
replayed before commit; test updates are NOT accepted green whole until then. H9 in-browser
qualification and H12 sealed-pin holds remain absolute. No commit/stage/merge; no browser,
network, render, Docker or SSH; native-replace work untouched.

## 1. Scope and custody

- HEAD `f07d1bfef2436f5bd1bafed4cbb6512790beca64`, branch `feature/web-control-centre-v01`.
- Source under review: `src/nexus/management/static/app.js` post-patch, SHA-256
  `523C59553CF7BD1AD51061522C26F0DA60C8516310C5E470F51F07AB85E31C36` (206,163 B), both trees
  byte-equal. `index.html` both trees `3AC2DBB55A9A3A927BF2D80B19F8E85E4472F0AB36347B27E0E5DA7B0A2F86B9`
  (byte-equal, machine-verified this review).
- RED target: frozen pre-patch copy `evidence/option-b-providers-eventf-g-20261214/pre-patch-app-frozen.js`,
  SHA-256 `180AB3413E3CC2EFCACAB57EF67E54FC9632ACC12A68A88239E7A496AABC35DA` (204,909 B), verified
  byte-exact this review. The pre-patch `31ECD5CA…` (203,334 B) byte-exact reconstruction remains
  unachievable (recorded limitation from the prior review); the frozen copy is the valid RED target.
- Producer artifacts under re-test: `option-b-providers-marker-owner-receipt-20261214.md` (§1–§7 read
  in full) and harness `option-b-providers-marker-owner-harness-20261214.js`, SHA-256
  `B8C7D884E2000468DC079666555F45AFCEF0214C833B2B6E539B33EEBB93CB0E` (30,765 B). Harness unmodified.
- Git state verified this review: `git diff --cached` empty; 6 modified tracked files pre-existing
  (workspace harness, both trees app.js/index.html, workspace test); native-replace untracked work
  untouched; this review wrote only new files in this evidence dir and this document.
- Single-agent review. No method certification, no human acceptance by inference.

## 2. Marker-owner lifecycle review (source, 8 sites)

All sites in `src/nexus/management/static/app.js` verified against the post-patch source:

| # | Site | Line | Shape |
|---|---|---|---|
| 1 | Declaration | 22 | `const providerOperationAbandoned = new Map();` |
| 2 | Sign-out clear | 247 | `providerOperationAbandoned.clear();` |
| 3 | Owner-token mark on switch-away | 758 | `providerOperationAbandoned.set(previous.id, providerOperationOwner.get(previous.id));` — guarded by `providerPending.has(previous.id)`, so the recorded value is always a real owner token |
| 4 | Issue-time supersession | 884 | `providerOperationAbandoned.delete(row.id);` before `providerOperationOwner.set` … order: owner set (880) precedes mark delete (884) |
| 5 | Late-branch owner-match | 901–902 | `(view !== providerViewEpoch || providerOperationAbandoned.get(row.id) === owner) && capability === session && providerOperationOwner.get(row.id) === owner` |
| 6 | Consume-once | 903 | `providerOperationAbandoned.delete(row.id);` inside the owner-match branch |
| 7 | Finally owner-scoped clear | 936–939 | `if (providerOperationOwner.get(row.id) === owner) { delete owner; delete pending; }` |
| 8 | Finally mark consume | 940–942 | `if (providerOperationAbandoned.get(row.id) === owner) delete;` — the failed op's own mark resolves on both paths |

The old op can never clear a newer op's mark/pending: every clear is behind an owner-token match,
and a superseding issue issues a new token (880) plus removes the stale mark (884). Session fences
intact at 901/915/924/943 (unchanged from the residual layer).

## 3. Genuine RED → GREEN replay (40-gate harness)

- RED: harness vs frozen pre-patch copy → **33/40, exit 1**, exactly the 7 recorded failures:
  F-1 (mark leaks past failure), F-2 (stale mark survives refresh/reopen), F-3 (new op over stale
  mark issues mistaken cancel), O-1 (mark does not record exact owner token), O-3 ×3 (cancel does
  not supersede at issue time; superseding cancel count; superseded late result cancels).
  Preservation gates (G/R2-a/R2-b/R3 and session safety) pass on the frozen source.
- GREEN: harness vs patched source → **40/40, exit 0**.
- Captures: `marker-owner-harness-red-replay.txt`, `marker-owner-harness-green-replay.txt`.
- The F gates assert post-repair invariants (NO-fresh-cancel after repair), not defect presence.

## 4. Prior 39-event oracle disposition (unmodified)

Run unmodified against the patched source: **36/39, exit 1** — the only failures are the three
DEFECT-PRESENCE probes (F-1/F-2/F-3), which now fail because the defect is fixed. Every independent
invariant probe passes. The oracle is Map-safe (only `.has`/`.size`/`.delete` on the marker) and was
not edited; its green claim from the prior review is NOT carried — the defect-presence failures are
the correct post-repair disposition. Capture: `prior-oracle-defect-presence-fails.txt`.

## 5. NEW event-local correct-behavior gate — Event H (this review)

The 40 gates cover leak-failed→fresh-stage (F-3) and newer-owner supersession via cancel (O-3/R3),
but not the adversarial interleaving: the OLD abandoned operation FAILS (500) AFTER a newer
operation has been issued for the same row. New oracle
`evidence/…/event-local-oracle-event-h-20261214.js` (node + vm + stub DOM; synthetic fixtures only;
same stub pattern as the 40-gate harness, including `createTextNode`, `setTimeout/clearTimeout`
context entries and the credentials-form topology seam):

- vs patched source: **16/16, exit 0** (`event-local-oracle-event-h-run.txt`).
  H-1 old failure never clears newer op's pending/owner; H-2 old failure issues no cancel;
  H-3 failure leaves a visible conservative hold, reported explicitly; H-4 superseding cancel is
  exactly one of its own and a later authoritative refresh reconciles the hold; H-5 no mark lingers,
  later new operation issues no stale reconcile cancel, no hold.
- vs frozen pre-patch copy: **13/16, exit 1** (`event-local-oracle-event-h-red-frozen-run.txt`) —
  the 3 failures are exactly the defect-class behaviors (issue-time supersession absent; stale mark
  fires for the newer op producing a mistaken extra cancel; stale reconcile cancel on the later
  operation). The 13 independent invariants pass on BOTH sources, confirming the gate is not a
  shape-pin.

## 6. Fresh batteries (no repeat full 60; harnesses unmodified)

| Battery | Result | Exit | Capture |
|---|---|---|---|
| Residual harness | 33/33 | 0 | `residual-harness-run.txt` |
| Repair harness (current) | 53/53 | 0 | `repair-harness-green-run.txt` |
| Repair harness `--prefix` | exit 2, "edit 6 post-repair text not found" | 2 | `repair-harness-prefix-stale-anchor-run.txt` (§7 gap) |
| Workspace harness | 66/66 | 0 | `workspace-harness-run.txt` |
| Workspace repair harness | 30/30 | 0 | `workspace-repair-harness-green-run.txt` |
| Frozen providers harness (60, unedited) | 58/60 | 1 | `frozen-providers-harness-run.txt` |
| Structural contracts (2 Option B files) | 48 passed, 2 failed | 1 | `structural-contracts-run.txt` (§6) |
| Visual contract | 16 passed | 0 | `visual-contract-run.txt` |
| Event H oracle (NEW) | 16/16 | 0 | `event-local-oracle-event-h-run.txt` |

Python invocation: `python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin`.
Node: `node` (v24.x), stub-DOM harnesses, no browser/network.

Frozen 58/60: the same two old cumulative-count failures as the prior review ("leaving the view
issues exactly one cancel…" / "failed compensation is never retried"), identical positions and
content. Previously proven obsolete-by-event-oracle (counts moved by the provider-layer growth);
preserved unmodified, not re-frozen, not counted green. H12 sealed-pin 10-node RED set: recorded,
not fixed, no re-freeze.

## 7. Repair `--prefix` exit 2 — recorded gap, NOT a product pass

`repair-harness --prefix` exits 2 with "edit 6 post-repair text not found": the prefix
reconstruction anchors #6/#7 encode the pre-Map Set text, so the frozen diagnostic cannot apply to
the Map-owner source. This is a stale-anchor diagnostic limitation, not a product failure. The old
frozen diagnostic stays sealed; a current-version prefix harness is only worth building if the
prefix path is re-qualified later. Recorded as a gap; no green claimed.

## 8. Structural 48P/2F disposition and exact test-update packet

The 2 failures are the two tests whose pins encode the pre-patch Set shape. Custody finding:
`tests/test_management_option_b_providers.py` is **untracked** (`??`, absent from HEAD; HEAD has no
marker at all — HEAD app.js is 185,789 B with no `providerOperationAbandoned`). So these are NEW
uncommitted slice tests with stale implementation-shape pins, NOT canonical frozen back-end oracles.
All behavior gates in both tests still hold; only the 4 source-text expectations are stale.

**Packet — `tests/test_management_option_b_providers.py` (do not apply until replayed):**

1. Lines 205–206, `test_provider_operation_guards_pending_uncertain_and_closed_view` — late-branch
   owner-match pin. Replace `.has(row.id)` expectation with the owner-scoped expectation:
   ```python
   assert ("if ((view !== providerViewEpoch || providerOperationAbandoned.get(row.id) === owner) && capability === session\n"
           "        && providerOperationOwner.get(row.id) === owner) {") in operation
   ```
   (matches source line 901–902 exactly).
2. Line 422, `test_residual_r2_pending_switch_marks_abandonment_and_reconciles_once` — declaration pin:
   ```python
   assert "const providerOperationAbandoned = new Map();" in js
   ```
3. Line 427, same test — mark-site pin:
   ```python
   assert "providerOperationAbandoned.set(previous.id, providerOperationOwner.get(previous.id));" in select
   ```
   (source line 758; preserves the "marks with the exact owner token" behavior gate).
4. Line 431, same test — consume-site pin:
   ```python
   assert "providerOperationAbandoned.get(row.id) === owner" in operation
   ```
   (source lines 901/940; the late branch still fires on the mark, owner-scoped).

Surviving pins needing no change: line 432 `providerOperationAbandoned.delete(row.id);` (source
884/903/941), line 434 `providerOperationAbandoned.clear();` (source 247), line 393 Map declaration
pin in `test_repair_state_and_sign_out_cover_the_new_owner_tracking` (already Map-shaped), line 396
sign-out clear. Optional (not required): one new pin for the issue-time supersession
`providerOperationAbandoned.delete(row.id);` inside `providerOperation` before the owner set, if a
structural gate for supersession is wanted; the 40-gate harness already gates it behaviorally (O-3).

Required before commit: apply the 4 replacements, replay both structural tests to green (expected
50 passed across the two files, guard `[]`), and replay the 40-gate harness (still 40/40). Until
then these 2 nodes are recorded as stale-pin failures, not behavior regressions.

## 9. Holds and limitations (unchanged)

- H9: in-browser qualification remains absolute; this is a source-only review.
- H12: sealed-pin 10-node RED set recorded, not fixed, no re-freeze.
- Pre-patch `31ECD5CA…` byte-exact reconstruction unachievable (prior recorded limitation).
- Deployment/live holds and native-method authority unchanged; no deployment, live VPN operation or
  release publication taken or implied.

## 10. Evidence index

`evidence/option-b-providers-final-independent-marker-retest-20261214/`:
- `marker-owner-harness-red-replay.txt` — RED 33/40 on frozen pre-patch copy
- `marker-owner-harness-green-replay.txt` — GREEN 40/40 on patched source
- `prior-oracle-defect-presence-fails.txt` — 39-event oracle unmodified, 36/39, 3 defect-presence fails
- `event-local-oracle-event-h-20261214.js` / `event-local-oracle-event-h-run.txt` — NEW Event H gate, 16/16
- `event-local-oracle-event-h-red-frozen-run.txt` — Event H on frozen copy, 13/16 (3 defect-class fails)
- `residual-harness-run.txt`, `repair-harness-green-run.txt`, `repair-harness-prefix-stale-anchor-run.txt`
- `workspace-harness-run.txt`, `workspace-repair-harness-green-run.txt`
- `frozen-providers-harness-run.txt` — 58/60, same two old cumulative failures, harness unmodified
- `structural-contracts-run.txt` — 48P/2F, exact 2 failing nodes
- `visual-contract-run.txt` — 16 passed

Smallest remaining test maintenance: the §8 packet (4 assertions in 1 untracked file) + replay.
No other edits required.