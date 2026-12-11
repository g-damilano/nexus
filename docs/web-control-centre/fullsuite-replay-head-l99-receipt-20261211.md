# Full-Suite Replay at Current HEAD (Receipt, Lane L99 / VALIDATE)

- **Lane:** L99 (VALIDATE), branch `feature/web-control-centre-v01`
- **Date:** 2026-12-11
- **Authorship:** single-agent verification. **No independent-agent review is claimed.**
- **Scope:** FRESH full-suite replay at current HEAD (`d27acafb0140dbdea6d2d90715acbe872ec34c70`,
  ≥ `d448a04f` as dispatched and `195ef60d` as ancestor-checked) in a fresh isolated worktree,
  per the never-reuse-reported-results discipline. Result feeds the terminal blocker report's
  §2.3 and the Q01/Q02 picture. **Observed: 7 failed / 4009 passed / 8 skipped / 4 deselected —
  exactly the dispatched expectation 4008+1; failure set IDENTICAL-SET to the L81 recorded
  floor (the 7 AMBIGUOUS-H12 pin-drift names).** Exact counts, exit code, guard lines, the
  failure-name comparison and the +1 attribution are captured in §2–§5. **No commit, push,
  merge, deployment, or live VPN operation was performed by this lane; the orchestrator is sole
  committer.** No source, test, register, ledger, or other lane's artifact was edited; the only
  paths written are this receipt and its evidence dir (§9 records one stray-file incident, fully
  reverted, no tracked file touched). **No gate closure is claimed; the H12 gate stays OPEN and
  the 7 failures stay AMBIGUOUS/HOLD regardless of these totals.**

## 1. Identity pins

| Item | Value |
|---|---|
| Replay worktree | `H:\nexus-l99-wt` (fresh detached worktree at the pin; removed after the run, §7) |
| Replay pin (HEAD at pin time) | `d27acafb0140dbdea6d2d90715acbe872ec34c70` — `git log -1 --format="%H"` in the main repo; lane-start HEAD was `d448a04f` (dispatch's "d448a04f or later" satisfied); `merge-base --is-ancestor 195ef60d HEAD` exit 0 |
| Worktree HEAD (replay point) | `d27acafb0140dbdea6d2d90715acbe872ec34c70` (verified via `rev-parse` inside the worktree) |
| Worktree state during run | clean except untracked campaign plugin `zt_real_loguru.py` (copied read-only from `H:\nexus-fullsuite-wt`; source untouched) |
| Plugin SHA-256 (source and copy) | `c56915f7e8765fe99f28c3dafcc5607464f39e7070696e6806aed7c45a279934` — matches the campaign pin quoted in the dispatch (`c56915f7…279934`) and the L44/L58/L81 records; computed fresh, verified before and after copy (`plugin-hash-verification.txt`) |
| Main repo | `H:\nexus-wcc-v01`, branch `feature/web-control-centre-v01`. Main HEAD observed `cfd7d105` at cleanup and `1a377907` at receipt finalization (orchestrator landings continued mid-session; `d27acafb` is an ancestor of both — ancestor checks exit 0). Concurrent-lane untracked artifacts (L94/L96/L97/L98 dirs, review receipts) observed and never touched (`pin-worktree-record.txt`) |
| Interpreter | `J:\GitHub\nexus\.venv\Scripts\python.exe` — Python 3.12.10, pytest 9.2.0, loguru 0.8.0, aiohttp 3.14.5 (captured fresh; matches L44/L58/L81 pins, `environment-pins.txt`) |
| Harness | `scripts/safe_pytest.py` at the replay pin (worktree copy) |

## 2. Evidence inventory

Directory: `docs/web-control-centre/evidence/fullsuite-replay-head-l99-20261211/` (new files
only). Machine-readable manifest: `hash_manifest_sha256.txt` — SHA-256 over the other files in
that directory (format `hash␠␠filename`, excluding itself).

| File | Role |
|---|---|
| `full-suite-stdout.txt` | Full-suite stdout+stderr capture (canonical invocation) |
| `full-suite-exit.txt` | `EXITCODE=1 WALL_SECONDS=100.02` |
| `environment-pins.txt` | Interpreter/library pins captured fresh at run time |
| `f2-logr-facts-path.txt` | Fresh provisioned `LOGR_FACTS` temp path (path only, not a secret) |
| `plugin-hash-verification.txt` | Plugin SHA-256 verification (source, copy, expected pin) |
| `pin-worktree-record.txt` | Pin, isolation, concurrency, HEAD-drift record |
| `delta-reconciliation.md` | Δpassed +1 attribution vs the L81 floor |
| `failure-names-l99.txt` | The 7 failed test node names from this run (worktree-relative) |
| `floor-reference-l81.txt` | The 7 L81 floor names, transcribed from the L81 receipt §4 (byte copy of the L81 `failure-names-l81.txt`) |
| `failure-name-comparison.txt` | Compare-Object verdict: IDENTICAL-SET |
| `worktree-lifecycle.txt` | Worktree creation/run/removal verification |
| `credential-scan.txt` | Credential-assignment-candidate scan over this lane's files |

## 3. Captured results

Invocation (verbatim form; population = full suite `tests`, exactly as the L81 receipt records):

- cwd: `H:\nexus-l99-wt` (the isolated worktree — no test ever ran in the main tree)
- env: `LOGR_FACTS` = fresh per-run temp path from
  `scripts/management_replay_preformat_provision.py::provision_logr_facts()` (path in
  `f2-logr-facts-path.txt`); `PYTHONPATH` prepended with the plugin dir per the recorded
  invocation pattern; `PYTHONIOENCODING='utf-8'`
- command: `& J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts\safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests`
  (stdout+stderr merged to `full-suite-stdout.txt`; `$LASTEXITCODE` and stopwatch wall seconds
  recorded to `full-suite-exit.txt`)

Results:

- Summary line (verbatim): `7 failed, 4009 passed, 8 skipped, 4 deselected, 6 warnings in 96.22s (0:01:36)`
- `EXITCODE=1 WALL_SECONDS=100.02` (exit 1 = pytest failure signal from the 7 floor failures)
- Guard line 1 (verbatim, stdout): `Packaged imports: <repo>/src/nexus; offline guard active` —
  the `<repo>` placeholder is expected `safe_pytest.py` behavior (ROOT-relative print); the
  packaged-import assertion held.
- Guard line 2 (verbatim, stdout): `Offline guard blocked events: []` — **empty; no run-integrity failure.**
- Cleanup note recurred (best-effort path, as in L41/L44/L58/L81): `Note: isolated tempdir cleanup
  incomplete (PermissionError); exit code reflects the pytest result`
- **No STOP condition triggered:** both guards held and the population matched the L81 form
  (4 deselected = the harness's NETWORK_TESTS exclusions; 8 skipped unchanged).

## 4. Totals vs the dispatched expectation, and failure-set comparison

| Metric | Expected (dispatch) | Observed (this run) | Verdict |
|---|---|---|---|
| failed | 7 (AMBIGUOUS-H12 pin-drift set) | 7 | match |
| passed | 4009 (4008 + c81249e9's +1) | **4009** | match |
| skipped | 8 | 8 | match |
| deselected | 4 | 4 | match |
| failure names | the 7 L81-floor names | the same 7, same order | **IDENTICAL-SET** |

Failed nodes (worktree-absolute paths normalized to worktree-relative; exact test IDs):

1. `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]`
2. `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]`
3. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]`
4. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]`
5. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]`
6. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]`
7. `tests\test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`

- Compare-Object against the L81 recorded floor (`floor-reference-l81.txt`): **empty output —
  IDENTICAL-SET** (`failure-name-comparison.txt`). Zero new failures, zero disappeared names.
  Composition matches the dispatch's description: A02 projection ×2, batch composition ×4,
  94-file inventory ×1.
- Corroboration: the normalized failure-name files are **byte-identical** between this run and
  L81 — `failure-names-l99.txt` and L81's `failure-names-l81.txt` share SHA-256
  `e836cafb19f0a984f59e7157739be47d9d70995f4a7ff911ce899c1210f4f2b0` (visible in both
  manifests), so the set equality holds at byte level, not merely name-normalization level.
- **The 7 failures remain the known AMBIGUOUS-H12 pin-drift set. They stay OPEN / known-HOLD;
  this receipt claims no resolution and closes no gate.**

## 5. Delta reconciliation vs the L81 floor

| Run | Pin | failed | passed | skipped | deselected |
|---|---|---|---|---|---|
| L81 (floor) | `195ef60d` | 7 | 4008 | 8 | 4 |
| **L99 (this run)** | `d27acafb` | 7 | **4009** | 8 | 4 |

- Δpassed = **+1, fully attributed, residual 0** (`delta-reconciliation.md`): `c81249e9` adds
  exactly one test function (`test_module_has_no_dynamic_import_or_code_execution_vectors` in
  `tests/test_management_topology_preflight.py`); `846937d2` updates one pre-existing assertion
  value (no count change). The range `195ef60d..d27acafb` = 32 commits, of which only those two
  touch `tests/`/`scripts/` (verified by path-scoped `git log` and `git diff --stat`);
  `pyproject.toml`/`conftest.py` diffs are empty. All new tests passed.

## 6. Harness integrity and credential scan

- Provisioning followed the L81/L58 pattern exactly: `LOGR_FACTS` provisioned fresh per run via
  `scripts/management_replay_preformat_provision.py::provision_logr_facts()` (path recorded in
  `f2-logr-facts-path.txt`; a temp path, not a secret). Plugin hash verified before use
  (`plugin-hash-verification.txt`).
- Guard lines verbatim in §3; blocked-events list empty. No STOP condition triggered.
- Credential scan (L41 §10 criteria, assignment-candidate pattern
  `(?i)\b(password|passwd|token|secret|credential|passphrase|api[_-]?key)\b\s*[:=]\s*\S`) over
  every file this lane wrote (receipt + all evidence files): **0 candidates**
  (`credential-scan.txt`). No credential literal was written by this lane.

## 7. Boundary and cleanup

- Write boundary honored — exactly two new paths in the repo: this receipt and the evidence dir.
  No source, test, sealed evidence, register, ledger, CURRENT-STATUS, or other lane's artifact
  modified or created (§9 records the one stray-file incident, fully reverted).
- No commit, push, merge, release, deployment, or live VPN operation performed; orchestrator is
  sole committer. No docker; `nexus-preview` / `nexus-state` untouched; no network.
- The run executed entirely from the isolated worktree `H:\nexus-l99-wt`; the main working tree
  was never used for any run (concurrent-lane artifacts preserved — `pin-worktree-record.txt`).
- Cleanup: `git worktree remove --force H:\nexus-l99-wt` → exit 0; `git worktree list` no longer
  lists it; `Test-Path H:\nexus-l99-wt` → False (`worktree-lifecycle.txt`). The plugin copy lived
  only inside the worktree and was removed with it; no temp run artifacts remain; the main-repo
  status shows no `zt_real_loguru.py` or test-run residue.

## 8. HOLD gates — unchanged

The 7 AMBIGUOUS-H12 pin-drift failures remain **OPEN / known-HOLD**. This receipt establishes a
fresh numeric point (4009 @ `d27acafb`) for future delta-reconciliation only; it resolves
nothing, certifies no method, and accepts no gate by inference. The H12 gate closure still
requires its own qualified disposition. The deployment and native-method holds remain separate
and untouched. Findings herein are advisory to the orchestrator.

## 9. Deviations (recorded)

1. **Stray-file incident (process, fully reverted):** during receipt drafting this lane
   accidentally wrote `docs/web-control-centre/docs-placeholder-check.md` (a one-line
   placeholder) outside the write boundary. It was deleted immediately
   (`Remove-Item`, verified `Test-Path` → False) before any other write; `git status --porcelain`
   confirms no tracked file was modified and the only lane paths are this receipt and the
   evidence dir. No content of value was involved; disclosed for the record.
2. **Mid-session HEAD drift (docs-only):** lane-start HEAD `d448a04f` → pin-time `d27acafb`
   (orchestrator status-fold + dispatch landing; the dispatch itself) → `cfd7d105` at cleanup →
   `1a377907` at receipt finalization (orchestrator landings throughout). The replay ran at
   `d27acafb` in the detached worktree; `195ef60d` and `d27acafb` are ancestors of both later
   HEADs (ancestor checks exit 0). Replay population unaffected — verified the
   `195ef60d..d27acafb` range's only code/test-touching commits are `c81249e9` and `846937d2`.
3. **Tempdir cleanup PermissionError note recurred** — same best-effort handling as
   L41/L44/L58/L81; exit codes remain faithful to the pytest result.
4. **Evidence encoding normalization (lossless, disclosed):** the raw PowerShell `*>` capture
   was written UTF-16LE (redirect default); it was re-encoded to UTF-8 with BOM to match the
   campaign evidence format (L81's capture is UTF-8 BOM). Text content verified unchanged: same
   258 lines, same line numbers for both guard lines (15, 257) and the summary (256), all 7
   FAILED lines intact. `hash_manifest_sha256.txt` was regenerated after the conversion.