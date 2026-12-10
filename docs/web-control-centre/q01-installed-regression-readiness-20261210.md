# Q01 installed-regression readiness memo (lane L50, 2026-12-10)

Lane: L50 (readiness memo only). Branch `feature/web-control-centre-v01`.
HEAD pin at memo capture: `90f56d3f8117bb5d8df3132f3c2a154556751ef2` (L50 dispatch fold; verified
via `git log`/`git status --porcelain`). Mid-draft the orchestrator landed L46 at `62b8b9fb`
(container lifecycle receipt); L45/L47/L48 evidence dirs and the L48 receipt are untracked lane
outputs arriving concurrently — cited below as preflight inputs, not committed by this lane.
This lane wrote exactly one file (this memo); no commits, no pushes, no git writes, no evidence
dirs, no register/status/e/source edits, no container or volume changes beyond one read-only GET.

## 1. Q01 test population

Register entry `UX-ACCEPTANCE-REGISTER-v1.json` lines 955–986: Q01, stage 09, findings UX01–UX11,
invariants INV01–INV10; scenario (line 983) "Frozen full and installed regression plus all affected
browser and negative controls."; oracle (line 984) "All applicable critical cases pass, no new
regression/exclusion, known failures/holds disclosed; exact package and evidence."; status
(line 985) `NOT_RUN`.

Three population components, per the scenario clause:

1. **Frozen full suite (checkout side).** The whole `tests/` tree at the run HEAD, executed via
   `scripts/safe_pytest.py` with its default target `tests` (safe_pytest.py:172) against packaged
   `src/nexus` only (asserted at lines 167–171; non-packaged import raises, lines 163–168). The
   offline audit guard blocks bind/connect/DNS/process (lines 114–120). The four `NETWORK_TESTS`
   (lines 20–26) are deselected by node id at collection (lines 149–161), matching the "4
   deselected" in every recent full-suite run. Population count is therefore defined by collection
   at the run HEAD, not hardcoded — the oracle requires exact package and evidence, so the run must
   record collected/failed/passed/skipped/deselected counts verbatim.

2. **Known-failure floor (L44/L49, verbatim).** Exactly 7 FAILED nodes, from the L44 replay at pin
   `bd7145e9d8138a2ff80062632282f65cbd36800f` (evidence
   `fullsuite-replay-post-l43-20261210/full-suite-stdout.txt` lines 237–243):
   - `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]`
   - `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]`
   - `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]`
   - `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]`
   - `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]`
   - `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]`
   - `tests/test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`
   Reference result line (stdout line 244): `7 failed, 3850 passed, 8 skipped, 4 deselected, 6
   warnings in 91.38s (0:01:31)`; guard line 245 `Offline guard blocked events: []`; cleanup note
   line 246 (tempdir PermissionError; exit code reflects the pytest result only). L49 memo
   (`h12-attribution-reconciliation-20261210.md`) attributes all 7 to the AMBIGUOUS H12 pin-drift
   axis (sealed-memo Groups 1–3; `pin-drift-disposition-20261209.md`). The floor may only be
   re-frozen with explicit re-freeze authority; it is never weakened or edited in place. Any Q01 run
   whose FAILED set is exactly these 7 nodes matches the floor; any additional FAILED node is a new
   failure requiring diagnosis before disclosure.

3. **Installed-app portion.** Observation: no test under `tests/` targets the live preview
   (`127.0.0.1:8765`) — grep for `8765|nexus-preview` in `tests/` matches only unrelated
   `installed_units` deployment fixtures. The pytest suite therefore measures the checkout, not the
   installed container. Installed-side coverage for Q01 consists of:
   - the HTTP-only probe steps in §2 (run against the live preview, read-only);
   - browser-scenario coverage delegated to lane receipts: L45 (U01–U08 installed-app/browser
     replay — receipt not yet landed) and L48 (Q02 rendered checks — receipt landed,
     `rendered-browser-checks-l48-receipt-20261210.md`);
   - `tests/docker_installed_safe_pytest.py` (dev-image helper that runs the same frozen suite with
     `Installed imports: site-packages/nexus; offline guard active` against installed imports,
     non-root, network=none). Recorded as a possible future extension; NOT run in this lane —
     container-side execution is H14/L47 territory and would need its own authorization.

## 2. Harness plan (exact commands)

PowerShell, from `H:\nexus-wcc-v01`. Interpreter: `J:\GitHub\nexus\.venv\Scripts\python.exe`.
Never bare root pytest (root mirror `nexus/` is historical; guard and packaged-import assertion are
the safety properties).

```powershell
$env:PYTHONIOENCODING = 'utf-8'
git -C H:\nexus-wcc-v01 rev-parse HEAD          # record; expect 62b8b9fb… (L46 landed) or later
git -C H:\nexus-wcc-v01 status --porcelain      # expect only untracked L45/L47/L48 lane outputs
J:\GitHub\nexus\.venv\Scripts\python.exe scripts/safe_pytest.py --check-guard
J:\GitHub\nexus\.venv\Scripts\python.exe scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin
```

Expected guard stdout lines (verbatim):
- `--check-guard` (safe_pytest.py:123–145): `Guard self-check: asyncio internal socketpair allowed;
  application bind/connect/DNS/process blocked before execution`
- suite run: `Packaged imports: <repo>/src/nexus; offline guard active` (line 171)
- suite run: `Offline guard blocked events: []` (line 178); exit forced to 1 if any event blocked
  (line 179), otherwise the pytest result is the exit code.

Notes: safe_pytest already appends `--import-mode=importlib -p pytest_asyncio.plugin -c
pyproject.toml --rootdir --basetemp` (lines 174–176); the explicit `-p pytest_asyncio.plugin` in the
command line is idempotent and kept per lane directive. `-o addopts=` neutralizes any inherited
addopts. The isolated-tempdir cleanup PermissionError note (L44 stdout line 246) may recur — it is
environmental, not a regression, and must be disclosed if present.

HTTP-only installed-app probe steps (read-only; no container/volume mutation; no login, no token):

| # | Probe | Expected | Records |
|---|---|---|---|
| P1 | `GET http://127.0.0.1:8765/` | 200, `text/html`, UI doctype | status, Content-Type, Server, byte length; body not persisted |
| P2 | `GET http://127.0.0.1:8765/health` | 200, `{"management": "available"}` (login-free sanitized status, per deployment spec) | status + exact body |
| P3 (negative) | `GET http://127.0.0.1:8765/api/status` no session header | 401 (management API auth-gated; route at `src/nexus/management/server.py:936`; unauthenticated API 401 observed by L46 case 1) | status only |
| P4 (negative) | `GET /` with cross-site `Sec-Fetch-Site` | 403 (middleware, server.py ~290–291; observed by L48) | status only |

Probes are recorded as URL, method, status, selected headers, timestamp. No POST, no `/api/login`
(brute-force/lockout risk; L46 NOT_RUN note), no credential material in any record. Do not stop,
restart, exec into, or modify `nexus-preview` or `nexus-state`.

## 3. Preflight (per APPROACH-VALIDATION-20261204.md, PROCEDURE steps lines 35–45)

Stage-08 H01/H02 dependency — resolved by L46 receipt (landed `62b8b9fb`,
`container-lifecycle-qualification-l46-receipt-20261210.md`): 6 lifecycle cases PASS (observed) on
isolated `nexus-l46-*` resources (lines 26–36); H01/H02 NOT closed — non-Docker journey, natural
expiry, lockout 429, and upgrade/rollback/uninstall remain NOT_RUN (lines 47–52); preview never
touched (lines 21–24). Implication: Q01 must not re-run lifecycle cases or infer H01/H02 closure;
the installed-container surface is only qualified for what L46 observed.

Q02 rendered dependency — resolved by L48 receipt (`rendered-browser-checks-l48-receipt-20261210.md`):
pre-login first-access screen checks 1–9 (lines 19–31); check 5 actual 200% browser zoom NOT
achieved, emulation only (lines 33–37); post-login panels not exercised (line 45); deviations:
skip-link focus not transferred, `favicon.ico` 401 (lines 41–42). Implication: Q01 must not claim
authenticated-view or actual-zoom coverage.

L45 (U01–U08 browser replay) and L47 (H14 image + D02): untracked evidence dirs appeared during
this memo
(`evidence/installed-browser-replay-l45-20261210/`, `evidence/h14-image-qualification-l47-20261210/`)
but no receipts landed at memo time. Preflight dependency: the Q01 run must not duplicate L45's
browser replay; if L47 produces an installed-image suite run via `docker_installed_safe_pytest.py`,
Q01 cites it rather than re-running.

Runnable independently now (no L45–L48 outcomes required):
- frozen full-suite replay at HEAD via safe_pytest (checkout side, offline guard);
- guard self-check `--check-guard`;
- HTTP-only probes P1–P4 against the preview (read-only, no resource mutation).
These are the frontier actions for the Q01 execution lane; per trial rules (lines 47–52), record
actual effort and disclosure deltas rather than assuming prior results substitute for replay.

## 4. Proposed write boundary, evidence layout, expected disclosure set

Execution lane write boundary: one receipt
`docs/web-control-centre/q01-installed-regression-receipt-<date>.md` plus evidence dir
`docs/web-control-centre/evidence/installed-regression-q01-<date>/` containing:
`full-suite-stdout.txt` (verbatim stdout incl. both guard lines and the FAILED/summary block),
`http-probe-log.md` (P1–P4 records, no secrets), `population-notes.md` (HEAD pin, counts, floor
comparison), and `case-log.md` if probes diverge. No register edit, no CURRENT-STATUS edit, no
source/test edits; orchestrator is sole committer. This mirrors the L46/L48 boundary pattern.

Expected disclosure set for the Q01 run:
- 7 known-HOLD (AMBIGUOUS H12) failures, verbatim as §1.2 — disclosed, not re-judged;
- new failures: none expected; any deviation from the 7-node floor is disclosed as new and diagnosed
  before any closure language;
- holds unchanged: H12/H13 (ledger lines 60–61), Q03 human-owner; preview availability closes no
  HOLD gate (CURRENT-STATUS lines 1619–1621);
- environmental notes: tempdir cleanup PermissionError if it recurs (L44 stdout line 246 pattern).

## 5. Observations vs inference

Observations (this lane): HEAD `90f56d3f` at capture, `62b8b9fb` after the L46 fold landed
mid-draft (git log/status); the 7-node
floor and summary/guard lines quoted verbatim from L44 evidence; safe_pytest guard semantics quoted
from source lines cited above; one GET `http://127.0.0.1:8765/` → status 200, `Content-Type:
text/html`, `Server: Python/3.12 aiohttp/3.14.5`, 29,962 bytes, body begins `<!doctype html>` with
the Nexus UI title (body not persisted to disk; single request only).

Inferences (not proven here): that a fresh frozen-suite run at current HEAD will reproduce the 7-node
floor (L44 replayed at `bd7145e9`; intervening commits are docs-only per git log, but this is an
inference until replayed); that P2–P4 expectations hold against the live preview (P2 corroborated by
L48's `/health` observation; P3/P4 by L46/L48 observations, not by this lane's probe); that L45/L47
outputs will not change the Q01 population definition.

## 6. What this lane did NOT do

- Did not run the frozen suite, `--check-guard`, or any pytest command.
- Did not run `docker_installed_safe_pytest.py` or any docker command; did not touch `nexus-preview`,
  `nexus-state`, or any `nexus-l46-*`/`nexus-l47-*` resource.
- Did not perform more than the one permitted read-only GET (no `/health`, no `/api/*`, no login).
- Did not commit, push, or write any git state; did not create evidence dirs or receipts.
- Did not edit the register, CURRENT-STATUS, ledger, or any source/test file.
- Did not claim Q01 closure, any HOLD gate closure, or treat L44 results as a substitute for replay.
- Did not publish credentials, tokens, private logs, or the probe response body.