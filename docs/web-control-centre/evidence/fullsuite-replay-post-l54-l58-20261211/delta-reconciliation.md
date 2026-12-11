# Delta reconciliation — L58 post-L54 full-suite replay (2026-12-11)

Range: `bd7145e9` (L44 full-suite baseline) → `3922ed75` (L58 replay pin). 17 commits,
verified via `git log bd7145e9..3922ed75 --name-status`. No number forced; every delta
attributed per commit below.

## 1. Commit classification (docs-only vs source)

| Commit | Class | Paths touched | Test-node impact |
|---|---|---|---|
| `8594e387` | docs | `docs/web-control-centre/CURRENT-STATUS.md` | none |
| `ae2fb7c3` | docs | L44 receipt + evidence dir | none |
| `9ada5bf1` | docs | CURRENT-STATUS, remaining-slice-ledger | none |
| `a8b2d9a5` | docs | H12 reconciliation memo | none |
| `0ba68447` | docs | CURRENT-STATUS | none |
| `90f56d3f` | docs | CURRENT-STATUS | none |
| `62b8b9fb` | docs | L46 receipt + evidence | none |
| `8df48353` | docs | L48 receipt + evidence | none |
| `1dce9509` | docs | L50 readiness memo | none |
| `5a46ed34` | docs | CURRENT-STATUS | none |
| `f5ddc4f7` | docs | L45 receipt + evidence | none |
| `6bddbd4a` | docs | CURRENT-STATUS | none |
| `aac83d22` | docs | L53r memo | none |
| `4fa73187` | docs | L47c receipt + evidence | none |
| `4fdb39ef` | docs | CURRENT-STATUS, ledger | none |
| `6a298389` | docs | L52c receipt + evidence | none |
| `3922ed75` | **source (L54)** | `src/nexus/management/static/index.html` (M, 1 line: `tabindex=-1` on `#main`), `nexus/management/static/index.html` (M, mirror parity), `tests/test_management_visual_contract.py` (+4 lines) | **none added**: `git diff bd7145e9..3922ed75 -- tests/test_management_visual_contract.py` shows no `def test_` or `parametrize` additions (verified by pattern scan; the +4 lines extend existing test bodies). Collected node count for the file unchanged at 15 (observed via `--collect-only` diagnostic, guard clean). |

16 of 17 commits are docs-only (all paths under `docs/web-control-centre/`). The single
source commit `3922ed75` changes one HTML attribute in the packaged asset + its mirror and
extends an existing test file without adding test functions.

## 2. Totals comparison (verbatim summary lines)

| Run | Pin | Summary line (verbatim) | Exit |
|---|---|---|---|
| L44 (2026-12-10) | `bd7145e9` | `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 91.38s (0:01:31)` | 1 |
| L55 Run B (landed, receipt `installed-regression-q01-l55-receipt-20261211.md`, receipt commit `e17721d8`) | `4fa73187` (pre-change) | `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 89.12s (0:01:29)` | 1 |
| **L58 (this run)** | `3922ed75` (post-L54) | `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 92.00s (0:01:32)` | 1 |

- **Totals identical across all three runs** (3850/7/8/4, 6 warnings). Expected: the only
  source change since L44 (`3922ed75`) adds no test functions and changes no collection
  count; the 16 docs commits cannot affect the population. Elapsed-time differences are
  environmental (concurrent lane contention observed).
- L55 note: its receipt had landed by the time this reconciliation was finalized
  (`e17721d8`); figures cited from the committed receipt and the orchestrator disclosure,
  not from L55's evidence dir mid-flight.

## 3. Floor check — failed node IDs (verbatim, L44 vs L58)

Extraction: lines 237–243 of each `full-suite-stdout.txt`; worktree-root prefix normalized
(`H:\nexus-fullsuite-l44-wt\` vs `H:\nexus-l58-wt\`); compared with `Compare-Object` —
**exact set equality, same order, 7/7 verbatim**:

1. `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]`
2. `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]`
3. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]`
4. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]`
5. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]`
6. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]`
7. `tests\test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`

- **ZERO new failures.** The L54 one-line asset change (`tabindex=-1` on `#main`, src + mirror)
  did not alter the failure set: the 7 known AMBIGUOUS-H12 pin-drift nodes failed identically
  before and after, and no previously-passing node flipped.
- The 7 failures remain **OPEN / known-HOLD (AMBIGUOUS-H12 floor)**. Nothing here resolves them.

## 4. Delta attribution summary

- Failed: 7 → 7 (Δ0; same 7 node IDs verbatim).
- Passed: 3850 → 3850 (Δ0; no test functions added by any of the 17 commits).
- Skipped: 8 → 8; deselected: 4 → 4 (the 4 = NETWORK_TESTS in safe_pytest.py, unchanged);
  warnings: 6 → 6.
- No residual: every count is fully explained by the commit classification above.