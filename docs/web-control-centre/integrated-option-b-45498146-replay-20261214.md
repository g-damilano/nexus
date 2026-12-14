# Integrated full-suite replay at committed HEAD 45498146 — receipt (2026-12-14)

**Verdict: DONE — one fresh exact-HEAD full offline integration replay; RED with the exact
10-node AMBIGUOUS-H12 retained set (prior 7 sealed-pin nodes + 3 explicitly recorded style.css
drift nodes); zero new failures vs that baseline; zero disappeared failures. The prior run's
`LOGR_FACTS` placeholder deviation is corrected here: facts were provisioned by the qualified
provisioner in the SAME shell as the full run.** No acceptance of H12/Q01/G17, no full-green
claim, no fix/refreeze attempt.

## 1. Identity and isolation

- HEAD `454981460c59b704e1563e039a849065f0b63ba2`, branch `feature/web-control-centre-v01` — verified
  before and after the run. Commits under replay: `f07d1bfe` (Option B workspace), `a81bb29b`
  (providers workspace), `45498146` (scope display separation).
- Fresh detached worktree at the exact commit: `C:\Users\giaco\AppData\Local\Temp\opencode\nexus-integrated-45498146-20261214`
  (`git worktree add --detach`; standard metadata only). No existing worktree reused or modified.
- Primary checkout parked and untouched: same HEAD, tracked-clean, same 10 untracked paths
  (the 22 parked native-replace files inside those paths, incl. `probe-debug.js`); post-run
  `scripts/safe_pytest.py` hash identical (`4a462e01…84ad`). The untracked native-replace test
  (`tests/test_management_option_b…` sibling `test_management_native_replace_transaction.py`) is
  NOT present in the isolated worktree and cannot enter collection.
- Static-member identity at HEAD (src trees; mirror pairs byte-equal): app.js `05C4206A…`,
  index.html `E08008FC…`, style.css `8E653835…` — matching the custody values recorded in the
  2026-12-14 status folds.

## 2. Baseline resolution (exact receipts, not inference)

- Nearest exact full-suite receipt: `integrated-0ff0b09b-replay-20261213.md` — **7F/4720P/8skip/4deselected**
  at clean committed `0ff0b09b`, collected 4739, guard `[]`. That replay itself was clean-commit; its
  older 7F/4715P comparator (receipt `password-first-management-tests-fullsuite-receipt-20261213.md`)
  carries the dirty-tree caveat (HEAD `945d80bc` + 48 modified + 18 untracked) — retained as historical only.
- 10-node baseline: the AMBIGUOUS-H12 family stands at 10 nodes since the Option B workspace build —
  the 7 baseline sealed-pin nodes **plus 3 explicitly recorded style.css drift nodes**
  (`a02[style.css]`, `parent[style.css]`, `batch[style.css]`), per
  `option-b-workspace-independent-retest-20261214.md` §2 and CURRENT-STATUS 2026-12-14 entries
  ("10-node family stands", "H12 family 10F/53P stays RED"). Comparison is by **actual node-id set**,
  not by "no new failures vs 7".

## 3. Method (established invocation, executed once)

- Interpreter `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`, Python 3.12.10;
  observed stack: pytest 9.2.0, pytest-asyncio 1.5.0, loguru 0.8.0, aiohttp 3.14.5,
  cryptography 51.0.1 — same interpreter as the `0ff0b09b` receipt.
- Real-loguru plugin `zt_real_loguru` at `H:\nexus-fullsuite-wt\zt_real_loguru.py`, SHA-256
  `c56915f7…9934` — matches the campaign pin; preflight import check confirmed the plugin loads
  from that qualified path and resolves **real** loguru 0.8.0 from site-packages (the
  `tests/__init__.py` dummy becomes a no-op). No copy/substitute, no dummy-loguru collection path.
- Guard `scripts/safe_pytest.py` committed bytes `4a462e01…84ad`; guard self-check **PASS** (exit 0).
  Environment: `PYTHONIOENCODING=utf-8`, `PYTHONPATH=H:\nexus-fullsuite-wt;<worktree>`,
  approved OpenCode TEMP/TMP.
- **LOGR_FACTS, same-shell provisioning (deviation correction):** in the full-run shell, a fresh path
  was obtained from the qualified provisioner `scripts.management_replay_preformat_provision.provision_logr_facts()`
  and exported as `LOGR_FACTS` before the single full run — not a placeholder, not re-used from
  another shell. Post-run the facts file exists (329 B), written inside the run window, SHA-256
  `497d4f8d…8cbab` — byte-identical to the deterministic payload recorded in §7 of the `0ff0b09b`
  receipt, confirming the frozen preformat node's genuine pass under provisioned facts.
- Preflight: guard self-check, plugin import check, then one collect-only readiness check —
  **4792/4796 collected (4 deselected)**, guard `[]`, exit 0. Preflight dependencies correct, so the
  full run proceeded exactly once:

  ```text
  python -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests
  ```

  No arbitrary deselection, no oracle/pin change, no skip waiver. The four canonical exclusions are
  unchanged (observability metrics server, runtime upstream proxy, two OpenVPN spawn probes); the 8
  marker skips are unchanged from prior receipts — no other skips introduced.

## 4. Actual result

**10 failed / 4774 passed / 8 skipped / 4 deselected**, 8 warnings, 279.03s; **native exit 1**;
guard blocked events `[]`; "Packaged imports: <repo>/src/nexus; offline guard active".
Best-effort tempdir cleanup PermissionError note — same known benign note as prior receipts; exit
code reflects the pytest result. Not PASS.

### Floor comparison — exact 10-node set equality

The failed-node set is **exactly equal** (normalized node-id set equality) to the 10-node
AMBIGUOUS-H12 baseline:

1. `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]`
2. `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]`
3. `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[style.css]`
4. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]`
5. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]`
6. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-style.css]`
7. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]`
8. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]`
9. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-style.css]`
10. `tests/test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`

New failures vs the 10-node baseline: **0**. Disappeared: **0**. The prior 7 remain, and the 3
style.css nodes remain the recorded drift (static assets changed by the Option B commits without
sealed-pin re-freeze). No fix, refreeze or weakening attempted (H12 stays HOLD).

### Population delta (attributed exactly)

Collected 4796 vs `0ff0b09b` receipt 4739 (**+57**); `git diff 0ff0b09b..45498146 -- tests/` shows
exactly three added test files and no modifications/deletions, and the three files contribute
exactly 21 (`test_management_option_b_workspace.py`) + 29 (`test_management_option_b_providers.py`)
+ 7 (`test_management_option_b_scope.py`) = **57** collected nodes. Failed 7→10 (+3, the recorded
style drift nodes), passed 4720→4774 (+54), skipped 8 unchanged, deselected 4 unchanged. Every delta
is attributed; no harness or exclusion change.

## 5. Side effects and privacy

- The isolated worktree finished **git-clean**; test-generated state stayed in harness-isolated
  tempdirs under the approved OpenCode temp.
- Private artifacts (paths + hashes only; contents never published): full-run capture
  `6e58bfd6…baeb8c`, collect-only capture `23de8df1…7a9a73d`, provisioned facts dir
  `nexus-logr-facts-v1h2vpvz/` (file SHA `497d4f8d…8cbab`). No credentials, raw private output or
  private logs are in this repository.
- Writes by this replay: only this receipt and `evidence/integrated-option-b-45498146-replay-20261214/`.
  No source/test/STATUS/register edits, no staging/commit/push/merge, no network/Docker/SSH/browser/
  live actions, no modification of the primary checkout or its parked native-replace work.

## 6. Gates and non-claims

- **H12** (10-node AMBIGUOUS sealed-pin family): remains HOLD; recorded, not resolved.
- **Q01/G17**: untouched — one regression signal at one commit is not acceptance; no installed/human/
  live/native qualification claimed.
- VM-diagnostic harness figures (e.g. 60-assertion provider harness 58/60, event oracles) are separate
  diagnostics and are **not** part of this suite result.
- This replay certifies committed `45498146` only; it says nothing about the parked uncommitted
  native-replace work in the primary checkout.

## Evidence index (`docs/web-control-centre/evidence/integrated-option-b-45498146-replay-20261214/`)

- `run-record.json` — identity, isolation, interpreter/plugin/harness hashes, environment,
  guard/collect/full-run commands, exits, counts, same-shell LOGR_FACTS provisioning record.
- `failed-nodeids.txt` — the 10 normalized failed node ids.
- `baseline-comparison.json` — baseline resolution, set-equality result, population-delta attribution.
- `guard-and-summary.txt` — guard self-check and verbatim harness summary lines.
- `post-run-state.txt` — worktree/primary state, static-member identities, private artifact paths/hashes.