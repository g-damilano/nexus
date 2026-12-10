# Full-Suite Integration Baseline Post-L39 — Receipt (Lane L41)

- **Lane:** L41 (VALIDATE / EVIDENCE), branch `feature/web-control-centre-v01`
- **Date:** 2026-12-10
- **Authorship:** single-agent verification. **No independent-agent review is claimed.**
- **Scope of this lane:** produce a fresh, deterministic full-suite integration baseline
  at HEAD `716aacb4a3cbc4f9cdfd161a4d7c5b1963100b9d` in an isolated worktree, reconcile
  it against the recorded L23b baseline (pin `896b1c0c`: 9 failed / 3604 passed /
  8 skipped / 4 deselected), classify every failure node, verify the F1/F2 remediation
  transitions, confirm harness integrity, and record exclusions of in-flight lane
  artifacts. No commit, push, merge, deployment, or live VPN operation was performed by
  this lane; the orchestrator is sole committer. All numbers in this receipt derive from
  artifacts captured in this session (see §2); nothing is asserted from memory or from
  earlier reported results.

## 1. Identity pins

| Item | Value |
|---|---|
| Baseline worktree | `H:\nexus-baseline-l41-wt` (fresh isolated worktree, left in place) |
| Worktree HEAD (replay point) | `716aacb4a3cbc4f9cdfd161a4d7c5b1963100b9d` (re-verified via `rev-parse` at verification time) |
| Worktree state at verification | clean except untracked campaign plugin `zt_real_loguru.py` (copied read-only from `H:\nexus-fullsuite-wt\zt_real_loguru.py`, source untouched) |
| Plugin SHA-256 (worktree copy and source, re-verified identical) | `C56915F7E8765FE99F28C3DAFCC5607464F39E7070696E6806AED7C45A279934` |
| Main repo | `H:\nexus-wcc-v01`, branch `feature/web-control-centre-v01` |
| Main HEAD at capture time | `716aacb4a3cbc4f9cdfd161a4d7c5b1963100b9d` (same pin as worktree; mission-directed) |
| Main HEAD at earlier verification check | `bd19ecca56f1044a7053cac21899fc8b0398df7c` (advanced by `b3b7f657` L38 and `bd19ecca` S4/L40 after the pin) |
| Main HEAD at receipt finalization | `8cac6645ae627d58af7a248dabe6b3055ed80e3f` (six commits landed post-pin during the session; observed via `rev-parse` + `log`; `merge-base --is-ancestor` re-confirmed `716aacb4` is an ancestor of `8cac6645`, exit 0) |
| Interpreter | `J:\GitHub\nexus\.venv\Scripts\\python.exe` — python 3.12.10, pytest 9.2.0, loguru 0.8.0, aiohttp 3.14.5 (captured in `environment-pins.txt`) |
| Harness | `scripts/safe_pytest.py` at replay HEAD (L22-remediated) |
| Canonical invocation | cwd = worktree; `PYTHONIOENCODING=utf-8`; `-B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests` |

Identity nuance (observed, not inferred): between capture and finalization the main repo
advanced six commits — `b3b7f657` (L38 R1 provider-settings integration), `bd19ecca`
(L40 S4 legacy-path separation), `7615a27f` (status fold), `f0bf7adf` (L42 skill-repo
deep-ingestion disposition), `c336981b` (L36 BUILD provider-setup HTTP integration
oracle), `8cac6645` (status fold). The baseline pin `716aacb4` is unchanged and remains
an ancestor of the new HEAD (merge-base check, exit 0). The full replay ran entirely at
`716aacb4` in the isolated worktree, so these post-pin commits do not enter the run
population (§9). L36's `tests/test_provider_setup_http_integration.py` — observed as an
untracked in-flight artifact earlier in the session — landed in `c336981b` mid-session
(§9 row updated accordingly). This lane read no in-flight artifact content: only
presence/metadata checks (`Test-Path`, `ls-tree`, `rev-parse`, `git log`) were performed,
and no in-flight file was read, copied, modified, or run.

## 2. Evidence inventory (SHA-256 + bytes, captured 2026-12-10)

Directory: `docs/web-control-centre/evidence/integration-baseline-post-l39-20261210/`
(new files only; no sealed evidence or register was edited in place). The machine-readable
hash manifest is `evidence-hash-manifest.txt` in the same directory (it lists all files
below except itself).

| File | SHA-256 | Bytes | Role |
|---|---|---|---|
| `full-suite-stdout.txt` | `9e4417af10394901a814c92146cbb6268e7403609dbb0241777e8b2cbf93a75b` | 24887 | Captured full-suite stdout (canonical invocation) |
| `full-suite-exit.txt` | `6ebd47386f9a770bf1ef6948f3e4ef547c4b03f747144595d0265f48e63dace5` | 31 | Captured exit/wall: `EXITCODE=1 WALL_SECONDS=91.31` |
| `environment-pins.txt` | `8ac3e941e63e29996a734a421497e2fd6855b2a56bc20d3ab16d551283d4891e` | 81 | Interpreter/library pins at run time |
| `f2-logr-facts-path.txt` | `7fab96735b2309e320ff41cfe27d20681aa928036322cfc1c5b6a10d2ee47101` | 77 | Observed provisioned `LOGR_FACTS` path (§7) |
| `new-test-files-collection.txt` | `12525fe672495806ff8bbd382374f78f44bff7a434f4eb795d7ace316e56b6e7` | 22907 | `--collect-only` over the 8 test files added in range: `202 tests collected` |
| `rerun-docker-cmd-node-20261210.txt` | `ed1fd9424535abcb3006ce33588a79dbe1f1b6592d52c516b55af95a66a20238` | 1225 | Targeted re-run, docker CMD node: `1 passed` (§5.1) |
| `rerun-docker-cmd-node-exit.txt` | `1be9c1b8f630d1605efca03190263ad0afc251501bee0ed9cd46f314b66cf23c` | 12 | `EXITCODE=0` |
| `rerun-preformat-node-20261210.txt` | `6aaec3af29a6b7d3633f42e21c89a985c9c21188406598c016c0aaa769a202dd` | 1324 | Targeted re-run, preformat node with provisioned `LOGR_FACTS`: `1 passed` (§5.2) |
| `rerun-preformat-node-exit.txt` | `1be9c1b8f630d1605efca03190263ad0afc251501bee0ed9cd46f314b66cf23c` | 12 | `EXITCODE=0` |
| `rerun-connection-executor-node-20261210.txt` | `2e0d2ffe110812932172accb661dfbdc6b42eaf033e0a4018597b91b4ff36706` | 1324 | Targeted observation of mission item (d): `1 passed` (§5.3) |
| `rerun-connection-executor-node-exit.txt` | `1be9c1b8f630d1605efca03190263ad0afc251501bee0ed9cd46f314b66cf23c` | 12 | `EXITCODE=0` |
| `rerun-managed-service-control-node-20261210.txt` | `14efe01568bb6f5ee169947b293f015820a7259af4c5366d507db98f8e4dddcd` | 8069 | Targeted deterministic re-run of the NEW failure: `assert (403 == 200)`, `1 failed` (§5.4) |
| `rerun-managed-service-control-node-exit.txt` | `acacdef1a2de862a115c49b3c058a8c4a9dba4da9bcdc8d471807372c2eaabdb` | 12 | `EXITCODE=1` (faithful: the single failure) |
| `rerun-docker-cmd-nodeid-confirm-20261210.txt` | `fdc75e41ed43d4a0dfaff2d907e8a10907013f5936114adb1ec35d769b868c47` | 1268 | Nodeid-confirmation re-capture (§5.5): docker CMD node, UTF-8, explicit NODE/LOGR_FACTS/invocation headers |
| `rerun-docker-cmd-nodeid-confirm-exit.txt` | `1be9c1b8f630d1605efca03190263ad0afc251501bee0ed9cd46f314b66cf23c` | 12 | `EXITCODE=0` |
| `rerun-preformat-nodeid-confirm-20261210.txt` | `a4da21f7476dffccb3b4e3a6e7dd64ba4627515a8a132e673d52dc681edd709d` | 1488 | Nodeid-confirmation re-capture (§5.5): preformat node, second F2 provisioning path (§7) |
| `rerun-preformat-nodeid-confirm-exit.txt` | `1be9c1b8f630d1605efca03190263ad0afc251501bee0ed9cd46f314b66cf23c` | 12 | `EXITCODE=0` |
| `rerun-connection-executor-nodeid-confirm-20261210.txt` | `1fbca9eb53a17a5f64c528d3045b95fbc74dbdb0ac9ba5e4cfa15cc38c5fcc6d` | 1339 | Nodeid-confirmation re-capture (§5.5): connection-executor node |
| `rerun-connection-executor-nodeid-confirm-exit.txt` | `1be9c1b8f630d1605efca03190263ad0afc251501bee0ed9cd46f314b66cf23c` | 12 | `EXITCODE=0` |

Hash manifest excludes itself (documented in its header); all 19 files above are
covered by `evidence-hash-manifest.txt` (19 entries verified against the files on
disk: hashes and byte counts match, zero mismatches).

## 3. Captured result (verbatim from `full-suite-stdout.txt` / `full-suite-exit.txt`)

- Summary line: `8 failed, 3807 passed, 8 skipped, 4 deselected, 6 warnings in 87.62s (0:01:27)`
- Exit/wall: `EXITCODE=1 WALL_SECONDS=91.31`
- Guard line: `Packaged imports: <repo>/src/nexus; offline guard active`
- `Offline guard blocked events: []`
- Harness note present: `Note: isolated tempdir cleanup incomplete (PermissionError); exit code reflects the pytest result` (handled best-effort path; see §8)

## 4. Failure enumeration and classification

All eight `FAILED` node ids, verbatim from captured stdout (worktree paths), with
classification:

| # | Node | Class | Basis |
|---|---|---|---|
| 1 | `tests\test_managed_service_control_integration.py::test_authenticated_commands_preserve_shared_runtime_and_configuration` | **NEW** (out-of-set) | Passed at baseline pin `896b1c0c`; file untouched in range (`git diff 896b1c0c..716aacb4 -- <file>` empty); diagnosed in §5.4 — earliest cause `d354dfe7` (L19 ND-05 qualification fence) |
| 2 | `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]` | in-set AMBIGUOUS | Identical to L23b in-set set; no re-pinning (mission item (a)) |
| 3 | `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]` | in-set AMBIGUOUS | Same as above |
| 4 | `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]` | in-set AMBIGUOUS | Same as above |
| 5 | `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]` | in-set AMBIGUOUS | Same as above |
| 6 | `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]` | in-set AMBIGUOUS | Same as above |
| 7 | `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]` | in-set AMBIGUOUS | Same as above |
| 8 | `tests\test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed` | in-set AMBIGUOUS | Same as above |

**Set arithmetic.** The seven in-set AMBIGUOUS nodes are exactly the seven AMBIGUOUS
nodes of the L23b baseline — same file set, same parameters, no extras, none missing.
L23b's two out-of-set failures (docker CMD node, preformat node) no longer fail: both
were fixed in range (F1 `1ac15390`, F2 provisioning — §5.1/§5.2) and both PASS on
targeted re-run this session. One new out-of-set regression entered (§5.4). Net:
9 → 8 failures. No other classification exists; nothing else failed.

## 5. Out-of-set findings and transition verification

### 5.1 Docker CMD node — F1 transition CONFIRMED (was L23b failure #1, now PASS)

- L23b recorded this node failing with default CMD `"pytest", "-q"` (spec gap; unfixed at
  `896b1c0c` and at then-main HEAD).
- F1 fix commit `1ac15390` ("L31: fix Dockerfile default CMD to nexus-management
  (L23b follow-up F1)") is an ancestor of the replay pin (observed: `merge-base
  --is-ancestor 1ac15390 716aacb4` exit 0; commit stat shows `docker/Dockerfile.debian`
  touched).
- Targeted re-run this session: `1 passed`, `EXITCODE=0` (`rerun-docker-cmd-node-*`).
- Transition recorded: FAIL (L23b) → PASS (L41). F1 works at the baseline pin.

### 5.2 Preformat node — F2 transition CONFIRMED (was L23b failure #2, now PASS)

- L23b recorded this node failing with call-phase `KeyError: 'LOGR_FACTS'` (two-layer
  environment dependency: real-loguru preload + `LOGR_FACTS`).
- This session provisioned `LOGR_FACTS` via the `scripts/management_replay_preformat_provision.py`
  module path (§7) and re-ran the node: `1 passed`, `EXITCODE=0`
  (`rerun-preformat-node-*`).
- Transition recorded: FAIL (L23b) → PASS (L41). F2 works with the official provisioner.

### 5.3 Connection-executor node — mission item (d), OBSERVED not assumed

- `tests/test_connection_executor.py::test_probe_egress_identity_binds_interface` was
  absent from the captured FAILED list (8 nodes, §4). Per mission, its result was
  observed directly rather than inferred: targeted re-run this session gave `1 passed`,
  `EXITCODE=0` (`rerun-connection-executor-node-*`). Node PASSes in isolation and in the
  full-suite capture; no action needed.

### 5.4 NEW failure — FINDING (attestation-fence regression, earliest cause `d354dfe7`)

- Node: `tests/test_managed_service_control_integration.py::test_authenticated_commands_preserve_shared_runtime_and_configuration`.
- Deterministic isolated re-run reproduces the captured failure exactly: `assert (403 == 200)`
  on the `POST /api/service-control/plan` command (line 123 of the test), `1 failed`,
  `EXITCODE=1` (`rerun-managed-service-control-node-*`). The 403 reason code is
  `routing_scope_attestation_missing`.
- Earliest cause (observed chain):
  1. The test existed and passed at baseline pin `896b1c0c`, and the test file is
     **unchanged** in the range (`git diff 896b1c0c..716aacb4 -- <file>` empty).
  2. Commit `d354dfe7` ("L19: routing-scope qualification fence in server protect()") is
     an ancestor of the replay pin but **not** of the baseline pin (`merge-base` checks:
     exit 0 for `d354dfe7..716aacb4`, exit 1 for `d354dfe7..896b1c0c`).
  3. The fence in `src/nexus/management/server.py` (protect path, ~lines 306–316) requires
     header `X-Nexus-Routing-Scope-Attestation: nexus.routing-scope/1` on fenced
     operations, which include `POST /api/service-control/plan` and
     `POST /api/service-control/action` (per `qualification_fence.py`, pure module). The
     test sends no such header → 403 raised before the handler/event ring.
  4. Cross-check: the test IS in the suite's broader attestation-sending cohort —
     `Select-String` over the worktree tests shows 17 test modules send the attestation
     header (including `test_management_service_control_http.py`, which exercises the same
     endpoints successfully); `test_managed_service_control_integration.py` does not appear
     in that list. The fence's consumer-update sweep simply missed this one integration
     test.
  5. Why it leaked through L19: L19's sealed replay population (25 required tests,
     `evidence/nd05-fence-20261210/required-tests.txt`) and its failed-test list do not
     contain this test (observed: `Select-String` over both sealed files, no matches).
- Disposition: genuine regression introduced by `d354dfe7` — the fence is intentional
  (ND-05) and the test is stale, not the fence. Fix belongs to the owning lane: add the
  attestation header to the test's requests (or re-scope the fence if that is judged
  wrong). Outside this lane's write boundary; recorded here for the orchestrator.

### 5.5 Nodeid-confirmation re-captures for the three PASS nodes (UTF-8, explicit headers)

The three original pass-node captures (§5.1–§5.3) were written under PowerShell's default
console encoding and carried no explicit NODE / LOGR_FACTS / INVOCATION headers, which is
insufficient for a verification receipt. Each was therefore re-captured this session with
`PYTHONIOENCODING=utf-8`, explicit headers, and the canonical invocation line, and each was
paired with its own `-exit.txt`:

| Nodeid-confirm capture | Result | Exit file | Notes |
|---|---|---|---|
| `rerun-docker-cmd-nodeid-confirm-*` | `1 passed` | `EXITCODE=0` | No `LOGR_FACTS` line: this node depends on F1 (`1ac15390`, code-side), not on provisioned facts. |
| `rerun-preformat-nodeid-confirm-*` | `1 passed` | `EXITCODE=0` | Carries `LOGR_FACTS` line pointing at the second provisioner path (§7). |
| `rerun-connection-executor-nodeid-confirm-*` | `1 passed` | `EXITCODE=0` | No `LOGR_FACTS` line: node is facts-independent; observed PASS confirmed. |

Harness observation (recorded for honesty, not hidden): the **first** preformat
nodeid-confirm attempt failed with call-phase `KeyError: 'LOGR_FACTS'` — a harness bug in
this lane's capture command (the subprocess did not inherit `$env:LOGR_FACTS`), not a
product defect. Diagnosed against the L23b two-layer dependency note (§5.2) and recaptured
with the environment variable explicitly set on the capture invocation; the recapture
passes (`EXITCODE=0`). This incident re-confirms the L23b observation that the preformat
node has a real two-layer environment dependency (real-loguru preload + `LOGR_FACTS`).
The failed attempt itself was not preserved as evidence; the record of it lives in this
section and in the session transcript.

## 6. Delta reconciliation vs L23b baseline (pin `896b1c0c`)

| Metric | L23b | L41 | Delta | Composition (all observed) |
|---|---|---|---|---|
| failed | 9 | 8 | −1 | docker CMD FAIL→PASS (−1), preformat FAIL→PASS (−1), NEW regression PASS→FAIL (+1) |
| passed | 3604 | 3807 | +203 | +202 collected tests from the 8 new test files added in range (`--collect-only`: `202 tests collected in 0.66s`), +1 docker CMD flip, +1 preformat flip, −1 regression flip |
| skipped | 8 | 8 | 0 | unchanged |
| deselected | 4 | 4 | 0 | unchanged |
| Total collected | 3625 | 3827 | +202 | exactly the new-file collection count; no population drift elsewhere |

New test files added in range (8, via `git diff --name-status 896b1c0c..716aacb4 -- tests/`):
`test_deployment_bootstrap_native_producer.py`, `test_management_bootstrap_journey.py`,
`test_management_release_context_audit.py`, `test_management_replay_preformat_provision.py`,
`test_management_server_install_contract_check.py`, `test_provider_setup_obligations.py`,
`test_server_qualification_fence.py`, `test_sl2_update_preservation_contract.py`.
Modified test files in range (9): `test_credential_qualification_integration.py`,
`test_management_accounts_integration.py`, `test_management_conflict_workspace.py`,
`test_management_profile_upload.py`, `test_management_security_review.py`,
`test_management_server.py`, `test_management_service_control_http.py`,
`test_state_recreation.py`, plus the range's other diffs as listed. The modified-file
set contributes a net −1 pass (the §5.4 regression); their other test additions/removals
net to zero against the total arithmetic above. Old totals were NOT forced; every delta
is composition-explained.

## 7. F2 provisioning path (observed, not inferred)

- Provisioner used: `scripts/management_replay_preformat_provision.py` — imported as a
  module and `provision_logr_facts()` called (the module's own helper path, not a
  hand-built environment variable). This is the path this lane used and observed.
- Provisioned facts location recorded verbatim in `f2-logr-facts-path.txt`:
  `C:\Users\giaco\AppData\Local\Temp\nexus-logr-facts-32qag3r6\logr-facts.json`
  (session temp directory; content is synthetic fixture data; no credential values are
  reproduced anywhere in this receipt or the evidence directory).
- `LOGR_FACTS` was set from that path for the full-suite capture and for the preformat
  targeted re-run; the preformat node passed (§5.2), confirming the provisioned facts are
  consumed correctly by the test.
- Second provisioning path (observed): the preformat nodeid-confirm re-capture (§5.5) used
  a fresh provisioner invocation, recorded verbatim in that capture's `LOGR_FACTS` header:
  `C:\Users\giaco\AppData\Local\Temp\nexus-logr-facts-_mls9w06\logr-facts.json`. Same
  provisioner module, separate temp directory; that node passed with `EXITCODE=0` on this
  path too. Both directories were still present at receipt-completion time (`Test-Path`
  → `True` for each). Both contain synthetic fixture data only; no credential values are
  reproduced anywhere in this receipt or the evidence directory.

## 8. Harness integrity and exit-code fidelity

- Guard lines present in the capture: `Packaged imports: <repo>/src/nexus; offline guard
  active` and `Offline guard blocked events: []` — no offline-guard blocks occurred.
- Cleanup note `Note: isolated tempdir cleanup incomplete (PermissionError); exit code
  reflects the pytest result` appears in the capture; it is the handled best-effort path
  and did **not** alter the recorded exit code.
- Exit-code fidelity table (every preserved pytest run this session):

| Run | Expected | Observed | Faithful? |
|---|---|---|---|
| Full-suite capture | 1 (8 failures) | `EXITCODE=1` | Yes |
| Docker CMD re-run | 0 (pass) | `EXITCODE=0` | Yes |
| Preformat re-run | 0 (pass) | `EXITCODE=0` | Yes |
| Connection-executor observation | 0 (pass) | `EXITCODE=0` | Yes |
| Managed-service-control re-run | 1 (fail) | `EXITCODE=1` | Yes |
| Docker CMD nodeid-confirm (§5.5) | 0 (pass) | `EXITCODE=0` | Yes |
| Preformat nodeid-confirm (§5.5) | 0 (pass) | `EXITCODE=0` | Yes |
| Connection-executor nodeid-confirm (§5.5) | 0 (pass) | `EXITCODE=0` | Yes |

- Not in the table (honesty note): the **first** preformat nodeid-confirm attempt (§5.5)
  died in the call phase from a harness env-var bug (`KeyError: 'LOGR_FACTS'`) before
  pytest could produce a result; that attempt was not preserved as evidence, so no exit
  file exists for it. The corrected recapture is the row above.
- Exit-file integrity check: every preserved `EXITCODE=0` file (12 bytes) hashes to
  `1be9c1b8f630d1605efca03190263ad0afc251501bee0ed9cd46f314b66cf23c` — identical content
  across all of them; the single `EXITCODE=1` file (`rerun-managed-service-control-node-exit.txt`)
  hashes to `acacdef1a2de862a115c49b3c058a8c4a9dba4da9bcdc8d471807372c2eaabdb`. Both hashes
  are recorded in §2 / the manifest, so the exit-code record is tamper-evident.

- No bare root pytest was run in the main repo at any point; all runs executed inside the
  isolated worktree at the pinned HEAD via `scripts/safe_pytest.py`.

## 9. Exclusion record — in-flight lane artifacts (observed states)

The fresh worktree at pin `716aacb4` structurally contains only the tracked tree at that
pin. The following in-flight artifacts of lanes L36/L38/L40 were excluded from this run
because they do not exist at the baseline pin — observed states via presence/metadata
checks only (`Test-Path` in main repo vs worktree, `ls-tree` at the pin, `rev-parse` of
main HEAD; file contents were never opened):

| Artifact | In main repo | In worktree at pin | Tracked at main HEAD (post-pin) | Reason excluded |
|---|---|---|---|---|
| `tests/test_provider_setup_http_integration.py` | exists | absent | landed post-pin in `c336981b` (L36); was untracked at earlier observation | In-flight L36 artifact; absent at pin; landed on main mid-session but not part of the replay population |
| `tests/test_provider_settings_integration.py` | exists | absent | tracked (landed after pin, in `b3b7f657`/`bd19ecca` era) | Committed to main **after** the L41 pin; `ls-tree 716aacb4` shows it absent; not part of the replay population |
| `src/nexus/management/provider_settings_integration.py` | exists | absent | same as above | Same — absent at pin |
| `nexus/management/provider_settings_integration.py` (mirror) | exists | absent | same as above | Same — absent at pin |
| `scripts/management_legacy_path_separation.py` | exists | absent | same as above | Same — absent at pin |
| `tests/test_deployment_bootstrap_legacy_path_separation.py` | exists | absent | same as above | Same — absent at pin |
| `.tmp-l36-red-full.txt` | absent | absent | untracked | Scratch file of another lane; nowhere present; not touched |
| `docs/web-control-centre/evidence/deployment-bootstrap-legacy-path-separation-20261210/` | exists | absent | same as above | Sealed in-flight evidence of another lane; absent at pin; contents never read |

No in-flight artifact was read, copied, modified, or run. The worktree's `git status`
shows only `?? zt_real_loguru.py` (the campaign plugin copy) — no other deviation.

## 10. Boundaries observed

- Created only: this receipt and the evidence directory
  `docs/web-control-centre/evidence/integration-baseline-post-l39-20261210/` (19 evidence
  files + hash manifest = 20 files total). No in-place edits to sealed evidence or registers.
- Scratch worktree `H:\nexus-baseline-l41-wt` left in place at the pin, uncommitted.
- No commit, push, merge, deployment, live VPN operation, or change to live systems.
- Credential scan over all 19 evidence files (run 2026-12-10; patterns recorded here so
  the scan is reproducible against the hash-pinned files):
  - (a) Assignment-candidate scan, pattern
    `(?i)\b(password|passwd|token|secret|passphrase|credential|api[_-]?key)\b\s*[:=]\s*\S`
    → **0 candidates in every file**.
  - (b) Keyword-mention scan (word boundaries), pattern
    `(?i)\b(password|passwd|token|secret|passphrase|credential|api[_-]?key)\b`
    → 2 mentions total: one in `full-suite-stdout.txt`, one in
    `rerun-managed-service-control-node-20261210.txt`. Both are the same traceback source
    line in which the test builds its login request from a token *file-path expression*
    (`state.token_path.read_text().strip()`) — runtime code reading a temp token file,
    not a literal value. Classification: benign keyword mention; no credential material.
  - Note on reproducibility: a substring (non-boundary) scan inflates counts because the
    keywords occur embedded in test identifiers (e.g. `..._token_...` — underscore is a
    word character, so no boundary match). The word-boundary criterion above is the one
    recorded; the earlier draft counts in this receipt's history came from the looser
    substring pattern and are superseded by this section.
  - No credential literal is reproduced in any artifact or in this receipt.

## 11. Follow-ups (outside this lane's authority)

1. **Owning lane / orchestrator:** remediate §5.4 — add the routing-scope attestation
   header to `test_managed_service_control_integration.py`'s requests (matching the
   cohort pattern used by the other 17 test modules), with oracle-first RED→GREEN and its
   own receipt; or formally re-scope the ND-05 fence if the test is judged exempt.
2. **Process:** L19-style fence commits should run the full integration test population
   (not only the 25 required tests) to catch consumer regressions like §5.4; this run
   demonstrates the gap with evidence.
3. **Baseline maintenance:** the next integration baseline can now be pinned at a HEAD
   that includes F1+F2; the seven AMBIGUOUS in-set nodes remain on hold pending the
   separate re-pin qualification (no re-pinning performed here, per mission item (a)).
4. **Replay environment:** the official provisioner path (§7) is now demonstrated
   working end-to-end; recommend recording it in the canonical invocation spec so future
   baselines are deterministic without inference.

## 12. Authorship and review status

Single-agent verification lane (L41). No independent-agent review is claimed. All claims
above trace to artifacts captured in this session (§2) or to read-only git observations
recorded inline. The orchestrator remains sole committer; nothing here authorizes merging
runtime changes into the default branch.