# Inventory + logUI committed union — independent replay, 2026-12-13

**Status label: COMMITTED SOURCE REPLAY ONLY — no acceptance, no H9/H12/register
promotions, no deployment authority.** Commit `945d80bc0ffd80de34d186d5368508f900b0f433`
(parent `e4a4843e93d16652d09dbe288951b9ab9ddf3e05`, verified), working tree clean pre and
post (`git status --porcelain -uall` empty both). No stage/commit/push/merge/browser/
network/live/credential action; no source/test/old-artifact edits. Only two NEW artifacts
written by this review (this receipt +
`docs/web-control-centre/evidence/inventory-log-committed-replay-20261213/`); all prior
receipts, evidence and sealed captures preserved immutable.

**Verdict: DONE — source replay green; ONE process noncompliance recorded (§4 hygiene
limitation).** The 392-test union reproduces exactly at the committed state: 392 collected,
392 passed, native exit 0, offline-guard blocked events `[]`. Committed custody matches all
13 frozen source-qualified values; path set matches the 121-path allowlist exactly. The
commit is NOT fully whitespace-clean: `git show --check` on the COMMIT exits 2 with 15
trailing-whitespace warnings in 3 immutable evidence captures — recorded below, not
rewritten, not labeled clean.

## 1. Commit and path enumeration (verified)

| Item | Value |
|---|---|
| HEAD (pre and post) | `945d80bc0ffd80de34d186d5368508f900b0f433` — unchanged |
| Parent | `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` — verified via `git rev-parse 945d80bc^` |
| Working tree | clean pre and post (`-uall`, empty) |
| Committed path set | `git diff --name-only e4a4843e 945d80bc` = **121 paths**; `Compare-Object` against the integration receipt's `path-allowlist.txt` (113 existing + 8 slice artifacts): **IDENTICAL, zero divergence** |
| Committed blobs | `git ls-tree` at the commit matches the custody manifest's blob table exactly for every relevant path (CURRENT-STATUS `ec48abb2…`, server.py both mirrors `51b60df5…`, app.js `88880145…`, index.html both mirrors `dff85ee6…`, inventory_report `b35345e2…`, inventory_review `757e131a…`, tests `6c329782…`/`1829e3f4…`/`95e306ae…`/`a14248bc…`, harness `dbce382a…`) |

## 2. Custody (13/13 frozen values, verified pre and post at the commit)

All 13 SHA-256 frozen values from the integration receipt's `custody-manifest.txt` match
the committed state exactly (clean tree ⇒ disk == committed blob):

- `inventory_report.py` both mirrors `ADD4C0D8…4B9B9`
- `inventory_review.py` both mirrors `321E11D8…4C12DCF`
- `server.py` both mirrors `A94F0AA9…C5FB`
- `static/app.js` both mirrors `FBBDC616…59A2`
- `static/index.html` both mirrors `34F6C226…CE32`
- `tests/test_inventory_report.py` `414ACE03…14E5`
- `tests/test_inventory_report_http.py` `96E38039…1241`
- `tests/test_runtime_log_ui_contract.py` `C1C3E168…51B21`
- preload `H:\nexus-fullsuite-wt\zt_real_loguru.py` `C56915F7…279934` (re-verified)

Mirror equality holds for all five mirrored source/static files (byte-equal pairs, and git
blob equality confirmed via ls-tree). Harness `scripts/safe_pytest.py` committed blob
`dbce382ad769fb62eca143facdd841704f7a0452` unchanged. Interpreter CPython 3.12.10.

**No source changes were made by this review; no custody mismatch ⇒ no JS holdout repeat
(per directive).**

## 3. Union replay (exact qualified commands in evidence JSON)

Invocation: `python -B -P scripts/safe_pytest.py -q --tb=short -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru -p scripts.egress_diagnostic_test_cleanup <10 files>` with `PYTHONPATH=H:\nexus-fullsuite-wt;H:\nexus-wcc-v01`, `PYTHONIOENCODING=utf-8`.

| Phase | Result | Native exit | Guard |
|---|---|---|---|
| `--collect-only` (exact count BEFORE run) | **392 tests collected** in 1.58s | 0 | `[]` |
| Union run, 10 files | **392 passed, 0 failed, 0 errors, 0 skipped** (1 warning), 17.83s | **0** | `[]` |

10 files: account_change_review (78), inventory_report (42), inventory_report_http (34),
management_accounts_integration (1), management_status_workspace (12),
management_visual_contract (16), profile_inventory (86), runtime_log_query (95),
runtime_log_ui_contract (16), vpn_utils (12) — 392, matching known lane populations with no
drift (producer per-file counts identical). "Packaged imports: `<repo>/src/nexus`; offline
guard active" confirmed in both runs. The single warning is the pre-existing aiohttp
`NotAppKeyWarning` at `src/nexus/management/server.py:484` (plus the informational
pytest-asyncio loop-scope deprecation) — same as producer record, not introduced here.

Historical full-suite H12 (a02_projection ×2, batch_composition ×5) NOT re-run; no
full-green claim. This is a focused committed union only.

## 4. Hygiene limitation — process noncompliance recorded (read-only investigation)

The integration committer disclosed staged `--check` emitted 15 whitespace warnings despite
an explicit clean precondition. Verified independently with **`git show --check
945d80bc`** (read-only; exit **2**): exactly **15 trailing-whitespace warnings**, zero
other warning types (no space-before-tab, no EOF issues), in exactly 3 committed immutable
evidence captures:

1. `docs/web-control-centre/evidence/runtime-log-ui-c1c2-correction-20261213/python-population.txt` — lines 1, 8, 9, 10, 11
2. `docs/web-control-centre/evidence/runtime-log-ui-correction-20261213/python-population.txt` — lines 1, 8, 9, 10, 11
3. `docs/web-control-centre/evidence/runtime-log-ui-generation-guard-correction-20261213/python-population.txt` — lines 1, 8, 9, 10, 11

All are raw pytest-capture text (PowerShell NativeCommandError preamble with BOM and wrapped
warning lines). Root cause of the discrepancy: the integration receipt's hygiene scan
covered code files (`.py/.js/.html/.css`) and the tracked working-tree diff at checkpoint
time (these `.txt` captures were untracked then); `git show --check` on the COMMIT covers
all committed content, surfacing the 15 lines.

**Recorded consequences:**
- Process noncompliance: the commit was made with staged-check whitespace warnings present
  despite the clean precondition; this is recorded, not cured.
- The sealed evidence captures are NOT rewritten, amended or cleaned (immutable per
  directive and per the receipt's own hygiene intent — they are verbatim run captures).
- The commit must NOT be labeled "fully whitespace-clean". The integration receipt's
  "whitespace clean" line applies to its scan scope only; this limitation stands on record.
- No code-hygiene or privacy defect: zero warnings in any code file; captures contain no
  credentials, secrets or private conversation evidence (local interpreter paths are
  already-published precedent). Therefore NOT a BLOCKED condition; hygiene limitation
  recorded instead.

## 5. Boundaries

No acceptance claims; no H9/H12/register promotions; deployment and native-method holds
untouched; mirror retirement remains a separate nonrequirement. Raw unsanitized captures
(`committed-union-collect.txt`, `committed-union-run.txt`, `show-check.txt`,
`committed-paths.txt`) remain in the approved opencode temp only; the evidence directory
holds sanitized summaries and this receipt's tables only.