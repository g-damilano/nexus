# Full-Suite Replay Verification Post-L22 — Receipt

- **Lane:** L23b (VALIDATE / EVIDENCE), branch `feature/web-control-centre-v01`
- **Date:** 2026-12-10
- **Authorship:** single-agent verification. **No independent-agent review is claimed.**
- **Scope of this lane:** verify the full-suite replay captured at HEAD `896b1c0c` in
  isolated worktree `H:\nexus-fullsuite-wt`; classify each failure in-set (known L17
  pin-drift set) vs out-of-set; diagnose the earliest cause of every out-of-set failure;
  confirm harness integrity; propose disposition. No commit, push, merge, deployment,
  or live VPN operation was performed by this lane. All numbers in this receipt derive
  from the captured stdout/exit artifacts and targeted re-runs of explicit out-of-set
  nodes; nothing is asserted from memory or from earlier reported results.

## 1. Identity pins

| Item | Value |
|---|---|
| Replay worktree | `H:\nexus-fullsuite-wt` |
| Worktree HEAD (replay point) | `896b1c0caf6274579dd36fa5c8373139234cc0de` |
| Worktree state at verification | clean except untracked campaign plugin `zt_real_loguru.py` (preserved, not removed) |
| Main repo | `H:\nexus-wcc-v01`, branch `feature/web-control-centre-v01` |
| Main HEAD at capture time | `f9be1c870ec2a2e2fcbca15f4a832aa06ffaf0ff` |
| Main HEAD at verification time | `f7310564c6417dd7202d895c4750f085f0a07fff` (advanced by `e0eaa814`, `b6b18a92`, `fca0ff9b`-era documentation commits; `f9be1c87` confirmed ancestor via `merge-base --is-ancestor`) |
| Interpreter | `J:\GitHub\nexus\.venv\Scripts\python.exe` (python 3.12.10, pytest 9.2.0, loguru 0.8.0, aiohttp 3.14.5 — environment as recorded in `regression-verification-20261209-v1.md`) |
| Harness | `scripts/safe_pytest.py` at replay HEAD (L22-remediated; see §6) |

Identity nuance: between capture and this verification the main repo advanced three
commits (documentation/index only, per their stats). The replay pin `896b1c0c` is
unchanged, and the Dockerfile gap diagnosed in §5.1 is unfixed at **both** main HEADs
(`git show 896b1c0c:docker/Dockerfile.debian` and `git show f7310564:docker/Dockerfile.debian`
each emit `CMD ["pytest", "-q"]`).

## 2. Evidence inventory (SHA-256, re-verified 2026-12-10)

Directory: `docs/web-control-centre/evidence/integration-replay-post-l22-20261209/`
(new files only; the two capture files were never edited in place).

| File | SHA-256 | Bytes | Role |
|---|---|---|---|
| `full-suite-exit.txt` | `D487C7F2A92AF44C6C629F3CF9642C011BECB00F8FE44109C17DF13560548F78` | 31 | Captured exit/wall: `EXITCODE=1 WALL_SECONDS=95.54` |
| `full-suite-stdout.txt` | `CE79DF895358673B7C0D74FB82A32FC12BDA013521853B4AF75F89882089A462` | 43450 | Captured full-suite stdout |
| `rerun-docker-cmd-node-20261210.txt` | `F204944F30C51B6EB13BEC255111639F24ED0B694A335150E58E93D6C6CD1CF2` | 2630 | Targeted re-run, docker CMD node (§5.1) |
| `rerun-preformat-node-20261210.txt` | `D9B97895CAB6A6D9AD9755F19A70F868027ABC90D46BFA4232B957F143610119` | 2175 | Targeted re-run, preformat node, **no plugin** (control; §5.2) |
| `rerun-preformat-node-realloguru-20261210.txt` | `FDC08B4DCDD4B6D7CFEA10916864906D27746BDD24E483E23B93F5C1C6554737` | 4005 | Targeted re-run, preformat node, **with `-p zt_real_loguru`** (faithful reproduction; §5.2) |

Hashes recomputed at verification time match the values recorded when the files were
created; the two capture files are byte-stable.

## 3. Captured result (verbatim from `full-suite-stdout.txt` / `full-suite-exit.txt`)

- Summary line: `9 failed, 3604 passed, 8 skipped, 4 deselected, 6 warnings in 91.36s (0:01:31)`
- Exit/wall: `EXITCODE=1 WALL_SECONDS=95.54`
- `Offline guard blocked events: []`
- Harness note present: `Note: isolated tempdir cleanup incomplete (PermissionError); exit code reflects the pytest result` (handled best-effort path; see §6)

## 4. Failure enumeration and classification

All nine `FAILED` node ids, verbatim from captured stdout, with classification:

| # | Node | Class | Basis |
|---|---|---|---|
| 1 | `tests\test_docker_source_gaps.py::test_dockerfile_default_cmd_starts_management_application` | **OUT-OF-SET** | Test added by `2d8fcadc`, which is an ancestor of replay HEAD `896b1c0c` (`merge-base --is-ancestor` exit 0) but **not** of the L17 memo pin `eb9e7fda` (exit 1). Not in the L17 predicted set. |
| 2 | `tests\test_independent_preformat.py::test_foreign_exception_no_additional_format_callbacks` | **OUT-OF-SET** | Explicitly excluded by the L17 memo as harness-gated; environment dependency, see §5.2. |
| 3 | `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]` | in-set | Predicted L17 drift set (AMBIGUOUS group) |
| 4 | `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]` | in-set | Predicted L17 drift set (AMBIGUOUS group) |
| 5 | `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]` | in-set | Predicted L17 drift set (AMBIGUOUS group) |
| 6 | `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]` | in-set | Predicted L17 drift set (AMBIGUOUS group) |
| 7 | `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]` | in-set | Predicted L17 drift set (AMBIGUOUS group) |
| 8 | `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]` | in-set | Predicted L17 drift set (AMBIGUOUS group) |
| 9 | `tests\test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed` | in-set | Predicted L17 drift set; captured extras on disk absent from the pinned expectation (`src/nexus/providers/library.py`, `README.md`, `.gitattributes`, `index.json`, `src/nexus/management/state_recreation.py`) — consistent with known drift |

**Set arithmetic.** The L17 memo (`pin-drift-disposition-20261209.md`) enumerated 8
drift failures at `eb9e7fda`: 7 AMBIGUOUS + 1 PIN-REFRESH-SAFE (container-gateway host
literal). The container node was refreshed by commit `87c2f2e0` (within
`eb9e7fda..896b1c0c`) and **no longer fails** — the drift-set prediction 8→7 held
exactly: the seven AMBIGUOUS nodes are the seven in-set failures above, with no extras
and none missing. The **total** failure count stayed at 9 because two out-of-set nodes
joined/remain: the docker spec-gap test (new since `eb9e7fda`) and the harness-gated
preformat node. This reconciles the CURRENT-STATUS note "predicted drop to 7 did not
hold": the drop held for the drift set; the total is 9 for the composition reasons above.

## 5. Diagnosis of the two out-of-set failures

### 5.1 Docker CMD node — FINDING (genuine spec gap, fix never committed)

- Frozen-oracle test `tests/test_docker_source_gaps.py::test_dockerfile_default_cmd_starts_management_application`
  asserts the image default must start the management application, not pytest
  (spec gap 1 from `docker-source-gaps-20261209.md`, the L20 BUILD receipt).
- Captured failure: `AssertionError` at `tests/test_docker_source_gaps.py:59`, with the
  assertion showing the default CMD is `"pytest", "-q"`.
- Earliest cause: the one-line fix (`CMD ["nexus-management"]`) was never committed.
  Commit `2d8fcadc` added the frozen-oracle tests **and** the BUILD receipt but never
  touched `docker/Dockerfile.debian` (verified: it still reads `CMD ["pytest", "-q"]`
  via `git show` at replay HEAD `896b1c0c` **and** at current main HEAD `f7310564`).
- Targeted re-run (`rerun-docker-cmd-node-20261210.txt`) reproduced the captured failure
  exactly: `assert '"pytest", "-q"' != '"pytest", "-q"'`, `AssertionError`,
  `1 failed`, `EXITCODE=1`.
- Conclusion: not drift, not harness — a real, known, still-unfixed source gap.
  Remediation belongs to the BUILD side (Dockerfile edit + its own receipt); outside
  this lane's write boundary.

### 5.2 Preformat node — FINDING (two-layer environment dependency)

The captured failure signature is a **call-phase** `KeyError: 'LOGR_FACTS'` at
`<frozen os>:714` on the line `Path(os.environ["LOGR_FACTS"]).write_text(...)`.
Diagnosis established a two-layer dependency:

1. **Import layer.** `src/nexus/observability/runtime_logs.py` line 13 does
   `from loguru._datetime import datetime as LoguruDatetime`, which requires **real**
   loguru. Under the dummy loguru shim installed by `tests/__init__.py`
   (`sys.modules.setdefault`), the import fails with
   `ModuleNotFoundError: No module named 'loguru._datetime'; 'loguru' is not a package`.
   The lane-mandated re-run **without** the plugin (`rerun-preformat-node-20261210.txt`)
   failed at **collection** with exactly this error → `EXITCODE=4` (control evidence).
2. **Environment layer.** The test body unconditionally writes to
   `os.environ["LOGR_FACTS"]` (line 53); the captured replay environment has no
   `LOGR_FACTS` (no such variable in the captured env dump) → call-phase
   `KeyError: 'LOGR_FACTS'`.

**Why the capture reached the call phase.** Reaching a call-phase KeyError proves real
loguru was already loaded in the captured run. The untracked campaign plugin
`zt_real_loguru.py` (present in the worktree, preloads real loguru) is the mechanism;
real loguru 0.8.0 is installed in the venv (`loguru._datetime` importable). Precedent:
`integration-campaign-20261209-v1.md` (line 38) records the full-suite invocation
pattern with `-p zt_real_loguru`, and `regression-verification-20261209-v1.md` records
the same plugin environment. A faithful re-run with `-p zt_real_loguru`
(`rerun-preformat-node-realloguru-20261210.txt`) reproduced the captured signature
exactly — `KeyError: 'LOGR_FACTS'`, `1 failed`, `EXITCODE=1`.

**Nuance (inference, stated explicitly).** The captured command line in stdout is
truncated, so plugin use **in the capture itself** is inferred from (a) the call-phase
signature being only reproducible with real loguru preloaded, (b) the campaign/receipt
precedent for the exact invocation pattern, and (c) exact faithful reproduction — not
directly observed. The deviation from the lane-mandated bare command for the faithful
re-run is documented here; it was used strictly as a diagnostic within the out-of-set
re-run allowance, with the no-plugin control run preserved as evidence.

**Correction to the L17 memo.** The memo excluded this node as "harness-gated on
LOGR_FACTS". The gating is actually **two-layered**: real-loguru import dependency
**plus** the `LOGR_FACTS` environment variable. Neither layer is drift.

- Conclusion: environment/harness dependency, not pin drift and not a harness
  regression. Follow-up options (outside this lane): provide `LOGR_FACTS` in the
  replay environment, or gate/skip the test when the variable is absent, and record
  the plugin requirement in the canonical replay-environment spec so future replays
  are deterministic rather than inferred.

## 6. Harness integrity

- `scripts/safe_pytest.py` at the replay HEAD is the L22-remediated version:
  `resolve_test_path_args` passes absolute paths/node ids through unchanged, and
  `best_effort_cleanup` implements the docstring rule "a locked file must never change
  the exit code".
- The `PermissionError` tempdir-cleanup note appears in the capture and in the faithful
  preformat re-run; it is the handled best-effort path and **did not alter any exit
  code** in the capture or in any of the three re-runs.
- Offline guard reported `Offline guard blocked events: []` in the capture and in all
  three re-runs — no blocked-event ambiguity.
- No bare root pytest was run in the main repo at any point; all re-runs targeted
  explicit absolute test paths in the worktree.

## 7. Exit-code fidelity statement

| Run | Expected | Observed | Faithful? |
|---|---|---|---|
| Capture (full suite) | 1 (9 failures) | `EXITCODE=1` | Yes |
| Docker node re-run | 1 (1 failure) | `EXITCODE=1` | Yes |
| Preformat re-run, no plugin | 4 (collection error) | `EXITCODE=4` | Yes (control) |
| Preformat re-run, with plugin | 1 (1 failure) | `EXITCODE=1` | Yes |

In every run the recorded exit code reflects the pytest result; the tempdir-cleanup
note never changed an exit code. Exit-code fidelity is confirmed for the capture and
for all targeted re-runs.

## 8. Disposition proposal

- **In-set (7 nodes): CONFIRMED drift-set fidelity.** The seven failing nodes are
  exactly the L17 predicted AMBIGUOUS set; the container-gateway node's absence is
  explained by its refresh in `87c2f2e0`. No new in-set failures, none missing. These
  remain **AMBIGUOUS** per the L17 disposition (sealed-evidence re-pin hold); this
  receipt does not alter that status.
- **Out-of-set (2 nodes): FINDING**, both with diagnosed earliest causes:
  1. Docker CMD — genuine unfixed spec gap; `CMD ["nexus-management"]` never committed;
     still unfixed at `896b1c0c` and at main HEAD `f7310564`. BUILD-side follow-up.
  2. Preformat — two-layer environment dependency (real-loguru preload + `LOGR_FACTS`);
     faithful reproduction matches the capture exactly. Replay-environment follow-up.

## 9. Boundaries observed

- Created: this receipt + three new re-run evidence files under the evidence directory.
- Not touched: the two capture files (byte-stable, hashes re-verified), any sealed
  evidence or acceptance registers, any source file, the worktree's tracked state.
- Not performed: commits, pushes, merges, deployments, live VPN operations, any edit
  to `zt_real_loguru.py` (preserved untracked in the worktree).

## 10. Follow-ups (outside this lane's authority)

1. BUILD: commit the Dockerfile CMD fix (`CMD ["nexus-management"]`) with its own
   receipt, or formally re-scope spec gap 1.
2. VALIDATE/environment: make the full-suite replay deterministic for the preformat
   node — either export `LOGR_FACTS` in the canonical replay environment and pin the
   `-p zt_real_loguru` plugin in the invocation record, or gate/skip the test on the
   missing variable; record the invocation pattern so plugin use is observed, not inferred.
3. L17 memo erratum: the preformat exclusion reason should be corrected to the
   two-layer dependency described in §5.2.