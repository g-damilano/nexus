# Delta reconciliation — L81 floor (`195ef60d`) → L99 replay pin (`d27acafb`)

| Run | Pin | failed | passed | skipped | deselected |
|---|---|---|---|---|---|
| L81 (floor) | `195ef60d` | 7 | 4008 | 8 | 4 |
| **L99 (this run)** | `d27acafb` | 7 | **4009** | 8 | 4 |

- **Δpassed = +1 — fully attributed; residual 0.** The dispatch expected exactly 4009
  (4008 + c81249e9's +1); the fresh replay shows exactly 4009.
  * `c81249e9` test(topology): adds exactly ONE new test function —
    `test_module_has_no_dynamic_import_or_code_execution_vectors` in
    `tests/test_management_topology_preflight.py` (verified independently: the commit's
    diff adds a single `def test_` line; the commit message records 77 passed = 76+1 for
    that file's population).
  * `846937d2` fix(ND-03): declaration-only — updates ONE pre-existing assertion value in
    `tests/test_management_deployment_transaction.py` (retry_semantics) and the matching
    declaration in `scripts/management_deployment_transaction.py`. No test count change
    (verified: the test-file diff changes only the asserted string, no `def test_` delta).
- Population-surface check: `git diff --stat 195ef60d..d27acafb -- tests src scripts`
  lists exactly 3 files (the two test files above + the scripts declaration).
  `pyproject.toml`, `conftest.py`, `tests/conftest.py` have an EMPTY diff over the range.
  `git log --oneline 195ef60d..d27acafb -- tests scripts` lists exactly the two commits
  above. The range contains 32 commits total; all others are docs-only.
- Δfailed = 0, Δskipped = 0, Δdeselected = 0.
- Failure-set comparison: IDENTICAL-SET, 7/7 against the L81 recorded floor names
  (`failure-name-comparison.txt`; A02 projection ×2, batch composition ×4, 94-file
  inventory ×1 — the AMBIGUOUS-H12 pin-drift set). No new failures, no disappeared names.
- Warnings count unchanged (6), matching L81.