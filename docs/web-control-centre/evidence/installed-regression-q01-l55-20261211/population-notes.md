# Population notes — L55 Q01 installed-regression execution (2026-12-11)

## Population definition (per L50 memo §1, readiness memo at 1dce9509)

1. Frozen full suite (checkout side): whole `tests/` tree at run HEAD via
   `scripts/safe_pytest.py` against packaged `src/nexus` only, offline audit guard active.
2. Known-failure floor: exactly the 7 AMBIGUOUS-H12 nodes from the L44 replay at
   `bd7145e9d8138a2ff80062632282f65cbd36800f` (evidence lines 237–243 of
   `fullsuite-replay-post-l43-20261210/full-suite-stdout.txt`); reference totals
   `7 failed, 3850 passed, 8 skipped, 4 deselected` (L44 stdout line 244).
3. Installed-app portion: HTTP-only probes P1–P4 against the live preview (read-only);
   browser coverage delegated to L45/L48 receipts (not re-run here);
   `docker_installed_safe_pytest.py` NOT run (container side is L47/H14 territory).

## Run pin and isolation

- Pin: `4fa73187f2ac07b98755a0b72746fc481b41be61` (L47c landing) — matches dispatch expectation.
- Detached worktree `H:\nexus-q01-l55-wt`; all runs executed there; main-tree uncommitted
  concurrent-lane edits (L54) were never read by the suite. See `pin-worktree-record.txt`.

## Harness executions (verbatim stdout files in this directory)

- **Run 0 — dispatched command string literally** (`-B -P scripts/safe_pytest.py -q -o
  addopts= -p pytest_asyncio.plugin`, no target): `no tests ran in 1.08s`, exit 5.
  Cause (observed in safe_pytest.py source): line 172 `args = list(sys.argv[1:]) or ["tests"]`
  — with any flags present the default `tests` target never applies, and pytest with no path
  argument collected nothing under the isolated cwd. File: `harness-run0-dispatched-literal-no-target.txt`.
- **Run A — dispatched string + explicit `tests`** (minimal correction realizing the dispatch's
  "default tests target" intent; no campaign plugin): **Interrupted: 6 errors during collection**
  (`4 deselected, 6 errors in 5.31s`, exit 2). All 6 collection errors are the documented
  two-layer loguru dependency (`ModuleNotFoundError: No module named 'loguru._datetime';
  'loguru' is not a package` / `loguru._handler`): test_independent_preformat.py,
  test_runtime_log_api.py, test_runtime_log_export.py, test_runtime_log_owner.py,
  test_runtime_log_prefilter.py, test_runtime_log_source.py. Matches CURRENT-STATUS
  L1002–1009 / F2: "the no-plugin control fails at collection". File:
  `harness-runA-without-campaign-plugin.txt`.
- **Run B — L44-canonical invocation** (`-B -P scripts/safe_pytest.py -q -o
  addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests`, `LOGR_FACTS` provisioned via
  `management_replay_preformat_provision.py::provision_logr_facts()`, plugin copied read-only
  into the worktree per the L44 precedent): **full population executed**. File:
  `full-suite-stdout.txt`.

Guard lines (verbatim):
- Run 0: `Packaged imports: <repo>/src/nexus; offline guard active` / `Offline guard blocked events: []`
- Run A: `Packaged imports: <repo>/src/nexus; offline guard active` / `Offline guard blocked events: []`
- Run B: `Packaged imports: <repo>/src/nexus; offline guard active` / `Offline guard blocked events: []`

The `<repo>` literal placeholder is safe_pytest.py's expected behavior (line 171 prints the literal
string; L44 receipt §guard lines: "the literal `<repo>` placeholder is expected safe_pytest.py
behavior (same as L41)"). Packaged-import guarantee is enforced structurally: line 170 asserts
`nexus.__file__` is under `SRC` (worktree `src/nexus`) and `ImportCheck.pytest_collection_finish`
raises on any non-packaged nexus import; Run B warning paths show worktree src paths.

## Run B result vs floor

Totals (verbatim, Run B stdout line 254):
`7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 89.12s (0:01:29)`

L44 reference (stdout line 244): `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 91.38s (0:01:31)`

**Totals identical; only elapsed time differs (environmental).** Exit code 1 = pytest result
(failures present); guard events empty. Cleanup note recurred verbatim (L44 line 246 pattern,
environmental, best-effort, does not change exit code):
`Note: isolated tempdir cleanup incomplete (PermissionError); exit code reflects the pytest result`

FAILED node IDs (verbatim from Run B stdout lines 247–253; worktree path prefix
`H:\nexus-q01-l55-wt\` replaces L44's `H:\nexus-fullsuite-l44-wt\` — node identities identical):

```
FAILED H:\nexus-q01-l55-wt\tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]
FAILED H:\nexus-q01-l55-wt\tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]
FAILED H:\nexus-q01-l55-wt\tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]
FAILED H:\nexus-q01-l55-wt\tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]
FAILED H:\nexus-q01-l55-wt\tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]
FAILED H:\nexus-q01-l55-wt\tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]
FAILED H:\nexus-q01-l55-wt\tests\test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed
```

**Floor check: 7/7 exact match to the L44/L49 AMBIGUOUS-H12 set; zero new failures; zero errors;
4 deselected = the four NETWORK_TESTS (collection-time deselection per safe_pytest.py:149–161).**

## Delta attribution vs L44 (bd7145e9 → 4fa73187)

14 intervening commits, all docs-only. Verified two ways:
`git diff --name-only bd7145e9..HEAD` lists paths exclusively under
`docs/web-control-centre/` (no src/, tests/, scripts/, pyproject.toml changes), and every commit
message is a docs/receipt/status fold.

Verbatim `git log --oneline bd7145e9..HEAD` (newest first):

```
4fa73187 docs(L47c): H14 image qualification receipt — 6 scoped PASS observed (image/run/HTTP/runtime/D02 probe), build+native remainder NOT_RUN honest, register untouched
aac83d22 docs(L53r): mirror-parity + register audit memo — parity HOLDS 104/104, register tally consistent (34/2/5), 5 landings verified, H11 wording flag noted
6bddbd4a docs(status): interruption recovery — L45 landed f5ddc4f7, orphan nexus-l51 cleanup, source-log removal, five lanes redispatched
f5ddc4f7 docs(L45): installed browser replay receipt — U01-U08 NOT_RUN (token expired, restart-forbidden), 29/29 HTTP probes + 5/5 fetch-site gates + 87/87 provenance PASS scoped
5a46ed34 docs(status): fold L46/L48/L50 landings (62b8b9fb, 8df48353, 1dce9509); refill lanes L51/L52/L53 — lane count 5 of 5
1dce9509 docs(L50): Q01 installed-regression readiness memo — population, harness, preflight against L46/L48 landings, boundary and honesty pins
8df48353 docs(L48): rendered browser checks receipt — Q02 pre-login evidence, 4 viewports/keyboard/a11y/tokens PASS, actual-zoom NOT achieved, register untouched
62b8b9fb docs(L46): container lifecycle qualification receipt — 6 local-Docker cases PASS observed, NOT_RUN honest, H01/H02 not closed by this subset
90f56d3f docs(status): fold L50 dispatch (Q01 readiness memo); blocker reframe stays sequenced behind L45-L48
0ba68447 docs(status): fold L49 a8b2d9a5 — H12 two-axis reconciliation; blocker reframe sequenced behind L45-L48
a8b2d9a5 docs(L49): H12 attribution reconciliation memo — two-axis count of 7 known-HOLD nodes; paste-ready corrected H12 wording; sealed-memo naming slip noted, not edited
9ada5bf1 docs(status): fold L44 ae2fb7c3; ledger 2a owner scope revision (H4/H10/H11/H14/H17 local-qualification re-scope); dispatch L45-L49
ae2fb7c3 L44: post-L43 full-suite replay receipt + evidence (7 failed = known-HOLD floor; +43 passed fully attributed)
8594e387 Status fold: L43 landed at bd7145e9 (verification all axes); dependent replay lane L44 dispatched; shortfall recorded honestly
```

No code or test paths changed between the floor pin (bd7145e9) and the run pin (4fa73187), which
is consistent with the identical 7-node FAILED set and identical totals. Note: `ae2fb7c3` (L44's
own receipt+evidence landing) falls inside this range but only adds docs/evidence — it cannot
affect test outcomes, and the L44 replay itself ran at pin bd7145e9.

## Population counts collected/failed/passed/skipped/deselected (verbatim)

- Collected (Run B): 3850 passed + 7 failed + 8 skipped + 4 deselected = 3865 items presented at
  summary; the summary line is the verbatim record: `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings`.
- Guard blocked events: `[]` (all runs).
