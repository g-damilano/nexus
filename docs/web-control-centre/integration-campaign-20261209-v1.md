# Integration-campaign full-suite replay — 2026-12-09 v1

Subunit receipt. No commits, no pushes, no tracked-file edits outside owned paths. The
isolated worktree `H:\nexus-campaign-wt` is intentionally left in place (do not remove).

## Scope and pin

- Branch: `feature/web-control-centre-v01`
- Pin replayed: `eb9e7fdadfe19708498da53fe7c2ea782ba6d0ec` (verified twice via
  `git -C H:\nexus-campaign-wt rev-parse HEAD`; worktree `git status --porcelain` shows only
  the untracked harness plugin `zt_real_loguru.py`).
- Baseline compared against: L3 receipt
  `docs/web-control-centre/regression-verification-20261209-v1.md` (9 failures at `d7825bd4`).

## Environment (verbatim, re-verified at receipt time)

Interpreter: `J:\GitHub\nexus\.venv\Scripts\python.exe`, `$env:PYTHONIOENCODING='utf-8'`,
`$env:PYTHONPATH='H:\nexus-campaign-wt'`, cwd `H:\nexus-campaign-wt`.

```
python 3.12.10
pytest 9.2.0
loguru 0.8.0
aiohttp 3.14.5
```

Exact match to the L3 baseline environment.

Harness note: the prior worktree was removed and no copy of the untracked real-loguru plugin
existed anywhere, so `zt_real_loguru.py` was recreated fresh at the worktree root (untracked;
`scripts/safe_pytest.py` prepends ROOT to `sys.path`, so `-p zt_real_loguru` resolves).

## Exact run commands and verbatim results

### Full suite — run 1 (primary)

```
& J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests
```

Verbatim summary line:

```
9 failed, 3591 passed, 5 skipped, 4 deselected, 6 warnings in 89.32s (0:01:29)
```

Verbatim guard line:

```
Offline guard blocked events: []
```

Raw log: `docs/web-control-centre/evidence/integration-campaign-20261209-v1/full-suite-stdout.txt`.
The run-1 console `EXITCODE=` line was lost to output truncation; see run 2 for the captured
exit code (deterministically identical run).

### Full suite — run 2 (exit-code capture, determinism check)

Same command. Captured `EXITCODE=1`, wall time `92.53` seconds (Stopwatch, whole process).
Verbatim summary line:

```
9 failed, 3591 passed, 5 skipped, 4 deselected, 6 warnings in 89.01s (0:01:29)
```

Verbatim guard line:

```
Offline guard blocked events: []
```

Failure set identical to run 1 (same 9 ids, same counts). Raw logs:
`full-suite-run2-stdout.txt`, `full-suite-run2-exit.txt`.

### Individual replay — known Windows platform test

```
& J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru "H:\nexus-campaign-wt\tests\test_connection_executor.py::test_probe_egress_identity_binds_interface"
```

Note: a relative `path::nodeid` argument is NOT usable through `safe_pytest.py` — line 133
only absolutizes args that exist as plain paths, and the launcher has chdir'd into the
isolated temp dir, so a relative node id yields `ERROR: file or directory not found` with
exit 4. The absolute node id works.

Verbatim result:

```
1 passed in 0.36s
Offline guard blocked events: []
```

Process exit code 1 — solely from the post-run cleanup artifact below (pytest result itself
was 0/pass). The test is NOT among the 4 `NETWORK_TESTS` deselections; it ran and **passed**
at this pin. Prior receipts describe it as a known Windows platform failure
(SO_BINDTODEVICE); that status no longer holds at `eb9e7fdadfe19708498da53fe7c2ea782ba6d0ec`.
Raw log: `individual-egress-replay.txt`. Observation: `test_connection_executor.py` contains
two `async def test_probe_egress_identity_binds_interface` definitions (lines 210 and 1030);
the module-level second definition shadows the first and pytest collected exactly one test.

## Failing-test-id list (verbatim, all 9)

```
FAILED H:\nexus-campaign-wt\tests\test_independent_preformat.py::test_foreign_exception_no_additional_format_callbacks
FAILED H:\nexus-campaign-wt\tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]
FAILED H:\nexus-campaign-wt\tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]
FAILED H:\nexus-campaign-wt\tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]
FAILED H:\nexus-campaign-wt\tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]
FAILED H:\nexus-campaign-wt\tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]
FAILED H:\nexus-campaign-wt\tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]
FAILED H:\nexus-campaign-wt\tests\test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed
FAILED H:\nexus-campaign-wt\tests\test_management_container.py::test_gateway_never_selected_by_normal_management_startup
```

## Delta vs the 9-failure L3 baseline (d7825bd4)

**Failure set is exactly equal — no new failures, none resolved.** Per-failure evidence from
the raw logs confirms the same attributions as the baseline:

- `test_independent_preformat.py::test_foreign_exception_no_additional_format_callbacks` —
  `KeyError: 'LOGR_FACTS'` (harness-gated by design; unchanged).
- `test_management_a02_projection.py` ×2 — `AssertionError` at
  `tests/test_management_a02_projection.py:58` (content-pin drift; unchanged class).
- `test_management_batch_composition.py` ×4 `test_exact_both_parent_projections` —
  `assert sha256(data).hexdigest() == record["merged_sha256"]` mismatches
  (e.g. `'07264d24b106...' != 'a08039bb2f62...'`, `'2a68f72e3a83...' != 'a3450cb91855...'`)
  at `tests/test_management_batch_composition.py:45` (content-pin drift; unchanged).
- `test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`
  — dict-set `AssertionError` at `tests/test_management_batch_composition.py:117`
  (projection drift; unchanged).
- `test_management_container.py::test_gateway_never_selected_by_normal_management_startup` —
  stale pinned literal `assert 'web.run_app(app, host="127.0.0.1"' in source` at
  `tests/test_management_container.py:128` vs the bootstrap change (unchanged).

Suite growth since baseline: 3249 → 3591 passed (+342). The new seam suites landed between
`d7825bd4` and this pin (`test_management_routing_scope.py`, `test_management_local_journey.py`,
`test_management_role_boundary.py`, `test_log_access_seam.py`, `test_start_docker_credential.py`)
produced no failures — none of their ids appear in the failure list.

## New harness observation (not in the L3 receipt)

After pytest prints its summary and the guard line, `safe_pytest.py`'s
`tempfile.TemporaryDirectory` cleanup raised an unhandled traceback in ALL three runs
(observed verbatim; identical shape):

```
PermissionError: [WinError 32] The process cannot access the file because it is being used by another process:
'C:\Users\giaco\AppData\Local\Temp\opencode\nexus-offline-<id>\nexus_debug.log'
```

Raised from `shutil.rmtree`/`tempfile` cleanup at `scripts/safe_pytest.py` line 38 context
exit. It occurs AFTER the guard line prints, so summary/guard evidence is unaffected. It makes
the process exit code 1 unconditionally (moot for the full suite, which is exit 1 anyway from
the 9 failures; it contaminated the individual egress replay's exit code from 0 → 1). Likely
related to running the real loguru (the shim-neutralizing plugin) holding `nexus_debug.log`
open in the isolated dir on Windows. The L3 receipt records no such artifact. Flagged for the
orchestrator; not attributed to any product change without further evidence.

## Verdict

- Pin `eb9e7fdadfe19708498da53fe7c2ea782ba6d0ec` replays the exact 9-failure L3 baseline:
  **baseline-equality confirmed**, deterministic across two full runs.
- Exit code: **1** (captured verbatim on run 2: `EXITCODE=1`; also 1 for run 1's cleanup path).
- Guard line: `Offline guard blocked events: []` (all runs).
- `test_probe_egress_identity_binds_interface`: **passing** individually at this pin
  (status change vs prior receipts; recorded above with verbatim evidence).
- One new harness-cleanup artifact recorded verbatim above.

## Evidence files

`docs/web-control-centre/evidence/integration-campaign-20261209-v1/`:

- `full-suite-stdout.txt` — run 1 raw log
- `full-suite-run2-stdout.txt`, `full-suite-run2-exit.txt` — run 2 raw log + exit/wall capture
- `individual-egress-replay.txt` — individual egress test raw log

## State left behind

- Worktree `H:\nexus-campaign-wt` left in place at the pin (detached HEAD), untracked
  `zt_real_loguru.py` intact.
- No commits, no pushes, no tracked-file edits. No credentials reproduced anywhere.
- Main worktree's pre-existing untracked `docs/web-control-centre/evidence/ux-remediation/...`
  dir untouched.
