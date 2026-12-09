# Harness remediation receipt — L22 BUILD subunit (2026-12-09)

Lane: L22 (BUILD). Worktree: `H:\nexus-wcc-v01`, branch `feature/web-control-centre-v01`
(HEAD 022e744f at slice start). Single-agent work; **no independent review claimed**.
Not committed — orchestrator integrates. No deployment, no live operations, no docker actions.

Write set (exclusively): `scripts/safe_pytest.py`,
`tests/test_safe_pytest_harness_remediation.py`, this receipt. Other lanes'
uncommitted changes in the tree were left untouched.

## Defects remediated

Per [integration-campaign-20261209-v1.md](integration-campaign-20261209-v1.md)
(lines 81–83, 142–151):

1. **Tempdir cleanup PermissionError**: after the pytest summary and guard line,
   `tempfile.TemporaryDirectory` cleanup (then at line 38 of the pre-fix file)
   raised `PermissionError: [WinError 32] The process cannot access the file
   because it is being used by another process: ...nexus_debug.log`, producing a
   traceback and forcing exit 1 despite all tests passing.
2. **Relative `path::nodeid` arguments**: the pre-fix rewrite at line 133
   (`str(ROOT / arg) if (ROOT / arg).exists() else arg`) left `path::nodeid`
   arguments relative because the `::` suffix makes `exists()` False; pytest
   resolved them against the isolated temp cwd → `ERROR: file or directory not
   found`, exit 4.

## Remediation applied to `scripts/safe_pytest.py`

- New helper `resolve_test_path_args(args, invocation_cwd)`: preserves the
  existing repo-root-relative rewrite exactly; adds a fallback resolving the
  file part of `path::nodeid` (and plain relative paths) against the harness
  invocation cwd; flags, absolute paths and unresolvable args pass through
  unchanged. `main()` captures `invocation_cwd = Path.cwd()` before any chdir.
- New helper `best_effort_cleanup(tempdir)`: catches `OSError` (incl.
  `PermissionError`), prints a short note, never alters the exit code.
- `main()` restructured: the tempdir is created outside the `ExitStack` and
  cleaned in a `finally` block. Ordering preserved: the `ExitStack`
  `os.chdir(ROOT)` callback runs before tempdir cleanup, exactly as in the
  nested-`with` original. Guard, env isolation, pytest args, packaged-import
  checks, blocked-events rule and `--check-guard` mode are unchanged.

## Oracle-first protocol

`tests/test_safe_pytest_harness_remediation.py` was written **before** the fix.
Dual-mode design: bare mode (plain pytest) runs the full subprocess-based
oracle against trivial temp projects; harness mode skips the subprocess checks
(the harness audit guard blocks `subprocess.Popen` in-process — skipping avoids
poisoning the blocked-events exit rule; no guard probing or bypass) and instead
verifies the remediated helper APIs in-process plus the active guard.
No credential literals anywhere in the oracle or its temp projects.

## Evidence (all runs with `J:\GitHub\nexus\.venv\Scripts\python.exe`, `-B -P`, `PYTHONIOENCODING=utf-8`)

### Baseline / before (pre-fix harness)

- `... -P scripts/safe_pytest.py --check-guard` →
  `Guard self-check: asyncio internal socketpair allowed; application bind/connect/DNS/process blocked before execution` — EXIT=0.
- Oracle red run (bare mode, pre-fix):
  `$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P -m pytest tests/test_safe_pytest_harness_remediation.py -v --no-header`
  → `F.FFF.` — **4 failed, 2 passed, EXIT=1**. Failures reproduced both defects
  verbatim: (a) passing run exited 1 with a `PermissionError [WinError 32]`
  traceback on the locked `nexus_debug_oracle.log` during tempdir cleanup
  (defect 1); (b) relative `tests/test_case.py::test_target` run exited 4 with
  `ERROR: file or directory not found` (defect 2); (c, d) the remediated
  helper APIs did not exist yet. Controls green pre-fix: failing-run negative
  control (exit 1, matches pytest) and guard self-check.

### After (post-fix)

- Syntax check: `ast.parse` OK. Guard self-check: unchanged output, EXIT=0.
- Oracle green run (bare mode):
  same command → `tests\test_safe_pytest_harness_remediation.py ......` —
  **6 passed in 3.56s, EXIT=0**. Includes: passing run with locked file exits 0
  with `cleanup incomplete` note and no traceback; failing run still exits 1;
  relative `path::nodeid` from a foreign cwd runs exactly the intended test.
- Harness-mode verification (orchestrator command):
  `J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin H:\nexus-wcc-v01\tests\test_safe_pytest_harness_remediation.py`
  → `Packaged imports: <repo>/src/nexus; offline guard active` /
  `3 passed, 3 skipped in 0.05s` / `Offline guard blocked events: []` — **EXIT=0**
  (3 skips = the subprocess oracle, by design under the in-process guard).
- Backward-compatibility control, existing test via harness with repo-root-relative
  plain path: `... tests/test_verify_github_checkpoint.py` → `3 passed in 0.04s`,
  `Offline guard blocked events: []` — EXIT=0.
- Backward-compatibility control, relative `path::nodeid` from repo root:
  `... "tests/test_verify_github_checkpoint.py::test_content_mismatch_remains_a_failure"`
  → `1 passed in 0.05s`, `Offline guard blocked events: []` — **EXIT=0**
  (pre-fix this class of argument exited 4 per the campaign receipt).

## Deviations and limits

- Defect 1's field evidence (the campaign's actual `nexus_debug.log` lock from a
  loguru handle in a real target) depends on those targets and was not
  re-produced here; the oracle reproduces the same failure mode deterministically
  with a deliberately lingering handle, and the campaign receipt is cited as the
  field source.
- A transient half-restructured `main()` existed mid-edit in this lane's
  uncommitted working tree during the slice; it was completed to one coherent
  state before any harness run, verification or receipt write. No commit ever
  captured the intermediate state.
- The `pytest_asyncio` `asyncio_default_fixture_loop_scope` deprecation warning
  appears in every run above; pre-existing, not introduced by this change.
- No `-p zt_real_loguru` was needed (no target requires the loguru shim; the
  shim exists only untracked at `H:\nexus-campaign-wt`, not this tree).
- Oracle assertion detail: for targets outside `--rootdir`, pytest renders the
  verbose nodeid as `<rootdir>::<name>` (e.g. `H:\nexus-wcc-v01::test_target
  PASSED`), so the oracle asserts on `::test_target PASSED`.
- Integrator should replay independently with absolute paths; expected results
  are exactly those recorded above.