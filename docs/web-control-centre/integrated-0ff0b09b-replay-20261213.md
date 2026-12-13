# Integrated full-suite replay at committed HEAD 0ff0b09b — receipt (2026-12-13)

**Verdict: DONE — one fresh exact-HEAD full offline integration replay; RED with the exact
retained 7-node AMBIGUOUS-H12 family; zero new failures; zero disappeared failures.**
No acceptance of H12/Q01/G17, no full-green claim, no fix/refreeze attempt.

## 1. Identity and isolation

- HEAD `0ff0b09bfcd2a4ec542b22e24e47a794e1be89fc`, branch `feature/web-control-centre-v01` — both verified.
- Fresh detached worktree at the exact commit: `C:\Users\giaco\AppData\Local\Temp\opencode\nexus-integrated-0ff0b09b-20261213`
  (`git worktree add --detach`; standard metadata creation only). No existing worktree reused; the primary
  checkout was not modified, stashed or disturbed. The primary carries 9 untracked native-replace paths from a
  concurrent worker (incl. an untracked test file); the isolated worktree contains only the committed tree, so
  none of that can enter collection.
- Primary verified unchanged after the run: same HEAD, tracked-clean, same 9 untracked paths,
  `scripts/safe_pytest.py` SHA-256 identical (`4a462e01…84ad`).

## 2. Baseline resolution (exact receipt, not inference)

- The coordinator's **7F/4715P/8skip/4deselected** resolves to
  `password-first-management-tests-fullsuite-receipt-20261213.md` (tracked at HEAD, committed in `a97f0b5f`):
  *7 failed, 4715 passed, 8 skipped, 4 deselected, 8 warnings in 233.82s*; collected population 4734.
  Its raw private capture (`fullsuite-password-first-after-20261213.txt`, SHA-256 `BD4CD53A…EF8`) was
  re-verified this session; the 7 FAILED node ids were extracted from the raw capture itself.
  **Caveat recorded:** that replay ran on an uncommitted tree (HEAD `945d80bc` + 48 modified + 18 untracked),
  so it is the nearest exact receipt, not a clean-commit baseline.
- **7F/4466P** (commit `274ae19a`, dispatch `0eade752`, collected 4485) is the historical comparator; same
  7-node family.
- `password-first-source-custody-20261213.md` had recorded the "7F4715P producer floor" reference as
  unresolved *at that time*; the receipt file itself exists and is committed — the unresolved part is
  producer attribution, which this replay does not assign.
- Population facts: `a97f0b5f..HEAD` touches **no `tests/*.py`** (only 3 new `.ps1` installer scripts and
  docs), so the pytest collection at HEAD equals that at `a97f0b5f`.

## 3. Method (established invocation, executed once)

- Interpreter: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`, Python 3.12.10;
  pytest 9.2.0, pytest-asyncio 1.5.0, loguru 0.8.0, aiohttp 3.14.5, cryptography 51.0.1 — the same local
  interpreter the exact baseline receipt used (its recorded cryptography version was not stated; noted).
  The campaign-pinned `J:\GitHub\nexus\.venv` interpreter exists again (3.12.10, cryptography 51.0.0); not used.
- Real-loguru plugin `zt_real_loguru` at `H:\nexus-fullsuite-wt\zt_real_loguru.py`, SHA-256
  `c56915f7…9934` — matches the post-SAR campaign pin; no copy/substitute.
- Harness `scripts/safe_pytest.py` (committed bytes; hash above), packaged `<repo>/src/nexus` imports,
  offline audit guard active. Guard self-check **PASS** (exit 0). Environment `PYTHONIOENCODING=utf-8`,
  `PYTHONPATH=H:\nexus-fullsuite-wt;<worktree>`, approved OpenCode TEMP/TMP.
- **Deviation, recorded not hidden:** the full-run invocation received a placeholder `LOGR_FACTS` path
  (the freshly provisioned path from `scripts.management_replay_preformat_provision.provision_logr_facts()`
  was set in the collect-preflight shell, not re-provisioned for the full-run shell). The frozen preformat
  node passed and the failed set was unaffected. No second full run was performed to "correct" it.
- Guard preflight, then one collect-only readiness check (**4735/4739 collected, 4 deselected**, guard `[]`),
  then **exactly one** full run:

```text
python -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests
```

  No arbitrary deselection, no oracle/pin change, no skip waiver, no live tests. The four canonical
  exclusions are unchanged (observability metrics server, runtime upstream proxy, two OpenVPN spawn probes).

## 4. Actual result

**7 failed / 4720 passed / 8 skipped / 4 deselected**, 8 warnings, pytest 276.46s; **native exit 1**;
guard blocked events `[]`; "Packaged imports: <repo>/src/nexus; offline guard active".
Best-effort tempdir cleanup incomplete (PermissionError) — same known note as prior receipts; exit code
reflects the pytest result. Not PASS.

### Floor comparison — zero new failures

The failed-node set is **exactly equal** (node-id set equality after prefix normalization) to the known
7-node AMBIGUOUS-H12 pin-drift floor, in both the exact baseline receipt and its raw capture:

1. `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]`
2. `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]`
3. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]`
4. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]`
5. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]`
6. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]`
7. `tests/test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`

New failures: **0**. Disappeared failures: **0**. All 7 remain the static-asset sealed-pin HOLD family
(expected sealed-pin drift, not new breakage). No fix, refreeze or weakening attempted (H12).

### Population delta (honest, attributed as far as verifiable)

Collected 4739 vs baseline-receipt 4734 (**+5**); the entire delta is on the passed side (4715→4720);
failed/skipped/deselected unchanged. The delta lies between the lost uncommitted replay tree and committed
`a97f0b5f` (pytest `.py` delta `a97f0b5f..HEAD` is empty), so per-test attribution is **UNKNOWN**; the three
newly committed test files collect 81 tests at HEAD and were plausibly already present in the replay tree,
so they do not by themselves explain +5. No harness or exclusion change accounts for it.

## 5. Side effects and privacy

- The isolated worktree finished **git-clean**: no tracked logs or generated files were modified by the tests
  there; test-generated state remained inside the harness's isolated tempdirs and the approved OpenCode temp.
- Private artifacts (paths + hashes only, never published): full-run capture
  `fedff9fa…a8ef`, collect capture `54e637f0…81da`, isolated tempdirs `nexus-offline-y_n739qr/` and
  `nexus-offline-pbve3cfc/`. No credentials, raw private output or producer logs are published.
- Writes by this replay: only this receipt and `evidence/integrated-0ff0b09b-replay-20261213/`. No source/test/
  status/register edits, no stage/commit/push/merge, no network/Docker/SSH/browser/live/service actions, no
  modification of the primary checkout or its concurrent-work files.

## 6. Gates and frontier

- **H12** (7 AMBIGUOUS static-asset failures): remains HOLD; untouched.
- **Q01/G17** integrated full acceptance: remains HOLD — this is one regression signal at one commit, not
  acceptance; no installed/human/live/native qualification claimed.
- The replay is bound to committed `0ff0b09b`; it does not certify the concurrent uncommitted native-replace
  work in the primary checkout.

## 7. Versioned correction (appended 2026-12-13) — LOGR_FACTS placeholder qualification

Bounded follow-up to the section-3 deviation. **No full-suite rerun** (the 4739 population was not repeated);
the original RED result above stands unchanged.

- **Exact consumer:** `tests/test_independent_preformat.py::test_foreign_exception_no_additional_format_callbacks`
  is the only runtime consumer of `LOGR_FACTS` (grep over `tests/` and `src/nexus`: zero other consumers;
  `tests/test_management_replay_preformat_provision.py` tests the provisioner *functions* in-process only).
  The test's own fixture writes synthetic facts JSON to the env path (line 53) and then asserts real callback
  counts (line 54); the file contains no skip/xfail markers.
- **Full-run pass was genuine, not skip/fallback/noop:** the placeholder path
  (`nexus-logr-facts-izbudgo-placeholder`) exists, was written at 22:38:48 — inside the full-run window —
  SHA-256 `497d4f8d…8cbab` (contents private), and the node is absent from the failed set.
- **Targeted qualification (ONE node, same shell, correct provisioning):** fresh `LOGR_FACTS` from the existing
  qualified provisioner `scripts.management_replay_preformat_provision.provision_logr_facts()`, pinned real-loguru
  plugin (`c56915f7…9934`), guard/imports lines printed. Result: **1 passed in 0.11s, native exit 0, guard `[]`**;
  the provisioned facts file was written by the test and its SHA-256 is **identical** to the placeholder-run file —
  byte-equal deterministic facts payload under both environments.
- **Why the failed-set comparison is unaffected:** the 7 failed nodes do not read `LOGR_FACTS`; the placeholder
  write succeeded in-run, so no path-binding error could alter outcomes; the sole consumer passed identically.
- **Explicit deviation status:** the **full campaign still deviated** — that single full run's environment carried
  the placeholder path instead of provisioner output. This focused correction qualifies the node's genuineness
  only; it does not retroactively canonicalize the full-run environment, and **no whole-suite equivalence or
  full-green claim** is made. Equivalence of the 4739 population remains unqualified.
- Evidence: `evidence/integrated-0ff0b09b-replay-20261213/targeted-logr-facts-qualification.json`.

## Evidence index (`docs/web-control-centre/evidence/integrated-0ff0b09b-replay-20261213/`)

- `run-record.json` — identity, isolation, interpreter/plugins/harness hashes, environment, guard/collect/
  full-run commands, exits, counts, deviations.
- `failed-nodeids.txt` — the 7 normalized failed node ids.
- `baseline-comparison.json` — exact baseline resolution, raw-capture verification, set-equality result,
  population-delta attribution.
- `guard-and-summary.txt` — guard self-check and verbatim harness summary lines.
- `post-run-state.txt` — worktree/primary state, private artifact paths and hashes.
- `targeted-logr-facts-qualification.json` — versioned correction: consumer identification, genuine-pass
  evidence, targeted 1-node qualification, deviation status (section 7).