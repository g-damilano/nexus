# LOG-Q runtime-log UI — generation-guard minimal correction receipt (2026-12-13)

Scope: MINIMAL final repair of the one confirmed defect in the frozen candidate
(`runtime-log-ui-independent-final-20261213.md`, BLOCKED DEFECT): the export
handler downloaded the outdated response despite a real input event during the
in-flight export. No redesign, no new features. Writes limited to the owned
static `app.js` (both mirrors), the owned contract test, this receipt, and a
NEW versioned evidence directory. Sealed reviewer probes, old evidence,
backend/inventory, `CURRENT-STATUS.md` untouched. Source-only: no browser,
render, viewer, network, live action, stage, commit or push.

## 1. Custody

- HEAD `e4a4843e93d16652d09dbe288951b9ab9ddf3e05` — unchanged; no commits.
- Pre (frozen candidate, reviewer-pinned; verified identical before edits):
  - `app.js` SHA-256 `637D4D1D129BCE1A65501DDF4C4805119C1C48757AEAB4DE2D1F489A9019CF96`
    / blob `8cf6ebe925e00d6f8d1f3cdee28e646e06bb8f39` (src == mirror).
  - `index.html` SHA-256 `34F6C226FD1902F890DE3AFF350636BF6CEF3A519F6E51DDAF5134B877F1CE32`
    — NOT changed by this slice.
- Post:
  - `app.js` SHA-256 `FBBDC616913174248C054023F2E694D7A501FA45B4DCBD19C039D481431859A2`
    / blob `888801458701fb4e7d3be71a2a3ad87ffbe83300` (src == mirror byte-equal).
  - `index.html` unchanged `34F6C226…F1CE32`.
- Reviewer artifacts verified UNMODIFIED (recomputed): final probe
  `probe.js` SHA-256 `A548B2406B0F3B5FAB6B33094FFBF4D0AFC684E3DEE6640E7060F404D3485717`
  (matches pin `A548B240…5717`); sealed harness `A407F4A2…E9E9`; focused harness
  `332E6F4B…73924`; producer harness unchanged.
- `tests/test_runtime_log_ui_contract.py` SHA-256
  `C1C3E16811B161DC0AECE4943E363E7CBEBDD3DBFE9C5785C713D1665D351B21`.
- Backend: committed blob only, never read from the working tree; export
  contract unchanged.

## 2. Defect confirmed on the frozen candidate, then reproduced red

Reviewer source lines verified verbatim in the frozen candidate:
- `:1441–1444` comment redefining the fixed decision without authorization
  ("the actual response … is still delivered as the file").
- `:1445` pre-download guard checked only `!session || runtimeLogRequestOwner !== owner`
  — NO generation check.
- `:1456` `downloadJson(exportResult, …)` executed BEFORE the generation test
  at `:1457`; the `:1463–1467` else branch only LABELLED the delivery.

Red reproduction (unmodified probe, pre-edit candidate, both mirrors,
`probe-red-src.txt` / `probe-red-mirror.txt`, SHA-256 `F4342DC157D84BB2A0522D371D47F251469AF27BFEB7A2F2D01923B51D5FD0E5`):
`PASS P1-pre` (generation 1→2 bumped by the listener PROVED), `DEFECT P2`
(downloads=1; downloaded marker=EXPORT_B retrieved=5 — the outdated-controls
response), `DEFECT P3` (stale-labelled file not accepted), `SUMMARY checks=3
defects=2 harnessError=false`, exit 1 both mirrors — identical to the
reviewer's `commands-and-exits.txt`.

## 3. Actual diff (small — export handler only; three hunks in app.js)

1. **Guard + comment** (was `:1441–1445`): the unauthorized delivery comment
   is replaced by the standing-decision comment, and the pre-download guard
   gains the generation check:
   `if (generation !== runtimeLogGeneration || !session || runtimeLogRequestOwner !== owner) return {outcome: "no-result", reason: "stale"};`
   A real input event during pending export bumps generation → this guard
   returns BEFORE any download, render or storage, and the operator's newer
   "Controls changed …" status is never overwritten.
2. **Unreachable stale-delivery else removed**: the
   `if (generation === runtimeLogGeneration && runtimeLogFresh) { … } else { …diverged-delivery status… }`
   block is replaced by the unconditional single path (download actual
   response → `runtimeLogFresh.result = exportResult;` → render → one honest
   status). After the guard, generation is provably intact (no await between
   guard and update; fresh non-null because only the input listener and
   signedOut clear fresh and both bump generation), so the diverged-delivery
   branch was unreachable and is gone — no alternate semantics preserved.
3. **Catch path generation relevance**: the export error guard becomes
   `if (generation !== runtimeLogGeneration || !session || runtimeLogRequestOwner !== owner) return {outcome: "no-result", reason: "stale"};`
   so a late error cannot overwrite the newer control-change status or clear
   a newer request's state.

NOT changed: query path (already generation+owner guarded in try and catch),
input listeners, `signedOut` (owner cleared), `finally` owner-token cleanup
(pending slot stays until the request's own completion; Run re-enabled then;
Export stays disabled while `runtimeLogFresh === null`), `runtimeLogQueryBody`
(frozen body), shape helper, `downloadJson`, `index.html`.

## 4. Owned contract test (tests/test_runtime_log_ui_contract.py)

- Guard pin updated to the generation-inclusive line; ordering now
  api < guard < shape < download < update.
- New absence pins: `"still delivered as the file"` and
  `"but the query controls changed after that request was sent"` (the
  unauthorized comment and the removed else-branch status).
- New pin: the generation-inclusive guard line appears exactly twice in the
  export region (success path + catch path).
- Removed the stale presence pin that referenced the now-deleted else-branch
  status (its replacement is the stronger absence pin above). All prior
  protections kept: C1 absence pins, busy typed no-result, input-listener
  invalidation pins, owner-token counts, frozen body, two-API-call-sites.
- Transparency: the FIRST population run after the source edit FAILED
  (exit 1) on that one stale pin; the pin was updated and the final run is
  green. Recorded here, not hidden.

## 5. New source-owned regression (NEW evidence dir)

`generation-guard-regression.js` — written fresh here, offline stub DOM, FULL
app.js in a vm context. Asserts download COUNTS directly (no conditional-pass
inference):
- **G1** real registered input event during a DEFERRED EXPORT →
  `downloads === 0` (count asserted), generation 1→2 proven, status
  "Controls changed …". PASS.
- **G1b** no stranded/stale state: fresh null, export disabled, Run re-enabled
  by the request's own finally, pending false, owner null. PASS.
- **G2** real registered input event during a DEFERRED QUERY →
  `downloads === 0`, stale response ignored (fresh null, evidence display
  unchanged, no "Query completed"). PASS.
- **G3** late 503 during pending export AFTER a control edit → status NOT
  overwritten (catch-path generation relevance). PASS.
- **G4** unchanged-controls export still downloads the ACTUAL response
  (downloads=1, marker EXPORT_D, retrieved=6, fresh identity updated). PASS.
- `SUMMARY checks=5 defects=0 harnessError=false`, exit 0 on both mirrors.

## 6. Results (Node v24.22.3, Python 3.12.10, `scripts/safe_pytest.py` packaged imports)

1. **Final probe (release gate, UNMODIFIED `A548B240…5717`)**: red 3 checks /
   2 defects / exit 1 (both mirrors) → green `PASS P1-pre`, `PASS P2`
   (`downloads=0` count asserted), `SUMMARY checks=2 defects=0
   harnessError=false`, exit 0 both mirrors
   (`probe-green-src.txt`/`probe-green-mirror.txt`, SHA-256
   `2A0FBB38A37CB5EEF2A96275249183034E4C04A0567B96D02A9034A7C821FC18`).
   Check-count note: P3 is recorded by the probe ONLY when `downloaded > 0`
   (the probe's own condition, unmodified); with downloads=0 it does not
   execute, so green shows checks=2 vs red's 3. The prohibition itself is
   asserted by P2's direct download count, not inferred.
2. **Sealed 31-check harness (UNMODIFIED)**: `SUMMARY checks=31 defects=0
   quality=1 harnessError=false`, exit 0 both mirrors
   (`sealed-green-src.txt`/`sealed-green-mirror.txt`, SHA-256
   `2126DC3BF9D16F735D2C6CAA1F82624313BCCA3A60C73D77F3BCC01DB96EB025` —
   identical to the prior packet's sealed record). D1–D4 and C1 retained:
   S5a/S5b/S5c typed-invalid protections and S6b (download is the actual
   export response; body differs from previously displayed result) all PASS.
   S13 (client-side date regex vs committed backend parser) remains the
   single deferred QUALITY note — unchanged.
3. **Prior focused harness (UNMODIFIED)**: `SUMMARY checks=9 defects=1
   harnessError=false`, exit 1 both mirrors
   (`focused-after-src.txt`/`focused-after-mirror.txt`, SHA-256
   `09A94208D02CB8BF8B0410E2FB1DC82142AE9674DE1EC4CFFA04B12B855F7144`).
   The single DEFECT is **F3b**, which unconditionally demands that the
   diverged-control response D (retrieved=12) be downloaded
   (`last download retrieved=5` = the earlier F1 download B). That expectation
   CONTRADICTS the standing decision this correction implements (input event
   during pending → generation diverged → NO download; a stale-labelled file
   is not accepted). Per the final report §2, the focused harness's eligible
   verdicts belong to the earlier pinned candidate and were superseded
   pending this correction; the final probe (extended to the query-pending
   window by this lane's G2) is the governing release check. The harness was
   NOT modified to get green, and this DEFECT is reported, not hidden. All
   C1 checks (F1b/F1c/F1d) and F2a/F2b/F3a PASS.
4. **Producer regression harness (UNMODIFIED)**: `SUMMARY checks=15
   failures=0 harnessError=false`, exit 0 both mirrors
   (`producer-green-src.txt`/`producer-green-mirror.txt`, SHA-256
   `0978485CED05AA1839163694CFD678C53DBCD6A362F4A1CE9D0946E66DD08F62`).
5. **Python population (canonical)**: `python scripts\safe_pytest.py
   tests\test_runtime_log_ui_contract.py tests\test_management_status_workspace.py
   tests\test_management_visual_contract.py -q` → 44 tests, all pass
   (44 dots, `[100%]`), exit 0, `Offline guard blocked events: []`
   (`python-population.txt`, SHA-256 `620CBA5F75B5DA689A7762CE21357F415D09BA7A937B0C66775B180CFB9A4649` —
   byte-identical to the prior packet's population record). The seven
   historical frozen-hash tests remain untouched/not re-run.
6. `node --check` clean on both mirrors.

## 7. Evidence directory (new, versioned)

`docs/web-control-centre/evidence/runtime-log-ui-generation-guard-correction-20261213/`
- `probe-red-src.txt` / `probe-red-mirror.txt` — `F4342DC1…5FD0E5` (3 / 2 defects / exit 1)
- `probe-green-src.txt` / `probe-green-mirror.txt` — `2A0FBB38…21FC18` (2 / 0 / exit 0)
- `regression-green-src.txt` / `regression-green-mirror.txt` — `CDA70B76…AB125`
  (`CDA70B766CC933B712F0BB0E22CA527F19BC938F015686B68BAEFB46494AB125`) (5 / 0 / exit 0)
- `sealed-green-src.txt` / `sealed-green-mirror.txt` — `2126DC3B…EB025` (31 / 0 / 1 quality / exit 0)
- `focused-after-src.txt` / `focused-after-mirror.txt` — `09A94208…7144` (9 / 1 = superseded F3b / exit 1)
- `producer-green-src.txt` / `producer-green-mirror.txt` — `0978485C…F62` (15 / 0 / exit 0)
- `python-population.txt` — `620CBA5F…49` (44 pass / guard [] / exit 0)
- `generation-guard-regression.js` — the new source-owned regression harness

## 8. Holds

- No stage/commit/push; delivery is uncommitted source + this receipt + the
  new evidence directory.
- Installed-app replay (H9/D02 viewer STOP), accessibility and H12 re-freeze
  remain open. Source-only verdict; no browser/render/viewer/live action.
- Q1/S13 remains deferred QUALITY.
- Next step per the final report: reviewer narrow retest — replay the sealed
  probe (now exit 0) and the extended query-pending window (G2), then re-freeze.

Status: DONE (source-qualified) for the generation-guard minimal correction —
the release-gate probe is green on both mirrors with a directly asserted
download count of 0, sealed D1–D4/C1 and the producer regressions are green,
and the one focused-harness DEFECT (F3b) is a superseded expectation that is
reported here rather than hidden or worked around.