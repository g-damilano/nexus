# V10 public-status styling packet — receipt (2026-12-14)

## Scope and authority

Bounded slice: append a PREFIX-scoped public-status stylesheet segment (`.ps10`
body class, matching the renderer contract in
`v10-public-status-html-20261214.md`) to the existing `style.css` in both
copies, add a new static-check test file, and record this receipt. Static text
checks only — **no browser, no DOM engine, no network, no rendered visual
acceptance** (H9 held; H12 refreeze/visual acceptance not attempted).

Allowed edits honored exactly:

| Path | Change |
|---|---|
| `src/nexus/management/static/style.css` | append only (prefix byte-preserved) |
| `nexus/management/static/style.css` | byte-identical mirror append |
| `tests/test_public_status_style.py` | new (static checks) |
| `docs/web-control-centre/v10-public-status-style-20261214.md` | new (this receipt) |
| `docs/web-control-centre/evidence/v10-public-status-style-20261214/` | new evidence dir |

No index/app/tokens/components/server/projection/ASSETS/pyproject/old-tests/pins/STATUS
edits. `src/nexus/management/server.py` was read-only and untouched: SHA-256
`974a32da530de6e7b3aa2a67c67734bd358091a250d99dd730be9220deca798f` before and
after (matches the directive pin). The concurrent worker's files (app.js, nav
tests, harness) were not touched; the other public-status population was not
run. No stage, commit, push, build, log revert or stash was performed.

## What was appended

One CRLF-terminated segment appended after the frozen 6287-byte prefix of
`style.css` (identical in both copies):

- Every selector is `.ps10`-prefixed; the management `.nx` shell is never
  targeted, and no id selectors appear in the segment.
- All colours resolve through existing canonical `/tokens.css` `--nx-*`
  tokens. **No** `:root`, no custom-property definitions, no new palette
  variables, no raw hex anywhere in the file.
- Preview grammar translated, not copied: brand bar + 1080px centred wrap on
  light canvas, navy headings, quiet-border white panels, tone-rail hero with
  tinted icon (unknown tone is the base hero; every projected tone `ok/warn/
  bad/maintenance/unknown` is expressed for `.ps-hero`, `.ps-state`,
  `.ps-count` via explicit per-tone rules — no custom-property theming),
  native `<details>` component rows, incident sections, footer.
- The served summary has exactly three children (name, state, chevron), so
  the desktop grid uses three tracks
  `minmax(175px,1fr) minmax(160px,1fr) 20px` — the preview's four-track
  waveform track (`minmax(160px,.9fr)`) is deliberately absent.
- Preview-only classes are excluded because the renderer never emits them:
  `ps-demo`, `ps-wave`, `ps-trace`, `ps-trace-caption`, `ps-checks`, `ps-key`,
  `ps10Scenario`, `ps10-active`, `ps10-status-link`, `ps10-access-panel`,
  `ps10-open-link`. No fixtures, no invented history, no CDN, no fonts, no
  external `url()`.
- Canonical mark: the served `nexus-mark.svg` carries its own navy field,
  white strokes and teal node; the renderer's 38×38 attributes size it — no
  re-draw, recolour or container override.
- Layout/accessibility: 760px and 400px breakpoints (flows wrap 320px and
  above), `min-width:0` + `overflow-wrap:anywhere` for long strings, 44px
  interactive targets via `--nx-control`, `:focus-visible` outline, skip link
  (`top:-100px` → `:focus` reveal), chevron `[open]` rotation,
  `prefers-reduced-motion` transition suppression, `[hidden]` kept.
- Semantic colour never stands alone: the renderer always prints the textual
  state next to the colour dot; tone rules carry text-bearing selectors.

## Pins and hashes

See `evidence/v10-public-status-style-20261214/pins.txt` (verified values):

- Pre-edit `style.css` (both copies, byte-identical): 6287 bytes, SHA-256
  `6df676ba8966764ec82588e2f0976122f58da6c710866f524504269f23c89d53`, git blob
  `e834fac2567f745dae038edca87a67fb995bfcf1` (verified via `git hash-object
  --stdin`). Note: the working tree was already dirty before this packet — the
  prefix includes the earlier uncommitted `.nx-v10-shell` segment from
  slice-1 and is not identical to HEAD (`ad5c0265e082319e2eecc0877b34c7ab061d69ae`).
  An earlier checkpoint note recording git blob `d2f72214…` was unverified and
  has been corrected in `pins.txt`.
- Post-append `style.css` (both copies, byte-identical): 17482 bytes, SHA-256
  `9bc573c7ae34c672ef49eed62163f8d4bcd1143c980fd9cc73b69dbb71b0bf92`; appended
  segment 11195 bytes; git blob
  `f535b6e11a28e1710ccc50806081a87c659d9b61`.
- `tests/test_public_status_style.py` (new, final): 9132 bytes, SHA-256
  `b457b74b9373008cf726c8cc8a9e1a32d160e951db0477467fa0d132588f5fe1`; git blob
  `2dce885c4ff378b8a5ca6e4c2591dc0a1aa592ba`.
- Exact packet diff (pre-edit pin → post-append):
  `evidence/v10-public-status-style-20261214/ps10-style-append.diff`, 141 diff
  lines, SHA-256
  `6429d6e6854c19c7cb63cafd8ec97368c7e18aee34d1ae2e4d55ada72bfb4274`.
- Visual target (read-only): `D:\Users\giaco\Downloads\nexus-status-preview.html`,
  SHA-256 recorded in `pins.txt`; used only as the composition reference, never
  copied wholesale.

## Commands and counts (UTF-8 env captured before pipeline; native exit
captured before redirection)

Interpreter: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`
(3.12.10); no `.venv` in repo.

**Baseline (before edit):**

```
cmd /c "cd /d H:\nexus-wcc-v01 && set PYTHONUTF8=1&& set PYTHONIOENCODING=utf-8&& ^
  C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P ^
  scripts\safe_pytest.py tests\test_public_status_html.py ^
  > docs\web-control-centre\evidence\v10-public-status-style-20261214\baseline-before.txt 2>&1"
```

Result: **64 passed**, native `PYTEST_EXIT=0`
(`baseline-before-exitcode.txt`), guard blocked events `[]`.

**After edit — run 1 (baseline population + new file, one run):**

Same command with `tests/test_public_status_style.py` added; output
`after.txt`, native exit `after-exitcode.txt`.

Result: **73 passed, 1 failed, exit 1**. The single failure was a bug in the
new test file itself: its CSS scanner did not reset the selector buffer after
`}`, so declaration text leaked into the next selector and the scoping
assertion saw a body fragment. The renderer/append were not at fault. Failure
preserved as evidence per convention.

**After edit — run 2 (same populations, test scanner fixed `buf = []`):**

Result: **74 passed**, native `PYTEST_EXIT=0`
(`after-run2-exitcode.txt`), guard blocked events `[]`. Output
`after-run2.txt`. 64 (unchanged baseline) + 10 new static checks = 74.

## Pre-existing pin divergence (recorded, not caused by this packet)

The UI-I/A02 whole-file hash oracles for `style.css` (`merged_sha256
fb53b282…`, `projected_sha256 faab5628…`) already did not match the working
tree before any append (tree normalized SHA `dbf12f48…`, HEAD normalized
`29839e3f…`) due to prior uncommitted slices. Their proof records are outside
this packet's edit authority. Content pins that remain green and were honored:
no raw hex in `style.css`, no `--nx-*` redefinitions, the last
`@media (max-width:720px)` block remains the rail-collapse block, and the
rail-block-to-EOF token-only assertions still hold (the appended segment is
token-only and contains no forbidden vocabulary).

## Limits and holds

- H9 held: static checks only — no DOM engine, browser, network, listeners,
  Docker, SSH or live behaviour; no visual acceptance claim.
- H12 held: no refreeze, no visual acceptance of rendered screens.
- Dependent durable provider asset (503) remains held; not bypassed.
- Single-agent review only; no independent-agent review performed.
- The `.ps10` segment is styling for the renderer contract only; the browser
  rendering, focus traversal and responsive behaviour remain unproven until a
  separately authorized browser packet.

## Status

**DONE** for the bounded slice: append (src + byte-identical mirror), 10 new
static tests, receipt and evidence; baseline preserved at 64 passing; combined
population 74 passing, exit 0; prefix bytes untouched; server.py read-only pin
verified unchanged; nothing committed, staged or pushed.

---

# Follow-up (same session, coordinator-authorized, 2026-12-14)

## Scope

Two concrete source fixes within style ownership, found after reading the
actual CSS + tokens/components. Same allowed edit scope (style src + mirror,
public style tests, receipt, evidence). No app/index/server edits (app worker
active); no old-test edits; no browser/DOM engine; nothing staged or
committed. Only the exact changes below were made — everything else preserved.

## Fix 1 — `.ps10` body reset

The renderer's real body class is `ps10` (server.py line 324, read-only), and
the `components.css` `margin:0;min-width:0` reset is scoped to `.nx` only.
The `.ps10` base rule therefore lacked a body reset: browser-default 8px outer
margin against the intended full-width brand bar/canvas. Added `margin:0;
min-width:0` to the single `.ps10 {…}` base rule. New static regression
`test_ps10_base_resets_body_margin` proves the actual body class contract, the
`.nx`-only components reset, and the base-rule reset (static proof only — not
render acceptance).

## Fix 2 — nav rail active-background contrast repair

`.nx .nx-v10-item[aria-current="page"]` had `background:var(--nx-teal)`
(#398B83) under white body text (`--nx-surface`). The design README forbids
the lighter accent with ordinary white text. Authorized change: that one
background only → `var(--nx-action)` (#276B65, canonical dark action). No hex,
no token redefinition, no other CSS touched (the `.nx-v10-item:hover
{opacity:.85}` rule was left alone; the active item's own hover is
`opacity:1`, so no blend reduction applies to the repaired background).

WCAG 2.x relative-luminance contrast vs white (pure math, no browser —
`evidence/v10-public-status-style-20261214/contrast-math.txt`):

| Background | Value | Contrast vs #FFFFFF | Verdict |
|---|---|---|---|
| old `--nx-teal` | #398B83 | **4.0425** | below 4.5 (why the repair was needed) |
| new `--nx-action` | #276B65 | **6.2181** | meets AA ≥ 4.5 |
| hover note (observation only) | #DCE2E6 blend over navy #193B56 | 8.9182 | non-active hover at .85; unchanged, no speculation |

New tests: `test_rail_active_background_contrast_repair` (parses token hexes
from tokens.css, recomputes the contrast, asserts the action background is
present, the teal white-active background is absent everywhere — negative
oracle — and no token redefinition was introduced) and
`test_prefix_history_single_authorized_rule_change` (reverses the authorized
rule to reproduce the historical 6287-byte pin `6df676ba…` exactly, then
verifies the corrected 6289-byte prefix pin — the prefix changed ONLY by that
one rule).

## Comment correction

The segment comment claiming "the page never overflows horizontally at 320px
and above" now states intent only: "wraps without horizontal overflow down to
320px; not render-verified (H9 held)".
`test_overflow_comment_is_intent_not_render_claim` pins the corrected wording
within the segment. (The prefix's slice-1 comment at line 72 was left
untouched — prefix changes are limited to the authorized rule.)

## Pins and hashes (follow-up)

See the appended section of
`evidence/v10-public-status-style-20261214/pins.txt`:

- Pre-follow-up state (receipt-1 post-append): 17482 bytes, SHA
  `9bc573c7ae34c672ef49eed62163f8d4bcd1143c980fd9cc73b69dbb71b0bf92`
  (reconstructed and verified to match before diffing).
- Post-follow-up `style.css` (both copies, byte-identical): **17548 bytes,
  SHA `d3d865b04bd9a2bb88f1f0dc28192298af3cd87b4a95d554f7f75fe82969f261`**.
- Prefix history: 6287 bytes `6df676ba…` → **6289 bytes
  `54056d820c79c566de4e5e981d520a6fd7e3b2bcb2a8551b2d917773b8aebe6c`**; the
  delta is exactly the authorized `var(--nx-teal)` → `var(--nx-action)` rule
  (+2 bytes).
- Exact follow-up diff: `evidence/v10-public-status-style-20261214/contrast-repair.diff`,
  32 lines, SHA-256
  `22f1afa0bed9b25afc6fac35064a9760655f23370688be0cbdf7bcc386e96c2e`.
- Updated `tests/test_public_status_style.py`: 14473 bytes, SHA-256
  `aaf5c32248bbdc3c8892842350bedaf559f67330dffb63bf8e0b10db764e57a9`
  (14 checks: 10 original + 4 new).

## Follow-up test run

Command (guard canonical 3.12, UTF-8 env set before pipeline; ONLY the two
authorized populations — no app unstable harness, no HTML-64 rerun):

```
cmd /c "cd /d H:\nexus-wcc-v01 && set PYTHONUTF8=1&& set PYTHONIOENCODING=utf-8&& ^
  C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe -B -P ^
  scripts\safe_pytest.py tests\test_public_status_style.py ^
  tests\test_management_v10_navigation.py ^
  > docs\web-control-centre\evidence\v10-public-status-style-20261214\contrast-repair-run.txt 2>&1"
```

Result: **29 passed** (14 style + 15 navigation), native `PYTEST_EXIT=0`
(`contrast-repair-exit.txt`), guard blocked events `[]`
(`contrast-repair-run.txt`).

## Limits (unchanged)

- H9 held: static checks only — no browser, no DOM engine, no render proof;
  the contrast repair is pure math, not product acceptance.
- H12 held: no visual acceptance, no frozen-oracle change.
- Dependent durable provider asset 503 remains held; not bypassed.
- Single-agent review; product visual acceptance never inferred.

## Follow-up status

**DONE** — both authorized fixes applied to src + byte-identical mirror, prefix
history preserved except the single authorized rule, comment corrected to
intent, 4 new static checks (14 total in the style file), 29-passing run of
the two authorized populations, evidence and pins recorded; nothing staged,
committed or pushed.

---

# Skip-link 44px repair (after independent review, 2026-12-14)

## Independent review record (historical artifact preserved, not overwritten)

`C:\Users\giaco\AppData\Local\Temp\opencode\v10-public-style-independent-20261214\INDEPENDENT-REVIEW-20261214.md`
(SHA-256
`f82e4003a3e4377003eba20f420a0809e1f16ead1a4bfc96e62c08ed3ef02703`, preserved
untouched): independent source qualification, verdict
**DONE_REVIEW (source-level)** — all directive source checks pass with
independent recomputation; the full byte chain reconstructs exactly; contrast
math independently confirmed (4.0425 → 6.2181); **no other blocker found**.

Its single actionable minor observation (observation 1) is the repair below.
Its native-exit capture defect is recorded as-is: the independent run reported
**78 passed** (64 HTML + 14 style) with guard `[]`, but `run-exitcode.txt` is
0 bytes — the `echo %ERRORLEVEL%>file` cmd chain parsed as a stdin redirect, so
the exit was **derived, NOT captured** at shell level. That gap is NOT claimed
captured here and the empty artifact is preserved untouched. H9 still held:
actual browser behaviour remains unverified.

## The repair (one accessibility requirement, one rule)

The mandatory design-system 44px interactive-target token includes the visible
focused skip link; the existing `.ps10 .ps-skip` rule (~40px height) violated
the protected `--nx-control` token with no "arguable" waiver. Changed EXACTLY
the existing skip rule (both copies): added
`display:inline-flex;align-items:center;min-height:var(--nx-control);`
(+68 bytes). Canonical token only — no hex, no token redefinition, no other
CSS edited. The focus offscreen/show behaviour is preserved unchanged
(`top:-100px` → `:focus` `top:var(--nx-space-4)`). **The prefix is unchanged
by this delta**: 6289 bytes, SHA `54056d82…` verified before and after.

## One additive oracle

`test_skip_link_meets_44px_control_target` (style file now 15 checks):
asserts the single `.ps10 .ps-skip {…}` rule carries `min-height:var(--nx-control)`
and a proper inline-flex display box, no raw hex in the rule, the preserved
focus offscreen/show pair, and the accessible href against the existing
rendered DOM (renderer's `<a href="#ps10Main" class="ps-skip">` landing on
`id="ps10Main" tabindex="-1"`, read-only).

## Run (ONLY the style file; native exit captured BEFORE pipeline)

Executed via `subprocess.run` (returncode int) — no echo, no shell redirect
ambiguity. Native exit serialized immediately into
`evidence/v10-public-status-style-20261214/skip-link-repair-run.json`
(SHA-256 `2c8df0e05820638ffc595563f0a95cb52b118547ac91c69c1c14aee821907a41`)
with raw UTF-8 stdout/stderr.

Command: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe
-B -P scripts/safe_pytest.py -rs tests/test_public_status_style.py`

Result: **15 passed**, **native exit 0**, guard blocked events `[]`. No
HTML-64 repeat, no extra audit framework, no other source touched, nothing
staged or committed.

## Pins (this delta)

See appended section of `evidence/v10-public-status-style-20261214/pins.txt`:

- Pre-repair (independent-review state): 17548 bytes, SHA `d3d865b0…` (verified
  by exact reconstruction before diffing).
- Post-repair `style.css` (both copies, byte-identical): **17616 bytes, SHA-256
  `7537bb38d230cc34fd22c22efe60bb891a6bc5814a7b3aba2f08e8d8c88f01dd`**.
- Exact diff: `evidence/v10-public-status-style-20261214/skip-link-repair.diff`,
  11 lines, SHA-256 `05936b31691ee1010e9a0bf32a2b5418563dbce28d73e0b75427e57034025915`.
- `tests/test_public_status_style.py`: 15830 bytes, SHA-256
  `3762471e7bc2144bcb5e762542e95e48c7fe8f303efb129c7523c4fb6d49b252`.

The final combined style population (independent nav review) can qualify
against the new pin `7537bb38…`.

## Limits (unchanged)

- H9 held: static checks only — no browser, no DOM engine, no render proof;
  the 44px target is a source-level requirement, rendered focus behaviour
  unverified.
- H12 held: no refreeze, no visual acceptance, no oracle change.
- Durable provider asset 503 remains held; not bypassed.
- Single-agent review here; all records, logs and stashes preserved.

## Skip-link repair status

**DONE** — one rule changed in src + byte-identical mirror, prefix unchanged,
one additive oracle (15 checks), 15-passing run with native exit 0 captured
before pipeline via subprocess JSON, diff/pins/receipt recorded, independent
review artifact preserved with its capture gap recorded as derived-not-captured;
nothing staged, committed or pushed.


---

## Integration staging checkpoint (2026-12-14, append-only)

Staging-only checkpoint for coordinator review at HEAD `a82ea00f2e264341ce301c0b79d630c439b669b0` (branch `feature/web-control-centre-v01`): the reviewed V10 shell + public-status foundation is folded into a 17-path explicit whitelist (this receipt, the public /status HTML receipt, the public-status style receipt, CURRENT-STATUS, the four test files, the workspace harness, and the static/server sources with byte-identical mirrors). No commit, no push, no merge, no tests rerun in this packet; no reset/checkout/clean/stash operations. `nexus_debug.log`, `nexus_info.log`, the native-replace / state-backup lane, stash@{0} and all other parked work remain untouched and unstaged.

This receipt's style slice (post-skip-link-repair state) is staged at the measured `style.css` / `test_public_status_style.py` pins below; the independent review's empty exit-capture gap stays disclosed (see the evidence disclosure derivative) and the final style pin is covered by the canonical 272-test guarded campaign (native exit 0, guard []).

### Pins measured for staging (full SHA-256; src == mirror byte-identical; path-aware git blob)

| File | SHA-256 | git blob |
|---|---|---|
| `static/index.html (+ nexus mirror)` | `6ad2ed71cefa3adb554d104b1b9d756fb8e9259304ed571336f03adf8fb27695` | `5cd987022e163562f79ce12f2cd34c0cc87850d0` |
| `static/app.js (+ nexus mirror)` | `56112a8c2e2b7d0eb1afd23adb3751d4d62c1bcf59cea7034cca2e12750a343e` | `5c9f3ee5ac28f3eae1c6469019370bdad4db58f0` |
| `static/style.css (+ nexus mirror)` | `7537bb38d230cc34fd22c22efe60bb891a6bc5814a7b3aba2f08e8d8c88f01dd` | `cd947a300954f727780dcf693899249b673806e7` |
| `management/server.py (+ nexus mirror)` | `974a32da530de6e7b3aa2a67c67734bd358091a250d99dd730be9220deca798f` | `a88da2914ff1bf0371e17fc658808e9c355ddfd5` |
| `tests/test_management_v10_navigation.py` | `f742e05b8651efaa54855dee92e6dae08b178432a9402512a470a73edd5fc2c7` | `093917c821b73e2f45c307deb2753bd7059c1980` |
| `tests/test_management_option_b_scope.py` | `7d30ee89de6cdcfcb5185c63b91c5f823f7bccca4e8cdf60f186964b1d95b41e` | `5725bff70a3cfc890933e0f80e43985e2e441bdb` |
| `tests/test_public_status_html.py` | `3e1ff284a9b6aea55d7a5f7c56f5033c602c6eacc711f9dfcca8ec74239098cf` | `353327c0d392adc1ac72873b4a496d42a4145519` |
| `tests/test_public_status_style.py` | `3762471e7bc2144bcb5e762542e95e48c7fe8f303efb129c7523c4fb6d49b252` | `a26790fbb5f262968aa5c7faf78e826d2d5d31fc` |
| `docs/web-control-centre/option-b-workspace-harness-20261214.js` | `c3370f70247e68d9d7717f775d3e86ab681b8cd338be5bd71728bf9b74f67499` | `adfc99bdc28d3da789e55fbecb809bf91210d973` |

Coordinator-chat shorts verified against measured values: app `56112a8c…`, index `6ad2ed71…`, server `974a32da…` all match. The chat style string was 57 characters (not a valid 64-hex pin); the measured full pin `7537bb38d230cc34fd22c22efe60bb891a6bc5814a7b3aba2f08e8d8c88f01dd` (17616 B) is authoritative and equals the style receipt's recorded post-skip-link-repair pin.

### Evidence derivatives

`docs/web-control-centre/evidence/v10-interface-integration-20261214/` holds the final public derivative mapping (7 files: 6 sanitized derivatives of the independent-review machine captures + `provenance.json`, SHA-256 `e72bf47795645cb6dce183f66c57134cf765fb789f55b472851b50094d4c0b84`): campaign-nav-run.json (272 passed, native exit 0, guard []), campaign-nav-collect.json (per-file counts, exit 0), campaign-public-status-exit.txt (exit=0), campaign-public-status-run.txt (171 passed, guard []), source-pins-review-time.txt (review-time blobs), campaign-style-exit-gap-disclosure.txt (the 78-passed style run's exit was derived, not captured — empty original preserved locally, not copied). User paths are replaced with aliases (`<PYTHON312>`, `<REPO>`, `<TEMP>`); the raw captures remain local and are NOT part of the checkpoint.

Holds unchanged: H9 (no browser/DOM/render acceptance), H12 (no refreeze), durable-provider-asset 503 gap, Linux/native/live/GUI holds. Recorded full-suite state remains 11 failed / 4979 passed / 8 skipped / 4 deselected at `b5d39897` (LF4 repair) — NOT full green. Prior RED results preserved, none erased or retro-approved: the 3 review-1 visibility failures, the 2 review-2 library-focus failures, the style-scanner run-1 failure (1 failed, 73 passed), and the prototype-oracle mistakes. Outcome of this packet: STAGED_AWAITING_COORDINATOR.
