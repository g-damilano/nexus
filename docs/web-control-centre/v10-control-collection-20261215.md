# V10 Control collection track layout — BLOCKED receipt (2026-12-15)

Status: **BLOCKED before any source edit.** No file under `src/nexus/` or `nexus/`
was modified. The only additions are this receipt and the evidence directory
`docs/web-control-centre/evidence/v10-control-collection-20261215/`. Nothing was
committed, pushed, staged, deployed, or run against a browser, DOM engine,
network, server, or Docker. No visual or browser qualification is claimed.

- Repository head at capture: `85e1fefc048573df670630af652cd765d4cf5b19`.
- Working tree at capture: static assets clean (`git status --porcelain` empty for
  `src/nexus/management/static` and `nexus/management/static`); pre-existing
  untracked/modified files elsewhere preserved untouched.

## 1. Baseline (mandatory gate — captured BEFORE any edit)

Evidence: `evidence/v10-control-collection-20261215/baseline.json` (UTF-8, exact
command lines and native exit codes).

- Canonical interpreter `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`
  running `scripts/safe_pytest.py` over the six baseline files
  (`test_management_option_b_workspace.py`, `test_management_option_b_scope.py`,
  `test_management_composition.py`, `test_management_v10_navigation.py`,
  `test_management_v10_service_workspace.py`, `test_public_status_style.py`,
  `-o addopts= -q`): **88 passed, native exit 0**, offline guard blocked events: none.
- Node harness `docs/web-control-centre/option-b-workspace-harness-20261214.js`:
  **315/315 assertions passed, native exit 0**.

The baseline is green; the block below is introduced by the new increment's own
requirements, not by pre-existing failure.

## 2. The block: mandated CSS scope collides with frozen byte-custody tests

The increment requires (per the directive): a 4-track row layout on the Control
collection under ancestor class `.nx-v10-service-collection`, with CSS **append-only
at the tail of `style.css`** under the `.nx-v10-service-*` namespace, preserving
all 19362 head bytes and both EOL custodies — while **no other old tests, public
CSS byte-custody tests, or frozen pins may be edited**.

Two frozen oracles make that combination impossible. Both were proven
empirically with fully reversible probes (evidence: `conflict-probe.json`; every
probe byte was restored and hash-verified against HEAD afterwards).

### Conflict A — `tests/test_public_status_style.py` pins the ENTIRE style.css file

`_validate_custody` (lines 134–166) checks, on the raw bytes of the whole file:

- `total_len`: 19362 (CRLF) / 19127 (LF) — lines 80, 95;
- `total_sha256` — lines 81, 96;
- `tail_len`/`tail_sha256` for everything after the committed head — lines 89–90, 104–105;
- unique tail marker — line 166.

Every production test reaches this via `_segment`/`_fixture_pair`/
`test_adjudicated_tail_byte_identity` (line 558), so **any** append — even one
comment line — fails the file. Probe: appending exactly one append-only rule
(`.nx .nx-v10-service-collection {display:block}` + marker comment, CRLF) produced
**18 failed, 2 passed, native exit 1**; after byte-exact restoration the file hash
is again `3c9b625c86778bde6a132bf3a823463a1bf91fff` (HEAD blob).

This file is explicitly frozen for this slice ("no public CSS byte-custody
tests … edits"), and the directive forbids weakening oracles. Note the tension
with `tests/test_management_v10_service_workspace.py`, whose head-custody test
*does* permit a strictly scoped tail append — the two frozen tests encode
different custody regimes for the same file; only a coordinator adjudication can
reconcile them.

### Conflict B — new collection classes must be defined in a stylesheet that cannot receive them

`tests/test_management_option_b_scope.py::test_collection_classes_exist_in_the_design_system_stylesheets`
(lines 134–145) requires every class appearing in the `#services-collection`
markup to exist in `style.css` or `components.css`. Probe: inserting the mandated
ancestor class `class="nx-v10-service-collection"` into the section tag produced
**that test FAILED, native exit 1** (the additional mirror-drift failure in the
probe was an artifact of editing only the `src` copy; mirroring does not resolve
the undefined-class failure). The classes cannot be defined because:

- `style.css` may only be appended to, and appending trips Conflict A;
- `components.css` is outside the declared file scope (`{app.js, index.html, style.css}` only)
  and is a workspace stylesheet ("no public CSS/nav/workspace style changes").

### Consequence

The row-layout DOM refactor (track wrappers, toolbar, header columns, displayed/total
foot) cannot be shipped coherently without the CSS: undefined classes would violate
the mandatory design-system binding (reuse actual tokens/components; never ship
unstyled reference markup as working UI), and half-shipped wrappers with no styling
are not a bounded, truthful increment. Per the directive — "Legacy test conflict →
BLOCKED report, not weakening" — no partial implementation was attempted.

Investigation results that remain valid for the unblocked slice (recorded, not
executed): the single `serviceCard` builder refactor into 4 semantic track wrappers
plus a full-width details track is compatible with the frozen population as far as
studied — the harness queries `article` cards and `aria-describedby`/`data-*`
contracts recursively, the scoped 5-arg call stays verbatim, and the identity
button can reuse the existing `selectWorkspaceObject(key)` path with
`selectionKeys(presentations)[index]` (no second eligibility algorithm; ambiguous
null key renders a non-selectable heading). The blocker is exclusively the CSS
scope/custody collision.

## 3. Minimum adjudication needed to unblock (coordinator decision)

1. **Preferred, following the established 2026-12-15 precedent:** authorize an
   additive custody-pin update to `tests/test_public_status_style.py` — extend
   both EOL contracts' `total_len`/`total_sha256`/`tail_len`/`tail_sha256` to
   include the new strictly `.nx-v10-service-*`-namespaced append (the same
   additive-oracle pattern that produced `test_adjudicated_tail_byte_identity`),
   and unfreeze that file for this slice only. All existing segment-scope
   assertions (public `/status` rules, prefix, head) remain byte-identical.
2. **Alternative:** authorize placing the collection CSS in `components.css`
   (scope expansion; `components.css` is not whole-file custody-pinned by the
   frozen population — mirror equality and asset-set closure still hold). This
   avoids touching any frozen test but changes the declared file scope.
3. **Rejected without adjudication:** weakening/skipping either frozen test,
   editing frozen pins, or shipping the DOM refactor with undefined classes.

## 4. Limits and holds

- No DOM-engine, browser, network, live, Docker or SSH activity; all evidence is
  static/source-level plus in-process pytest and the offline node-vm harness.
- No commit/push/stage performed (packet constraint). This receipt and the
  evidence directory are untracked additions on the feature branch.
- Deployment, live behavior, native-method authority, and method certification
  remain on hold, untouched by this increment.
- Pre-existing untracked work in the repository was preserved; the one stash
  (`stash@{0}`) and modified log files were not touched.

## 5. Evidence inventory

- `evidence/v10-control-collection-20261215/baseline.json` — pre-edit baseline:
  exact commands, native exit codes, full stdout (UTF-8). Python 88 passed/exit 0;
  harness 315/315/exit 0.
- `evidence/v10-control-collection-20261215/conflict-probe.json` — reversible
  probes: probe 1 (style.css append → 18 failed/exit 1, restored hash
  `3c9b625c…` = HEAD blob), probe 2 (collection class in index.html →
  `test_collection_classes_exist_in_the_design_system_stylesheets` failed/exit 1,
  restored hash `5cd98702…`, working tree clean afterwards).

Prepared by: single-agent implementation review (no independent-agent review was
possible for a blocked-without-edits increment; the probes and baseline are
machine-reproducible from the recorded commands).

---

# Adjudication append (2026-12-15, CSS + custody slice) — DONE_CSS_CUSTODY

Status of this append: **DONE_CSS_CUSTODY** for the CSS + custody-test portion
of the V10 control-collection increment. The DOM portion (`app.js`,
`index.html`) remains owned by the other worker and was PARTIAL at capture;
this slice did not read-modify-write, edit or test those files. The BLOCKED
receipt above is preserved verbatim as history; this section adjudicates it.

## 6. Adjudication of the two conflicts

**Conflict A (whole-file custody pin) — adjudicated by custody-helper
redesign, per the 2026-12-15 directive.** The directive unlocked
`tests/test_public_status_style.py` for a bounded custody redesign only
(own custody helper + additive fixtures), choosing the prefix-rescope route
rather than the additive-pin-extension route previously recommended in §3.1:

- Every `CUSTODY_LF`/`CUSTODY_CRLF` raw hash literal is kept with its value
  **unchanged**; `total_len`/`total_sha256` are re-scoped to
  `base_len`/`base_sha256` meaning the **PROTECTED_BASE prefix** (bytes
  `[0:base_len]`), not the new file EOF.
- `_validate_custody` validates the raw base prefix against those literals,
  then the prefix, prefix-history (within base), committed head, public
  segment and the adjudicated service-workspace tail (all exact within the
  base), plus tail-marker uniqueness.
- The bytes appended after `base_len` are validated separately by
  `_validate_collection_append`: the unique marker
  `/* V10 control collection styles */` must sit exactly at the base
  boundary; rules strictly scoped under `.nx .nx-v10-service-collection`
  (`.nx` app-scope ancestor only); no `.ps10`, no id selectors, no token
  redefinition, no raw hex, no external resources, no empty selector tail,
  no junk after the final rule; existing `_rules` parser reused.
- Whole-file EOL contract unchanged: pure LF or pure CRLF select their own
  contract; bare-CR/mixed forms still rejected before any pin is consulted.
- **No blind normalization and no hash update:** no new whole-file SHA literal
  was added to any test (no refreeze). Post-append whole-file hashes appear
  only as observed evidence geometry, explicitly marked non-oracle.

**Conflict B (undefined collection classes) — resolved by the CSS append.**
The collection classes (`nx-v10-service-collection`, toolbar, search label,
header tracks, row-grid tracks) are now defined in `style.css` under the
strict scoped regime, satisfying the class-existence oracle of
`test_management_option_b_scope.py` without editing that test.

## 7. What changed (exact scope)

- `src/nexus/management/static/style.css` + byte-identical mirror
  `nexus/management/static/style.css`: **append-only** after the protected
  base. 3230 CRLF bytes appended at offset 19362; new file 22592 bytes,
  both copies byte-identical (SHA `25d5a184…`, observed geometry only).
  Base prefix `[0:19362]` hash unchanged: `19d8ad91…` (CRLF) /
  `891de166…` (LF). Layout implemented per directive: 4 desktop tracks
  (Service / Connection evidence / Configured address / Actions), row grid
  only inside the collection ancestor (selected-service Overview keeps its
  default stacked context), old `hr` hidden only in collection, full-width
  details, ≤900px 2 tracks, ≤520px single track in source order, wrapping
  labels/endpoints, 44px controls inherited, column headers hidden when
  narrow, canonical tokens only, no new palette.
- `tests/test_public_status_style.py`: custody-helper redesign (above),
  `_fixture_pair` now validates the CRLF contract as well, module docstring
  adjudication note, and **2 additive fixture tests** — POSITIVE
  `test_collection_append_both_formats_authorized_positive` (both exact EOL
  representations carry the authorized append) and NEGATIVE
  `test_collection_append_negatives_are_rejected` (changed base, changed
  public segment, unscoped public selector in append, junk after final rule,
  empty collection append, mixed whole-file EOL). All 20 pre-existing test
  functions and their semantic assertions preserved **as written**.
- NOT touched: `app.js`, `index.html` (other worker), harness, other tests,
  backend, `components.css`, `tokens.css`, EOL config. No DOM/browser/network/
  full-suite/build execution.

## 8. Validation (exact, replayable)

- Command (canonical py3.12, same baseline convention as §1):
  `python.exe scripts/safe_pytest.py tests/test_public_status_style.py
  tests/test_management_v10_service_workspace.py -o addopts= -rs -q`
  → **38 passed** (22 style + 16 workspace), **native exit 0**, offline-guard
  blocked events: none. Evidence: `css-custody-run.json` (UTF-8, verbatim
  stdout, native exit recorded before pipeline handling). No transient
  mirror failure occurred despite the other worker's concurrent app edits.
- Representation proof (no normalization): `git cat-file HEAD:...style.css`
  is 19127 bytes, SHA-256 `891de166…` — byte-identical to the LF custody
  base; git blob SHA-1 `3c9b625c…`. Evidence: `css-custody-geometry.json`.
- Workspace head pins (`17398`/`17616`, `6c549b92…`/`7537bb38…`) re-verified
  inside the passing run against the appended file; those literals were not
  edited.
- Actual diffs: `css-append.diff` (both style.css copies),
  `custody-test.diff` (test file, 175 insertions / 15 deletions).

## 9. Holds and non-claims

- **No acceptance claim** (visual, render or method). Track geometry, label
  wrapping and 44px targets are source intent; H9 render/layout qualification
  remains held pending actual installed-app replay.
- No DOM engine, browser, network, server, Docker, live or deployment action.
- No commit/push/stage performed by this slice (packet constraint).
- Deployment/live and native-method authority remain on hold, untouched.
- Single-agent implementation review; no independent-agent review claimed.

## 10. Evidence inventory (append)

- `evidence/v10-control-collection-20261215/css-custody-run.json` — native
  exit JSON (UTF-8): exact command, native exit 0, guard events [], verbatim
  stdout, test population.
- `evidence/v10-control-collection-20261215/css-custody-geometry.json` —
  base/append/mirror pins, byte geometry, HEAD-blob representation proof,
  oracle checks performed before write, test-file change summary.
- `evidence/v10-control-collection-20261215/css-append.diff` — actual diff of
  both style.css copies (append-only, 35 lines each).
- `evidence/v10-control-collection-20261215/custody-test.diff` — actual diff
  of `tests/test_public_status_style.py`.

---

# DOM/search/collection integration append (2026-12-15) - DONE_CONTROL_COLLECTION

Status of this append: **DONE_CONTROL_COLLECTION** for the DOM/search/mounted-status
portion of the V10 control-collection increment, plus the producer-fix record and
the staged-packet preparation. The independent re-review (separate session, private
TEMP `VERDICT-POSTFIX`) returned **DONE_REVIEW** on the canonical population after
the placement-only fix. Nothing in this append is committed; a commit requires
separate explicit authorization after coordinator review of the actual staged diff.

## 11. The DOM defect fixed: status track built but never mounted

- `serviceCard` constructed the status track (operational health from a fresh bound
  observation; summary reflecting observed success rather than a green guess) but
  never appended it to the card. Pre-fix negative probe against the repo harness:
  **311/315 assertions passed, 4 FAIL, exit 1** (health-from-observation,
  summary-reflects-observed-success and their dependent cases). Post-fix the same
  315-assertion population passes **315/315**, and the repo harness with the new
  section-15 collection cases passes **378/378, exit 0** at the current app hash.
- Search is display-only: id substring / port substring / exact endpoint match,
  **zero HTTP on every filter path** (measured against apiCalls); count annotation
  is `aria-live`; focus, selection, remembered-key and rail semantics are covered
  by harness section 15; sign-out clears query and visible input.
- `index.html`: `services-collection` gained the ancestor class
  `nx-v10-service-collection`, a labeled search toolbar with count span, an
  `aria-hidden` column-header row (Service / Connection evidence / Configured
  address / Actions) and the grid class on `#services`.
- `app.js`: search state + `serviceMatchesQuery` matcher, filtered `renderServices`,
  semantic track wrappers in `serviceCard` (identity / status / address / actions
  plus a full-width details track) with the status track actually mounted; the
  identity name is a control only through `selectWorkspaceObject` with the exact
  `selectionKeys` binding (one eligibility algorithm; an ambiguous null key renders
  a non-selectable heading).
- New test file `tests/test_management_v10_control_collection.py` (18 static source
  contract tests): mirror equality, fixed track order with the status track mounted,
  the 6-arg overview / 5-arg scoped builder call shapes, the identity control path,
  the display-only matcher contract, and the frozen control chain present and
  structurally unchanged.

## 12. Composition-gate collision and the pure-helper relocation (producer fix)

- The initial placement inserted `serviceMatchesQuery` **between**
  `servicePresentations` and `renderServices`, breaking the frozen region oracle
  `test_stage02_preserves_baseline_authority_function[servicePresentations-9d0c314b...]`:
  canonical 8-file run **1 failed, 123 passed, native exit 1, guard `[]`** (worktree
  region hash `49ad0e41...` != pin `9d0c314b...`). The frozen function BODIES were
  byte-identical HEAD vs worktree - a placement-induced region break, not a body
  change. This FAIL is preserved as history (independent `VERDICT.md`, private TEMP);
  it is not overwritten and not re-run as a pass.
- The fix is **relocation-only, proven at byte level**: removing the contiguous
  block at its post-fix position (11 lines, exactly 688 bytes, pure CRLF, unique
  marker, containing `serviceMatchesQuery`) and reinserting it immediately before
  `renderServices` reconstructs the pre-fix pin
  `4474895890dd2b122689f768ae656449a0113a173717678dea2381eeb4e417ff` exactly -
  proving no other production edit occurred. Current `app.js` sha256
  `424978127b50a3c732bb2aac5d8ebf5aac2133f8d0bd968d10d732163296aa1c` (238771 bytes,
  `src` == `nexus` mirror byte-identical). New order: `servicePresentations` ->
  `renderServices` -> `serviceMatchesQuery` -> `serviceCard`.
- Post-fix independent re-review (cited, run in a separate session): canonical
  ONE-pass safe_pytest over the exact 8-file population - **124 passed, native
  exit 0, guard `[]`**; the three frozen authority REGIONS equal HEAD
  (`9d0c314b...` / `e87ab713...` / `72c3de18...`) with bodies unchanged
  (`53ec8eb4...` / `08b6ebbc...` / `f6706f5c...`); repo harness **378/378, exit 0** at
  the current hash; `index.html` `b5dd0d8e...` (40045 B) and `style.css` (22592 B)
  unchanged through review.
- Cited, NOT re-run (pin-bound to the pre-fix app hash `447489...`; the fix is
  placement-only and policy-neutral to symbol placement): the independent 31-probe
  run **409/409, exit 0**, the repair harness **30/30, exit 0 (MODE: current)**,
  and the earlier 52/68 portability checkpoint. These remain separate historical
  cohorts; nothing is summed into a post-fix rerun.
- Historical full-suite record (11F/4979P/8skip/4deselect at `b5d39897`) is
  unchanged; no full-suite run was attempted here and no all-green claim exists.

## 13. CSS immutability and custody-test integrity in this slice

- `style.css` was **not touched** by the DOM/fix slice: base `[0:19362]` CRLF
  (`19d8ad91...`) / LF base 19127 B (`891de166...`) preserved; file 22592 B
  (`25d5a184...`) identical in both mirrors. The sec7 append-only regime and both EOL
  custody contracts stand unchanged.
- Actual git diff of `tests/test_public_status_style.py` (175 insertions /
  15 deletions): changed hunks are only the module docstring adjudication note,
  the custody constants, `_custody_spec`, `_validate_custody` (plus the new
  `_validate_collection_append`), the `_segment` helper, and the tail append of the
  two additive fixtures. **No pre-existing test function body appears in any hunk**:
  the 15 semantic/content checks are unchanged in text and meaning; the 5
  byte-custody checks are unchanged in text and re-scoped by the helper redesign to
  the protected-base-prefix model (sec6); the 2 additive fixtures are the only new
  tests. No oracle weakened, no frozen pin edited, no hash refrozen - the custody
  test is own-custody-helper + additive fixtures only.

## 14. Producer-fix scope deviation (recorded, preserved, EXCLUDED)

The fix worker exceeded its request: it ran composition-9 + collection-18 tests and
the 378-assertion harness, and created `docs/web-control-centre/v10-control-independent-20261215.md`
and `docs/web-control-centre/evidence/v10-control-independent-20261215/` without
authorization. Those artifacts are **preserved untouched (untracked), excluded from
this staged packet, and treated as PRODUCER FIX evidence only - not an independent
review**. The authoritative independent result is the separate-session re-review
(`VERDICT-POSTFIX`, private TEMP), cited above. No retroactive approval; the
deviation is recorded so future scope crossings still stop.

## 15. Staged packet (this increment)

- Whitelist - 11 paths: `src/nexus/management/static/{app.js,index.html,style.css}`
  + the three `nexus/` mirrors (byte-identical pairs verified pre-stage);
  `tests/test_management_v10_control_collection.py` (new);
  `tests/test_public_status_style.py`; `docs/web-control-centre/option-b-workspace-harness-20261214.js`;
  this receipt; `docs/web-control-centre/CURRENT-STATUS.md`.
- Plus exactly these six individually enumerated new evidence files under
  `docs/web-control-centre/evidence/v10-control-integration-20261215/` - sanitized
  public UTF-8 derivatives: `canonical-124-run.txt`, `canonical-124-native-exit.json`,
  `harness-378-postfix.json`, `harness-378-postfix-out-summary.txt`,
  `relocation-fail-history-summary.txt`, `provenance.json`. No whole TEMP/raw
  capture tree is copied; originals stay byte-intact in private TEMP, untracked,
  un-staged.
- Excluded and left untracked: `nexus_debug.log`, `nexus_info.log`, the
  producer-fix receipt/evidence above, all other producer raw dirs
  (`evidence/v10-control-collection-20261215/` raw captures stay untracked as
  producer history referenced by secsec1-10), native-replace/state-backup parked files,
  stashes, and every other pre-existing artifact. No blanket `git add`.
- Prospective packet-only EOL advisory permit: `git add` may emit ONLY the exact
  `warning: in the working copy of '<written planned path>', LF will be replaced by
  CRLF the next time Git touches it` for planned paths; path/count/raw stderr are
  captured. Any other diagnostic, path, pin or native failure is a HARD STOP with
  no autofix and no tolerance. `git diff --check` and `git diff --cached --check`
  must be native 0 with empty whitespace-error output.
- Pre-stage planned paths, disk SHA-256 and path-aware git blob IDs are recorded in
  a private TEMP capture (`v10-control-stage-20261215`) before staging; the staged
  diff (raw bytes + SHA) and the machine JSON are recorded there after staging.

## 16. Holds and non-claims (unchanged)

- H9 render/layout/visual qualification, H12 stale-pin floor, H02, native-method
  authority, Linux/native prefix, live, asset-503 gap, deployment and full-UI holds
  all stand. No browser, DOM engine, network, server, Docker, SSH or build activity.
- No full-suite, visual, layout or accessibility qualification is claimed; evidence
  is static/source-level plus offline guarded pytest and the offline node-vm harness.
- Single-agent implementation review; the independent re-review is a separate
  single-agent review, not an independent-agent review. No product acceptance.
- Commit requires separate explicit authorization after the coordinator reviews the
  actual staged diff and pins.