# Full-Suite Replay Post-L43 — Receipt (Lane L44)

- **Lane:** L44 (VALIDATE / EVIDENCE), branch `feature/web-control-centre-v01`
- **Date:** 2026-12-10
- **Authorship:** single-agent verification. **No independent-agent review is claimed.**
- **Scope of this lane:** replay the full suite at pin `bd7145e9d8138a2ff80062632282f65cbd36800f`
  in a clean isolated worktree, verify the L43 test-side ND-05 attestation fix
  (`tests\test_managed_service_control_integration.py::test_authenticated_commands_preserve_shared_runtime_and_configuration`),
  reconcile the failure set against the L41 baseline (8 failed / 3807 passed at `716aacb4`)
  and the known-HOLD AMBIGUOUS set from the L23b receipt, attribute the passed-count delta
  commit-by-commit, and capture the run with harness-integrity evidence. **No commit, push,
  merge, deployment, or live VPN operation was performed by this lane; the orchestrator is
  sole committer.** No production source, test, sealed evidence, or historical manifest was
  edited. All numbers derive from artifacts captured in this session (§2).

## 1. Identity pins

| Item | Value |
|---|---|
| Replay worktree | `H:\nexus-fullsuite-l44-wt` (fresh detached worktree at the pin; left in place) |
| Worktree HEAD (replay point) | `bd7145e9d8138a2ff80062632282f65cbd36800f` (verified via `rev-parse` inside the worktree) |
| Worktree state | clean except untracked campaign plugin `zt_real_loguru.py` (copied read-only from `H:\nexus-fullsuite-wt\zt_real_loguru.py`; source untouched) |
| Plugin SHA-256 (source and copy) | `C56915F7E8765FE99F28C3DAFCC5607464F39E7070696E6806AED7C45A279934` (matches L41 pin) |
| Main repo | `H:\nexus-wcc-v01`, branch `feature/web-control-centre-v01` |
| Main HEAD at capture time | `bd7145e9d8138a2ff80062632282f65cbd36800f` (equal to the replay pin) |
| Main HEAD at receipt finalization | `8594e387d1794dc09e0d789fcb1a06cd4d73680e` — one status-fold commit (`Status fold: L43 landed at bd7145e9 …; dependent replay lane L44 dispatched`) landed mid-session; `merge-base --is-ancestor bd7145e9 8594e387` exit 0. The replay ran entirely at `bd7145e9` in the isolated worktree, so this post-pin commit does not enter the run population. |
| Interpreter | `J:\GitHub\nexus\.venv\Scripts\python.exe` — python 3.12.10, pytest 9.2.0, loguru 0.8.0, aiohttp 3.14.5 (captured fresh in `environment-pins.txt`) |
| Harness | `scripts/safe_pytest.py` at the replay pin |
| Canonical invocation | cwd = worktree; `PYTHONIOENCODING=utf-8`; `-B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests` (L41-documented, reproduced verbatim); `LOGR_FACTS` provisioned via `scripts/management_replay_preformat_provision.py::provision_logr_facts()` (two-layer env dependency, L41 §5.2/§7) |

## 2. Evidence inventory (SHA-256 lowercase + bytes, captured 2026-12-10)

Directory: `docs/web-control-centre/evidence/fullsuite-replay-post-l43-20261210/` (new
files only; no sealed evidence or register touched). Machine-readable manifest:
`hash_manifest_sha256.txt` in that directory — SHA-256 over the other seven files,
format `hash␠␠filename` (filename relative to the evidence directory), excluding itself.

| File | SHA-256 | Bytes | Role |
|---|---|---|---|
| `full-suite-stdout.txt` | `3a48bad6662437419ccbaf6729817067a81089248808100732eef34d46700664` | 17994 | Captured full-suite stdout (canonical invocation) |
| `full-suite-exit.txt` | `aa113dfa0c30c864032ab2a7338455cc2fb0e6d7fffb9a5cb1f8b496e00b87e6` | 30 | `EXITCODE=1 WALL_SECONDS=94.90` |
| `environment-pins.txt` | `ce2211190b13c00fe3edbefa987f3b997b55a99aa5fc4d8049498563388d654a` | 109 | Interpreter/library pins at run time |
| `f2-logr-facts-path.txt` | `a76d6cdd1fb53819e45c3d94a7245a39352edf02a0a4a11338b07e1adca606f9` | 76 | Provisioned `LOGR_FACTS` path used by the full-suite run |
| `f3-rerun-logr-facts-path.txt` | `7ee4d1cad845670b908b366d2f5a3937c7dba8a03b0c124be0cd9cd789730272` | 76 | Fresh provisioned `LOGR_FACTS` path used by the fixed-node re-run |
| `rerun-managed-service-control-node-20261210.txt` | `b320f19f6cc2f7d4fe6136f806ae882b979001edcc528c2a19e3a1eb907c33c1` | 2073 | Targeted re-run of the fixed node: `1 passed`, guard clean (§3.1) |
| `rerun-managed-service-control-node-exit.txt` | `b26ac8ebca5b3b6b129d0a44427e63d25c57a623626c981b728541d06d350f12` | 29 | `EXITCODE=0 WALL_SECONDS=0.96` |
| `hash_manifest_sha256.txt` | (excludes itself; 7 entries) | 676 | SHA-256 manifest of the other seven files |

## 3. Captured results

### 3.1 Full suite (verbatim from `full-suite-stdout.txt` / `full-suite-exit.txt`)

- Summary line: `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 91.38s (0:01:31)`
- `EXITCODE=1 WALL_SECONDS=94.90`
- Guard line 1 (verbatim): `Packaged imports: <repo>/src/nexus; offline guard active` —
  the literal `<repo>` placeholder is expected `safe_pytest.py` behavior (same as L41).
- Guard line 2 (verbatim): `Offline guard blocked events: []` — **empty; no run-integrity failure.**
- Cleanup note recurred (best-effort path, as in L41): `Note: isolated tempdir cleanup incomplete (PermissionError); exit code reflects the pytest result`

### 3.2 Fixed-node confirmation (L43 test-side ND-05 attestation fix)

- In-suite: `tests\test_managed_service_control_integration.py::test_authenticated_commands_preserve_shared_runtime_and_configuration` did not appear in the FAILED list of the full-suite run; it is counted within the 3850 passed.
- Targeted re-run (fresh `LOGR_FACTS` provision, canonical invocation with the node id): `1 passed, 1 warning in 0.53s`, `EXITCODE=0`, `Offline guard blocked events: []`.
- L41 recorded this node FAILED with `403 routing_scope_attestation_missing` on `POST /api/service-control/plan` (earliest cause `d354dfe7` fence; test-side ND-05 attestation gap). **Transition FAIL (L41) → PASS (L44) CONFIRMED**; the fix landed in `bd7145e9` touching only `tests/test_managed_service_control_integration.py` (observed via `git log --name-status`; fence source untouched).

### 3.3 Failure-set comparison

Failed nodes in this run (7, verbatim from stdout, worktree-absolute paths normalized to worktree-relative):

1. `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]`
2. `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]`
3. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]`
4. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]`
5. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]`
6. `tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]`
7. `tests\test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`

- **vs L41 (8 failed):** exact set equality after removing the fixed node. Failed delta = −1, attributable solely to the L43 fix (§3.2). No new failure appeared.
- **vs L23b HOLD set** (`docs/web-control-centre/full-suite-replay-post-l22-20261209.md`, pin `896b1c0c`, classified AMBIGUOUS in the L41 receipt §4): the 7 failed nodes are exactly the 7 known-HOLD AMBIGUOUS pin-drift nodes. **These 7 failures remain OPEN; this receipt does not claim them resolved and closes no HOLD gate.**

### 3.4 Passed-count delta reconciliation (+43, attributed honestly)

L41 baseline: 3807 passed. This run: 3850 passed. Delta **+43**, fully attributed from
`git log 716aacb4..bd7145e9 --name-status -- tests/` (no number forced):

| Commit | Lane | Test change | Nodes contributed |
|---|---|---|---|
| `b3b7f657` | L38 R1 | added `tests/test_provider_settings_integration.py` | 10 `def test_` + 1 `parametrize` with 4 cases → 9 + 4 = **13** |
| `bd19ecca` | L40 S4 | added `tests/test_deployment_bootstrap_legacy_path_separation.py` | 23 `def test_` → **23** |
| `c336981b` | L36 BUILD | added `tests/test_provider_setup_http_integration.py` (321 lines, "6-node RED/GREEN") | **6** |
| `bd7145e9` | L43 | modified `tests/test_managed_service_control_integration.py` (node count unchanged; failure → pass) | **+1** (the fixed node) |

Sum: 13 + 23 + 6 + 1 = **43** — exact match, no residual. Skipped unchanged (8 → 8;
no skip markers in the three added files, observed by scan), deselected unchanged
(4 → 4), warnings unchanged (6 → 6). `bd7145e9` is the newest commit; the replay pin equals it.

## 4. Harness integrity and credential scan

- Both guard lines printed verbatim in both runs; blocked-events list empty in both runs (§3.1, §3.2). No STOP condition triggered.
- Credential scan (L41 §10 criteria): assignment-candidate pattern `(?i)\b(password|passwd|token|secret|credential|passphrase|api[_-]?key)\b\s*[:=]\s*\S` plus word-boundary keyword scan over every evidence file: **0 candidates**. No credential literal was written by this lane. (`set_credentials` synthetic echo patterns observed in suite output contain no credential values.)

## 5. Manifest self-verification

`hash_manifest_sha256.txt` was regenerated and then independently re-verified: every one of
the 7 entries recomputed from disk matched (`SELF-VERIFY: PASS`, 0 mismatches). The manifest
excludes itself and uses lowercase hex, `hash␠␠filename` with filenames relative to the
evidence directory.

## 6. Boundary attestation

- Write boundary honored: exactly two new paths in the repo —
  `docs/web-control-centre/fullsuite-replay-post-l43-receipt-20261210.md` (this file) and
  `docs/web-control-centre/evidence/fullsuite-replay-post-l43-20261210/` (8 files, §2).
- No production source, test, sealed evidence, or historical manifest was modified.
- No commit, push, merge, release, deployment, or live VPN operation performed.
- `git status --porcelain` at finalization shows only the two lane paths (re-captured after
  this receipt was written; see §8 deviations for the mid-session observation ordering).
- Scratch worktree `H:\nexus-fullsuite-l44-wt` left in place at the pin, per lane convention.

## 7. HOLD gates — unchanged

The 7 AMBIGUOUS pin-drift failures remain **OPEN/known-HOLD**. Nothing in this receipt
resolves them, certifies any method, or accepts any gate by inference. The deployment and
native-method holds remain separate and untouched.

## 8. Deviations (recorded, none material)

1. **Exit-file normalization before manifesting:** the full-suite wall seconds were first
   written with a locale comma (`94,90`); the value was normalized to `94.90` (invariant
   culture, matching L41 convention) **before** the manifest was generated. The manifest
   therefore covers the normalized file only.
2. **First fixed-node re-run superseded:** an initial re-run reused the full-suite
   `LOGR_FACTS` path instead of a fresh provision. It passed (`EXITCODE=0`), but to conform
   to the per-run provisioning convention (`provision_logr_facts()` documents fresh temp
   dirs per call), the node was re-run with a fresh provision (`f3-rerun-logr-facts-path.txt`);
   the evidence file retains the second (compliant) run. Both runs passed with clean guards.
3. **Main HEAD drift mid-session:** `8594e387` (status fold) landed after capture; recorded
   in §1. Replay population unaffected (detached worktree at the pin).
4. Guard line prints the literal `<repo>` placeholder — expected script behavior, matching L41.
5. Tempdir cleanup PermissionError note recurred — same best-effort handling as L41; exit
   codes remain faithful to pytest results.