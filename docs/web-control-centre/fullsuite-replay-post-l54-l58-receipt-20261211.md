# Full-Suite Replay Post-L54 — Receipt (Lane L58)

- **Lane:** L58 (VALIDATE / EVIDENCE), branch `feature/web-control-centre-v01`
- **Date:** 2026-12-11
- **Authorship:** single-agent verification. **No independent-agent review is claimed.**
- **Scope:** replay the frozen full suite at pin `3922ed754993b39695fe896718d60801af8dd759`
  (the L54 source-fix landing) in a clean isolated worktree, verify the 7-failure AMBIGUOUS-H12
  floor holds verbatim, delta-reconcile against the L44 baseline (`bd7145e9`, 7 failed / 3850
  passed / 8 skipped / 4 deselected) and against L55's landed run at pre-change pin `4fa73187`,
  attribute any delta commit-by-commit, and capture the run with harness-integrity evidence.
  **No commit, push, merge, deployment, or live VPN operation was performed by this lane; the
  orchestrator is sole committer.** No production source, test, sealed evidence, or historical
  manifest was edited. All numbers derive from artifacts captured in this session (§2).
  **No gate closure is claimed; the 7 known-HOLD failures remain OPEN.**

## 1. Identity pins

| Item | Value |
|---|---|
| Replay worktree | `H:\nexus-l58-wt` (fresh detached worktree at the pin) |
| Worktree HEAD (replay point) | `3922ed754993b39695fe896718d60801af8dd759` (verified via `rev-parse` inside the worktree) |
| Worktree state during run | clean except untracked campaign plugin `zt_real_loguru.py` (copied read-only from `H:\nexus-fullsuite-wt\zt_real_loguru.py`; source untouched) |
| Plugin SHA-256 (source and copy) | `c56915f7e8765fe99f28c3dafcc5607464f39e7070696e6806aed7c45a279934` (matches L44 pin, verified after copy) |
| Main repo | `H:\nexus-wcc-v01`, branch `feature/web-control-centre-v01` |
| Main HEAD at capture | `3922ed754993b39695fe896718d60801af8dd759` (equal to the replay pin) |
| Main HEAD at receipt finalization | `f0f52fa77fc86ce221b8e9e597864bc6d6f2fb48` (orchestrator landings incl. L55 receipt `e17721d8` folded mid/after session; `merge-base --is-ancestor 3922ed75 HEAD` exit 0). The replay ran entirely in the detached worktree at the pin, so post-pin commits do not enter the run population. |
| Interpreter | `J:\GitHub\nexus\.venv\Scripts\python.exe` — Python 3.12.10, pytest 9.2.0, loguru 0.8.0, aiohttp 3.14.5 (captured fresh in `environment-pins.txt`; matches L44 pins) |
| Harness | `scripts/safe_pytest.py` at the replay pin |
| Canonical invocation | cwd = worktree; `PYTHONIOENCODING=utf-8`; `LOGR_FACTS` = fresh provisioned temp path (`provision_logr_facts()`, path recorded in `f2-logr-facts-path.txt`, not a secret); `-B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests` (L44-canonical, reproduced verbatim) |

### Harness deviation (disclosed; aborted run preserved)

The dispatched literal command string (`... -p pytest_asyncio.plugin` with **no target**) cannot
collect the population: `safe_pytest.py:172` (`args = list(sys.argv[1:]) or ["tests"]`) applies
the `tests` default only when argv is empty; with flags present pytest received no path. The
literal string was run once and produced `no tests ran in 0.69s`, exit 5 — preserved verbatim as
`deviation-aborted-literal-dispatch-command-stdout.txt` / `...-exitcode.txt`. The orchestrator's
mid-lane correction (citing L55's Run 0 observation) directed the L44/L55-canonical invocation
above for the floor-comparison run. This matches L55's disclosed Run 0 / Run A / Run B pattern.

## 2. Evidence inventory

Directory: `docs/web-control-centre/evidence/fullsuite-replay-post-l54-l58-20261211/` (new files
only; no sealed evidence or register touched). Machine-readable manifest:
`hash_manifest_sha256.txt` in that directory — SHA-256 over the other files, format
`hash␠␠filename` (filenames relative to the evidence directory), excluding itself.

| File | Role |
|---|---|
| `full-suite-stdout.txt` | Captured full-suite stdout (canonical invocation) |
| `full-suite-exit.txt` | `EXITCODE=1 WALL_SECONDS=96.25` |
| `environment-pins.txt` | Interpreter/library pins at run time |
| `f2-logr-facts-path.txt` | Fresh provisioned `LOGR_FACTS` temp path used by the run |
| `pin-worktree-record.txt` | Pin, isolation, concurrency and deviation record |
| `delta-reconciliation.md` | Commit-by-commit delta attribution + verbatim floor comparison |
| `deviation-aborted-literal-dispatch-command-stdout.txt` | Aborted literal-dispatch run (0 collected, exit 5), verbatim |
| `deviation-aborted-literal-dispatch-command-exitcode.txt` | Exit code of the aborted run (`5`) |

## 3. Captured results (verbatim from `full-suite-stdout.txt` / `full-suite-exit.txt`)

- Summary line: `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 92.00s (0:01:32)`
- `EXITCODE=1 WALL_SECONDS=96.25` (exit 1 = pytest failure signal from the 7 floor failures)
- Guard line 1 (verbatim): `Packaged imports: <repo>/src/nexus; offline guard active` — the
  literal `<repo>` placeholder is expected `safe_pytest.py` behavior (line 171), matching the
  L44 receipt and the dispatch-correction note. The dispatch's paraphrase
  `Packaged imports: <worktree>\src\nexus` describes the same guard output; the script prints
  the literal placeholder, and the packaged-import assertion (line 170, `nexus.__file__`
  relative to worktree `src/`) held — no `Non-packaged import` error was raised.
- Guard line 2 (verbatim): `Offline guard blocked events: []` — **empty; no run-integrity failure.**
- Cleanup note recurred (best-effort path, as in L41/L44): `Note: isolated tempdir cleanup incomplete (PermissionError); exit code reflects the pytest result`

## 4. Floor check — 7/7 verbatim, zero new failures

Failed nodes in this run (lines 237–243, worktree-absolute paths normalized to
worktree-relative), compared against L44 lines 237–243 with `Compare-Object`
(path prefixes normalized; `H:\nexus-fullsuite-l44-wt\` → `H:\nexus-l58-wt\`):

1. `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]`
2. `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]`
3. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]`
4. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]`
5. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]`
6. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]`
7. `tests\test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`

- **Exact set equality with L44, same order: 7/7 verbatim. ZERO new failures.**
- The 7 failures are exactly the known AMBIGUOUS-H12 pin-drift floor (L44 §3.3, L41 §4).
  **These remain OPEN / known-HOLD; this receipt claims no resolution and closes no gate.**

## 5. Delta reconciliation (full detail in `delta-reconciliation.md`)

| Run | Pin | failed | passed | skipped | deselected | warnings |
|---|---|---|---|---|---|---|
| L44 (2026-12-10) | `bd7145e9` | 7 | 3850 | 8 | 4 | 6 |
| L55 Run B (landed, `e17721d8`) | `4fa73187` (pre-change) | 7 | 3850 | 8 | 4 | 6 |
| **L58 (this run)** | `3922ed75` (post-L54) | 7 | 3850 | 8 | 4 | 6 |

- **Totals identical across all three runs**; elapsed differences (89.12s / 91.38s / 92.00s)
  are environmental (concurrent-lane contention observed).
- `bd7145e9..3922ed75` = 17 commits: **16 docs-only** (all paths under
  `docs/web-control-centre/`) + **1 source** (`3922ed75`, L54: one HTML attribute
  `tabindex=-1` on `#main` in `src/nexus/management/static/index.html` and its `nexus/` mirror,
  plus `tests/test_management_visual_contract.py` +4 lines extending existing tests — no `def test_`
  or `parametrize` additions, verified by diff pattern scan). Δpassed = 0 is therefore fully
  explained; no residual.
- L54's asset change did not perturb the failure set: the 7 floor nodes failed identically
  before and after, and no passing node flipped.
- L55 comparison: its receipt had landed by finalization (`e17721d8`); figures cited from the
  committed receipt and the orchestrator disclosure. L55's evidence dir was not read mid-flight.

## 6. Harness integrity and credential scan

- Both guard lines printed verbatim; blocked-events list empty (§3). No STOP condition triggered.
- Credential scan (L41 §10 criteria) over every evidence file: assignment-candidate pattern
  `(?i)\b(password|passwd|token|secret|credential|passphrase|api[_-]?key)\b\s*[:=]\s*\S` →
  **0 candidates**. No credential literal was written by this lane. (`LOGR_FACTS` is a temp
  path, not a secret; only the path is recorded.)

## 7. Boundary attestation

- Write boundary honored — exactly two new paths in the repo:
  `docs/web-control-centre/fullsuite-replay-post-l54-l58-receipt-20261211.md` (this file) and
  `docs/web-control-centre/evidence/fullsuite-replay-post-l54-l58-20261211/` (§2).
- No production source, test, sealed evidence, or historical manifest was modified.
- No commit, push, merge, release, deployment, or live VPN operation performed.
- All runs executed from the isolated worktree `H:\nexus-l58-wt`; the main working tree was
  never used for any run.
- Scratch worktree removed after the run: `git worktree remove --force H:\nexus-l58-wt`
  (exit 0; worktree no longer listed).
- Main-tree `git status --porcelain` at lane start showed only two untracked evidence dirs
  (`container-lifecycle-followup-l51r-20261211/`, `installed-regression-q01-l55-20261211/`).
  At finalization it shows: this lane's two output paths (receipt + evidence dir); four
  untracked evidence dirs from concurrent lanes (`favicon-401-resolution-l57-20261211/`,
  `installed-browser-replay-full-l45c-20261211/`, `upgrade-rollback-h02-l60-20261211/`) plus
  the two start-time dirs no longer listed (landed or removed by the orchestrator); and
  ` M nexus/management/static/index.html`, ` M src/nexus/management/static/index.html`,
  ` M tests/test_management_visual_contract.py`. **These three modified files are NOT this
  lane's outputs** — this lane wrote nothing in the main working tree (all runs and the plugin
  copy were confined to `H:\nexus-l58-wt`); they appeared during the session from concurrent
  lane activity. Recorded verbatim, not attributed beyond observation. Main HEAD at
  finalization: `61a952f9032ef4d76db8f4928d6a1caddc5d3edd` (orchestrator landings continued
  past the §1 finalization capture `f0f52fa7...`; replay population unaffected — detached
  worktree at the pin).

## 8. HOLD gates — unchanged

The 7 AMBIGUOUS-H12 pin-drift failures remain **OPEN / known-HOLD**. Nothing in this receipt
resolves them, certifies any method, or accepts any gate by inference. The deployment and
native-method holds remain separate and untouched. H12 gate closure remains blocked pending
its own qualified disposition.

## 9. Deviations (recorded, none material)

1. **Dispatched literal command could not collect** (no test target in argv; exit 5, 0 tests).
   Preserved verbatim as evidence; the L44-canonical invocation was used for the floor
   comparison per the orchestrator correction. See §1.
2. **Guard-line paraphrase:** dispatch expected `Packaged imports: <worktree>\src\nexus`; the
   harness prints the literal `<repo>` placeholder (expected behavior per L44 receipt §3.1 /
   deviation 4 and the dispatch correction itself). Verbatim output recorded in §3.
3. **Tempdir cleanup PermissionError note** recurred — same best-effort handling as L41/L44;
   exit codes remain faithful to pytest results.
4. **Main HEAD drift mid/post-session**: HEAD moved from `3922ed75` (lane start / replay pin)
   to `f0f52fa77fc86ce221b8e9e597864bc6d6f2fb48` by receipt finalization (orchestrator
   landings folded in between); recorded in §1. Replay population unaffected — the run executed
   entirely in the detached worktree at the pin, and `3922ed75` is an ancestor of the
   finalization HEAD (`merge-base --is-ancestor` exit 0, observed).