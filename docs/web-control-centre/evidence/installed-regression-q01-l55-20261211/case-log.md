# Case log — L55 Q01 installed-regression execution (2026-12-11)

Lane L55 (VALIDATE). Orchestrator is sole committer; this lane made no commits and no pushes.
All timestamps local session 2026-12-11 (UTC where noted).

## C0 — Guard self-check (`--check-guard`)

- Command (cwd = H:\nexus-q01-l55-wt): `$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py --check-guard`
- Output (verbatim, exit 0): `Guard self-check: asyncio internal socketpair allowed; application bind/connect/DNS/process blocked before execution`
- Matches memo §2 expected line verbatim. PASS.

## C1 — Run 0: dispatched command string literally (no target)

- Command: `... -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin`
- Result: `no tests ran in 1.08s`, exit 5; guard lines present (`Packaged imports: <repo>/src/nexus; offline guard active`, `Offline guard blocked events: []`).
- Diagnosis (source-observed): safe_pytest.py:172 `args = list(sys.argv[1:]) or ["tests"]` — the
  `["tests"]` default applies only when argv is empty; with flags present no target is passed and
  pytest collected nothing. The memo §2 harness plan's "default tests target" claim does not hold
  for this argv. Recorded, not papered over. Evidence: `harness-run0-dispatched-literal-no-target.txt`.

## C2 — Run A: dispatched string + explicit `tests`, no campaign plugin

- Command: `... -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests`
- Result: `Interrupted: 6 errors during collection`; `4 deselected, 6 errors in 5.31s`; exit 2;
  guard events `[]`.
- The 6 collection-error modules: test_independent_preformat.py, test_runtime_log_api.py,
  test_runtime_log_export.py, test_runtime_log_owner.py, test_runtime_log_prefilter.py,
  test_runtime_log_source.py — all via `src/nexus/observability/runtime_logs.py:13`
  (`from loguru._datetime import ...`) or direct `loguru._handler` imports:
  `ModuleNotFoundError: No module named 'loguru._datetime'; 'loguru' is not a package`.
- Attribution: documented two-layer campaign dependency (F2, CURRENT-STATUS L1002–1009;
  harness-remediation notes; `scripts/management_replay_preformat_provision.py` docstring).
  Without `-p zt_real_loguru` the real loguru is not importable and these modules fail at
  collection — environment-attributable, not a code regression, and not counted against the floor
  (they are ERROR-collection events, and the run did not execute the population).
- Evidence: `harness-runA-without-campaign-plugin.txt`.

## C3 — Run B: L44-canonical invocation (floor-comparison run)

- Setup: campaign plugin `zt_real_loguru.py` copied read-only from `H:\nexus-fullsuite-wt` into the
  worktree root (SHA-256 c56915f7e8765fe99f28c3dafcc5607464f39e7070696e6806aed7c45a279934, source
  hash identical — see `pin-worktree-record.txt`); `LOGR_FACTS` provisioned via
  `scripts/management_replay_preformat_provision.py::provision_logr_facts()` (fresh temp path).
- Command (cwd = H:\nexus-q01-l55-wt): `$env:PYTHONIOENCODING='utf-8'; $env:LOGR_FACTS=<provisioned>; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests`
- Result (verbatim lines 254–256 of `full-suite-stdout.txt`):
  - `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 89.12s (0:01:29)`
  - `Offline guard blocked events: []`
  - `Note: isolated tempdir cleanup incomplete (PermissionError); exit code reflects the pytest result`
  - Exit code 1 (pytest result: failures present).
- Guard line 1 (verbatim, line 15): `Packaged imports: <repo>/src/nexus; offline guard active` —
  literal `<repo>` placeholder is expected safe_pytest.py behavior (line 171 prints the literal;
  L44 receipt confirms "same as L41"). Packaged-source guarantee enforced structurally (line 170
  assertion + ImportCheck hook); Run B warning paths show `H:\nexus-q01-l55-wt\src\nexus\...`.
- Floor comparison: FAILED set = exactly the 7 AMBIGUOUS-H12 nodes (L44/L49), verbatim modulo the
  worktree path prefix; totals identical to L44 (`7 failed, 3850 passed, 8 skipped, 4 deselected`);
  elapsed 89.12s vs 91.38s (environmental variance). **Zero new failures, zero errors.**
- Cleanup note recurred verbatim (L44 line 246 pattern): environmental PermissionError on isolated
  tempdir cleanup; best-effort path; exit code unaffected. Disclosed per memo §4.

## C4 — HTTP probes P1–P4 (installed preview, read-only)

See `http-probe-log.md` for full records. All four MATCH expectations:
P1 200/text-html/29962B (+doctype confirmed; server ignored the Range header on the doctype-check
GET and returned the full body to console — not persisted; no credential material in body);
P2 200 `{"management": "available"}`; P3 401 (negative, no session); P4 403 (cross-site).
No login attempt, no token, no credentials, no container/volume mutation.

## Observations vs inference

- Observations: everything above is observed output from this lane's commands (pins, guard lines,
  totals, FAILED node IDs, probe statuses, hashes).
- Inference (not proven here): that the 7 FAILED nodes remain the AMBIGUOUS-H12 pin-drift axis
  (attributed by L49's memo, not re-judged by this lane); that docs-only deltas imply no behavioral
  change (supported by identical totals and by the path-only diff, but the floor's interpretation
  remains L49's disposition, not this lane's claim).

## Boundary compliance

- Writes: this receipt + evidence dir `installed-regression-q01-l55-20261211/` only (plus the
  scratch worktree, removed at teardown). No register/CURRENT-STATUS/ledger/source/test edits.
- No commits, no pushes, no git state writes beyond the scratch worktree add/remove.
- No credentials in any artifact; probe bodies limited to P2's exact expected JSON per memo.
