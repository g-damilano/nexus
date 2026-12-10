# H12 Attribution Reconciliation — the 7 Known-HOLD Full-Suite Failures

Lane L49 (EXPLORE) · 2026-12-10 · branch `feature/web-control-centre-v01`
HEAD pin at memo time: `9ada5bf1301d09f95639bd0941fc9ccb9c24e2cb` (working tree clean).
The L44 full-suite replay itself ran at replay pin `bd7145e9d8138a2ff80062632282f65cbd36800f`
and landed at `ae2fb7c345ba69417506a6c63bec2cdb3aed25ec`
(`fullsuite-replay-post-l43-receipt-20261210.md`).

Scope: attribution reconciliation only. No code, tests, receipts, sealed evidence,
the acceptance register, or the blocker-report draft were modified. This memo is the
sole write of this lane.

## 1. The exact 7-node set (verbatim)

From `docs/web-control-centre/evidence/fullsuite-replay-post-l43-20261210/full-suite-stdout.txt`
lines 237–243 (verbatim FAILED lines; node IDs carry worktree-absolute backslash paths).
Normalized worktree-relative form per receipt §3.3 (lines 70–76):

1. `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]`
2. `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]`
3. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]`
4. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]`
5. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]`
6. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]`
7. `tests\test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`

Summary line (stdout line 244, verbatim): `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 91.38s (0:01:31)`;
line 245: `Offline guard blocked events: []` (clean). Receipt §3.3 line 79 confirms these 7 are
exactly the 7 known-HOLD AMBIGUOUS nodes and closes no HOLD gate.

## 2. Two attribution axes — both count the same 7 nodes

### Axis A — by test file

| File | Count | Nodes |
|---|---|---|
| `tests/test_management_a02_projection.py` | ×2 | #1, #2 (`test_only_reviewed_workspace_delta_is_projected[app.js]`, `[index.html]`) |
| `tests/test_management_batch_composition.py` | ×5 | #3–#6 (`test_exact_both_parent_projections` × 4 params) + #7 (`test_all_94_composed_package_members_and_mirrors_are_closed`) |

The 94-file inventory test physically lives in `tests/test_management_batch_composition.py`
(defined at line 62 of that file; its failing assertion is at line 117 — confirmed by stdout
lines 207–220 and the L03 diagnostic record). So "batch composition ×5" is arithmetically
correct **as a file-based count**, because it folds Group 3's inventory test into the file.

### Axis B — by L17 disposition group (sealed memo `pin-drift-disposition-20261209.md`)

| L17 group | Count | Proof artifact | Memo citation |
|---|---|---|---|
| Group 1 — A02 projection hash tests | ×2 (#1, #2) | `evidence/a02-integration-v1/projection.json` | §Group 1, lines 37–48 |
| Group 2 — batch composition parent/merged projections | ×4 (#3–#6) | `evidence/ui-i-composition-v1/projection.json` | §Group 2, lines 50–62 |
| Group 3 — 94-file composed-package inventory | ×1 (#7) | four-artifact sha256-chained inventory-extension chain | §Group 3, lines 64–95 |

(Group 4, the container host-binding literal, is (a) PIN-REFRESH-SAFE and not part of the 7;
it was refreshed at L21 per CURRENT-STATUS.) The L17 summary ruling table (lines 123–132)
labels rows #3–#7 all `batch_composition` and rules all seven (c) AMBIGUOUS.

Both axes sum to 7: 2 + 5 = 2 + 4 + 1. The two wordings in circulation are the same
seven nodes counted on different axes, not two different failure sets.

## 3. Verdict on the wording in the blocker draft

The draft H12 row (`blocker-report-draft-20261210.md` line 62) reads:
"L17 Groups 1–3 pin drift — the 7 AMBIGUOUS full-suite failures (A02 projection ×2,
batch composition ×4, 94-file inventory ×1)".

- This is the **group-based** wording, matching the sealed L17 memo's Groups 1–3,
  the ledger row (`remaining-slice-ledger-20261209.md` line 60), and CURRENT-STATUS
  line 799. Its arithmetic is **correct** and requires no correction of counts.
- The competing "batch composition ×5" wording (CURRENT-STATUS lines 1635–1639 quotes it
  as an "earlier record" framing, naming no source) is also **arithmetically correct**
  on the file axis. Grep of `docs/web-control-centre` finds no record containing the
  literal phrase "batch composition ×5"; the closest verified file-based-5 sources are:
  - `regression-verification-20261209-v1.md` lines 61–64: "5 × `test_management_batch_composition.py`
    projection/dict tests" (file-based grouping within the 9-failure attribution);
  - `ux-l03-requalification-20261209.md` lines 109–115 and 145: exactly those 5 FAILED IDs
    in that file, in the batch-import-scoped replay at pin `101638e6` ("5 failed / 170 passed").
- Ruled out as sources of the ×5 wording: the L41 receipt (`integration-baseline-receipt-20261210.md`
  lines 94–100) lists all seven nodes individually with no ×5 grouping.
- The only genuine defect found is **axis ambiguity**: neither wording states which axis it
  counts on, so "×4 + ×1" and "×5" look like a contradiction when they are not.

## 4. Paste-ready corrected H12 wording

> H12 | L17 Groups 1–3 pin drift — the 7 AMBIGUOUS full-suite failures: A02 projection ×2
> (Group 1), batch composition parent/merged projections ×4 (Group 2), 94-file inventory ×1
> (Group 3). All 7 physically live in two test files: `test_management_a02_projection.py` ×2
> and `test_management_batch_composition.py` ×5 (the inventory test resides in that file).
> Requires versioned sealed-evidence re-freeze authorization (a02-integration-v2,
> ui-i-composition-v2, inventory-extension-v3). Sealed artifacts never edited in place,
> oracle never weakened.

## 5. Observation vs inference

**Observations (directly verified against files):**
- The verbatim 7-node list and summary/guard lines above (stdout evidence lines 237–245).
- Group definitions, proofs and AMBIGUOUS rulings in the sealed L17 memo at the cited lines.
- The draft/ledger/CURRENT-STATUS wording quoted above at the cited lines.
- `test_all_94_composed_package_members_and_mirrors_are_closed` is defined at
  `tests/test_management_batch_composition.py:62` and fails at line 117 (stdout lines 207–220).
- No record under `docs/web-control-centre` contains the literal string "batch composition ×5".

**Inferences (clearly labeled):**
- The provenance of the "×5" framing cannot be pinned to a single named record; the two
  file-based-5 sources above are the closest verified matches. Asserting a definitive source
  would be unproven.
- The confusion likely originates from the L17 summary ruling table (line 131) labeling row #7
  "batch_composition 94-file inventory" — a file-based label inside an otherwise group-based
  table — which downstream wordings then mixed across axes. This is inference, not recorded fact.

## 6. Honest side-note: L17 memo naming slip (sealed, not edited)

`pin-drift-disposition-20261209.md` line 66 names node #7 as
`test_all_94_composed_package_members_and_are_closed` — omitting "mirrors". The actual test
name (test file line 62; stdout line 243; L44 receipt line 76; L41 receipt line 100) is
`test_all_94_composed_package_members_and_mirrors_are_closed`. The memo is a sealed record and
was not edited; the slip is noted here for the orchestrator's awareness only.

## 7. Citations

- `docs/web-control-centre/evidence/fullsuite-replay-post-l43-20261210/full-suite-stdout.txt` lines 237–245
- `docs/web-control-centre/fullsuite-replay-post-l43-receipt-20261210.md` §3.3 lines 68–79
- `docs/web-control-centre/pin-drift-disposition-20261209.md` lines 37–48, 50–62, 64–95, 123–132
- `docs/web-control-centre/full-suite-replay-post-l22-20261209.md` lines 64–70 (in-set classification, pin `896b1c0c`)
- `docs/web-control-centre/integration-baseline-receipt-20261210.md` lines 94–100 (L41 per-node list)
- `docs/web-control-centre/regression-verification-20261209-v1.md` lines 56–64 (file-based 5)
- `docs/web-control-centre/ux-l03-requalification-20261209.md` lines 109–115, 135, 145 (batch-import replay at `101638e6`)
- `docs/web-control-centre/remaining-slice-ledger-20261209.md` line 60 (H12 row)
- `docs/web-control-centre/CURRENT-STATUS.md` lines 795–804, 1635–1643
- `tests/test_management_a02_projection.py` lines 56–58; `tests/test_management_batch_composition.py` lines 40–46, 62, 117
- Blocker draft: `C:\Users\giaco\AppData\Local\Temp\opencode\blocker-report-draft-20261210.md` line 62 (not edited)
