# LOG-Q runtime-log UI defect correction receipt (2026-12-13)

Scope: repair the four independent-review defects (D1–D4) in the LOG-Q bounded
runtime-log UI plus the Q1 validation-quality note, with settled export
semantics, one narrow authorized oracle correction, and this versioned
correction receipt. Source-only: no browser, no viewer, no network, no live
operation, no stage/commit/push. This receipt records work performed; it is
not method certification, independent acceptance, or release authority.

Authoritative inputs (read-only):

- Defect report: `docs/web-control-centre/runtime-log-ui-independent-20261213.md`
- Sealed reviewer harness (immutable, never modified):
  `docs/web-control-centre/evidence/runtime-log-ui-independent-20261213/js-independent-harness.js`
  (SHA-256 `A407F4A2FB44A28D44A85E1ECF85F145C5A5D6CF21116D5A6F991010BB26E9E9`)
- Reviewer outputs (immutable): `harness-output-src.txt`,
  `harness-output-mirror.txt`, `source-hashes.txt`, `test-population.txt` in
  the same directory.
- Prior producer receipt: `docs/web-control-centre/runtime-log-ui-receipt-20261212.md`

Candidate custody at repair start (working tree, uncommitted; reviewer-recorded,
verified matching before edits):

- `src/nexus/management/static/app.js` git blob
  `1afa87bd7bc83ff3ccad44b63939e9d02cdf3320`, SHA-256
  `F67088427C4DE612BE736CB84A5C1AEE52DEE9B0DFBD696BA6F2DB09D0E868AA`
- `src/nexus/management/static/index.html` git blob
  `caaff71595e7ac8867c2cf7e1388e92cc8d282b6`, SHA-256
  `B2D282A66DF3D2AC0D64FABD1B7CFC809988208FB9B025A97ED51A0DBE4125BB`
- Repository HEAD `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` (unchanged by this
  lane; no commits made).

Backend facts were taken only from the committed blob recorded by the reviewer
(`5e986a07fac97c3904743356b938b3e91053cb75`, read via `git show HEAD:...`);
the working-tree `server.py` (other lane, modified) was never read or run, and
the inventory lane was untouched.

## Defect → correction mapping

### D1 (S5a) — stale download after invalid validation

Old behavior: an export click with locally invalid controls could still reach
a download path using a leftover `runtimeLogFresh`. Correction: the export
handler validates current controls first; invalid input returns a typed
`{outcome:"invalid"}` with an explicit "Export is blocked" status and performs
no POST and no download. Freshness invalidation on control edits happens in
the `input` listeners (freshness cleared, export disabled until Run query
succeeds again).

### D2 (S6a/S6b) — export not bound to the last successful query

Old behavior: export re-read the currently edited controls (e.g. Limit=32) and
downloaded the export response body rather than the displayed result.
Correction — settled semantics:

- Query success stores an immutable identity:
  `runtimeLogFresh = {generation, body, result}` (exact successful request
  body with `export:false`, generation, displayed result).
- Export re-sends that exact stored body with `export:true`
  (`Object.assign({}, runtimeLogFresh.body, {export: true})`); it never reads
  the edited controls.
- The export POST is the success gate: only after it succeeds AND the
  generation/session guard still passes does the handler download — and the
  downloaded file is exactly the stored displayed result
  (`downloadJson(runtimeLogFresh.result, ...)`), never the export response
  and never a leftover `runtimeLogFresh` as a success surrogate.
- Control edits (from/to/limit `input` events) clear freshness and disable
  export until Run query succeeds again, with "Controls changed since the
  last successful query" status.
- Error paths (parse/400, typed busy, stale generation, session change) clear
  freshness, hide/clear the evidence panel, and use stale wording; no old
  download survives parse-400, busy, session or generation changes; duplicate
  clicks while pending are ignored (single POST, single download); no
  carry across sign-out/new login.
- The unrelated `downloadJson` helper was NOT changed.

### D3 (S11) — busy/pending export with silent stale download

Old behavior: with `busy=true` and a manually set `runtimeLogFresh`, an export
click downloaded stale data. Correction: the typed busy/no-result guard runs
before any body access or download; status states a query is already running
or the session is unavailable; nothing was exported.

### D4 — stale product text in `index.html`

Old text claimed "Live log filters, pause/resume and redacted log export are
not delivered." — false once the bounded export ships. Replacement (scoped,
truthful): a bounded redacted JSON export IS provided via "Export current
query"; streaming, live filters, search, pause and resume remain explicitly
not delivered; the scoped unavailable-logs statement is retained. No fake
controls were added for the undelivered capabilities.

### Q1 (S13) — client stamp regex accepts 2026-02-30

Classified validation-quality only, not a safety defect: the committed backend
parses stamps with `datetime.fromisoformat` and rejects impossible calendar
dates with a 400. No backend change was made (backend safety unchanged); the
sealed harness continues to report this as QUALITY (1), not DEFECT. The client
regex was not loosened or tightened in this slice.

## Narrow authorized oracle correction (recorded old → new)

Only the log placeholder assertion in
`tests/test_management_status_workspace.py::test_logs_unavailable_is_plain_truth_not_unimplemented_fake_control`
was corrected. All other assertions in that test and all unrelated protected
oracles are preserved.

OLD (lines 73–76, pinned stale/false product text):

```python
    assert "Logs unavailable in this installation" in html
    assert "Live log filters, pause/resume and redacted log export are not delivered." in html
    assert "/api/logs" not in APP + html
    assert "setInterval" not in APP  # No active diagnostic polling/probing added.
```

NEW (semantic replacement — delivered bounded query/export truth, explicitly
undelivered capabilities retained, stale claim required absent):

```python
    # Narrow semantic correction (2026-12-13): the bounded runtime-log UI now
    # delivers a redacted query export, so the old blanket "redacted log export
    # are not delivered" sentence is stale product text. Require the delivered
    # bounded query/export truth and the explicitly undelivered capabilities.
    assert "Runtime retry log — bounded query" in html
    assert "Export current query" in html
    assert "redacted JSON export" in html  # delivered bounded export, stated truthfully
    for undelivered in ("streaming", "pause and resume", "are not delivered"):
        assert undelivered in html
    assert "redacted log export are not delivered" not in html  # stale claim removed
    assert 'api("/api/runtime-logs/query"' in APP
    assert "/api/logs" not in APP + html
    assert "setInterval" not in APP  # No active diagnostic polling/probing added.
```

The `/api/logs` absence and no-`setInterval` protections are preserved
unchanged. Calendar validation remains backend rejection (no backend safety
change; see Q1 above).

The seven frozen-hash composition failures
(`test_management_a02_projection.py` x2, `test_management_batch_composition.py`
x5, per the reviewer test population) were NOT re-run and NOT altered: the
static bytes changed, so those oracles are expected to fail on the new bytes,
but re-freezing them is not this slice's authority (no H12 authority held).
Their prior recorded failures stand; this slice claims no closure for them.

## Owned contract test updates (`tests/test_runtime_log_ui_contract.py`)

- Removed the pin on the false blanket sentence; now requires the truthful
  delivered/undelivered product text.
- `runRuntimeLogQuery()` call-site pin updated (function is now argless; two
  call sites: Run query and Export, both behind explicit click handlers).
- Added `test_export_is_bound_to_immutable_successful_query_and_gated_on_success`
  pinning the settled semantics: immutable identity storage, exact-body re-send
  with `export:true`, ordering api → generation/session guard → download,
  typed busy reason, input-edit invalidation wording, and multiple
  `runtimeLogFresh = null` clearing paths.

## Red baseline (preserved; not replayable from current bytes)

The red candidate was never committed (git blob `1afa87bd…` is not in the
object store), and the working-tree bytes were overwritten by the repair, so
the sealed harness cannot be re-run against the red candidate now. The red
result is preserved in the immutable reviewer outputs
(`harness-output-src.txt` / `harness-output-mirror.txt`):

- Sealed harness on candidate: 31 checks, 4 DEFECT (S5a stale download after
  invalid validation; S6a export ran with limit=32; S6b downloaded body
  differs from displayed result; S11 busy stale download), 1 QUALITY (S13),
  harnessError=false, exit 1. Mirror run: identical summary.
- This slice reproduced that red independently before editing (unedited sealed
  harness, working-tree candidate): same 31 checks / 4 defects / exit 1.

A HEAD-blob red replay was attempted and discarded: HEAD `e4a4843e` predates
the LOG-Q feature entirely (`runRuntimeLogQuery` undefined at HEAD), so the
HEAD blob is not the red candidate; the failed attempt file was removed from
the new evidence directory rather than preserved as misleading evidence.

## Green results (this slice)

Commands and results (Windows, Node v24.22.3; all offline, no browser, no
viewer):

1. `node --check src\nexus\management\static\app.js` — syntax OK.
2. Sealed reviewer harness (unedited), src:
   `SUMMARY checks=31 defects=0 quality=1 harnessError=false`, exit 0
   (`sealed-harness-green-src.txt`).
3. Sealed reviewer harness, mirror: identical summary, exit 0
   (`sealed-harness-green-mirror.txt`).
4. New correction regression harness (written fresh for this slice), src and
   mirror: `SUMMARY checks=15 failures=0 harnessError=false`, exit 0 each
   (`correction-harness-src.txt`, `correction-harness-mirror.txt`). Checks
   R0–R11 cover immutable identity, invalid-export blocking, bound-body re-send,
   displayed-result download, busy typing, edit invalidation, 400 evidence
   clearing, sign-out/no-carry, duplicate suppression, generation supersession,
   no persistence, and D4 product text.
5. Python population via `scripts\safe_pytest.py` (offline guard active,
   packaged imports `<repo>/src/nexus`):
   `tests\test_runtime_log_ui_contract.py tests\test_management_status_workspace.py
   tests\test_management_visual_contract.py -q --tb=short`
   → 44 passed, exit 0, `Offline guard blocked events: []`
   (`python-population.txt`).

Harness debugging note (actual cost, transparency): the first draft of the new
correction harness used `gate.then(okResponse(...))`, which evaluates
`okResponse(...)` eagerly and passes its result object as the `.then` callback
(ignored), so gated fetches resolved to `undefined` and R7–R9 failed falsely.
Diagnosed via a temp-dir probe (not evidence); fixed to
`gate.then(() => okResponse(...))`. The failure was in the harness, not the
app; the sealed reviewer harness was never modified.

## Custody hashes after repair (src and mirror byte-equal)

SHA-256 (verified equal across both mirrors):

- app.js `B195F3FDE1C99CB2399695A9B1BD0DE707B328030297D9DD7DADBC07DC140309`
- index.html `34F6C226FD1902F890DE3AFF350636BF6CEF3A519F6E51DDAF5134B877F1CE32`

git blob hashes (`git hash-object`; src == mirror for each pair):

- app.js `c45857200cae6ef2cf14e854f1fe778a5bb5daac`
- index.html `dff85ee6afcf0eaaee09bc79f91ab328a4924078`
- tests/test_runtime_log_ui_contract.py `501a00a6024003e2b78aed551dd3e52bf527a51b`
- tests/test_management_status_workspace.py `95e306ae97de75655a2fa6c226652aca26c907f2`

Reviewer artifact hashes (verified unmodified by this lane; SHA-256):

- js-independent-harness.js `A407F4A2FB44A28D44A85E1ECF85F145C5A5D6CF21116D5A6F991010BB26E9E9`
- harness-output-src.txt `DEA2AB481E646D42604C5F3D26846D4BC0342C1065C50A20B59F97E18677CF55`
- harness-output-mirror.txt `1CDBF6FA9A64A89F800C2CD2D75AC6F5A1FEA8C1AF6CDC321D8A463601890037`
- source-hashes.txt `58D96418416E283FF8659E0FE2470FA93739B0EA48472B503FA85694962C93C0`
- test-population.txt `812F52231599BBEC22C0BC00F5EFAA2C3ADB4761D5E84C796E1E417779CAE674`

New evidence directory (this slice):
`docs/web-control-centre/evidence/runtime-log-ui-correction-20261213/`

- `js-correction-harness.js` SHA-256
  `506BC769C2CA1F70B9430463B819515509ED2E823CF3C56618D670FA97E35A25`
- `sealed-harness-green-src.txt` and `sealed-harness-green-mirror.txt`
  (byte-identical) SHA-256
  `630203FD2D40C8CCE4DB758BAAAE9D6737628A145ECFCAE3828FEB99BF95D5FA`
- `correction-harness-src.txt` and `correction-harness-mirror.txt`
  (byte-identical) SHA-256
  `5E8A061D7082BA7542C686A896E9B2C6FA7207740A736C5C6B29DAAAE5ADBE1F`
- `python-population.txt` — 44 passed, guard blocked events `[]`, exit 0

Note: the green evidence files were written before the final receipt text was
settled; their contents (harness outputs) are unchanged by receipt edits. The
`sealed-harness-red-head-app.txt` failed attempt was deleted from the evidence
directory.

## Holds and remaining obligations (unchanged)

- No stage/commit/push performed; delivery is uncommitted source + this
  receipt + the new evidence directory.
- Installed-app replay (H9/D02 class holds) remains: no browser, viewer or
  installed-application validation was performed in this slice; all results
  are source-level harness results only.
- The seven frozen-hash composition failures stand as recorded; re-freezing
  them requires separate H12 authority, not held here.
- Inventory/server lane untouched: working-tree `server.py` never read;
  inventory files unmodified. `docs/web-control-centre/CURRENT-STATUS.md`
  carries unrelated modified content from another lane; not touched here.
- Deployment, live VPN operation and release publication remain outside this
  slice's authority.
- Q1/S13 remains an open QUALITY item in the sealed harness; no health or
  safety claim is made from it.

Status: DONE for this bounded repair slice (source-only). No acceptance is
implied beyond the recorded harness results above.