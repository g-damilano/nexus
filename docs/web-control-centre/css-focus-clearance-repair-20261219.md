# CSS focus-clearance repair — bounded slice receipt (2026-12-19)

## Scope and directive

Bounded slice only: a reusable canonical CSS repair so focused workspace
controls (including the 6px focus ring) are fully visible at the qualified
narrow viewports 800x600 and 320x800, reproducing/repairing the historical
"Imp­ort-button bottom 800.296875 at 800px viewport" clipping class retained
in [a02-independent-disclosure-hold-20261204.md](a02-independent-disclosure-hold-20261204.md)
(lines 71–79: producer cohort T6, "opens the scope disclosure, then stops
6P/1F at Import-button full visibility: bottom800.296875 at800px viewport").

No commit, push, stash, or branch change was performed by this slice. Branch
`feature/web-control-centre-v01`. Note on HEAD movement: at slice start HEAD
was `06f2b5ff`; during the slice, parallel work on the same branch landed two
commits externally (`407488eb` "ND-05: send routing-scope attestation header
from shipped app.js" and `27faf1a1` docs), which committed the previously
dirty app.js working-tree bytes. HEAD is now `27faf1a1`; this slice's changes
remain uncommitted on top of it. The AFTER measurement was re-run against the
ND-05 app.js bytes (worktree app.js is byte-equal to `407488eb`, verified
empty `git diff`; recorded worktree sha256 `537cfa8a…` equals the CRLF
checkout of blob `54252e3a…`) and the result is identical — see below. The
frozen trio
(app.js, index.html, components.css, tokens.css, nexus-mark.svg, icons.svg)
is untouched by this slice; the composition function pins
(`servicePresentations`/`controlBlocker`/`requestControl`) are unaffected by
the ND-05 change and pass. All other dirty/untracked files are pre-existing
and unmodified; stash@{0} untouched.

Files changed by this slice:

| File | Change |
| --- | --- |
| `src/nexus/management/static/style.css` | appended 19 lines (1263 bytes), EOF only |
| `nexus/management/static/style.css` | byte-identical mirror of the append |
| `tests/test_management_focus_clearance.py` | new, 9 text-only contract tests |
| `docs/web-control-centre/css-focus-clearance-repair-20261219.md` | this receipt |

`git diff --stat`: `2 files changed, 38 insertions(+)` (19 per copy).

## The rule

The ring footprint premise is unchanged: `components.css:7`
`.nx :focus-visible {outline:3px solid var(--nx-focus);outline-offset:3px}`
— a 6px ring on every side — and the scoped focus restatements in
`style.css` (lines 233/297/306/342/355) restate the same footprint. This
satisfies the design-system README requirement of "visible keyboard focus"
with a min interaction target of 44 px for actionable controls
([design-system/README.md](design-system/README.md) lines 22–23) and its
"no page-level horizontal scrolling from 320 px to 1920 px" overflow rule.

The historical partial fix `style.css:16`
`.nx :is(#editor,#library) :is(button,input,select,textarea,summary,[tabindex])
{scroll-margin-block:var(--nx-space-2)}` (8px, block axis only) is preserved
byte-exact. The appended segment (style.css EOF, after the
"V10 navigation header repair styles" block) adds:

```css
.nx .nx-v10-shell button,
.nx .nx-v10-shell input,
.nx .nx-v10-shell select,
.nx .nx-v10-shell textarea,
.nx .nx-v10-shell summary,
.nx .nx-v10-shell a[href],
.nx .nx-v10-shell [tabindex] {scroll-margin:var(--nx-space-2)}
.nx .nx-v10-shell .nx-endpoint-list {padding-inline:var(--nx-space-2);scroll-padding-inline:var(--nx-space-2)}
```

Design properties of the repair, all required by the slice directive:

- **Pure CSS, global, canonical.** One rule set scoped to the app shell root;
  no per-element-id patches, no JavaScript, no `!important`, no palette or
  token redefinition. Uses only the existing `--nx-space-2` token (8px,
  `tokens.css:39`), which is ≥ the 6px ring footprint.
- **All four sides.** `scroll-margin` shorthand (block + inline) replaces the
  historical block-only scoped rule's coverage, and applies to every
  focusable control inside the shell, not only editor/library descendants.
- **Physical inset where margin alone cannot guarantee clearance.**
  `scroll-margin` cannot create space beyond a scroll extreme (the margin box
  would extend outside the scroll range). The measured inline-edge clips at
  the `#endpoints` list persisted under scroll-margin alone, so the endpoint
  list also receives a physical `padding-inline` + `scroll-padding-inline`
  inset. This was an evidence-driven correction during the slice, not a
  guess: the margin-only intermediate build was measured and rejected.
- **Custody-compatible.** `style.css` is under a registered-segment custody
  model (`tests/test_public_status_style.py`): the final registered segment
  (root `.nx .nx-v10-shell`) runs to EOF, so any append is validated against
  that root. The segment therefore uses only `.nx .nx-v10-shell`-prefixed
  selectors with an explicit top-level comma list (the custody validator
  splits selector lists on commas and rejects functional-notation lists such
  as `:is(a,b,c)`), CRLF line endings, no ids, no custom-property
  definitions, no raw hex (comments included — the option-b rail oracle
  scans comments), no external-resource strings, balanced braces, and no
  collision with registered markers or FORBIDDEN_DEMO words.

## Before/after measurements

Method: throwaway measurement probe (outside the repo,
`%TEMP%\opencode\focus-clearance-probe.py`, not committed) driving an owned
headless Chrome over the packaged app via CDP. It logs in, walks keyboard
focus through every visible control in five states (overview →
editor-disclosure → library → settings-dialog → status), parks every
scrollport at top so focus must scroll-into-view, and computes each control's
box and ring clip versus the viewport and its ancestor scrollports with the
6px ring footprint. Modal-aware (page-behind-modal controls excluded),
headless `:focus` artifact handled (activeElement geometry remains valid).
The exact historical Import button (`#editor-import`) was not reproducible
as a clipped element at HEAD (custody gap — the historical receipt does not
name the element); its equivalent clipping class reproduced, as below.

### BEFORE (HEAD `06f2b5ff`, style.css sha256 `6639e775…`, report: `focus-clearance-before-8svckmw1`)

| Viewport | State | Controls | Box-clipped | Ring-clipped | Details |
| --- | --- | --- | --- | --- | --- |
| 800x600 | overview | 29 | 1 | 2 | `#service-search` rectBottom=**600.296875** — ring clipped **6.296875px at the viewport bottom**, the exact historical fractional signature; skip-link (headless artifact, below) |
| 800x600 | editor-disclosure | 36 | 0 | 4 | `#endpoints` checkbox inputs ring-clipped **6px at the scrollport LEFT edge**; dynamically-created region toggle buttons ("Collapse east"/"Expand west") ring-clipped **6px at the RIGHT edge** |
| 800x600 | library / settings-dialog / status | 20/5/22 | 0 | 0 | — |
| 320x800 | overview | 24 | 1 | 1 | skip-link artifact only |
| 320x800 | editor-disclosure | 31 | 0 | 4 | same inline-edge class: inputs left 6px, toggles right 6px (rectBottom 409.796875/421.796875/410.484375/422.484375) |
| 320x800 | library / settings-dialog / status | 15/5/17 | 0 | 0 | — |

### AFTER (repaired, style.css sha256 `4c2e119f…`, reports: `focus-clearance-after-x8s6cn5c` and re-verified `focus-clearance-after-j929vor0`)

| Viewport | State | Controls | Box-clipped | Ring-clipped |
| --- | --- | --- | --- | --- |
| 800x600 | overview | 29 | 1* | 1* |
| 800x600 | editor-disclosure | 36 | 0 | **0** |
| 800x600 | library | 20 | 0 | 0 |
| 800x600 | settings-dialog | 5 | 0 | 0 |
| 800x600 | status | 22 | 0 | 0 |
| 320x800 | overview | 24 | 1* | 1* |
| 320x800 | editor-disclosure | 31 | 0 | **0** |
| 320x800 | library | 15 | 0 | 0 |
| 320x800 | settings-dialog | 5 | 0 | 0 |
| 320x800 | status | 17 | 0 | 0 |

\* The single residual "clip" in both overview states is the skip link
("Skip to content", rectBottom=-52): a headless-Chrome artifact — the owned
browser reports `hasFocus:false`, so the skip link's `:focus` reveal rule
never fires and it stays at its off-screen parked position. This is not a
layout clip; it is identical before and after the repair and is excluded as a
probe artifact with this honest note. All reproduced real clips are gone:
`#service-search` bottom clip and both `#endpoints` inline-edge classes
measure **0 ring clips at both qualified viewports**, and the probe confirms
the 8px scroll-margin is applied to every walked control.

Consistency note: the BEFORE and AFTER probe reports record the identical
app.js worktree bytes (sha256 `537cfa8a…` in both), so the comparison is
internally consistent regardless of the external HEAD movement; the
re-verified AFTER run (`j929vor0`) re-measured against the ND-05 committed
app.js (same bytes, `git diff` vs `407488eb` empty) and reports 0 real ring
clips in every state at both viewports.

## Mirror proof

`git hash-object` on both copies after the final edit:

```
302fa06ea4fd7b1b36cab91ecc93c983c93db873  src/nexus/management/static/style.css
302fa06ea4fd7b1b36cab91ecc93c983c93db873  nexus/management/static/style.css
```

Byte-identical (38,286 bytes each, CRLF preserved). The intermediate
margin-only build (`1aba0d5b…`) was measured, found insufficient for the
inline-edge clips at scroll extremes, reverted, and replaced by the final
build above; both copies were updated together at every step.

## Frozen assets untouched

`git status --porcelain` shows only the two style.css mirrors modified plus
the new test and this receipt. app.js/index.html blobs, components.css,
tokens.css, nexus-mark.svg, icons.svg: no changes (the visual-contract blob
pins and the composition frozen-SHA pins pass — see below). The frozen trio
SHAs recorded in `tests/test_management_composition.py` are unmodified.

## Test commands and results

All via the mandated safe_pytest harness
(`$env:PYTHONPATH="H:\nexus-wcc-v01"; & …\Python312\python.exe -B -P scripts\safe_pytest.py -o addopts= -q …`):

1. **Required pair + custody:** `tests\test_management_composition.py tests\test_management_workspace.py tests\test_public_status_style.py` → **110 passed, 0 failed** (exit 0).
2. **New contract:** `tests\test_management_focus_clearance.py` → **9 passed**.
3. **Full regression population:** `tests\test_management_composition.py tests\test_management_workspace.py tests\test_public_status_style.py tests\test_management_batch_composition.py tests\test_management_visual_contract.py tests\test_management_a02_projection.py tests\test_management_option_b_workspace.py tests\test_management_option_b_scope.py tests\test_management_endpoint_workspace.py tests\test_inventory_review_ui_contract.py` → **250 passed, 10 failed**.

The 10 failures are **exactly the pre-existing HEAD failures**, verified by a
baseline run before any modification (same 10, same IDs):

- 7 × `test_management_batch_composition.py` (parent+batch projections for
  app.js/index.html/style.css + all_94) — the style.css projection failure is
  inherent to committed HEAD (the file was git-clean at baseline);
- 3 × `test_management_a02_projection.py` (app.js/index.html/style.css
  projection hash oracles) — same inherent condition.

**Zero new failures.** The batch/a02 projection oracles compare against
frozen baseline hashes that predate this slice; updating them is out of
scope (test oracles/tolerances are protected). The custody test
(`test_public_status_style.py`), option-b rail tests, visual-contract blob
pins, and all mirror pins pass with the append in place.

## Honest limitations

- **Producer sealed cohort not replayed.** The historical T6 6P/1F cohort run
  cannot be re-executed; the repair is verified against the reproduced
  equivalent clipping class, not the original cohort receipt.
- **genuine200 / installed-app holds unaffected.** This slice does not touch
  deployment, the installed app, or any live behavior. Installed-app replay
  and the genuine200 hold remain open and unchanged.
- **10 pre-existing failures remain** (listed above); this slice does not
  resolve and must not be read as resolving them.
- **Probe exclusion artifacts:** the skip-link headless `:focus` artifact
  (documented above) and tall focusable containers (e.g. `#main`, a
  1814px-tall container that cannot fit a 600px viewport — its ring clip is a
  geometric impossibility, not a layout defect; excluded with this note).
- **Dialog controls are outside the shell root.** The settings/library/status
  dialogs (`index.html:334-358`) are siblings of `.nx-v10-shell` (which
  closes at line 333), so the custody-scoped append cannot reach them.
  Measured clips in the settings-dialog state were **0 at both viewports**
  before and after, so no reproduced defect is left uncovered; but dialog
  focus-clearance coverage is a genuine gap pending adjudication (a new
  registered custody segment, which requires editing the custody test
  registry — explicitly out of scope for this slice).
- **Text-only new tests.** `tests/test_management_focus_clearance.py`
  validates the rule text, token value, custody compatibility, mirror
  equality, and preservation of the historical rule; it is not rendered
  visual acceptance. The geometric verification lives in the throwaway probe
  (not committed, per the outside-the-repo constraint).
- **Exact historical element not reproduced.** `#editor-import` was never
  observed clipped at HEAD; the repair addresses the reproduced clipping
  class (viewport-bottom fractional clip + scrollport inline-edge clips),
  which shares the mechanism (missing all-side clearance on focusable
  controls) prescribed by the hold receipt.