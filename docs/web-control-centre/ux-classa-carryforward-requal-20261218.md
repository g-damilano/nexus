# UX-register Class-A carry-forward re-qualification receipt — 2026-12-18

Verification-only receipt. Rows S07, C01, C03, E01 of
`docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json` were re-qualified
against the current HEAD UI bytes. Docs/evidence only; no production, test, script or
CURRENT-STATUS change; no commit or push by this worker.

- Repository: H:\nexus-wcc-v01, branch `feature/web-control-centre-v01`
- HEAD at execution: `e7552d57e1c75952684ac3c019a2d03011ee3e98` (e7552d57)
- Interpreter: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`, cwd repo root
- Files changed by this worker (exactly two):
  1. `docs/web-control-centre/ux-classa-carryforward-requal-20261218.md` (this receipt, created)
  2. `docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json` (append-only
     `execution_history` entries for S07, C01, C03, E01; no other field touched)

## 1. Baseline pins vs current bytes

### Baseline (prior dispositions)

- Row dispositions: S07/C01/C03 from `A01-INTEGRATED-20261204`
  (`docs/web-control-centre/a01-qualified-20261204.md`, `a01-paired-installed-20261204.md`);
  E01 from A02 selective integration
  (`docs/web-control-centre/a02-selective-integration-20261204.md`,
  `a02-independent-disclosure-hold-20261204.md`).
- A01 raw source pin: `b985f7c62a295e870d9133d38ade587fbee6496d` (a01-qualified :24).
- Canonical app SHA256 pin: `9b6f3627…` (a01-paired :7, restated a02 :56).
- Baseline UI commit established for this delta: **`f6bf7577`** (2026-12-04,
  "Integrate accepted batch UI with exact A02 source composition"), via
  `git log -1 --format="%h %ad" --before=2026-12-05 -- src/nexus/management/static/app.js`.

### Current HEAD bytes (verified this run)

- `src/nexus/management/static/app.js` SHA256
  `95400c3846b8b7c62133fffc4e421f5b94a971f75620843ac0e07e0eb8f480e4`, 257,674 bytes.
- `nexus/management/static/app.js` SHA256 identical; both mirrors byte-equal
  (also asserted by the composition run, §2).
- Composition run confirms the frozen authority-function sha256 pins hold against the
  current bytes (tests/test_management_composition.py:13-25):
  `servicePresentations` = `9d0c314b2cc36ee601aa6d58946cfb064527c8c1e1548f352ff11582bad393c1`,
  `controlBlocker` = `e87ab7132570d82a56b3aa4ced3833d0cd72b9bf9d1181c1a918fe1fa9326978`,
  `requestControl` = `72c3de18bb46cc9880b6e3eab363cd6f1a821cffe95897c9565f051bc9319fb0`,
  and root-mirror byte equality for app.js/index.html/style.css passes
  (tests/test_management_composition.py:76-79).

### Affected-source delta, f6bf7577..e7552d57

`git log --oneline --since=2026-12-03 -- src/nexus/management/static/ nexus/management/static/`
lists 30 commits; UI commits since the baseline include the V10 series
(7eb1eadc, f07d1bfe, a81bb29b, 45498146, 85e1fefc, bd5fd2bf, c4c142ee, deece4ac/7eaf9800),
a97f0b5f, 945d80bc, 838163b8, 3922ed75, d7825bd4, 185cb96c, d1f6719f, df6bb81c, f64604d4
(SL-3), 0fdbd6bb (SL-5a), 91840952 (SL-5b-static), 8d8e2d11 (SL-6). 2f4d2cec is test-only.

Diffstat (`git diff f6bf7577 HEAD --numstat -- src/nexus/management/static/`):

| file | added | removed |
|---|---|---|
| app.js | 2317 | 155 |
| index.html | 158 | 33 |
| style.css | 410 | 0 |

### Per-row hunk classification (function names + line ranges)

**S07 — AFFECTED.** Code path: blocked-action reason / aria-describedby in
controlBlocker/requestControl/serviceCard action rendering.
- Baseline inline `renderServices` card rendering (baseline app.js 773-917) was
  restructured into `renderServices` (HEAD 1917-1998, +38/-111 in the region) plus an
  extracted `serviceCard` (HEAD 1999-2184; absent in baseline).
- Start/stop/reconnect blocker buttons keep the inline reason `aria-describedby`
  binding (HEAD 2101/2108, mirroring baseline 866/873) with an added settlement focus
  return on the scoped Overview surface (df6bb81c, serviceCard hunks
  `@@ -1954,6 +2011,9`, `@@ -1981,14 +2041,26`, `@@ -2006,8 +2078,18`).
- `reviewControl` (control approval gate) gained +7 lines of server-derived impact
  classification (91840952, HEAD 2242-2247) and serviceCard gained +31 lines of
  per-action impact preview (8d8e2d11, hunk `@@ -2115,6 +2115,37` in that commit).
- `controlBlocker` (baseline 927-937 -> HEAD 2185-2195) and `requestControl`
  (baseline 1002-1046 -> HEAD 2267-2311) bodies are byte-identical and are covered by
  the passing composition sha256 pins.

**C01 — AFFECTED (presentation composition only; app.js renderer unchanged).**
Code path: Advanced/technical disclosure composition.
- index.html Advanced panel gained exactly one Expert-view scope paragraph
  (0fdbd6bb, hunk `@@ -307,6 +307,7`, HEAD index.html ~310): "Expert view reveals
  detailed service health, the saved revision ledger, the bounded runtime retry log and
  runtime lifecycle controls. It grants no additional privileges…"
- app.js `renderAdvanced` body byte-identical (baseline 1047-1068 -> HEAD 2312-2332;
  two adjacent top-level runtime-log constants at HEAD 2334-2335 come from 945d80bc,
  outside the function); the `$("advanced")` change listener (`showAdvanced()`) is
  unchanged (hunk `@@ -1566,11 +3543,28` context intact; its additions are editor
  section navigation, outside the C01 scenario).
- Composition run at current bytes confirms the conceptual guidance remains
  Advanced-only with hidden-panel, no-cloned-id and shared-control invariants passing.

**C03 — AFFECTED.** Code path: Copy/configure/focus/retained-Stop.
- Copy configured-address handler reworked inside `serviceCard` (baseline 833-838 ->
  HEAD 2044-2063): dedicated `role="status"` copy status element with explicit
  "Configured address copied. This does not test listener reachability." text and
  error-class handling, replacing the bare `message()` fallback.
- Configure button carried into the restructured `serviceCard` with the unchanged
  blocked/disabled policy (`snapshot.unavailable || configurationConflict`,
  `dataset.serviceId` retained).
- Focus-return paths reworked: `closeEditor`-adjacent focus block now returns to the
  scoped service context (`@@ -192,17 +381,546` region tail and the guarded origin
  return), plus serviceCard settlement focus return (df6bb81c).
- Retained-Stop rendering sits inside the restructured `serviceCard`
  (renderServices +38/-111 region).

**E01 — AFFECTED-BUT-OUTSIDE-SCENARIO (for the draft/target oracle).**
Code path: editor draft/target.
- Draft/target core byte-identical: `openEditor` (baseline 324-358 -> HEAD 1436-1470),
  `closeEditor` (baseline 359-367 -> HEAD 1471-1479), `resumeEditor`
  (baseline 214-219 -> HEAD 932-937) all +0/-0.
- Changed hunks touch surrounding editor chrome only: `updateDraftContext`
  providers-view visibility branch (`$("library").hidden` condition plus provider-view
  compensation, hunk `@@ -192,17 +381,546`), one-line service-form submit change
  `setBusy(true)` -> `setBusy(true, "save")` (hunk `@@ -2204,7 +4319,7`), refresh
  partial-evidence messaging rewrite (hunk `@@ -2246,9 +4361,29`), and presentation-only
  editor-section navigation listeners with `aria-current="location"` (hunk
  `@@ -1566,11 +3543,28`). None alters draft preservation, target binding, membership
  carry or navigation mutation behavior. The independent disclosure hold (A02) is
  retained and is not closed by this receipt.

## 2. Fresh re-runs (verbatim results)

Guard self-check, run standalone first:

```
$ python -B -P scripts/safe_pytest.py --check-guard
Guard self-check: asyncio internal socketpair allowed; application bind/connect/DNS/process blocked before execution
```

Then per file `python -B -P scripts/safe_pytest.py -o addopts= -q -rs <path>` (exit
codes all 0; every run printed the standard warning
`PytestDeprecationWarning: The configuration option "asyncio_default_fixture_loop_scope" is unset.`
and the line `Packaged imports: <repo>/src/nexus; offline guard active`):

| # | file | result (verbatim summary line) | guard blocked events |
|---|---|---|---|
| 1 | tests/test_management_composition.py | `9 passed in 0.09s` | `Offline guard blocked events: []` |
| 2 | tests/test_management_v10_control_collection.py | `18 passed in 0.11s` | `Offline guard blocked events: []` |
| 3 | tests/test_sl5_expert_disclosure.py | `6 passed in 0.10s` | `Offline guard blocked events: []` |
| 4 | tests/test_management_v10_endpoint_editor.py | `20 passed in 0.14s` | `Offline guard blocked events: []` |
| 5 | tests/test_management_visual_contract.py | `16 passed in 0.14s` | `Offline guard blocked events: []` |
| 6 | tests/test_sl5b_effects_classification.py | `6 passed in 0.10s` | `Offline guard blocked events: []` |
| 7 | tests/test_management_workspace.py | `75 passed in 0.34s` | `Offline guard blocked events: []` |
| 8 | tests/test_management_workspace_zoom.py | `37 passed in 0.29s` | `Offline guard blocked events: []` |

Totals: 8 populations, 187 tests passed, 0 failed, 0 errors, 0 skipped; 0 guard
blocked events across all runs. The composition run (#1) explicitly confirms the
frozen trio sha256 pins (servicePresentations/controlBlocker/requestControl) and
root-mirror equality against the current HEAD bytes (§1).

Full per-run outputs retained at
`C:\Users\giaco\AppData\Local\Temp\opencode\run-<test-name>.txt` (session temp, not
committed).

## 3. Register entries appended

One `{"status": "PASS_SCOPED", "scope": "..."}` entry appended per row to
`execution_history` (S07, C01, C03, E01), matching existing style; prior entries,
top-level `status`/`execution_record`/`evidence`/`observed` fields and all other rows
untouched (append-only; `git diff` on the register shows 4 replaced anchor lines and
6 added lines only). File parses:
`python -B -c "import json;json.load(open(r'docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json',encoding='utf-8'))"` -> `JSON OK`.
E01's new scope text states "Independent disclosure hold retained" and claims no
keyboard or native-SUMMARY acceptance.

## 4. Scope attestation

Only the two files in the header were changed by this worker. Pre-existing workspace
state (modified `nexus_debug.log`/`nexus_info.log`, untracked evidence dirs,
`scripts/management_native_replace_transaction.py`,
`tests/test_management_native_replace_transaction.py`, other untracked receipts) was
observed before any edit and left untouched.

`git status --porcelain` filtered to this worker's edits:

```
 M docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json
?? docs/web-control-centre/ux-classa-carryforward-requal-20261218.md
```

No commit, no push, no stash, no production/test/script change.

## 5. NOT-CLAIMED

- No browser-rendering qualification (no actual browser render at 360/768/1440/1920 or
  zoom was performed by this re-qualification).
- No installed-app or live qualification; no deployment, VPN or live-server action.
- No human acceptance of any kind.
- No UX-register status promotion beyond the appended `execution_history` entries;
  top-level row statuses are unchanged.
- E01 independent disclosure hold retained; all existing holds (publication, native,
  full-assistive, host-clipboard, human gates) unchanged.
- No production or test behavior change; nothing was fixed, weakened or re-oracled.
- Method certification and G-gate acceptance are not inferred.