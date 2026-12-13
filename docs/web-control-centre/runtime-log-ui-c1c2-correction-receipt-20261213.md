# LOG-Q runtime-log UI C1/C2 combined correction receipt (2026-12-13)

Scope: one combined correction packet for the two remaining material defects
(C1 export provenance, C2 input-during-pending relevance loss) reported in
`docs/web-control-centre/runtime-log-ui-independent-correction-20261213.md`.
Original D1–D4 fixes are retained (sealed 31-check replay clean, verified
below, not assumed). Writes limited to the owned static `app.js` (both
mirrors), the owned contract test, and this receipt plus a new versioned
evidence directory. Source-only: no browser, viewer, render, network, live
action, backend change, stage, commit or push. Inventory/server lane and
`docs/web-control-centre/CURRENT-STATUS.md` untouched.

## 1. Custody (pre == post for everything not owned by this slice)

- HEAD `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` — unchanged; no commits.
- Pre-correction candidate (reviewer-pinned, verified matching before edits):
  - `src/nexus/management/static/app.js` SHA-256
    `B195F3FDE1C99CB2399695A9B1BD0DE707B328030297D9DD7DADBC07DC140309`,
    blob `c45857200cae6ef2cf14e854f1fe778a5bb5daac`
  - `src/nexus/management/static/index.html` SHA-256
    `34F6C226FD1902F890DE3AFF350636BF6CEF3A519F6E51DDAF5134B877F1CE32`,
    blob `dff85ee6afcf0eaaee09bc79f91ab328a4924078` — NOT changed by this
    slice (C1/C2 are app.js-only; the D4 product text stays).
- Post-correction (src == mirror byte-equal):
  - app.js SHA-256
    `637D4D1D129BCE1A65501DDF4C4805119C1C48757AEAB4DE2D1F489A9019CF96`
  - index.html SHA-256 `34F6C226…F1CE32` (unchanged)
- Reviewer artifacts verified UNMODIFIED by this lane (SHA-256 recomputed):
  - `evidence/runtime-log-ui-independent-correction-20261213/focused-harness.js`
    `332E6F4B4A3BBB3F7BDA50D99AD2198802A70EF11F13B87D987FDAF19F773924`
    (matches the report pin `332E6F4B…73924`)
  - `evidence/runtime-log-ui-independent-20261213/js-independent-harness.js`
    `A407F4A2FB44A28D44A85E1ECF85F145C5A5D6CF21116D5A6F991010BB26E9E9`
    (matches the sealed pin)
- Backend: committed blob only, never read from the working tree; no backend
  change. The export contract is NOT redefined — the committed backend
  `_log_query_result` envelope with `Content-Disposition` for `export:true`
  stands; the unsupported "records the export intent server-side" claim was
  removed from the source comment and status text.

## 2. Red record (preserved; exact failed output)

Reproduced by me on the pre-correction candidate before any edit, with the
reviewer's focused harness unmodified (`focused-red-src.txt`):

- `SUMMARY checks=10 defects=8 harnessError=false`, exit 1 — DEFECTs F1b,
  F1c, F1d (export discarded the actual response, downloaded stored A, false
  success claim), F2a/F2b/F2c (input during pending query silently lost; old
  response wrongly re-enabled export; stale-controls export carried), F3a/F3b
  (same during in-flight export; downloaded stored 10 instead of actual D=12).
- This matches the reviewer's immutable `focused-output-src.txt` /
  `focused-output-mirror.txt` (8 DEFECT / 2 PASS, exit 1) exactly. Those
  files were not touched; my red reproduction is additional evidence.

## 3. C1 correction — export delivers the ACTUAL successful export response

- The export POST response is no longer discarded. The handler keeps the
  response (`exportResult`), runs a safe shape check
  (`runtimeLogResultShapeOk`: object with string `contract`, array `rows`,
  object `source_snapshot`), and only then downloads it:
  `downloadJson(exportResult, RUNTIME_LOG_EXPORT_FILENAME)`.
- Guards before download: session present and the request-owner token still
  owned (`!session || runtimeLogRequestOwner !== owner` → stale, no download).
  A malformed 200 is an error path: freshness cleared, evidence cleared and
  hidden, no download.
- Displayed snapshot and fresh identity are updated to the actual export
  response when the controls still describe the query (generation intact):
  `runtimeLogFresh.result = exportResult; renderRuntimeLog(exportResult);`.
  The stored body (five keys, `export:false`) is unchanged, so later exports
  still re-send the exact successful query body with `export:true`.
- When controls changed after the request was sent, the actual response is
  still delivered as the file (the request the operator explicitly sent
  produced it), but the display and fresh identity are NOT updated to it:
  the status truthfully states the displayed evidence is stale and Run query
  must precede any further export. No synthetic authorization/liveness POST,
  no prior-data re-delivery.
- Status text no longer claims an unbound "exact displayed query" success:
  it states the file is the actual response to the export request and that
  the displayed evidence now shows that export response.
- Bodies are frozen by copy/immutable state, not shared mutable caller
  objects: `runtimeLogQueryBody` returns `Object.freeze({...})` (fresh per
  call), and the export POST body is `Object.assign({}, runtimeLogFresh.body,
  {export: true})` (own copy). The `result` field update above is the
  coordinator-sanctioned "update fresh identity to B", not a body mutation.

## 4. C2 correction — input during pending cancels relevance explicitly

- The input listener no longer returns during pending. ANY input event on
  from/to/limit now: bumps `runtimeLogGeneration`, clears `runtimeLogFresh`,
  disables export, and sets an honest "Controls changed since the last
  successful query…" status stating that any in-flight request will be
  ignored when it finishes and nothing stale is displayed, enabled or
  carried. No blind auto retry.
- The pending UI is not stranded: a per-request owner token
  (`runtimeLogRequestOwner`) separates request ownership from generation
  invalidation. The request stays pending (Run stays disabled) until its own
  completion; its `finally` clears the pending slot and re-enables Run ONLY
  if it still owns the slot. A stale response (generation bumped by an edit,
  or sign-out, or a newer request) is ignored: never rendered, stored,
  downloaded or used to re-enable export. `signedOut` clears the owner token
  so a late old-session response never clobbers signed-out or new-login
  state.
- Same behavior for query and export edits while awaiting; Export remains
  disabled until a new successful query with the current controls.
- The query path's stale guard now also checks the owner token; its shape
  check makes a malformed 200 an explicit error (fresh cleared, evidence
  cleared/hidden, no "Query completed" claim) instead of relying on a render
  exception.

## 5. Actual diff (owned files only)

`src/nexus/management/static/app.js` (mirror byte-identical), six regions:

1. State declarations — added `let runtimeLogRequestOwner = null;`
   (per-request owner token) beside `runtimeLogGeneration`/`runtimeLogPending`/
   `runtimeLogFresh`.
2. `signedOut` — added `runtimeLogRequestOwner = null;` so in-flight requests
   from the old session can never clobber the reset UI.
3. `runtimeLogQueryBody` — return changed from a plain object literal to
   `Object.freeze({from_utc, to_utc, severity, limit, export})` (frozen fresh
   copy per call). New helper `runtimeLogResultShapeOk(result)` added.
4. Input listeners — removed the `if (!runtimeLogFresh || runtimeLogPending)
   return;` early-out; every input event now bumps generation, clears
   freshness, disables export and sets the "Controls changed … in-flight
   request will be ignored … nothing stale is displayed, enabled or carried"
   status.
5. `runRuntimeLogQuery` — captures an owner token; stale guard extended with
   `runtimeLogRequestOwner !== owner`; explicit malformed-result error path;
   `finally` cleanup gated on `runtimeLogRequestOwner === owner` (clears
   owner, pending, re-enables Run, export per freshness).
6. Export click handler — keeps the response; session/owner guard; shape
   check; `downloadJson(exportResult, …)` (was
   `downloadJson(runtimeLogFresh.result, …)`); generation-conditional display
   + fresh-identity update (`runtimeLogFresh.result = exportResult;
   renderRuntimeLog(exportResult);`) with truthful status; diverged-control
   status ("controls changed after that request was sent … displayed evidence
   is stale"); error catch gated on session/owner; `finally` owner-gated.
   The unsupported "records the export intent server-side" comment is gone.

`tests/test_runtime_log_ui_contract.py` (owned) — the export-semantics test
was re-pinned to the new architecture (no relaxation; the old pins referenced
source that intentionally no longer exists):

- OLD pins: `downloadJson(runtimeLogFresh.result, RUNTIME_LOG_EXPORT_FILENAME)`
  present; ordering api < generation/session guard < download with the
  `generation !== runtimeLogGeneration` guard line.
- NEW pins: ordering api < session/owner guard < shape check <
  `downloadJson(exportResult, …)`; `downloadJson(runtimeLogFresh.result,`
  ABSENT (the C1 defect pattern); `"records the export intent server-side"`
  ABSENT; `runtimeLogFresh.result = exportResult;` and
  `renderRuntimeLog(exportResult);` present; diverged-status text present;
  input listener bumps `runtimeLogGeneration += 1;` with the ignored-in-flight
  wording; `runtimeLogRequestOwner` present with `= null` count ≥ 3 (signedOut
  + both finally blocks); body freeze pin `Object.freeze({from_utc`; all
  prior protections (busy typed reason, Controls-changed text,
  `runtimeLogFresh = null` count ≥ 2, five-key body, endpoint pin) kept.

`tests/test_management_status_workspace.py` — NOT changed by this slice (the
narrow D4 oracle correction from the prior slice stands). The seven
frozen-hash composition failures were not re-run and not altered (no H12
authority).

## 6. Green results (full-app vm, not isolated snippets)

Windows, Node v24.22.3, Python 3.12.10; `scripts/safe_pytest.py` packaged
imports `<repo>/src/nexus`, offline guard active.

1. Focused reviewer harness (UNMODIFIED, `332E6F4B…73924`), src:
   `SUMMARY checks=9 defects=0 harnessError=false`, exit 0
   (`focused-green-src.txt`); mirror identical (`focused-green-mirror.txt`).
   Check-count note (transparency): the red run had 10 checks because F2c is
   a conditional evidence record that only executes when
   `reEnabled && controlsDiverge`. With C2 fixed, the old-controls response no
   longer re-enables export (F2b PASS, reEnabled=false), so F2c does not
   execute by design. The harness file was not modified; the missing record
   is the fixed behavior, not a removed check. All of F1-pre, F1a–F1d, F2a,
   F2b, F3a, F3b PASS: download == actual response B/D; input during pending
   invalidates and marks; no wrong re-enable.
2. Sealed 31-check reviewer harness (UNMODIFIED, `A407F4A2…E9E9`), src and
   mirror: `SUMMARY checks=31 defects=0 quality=1 harnessError=false`, exit 0
   (`sealed-green-src.txt`, `sealed-green-mirror.txt`). Original D1–D4
   verified retained; S6b passes because the export success updates the live
   fresh identity's result to the actual export response (the focused
   architecture the coordinator mandated), so "download is the displayed
   result" still holds — no sealed test was touched to get green. Q1/S13
   remains the single QUALITY note (backend rejects impossible calendar
   dates; unchanged).
3. Producer regression harness (prior slice's `js-correction-harness.js`,
   unmodified), src and mirror: `SUMMARY checks=15 failures=0
   harnessError=false`, exit 0 (`producer-harness-green-src.txt`,
   `producer-harness-green-mirror.txt`) — R0–R11 including R3
   (download == fresh identity result), R5 edit invalidation, R7/R7b
   sign-out/no-carry, R8 single POST/single download, R9 supersession.
4. Python population (minimal affected static files; the 7 historical
   frozen tests not re-run):
   `python scripts\safe_pytest.py tests\test_runtime_log_ui_contract.py
   tests\test_management_status_workspace.py tests\test_management_visual_contract.py
   -q --tb=short` → **44 passed**, exit 0, `Offline guard blocked events: []`
   (`python-population.txt`).

## 7. Evidence directory (new, versioned)

`docs/web-control-centre/evidence/runtime-log-ui-c1c2-correction-20261213/`

- `focused-red-src.txt` — pre-fix reproduction, 10 checks / 8 DEFECT / exit 1
  SHA-256 `9BF80058E16FDC08770FE77ED5BA04BAD74AD14DD4043E65610B30484BC66E56`
- `focused-green-src.txt` / `focused-green-mirror.txt` — 9 checks / 0 defects /
  exit 0, SHA-256 `02AED6A6442BEFAFEF7ED9D59AAF255143E753ACADF15A9735174B6EDC54908C`
- `sealed-green-src.txt` / `sealed-green-mirror.txt` — 31 / 0 / 1 quality /
  exit 0, SHA-256 `2126DC3BF9D16F735D2C6CAA1F82624313BCCA3A60C73D77F3BCC01DB96EB025`
- `producer-harness-green-src.txt` / `producer-harness-green-mirror.txt` —
  15 / 0 / exit 0, SHA-256
  `0978485CED05AA1839163694CFD678C53DBCD6A362F4A1CE9D0946E66DD08F62`
- `python-population.txt` — 44 passed, guard `[]`, exit 0, SHA-256
  `620CBA5F75B5DA689A7762CE21357F415D09BA7A937B0C66775B180CFB9A4649`

## 8. Holds and remaining obligations (unchanged)

- No stage/commit/push; delivery is uncommitted source + this receipt + the
  new evidence directory.
- Installed-app replay, H9/D02 viewer, accessibility and H12 re-freeze remain
  OPEN; source-only proof is not installed proof. No browser/render/viewer/
  keyboard/zoom validation performed or claimed.
- Deployment, live VPN operation, release publication remain outside this
  slice. Backend unchanged; live `server.py` owned by another lane, untouched.
- No new features were added; this packet only makes the existing bounded
  query/export flow correct. Q1/S13 stays an open QUALITY note.

Status: DONE (source-qualified) for the C1/C2 combined correction packet —
both material defects have deterministic green evidence on the full-app vm
and the original D1–D4 fixes are retained by the unchanged sealed replay.
No acceptance beyond the recorded results is implied.