# LOG-Q runtime-log UI correction — independent delta retest (2026-12-13)

Outcome: **DONE (source-qualified) — original defects D1–D4 verified FIXED (sealed
31-check replay clean on both mirrors, exit 0), but the coordinator's two focused
material checks reproduce TWO REMAINING DEFECTS (C1, C2) on the corrected candidate.**
BUILD requires one combined correction packet. This is source-only validation:
installed/D02/H9/H12 holds remain open; source-only proof is not installed proof.
No browser, viewer, render, network, live action, stage, commit or push was performed.
The frozen candidate was NOT edited by this lane; writes limited to this report and
`evidence/runtime-log-ui-independent-correction-20261213/`.

## 1. Custody and pins (pre == post; candidate untouched)

- HEAD `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` (unchanged).
- Corrected candidate: `src/nexus/management/static/app.js` blob
  `c4585720…5bb5daac` / SHA-256 `B195F3FD…DC140309`; `index.html` blob
  `dff85ee6…24078` / SHA-256 `34F6C226…F1CE32`; `style.css` unchanged
  `B65DA081…D08929`. All three mirrors byte-equal. Full table in
  `evidence/…/source-hashes.txt`.
- Sealed reviewer harness re-run **unchanged**, hash-verified first:
  `A407F4A2FB44A28D44A85E1ECF85F145C5A5D6CF21116D5A6F991010BB26E9E9` (matches pin).
- Backend read **committed blob only** (`git show HEAD:src/nexus/management/server.py`,
  blob `5e986a07…3cb75`); live working-tree `server.py` never read.

## 2. Original defects D1–D4 — FIXED (verified, not assumed)

Sealed 31-check harness replayed unchanged against both mirrors of the corrected
candidate: **31 checks, 0 defects, 1 QUALITY, exit 0 on src and mirror**.

- **D1** (export after failed local validation downloaded previous result): FIXED —
  export handler now validates current controls first and blocks outright
  (`app.js:1387–1391`); S5a: 0 downloads, S5b: 0 server calls, S5c: no false
  exported-status wording.
- **D2** (export not bound to last successful query): FIXED — export re-sends the
  immutable stored body with `export:true` (`app.js:1359`, `:1402`), never the
  edited controls; S6a: export ran with the stored limit, S6b: download equals the
  displayed result.
- **D3** (busy export silently downloaded stale fresh): FIXED — explicit typed
  no-result guard with status message (`app.js:1380–1383`); S11: 0 downloads while busy.
- **D4** (misleading retained "redacted log export are not delivered" sentence):
  FIXED — stale sentence removed from `index.html`; replaced by delivered-capability
  truth; the narrow `test_management_status_workspace.py` correction requires the
  delivered assertions and forbids the stale claim, while retaining the original
  protections (`"/api/logs"` not in, `"setInterval"` not in). **No hidden
  weakening**: the only test change is that one assertion block; frozen-hash
  composition tests (H12) are untouched; no hash oracle altered.

**Q1** (client stamp regex accepts impossible calendar dates): unchanged, deferred —
committed backend rejects via `datetime.fromisoformat` (source-verified). No reopen
required; sealed S13 still records the QUALITY note.

**Improvement observed:** malformed-schema (200 with missing fields) now clears AND
hides the evidence region (S10b: children 0, hidden true) — the prior-round
visible-but-empty gap is closed.

## 3. REMAINING DEFECT C1 — export discards the actual export response and
downloads the stored displayed result (coordinator's A→B check, CONFIRMED)

- Source: `app.js:1402–1408`. The export handler awaits
  `api("/api/runtime-logs/query", "POST", {…stored body, export:true})` and then
  **discards the response**, calling `downloadJson(runtimeLogFresh.result, …)` —
  the previously displayed query's stored result.
- The source comment (`:1404–1407`) claims the POST "records the export intent
  server-side". **Unsupported**: the committed backend handler performs no such
  recording — it builds one `_log_query_result` envelope for both export values and
  adds only the `Content-Disposition` header for `export:true` (contract line 250:
  export changes delivery headers only, not the envelope). The invented behavior
  must not stand as justification.
- Deterministic repro (focused harness F1): display query returns response **A**
  (retrieved_count 3); the export POST returns a different actual response **B**
  (retrieved_count 5, as a real backend would when the snapshot advanced between
  the two requests). Observed: **download == A, not B** (F1b DEFECT, F1c DEFECT),
  while status claims "Exported as … using the exact displayed query with
  export:true" (F1d DEFECT — the success claim is not bound to the actual export
  payload). Same root cause during an in-flight export: F3b (downloaded stored
  result 10, required actual response D=12).
- Architectural requirement (coordinator decision): the export payload MUST be the
  actual validated successful export response, serialized from that response body;
  if the display is updated it must show the corresponding snapshot/query. No
  synthetic authorization/liveness POST that downloads prior data.
- What passes: the export POST body itself is the exact stored five-key body with
  `export:true` (F1a PASS) — the request side is correct; only the delivered
  payload provenance is wrong.

## 4. REMAINING DEFECT C2 — real input events during pending are silently
lost; the old-controls response wrongly re-enables current-export (CONFIRMED)

- Source: `app.js:1329–1335`. The input listener begins
  `if (!runtimeLogFresh || runtimeLogPending) return;` — edits during a query or
  during an export invalidate **nothing**: no generation bump, no fresh clearing,
  no stale marking, contradicting the listener's own stated contract in the
  comment at `:1326–1328` ("Editing any query control invalidates export
  freshness until Run query succeeds again").
- Repro (focused harness F2, real `input` handler dispatch on Limit while a
  deferred query is pending): the edit (64→32) is silently dropped (F2a DEFECT:
  fresh kept, status still "Running query…"). When the old-controls response
  lands, the query succeeds and **export is silently re-enabled** although the
  controls (32) no longer describe the stored query body (64), with a plain
  "Query completed…" status and no stale/control-change marking (F2b DEFECT).
  Clicking Export then POSTs `limit=64` while the controls show `32`, downloads
  the stored result, and claims "Exported as … exact displayed query" (F2c
  DEFECT).
- Same window during an in-flight export POST: F3a DEFECT (edit 64→16 during
  export pending; after success export re-enabled, stored body 64, controls 16,
  no marking).
- Required: an input event during pending must either invalidate (clear fresh /
  bump generation / disable export with honest marking) or the post-success state
  must refuse to re-enable export while controls diverge — never a silent
  re-enable that lets export carry a query the controls no longer describe.
- Note: the immutable stored-body binding itself is sound (F1a, sealed S6a); the
  defect is the silent loss + unmarked re-enable, not the binding.

## 5. Test evidence (canonical safe_pytest, supported interpreter)

Python 3.12.10; `scripts/safe_pytest.py` (packaged-import assertion + offline
guard, blocked events `[]`):

1. `tests\test_runtime_log_ui_contract.py` + `tests\test_management_status_workspace.py`
   + `tests\test_management_visual_contract.py -q --tb=short` → **44 passed**
   (actual counted: 16 + 12 + 16), exit 0. Minimal affected static suite; no
   moving-backend imports in any file run.
2. Sealed 31-check harness, unchanged, both mirrors → 0 defects, exit 0 (outputs
   preserved in the evidence dir).
3. New focused harness (independent, offline stub DOM, full app.js in vm), both
   mirrors → 10 checks, **8 DEFECT / 2 PASS, exit 1** (identical on src and
   mirror). Outputs: `focused-output-src.txt`, `focused-output-mirror.txt`.
4. Seven known frozen-hash composition failures: preserved separately, **not
   re-run**; those test files are untouched by the correction and their meaning is
   unchanged. The broad nine-file population was not re-run.
5. Static: 0 occurrences of innerHTML/insertAdjacentHTML/outerHTML/document.write
   in the corrected app.js (independent grep); rendering remains textContent-only.

Harness transparency: iterations fixed harness-side bugs only (template escaping,
gate `.then` factory wrapping, `results` exposure) and **tightened** two F2
assertions after the first clean run revealed a weak disjunct (export-disabled at
query start is the query guard, not input handling). No product source was changed
to satisfy the harness; first-run anomalies were harness errors, not product
verdicts, and are recorded here for custody.

## 6. Holds and gaps (explicit)

- **Installed-app replay, D02, H9 viewer STOP, accessibility, H12: OPEN/UNCHANGED.**
  Source-only validation is not equivalent to installed proof; no browser/render/
  viewer/screenshot/keyboard/zoom qualification performed or claimed.
- Backend binding verified against the committed HEAD blob only; no backend test
  executed; live `server.py` owned by another lane.
- C1 and C2 reported with exact source lines and deterministic repros; candidate
  frozen (not edited). BUILD's single combined correction packet must address:
  (a) serialize/download the actual export response (and remove the unsupported
  "records export intent server-side" comment), (b) handle input events during
  pending without silent loss or unmarked re-enable — then re-freeze, re-seal
  evidence and replay.
- Consumer inventory (source-qualified, frozen): untouched per instruction.

Evidence: `docs/web-control-centre/evidence/runtime-log-ui-independent-correction-20261213/`
(`focused-harness.js` SHA-256 `332E6F4B…73924`, `focused-output-src.txt`,
`focused-output-mirror.txt`, `sealed-replay-output-src.txt`,
`sealed-replay-output-mirror.txt`, `static-suite-output.txt`, `source-hashes.txt`,
`test-population.txt`).