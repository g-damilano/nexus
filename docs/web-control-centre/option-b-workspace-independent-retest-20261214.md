# Option B workspace slice — independent re-test of the F1/F2/F3 repair (2026-12-14)

**Verdict: PASS_SCOPED** — the bounded repair of findings F1, F2 and F3 is
independently confirmed at source level, with exact counts below. This is a
source-only scoped pass on the repair; it is **not** whole-Option-B acceptance,
not method certification, and not human acceptance by inference. H9 (in-browser
qualification) and H12 (sealed-pin HOLD) remain open exactly as before.

## 1. Binding

- HEAD `48d6feb68dc4ceebe0893faa6c4be277f9e341d4`, branch `feature/web-control-centre-v01`.
- All producer changes uncommitted and unstaged against that HEAD; `git diff --cached --stat` empty.
- Write scope honoured: this re-test wrote only NEW files — this document plus
  `docs/web-control-centre/evidence/option-b-workspace-independent-retest-20261214/`.
  No source/test/old-record/current-status edits, no commits, no staging, no
  acceptance-register or CURRENT-STATUS edit. Native-replace untracked work
  (`scripts/management_native_replace_transaction.py`, its test, `native-replace-*`
  docs/evidence) untouched.
- Single-agent independent re-test; no independent multi-agent review claimed.
- Prior verdict under re-test: `option-b-workspace-independent-20261214.md` (REJECT,
  findings F1/F2/F3). Repair receipt under re-test: `option-b-workspace-repair-receipt-20261214.md`.

## 2. Test population and exact counts

All runs executed once each, offline, on the current working tree. Node harnesses
captured via `cmd /c` redirection (UTF-8); Python via the exact interpreter
invocation `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P
scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin`.

| Run | Result | Exit | Capture |
|---|---|---|---|
| Own independent regression harness (`regressions-20261214.js`, 61 assertions, R1–R15) | **61/61 passed**, failures 0 | 0 | `regressions-result.txt` |
| Producer 63-assertion harness (unmodified) | **63/63 passed** | 0 | `producer-harness-result.txt` |
| Repair harness, current mode | **30/30 gate assertions passed**, failures 0 | 0 | `repair-harness-green-result.txt` |
| Repair harness, `--prefix` (pre-repair reconstruction) | **18/30 passed, 12 failures** (RED — all 12 are the pre-repair defects F1-a/c/h/i/j, F2-b/d, F3-a/b/c/d/e) | 0 | `repair-harness-prefix-red-result.txt` |
| Original 35-case counterexample harness (unmodified) | **29/35 expectations met; 6 FINDING lines FAIL as designed** | 0 | `counterexamples-original-result.txt` |
| Structural tests `tests/test_management_option_b_workspace.py` | **21 passed** (18 structural + 3 repair pins), guard blocked events `[]` | 0 | `structural-tests-result.txt` |
| Focused 10-node H12 cohort (no suite expansion) | **10 failed** — exactly the same 10 nodes as the prior current run | 1 (expected RED) | `h12-cohort-result.txt` |

The counterexample harness's 6 FINDING failures are the **expected post-fix
signature**: those assertions assert defect PRESENCE, so their failure is
evidence of defect ABSENCE. The harness reports them explicitly and exits 0.
The 29 non-finding expectations (invariants that must hold before AND after the
fix) all still pass.

The 10-node H12 cohort = the 7 baseline AMBIGUOUS-H12 sealed-pin nodes plus the
3 style.css sealed-pin drift nodes (`a02[style.css]`, `batch_composition[parent-style.css]`,
`batch_composition[batch-style.css]`). Same nodes, no new drift, no functional
closure; **H12 stays HOLD**. The baseline 7F/279P and current 10F/294P full-suite
populations are carried from the build slice; the full suite was NOT re-run here
(no expansion, per the re-test authority).

## 3. Finding-by-finding verification

### F1 — scoped-section guard / removal warning (R1–R5, all pass)

- R1: stale selection in **editor** mode — scoped section stays HIDDEN (guard
  first, `renderScopedService`, app.js 439-448); no removal-warning body content
  while hidden (body cleared, 445-446); stale selection retained, nothing
  re-selected automatically; mode unchanged by stale refresh.
- R2: same in **library** mode (hidden, selection retained).
- R3: **status** mode hides `#control` AND the scoped section (no stale state underneath).
- R4: removal warning **returns only on overview re-entry**, with an explicit
  no-auto-reselection statement; selection survives the whole
  editor/library/status round trip with no clearing and no rail entry marked
  current while unmatched.
- R5: the guard is mode-based, not staleness-based — a valid selection in editor
  mode keeps the section hidden with the selection intact; on overview return the
  scoped card renders with no false removal note.

### F2 — focus restoration on rail re-render (R6–R11, R15, all pass)

- R6: with the original defect's trigger still active (old chip detached), focus
  is RESTORED to the rebuilt chip by `presentationKey` (`saved|svc-beta`), not
  dropped to `<body>`; restoration is by stable key, not position or label luck.
- R7: `aria-current` persistence — selected chip stays current across rebuild;
  Overview loses current while a service is selected.
- R8: **no focus stealing** — focus outside the rail (token field) is untouched
  by rail re-render.
- R9: **no stealing from an open modal**.
- R10 (busy contract, see §5): focus is never left on a disabled chip; chips
  rebuilt during busy are disabled (`button()`, app.js 91); busy blocks Providers,
  VPN, status rail entry and new selection binding (app.js 355).
- R11: removed rail identity falls back to **Overview focus** (`restored ||
  overview`, app.js 422-427), never `<body>`; stale selection retained for the
  explicit overview note (F1 path intact through the fallback).
- R15 (sign-out): rail hidden, selection cleared (`workspaceSelection = null`,
  app.js 175), scoped section hidden, focus moved off the rail onto the login
  token field — no stale session-derived rail state or focus.

### F3 — duplicate saved/runtime ids (R12–R14, all pass)

- R12: two identically-labelled `svc-dup` chips render **disabled**; neither is
  marked current; with no selection only Overview is current; clicking either
  never binds a selection (no wrong-object first-match); no scoped card renders
  for an ambiguous identity. Reason discoverable: `title` tooltip and
  `aria-label` both carry the explicit duplicate-id reason.
- R13: runtime duplicate ids produce **null keys** (fail closed, no `runtime|`
  binding); saved/runtime same-id strings are distinct namespaced identities
  (and unreachable via `servicePresentations` anyway — rows with the same
  `service_id` dedupe at app.js 1158-1160); legacy duplicate **anonymous ports**
  stay disabled with a **visible** "identity ambiguous" label and are not
  selectable (legacy rule preserved).
- R14: unique saved id still selects normally and renders the scoped card.

The RED side is corroborated by the repair harness `--prefix` reconstruction:
12 failures against the pre-repair source, exactly the F1/F2/F3 defect set —
the gates detect the defects when present and pass when absent.

## 4. The line-428 oracle question (reviewed, not a blocker)

The original counterexample harness line 428 asserted `dupChips.length === 2`
with labels exactly `svc-dup`. Read in context (lines 410-425), that assertion
was a **characterization of the defect** (duplicate keys produced duplicate
current chips bound to the first presentation), not a UI requirement about
labels. The producer's reason placement (`title` + `aria-label`) does not make
the UI unlabelled: the chip shows its id, is disabled, and the reason is
discoverable via hover tooltip and screen reader. Legacy ambiguous chips carry
a **visible** label reason (R13/F3-f confirm). The original oracle was not
driven into an inferior unlabelled UI, and no new boundaries were introduced.

**Residual (recorded, not a blocker):** for saved/runtime duplicate ids the
reason lives only in `title`/`aria-label` (hover/AT), not in permanent visible
text. Per "avoid new boundaries" this is recorded as a residual, not a demanded
change; any future visible-reason work is a new slice decision.

## 5. Busy-window focus observation (R10, recorded — not an F2 regression)

During `busy`, `button()` sets `node.disabled = true` (app.js 91), so every rail
chip rebuilt during busy is disabled; the focus-restore block (app.js 422-427)
targets only enabled controls, and disabled elements are not focusable in real
browsers. Focus may rest on `<body>` transiently during the busy window — that
is busy gating by design, not an F2 defect. `refresh()` never sets busy (all 35
`setBusy` call sites checked); the service-control flow (app.js 1446) calls
`refresh()` at 1469, but disabled chips cannot hold focus regardless. F2's
scenario is the non-busy rebuild, verified by R6. R10 asserts the correct busy
contract: focus never left on a disabled chip; rail actions blocked during busy.

Transparency note: two harness-side assertion bugs were found and fixed during
development of the regression harness (R5 sanity target corrected to read
`#control-service-context` textContent; R10 reworded to assert the busy
contract). Both were reviewer-harness errors, not source defects; neither fix
masks a source behaviour — the original F2 scenario remains verified by R6.

## 6. Integrity verification

- **Mirror equality**: all 7 static asset pairs byte-equal (src vs nexus), hashes
  in `hashes.txt`: app.js `99CAF39ABA20E7A95C7F8983093B144AE1133FC4DA27A63BE9D2AA663BED52EF`,
  index.html `D5B086CCB599D5863CD10019826D9F0483AE0A7FB6160737BE9C7A756944D5D0`,
  style.css `8E65383587117CBE902B6283A10CDA3DE2B423B08EEF4D17E8FA56697140F345` —
  matching the repair receipt's table exactly.
- **Unchanged assets**: `tokens.css`, `components.css`, `nexus-mark.svg`,
  `icons.svg` are untouched (git status shows exactly the 3 asset pairs modified);
  `index.html`/`style.css` hashes identical to the build-slice values, so the
  repair touched only `app.js` as claimed.
- **Sealed slices** (`pin-slice-result.txt`, CRLF-normalized, read-only tool):
  `servicePresentations` (4436 bytes), `controlBlocker` (1159), `requestControl`
  (2428), `renderEndpoints` (4293) all byte-equal vs HEAD.
- **Diff shape**: `git diff --stat` = 6 files, 670 insertions / 226 deletions
  across the two static trees — matches the repair receipt. Index empty
  (`git diff --cached --stat` empty).
- **Erratum E1**: read back — build receipt line 60 typo preserved verbatim
  (65-hex-char `…48FE251153`); sealed `hashes.txt` lines 11-12 carry the
  authoritative 64-hex value; erratum appended in build receipt section 8;
  sealed lines not rewritten. Repair receipt section 5 carries it forward
  consistently.
- **Producer evidence captures** (5 files under
  `evidence/option-b-workspace-repair-20261214/`) match this re-test's reruns
  exactly: 29/35+6, 63/63, 30/30, 18/30, 21 passed + guard `[]`.

## 7. Limitations (stated exactly — H9 STOP honoured)

- **No browser, render, network, Docker, SSH or live service run.** H9 is
  absolute: F2's keyboard/focus behaviour is validated offline against the
  stub-DOM harness, and **stub-DOM focus semantics are not browser
  qualification**. The repair receipt states the same limitation; confirmed.
- H12 sealed-pin HOLD stands; the 3 style.css drift nodes are recorded, not
  resolved; no refreeze, no oracle weakening, no skip waiver.
- Full-suite populations (baseline 7F/279P, current 10F/294P) carried from the
  build slice; not re-executed here (no expansion).
- No method certification or human acceptance by inference. `PASS_SCOPED`
  covers only the bounded F1/F2/F3 repair at source level.

## 8. Evidence index (all new, untracked)

`docs/web-control-centre/evidence/option-b-workspace-independent-retest-20261214/`

- `regressions-20261214.js` — the independent regression harness (61 assertions, R1–R15).
- `regressions-result.txt` — 61/61 capture (UTF-8).
- `producer-harness-result.txt` — 63/63 capture.
- `repair-harness-green-result.txt` — 30/30 capture; `repair-harness-prefix-red-result.txt` — 18/30 + 12-failure RED capture.
- `counterexamples-original-result.txt` — 29/35 + 6 FINDING capture.
- `structural-tests-result.txt` — 21 passed + guard `[]`.
- `h12-cohort-result.txt` — 10 failed, same 10 nodes (expected RED).
- `pin-slice-result.txt` — sealed-slice byte-equality vs HEAD.
- `hashes.txt` — SHA-256 custody (asset pairs + key reviewed files).
- `git-hygiene.txt` — HEAD/branch, status, diff stat, empty-index check.
- `probe-debug.js` — **non-evidence diagnostic** used to debug the two
  harness-side assertion fixes (§5); retained for transparency, not evidence.

## 9. Disposition

- F1, F2, F3: **repaired and independently confirmed** (source scope, exact
  counts above). The REJECT of the prior review is discharged for these three
  findings only.
- Next authority: coordinator/human disposition of the slice (acceptance
  decision, further slices, or H9 browser qualification planning). No
  acceptance-register or CURRENT-STATUS edit was made by this re-test.
- Standing local-commit review role does **not** authorize committing here;
  nothing was committed or staged.
