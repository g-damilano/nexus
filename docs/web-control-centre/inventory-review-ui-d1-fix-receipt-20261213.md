# Inventory change-review UI — D1 minimal fix receipt — 2026-12-13

Bounded correction slice under the slice owner's inventory-static ownership
(released solely for this minimal fix; freeze-and-return follows). Uncommitted
(no staging, commit, push, browser, container, server, network or credential
actions). Backend/auth/bootstrap owned by the auth worker and NOT touched. The
pre-existing late-401 behavior is untouched (auth batch owns it). No broader UI
changes, no extra polish.

## Defect (independently reproduced — D1)

Per `docs/web-control-centre/inventory-review-ui-independent-20261213.md`
phase K: under the backend's own 64 KiB overflow fallback
(`detail_truncated: true`, `changes: []`, truthful non-zero counts), the UI
rendered the false empty-state claim "No added, missing or changed endpoints
in this comparison" beside the rendered counts (`app.js` line 1742 region,
empty condition `if (!result.changes.length)`). A second path had the same
defect: `impact_truncated: true` with empty changes also produced the empty
claim.

## Fix (source, minimal)

Only the relevant empty-state condition in `renderInventoryReview` was changed,
in `src/nexus/management/static/app.js` (plus the byte-identical mirror
`nexus/management/static/app.js`):

- The no-change claim now requires a **complete, untruncated report with every
  change class at zero** (`added/missing/changed_profile/changed_status/
  changed_dependencies/changed_reasons` all 0) AND `changes` empty AND
  `detail_truncated` false AND `impact_truncated` false.
- `detail_truncated` with empty rows renders an explicit
  "Per-endpoint detail is unavailable for this truncated report; the counts
  above are the only comparison evidence. No claim is made that no changes
  occurred." — never "no changes", with truthful counts still rendered.
- Truncated impact (any truncation flag) with no rows renders a
  no-claim line ("impact detail is capped. No claim is made that no changes
  occurred.") — no false zero claim.
- A fresh, complete, untruncated all-zero report still renders the honest
  original no-change sentence (true negative preserved).

Nothing else changed: `index.html` untouched (hash unchanged), no backend,
auth, shared-`api()` or late-401 changes, no vocabulary or label churn.

## Red → green evidence (exact, in owned prefix `docs/web-control-centre/evidence/inventory-review-ui-20261213/`)

New source-owned regression harness `inventory-review-d1-regression-harness.js`
(full-app NodeVM, real registered listeners, stub DOM, offline, exact committed
backend schema — the actual `inventory_review.py` 64 KiB overflow shape):

- **RED** against pre-fix source: exit 1 — `R1-no-empty-claim-under-detail-truncation`
  and `R2-no-empty-claim-under-impact-truncation` DEFECT (false empty claim
  rendered beside "Added: 3 · Missing: 1" / capped impact), R3/R4 already pass.
  Captured: `d1-regression-red-output.txt`, `RED-EXIT=1` in `d1-regression-exits.txt`.
- **GREEN** after fix: **7 checks, 0 defects, exit 0** on src and mirror.
  R1: no empty claim, truthful counts, cap notice, explicit
  detail-unavailable line. R2: no empty claim under impact truncation.
  R3: honest empty claim still present for complete untruncated zero.
  R4: per-row rendering intact (ep-gone missing row, refs "unknown",
  connectivity unverified).
  Captured: `d1-regression-green-output-src.txt`,
  `d1-regression-green-output-mirror.txt`, `GREEN-SRC-EXIT=0`,
  `GREEN-MIRROR-EXIT=0`.

Unchanged harness reruns (files byte-for-byte untouched, hashes verified):

- Reviewer (independent) harness `inventory-review-independent-harness.js`
  (`1DD8AE46…DAD9B4`): **33 checks, 0 defects, exit 0** on src and mirror
  (`reviewer-harness-rerun-output-*.txt`). D1's own reproduction check is now
  satisfied by the fix; the reviewer record itself was not edited.
- Producer harness `inventory-review-functional-harness.js`
  (`C1197477…73D88C`, unchanged from prior slice): **35 checks, 0 defects,
  exit 0** on src and mirror (`producer-harness-rerun-output-*.txt`).
- Static contract suite (material app change ⇒ rerun):
  `python -B -P scripts/safe_pytest.py -q --tb=short -o addopts= -p
  pytest_asyncio.plugin -p zt_real_loguru -p scripts.egress_diagnostic_
  test_cleanup tests/test_inventory_review_ui_contract.py
  tests/test_runtime_log_ui_contract.py tests/test_management_batch_import_ui.py`
  with `PYTHONPATH=H:\nexus-fullsuite-wt;H:\nexus-wcc-v01`, Python 3.12.10:
  **41 passed, exit 0, offline guard blocked events `[]`**
  (`pytest-rerun-output.txt`, `PYTEST-RERUN-EXIT=0`).

All exits recorded in `d1-regression-exits.txt`. Node v24.22.3. The 7 frozen
H12 hashes were not rerun, per standing directive. Independent old records
(`inventory-review-ui-independent-20261213.md`, its evidence dir) preserved
byte-for-byte; prior producer evidence preserved.

## Frozen source custody (new hashes, computed after fix)

- `src/nexus/management/static/app.js` = `4E530EF353EC3BA3423D64835E0BE446BE12613BF1DA380E966C53765C4E4279`
- `nexus/management/static/app.js` = `4E530EF353EC3BA3423D64835E0BE446BE12613BF1DA380E966C53765C4E4279` (mirror byte-equal)
- `src/nexus/management/static/index.html` = `36D087B70886CE4677345F55E8613D63A58AFD7A4C272C2FD7DDA62F8641D3A1` (unchanged by this fix)
- `nexus/management/static/index.html` = `36D087B70886CE4677345F55E8613D63A58AFD7A4C272C2FD7DDA62F8641D3A1` (mirror byte-equal)
- `tests/test_inventory_review_ui_contract.py` = `51C3C541D7450539BB1226DF13E0F7865C50E897A8AB222135B8A3AFC5304897` (unchanged by this fix)
- regression harness `inventory-review-d1-regression-harness.js` = `8F16F1C5F87748491FC66B44B6C85CD79499E15E4F6D5FA9B5E230E9D7F58563`

Superseded intermediate app.js hash from the prior receipt
(`830921964…7523`) is legitimately replaced by this fix; prior receipts and
evidence captures preserved unedited. No commit made.

## D1 closed — status

**CLOSED** at source/offline level: the false empty-state claim is impossible
under `detail_truncated` (any counts) and under any truncation flag; a truthful
"detail unavailable" line replaces it; complete untruncated zero still earns
the honest no-change claim; row rendering unaffected. Installed-app replay and
H9 viewer qualification remain as previously stated (pending / STOPPED) and are
not claimed by this slice. Inventory-static ownership is now frozen and
returned to the release coordinator for this minimal fix only.