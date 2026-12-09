# L3 regression verification — pytest replay at d7825bd4 (2026-12-09)

Date: 2026-12-09. Role: REGRESSION VERIFIER subunit (L3). This receipt is
append-only; it records replay evidence for the orchestrator to fold into
existing receipts. No receipt was modified by this subunit; nothing committed
or pushed by this subunit.

Scope/pin: **`d7825bd44628cbfc2007ea23c5a3aac7f7f0bea9`** (the instructed pin),
replayed in an isolated git worktree `H:\nexus-regression-wt` (detached HEAD at
the pin), never in the main worktree. Note: at report time HEAD of
`feature/web-control-centre-v01` had advanced to `eaecd4bb` via external ND-02/
ND-03 seam commits (`57633c21`, `7439b31c`, `70b4083d`, `eaecd4bb`) outside
this subunit's scope; all evidence below is against the instructed pin only.

Method: all runs via `scripts/safe_pytest.py` with explicit `tests` targets
(bare root pytest collects frozen evidence snapshots and fails); the offline
guard reported `Offline guard blocked events: []` on every run. Attributions
were established by replaying the failing files at the pin's parent
`69b1cec123c3e75c275ad788cee4259834e06faa` — the receipts' own base — inside
the same isolated worktree, plus forced-LF checkout re-runs to rule out EOL.

Environment: Python 3.12.10, pytest 9.2.0, loguru 0.8.0, aiohttp 3.14.5 in the
isolated venv — exact match to the receipts' recorded versions; collection
failures are therefore NOT version drift. Windows PowerShell; `PYTHONIOENCODING`
set to utf-8; the `PytestDeprecationWarning` about
`asyncio_default_fixture_loop_scope` on stderr is harmless.

## Claim-vs-actual table

| # | Claim (receipt source) | Claimed | Actual @ d7825bd4 (verbatim pytest line) | Exit | Verdict |
|---|---|---|---|---|---|
| 1 | Endpoint-selection baseline (scoped receipt) | 15 passed | `15 passed in 0.13s` | 0 | **REPLAY PASS** — exact |
| 2 | 311 combined, 7-file population (`docs/web-control-centre/provider-setup-state-v1.md` L50–57) | 311 passed | `316 passed, 1 warning in 11.15s` | 0 | **REPLAY PASS** — +5 fully explained (below); zero failures |
| 3 | 55-case catalogue-final (`evidence/provider-setup-state-v1/results.json`) | 55 passed | `55 passed in 0.43s` | 0 | **REPLAY PASS** — exact match |
| 4 | ND-01 pair, `deployment-profiles-v1.md` L85–87 (60 baseline + 17 new = "after 77 PASS") | 77 passed | `77 passed in 0.61s` | 0 | **REPLAY PASS** — matches post-change claim exactly |
| 5 | Full `tests/` suite | *(no receipt claims full-suite green at these pins; `bulk-combined-v1` 483/482 @ `3915b3f6` is a different 10-file population, not this claim)* | `9 failed, 3249 passed, 5 skipped, 4 deselected, 6 warnings in 78.46s (0:01:18)` | 1 | **NOT green — but not attributable to d7825bd4** (attribution below) |

Full-suite context: without the loguru shim (below), collection halts —
`4 deselected, 6 errors in 1.43s`, exit 2. Root cause is `tests/__init__.py`
L29–33 installing a dummy spec-less loguru via `sys.modules.setdefault`, which
breaks imports in `tests/test_independent_preformat.py` and the five
`tests/test_runtime_log_*.py` files. Resolved for run #5 only via the untracked
plugin `zt_real_loguru.py` (imports real loguru, passed on PYTHONPATH with
`-p zt_real_loguru`). No tracked files edited; no loguru downgrade.

## 311→316 explanation

The +5 delta is fully explained by committed test-only catalogue additions in
`tests/test_provider_library.py` between the receipts' base and the pin: the
library file yields `50 passed in 0.47s` at parent `69b1cec1` and
`55 passed in 0.43s` at `d7825bd4` (both verified in the isolated worktree;
the 7-file 311 population therefore reads 311 at the base and 316 at the pin).
All added cases pass; the delta is not a regression and not an oracle change.
The catalogue-final claim of 55 matches the pin exactly.

## Attribution of the 9 full-suite failures (all pre-existing)

Determined by replaying the failing files at parent `69b1cec1` (the receipts'
own base) in the same isolated worktree:

- **8 × content-pin drift** (2 × `test_management_a02_projection.py` hash
  tests, 5 × `test_management_batch_composition.py` projection/dict tests,
  1 × `test_management_container.py::test_gateway_never_selected_by_normal_
  management_startup`): reproduce **identically at the parent** —
  `8 failed, 58 passed in 0.23s` (default CRLF checkout) and
  `8 failed, 58 passed in 0.19s` (forced-LF checkout via
  `git -c core.autocrlf=false checkout`; EOL ruled out as cause). Root causes
  all predate `69b1cec1`: `evidence/a02-integration-v1/projection.json` was
  last touched at `a64f9226`; the container test was last touched at
  `25a44319` while `src/nexus/management/bootstrap.py` L315 changed at
  `83d78e8a`/`d1f6719f` to
  `host=(["127.0.0.1", lan_address] if lan_address else "127.0.0.1")`, so the
  pinned literal `'web.run_app(app, host="127.0.0.1"'` no longer exists.
  **None introduced by d7825bd4.**
- **1 × `test_independent_preformat.py::test_foreign_exception_no_additional_
  format_callbacks`**: `KeyError: 'LOGR_FACTS'` at
  `tests/test_independent_preformat.py:53` (`Path(os.environ["LOGR_FACTS"])`).
  The test is designed to run only under the sealed evidence-runner harness
  that sets that env var. Environment-dependent by design; unrunnable outside
  the harness; not a code regression.

## Verdict on the registry/full-app regression NOT_RUN obligation

- **Registry-level populations: PASS (replay-verified).** All four pinned
  receipt populations — endpoint 15, 311 combined, 55 library, ND-01 77 —
  replay clean at `d7825bd4` with matching interpreter/dependency versions.
  The 311→316 delta is fully explained by committed test-only catalogue
  additions (5 net cases in the library file, all passing); no failures, no
  guard events.
- **Full-app suite: remains NOT_RUN / cannot be closed as PASS.** Exit 1 with
  9 failures at `d7825bd4`. Attribution establishes **zero of the 9 are
  regressions from the verified commit**: 8 are stale evidence-pin/content
  drift that already fails at the receipts' own base `69b1cec1`, and 1 requires
  the sealed evidence harness by design. The obligation therefore cannot be
  folded into a green full-suite receipt, but the failures must be booked as
  **pre-existing baseline drift + harness-gated test**, not as d7825bd4
  damage. Live VPN/host-dependent tests are genuinely unrunnable in this
  environment (separate hold, unchanged).
- **Receipt hygiene:** no receipt file was written by this subunit other than
  this one; results are here for the orchestrator to fold in.

## Deviations (honest record)

- No tracked files were edited anywhere; all runs and artifacts lived in the
  isolated worktree.
- An untracked loguru shim plugin (`zt_real_loguru.py`, with probe variants)
  was needed for run #5 (full suite) only, to work around the dummy-loguru
  import-order artifact in `tests/__init__.py`; the earlier unshimmed run is
  recorded verbatim above.
- The parent-commit attribution runs temporarily checked out `69b1cec1` and
  static files with `core.autocrlf=false` inside the isolated worktree only;
  the main worktree was never checked out, mutated, committed or pushed by
  this subunit.
- Worktree `H:\nexus-regression-wt` was removed after reporting via
  `git worktree remove H:\nexus-regression-wt --force` (verified: path gone,
  absent from `git worktree list`; all untracked artifacts — venv, shim,
  probes, pytest output files — deleted with it).

## Cleanup confirmation

- `git worktree remove H:\nexus-regression-wt --force` succeeded;
  `Test-Path H:\nexus-regression-wt` = False; `git worktree list` shows only
  the main worktree and the pre-existing separate worktree `H:/nexus-main-wt`
  (cc7fa212, untouched). [Integrator landing note, 2026-12-09: after this
  receipt was written, the integrator advanced `H:/nexus-main-wt` to
  `73f026fe` (docs-only index update) and removed it; at landing time
  `git worktree list` shows only the main worktree. Appended here rather than
  rewriting the sentence above, which was accurate when written; disclosed in
  the landing commit.]
- Main worktree tracked files untouched by this subunit. State differs from
  the session checkpoint solely due to external activity during the session:
  HEAD advanced `d7825bd4` → `eaecd4bb` via the four external ND-02/ND-03
  commits listed above (which committed the previously-untracked ND-02
  entries), and the current dirty set (` M nexus/management/server.py`,
  ` M src/nexus/management/server.py`,
  `?? tests/test_provider_library_read.py`) is new in-flight external work,
  left untouched.
- No commits, no pushes by this subunit. This receipt file is the only file
  created; the integrator reviews, commits and pushes.