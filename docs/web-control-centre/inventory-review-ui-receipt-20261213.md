# Inventory change-review UI slice receipt — 2026-12-13

Bounded slice: bounded inventory change-review UI inside the existing Library
task. Source/test/docs only, **uncommitted** (no staging, commit, push,
browser, viewer, network, live or credential actions in this slice).

Base: HEAD `945d80bc0ffd80de34d186d5368508f900b0f433` (verified at slice
start). The backend inventory review endpoints (`src/nexus/management/
inventory_review.py`, `server.py` routes) were already committed and qualified
at this commit; this slice is read-only against them. The backend was not
modified.

## Scope actually changed

| File | Change |
|---|---|
| `src/nexus/management/static/app.js` | Library "review" task: capture/review/replace flows, session-bound baseline state, bounded api() error enrichment, rendering |
| `src/nexus/management/static/index.html` | Review section markup inside the existing `library-tasks` disclosure; one entry button in `library-actions` |
| `nexus/management/static/app.js`, `nexus/management/static/index.html` | Byte-identical mirrors (hash equality proven below) |
| `tests/test_inventory_review_ui_contract.py` | NEW Python source-contract tests (13 checks) |
| `docs/web-control-centre/evidence/inventory-review-ui-20261213/` | NEW harness + captured outputs + exit records |

`style.css` was not needed (all new controls reuse existing `nx-btn`/`nx-note`/
`nx-stack`/`nx-row` tokens; `.nx-btn` already carries `min-height:
var(--nx-control)` = 44px and the global `:focus-visible` outline). No new
top-level mode, wizard or navigation was added. No backend, core, existing
test, status register or prior-evidence edits. The two untracked
committed-replay artifacts (`inventory-log-committed-replay-20261213.md` +
evidence dir) and the pre-existing `CURRENT-STATUS.md` working-tree edit from
prior work are preserved untouched.

## Operator behavior delivered

- Library gains one button, "Review inventory changes", opening a task inside
  the existing disclosure. Nothing runs on page load, library disclosure,
  task navigation or refresh (proved by harness: only the `/api/auth` boot
  probe fires on load; navigation fires zero requests; refresh fires none of
  the review endpoints).
- **Capture baseline** (explicit; `expected_baseline_id: null`): stores the
  returned id memory-only, bound to the exact session token. Success text
  reports endpoint/region counts and states per-file consistency only and
  connectivity unverified. A malformed 200 reply is never adopted.
- **Review changes** (explicit; `baseline_id` frozen at click): renders added/
  missing/changed-class counts plus unchanged; per row old/new status,
  changed fields, fixed reasons, dependency-change count, and per-row saved
  service references or explicit "unknown". `affected_services_total` is
  never displayed (it counts (service, endpoint) pairs). `impact_truncated`
  renders "Saved-reference detail capped; not a complete list";
  `detail_truncated` renders counts only and explicitly refuses any
  "no missing" inference. Every row states connectivity is unverified. A
  review never advances or replaces the baseline (no auto-advance proved).
- **Replace baseline** is a separate review/confirm/cancel flow: the button
  only opens a confirmation panel (no request); Cancel changes nothing;
  Confirm captures with the captured id as `expected_baseline_id`.
- **409 conflict recovery**: `current_baseline_id` is retained only for the
  two inventory paths, status 409, and the fixed `inventory_baseline_conflict`
  reason, shape-validated (opaque token or explicit null). The conflict panel
  offers explicit choices — "Use current baseline" (adopts the reported id,
  no request) or "Capture new baseline" (clears the stale local reference, no
  request) — and in both cases the operator then runs an action explicitly.
  No auto-retry anywhere (proved by request-count assertions).
  `inventory_baseline_required` (e.g. after restart) offers only the fresh
  choice; `inventory_baseline_slots_full` and `inventory_scan_incomplete`
  are message-only. Session loss is the canonical 401 path (normal sign-in);
  a 401 never presents a 409 choice.
- **Failed scan**: the previous baseline is retained, displayed results are
  marked stale ("not a current comparison"), and only the fixed reason codes
  are shown — no exception text, paths or request contents are echoed.
- **Session binding**: the baseline is cleared on sign-out, on any 401, and
  on every new login; a baseline captured under one session token is inert
  under another. Owner+generation guards prevent a late response from
  resurrecting state after sign-out or being clobbered by a newer request.
- Service drafts survive Library navigation unchanged (selection set and
  dirty flag asserted untouched).
- Rendering is `element()`/`textContent` only; no `innerHTML` anywhere; no
  geographically inferred labels, no "reappeared"/"still_missing" vocabulary.

## Test evidence (exact, replayed in this slice)

Functional harness — full-app NodeVM, real registered listeners, stub DOM,
offline (no sockets/browser), actual committed backend schemas mocked:

- `node docs/web-control-centre/evidence/inventory-review-ui-20261213/
  inventory-review-functional-harness.js src/nexus/management/static/app.js`
  → **35 checks, 0 defects, native exit 0** (capture in
  `harness-output-src.txt`, exit in `harness-exit.txt`).
- Same harness against the mirror `nexus/management/static/app.js` →
  **35 checks, 0 defects, native exit 0** (`harness-output-mirror.txt`).
- Node v24.22.3. Checks cover: boot-only auth probe; navigation no-requests;
  exact payload key sets (`expected_baseline_id` / `baseline_id` only);
  capture→review add/change/missing with the real diff schema; total
  suppression; per-row refs/"unknown"; truncation notices; no auto-advance;
  replace confirm/cancel with exact captured-id payload; 409 conflict
  recovery with no auto-retry for both conflict variants; slots-full and
  scan-incomplete message-only handling with fixed codes; malformed 200 not
  fresh; late-response non-resurrection after sign-out; session binding;
  sign-out full clear; refresh never reviewing; draft unchanged.

Python source contract — packaged source + mirror:

- Invocation: `python -B -P scripts/safe_pytest.py -q --tb=short -o addopts=
  -p pytest_asyncio.plugin -p zt_real_loguru -p scripts.egress_diagnostic_
  test_cleanup tests/test_inventory_review_ui_contract.py
  tests/test_runtime_log_ui_contract.py tests/test_management_batch_import_ui.py`
  with `PYTHONPATH=H:\nexus-fullsuite-wt;H:\nexus-wcc-v01`,
  `PYTHONIOENCODING=utf-8`.
- Result: **41 passed, native exit 0**, offline guard blocked events `[]`
  (captured in `pytest-output.txt`, `pytest-exit.txt`). Python 3.12.10.
- Population: 13 new contract checks (mirror byte-equality for all three
  static assets, markup/labels/native controls, exact body keys, bounded
  enrichment allowlist, session binding/no persistence, generation/owner/
  shape guards, no-auto-run listeners, forbidden vocabulary, textContent-only
  rendering, busy-list inclusion, fixed reason handling) plus the existing
  runtime-log UI contract and batch-import UI suites (smallest affected
  neighbours; both still pass unchanged).
- The 7 frozen H12 hashes were **not** rerun in this slice, per directive.

## Custody (new hashes; prior evidence preserved)

New SHA-256 of this slice's edited/added files (computed 2026-12-13):

- `src/nexus/management/static/app.js` = `830921964BC3C895A5B661C982D0980E44340B3DCE7A0CD05FB19EBBB2D87523`
- `src/nexus/management/static/index.html` = `36D087B70886CE4677345F55E8613D63A58AFD7A4C272C2FD7DDA62F8641D3A1`
- `nexus/management/static/app.js` = `830921964BC3C895A5B661C982D0980E44340B3DCE7A0CD05FB19EBBB2D87523` (mirror equality proven)
- `nexus/management/static/index.html` = `36D087B70886CE4677345F55E8613D63A58AFD7A4C272C2FD7DDA62F8641D3A1` (mirror equality proven)
- `tests/test_inventory_review_ui_contract.py` = `51C3C541D7450539BB1226DF13E0F7865C50E897A8AB222135B8A3AFC5304897`
- harness `inventory-review-functional-harness.js` = `C119747737A02D7E43BA67E939D7C32B14049DAFC96686EDB23A961F6473D88C`

The previously frozen static hashes at commit `945d80b…` (`app.js`
`FBBDC616…59A2`, `index.html` `34F6C226…CE32`) are **legitimately superseded**
by this slice's edits; the prior receipts and evidence captures are preserved
byte-for-byte and were not rewritten. No commit was made, so the commit-level
custody manifest of `945d80b…` remains intact for that commit.

## Process record (honest, including failures)

- First harness run exposed 5 defects, all in the harness stub (flat stub
  nodes are not parented, so `deepText` missed the rows child) plus one real
  app polish found by the harness: the stale-results notice could duplicate
  across repeated failed reviews. The app was fixed (dedupe guard); no test
  oracle was weakened and no production behavior was removed. Final state:
  35/35 pass.
- First pytest run failed 3 new-contract checks, all test-side (wrong split
  anchor for `signedOut(reason = "expired")`, a placeholder assertion, and a
  regex matching the wrong `setBusy` list). All three were fixed in the test
  file only; app source unchanged by those fixes. Final state: 41/41 pass.
- Whitespace: zero trailing-whitespace lines in every file edited or added in
  this slice (checked; unlike the prior recorded commit noncompliance).
- Single-agent review only; no independent-agent review claimed.

## Remaining limitations (not claimed)

- **H9 viewer qualification remains STOPPED**: no browser, render, keyboard,
  200% zoom or human acceptance was performed or claimed. The harness is a
  source-level functional control with stubbed DOM, not a rendered screen.
- **Installed-app replay remains pending**: this slice proves source and
  offline functional behavior only; the installed journey (clean host →
  browser → signed-in Library review) is untested here.
- **Live deployment, VPN operation and release publication** require separate
  authority and were not performed.
- The visual design baseline evaluation of this new section (tokens, density,
  responsiveness with real rendering) is directional only until H9 qualifies
  it in a real browser.
- `affected_services` contents depend on saved configuration references; the
  UI displays exactly what the backend reports, including "unknown", and
  never infers completeness.