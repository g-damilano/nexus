# Q01 installed-regression execution receipt — lane L55 (VALIDATE), 2026-12-11

Lane: L55 (VALIDATE), Q01 installed-regression execution. Branch
`feature/web-control-centre-v01`. Readiness plan: L50 memo
`q01-installed-regression-readiness-20261210.md` (landed `1dce9509`). Preflight: L45 `f5ddc4f7`,
L46 `62b8b9fb`, L47c `4fa73187`, L48 `8df48353` — all landed per dispatch.

**This receipt reports observed results only. No Q01 register closure is claimed; disposition is
orchestrator/register territory. No commits, no pushes, no register/CURRENT-STATUS/ledger/source/test
edits by this lane. Orchestrator is the sole committer.**

Evidence dir: `docs/web-control-centre/evidence/installed-regression-q01-l55-20261211/`
(`full-suite-stdout.txt`, `harness-run0-dispatched-literal-no-target.txt`,
`harness-runA-without-campaign-plugin.txt`, `http-probe-log.md`, `case-log.md`,
`population-notes.md`, `pin-worktree-record.txt`).

## 1. Pin and worktree isolation

- Run pin (HEAD at dispatch, verified `git rev-parse HEAD`):
  `4fa73187f2ac07b98755a0b72746fc481b41be61` — matches the dispatched expectation (L47c landing).
- Isolation: detached scratch worktree `H:\nexus-q01-l55-wt` created at the pin
  (`git worktree add --detach`, 4952 files). **All suite runs executed with cwd = the worktree**;
  the main working tree's uncommitted concurrent-lane bytes (L54 territory: src/nexus/, nexus/,
  tests/) were never read by the suite. Packaged-source isolation enforced structurally by
  safe_pytest.py:170 + the ImportCheck collection hook, and corroborated by Run B warning paths
  (`H:\nexus-q01-l55-wt\src\nexus\...`).
- Worktree state at run: clean at the pin except the untracked campaign plugin `zt_real_loguru.py`
  copied read-only from `H:\nexus-fullsuite-wt` (SHA-256
  `c56915f7e8765fe99f28c3dafcc5607464f39e7070696e6806aed7c45a279934`, source hash identical) —
  the L44 precedent (`fullsuite-replay-post-l43-receipt-20261210.md` §1).
- **Pin drift during execution (disclosed):** after the worktree was pinned, the main-tree HEAD
  advanced `4fa73187 → 3922ed75` via three orchestrator commits (`4fdb39ef` docs fold, `6a298389`
  docs L52c receipt, `3922ed75` fix(ui) skip-link focus target **with source/test changes**). This
  lane's results are attributed to the `4fa73187` population only. Any Q01 disposition against a
  later HEAD (including `3922ed75`) requires its own re-run; this receipt does not cover it.

## 2. Harness executions and guard lines (verbatim)

Three runs, all from the worktree, `PYTHONIOENCODING=utf-8`, interpreter
`J:\GitHub\nexus\.venv\Scripts\python.exe` (Python 3.12.10, pytest 9.2.0):

- **Run 0 — dispatched string literally** (`-B -P scripts/safe_pytest.py -q -o addopts= -p
  pytest_asyncio.plugin`, no target): `no tests ran in 1.08s`, exit 5. Observed cause:
  safe_pytest.py:172 `args = list(sys.argv[1:]) or ["tests"]` — the default `tests` target applies
  only when argv is empty; with flags present pytest received no path and collected nothing. The
  memo §2 "default target per safe_pytest.py:172" claim does not hold for this argv. Recorded
  verbatim, not papered over (`harness-run0-dispatched-literal-no-target.txt`).
- **Run A — dispatched string + explicit `tests`** (minimal correction realizing the dispatch's
  "default tests target" intent): `Interrupted: 6 errors during collection`,
  `4 deselected, 6 errors in 5.31s`, exit 2. All six collection errors are the documented
  two-layer loguru dependency (F2, CURRENT-STATUS L1002–1009):
  `ModuleNotFoundError: No module named 'loguru._datetime'; 'loguru' is not a package` for
  test_independent_preformat.py, test_runtime_log_api.py, test_runtime_log_export.py,
  test_runtime_log_owner.py, test_runtime_log_prefilter.py, test_runtime_log_source.py.
  Environment-attributable (missing `-p zt_real_loguru` campaign plugin), not a code regression;
  the population did not execute (`harness-runA-without-campaign-plugin.txt`).
- **Run B — L44-canonical invocation** (the floor-comparison run):
  `-B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests`
  with `LOGR_FACTS` provisioned via
  `scripts/management_replay_preformat_provision.py::provision_logr_facts()` (fresh temp path).
  Full population executed (`full-suite-stdout.txt`).

Guard lines, verbatim (identical in all three runs):
- Line 1: `Packaged imports: <repo>/src/nexus; offline guard active`
- Final: `Offline guard blocked events: []`

Note on the dispatch's expected `Packaged imports: <worktree>\src\nexus`: the harness prints the
**literal** `<repo>` placeholder (safe_pytest.py:171); this is expected behavior per the L44
receipt ("the literal `<repo>` placeholder is expected safe_pytest.py behavior"). The dispatch's
paraphrase is satisfied in substance — the import is from the worktree's `src/nexus` (line-170
assertion + ImportCheck hook + observed worktree src paths in Run B output) — but the literal
string differs from the dispatch's expected form. Recorded; no guard failure (`[]` blocked events
in every run).

## 3. Frozen full-suite result (Run B) vs the known-failure floor

Summary line (verbatim, `full-suite-stdout.txt` line 254):

`7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 89.12s (0:01:29)`

L44 reference (line 244): `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 91.38s
(0:01:31)` — **totals identical**; only elapsed time differs (environmental). Exit code 1 = the
pytest result (failures present); guard events empty.

FAILED node IDs (verbatim, lines 247–253; worktree path prefix `H:\nexus-q01-l55-wt\` vs L44's
`H:\nexus-fullsuite-l44-wt\` — node identities identical):

```
FAILED H:\nexus-q01-l55-wt\tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]
FAILED H:\nexus-q01-l55-wt\tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]
FAILED H:\nexus-q01-l55-wt\tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]
FAILED H:\nexus-q01-l55-wt\tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]
FAILED H:\nexus-q01-l55-wt\tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]
FAILED H:\nexus-q01-l55-wt\tests\test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]
FAILED H:\nexus-q01-l55-wt\tests\test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed
```

**Floor check: 7/7 verbatim match to the AMBIGUOUS-H12 floor (L44 lines 237–243 / L49
reconciliation). Zero new failures. Zero errors. The 4 deselected are the four NETWORK_TESTS
(safe_pytest.py:20–26).** The floor is disclosed, not re-judged or re-frozen; H12 attribution
remains L49's, and the floor is unchanged.

Cleanup note recurred verbatim (L44 line 246 pattern; environmental, exit code unaffected):
`Note: isolated tempdir cleanup incomplete (PermissionError); exit code reflects the pytest result`

## 4. Delta attribution vs L44 (`bd7145e9` → `4fa73187`)

14 intervening commits, **all docs-only** — verified via `git diff --name-only bd7145e9..HEAD`
(paths exclusively under `docs/web-control-centre/`; no src/, tests/, scripts/ or pyproject
changes). Verbatim list (newest first) in `population-notes.md` §delta; subjects: L44 receipt
(`ae2fb7c3`), L49 memo (`a8b2d9a5`), L46 receipt (`62b8b9fb`), L48 receipt (`8df48353`), L50 memo
(`1dce9509`), L45 receipt (`f5ddc4f7`), L53r memo (`aac83d22`), L47c receipt (`4fa73187`), plus
status folds (`8594e387`, `9ada5bf1`, `0ba68447`, `90f56d3f`, `5a46ed34`, `6bddbd4a`). No code path
changed between the two pins, consistent with the identical FAILED set and totals. (The L54
source edits landed only AFTER this run's pin, in `3922ed75` — see §1; they are outside this
delta's docs-only claim.)

## 5. Installed-app probes (P1–P4, read-only GETs to http://127.0.0.1:8765, 2026-12-11T01:52:47Z)

No login, no token, no credentials, no container/volume mutation. Full detail in
`http-probe-log.md`:

| Probe | Request | Expected | Observed | Verdict |
|---|---|---|---|---|
| P1 | `GET /` | 200, text/html, UI doctype | 200, `text/html`, `Server: Python/3.12 aiohttp/3.14.5`, 29,962 B, doctype `<!doctype html>` confirmed | MATCH |
| P2 | `GET /health` | 200, `{"management": "available"}` | 200, exact body `{"management": "available"}` (27 B, `application/json; charset=utf-8`) | MATCH |
| P3 | `GET /api/status` (no session header) | 401 | 401 | MATCH |
| P4 | `GET /` with `Sec-Fetch-Site: cross-site` | 403 | 403 | MATCH |

P1 deviation disclosed: the doctype-check ranged GET (`Range: bytes=0-14`) was ignored by the
server (full body returned to console); body NOT persisted to any artifact and contains no
credential material (pre-login UI shell). Byte count matches the L50 memo observation (29,962).

## 6. Holds, disposition notes, and NOT_RUN list

Holds/disposition (observations, not decisions):
- **H12 floor unchanged**: the 7 AMBIGUOUS-H12 nodes fail exactly as frozen; not re-judged, not
  re-frozen; L49 attribution stands unrevisited.
- H13 unchanged; Q03 human-owner unchanged; preview availability closes no HOLD gate
  (CURRENT-STATUS lines 1619–1621 per memo §4).
- **No register edits, no CURRENT-STATUS edits, no ledger edits by this lane.** Q01 register
  status remains whatever the register says; this receipt supplies observed results for the
  orchestrator's disposition.

NOT_RUN (honest list, per memo and dispatch):
- Browser-scenario coverage was NOT executed by this lane: L45's U01–U08 browser replay is itself
  NOT_RUN per the L45 receipt (token expired, restart forbidden); L48 covers pre-login rendered
  checks only (post-login views and actual 200% zoom NOT achieved). This lane claims neither.
- `tests/docker_installed_safe_pytest.py` (installed-image suite run): NOT_RUN — container-side
  execution is L47/H14 territory and needs its own authorization (memo §1.3).
- Container lifecycle: no docker commands, no `nexus-preview`/`nexus-state` interaction beyond the
  four read-only GETs; H01/H02 not touched, not closed (L46 subset only).
- No `/api/login`, no authenticated requests, no POST/negative-write probes beyond P3/P4.
- The suite was NOT run against the main working tree, against `nexus/` (historical mirror), or
  against installed site-packages; no bare root pytest was used.
- No re-run against post-pin HEAD `3922ed75` (§1) — out of this receipt's population.

## 7. Non-claims

- No Q01 register closure, no stage-09 oracle satisfaction claim, no HOLD-gate closure
  (H01/H02/H12/H13/H14/Q03 all remain open per their own receipts/memos).
- No claim that the checkout suite result transfers to the installed container image.
- No equivalence claim between Run B and any earlier run beyond the observed identical totals and
  FAILED set.
- No disposition decisions; the register floor wording is untouched.

## 8. Write boundary, credential scan, worktree disposition

- Writes: this receipt + evidence dir `docs/web-control-centre/evidence/installed-regression-q01-l55-20261211/`
  (7 files) only. No other file touched; `git status --porcelain` diff attributable to this lane is
  exactly those untracked paths (the main tree's other modifications/untracked dirs pre-date or
  post-date this lane's actions and belong to concurrent lanes/orchestrator).
- Credential scan: pattern scan (password/secret/api-key/authorization/bearer/cookie/session-token
  assignments) over all evidence files → **zero matches**; high-entropy hex scan → only (a) the
  plugin SHA-256 custody record and (b) file-content hashes inside the known-failure assertion
  diffs (verified as test artifact content, not secrets). No credential literal was written to any
  artifact; no probe response body persisted except the P2 exact expected JSON.
- Worktree disposition: `git worktree remove --force H:\nexus-q01-l55-wt` → exit 0; worktree gone;
  `git worktree list` no longer shows it. No residual state from this lane.
