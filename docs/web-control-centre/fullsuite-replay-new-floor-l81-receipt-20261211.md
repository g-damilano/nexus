# Full-Suite Replay — NEW Regression Floor (Receipt, Lane L81 / VALIDATE)

- **Lane:** L81 (VALIDATE), branch `feature/web-control-centre-v01`
- **Date:** 2026-12-11
- **Authorship:** single-agent verification. **No independent-agent review is claimed.**
- **Scope:** canonical full-suite replay at current HEAD (`195ef60dbd601e7df58e46ab79941d297c00d561`,
  ≥ `b7d01b27` as required) in a fresh isolated worktree, establishing the NEW regression floor
  after the test-bearing landings since the last canonical replay (L58 at `3922ed75`:
  7 failed / 3850 passed / 8 skipped / 4 deselected). Exact counts, exit code, guard lines and a
  failure-name comparison against the L58 recorded floor are captured in §2–§5.
  **No commit, push, merge, deployment, or live VPN operation was performed by this lane; the
  orchestrator is sole committer.** No source, test, or doc file outside this receipt and its
  evidence dir was edited. The register was untouched. **No gate closure is claimed; the H12 gate
  stays OPEN** — a replay establishing a floor does not close it.

## 1. Identity pins

| Item | Value |
|---|---|
| Replay worktree | `H:\nexus-l81-wt` (fresh detached worktree at the pin; removed after the run, §7) |
| Replay pin (HEAD at lane start) | `195ef60dbd601e7df58e46ab79941d297c00d561` — `git rev-parse HEAD` in the main repo; `merge-base --is-ancestor b7d01b27 HEAD` exit 0 |
| Worktree HEAD (replay point) | `195ef60dbd601e7df58e46ab79941d297c00d561` (verified via `rev-parse` inside the worktree) |
| Worktree state during run | clean except untracked campaign plugin `zt_real_loguru.py` (copied read-only from `H:\nexus-fullsuite-wt`; source untouched) |
| Plugin SHA-256 (source and copy) | `c56915f7e8765fe99f28c3dafcc5607464f39e7070696e6806aed7c45a279934` — matches the L44/L58 pin; verified before and after copy (`plugin-hash-verification.txt`) |
| Main repo | `H:\nexus-wcc-v01`, branch `feature/web-control-centre-v01` |
| Main HEAD at finalization | `fd7838eb` (orchestrator landings `eec97d6a`, `846937d2`, `fd7838eb` folded mid-session; `195ef60d` is an ancestor). Replay population unaffected — the run executed entirely in the detached worktree at the pin. Concurrent-lane (L79/L80/L73/L45c) uncommitted work in the main tree was observed and never touched (`pin-worktree-record.txt`). |
| Interpreter | `J:\GitHub\nexus\.venv\Scripts\python.exe` — Python 3.12.10, pytest 9.2.0, loguru 0.8.0, aiohttp 3.14.5 (captured fresh; matches L44/L58 pins, `environment-pins.txt`) |
| Harness | `scripts/safe_pytest.py` at the replay pin |

## 2. Evidence inventory

Directory: `docs/web-control-centre/evidence/fullsuite-replay-new-floor-l81-20261211/` (new files
only). Machine-readable manifest: `hash_manifest_sha256.txt` — SHA-256 over the other files in
that directory (format `hash␠␠filename`), excluding itself.

| File | Role |
|---|---|
| `full-suite-stdout.txt` | Full-suite stdout capture (canonical invocation) |
| `full-suite-exit.txt` | `EXITCODE=1 WALL_SECONDS=91.91` |
| `environment-pins.txt` | Interpreter/library pins at run time |
| `f2-logr-facts-path.txt` | Fresh provisioned `LOGR_FACTS` temp path (path only, not a secret) |
| `plugin-hash-verification.txt` | Plugin SHA-256 verification (source, copy, expected pin) |
| `pin-worktree-record.txt` | Pin, isolation, concurrency, main-HEAD drift record |
| `delta-reconciliation.md` | Commit-by-commit Δpassed attribution vs L58 |
| `failure-names-l81.txt` | The 7 failed node names from this run (worktree-relative) |
| `floor-reference-l58.txt` | The 7 L58 floor names, transcribed from the committed L58 receipt §4 |
| `failure-name-comparison.txt` | Compare-Object verdict: IDENTICAL-SET |
| `worktree-lifecycle.txt` | Worktree creation/run/removal verification |
| `credential-scan.txt` | Credential-assignment-candidate scan over this lane's files |

## 3. Captured results (verbatim from `full-suite-stdout.txt` / `full-suite-exit.txt`)

- Summary line: `7 failed, 4008 passed, 8 skipped, 4 deselected, 6 warnings in 88.41s (0:01:28)`
- `EXITCODE=1 WALL_SECONDS=91.91` (exit 1 = pytest failure signal from the 7 floor failures)
- Guard line 1 (verbatim): `Packaged imports: <repo>/src/nexus; offline guard active` — the
  literal `<repo>` placeholder is expected `safe_pytest.py` behavior (line 171), matching the
  dispatch expectation and the L44/L58 receipts; the packaged-import assertion held.
- Guard line 2 (verbatim): `Offline guard blocked events: []` — **empty; no run-integrity failure.**
- Cleanup note recurred (best-effort path, as in L41/L44/L58): `Note: isolated tempdir cleanup
  incomplete (PermissionError); exit code reflects the pytest result`

## 4. NEW regression floor and failure-name comparison vs L58

**NEW floor at pin `195ef60d`: 7 failed / 4008 passed / 8 skipped / 4 deselected (6 warnings), exit 1.**

Failed nodes in this run (worktree-absolute paths normalized to worktree-relative), compared
against the L58 recorded floor (L58 receipt §4; transcription in `floor-reference-l58.txt`) with
`Compare-Object` (`failure-name-comparison.txt`):

1. `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]`
2. `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]`
3. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]`
4. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]`
5. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]`
6. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]`
7. `tests\test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`

- **Verdict: IDENTICAL-SET — exact 7/7 set equality with the L58 floor, same order. ZERO new
  failures, zero disappeared names.** Compare-Object output empty.
- The 7 failures remain the known AMBIGUOUS-H12 pin-drift floor. **They stay OPEN / known-HOLD;
  this receipt claims no resolution and closes no gate.**

## 5. Delta reconciliation (full detail in `delta-reconciliation.md`)

| Run | Pin | failed | passed | skipped | deselected |
|---|---|---|---|---|---|
| L58 | `3922ed75` | 7 | 3850 | 8 | 4 |
| **L81 (this run)** | `195ef60d` | 7 | **4008** | 8 | 4 |

- Δpassed = +158, fully attributed: `3922ed75..195ef60d` = 36 commits, of which 28 are
  docs-only and 8 touch code/test paths (`838163b8` +1, `14792366` +8, `d1fa5461` +71,
  `3f4c643b` +42, `4b50f056` +28, `4568e8e2` +3, `cd02c16d` +3, `56c80890` +2). Sum = 158 =
  Δpassed exactly; no residual. All 158 new tests passed.
- Dispatch context named four test-bearing commits (`4568e8e2`, `cd02c16d`, `56c80890`, and
  docs-only `b7d01b27`); the range additionally contains the five earlier landings
  (`838163b8`, `14792366`, `d1fa5461`, `3f4c643b`, `4b50f056`), consistent with the L69 memo's
  staleness flags. Recorded as observation, not a discrepancy in the run.

## 6. Harness integrity and credential scan

- Provisioning followed the L58 pattern exactly: `LOGR_FACTS` provisioned fresh per run via
  `scripts/management_replay_preformat_provision.py::provision_logr_facts()` (path recorded in
  `f2-logr-facts-path.txt`; a temp path, not a secret). Plugin hash verified before use
  (`plugin-hash-verification.txt`).
- Guard lines verbatim in §3; blocked-events list empty. No STOP condition triggered.
- Credential scan (L41 §10 criteria, assignment-candidate pattern
  `(?i)\b(password|passwd|token|secret|credential|passphrase|api[_-]?key)\b\s*[:=]\s*\S`) over
  every file this lane wrote: **0 candidates** (`credential-scan.txt`). No credential literal was
  written by this lane.

## 7. Boundary and cleanup

- Write boundary honored — exactly two new paths in the repo: this receipt and the evidence dir
  (§2). No source, test, sealed evidence, register, or historical manifest modified.
- No commit, push, merge, release, deployment, or live VPN operation performed; orchestrator is
  sole committer. No docker; `nexus-preview` / `nexus-state` untouched.
- All runs executed from the isolated worktree `H:\nexus-l81-wt`; the main working tree was never
  used for any run (concurrent-lane uncommitted work preserved — `pin-worktree-record.txt`).
- Cleanup: `git worktree remove --force H:\nexus-l81-wt` → exit 0; `git worktree list` no longer
  lists it; `Test-Path H:\nexus-l81-wt` → False (`worktree-lifecycle.txt`). The plugin copy lived
  only inside the worktree and was removed with it; no repo residue remains.

## 8. HOLD gates — unchanged

The 7 AMBIGUOUS-H12 pin-drift failures remain **OPEN / known-HOLD**. This receipt establishes the
new numeric floor for future delta-reconciliation only; it resolves nothing, certifies no method,
and accepts no gate by inference. The deployment and native-method holds remain separate and
untouched. H12 gate closure still requires its own qualified disposition.

## 9. Deviations (recorded, none material)

1. **Dispatch-named commit set vs observed range:** the dispatch listed four test-bearing commits
   since L58; the actual `3922ed75..195ef60d` range contains eight code/test-touching commits
   (five additional landings predate the dispatch's named set but postdate the L58 pin). Δpassed
   is fully reconciled across all eight (§5). No run deviation.
2. **Main HEAD drift mid-session:** `195ef60d` → `fd7838eb` by finalization (orchestrator
   landings); replay population unaffected (detached worktree at the pin; ancestor check exit 0).
3. **Tempdir cleanup PermissionError note** recurred — same best-effort handling as
   L41/L44/L58; exit codes remain faithful to the pytest result.
