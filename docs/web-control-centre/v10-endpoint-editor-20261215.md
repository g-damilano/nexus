# V10 endpoint-editor STAGE A — real markup + behavior (CSS deferred to STAGE B)

- **Date:** 2026-12-15
- **Branch:** `feature/web-control-centre-v01`
- **HEAD:** `bd5fd2bf2a8a7e479b590f8ae9607809ea7721bd` — **unchanged; nothing staged, nothing committed** (per slice authority). No STATUS edits.
- **Scope:** Real markup and behavior for the endpoint editor — browse column + selection tray, presentation-only section navigation — with new tests, harness coverage and this receipt. **Zero CSS changes**: `style.css` is untouched (STAGE B owns styling).

## 1. What changed (permitted files only)

| File | Change | Identity |
|---|---|---|
| `src/nexus/management/static/index.html` | `#editor` gains ancestor class `nx-v10-service-editor`; 3-button `<nav id="editor-sections">` (targets `editor-section-endpoints-target` / `editor-section-settings-target` / `editor-review`, initial `aria-current="location"` on Endpoints only); fieldsets 1 and 2 gain `tabindex="-1"` + section-target ids; fieldset 1 gains 2-column wrapper `div.nx-v10-editor-columns` → browse column `div.nx-v10-editor-browse` (search, scope details, evidence, import row, `#endpoints`) + `<aside id="editor-selection-tray" class="nx-v10-selection-tray" aria-label="Selected endpoints">` holding `#selection-problems`, `#selected-count`, always-visible `#selection-review` `<ul>`, `#editor-review-open`. No nested form/fieldset in the tray. | blob `b2e77563…` → `e17b3f25…`; SHA-256 `500B00AD68FD0536E464A947BEAADFAE71DBEBE35BC75517E2C639B18CACC546`; +28/−17; 358 CRLF / 0 bare LF |
| `src/nexus/management/static/app.js` | `endpointFocusKey()` recognizes `$("selection-review").contains(active)`; `updateReview()` tray iterates **all** `draft.selected` with the existing `qualification(records.get(id))` text, per-ID Remove button (`tray-remove:` selection keys — distinct from problem-list `remove:` keys — `aria-label="Remove <id> from selection tray"`, `draft.selected.delete(id)` + `draft.dirty = true` + `renderEndpoints()`); section-nav wiring (zero HTTP; nav is the only writer of `aria-current="location"`; outside every frozen region). | blob `4a3ec89f…` → `8e8d3de0…`; SHA-256 `34E3A56C02B36FCF7B42894CF59E111FCB6C6734AA21B0756899309F87FDD4DC`; +32/−2; 4160 CRLF / 0 bare LF |
| `nexus/management/static/index.html`, `nexus/management/static/app.js` | Byte-identical mirrors (verified: identical SHA-256 above). | — |
| `docs/web-control-centre/option-b-workspace-harness-20261214.js` | **Purely additive** (+238/−0): recording `scrollIntoView` stub in `makeElement` (stub-fidelity fix; the stub previously lacked it) + `scrollCalls` array + section 16 probes. No existing assertion weakened or removed. | blob `6c20250b…` → `62e4a1d4…` |
| `tests/test_management_v10_endpoint_editor.py` | **New** — 19 tests covering markup structure, preserved ids/legend order, single submit, tray semantics, focus registry, frozen-region separation, inert hooks. | — |

**Not touched:** `style.css`, any frozen-oracle test, `STATUS` files, `nexus_debug.log`/`nexus_info.log` (pre-existing modifications only), all other receipts/evidence.

## 2. Preserved invariants (verified)

- `#editor`, `#service-form` remain the single canonical editor; exactly one `type="submit"` (`#save`) inside the form.
- All existing ids preserved (`endpoint-search`, `selection-problems`, `selection-problem-list`, `selected-count`, `selection-review`, `editor-review-open`, `endpoints`, …); legend order `1 · Choose endpoints` / `2 · …` unchanged.
- Frozen composition regions (`servicePresentations`, `controlBlocker`, `requestControl`) SHA-pinned by `tests/test_management_composition.py`: **9/9 pass post-edit**, exit 0.
- Stale-pin counted strings still present exactly once each (H12 set): `function restoreEndpointFocus(key, reveal = false)`, `["BUTTON", "SUMMARY"].includes(event.target.tagName)`, `restoreEndpointFocus(libraryReturnFocus.selectionKey, true);`, `id="editor-review-open" class="nx-btn" type="button"`.
- Endpoint-row/region membership, search filtering and qualification text behavior unchanged; the tray never filters — search-hidden, missing, stale and blocked draft members all remain listed with the existing qualification strings.
- Tray Remove deletes **only** that id, marks `draft.dirty = true`, re-renders via `renderEndpoints()`; no automatic replacement.
- `refresh()` never replaces draft membership (harness 16c).

## 3. Deliberate deviations (recorded, not hidden)

1. **Dropped string:** the `<details><summary>Review exact selection</summary>` wrapper around `#selection-review` was removed — the tray `<ul>` must be always-visible per the slice requirement. The string "Review exact selection" no longer appears in `index.html`; it is not pinned by any live test (only frozen evidence snapshots reference it).
2. **Missing reference file:** the referenced `v10.html` layout reference was not present on disk; the 2-column layout (browse left, `<aside>` tray right, inside fieldset 1) was implemented from the task text. The `<aside>` wrapper satisfies `test_problem_review_not_inside_group_or_exact_selection_disclosure` (requires a `section#editor` ancestor; no `<details>` ancestor).
3. **Baseline count discrepancy:** the handoff summary cited 193 passed for the 6-file pytest baseline; the measured value on the identical, unchanged test files is **173 passed** (exit 0, guard `[]`). 173 + 19 new = 192 population total, all passing. Recorded as measured; no test file was modified, so the count cannot have drifted.

## 4. Test results (native exit codes; runner `scripts/safe_pytest.py`, Python 3.12.10)

| Run | Result | Exit | Guard |
|---|---|---|---|
| Harness (full, post-edit) | **429/429 assertions passed** (baseline 378 + 51 new section-16 checks) | 0 | n/a |
| Harness baseline (pre-edit, recorded) | 378/378 | 0 | n/a |
| pytest 6-file baseline population | 173 passed | 0 | `[]` |
| pytest population + new file (7 files) | **192 passed, 0 failed** | 0 | `[]` |
| pytest new file alone | 19 passed | 0 | `[]` |
| pytest composition alone (frozen pins) | 9 passed | 0 | `[]` |

Packaged-import check passed in every run (`<repo>/src/nexus`); offline guard blocked events `[]` everywhere.

## 5. Harness section 16 behavior coverage

- **16:** signs in through the real `#login-form` submit path (single listener), selects `svc-alpha` via the rail, opens the configuration tab and the existing "Edit configuration" entry; draft bound to the saved service.
- **16a:** tray shows the saved member with existing qualification text and count; tray Remove carries `tray-remove:` key + own aria-label; problems section hidden for a clean draft; zero HTTP.
- **16b:** browse checkbox → tray grows; location expansion; **search-hidden member stays in the tray** (browse filters, tray never does); clearing search restores browse without touching the tray.
- **16c:** fixture override with a missing (`se-sto-99`) and blocked (`pl-waw-01`, "Blocked — certificate expired") member; fresh draft carries both; tray keeps both with existing qualification text; problems section surfaces them; `endpointFocusKey()` recognizes the tray; per-ID Remove deletes only that id, sets `draft.dirty`, re-renders, focus falls back to the visible `#endpoint-search`; zero HTTP after the legitimate `refresh()`.
- **16d:** section-nav moves focus onto real targets (`editor-section-endpoints-target`, `editor-section-settings-target`, `editor-review`), records `scrollIntoView({block:"start"})`, moves `aria-current="location"` to exactly the clicked button, leaves draft/selection/controlView untouched, issues zero HTTP; rail never carries `aria-current="location"`.
- **16e:** fixture routes restored; ends signed out (`session === ""`) — the same terminal state the harness would have reached without section 16.

## 6. CSS hook contract (STAGE B pending — hooks are inert until then)

`nx-v10-service-editor` (on `#editor`), `nx-v10-editor-columns`, `nx-v10-editor-browse`, `nx-v10-selection-tray` (on the aside), `nx-v10-section-nav` (on the nav). No CSS rules were added; `test_new_hooks_are_inert_until_the_css_slice` asserts no styling references them yet. **STAGE B must style these hooks** (2-column layout, tray visibility, nav marking) without altering the markup or behavior contracts above.

## 7. Holds kept separate

- No commit/staging (slice authority), no STATUS edits, no live deployment or VPN operation, no native-method claims.
- Visual acceptance of the editor layout remains open until STAGE B styles the hooks and the screens are rendered and qualified.

## 8. Evidence

`docs/web-control-centre/evidence/v10-endpoint-editor-20261215/behavior/`:
- `harness-final.txt` — full harness output, 429/429, exit 0
- `pytest-population.txt` — 7-file population run (192 passed), exit 0, guard `[]`
- `pytest-endpoint-editor.txt` — new test file alone (19 passed)
- `pytest-composition.txt` — frozen-region composition alone (9 passed)
- `source.diff` — unified diff of the two canonical source files
- `results.json` — hashes, blobs, numstats, run results, deviations

---

## Correction addendum (STAGE B, 2026-12-15)

The body above is preserved byte-for-record; this addendum records two corrections made by the STAGE B increment (receipt: `docs/web-control-centre/v10-endpoint-editor-stageb-20261215.md`):

1. **§3 deviation-2 is corrected — the reference file DOES exist.** `<DESIGN_ATTACHMENT>/nexus-design-review-v10.html` was verified present this session: 539158 bytes, SHA-256 `03EC8D94B485FFF053719B834652E98BE692FB48826ADE078D26CA4D00F3475B`, matching the handoff citation exactly. The earlier "not present on disk" record was wrong (the lookup at STAGE A time failed). STAGE B styling was developed against this reference's two-column browse + selection-tray composition.
2. **§6 "hooks are inert until STAGE B" is superseded.** STAGE B landed the scoped-CSS editor segment in `style.css` (both trees); the five hooks now carry real styling. The test `test_new_hooks_are_inert_until_the_css_slice` recorded above was replaced by `test_new_hooks_are_styled_by_the_scoped_editor_segment` (scoped-CSS oracle). The markup/wiring contracts in §1–§2 and §5 remain unchanged and still hold.

All other recorded facts (test results, deviations 1 and 3, holds) stand as measured at STAGE A.

---

## 2026-12-15: Combined STAGE A+B staging fold (staging-only, awaiting coordinator)

- HEAD `bd5fd2bf2a8a7e479b590f8ae9607809ea7721bd` on `feature/web-control-centre-v01` unchanged; index empty pre-fold. This fold: receipt append + CURRENT-STATUS entry + minimal sanitized evidence dir + explicit individual staging of the whitelist. No commit, no tests, no network, no reset/checkout/clean/stash.
- Pre-stage disk verification (read-only, 52 checks / 0 failures; sanitized derivative at `evidence/v10-endpoint-integration-20261215/disk-verification.txt`): all three static mirror pairs byte-equal; full 64-hex pins for every whitelisted file; style.css EOL census 312 CRLF / 0 bare LF / 0 bare CR with prefix [0:22592] `25d5a184...` and base [0:19362] `19d8ad91...` preserved and HEAD blob == prefix CR-removed; three segment markers unique at offsets 17616/19362/22594; frozen authority regions (servicePresentations/controlBlocker/requestControl) identical to HEAD and pin-matched; 22 public style-test IDs unchanged; no diff hunk intersects semantic band [410,634]; harness numstat +238/-0 with git hash `62e4a1d4...` (raw == path-aware).
- Verification finding (recorded, NOT retro-approved): the session-local combined independent verdict contains two 62-char SHA tokens that are invalid-length transcriptions (2 chars short each: the index.html token differs in its middle window; the editor-test token is a clean 2-char deletion at offset 57). Root cause: transcription corruption in the temp review document, not disk drift. Disk corroborated by the full-form pins in section 1 of this receipt, the Stage A independent verdict line 15, and the behavior evidence `results.json` post_sha256, with index.html confirmed by two independent hash computations. The corrupted tokens carry no authority; the verdict substance (DONE, source-only, H9 hold) stands. Details: evidence-dir README + qualification-results.json.
- Qualification numbers kept separate (never merged or summed): canonical 14-file run 329 passed (exit 0, guard `[]`); repo harness post-B 429/429; legacy repair 30/30; 495 cited from prior temp evidence, NOT rerun here. The 10 pre-existing RED failures (a02 projection / 94-member package pins) are preserved individually; retirement requires separate explicit authorization.
- Staged (individually enumerated): the 6 static mirror files, `tests/test_management_v10_endpoint_editor.py` (new), `tests/test_public_status_style.py`, the option-b harness, this receipt, CURRENT-STATUS.md, and 4 evidence files under `docs/web-control-centre/evidence/v10-endpoint-integration-20261215/`. NOT staged: `v10-endpoint-editor-stageb-20261215.md` (producer report), `nexus_debug.log` / `nexus_info.log`, and all other untracked lanes (native-replace, v10-control-collection, state-backup additions, probe-debug.js, transaction script/test).
- Note for the coordinator: the correction addendum above references a local user-path downloads filename; preserved unmodified under append-only discipline; flagged for a privacy ruling before any commit.
- Gates: `git diff --check` and `git diff --cached --check` must be native 0 with empty output; the LF-to-CRLF checkout advisory is the only permitted transform (native exit 0), any other diagnostic is a HARD STOP. Raw staged diff + SHA + machine report captured in session-local temp. Outcome: **STAGED_AWAITING_COORDINATOR**; commit requires separate explicit authorization after coordinator review of the actual staged diff and pins.
