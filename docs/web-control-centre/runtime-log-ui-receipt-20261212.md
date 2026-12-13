# Runtime-log bounded UI receipt — 2026-12-12 slice (source-only, LOG-Q v1)

Status: **DONE (source delivery)**. Browser/render qualification is **NOT** part
of this delivery: H9 viewer qualification remains STOPPED, so installed-app
replay, keyboard, 200% zoom and human review are explicitly held and untested.
No commit, staging, push, merge, deploy, live action, browser or real
credentials were used in this slice.

## Scope actually changed

Write scope honored exactly:

- `src/nexus/management/static/index.html` and mirror `nexus/management/static/index.html` (byte-equal)
- `src/nexus/management/static/app.js` and mirror `nexus/management/static/app.js` (byte-equal)
- NEW `tests/test_runtime_log_ui_contract.py` (15 offline static/contract tests)
- NEW `docs/web-control-centre/runtime-log-ui-receipt-20261212.md` (this file)
- NEW `docs/web-control-centre/evidence/runtime-log-ui-20261212/` (this evidence)

`style.css` was NOT changed (existing tokens/components sufficed); both mirrors
therefore remain untouched and equal. No other source, test, contract, register,
status or evidence file was edited. The live working-tree `server.py` (owned by
another lane) was never read; the backend was verified only via
`git show HEAD:src/nexus/management/server.py` at HEAD `e4a4843e`.

## New behavior (exact)

Inside the existing Advanced panel only, the blanket "Logs unavailable in this
installation" placeholder was replaced by a scoped **"Runtime retry log — bounded
query"** section:

- Optional labelled `From`/`To` text fields, strict microsecond UTC
  `YYYY-MM-DDTHH:MM:SS.ffffffZ` (maxlength 27, client regex + year 1970–9998
  bound, from-not-after-to check); empty means unbounded within the retrieved
  snapshot only. Labelled numeric `Limit` field, min 1 max 64, default 64.
- **Run query** button (primary) — explicit user action only. No request on page
  load, navigation or Advanced disclosure; no auto-polling (`setInterval` absent).
- **Export current query** button — starts disabled; enabled only after a
  successful fresh result in the current session generation. Export re-runs the
  same bounded query with `export:true` and saves via the existing `api` +
  `downloadJson` with fixed filename `nexus-runtime-retry-log-query.json`.
- Request body is exactly the five contract keys
  `{from_utc, to_utc, severity:"error", limit, export}` POSTed to the committed
  `/api/runtime-logs/query` route. No unsupported service/severity/search/
  stream/pause/resume parameters exist anywhere in the new code.
- Response rendering shows every returned row field (all 11) and all declared
  coverage/retention/counters (retrieved/matched/returned/query_truncated and
  the full 13-field source snapshot: state, coverage, retention,
  attach_generation, capacity, snapshot_limit, truncated, oldest/latest
  sequence, evicted, discarded_on_attach, rejected, ignored, observer_failures).
  All rendering uses `textContent`/`createTextNode` only; no `innerHTML`,
  `insertAdjacentHTML`, `document.write` or `outerHTML` anywhere in app.js.
- Honesty statements: coverage/retention strings are displayed from the response;
  empty matches render "empty matches are not proof of health or absence of
  failures"; the section header states this is not health, not complete history,
  not a durable audit. Failed refreshes state that previously displayed rows are
  stale and not a health claim. The undelivered-capability statements are
  retained verbatim ("Live log filters, pause/resume and redacted log export are
  not delivered." plus a scoped "Logs unavailable in this installation beyond
  this bounded query…" sentence), preserving `test_management_status_workspace.py`.
- Duplicate prevention: a local `runtimeLogPending` flag plus disabled buttons
  block concurrent queries. Session-generation guard: every query takes
  `++runtimeLogGeneration`; `signedOut()` increments it and clears the log
  region, inputs and export eligibility, so a late response can never repopulate
  after sign-out/401 or after a newer query. `api()` already routes 401 to
  `signedOut()`. Export data is held only in an in-memory variable
  (`runtimeLogFresh`); nothing about query results is written to
  sessionStorage/localStorage, and it is cleared on sign-out.
- Visual grammar reused: navy/teal tokens, `nx-btn`/`nx-input`/`nx-field`/
  `nx-note`/`nx-mono`/`nx-selected` components, native `<label for>` bindings,
  44px control tokens, focus-visible outline from existing CSS, internal scroll
  via existing overflow rules. No theme, framework or new assets. Skip-link,
  icon sprite, auth, service, selection and draft semantics untouched;
  `renderAdvanced`, baseline-pinned functions (`servicePresentations`,
  `controlBlocker`, `requestControl`) and H12 frozen historical hashes untouched.

## Commands, population, native exit, guard

- Interpreter: system Python 3.12.10 (`C:\Users\giaco\...\Python312\python.exe`);
  no repository `.venv` exists on this host. Harness `scripts/safe_pytest.py`
  (packaged-import assertion + blocked-event audit). Node v24.22.3 for the
  offline JS checks.
- New contract tests: `python scripts\safe_pytest.py tests\test_runtime_log_ui_contract.py -q`
  → 15/15 passed, guard blocked events `[]`, exit 0.
- Combined nine-file static population: 228 collected, 221 passed, 7 failed,
  exit 1, guard blocked events `[]`. Exact command and failing node IDs are in
  `evidence/runtime-log-ui-20261212/test-population.txt`.
- `node --check` on app.js: syntax OK.
- Offline JS-logic harness (stub DOM, no browser, no sockets):
  `RUNTIME_LOG_JS_LOGIC_OK`, exit 0. Harness and output preserved in evidence.

### Initial failures (recorded, not hidden)

1. First contract-test run: 1 failure — a regex-escaping bug **in the test**
   (stamp pattern). Fixed in the test via `re.escape`; product source unchanged.
2. JS harness iterations: harness-side bugs (missing stubs; one from/to case
   needed both stamps populated). Fixed in the harness only.
3. Combined population: 7 failures, all frozen-hash composition oracles
   (`test_management_a02_projection.py` ×2, `test_management_batch_composition.py` ×5)
   that pin the PREVIOUS static bytes of app.js/index.html. These conflicts are
   inherent to any authorized static-UI change and require the usual
   versioned re-freeze authority; per this lane's scope they were neither
   repaired, rewritten nor weakened. `test_all_94_...` additionally shows
   environmental `__pycache__` membership drift on this host, independent of
   this slice; recorded, not claimed as caused here.

## Limitations and holds (explicit)

- **H9 viewer STOP is absolute**: no browser, render, keyboard, 200%-zoom or
  human qualification was performed or is claimed. Installed-app replay of this
  UI remains PENDING under the existing holds.
- Backend tests for LOG-Q were not run (live working-tree `server.py` is owned
  by another lane and forbidden here); binding is verified against committed
  HEAD source only.
- The seven frozen composition-oracle failures above remain open for the
  re-freeze/acceptance lane; H12's seven historical hashes are untouched.
- No commit was made (lane instruction: no staging/commit/push); the diff is
  preserved in the working tree with byte-equal mirrors, listed in
  `evidence/runtime-log-ui-20261212/scope-diff.txt`.
- Deployment/live-VPN/native-method holds are separate and unaffected.