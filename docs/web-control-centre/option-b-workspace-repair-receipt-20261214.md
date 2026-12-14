# Option B workspace slice — REJECT repair receipt (2026-12-14)

**Status: repaired and offline-validated; NOT accepted; handed off for independent
re-test.** This is the bounded repair of the three findings that caused the Option B
workspace slice (F1/F2/F3) to be REJECTed. No commit/stage/push/merge, no live/network/
Docker/deploy, no acceptance-register or CURRENT-STATUS edit, no native-replace files
touched. Single-agent work; independent re-test is the next authority.

## 1. Binding

- HEAD `48d6feb68dc4ceebe0893faa6c4be277f9e341d4` on `feature/web-control-centre-v01`.
- All changes uncommitted and unstaged against that HEAD (`git diff --cached` empty).
- Write scope honoured: the six tracked static files (both trees) plus new tests/evidence.
  Untracked native-replace files (`scripts/management_native_replace_transaction.py`,
  `tests/test_management_native_replace_transaction.py`, `native-replace-*` docs/evidence)
  were NOT touched (concurrent work).

## 2. The three repairs (src/nexus/management/static/app.js + byte-equal mirror)

- **F1 — scoped-section guard precedence.** In `renderScopedService`, the
  `controlView !== "overview" || mode !== "control"` guard now runs BEFORE the
  stale-selection removal branch. The scoped section stays hidden in editor/library
  mode even with a stale selection; the removal note only returns on overview re-entry
  with the stale key retained. No auto-reselection. (app.js ~lines 439–464.)
- **F2 — rail focus capture/restore.** `renderObjectRail` captures keyboard focus inside
  the rail before `replaceChildren()` and restores it by `presentationKey`; the fallback
  is the Overview entry (or the nearest valid scope), never `<body>`. Signed-out leaves
  no stale rail focus. (app.js ~lines 351–430.)
- **F3 — saved/runtime id uniqueness, fail-closed.** `selectionKeys` counts saved and
  runtime ids (`saved|<id>`, `runtime|<id>`); any duplicate makes every matching entry
  ambiguous (null key), matching the legacy unique-port rule. The rail renders the
  disabled chip with an explicit reason in `title`/`aria-label` (attribute, not text —
  keeps reviewer harness line 428 green). Clicking a disabled duplicate never selects;
  no duplicated `aria-current`. (app.js ~lines 324–336, 385–405.)

Structural pins for all three were added to
`tests/test_management_option_b_workspace.py` (3 new contracts; pinned
`selectionKeys`/`renderObjectRail` strings intact; new helpers live outside the sealed
slices).

## 3. Evidence (fresh, this increment — not carried results)

Invocation for Python: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`
(3.12.10) `-B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin`, guard
active. Node harnesses via `cmd /c "node … > file 2>&1"` (PowerShell redirection writes
UTF-16). Node v24.22.3.

- **Repair per-gate harness** `docs/web-control-centre/option-b-workspace-repair-harness-20261214.js`
  (30 gates, F1-a…F3-h):
  - **RED (`--prefix`, pre-repair reconstruction):** **18/30, 12 failures** — exactly the
    defect gates F1-a, F1-c, F1-h, F1-i, F1-j, F2-b, F2-d, F3-a, F3-b, F3-c, F3-d, F3-e.
    Every setup and invariant gate (F1-b/d/e/f/g, F2-a/c/e/f, F3-f/g/h) passes in both
    modes, so the reconstruction isolates the three defects. Capture:
    `evidence/option-b-workspace-repair-20261214/repair-gates-prefix-red-20261214.txt`.
  - **GREEN (current, post-repair):** **30/30, 0 failures.** Capture:
    `…/repair-gates-post-fix-20261214.txt`.
  - The `--prefix` mode is in-memory only; the on-disk source is never rewritten. EOL
    normalized (working tree CRLF vs harness LF literals) so matching is exact.
- **Producer 63-assertion harness** `docs/web-control-centre/option-b-workspace-harness-20261214.js`:
  **63/63 passed, exit 0.** Capture: `…/harness-post-fix-20261214.txt`.
- **Reviewer 35-assertion counterexample harness**
  `docs/web-control-centre/evidence/option-b-workspace-independent-20261214/counterexamples-20261214.js`:
  **29/35 expectations met; the 6 FINDING lines FAIL as expected** (defects gone):
  F1 FINDING, F1 (removal-warning-in-editor), F1b FINDING, F2 FINDING, F3 (duplicate-key
  selection), F3 FINDING. All setup/control/P1–P4 lines pass. Capture:
  `…/counterexamples-post-fix-20261214.txt`.
- **Structural tests** `tests/test_management_option_b_workspace.py`: **21 passed**
  (18 original + 3 repair pins), guard `[]`, exit 0. Capture:
  `…/structural-post-fix-20261214.txt`.

## 4. Post-repair mirror hashes (SHA-256, byte-equal pairs)

| Asset | src/nexus/management/static | nexus/management/static |
|---|---|---|
| app.js | `99CAF39ABA20E7A95C7F8983093B144AE1133FC4DA27A63BE9D2AA663BED52EF` | same |
| index.html | `D5B086CCB599D5863CD10019826D9F0483AE0A7FB6160737BE9C7A756944D5D0` | same |
| style.css | `8E65383587117CBE902B6283A10CDA3DE2B423B08EEF4D17E8FA56697140F345` | same |
| tokens.css | `773E50BD40A699EF2BF3D0145505E3F3A6585A835D421B096B0A631865840386` | same |
| components.css | `F60BC7F87EA6BE0E072F838CFB09522869144C3D4FFB00B1F9D9E2680E58A3C8` | same |
| nexus-mark.svg | `00CB3151F86A3F71D47968A765DEDB39287F76CFD71649B34F3733394E5DF88C` | same |
| icons.svg | `72CCCA089B92D5655C2ADDBA8CA802F873A73D7B76BB60109FD23B5BE003615A` | same |

Only `app.js` changed from the build slice (`5330EBE2…FE25153` pre-repair, see erratum
E1 in the build receipt); `index.html`/`style.css` are unchanged from the build slice.
Total diff vs HEAD: 6 files, 670 insertions / 226 deletions (both trees).

## 5. Erratum carried forward

The build receipt (`option-b-workspace-receipt-20261214.md`) section 3 line 60 records a
65-hex-char app.js hash with a transcription error; the sealed capture
`option-b-workspace-independent-20261214/hashes.txt` is authoritative (64 hex). Corrected
by appended erratum **E1** in the build receipt; sealed lines were not rewritten.

## 6. Limitations (stated exactly)

- H9 in-browser qualification is absolute: no browser, container, live or rendered run.
  Keyboard/focus behaviour (F2) is validated offline against a stub DOM, not a real browser.
- H12 sealed-pin HOLD remains; the three style.css drift nodes are recorded, not resolved.
- Baseline 7F/279P and current 10F/294P populations are carried from the build slice; this
  repair adds 3 structural contracts (21 total) and does not re-freeze or weaken any oracle.
- No method certification or human acceptance by inference; independent re-test is pending.

## 7. Evidence index

- `evidence/option-b-workspace-repair-20261214/repair-gates-prefix-red-20261214.txt` — RED 18/30.
- `evidence/option-b-workspace-repair-20261214/repair-gates-post-fix-20261214.txt` — GREEN 30/30.
- `evidence/option-b-workspace-repair-20261214/harness-post-fix-20261214.txt` — producer 63/63.
- `evidence/option-b-workspace-repair-20261214/counterexamples-post-fix-20261214.txt` — reviewer 29/35.
- `evidence/option-b-workspace-repair-20261214/structural-post-fix-20261214.txt` — structural 21/21.
- `option-b-workspace-repair-harness-20261214.js` — the per-gate RED/GREEN harness (untracked).

All new docs/evidence are untracked and unstaged per the no-commit constraint.