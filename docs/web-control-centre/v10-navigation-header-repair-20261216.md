# V10 navigation header repair — CSS-only slice (2026-12-16)

**Status: DONE (source-complete, coordinator review pending). No commit, no
rendered acceptance.** This slice repairs the management rail header only.
Slice 2 (narrow-geometry refinement + the two legacy test-owner boundary fixes
below) is complete and folded into this document.

## Scope

CSS-only repair of the management rail header on the real hooks that already
exist in `index.html` (read-only fixture): the brand row
(`.nx-brand.nx-v10-brand`), the Menu disclosure button
(`.nx-btn.nx-btn-quiet.nx-v10-menu`) and the Close button
(`.nx-btn.nx-btn-quiet.nx-v10-close`). No `index.html` change, no `app.js`
change, no new span, no new JS hook, no `server.py` change. The user's 204px
header crops are incident evidence of source intent — never rendered-geometry
or acceptance evidence (H9 held throughout).

## Defects and root causes (verified against source)

1. **"Nexu/s" brand break**: `components.css` line 3 sets
   `overflow-wrap:anywhere` app-wide; the brand text is an anonymous text
   node, so the policy breaks it mid-word.
2. **"Clo/se" Close-label break**: the narrow-viewport segment sets
   `white-space:normal` on the buttons (style.css line 32), so the narrow
   Close label wraps.
3. **Invisible Close on navy + desktop visibility defect (root cause)**:
   the single-class `.nx-v10-menu {display:none}` / `.nx-v10-close
   {display:none}` rules (specificity 0,1,0) were beaten by the component
   rule `.nx .nx-btn {display:inline-flex}` (0,2,0) in `components.css`,
   so BOTH buttons stayed visible on the desktop header. The quiet variant
   (`.nx .nx-btn-quiet`, no colour) plus `.nx .nx-btn:hover
   {background:var(--nx-canvas)}` made the Close button invisible/unreadable
   on the navy rail.

## The repair (fifth adjudicated append)

`src/nexus/management/static/style.css` + exact root mirror, appended only,
marker `/* V10 navigation header repair styles */` at a line start:

- Brand row keeps its words whole: `white-space:nowrap;
  overflow-wrap:normal;min-width:0`; the 40px mark never shrinks
  (`flex:0 0 40px`). The app-wide wrap policy is NOT weakened.
- Desktop hide rules at specificity 3 (`.nx .nx-v10-shell .nx-v10-menu` /
  `-close`), strictly above the component button rule; `style.css` loads
  after `components.css` (index.html lines 8–9) so document order breaks any
  remaining tie.
- Close on navy: `color:var(--nx-surface)` on a transparent field; hover and
  `:focus-visible` get `background:var(--nx-action)` with a surface outline.
  Both states computed against canonical tokens clear WCAG AA (≥4.5):
  surface #FFFFFF on navy #193B56 ≈ 11.7:1; surface on action #276B65
  ≈ 6.2:1.
- Menu on the white appbar inherits `--nx-text` (#253746 on #FFFFFF,
  ≈ 12.3:1) — never painted white.
- Narrow viewport: Menu shows only via `:not([hidden])` (attribute is the
  disclosure state); Close shows only inside `.nx-v10-rail.open`, inheriting
  the existing `.nx-v10-rail:not(.open) {display:none!important}` layout
  removal (no offscreen focusable control); both keep `min-height:
  var(--nx-control)` (44px), 8px inline padding, `white-space:nowrap`.
- Canonical tokens only: no redefinition, no raw hex, no external resources,
  no id selectors (verified in the new unit tests).

## Custody pins

- Pre-append: 31033 bytes, SHA256
  `25dc0a8105d7d79dd8b11e406218e62e39d4699797a69aafedc98efd3dd2c4a0` (both
  EOL contracts unchanged; the protected base CRLF 19362 / LF 19127 pins and
  the frozen 17616-byte head are inside this prefix).
- Post-append: 33889 bytes, SHA256
  `22f8a48d7b0a...` (full value in the TEMP receipt
  `post-append-pin.txt`); marker at byte 31033, preceded by LF (line start);
  the pre-append file is the exact untouched byte prefix (proved in the new
  positive fixture and re-measured here).
- Mirror `nexus/management/static/style.css` byte-identical (33889, same
  SHA256).
- No whole-file EOF hash lock was added (retracted policy stays retracted).
- Registry: `REGISTERED_SEGMENTS` gained the 4th entry
  `(NAV_MARKER, ".nx .nx-v10-shell", "navigation-header")` — last entry, its
  segment boundary is the computed file EOF, never assumed.

## Test results (in-scope, `scripts/safe_pytest.py`, system Python 3.12.10)

Run set (5 files): `tests/test_public_status_style.py`,
`tests/test_management_v10_navigation.py`,
`tests/test_management_v10_providers.py`,
`tests/test_management_v10_endpoint_editor.py`,
`tests/test_management_v10_navigation_header.py`

- Baseline before the slice: **92 passed, exit 0**.
- After the slice: **102 passed, exit 0** (`run2.txt`). +10 tests:
  - style custody: +2 (nav positive fixture with LF/CRLF, prefix proof;
    nav negatives — unregistered marker, root lookalike, global `.nx`,
    `.ps10`, nav-without-providers, trailing junk, duplicate marker).
  - `test_adjudicated_tail_byte_identity` re-scoped (allowed roots now come
    from the shared registry; every prior assertion unchanged) — required
    because the tail now legitimately carries the registered nav segment.
  - providers: +1 boundary fixture (segment ends at the next registered
    marker; nav content cannot leak into the 33-assertion oracle); the
    `_provider_segment` helper now ends at the next registered marker.
  - navigation: rindex-trap fix (media assertions bound to the original nav
    region bounded by the frozen-head marker, not to EOF) + 1 new test for
    the nav-repair narrow rules.
  - new `tests/test_management_v10_navigation_header.py`: +6 source-contract
    tests (mirror/prefix/marker, brand whole words, desktop specificity,
    WCAG AA arithmetic, narrow-viewport gating, token-only/no-leak).
- All old assertions retained; no oracle weakened.

## FLAGGED — out-of-scope breakages (coordinator decision points)

Verified after the append (receipt `out-of-scope-after.txt`; baseline
`out-of-scope-baseline.txt`, 37 passed / exit 0 before the slice):

1. `tests/test_management_option_b_workspace.py::test_style_css_rail_collapses_at_720px_preserving_order`
   — line 257 `css.rindex("@media (max-width:720px)")` now binds to the NEW
   nav-repair 720px block (last in file); `flex-wrap:nowrap` is absent there.
2. `tests/test_management_v10_service_workspace.py::test_style_css_head_is_preserved_and_the_append_is_strictly_scoped`
   — its "every tail selector strictly `.nx .nx-v10-service-`" oracle rejects
   the registered nav root `.nx .nx-v10-shell`.

Both files are OUT OF SCOPE for this packet (directive: do not edit, no
media-720 encoding workarounds). Recommended follow-up slice: re-scope both
oracles to the shared registry (same pattern as the in-scope
`test_adjudicated_tail_byte_identity` re-scope above). After the slice the
pair is 35 passed + 2 failed (37 total, unchanged population).

## Slice 2 — narrow-geometry refinement + legacy test-owner fixes (2026-12-16)

**Status: DONE (source-complete, coordinator review pending). No commit, no
rendered acceptance.** Authorized follow-up to the FLAGGED pair above: a small
sixth nav append plus exactly two legacy test-owner boundary fixes, then one
canonical 7-file run.

### The refinement (sixth adjudicated append, inside the nav segment)

- Appended after the slice-1 EOF (the file ended with `}` and NO trailing
  newline, so the append starts with CRLF). New marker text
  `/* V10 navigation header refinement ... */` — deliberately NOT equal to the
  NAV marker string (uniqueness enforced by custody). No new registry entry:
  the refinement stays inside the nav segment (boundary computed EOF), and its
  specificity equals the repair's own narrow rules, so the later block wins
  the cascade.
- Root cause corrected: the repair's narrow geometry rule (style.css line 402)
  keyed the Menu under `.nx-v10-rail.open`, but the appbar Menu lives OUTSIDE
  the rail (index.html: the Menu sits in the `<header>`, line 33; the Close
  sits inside the `<nav>`, line 16), so that selector never matched the real
  Menu and the 44px touch geometry never reached it.
- The refinement applies the full touch contract to the ACTUAL elements —
  `.nx .nx-v10-shell .nx-v10-menu:not([hidden])` (the real appbar Menu, gated
  on disclosure) and `.nx .nx-v10-shell .nx-v10-rail.open .nx-v10-close`:
  `min-width:var(--nx-control)` AND `min-height:var(--nx-control)` (44px),
  `flex:0 0 auto` (never shrink), `white-space:nowrap`,
  `overflow-wrap:normal` (no mid-word break), `padding-inline:
  var(--nx-space-2)` (8px).
- Canonical tokens only: no raw hex, no redefinitions, no external resources,
  no id selectors; no `index.html`/`app.js` change; no new span or JS hook.

### Slice-2 custody pins

- Pre-refinement: 33889 bytes, SHA256
  `22F8A48D43E91679DFB7B6014310F70DE9DD7FB45936100A7E5EB4B5DCCEB79E` (slice-1
  state; TEMP `pre-refine-style.css`).
- Post-refinement: 35496 bytes, SHA256
  `74817CB27549D38D7DE3733D1F1791AACFE4E8FFDA530367FA323BC89F140290`
  (TEMP `post-refine-pin.txt`); CRLF-only (425 CRLF, 0 bare CR).
- The original 31033-byte prefix (protected base + public status packet +
  adjudicated service tail + collection + editor + providers + nav repair) is
  byte-identical: prefix SHA256
  `25dc0a8105d7d79dd8b11e406218e62e39d4699797a69aafedc98efd3dd2c4a0`.
- Mirror `nexus/management/static/style.css` byte-identical (35496, same SHA).
- Whole-file shared custody (`_validate_custody`) passes on the live file.

### Legacy test-owner boundary fixes (exactly two, no oracle weakened)

1. `tests/test_management_option_b_workspace.py::
   test_style_css_rail_collapses_at_720px_preserving_order` — the rail-collapse
   720px search is now bounded to the head region before the adjudicated
   service-workspace marker (`css.index("/* V10 selected-service workspace
   styles */")`); every assertion (wrap/order/geometry) unchanged; no encoding
   tricks.
2. `tests/test_management_v10_service_workspace.py::
   test_style_css_head_is_preserved_and_the_append_is_strictly_scoped` — the
   strict-namespace scan binds to the EXACT original service-tail segment
   (TAIL_MARKER → first registered marker, `REGISTERED_SEGMENTS[0]`, taken
   from the shared ordered registry — no hardcoded duplicate whitelist); all
   old assertions retained (head hash literal, marker uniqueness over the
   whole file, `.ps10`, no-hex/no-token-redefinition, geometry, focus/contrast,
   mirror); then the WHOLE file is validated via the shared
   `_validate_custody(src, _custody_spec(src))` so no later segment is ignored
   and no root is blanket-checked against the service prefix.
- ONE new negative fixture `test_service_tail_negative_fixtures_are_rejected`:
  appending an unregistered unscoped/global nav rule FAILS custody; a
  single-byte mutation of the frozen head fails the head hash; the live file
  with the legit nav append passes (positive control).
- No retro approval; no weakening of old oracles; all other legacy functions
  untouched.

### Canonical run (7 files, once, `scripts/safe_pytest.py`, `-rs`)

`tests/test_public_status_style.py`, `tests/test_management_v10_navigation.py`,
`tests/test_management_v10_providers.py`,
`tests/test_management_v10_endpoint_editor.py`,
`tests/test_management_v10_navigation_header.py`,
`tests/test_management_option_b_workspace.py`,
`tests/test_management_v10_service_workspace.py`

- **141 passed, exit 0** (TEMP `run-canonical.txt`; the raw capture is stored
  as UTF-8 after converting PowerShell's UTF-16 `>` output without re-running;
  the captured `$LASTEXITCODE` was 0). Offline guard blocked events: [].
- Population: slice-1's 102 in-scope passes + the two legacy files' 37 (35
  passing + the 2 previously-failing, now fixed) + 2 new tests (the header
  refinement oracle and the service negative fixture) = 141. No unexpected
  failure; no broad run; no H12.
- History kept separate: the earlier 102-pass slice-1 run and the 35-passed /
  2-failed out-of-scope pair remain historical receipts; this packet's 141 is
  the new actual population.

## Holds

- No commit/staging (not authorized in this packet); feature-branch work only.
- No rendered-geometry, browser or rendered-text acceptance — the 204px crops
  are incident evidence; H9 held.
- No deployment, live, native-method or acceptance-by-inference claims.
- Deployment/live and native-method authority holds remain separate.
## Staging refresh and provenance (2026-12-16, forward-only)

- Staging refresh performed forward-only: the prior staging worker's packet was corrected without retroactive approval. The evidence directory name `ui-browser-header-repair-20261216` is accepted prospectively (no move/rename).
- Deviation recorded, not qualified: the prior worker staged `stdout-canonical-141-sanitized.txt` (sha256 `8dd0869500664ee68f8a0a466d4761fb0b05e40242570be1e48b3b85b513526c`, 1297 B) after trailing-whitespace transformation, against a diagnostic STOP. This file is UNSTAGED from the index and remains on disk as a historical artifact. The historical 141-run stdout is cited by count only (102-slice/141 canonical population, separate from campaign11); the transformed copy is excluded from the packet. No qualification is conferred.
- Prior staging misses: the manifest/citation gap for the 141 entry and the wrong-count substitution (endpoint editor test staged although not whitelisted) are recorded here; the endpoint editor test is NOT re-staged.
- Freshest independent verification: campaign11 fresh run — 354 passed / 11 test files, native exit 0 (NATIVE_EXIT = 0), offline guard blocked events `[]`, runner argv verified 1 script + 11 test paths + -rs before execute. Raw TEMP captures: `campaign11_stdout.txt` (519 B, byte-identical to staged `stdout-campaign11.txt`), `campaign11_stderr.txt` (713 B, pytest-asyncio deprecation warnings only). Native-exit/argv capture confirmed present in TEMP (`run_campaign11.ps1`, `test_argv.json`), not fabricated.
- Population separability (never summed): 64 baseline / 94 GREEN (status receipt); 102-slice / 141 canonical (header receipt); 213 prior separate (status-scoped independent, not rerun here); 354 campaign11 (freshest). The old 2249-file run is NOT the requested population and is not cited as such. Source RED 213 earlier, separate, not rerun.
- Pin continuity: `style.css` original 31033-byte LF byte-prefix sha256 `25dc0a8105d7d79dd8b11e406218e62e39d4699797a69aafedc98efd3dd2c4a0` unchanged — full prefix pin `25dc0a8105d7d79dd8b11e406218e62e39d4699797a69aafedc98efd3dd2c4a0` is recorded in `source-pin-map.json`; current full-file pin 35496 B sha256 `74817cb27549d38d7de3733d1f1791aacfe4e8ffda530367fa323bc89f140290`. All auth/projection payload unchanged. Scope-component rendering proven; full signed-in rendering not claimed.