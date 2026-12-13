# Runtime-log UI independent source/logic validation — 2026-12-13

Outcome: **DONE (source-only) — 4 defects reproduced, 1 validation-quality
finding, 1 observation; all session/pending/schema/persistence guards pass.**
This is independent source/logic validation of the uncommitted runtime-log UI
candidate. It is **not** installed-app proof and is not equivalent to one: H9
viewer qualification remains STOPPED, and D02/installed/accessibility/H12 holds
are unchanged. No browser, render, viewer, screenshot, network, live action or
real credentials were used; no source/test/old-evidence/status/contract edits
and no commits were made by this lane.

## 1. Scope, custody and pins

- Repository HEAD `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` (verified before
  and after; unchanged by this lane).
- Candidate under review (working tree, uncommitted):
  - `src/nexus/management/static/app.js` git blob `1afa87bd7bc83ff3ccad44b63939e9d02cdf3320`,
    SHA-256 `F6708842…09D0E868AA`
  - `src/nexus/management/static/index.html` git blob `caaff71595e7ac8867c2cf7e1388e92cc8d282b6`,
    SHA-256 `B2D282A6…88208DBE4125BB`
  - Pre/post hashes identical (full table in
    `evidence/runtime-log-ui-independent-20261213/source-hashes.txt`); both
    mirrors byte-equal for app.js/index.html/style.css; hashes match the
    producer receipt `runtime-log-ui-receipt-20261212.md` exactly, so the
    candidate bytes are the ones already recorded there.
- Backend read **committed blob only**: `git show HEAD:src/nexus/management/server.py`
  (blob `5e986a07fac97c3904743356b938b3e91053cb75`). The live working-tree
  `server.py` (moving, other lane) was never read; no test importing it was run.
  Committed handler `runtime_log_query` verified: strict `_json(strict_constants=True)`,
  `datetime.fromisoformat` stamp parsing, one `snapshot(64)`, authority rechecks
  before delivery, fixed export filename header, fixed 400/503 bodies.
- Method authority: pinned orchestration/native-method recovery not re-performed
  here; scoped independent review per lane instruction only.

## 2. Independent method (not producer-claim reuse)

New stub-DOM harness `evidence/runtime-log-ui-independent-20261213/js-independent-harness.js`
(Node v24.22.3, normal permissions, no guard bypass, no browser, no sockets):

- Loads the **full candidate app.js** in a `vm` context (not a producer-extracted
  region), so the real `signedOut`, `api`, `downloadJson` and generation-guard
  wiring execute together. Producer harness assertions were not assumed; every
  check below is an independent assertion tied to session/pending/error/invalid
  schema/export behaviour.
- 31 checks run against both mirrors; identical results (exit 1 both, 4 defects
  confirmed on each). Full output preserved per mirror.

## 3. Defects reproduced (stop affected cases; no candidate edits made)

### D1 — Export after failed local validation downloads the previous result (integrator DEFECT-A, CONFIRMED)

- Source: `app.js:1330` — `runRuntimeLogQuery` validation-error path
  (`catch (error) { runtimeLogStatus(error.message, true); return; }`) returns
  **without clearing `runtimeLogFresh`, disabling export or marking displayed
  rows stale**. `app.js:1358–1361` — the export handler then still sees
  `runtimeLogFresh` with a current generation and calls
  `downloadJson(runtimeLogFresh.result, …)`.
- Repro (harness S5): successful query (retrieved_count 7) → edit Limit to `0`
  (invalid) → click "Export current query".
- Observed: **1 download** of the previous body (`stale-body=true`, filename
  `nexus-runtime-retry-log-query.json`); 0 new server calls; status shows the
  validation error (no false "exported as …" wording — S5c passes), but the
  download itself occurs, violating "export is fresh actual same-query result
  only". Expected: no download.

### D2 — Export is not bound to the last successful query (integrator DEFECT-B, CONFIRMED)

- Source: `app.js:1359` calls `runRuntimeLogQuery(true)`, whose
  `runtimeLogQueryBody` reads the **currently edited input fields**, not the
  last successful query. The receipt's claim "Export re-runs the same bounded
  query" is false whenever fields changed after the successful query; the
  "Export current query" label is ambiguous about which query is exported.
- Repro (harness S6): successful query with limit 64 → edit Limit to `32` →
  click Export.
- Observed: export POST carries `limit=32` (S6a) and the downloaded body differs
  from the previously displayed successful result (S6b). Required: explicit
  binding to the last successful query (or disable export on any field edit) and
  no stale-result download.

### D3 — Export while `busy` silently downloads stale fresh result (same family, CONFIRMED)

- Source: `app.js:1327` — `runRuntimeLogQuery` returns immediately when `busy`,
  without running a query or setting any status; the export handler's
  post-await check (`app.js:1360`) still passes and downloads the old result.
- Repro (harness S11): fresh result present, `busy=true`, click Export.
- Observed: **1 download** of the stale result, no status message.

### D4 — Retained header sentence is now misleading product text (CONFIRMED, not harmless)

- Source: `index.html:231` retains verbatim "Live log filters, pause/resume and
  **redacted log export** are not delivered." while this slice delivers a
  redacted query export (`app.js` POST `/api/runtime-logs/query` with
  `export:true`). The new scoped sentence at `index.html:230` omits export from
  the undelivered list, so the two lines also contradict each other.
- This is literal preservation of an old oracle that is now false about product
  capability. It is a **product-text defect** requiring correction under the
  usual re-freeze/product-text authority; it must not be "fixed" silently here,
  and the producer contract test that pins the sentence
  (`test_runtime_log_ui_contract.py` line 46) encodes the stale claim.

## 4. Validation-quality finding (separate, no backend safety claim)

- Q1: the client stamp regex `RUNTIME_LOG_STAMP` checks shape and year bounds
  only; impossible calendar dates (`2026-02-30T00:00:00.000000Z`, month 13,
  hour 99) pass client validation (harness S13: `client accepted=true`). The
  committed backend parses with `datetime.fromisoformat` after exact-format
  checks and rejects these (source-verified, **not executed**). Client-side
  validation-quality gap only; no backend safety or execution claim made.

## 5. Observation

- Invalid schema (200 with missing `source_snapshot`/counts/rows): `runtimeLogFresh`
  stays null, no "Query completed" claim, stale/error status shown (S10a/c pass),
  and the evidence container is emptied — but it remains **visible but empty**
  (`hidden=false`, children 0) because `renderRuntimeLog` clears children before
  the throw and only sets `hidden=false`/`true` at the end. Not presented as
  fresh; minor cosmetic gap worth noting for the fix lane.

## 6. Checks that PASS (independent, both mirrors)

- S1 no automatic query on load (explicit Advanced action only).
- S2 exact five-key POST `{from_utc,to_utc,severity:"error",limit,export}`;
  export enabled only after success; honest empty-match "not proof of health"
  status; coverage/counters rendered from the response.
- S3 duplicate prevention while pending (exactly one fetch per action).
- S4 503 path: fresh cleared, export disabled, pending cleared, stale wording,
  no health claim.
- S7/S8/S9 late-response guards: sign-out during pending, sign-out + new login,
  and supersession by a newer query all discard late/old responses; inputs and
  export eligibility reset by `signedOut`.
- S12 no query-result/secret persistence in `localStorage`/`sessionStorage`.
- S14 local refusal of limit `1.5`, `65`, `0`, `-3`, `abc`.
- Static: zero `innerHTML`/`insertAdjacentHTML`/`outerHTML`/`document.write`
  occurrences in candidate app.js (independent grep count 0); rendering uses
  `textContent`/`createTextNode` only.
- Service/auth/draft/Advanced/skip-link functions untouched by the diff
  (diff confined to runtime-log region + `signedOut` additions + two static
  sections); baseline-pinned functions unchanged.

## 7. Test evidence (canonical safe_pytest, supported interpreter)

Interpreter `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`
(3.12.10); harness `scripts/safe_pytest.py` (packaged-import assertion +
offline guard). No moving-backend imports in any file run.

1. `python scripts\safe_pytest.py tests\test_runtime_log_ui_contract.py -q`
   → **15 passed**, guard blocked events `[]`, exit 0.
2. Smallest affected static consumers of the changed assets:
   `python scripts\safe_pytest.py tests\test_management_status_workspace.py
   tests\test_management_visual_contract.py -q --tb=short`
   → **28 passed** (12 + 16), guard blocked events `[]`, exit 0.
3. The seven known frozen-hash composition failures
   (`test_management_a02_projection.py` ×2, `test_management_batch_composition.py`
   ×5, exact node IDs in the producer receipt) are **preserved separately and
   not rerun**: the candidate bytes are hash-identical to those already recorded
   against those failures, and their meaning (pinning previous static bytes) is
   unchanged. The unchanged broad nine-file population was not rerun.
4. `node --check` not needed: the vm load of the full app.js parsed and executed.

## 8. Holds and gaps (explicit)

- **H9 viewer STOP absolute**: no browser/render/keyboard/zoom/human
  qualification performed or claimed; installed-app replay PENDING. Source-only
  validation here is not equivalent to installed proof.
- D02, accessibility, H12 and deployment/live/native-method holds unchanged.
- Backend binding verified against committed HEAD blob only; no backend test run
  (live `server.py` owned by another lane).
- Defects D1–D3 and text defect D4 are reported with exact repro/source; per
  instruction the candidate was **not edited** while held for review. Fix lane
  must resolve export binding/invalidation semantics and the stale product
  sentence under explicit authority, then re-freeze and replay.
- Harness iterations fixed harness-side bugs only (vm lexical-scope access,
  response-factory queue hygiene, initial Limit value mirroring
  `index.html value="64"`); product source was never changed to satisfy the
  harness.

Evidence: `docs/web-control-centre/evidence/runtime-log-ui-independent-20261213/`
(`js-independent-harness.js`, `harness-output-src.txt`, `harness-output-mirror.txt`,
`source-hashes.txt`, `test-population.txt`).
