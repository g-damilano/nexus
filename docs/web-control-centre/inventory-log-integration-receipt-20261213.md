# Inventory + logUI integration-readiness checkpoint — 2026-12-13

**Status label: WORKING-TREE INTEGRATION CHECKPOINT ONLY — not a commit, not product
acceptance, not deployment authority.** Base HEAD `e4a4843e93d16652d09dbe288951b9ab9ddf3e05`
(verified pre and post, unchanged). No staging, commit, push, browser, network, live-service,
credential or plugin action. No source/test edits, no removals, no register changes. Only the
two NEW artifacts of this slice were written (this receipt +
`docs/web-control-centre/evidence/inventory-log-integration-20261213/`); all lane evidence,
receipts, status and source files were preserved read-only.

**Verdict: DONE — the frozen inventory+logUI working-tree state is integration-ready.**
One combined focused union: 392 collected / 392 passed, native exit 0, offline-guard blocked
events `[]`, frozen custody 13/13 MATCH, mirror equality 107/107, whitespace clean, privacy
clean. No defect found, so no stop-and-fix trigger fired. Commit remains UNAUTHORIZED — this
receipt defines the prospective-commit path allowlist only.

## 1. Candidate and custody

| Item | Value |
|---|---|
| HEAD (pre and post) | `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` |
| Frozen SHA-256 custody | 13/13 frozen values MATCH (pre-run scan2, post-collect scan3, post-run scan4 — all identical) |
| Mirror equality | 107/107 tracked `src/nexus`↔`nexus` pairs equal (raw+blob+mode); 0 missing, 0 orphans; new inventory module mirrors byte-equal |
| Harness | `scripts/safe_pytest.py` blob `dbce382ad769fb62eca143facdd841704f7a0452` (unchanged since ACR independent replay verification) |
| Preload plugin | `zt_real_loguru.py` SHA-256 `C56915F7E8765FE99F28C3DAFCC5607464F39E7070696E6806AED7C45A279934` (qualified worktree, outside repo) |
| Interpreter | System Python 3.12.10; pytest 9.2.0, pytest-asyncio 1.5.0, loguru 0.8.0, aiohttp 3.14.5 |

Full hash tables: `evidence/inventory-log-integration-20261213/custody-manifest.txt`.

## 2. Combined focused union (ONE run)

Qualified method (from consumer receipt results.json and ACR independent replay precedent):
`python -B -P scripts/safe_pytest.py -q --tb=short -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru -p scripts.egress_diagnostic_test_cleanup <10 files>` with
`PYTHONPATH=H:\nexus-fullsuite-wt;H:\nexus-wcc-v01`, `PYTHONIOENCODING=utf-8`, temp dir under the approved opencode temp. `-o addopts=` required because pyproject sets `addopts = "-q"`; `asyncio_mode = "strict"` applies.

- Collection (exact count captured BEFORE the run): **392 collected**, exit 0, guard `[]`.
- Per-file: account_change_review 78, inventory_report 42, inventory_report_http 34,
  management_accounts_integration 1, management_status_workspace 12, management_visual_contract
  16, profile_inventory 86, runtime_log_query 95 (re-collected at current HEAD), runtime_log_ui_contract 16, vpn_utils 12.
- Population cross-check: inventory 5-file = 175 (consumer receipt), ACR = 78, contract = 16,
  query = 95 — all match known lane populations; no drift.
- Execution: **392 passed, 0 failed, 0 errors, 0 skipped, native exit 0**, 17.27s, guard `[]`.
- Guard preflight `--check-guard`: exit 0, "asyncio internal socketpair allowed; application
  bind/connect/DNS/process blocked" (confirmatory; same-day receipts already proved the guard).
- Two warnings recorded, both informational, neither a defect: pytest-asyncio
  `asyncio_default_fixture_loop_scope` unset deprecation; aiohttp `NotAppKeyWarning` at
  `src/nexus/management/server.py:484` (pre-existing pattern, not introduced by this slice).
- Historical full-suite H12 failures (a02_projection ×2, batch_composition ×5) were NOT re-run;
  **no full-green claim** — this is a focused union only.

Raw sanitized evidence: `union-collect-counts.txt`, `union-run.txt`, `guard-verification.txt`.

## 3. Prospective-commit path allowlist (scope decision)

The lane receipts define lane-relative write ownership, not commit exclusion. Every untracked
file in this shared working tree is a lane-generated artifact of the same inventory+logUI
campaign, so the prospective commit captures the **entire current working-tree state**: 8
modified tracked files + 105 untracked lane files + the 8 artifacts of this slice = **121
paths**, enumerated exactly in `path-allowlist.txt` with working-tree blob hashes for all 113
existing paths in `blob-hash-manifest.txt`. Git enumerates exactly these paths (`status
--porcelain -uall` = 113 pre-slice); staged set is empty; nothing outside the allowlist is
included. The receipt's and manifest's own hashes are not self-recorded (written last).

Diffstat (tracked, 8 files): 907 insertions, 6 deletions — CURRENT-STATUS.md +86, server.py
155/155 both mirrors, app.js 233/233 both mirrors, index.html 19/19 both mirrors,
test_management_status_workspace.py 13 (narrow sentence replacement pinning the delivered
query/export contract; no tests added). Full: `diffstat.txt`.

## 4. Hygiene checks

- `git diff --check` (tracked): exit 0. Untracked lane files (105): 0 conflict markers, 0
  trailing-whitespace lines in code files.
- Privacy scan of all artifacts written by this slice: no credentials, no private conversation
  evidence, no private logs, no secrets; only repo-relative paths, hashes, counts and sanitized
  test output. The qualified-worktree plugin path appears only as already-published precedent
  (prior receipts' `plugin_path`).
- Raw unsanitized run output retained only in the approved session temp directory.

## 5. Observations (not defects, no action taken)

- O1 (inherited from consumer correction lane): cancellation at the final publication boundary
  leaves the baseline stored — coordinator judgment, remains on record, not re-tested here.
- The consumer lane's recorded gaps C1 ×2 / C2 remain green under the frozen corrected candidate
  (sealed 6/6 per lane receipt); this slice did not re-run the sealed repro.

## 6. Artifacts written by this slice (8 paths)

| Path | Blob |
|---|---|
| `docs/web-control-centre/inventory-log-integration-receipt-20261213.md` | (this file; not self-recorded) |
| `evidence/inventory-log-integration-20261213/union-collect-counts.txt` | `6e141e93d9faf2775c98ad73556db0eda1e0c428` |
| `evidence/inventory-log-integration-20261213/union-run.txt` | `5e559306de921dc6a64e15b12c6f3b3f30b84e9a` |
| `evidence/inventory-log-integration-20261213/custody-manifest.txt` | `b200a77027bf9c014e7b203087713c2219fc225b` |
| `evidence/inventory-log-integration-20261213/guard-verification.txt` | `33cfdc6bfdccb946f88be5dcfbc755b7facd5b09` |
| `evidence/inventory-log-integration-20261213/diffstat.txt` | `a7e903fab8694c5f29c76994f2e9191b170dc0d5` |
| `evidence/inventory-log-integration-20261213/blob-hash-manifest.txt` | `2cef6602ddfacdb8567753a80a843da66ce211e1` |
| `evidence/inventory-log-integration-20261213/path-allowlist.txt` | `b603fe2d16b28bc1d99c5b113d796b837e842f7c` |

(Evidence paths relative to `docs/web-control-centre/`.)

## 7. Authority boundaries

This checkpoint confers no commit, merge, deployment, live-VPN or acceptance authority. The
deployment and native-method holds remain separate and untouched. Any future commit must use
exactly the 121-path allowlist and must re-verify custody at commit time.