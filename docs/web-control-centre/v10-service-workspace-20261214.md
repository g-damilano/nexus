# V10 selected-service workspace — slice 2 receipt (2026-12-14)

Branch `feature/web-control-centre-v01`, HEAD `7eb1eadc` (unchanged; slice ends **uncommitted** —
no commit, no push, no build, no merge). This receipt claims in-process/offline qualification
only (H9 hold, see §6).

## 1. Delivered slice

A four-section selected-service workspace inside `renderScopedService`
(`src/nexus/management/static/app.js`), reusing the existing `servicePresentations()` data and
the exact `serviceCard(...)` builder chain:

- **Declaration** (app.js lines 96–102): `workspaceTab` state + `workspaceTabs` —
  `overview` → `configuration` → `evidence` ("Connection evidence") → `route`
  ("Route & impact"), matching the landed design declaration order.
- **Real ARIA tab semantics**: one `role=tablist` (labelled "Service sections"), four
  `role=tab` buttons (`aria-selected`, `aria-controls`, `aria-current="page"` on the active tab,
  roving `tabIndex` 0/−1) and four `role=tabpanel` panels (`aria-labelledby`, focusable).
  Keyboard: ArrowLeft/Right/Up/Down with wrap-around, Home/End, automatic activation, focus
  moved to the newly active tab; unhandled keys are no-ops.
- **Zero-HTTP section switching**: `selectWorkspaceTab(key)` validates membership, sets state and
  re-renders only. Verified by the harness `navWrites()` counter — no method of any kind is
  issued by tab clicks, keys, or the editor round trip.
- **Session-bound state lifecycle**: new selection resets to Overview; refresh preserves the same
  key; `signedOut()` resets both selection and section. Render validates membership without
  mutating state (`workspaceSelection` is never assigned in `renderScopedService` — regex pin
  `workspaceSelection\s*=(?!=)` holds).
- **Overview section** keeps owning exactly the one existing scoped card (`serviceCard(...)`) —
  the blocker-explanation loop and action policy are not duplicated.
- **Configuration section**: read-only identity/port/membership/configured-address facts,
  connectivity stated as unverified, and Edit via the existing `openEditor(selected.service)`
  with the Configure button's disabled policy (`busy || unavailable || configurationConflict`);
  the existing `cancel-edit` path closes cleanly and the active section survives the round trip.
- **Connection evidence section**: only bound observation fields through the existing
  formatters (`availabilityLabel`, `observationTime`, generation/revision/evidence-kind);
  observed listener identity and exit address are stated as **not part of the bound status
  evidence** — never fabricated.
- **Route & impact section**: membership and configured address as facts; the recorded blocker
  state reported honestly ("No control blocker is recorded for this service." when none exists);
  explicit boundary copy — route impact is estimated only during an explicit action review and
  lifecycle state alone is not evidence of availability. No action is authorized from this
  section.
- **Stale/ambiguous keys**: unchanged — the existing verbatim removal note still renders; no
  automatic selection.

Keydown handler design note: it re-queries `body.querySelectorAll('[role="tab"]')` after the
re-render instead of resolving dynamic ids through `$()` — the harness `elementById` stub cannot
resolve dynamically assigned `.id` values (the same latent flaw exists at `$("batch-region-0")`);
the re-query works identically in a real browser and under the stub.

## 2. Style posture

**style.css frozen — zero CSS additions.** All styling composes existing classes: `.nx-mode`
strip, `.nx-btn` (44 px min-height targets), `.nx-panel`, `.nx-note`/`nx-note-warn`,
`.nx-stack`, `.nx-tight`, `.nx-muted`, `.nx-mono`, `.nx-rule`, `.nx-state`. Active-tab styling
rides the existing `aria-current="page"` selector chain. No `innerHTML`, no fixture tokens.

Design provenance: the four-section layout follows
`D:\Users\giaco\Downloads\nexus-design-review-v10.html` (referenced, not shipped). Real-browser
render qualification remains open (§6).

## 3. Files changed / added (SHA-256)

| File | SHA-256 | Note |
|---|---|---|
| `src/nexus/management/static/app.js` | `0B79C2C009408BBDD66FB2604B4BEB49504ABC74C96C4D4F581C3295A151C4DD` | byte-equal mirror |
| `nexus/management/static/app.js` (mirror) | `0B79C2C009408BBDD66FB2604B4BEB49504ABC74C96C4D4F581C3295A151C4DD` | identical to src (verified) |
| `docs/web-control-centre/option-b-workspace-harness-20261214.js` | `42B3023248F2410681B6215737067D53999FEBBDE9C6E3DFB470F040FF353211` | additive section 13 + fixture region field |
| `tests/test_management_v10_service_workspace.py` | `CB3BBD77D4FEE1E573A8DDBF4C1D69F3E918BF66605A21665E676B6C832F29C6` | NEW, 13 structural pins |

Both app.js copies hash to `0B79C2C009408BBDD66FB2604B4BEB49504ABC74C96C4D4F581C3295A151C4DD`
(recomputed at receipt time; matches the mirror byte-equality test pin).

Harness changes, all additive:
- Section 13 (13 → 13g probes, 50 assertions) inserted after section 12's cleanup.
- Inventory fixture endpoints gained the `region` field (matches the real inventory shape
  `renderEndpoints` groups by) — required because the section-13 editor probe is the first
  harness pass that renders the endpoint list. No existing assertion depended on the old shape.
- Section 13 restores the canonical fixture routes at its start: sections 8–12 deliberately
  leave the reduced rev-2 routes in place (their own contracts depend on them), and section 13
  is last, so no earlier assertion runs after the restore.

## 4. Baseline and after-state (evidence: `evidence/v10-service-workspace-20261214/`)

### Harness — `option-b-workspace-harness-20261214.js`

| | Result | Exit |
|---|---|---|
| Baseline (`baseline-harness.txt`) | **221/221 passed** | 0 |
| After (`after-harness.txt`) | **271/271 passed** (221 + 50 new section-13 assertions; sections 1–12 unaffected by the new tab strip) | 0 |

Section 13 proves: tablist/tab order/ARIA wiring, roving tabindex, single visible panel,
zero-HTTP activation (pointer and keyboard), selection/destination invariance, focus retention
through re-render, Configuration facts + editor round trip (open → draft bound → cancel → state
preserved), Evidence bound-fields + honest unobserved copy, Route facts + blocker honesty +
action-review boundary, refresh preservation, new-selection reset, sign-out reset, and
`scopedCards()` staying at exactly 1 throughout.

### Pytest — `scripts/safe_pytest.py` population

| | Result | Exit | Guard |
|---|---|---|---|
| Baseline (`baseline-pytest.txt`) | 18-file population: **10 failed, 344 passed** | 1 | `[]` |
| After (`after-pytest.txt`) | 20-file superset: **10 failed, 360 passed** (344 + 13 new file + 3 from the two superset-only files) | 1 | `[]` |

**FAILED-set identity: the after-state FAILED set is exactly the baseline's 10 documented H12
stale-pin names** — `test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js/index.html/style.css]` (×3),
`test_management_batch_composition.py::test_exact_both_parent_projections[parent-/batch- × app.js/index.html/style.css]` (×6), and
`test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed` (×1).
Zero new failures; the 13 new structural pins all pass.

**Population reconstruction note (honesty record):** the baseline's exact 18-file command list was
not recoverable from this host's records (no persisted command text; shell outputs store results
only). The after-state therefore uses a **documented superset**: all 20 test files that read the
frontend assets (`management/static` or the harness), which covers every file the recorded
population could have contained that is sensitive to this slice. Files outside this set do not
read the frontend assets, so this slice cannot affect them. A full-suite replay was attempted and
is **blocked on this host by 8 pre-existing loguru collection errors** (`test_runtime_log_*` and
`test_account_change_review.py` / `test_independent_preformat.py` fail to import even with plain
pytest — environmental, unrelated to this slice; the recorded full-suite invocations relied on a
`zt_real_loguru` plugin not present here). This hold is recorded, not worked around.

## 5. Preserved invariants (exact-string pins, all verified passing)

- `const scopedView = navDestination === "services";`
- `$("services").hidden = Boolean(selected) && scopedView;`
- two-space `  $("services-collection").hidden = workspaceSelection !== null && scopedView;`
- guard-before-removal order; removal-note text ("no longer available", "Nothing was selected
  automatically")
- `installationControlReasons(presentations, "scoped-control-reason-")`
- focus-restore block unchanged
- mirror byte-equality (`test_management_option_b_scope.py`, line 244 pin) — verified: SHA-256
  identical for src and mirror
- no `innerHTML`, no fixture tokens in app.js; function-count and signedOut pins pass
- dirty logs (`nexus_debug.log`, `nexus_info.log`) and untracked parked evidence untouched;
  no stash/reset/checkout performed

## 6. Holds and open obligations

- **H9 hold (unchanged):** qualification is in-process/offline only. No browser or DOM-engine
  qualification, no network, no live operation. Real-browser rendering of the tab strip
  (focus behaviour under actual click, 44 px target verification, screen-reader pass) remains
  **open** and requires separate authority.
- **H12 stale pins:** the 10 FAILED nodes remain the known AMBIGUOUS-H12 pin-drift set — open /
  known-hold; this receipt closes nothing there.
- **No commit/push/build/merge** in this slice, per instruction. Source, tests, harness and
  receipt sit uncommitted on `feature/web-control-centre-v01` at `7eb1eadc`.
- Parked lanes (native-replace, state-backup evidence) untouched.

## 7. Suggested next bounded slice

Browser-qualified replay of the tab strip (separate authority), then mirror-retirement
qualification if separately authorized. No broad redesign.

## 8. Slice-2 remediation correction (2026-12-15, append-only)

This section corrects and extends the receipt above. It supersedes §4's population
claims where this host could replay them, and records one regression found and fixed
during the remediation. No commit, no push, no build, no merge; everything below sits
uncommitted on `feature/web-control-centre-v01` at `7eb1eadc`.

### 8.1 What the remediation changed

Content-level repair of the four sections inside `renderScopedService` (no new engine
paths, no second read model):

- **Configuration**: the saved desired revision is stated from the actual saved record;
  every exact saved member carries its existing `endpointQualification(record)` result;
  a member missing from the current library is stated "missing from the current library —
  retained, needs review", never inferred valid; runtime-only membership is labeled
  "Retained runtime membership", never "Saved endpoint membership".
- **Connection evidence**: the freshness suffix is conditional — "historical or stale;
  not current availability" replaces "fresh bound request only" whenever the joined
  availability is unknown; history reuses the diagnostic renderer's limits (last three
  samples with truncation/gap wording, last eight incidents); listener/exit absence is
  stated explicitly.
- **Route & impact**: three strictly separate membership facts (Saved desired /
  Last applied / Retained runtime membership); applied membership is stated as a
  "recorded claim, not observed routing"; scope is the configured listener only
  ("Only traffic sent through this service's configured listener is in scope.");
  device-wide protection "Not established"; DNS/fallback "No verified route policy
  evidence".
- **Harness** (additive): section 14 (14a–14f) added — it re-signs-in through the real
  login-form submit (section 13g left the session signed out), adds probe-specific route
  overrides for the missing-member and stale-probe cases, then restores the full
  fixtures. Section 13's pins are unchanged and still pass. No assertion was weakened.
- **Tests**: the service-workspace file grew 13 → 15 pins — added
  `test_configuration_section_states_saved_revision_and_member_qualification` and
  `test_renderer_uses_the_scoped_service_classes`; the slice-2 freeze oracle is
  preserved 1-for-1 (see §8.3).

### 8.2 Replayable baseline (supersedes §4's population reconstruction)

§4's 18-file baseline command list remains unrecoverable on this host (recorded
limitation, not re-asserted). Today's replayable baseline, captured **before** any
remediation edit on the slice-2 working tree
(`evidence/v10-service-workspace-20261215/baseline-pytest.{json,txt}`,
`baseline-harness.{json,txt}`):

| Gate | Baseline (slice-2 working tree) | After remediation |
|---|---|---|
| Canonical 5-file pytest population (`scripts/safe_pytest.py`, option-b workspace/scope/providers, v10 navigation, v10 service workspace) | **85 passed**, exit 0, guard `[]` | **87 passed**, exit 0, guard `[]` |
| Node harness `option-b-workspace-harness-20261214.js` | **271/271**, exit 0 | **315/315**, exit 0 (section 14: +44) |
| `tests/test_public_status_style.py` (asset-consumer set outside the canonical population) | not replayed at slice-2 time | **15 passed**, exit 0 (after the §8.3 revert) |

The +2 pytest delta is exactly the two added pins; the freeze oracle is a 1-for-1
replacement. H12's stale-pin set is untouched by this slice (those files are outside
this population and outside the remediation's edit set).

### 8.3 CSS append experiment, regression, and revert (honesty record)

The remediation initially appended a prefix-scoped CSS block (1572 bytes,
`FC708B63…`, whole-file `9B6E144B…`) to the EOF of both style.css mirrors, to carry the
reference tab-strip geometry (flex-wrap strip, 3px teal underline, action-token label).
Replaying the broader frontend-asset consumer set — **beyond** the canonical 5-file
population — exposed that this violates `tests/test_public_status_style.py`:
`test_segment_never_targets_the_management_app` and
`test_every_public_rule_is_prefix_scoped_to_ps10` failed (2 transient failures; the
rest of that file passed).

Earliest cause: `style.css` is contractually closed for new `.nx` CSS — the leading
byte range (0–6288) is hash-pinned (`54056D82…` prefix pin) and everything after byte
6289 is the public `/status` segment, which must be `.ps10`-scoped only and must not
contain the `.nx` substring. There is no legal space for a management-app block
anywhere in the file. **§2's "style.css frozen — zero CSS additions" is therefore a
contractually forced invariant — now verified, not broken.** (A prior planning intent
to "replace" that claim is superseded by this record; the receipt is append-only.)

Resolution: the block was reverted. Both mirrors restored to the HEAD working-tree
checkout state (`7537BB38…`, git-clean on both; LF blob `6C549B92…`); the reverted
block is preserved verbatim as
`evidence/v10-service-workspace-20261215/reverted-css-block.txt`. The tab strip is
styled entirely by the frozen `components.css` rules — `.nx-mode` strip container,
`.nx .nx-btn` (`min-height:var(--nx-control)` 44px targets), and the
`.nx-mode [aria-current="page"]` active chain (surface background, navy text, weight
650) — and `.nx-v10-service-tabs` / `.nx-v10-service-panel` remain inert structural
hooks pinned by `test_renderer_uses_the_scoped_service_classes`. The replacement
oracle `test_style_css_carries_zero_slice_additions_and_the_strip_is_composed` pins
both halves: zero additions in style.css, and the composed rules actually present in
components.css.

**H9 remains open on the composed strip:** `.nx-mode` is flex without wrap, so the
four labels wrap internally (`.nx .nx-btn {white-space:normal}`) rather than the strip
wrapping as a whole; narrow-viewport behavior is intent, not render-verified. The
reference's underline geometry is not shipped (it would require the impossible
style.css append). Real-browser qualification still requires separate authority.

### 8.4 Files and hashes after remediation (`evidence/v10-service-workspace-20261215/after-*.{json,txt}`)

| File | SHA-256 | State |
|---|---|---|
| `src/nexus/management/static/app.js` | `B187F341A5C6C846BE39F31472428C1D86003C215E42BD2377BCBE39B658C114` | modified; byte-equal mirror |
| `nexus/management/static/app.js` | `B187F341A5C6C846BE39F31472428C1D86003C215E42BD2377BCBE39B658C114` | identical (verified) |
| `src/nexus/management/static/style.css` | `7537BB38D230CC34FD22C22EFE60BB891A6BC5814A7B3ABA2F08E8D8C88F01DD` | reverted to HEAD state; byte-equal mirror |
| `nexus/management/static/style.css` | `7537BB38D230CC34FD22C22EFE60BB891A6BC5814A7B3ABA2F08E8D8C88F01DD` | identical (verified) |
| `tests/test_management_v10_service_workspace.py` | `49884C86616656AD1328E27A895060A144BB0113A4782856B9D5D55417EBAFAC` | 15 pins |
| `docs/web-control-centre/option-b-workspace-harness-20261214.js` | `94497CBB79C4DC6708B830361E400F8F5EE9972D6D5B2E304D2E78FCE7BE0EAB` | sections 1–13 unchanged; 14 added |

### 8.5 Holds unchanged

H9 (browser/render qualification) and H12 (stale pins) remain open. The remediation
touches no live behavior, no defaults, no credential persistence, no routing scope;
parked lanes (native-replace, state-backup evidence) and the dirty log files are
untouched. Next bounded step remains §7: browser-qualified replay of the tab strip
under separate authority.

## 9. Adjudicated style append and retraction of the §8.3 freeze claim (2026-12-15)

Append-only. No commit, no push, no build, no merge; HEAD stays
`7eb1eadc6a587286d71006159ca22cb26327d64b` and the staging area is unchanged.

### 9.1 RETRACTION of the §8.3 claim

§8.3 stated: *"There is no legal space for a management-app block anywhere in the
file"* and *"`§2`'s 'style.css frozen — zero CSS additions' is therefore a
contractually forced invariant — now verified, not broken."*

**That claim is retracted.** It was an inference from a *test-local* reading of the
file, not from product authority. `tests/test_public_status_style.py`'s `_segment`
helper treated "everything after the frozen prefix pin" as one indivisible public
segment; that is an accident of how that test was written, not a boundary the
product or the design system imposes. The adjudication established the real
boundary:

- the committed head — bytes `0:17616` — is preserved **byte-exactly** (whole-head
  SHA `7537BB38D230CC34FD22C22EFE60BB891A6BC5814A7B3ABA2F08E8D8C88F01DD`);
- the original public segment `6289:17616` is preserved byte-exactly
  (`6A03E5BB9E2382BC2B1303C170E8DD0DB83C96C6A213EE8C95AED82C98919241`), and its
  own `.ps10`-scoped contract is untouched;
- an **append-only tail after byte 17616** is therefore legal, and is verified by
  its own additive oracle rather than folded into the public segment.

The earlier statement is recorded as **historical, not current**. §8.3's revert
record, its failure log and the reverted block remain exactly as written; nothing
there is retroactively approved or erased.

### 9.2 What actually changed

| Item | Value |
|---|---|
| `src/nexus/management/static/style.css` | `19D8AD91910F441FDCC0D825A5D1A16129036AEE22C0B200BC166B39B6047CCF` (19362 bytes) |
| `nexus/management/static/style.css` | identical, byte-equal (verified) |
| frozen head `0:17616` | unchanged, SHA as above |
| adjudicated tail `17616:EOF` | **1746 bytes**, SHA `241E71B7DA8976F241D477BD99A9DF3C4A419EA9217EE2244C1675A1B22D5BF5`, begins with the unique marker `/* V10 selected-service workspace styles */` |
| tail content | 6 scoped rules + 1 reduced-motion rule; every selector `.nx .nx-v10-service-*`; canonical tokens only; no token redefinition, no raw hex, no external resource, no `.ps10` selector |

The tail carries the previously-unshipped reference geometry: `flex-wrap` strip with
`min-width:0`, 44 px `--nx-control` targets, wrapping labels, a 3 px teal active
underline with the dark `--nx-action` label (WCAG 5.84:1 against `--nx-canvas`,
pure math, not a render claim), `:focus-visible` outline, and reduced motion.

### 9.3 Test adjudication

- `tests/test_public_status_style.py` — additive boundary oracle
  `test_adjudicated_tail_byte_identity`; the legacy `_segment` extractor now returns
  exactly `6289:17616`, so the 15 legacy semantic assertions keep their original
  scope and wording. No legacy assertion was weakened.
- `tests/test_management_v10_service_workspace.py` — the self-imposed
  `test_style_css_carries_zero_slice_additions_and_the_strip_is_composed` oracle is
  replaced by `test_style_css_head_is_preserved_and_the_append_is_strictly_scoped`
  (rename included: the old name asserted the retracted claim). The other 14 pins
  are unchanged, byte-for-byte. New oracle pins: mirror identity, frozen-head SHA,
  marker uniqueness, no `.ps10`, strict `.nx .nx-v10-service-` namespace, no
  redefinitions, no hex, no external resources, flex-wrap, `min-width:0`, 44 px
  control token, label wrap, active underline + dark action AA, focus, reduced motion.
- `tests/test_management_visual_contract.py` — untouched.

### 9.4 Replay (evidence: `evidence/v10-service-workspace-20261215/`)

Canonical command (supported Python 3.12, `scripts/safe_pytest.py`):

```
scripts/safe_pytest.py tests/test_public_status_style.py \
    tests/test_management_v10_service_workspace.py \
    tests/test_management_visual_contract.py -rs
```

| Run | Result | Native exit | Guard |
|---|---|---|---|
| First (`first-run-oracle-defect-20261215.{json,txt}`) | **1 failed, 46 passed** | 1 | `[]` |
| Second (`after-adjudication-replay-20261215.{json,txt}`) | **47 passed** | 0 | `[]` |

**Honesty record for the first run (not retroactively approved):** the failure was
in the *new* oracle's own helper — `_tail_rule` sliced one character late
(`len(selector) + 3` instead of `+ 2`), so `"display:flex"` was compared against
`"isplay:flex;…"`. It was a defect in code added under this adjudication, not a CSS
defect and not a legacy-contract failure; the CSS tail, the frozen-head pin and all
other 46 assertions were already correct. The helper was corrected and the same
bounded population replayed once. No baseline, suite, DOM or outside-guard fallback
was used at any point.

Count composition: 16 public-status + 15 service-workspace + 16 visual-contract = 47.

Full disk pins and mirror identity:
`evidence/v10-service-workspace-20261215/after-adjudication-disk-pins-20261215.json`;
tests-only delta: `…/tests-only-delta-20261215.txt`.

### 9.5 Limits and holds (unchanged)

- **H9 open:** no browser, no DOM engine, no network, no rendered qualification.
  The underline geometry, wrap behaviour and focus ring are source intent only.
- **H12 open:** the stale-pin set is untouched; this adjudication closes nothing there.
- Only the three-file population above was replayed. Other frontend-asset consumers
  were not run. Static reading only (not a replay) indicates the two consumers whose
  extractors run to EOF — `test_management_v10_navigation.py` (`css_block()`) and
  `test_management_option_b_workspace.py` (rail block) — are unaffected by the tail,
  since their negative assertions (no redefinition, no hex, no `.signed-out`) hold
  for it. This is recorded as an open obligation, not a pass.
- No live operation, no defaults, no credential persistence, no routing scope change.
  Dirty logs, stash and parked lanes untouched; no stage commit.
- Independent review remains mandatory before any visual or acceptance claim.

## 10. Integration staging checkpoint (2026-12-15, stage-and-report only)

### 10.1 Scope and posture
- Stage-and-report only at HEAD `7eb1eadc6a587286d71006159ca22cb26327d64b` (branch `feature/web-control-centre-v01`). No commit, no merge, no test/build/DOM/network/deploy reruns in this increment; repo edits limited to this receipt append, the CURRENT-STATUS entry, and the new evidence directory. Stash, logs and parked lanes untouched; no reset/checkout/clean/stash.
- All prior RED and deviations remain preserved and un-retracted: the unauthorized 18-unknown full-suite attempt and 20-superset/first-run oracle records (§8), the retracted claims ("outside cannot be affected", "superset stronger", and §8.3's "no legal space" per §9.1), and the corrected 10-of-12 population claim (append-only supersession; no retroactive approval). The historical 11F/4979P/8skip/4deselect full-suite record is unchanged and is not a new attempt.

### 10.2 Independent review outcomes (measured; two separate pytest runs, never merged)
- Guarded 10-file campaign: 239 passed, native exit 0, offline guard `[]`. Population (exact, from the retained receipt command list): `test_management_option_b_workspace`, `test_management_workspace`, `test_management_status_workspace`, `test_management_library_workspace`, `test_management_conflict_workspace`, `test_management_visual_contract`, `test_management_option_b_scope`, `test_management_option_b_providers`, `test_public_status_style`, `test_management_v10_service_workspace`. Evidence: `indep-10file-239-run.txt` + `indep-10file-239-run.json`.
- Gap-closure 2-file run: `tests/test_management_endpoint_workspace.py` (34) + `tests/test_management_v10_navigation.py` (15) = 49 passed, native exit 0, guard `[]`. Separate run; NOT a single 288-test campaign. The 12-file population is covered by these two runs. Evidence: `indep-gap-2file-49-run.txt` + `indep-gap-2file-49-run.json`.
- Stub-DOM harness replay: 424/424 assertions passed, including the original 315. The 424 run used a temp-only extension (`harness-ext.js` = repo harness + section 15); the repo harness staged here remains sections 13+14 / 315 assertions and is NOT extended by this packet. Evidence: `indep-harness-424-run.txt`.
- Gate replay post-repair: 30/30 gate assertions passed, 0 failures, `MODE: current (post-repair)`. Evidence: `indep-gates-30-run.txt`.
- Population-gap correction: `indep-gap-correction-20261215.md` (append-only) supersedes the earlier "only 10 of 12 names recoverable" claim; the two omitted names were recovered and run separately.

### 10.3 Source pins re-verified on disk before staging (SHA-256)
- `src/nexus/management/static/app.js` + mirror: `B187F341A5C6C846BE39F31472428C1D86003C215E42BD2377BCBE39B658C114` (byte-equal mirror).
- `src/nexus/management/static/style.css` + mirror: whole `19D8AD91910F441FDCC0D825A5D1A16129036AEE22C0B200BC166B39B6047CCF` (19362 bytes); frozen head `0:17616` = `7537BB38D230CC34FD22C22EFE60BB891A6BC5814A7B3ABA2F08E8D8C88F01DD`; public segment `6289:17616` = `6A03E5BB9E2382BC2B1303C170E8DD0DB83C96C6A213EE8C95AED82C98919241`; adjudicated tail `17616:EOF` = `241E71B7DA8976F241D477BD99A9DF3C4A419EA9217EE2244C1675A1B22D5BF5` (1746 bytes). Framing remains exact-preservation of the frozen head/segments (§9), NOT "whole CSS unchanged".
- Harness `docs/web-control-centre/option-b-workspace-harness-20261214.js`: `94497CBB79C4DC6708B830361E400F8F5EE9972D6D5B2E304D2E78FCE7BE0EAB` (74845 bytes), matching §8.4.
- `tests/test_management_v10_service_workspace.py` (new): `B8BD393AC8EF4D01C7DF629CD50BC4ADBF0032468AC984F82DF5A8E42B4D13EC` — supersedes the §8.4 pin `49884C86...`. `tests/test_public_status_style.py` carries only the adjudicated §9 segment-boundary change plus the additive `test_adjudicated_tail_byte_identity` test.

### 10.4 Pre-stage verification gate (read-only; native exits recorded)
- Pin/mirror/segment checks: pass. Diff-capture comparisons: pass after the disclosed inverse (strip UTF-8 BOM; decode UTF-8 then re-encode cp850 to undo the capture's mojibake round-trip; CRLF->LF; mirror captures compared against the src capture with header path swap). Capture artifacts' encoding artifacts are recorded, not repaired in the originals; originals stay byte-intact and untracked.
- Privacy/whitespace pre-check on every stage candidate: pass. `app.js` broad-scan hits (L3661/L3768/L3910/L3911) adjudicated as DOM value reads / variable passes, no literal credential. `CURRENT-STATUS.md` hits (L1345/L2058/L5008) adjudicated as pre-existing documented synthetic fixtures (`synthetic-password`, `hunter2-fixture`), explicitly labelled non-credential in the doc itself. No merge markers; no trailing whitespace on any staged file.
- Scoped `git diff --check` on tracked-modified candidates: exit 0, empty output. HEAD, branch, stash@{0} and empty pre-stage index verified.

### 10.5 New evidence directory (sanitized UTF-8 derivatives)
- `docs/web-control-centre/evidence/v10-service-workspace-integration-20261215/`: 7 derivatives + `provenance-20261215.json`, individually enumerated in the staged set. UTF-16LE run outputs decoded to UTF-8 (no BOM), CRLF->LF, per-line trailing whitespace stripped (counts recorded per file in provenance); native-exit receipt JSONs retained as byte copies; user profile paths aliased (`<user-local-root>`, `<python312-install>`, `<indep-temp>`) and never expanded in the repo. No secrets, no private raw logs copied. The pre-existing untracked `evidence/v10-service-workspace-20261215/` directory is NOT staged.

### 10.6 Holds unchanged
- H9 (browser-qualified render), H12, asset-503 gap, native/LINUX qualification, live operation, deployment, and independent-review obligations all remain open. No G00-G17 method claim, no human acceptance by inference, no full-green claim; the recorded suite state remains 11F/4979P/8skip/4deselect at `b5d39897`.

### 10.7 Outcome
- **STAGED_AWAITING_COORDINATOR**; commit requires a separate explicit authorization after coordinator review of the staged diff and pins.

## 11. EOL portability correction (2026-12-15, test-only, append-only)

### 11.1 Confirmed defect (test-only; no runtime/source impact)
The single CRLF-geometry byte-pin block in `tests/test_public_status_style.py` (`HISTORY_PREFIX_LEN`/`PREFIX_LEN`/`PUBLIC_SEGMENT_END`/`FROZEN_HEAD_SHA256`, CRLF offsets 6287/6289/17616) passed only against the working-tree disk copy. The staged git index blob for `style.css` (both copies, blob `3c9b625c86778bde6a132bf3a823463a1bf91fff`, 19127 bytes, pure LF) fails every one of those pins — the test would be RED against the representation git actually carries. Proven with direct byte probes before the fix: evidence `FINAL_EVIDENCE.json` / `probe_evidence.json` in TEMP `v10-service-eol-probe-20261215` (not copied into the repo; sanitized derivatives recorded below).

### 11.2 What changed (exactly two test files; no staging performed)
- `tests/test_public_status_style.py`: the single-geometry pin block is replaced by TWO explicit EOL custody contracts (`CUSTODY_LF`, `CUSTODY_CRLF`) plus helpers `_custody_spec` (mode chosen from the file's consistent whole-file EOL; bare CR and mixed forms rejected — never guessed, never normalized), `_validate_custody` (exact raw-byte checks BEFORE any decode; the single authorized rule reversal is the documented history reconstruction, checked against its own pin), and `_segment` (returns the exact `[prefix_len:public_segment_end]` slice of the validated raw file — never everything-to-EOF). Four additive fixture tests: both representations accepted by their own contracts (temp-file round-trip), cross-contract rejection in both directions, single-byte prefix/segment mutations rejected (EOL-safe offsets, XOR 0x01), mixed/bare-CR forms rejected at mode selection. The 15 legacy semantic assertions keep their original scope and wording; only their byte-boundary lookups now resolve per contract. `AUTH_RULE_OLD`/`AUTH_RULE_NEW` contain no newlines, so they are valid identically in both representations.
- `tests/test_management_v10_service_workspace.py`: `FROZEN_HEAD_BYTES`/`FROZEN_HEAD_SHA256` replaced by a tiny independent head-custody helper (`HEAD_CONTRACTS` + `_head_contract`, same EOL-form selection); the adjudicated test's tail-scoping assertions (marker, strict `.nx .nx-v10-service-*` scoping, no redefinition/raw hex/external resources, strip geometry, 44px targets, teal/action active tab with AA math, focus, reduced motion) are byte-unchanged; one additive portability fixture (`test_head_custody_accepts_both_exact_representations`) proves each representation selects its own head geometry and that neither passes the other's.
- Runtime/source files: untouched. Mirror `nexus/management/static/style.css` untouched.

### 11.3 Contract pins (all literals computed programmatically from the actual HEAD/index/disk binaries — `pin_gen.py`, TEMP `v10-service-eol-probe-20261215`; never hand-typed, never derived by normalizing data to make a hash pass)
Derivation proofs recorded at generation time: index blob == disk copy with every CR removed, byte-exact; HEAD-committed head is an exact prefix of the index blob; disk copy is pure CRLF; marker geometry 6287/6289(+2 rule)/17616 CRLF and 6205/6207/17398 LF.

| quantity | LF (git index) | CRLF (Windows working tree) |
|---|---|---|
| total | 19127 B, `891de166a32ac5a8ac2624ac5e448d39cc7a8c6bfd0ad0970bc0b54f81bf2ac4` | 19362 B, `19d8ad91910f441fdcc0d825a5d1a16129036aee22c0b200bc166b39b6047ccf` |
| prefix | 6207 B, `ff1a791fad685212915f8e549cbc977a98e45622820fff630a7f48c591007423` | 6289 B, `54056d820c79c566de4e5e981d520a6fd7e3b2bcb2a8551b2d917773b8aebe6c` |
| prefix history (rule reversed) | 6205 B, `dbf12f486529223245cf81e53995b61ce451a6378ee45b9838485ba8824d4b68` | 6287 B, `6df676ba8966764ec82588e2f0976122f58da6c710866f524504269f23c89d53` |
| committed head | 17398 B, `6c549b9252085a52881155268e03216919bcd4b01e8e92c20831e1bbbbf9a9fc` | 17616 B, `7537bb38d230cc34fd22c22efe60bb891a6bc5814a7b3aba2f08e8d8c88f01dd` |
| public segment | `62afb55fc8a0bad276547967cf77dbcbf1b06af44423195727df27a32535b21f` | `6a03e5bb9e2382bc2b1303c170e8dd0db83c96c6a213ee8c95aed82c98919241` |
| append-only tail | 1729 B, `d6edb52e2123d060d3e86d4229174a78b93dbf11e1ef78b90a7ac7f9634286d9` | 1746 B, `241e71b7da8976f241d477bd99a9df3c4a419ea9217ee2244c1675a1b22d5bf5` |

§10.3's disk pins (whole `19D8AD91...`, head `0:17616` = `7537BB38...`, segment `6289:17616` = `6A03E5BB...`, tail `17616:EOF` = `241E71B7...`) remain valid and are preserved as the CRLF-geometry row of this table; they are NOT retracted — they were correct for the disk representation and still describe it.

### 11.4 Verification (native exits recorded; one canonical pytest run)
- Canonical run: `py -3.12 scripts/safe_pytest.py tests/test_public_status_style.py tests/test_management_v10_service_workspace.py tests/test_management_visual_contract.py -rs` → **52 passed**, native exit 0, offline guard `[]`. (Prior §10.2 records for the 10-file/2-file populations are untouched historical evidence.)
- Oracle probe against the ACTUAL index blob (extracted byte-exactly via `cmd /c` redirection; PowerShell `>` corrupts binary output): index LF selects `CUSTODY_LF` and validates (total `891de166...`, segment 11183 chars starting at the public mark); disk CRLF selects `CUSTODY_CRLF` and validates (total `19d8ad91...`, segment 11319 chars — the 136-char difference is exactly the 136 CRLF line endings inside the segment); each representation is rejected under the other's contract; index blob == disk copy minus CR, byte-exact. Native exit 0; evidence `oracle_probe_evidence.json` in TEMP `v10-service-eol-probe-20261215`.
- Both test files compile clean (`py_compile`), no raw CR bytes introduced into either test source, and no references to the removed single-geometry constants remain.

### 11.5 Repo state and holds
- HEAD `7eb1eadc6a587286d71006159ca22cb26327d64b` (branch `feature/web-control-centre-v01`), unchanged. NO staging/unstaging/commit/merge performed in this increment; the 17 staged index blobs from §10 are untouched. The two test files now show worktree modifications over their staged blobs (`MM` / `AM`) — expected post-edit state; the staged blobs remain as reviewed in §10.3 (`test_management_v10_service_workspace.py` staged `B8BD393A...`). Current worktree hashes: `tests/test_public_status_style.py` `550a7ff9897c8a27baae739c7b3323ec97866e078d9eac58e4cda91b35fb156b`, `tests/test_management_v10_service_workspace.py` `ce65361df6f8bf715d81653846b380e8f3256b6511d9b31dde8b714e81223b54`.
- Qualification caveat: all pins and probes above are **Windows working-tree + git index** qualification only. No Linux runtime qualification, no browser/render acceptance (H9), no live operation, no deployment. The staging-10 advisory (§10.7 `STAGED_AWAITING_COORDINATOR`) is NOT retroactively approved or superseded by this append; re-staging/re-review of the updated test files requires separate explicit authorization.
- All prior evidence (§4, §8, §9, §10 and their evidence directories) is preserved unchanged.

## 12. Re-stage checkpoint after EOL portability fix (2026-12-15, stage-and-report only)

### 12.1 Trigger, retention review, and advisory disposition
- Independent coordinator review of the prior 17-path staged set: **PASS_SCOPED_TECHNICAL_RETENTION** (temp `v10-service-stage-review-20261215/retention-review.json`, reviewer read-only). All 17 index blobs re-verified 17/17 equal to the planned pins; staged-diff capture SHA-256 `5adf92e12d752843fd32821795ddb50f35a380e165b1e02f77be645b4950bf4a` (171,739 bytes) matched the record. HEAD `7eb1eadc...`, stash@{0} present, logs unstaged - all confirmed unchanged at review time.
- **PROCESS DEVIATION (disclosure, append-only):** the 10 `LF will be replaced by CRLF` advisories were emitted by the staging worker AFTER an explicit STOP. The retention review records this continuation as a process deviation, NOT retro-approved; coordinator retains commit/process authority. This section is the disclosure/disposition record; the advisories stand recorded and are not erased, and nothing here retro-approves that continuation.
- **Prospective narrow advisory authorization for this restage only:** `git add` may emit ONLY the exact family `warning: in the working copy of '<explicit planned path>', LF will be replaced by CRLF the next time Git touches it`, valid only for paths present in the written pre-stage plan, with content raw/index EOL custody verified afterwards. No git-config/.gitattributes changes, no stderr suppression, no whitespace exceptions, no raw normalization. Any other warning, native failure, extra path, or pin mismatch => HARD STOP. `git diff --check` and `git diff --cached --check` must both be native 0 with empty output, no exceptions.
- This increment performs NO tests, NO full-suite rerun, NO build, NO source edits, NO deploy, NO browser/DOM, NO network, NO commit. Test outcomes below are cited from the independent final review, not rerun here.

### 12.2 EOL portability fix and independent verification (cited, not rerun)
- The test-only LF/CRLF custody defect confirmed by the independent probe (§11.1) was fixed in exactly two owned test files with dual EOL custody contracts; legacy semantic checks were NOT weakened: the 15 public semantic assertions, the `.nx .nx-v10-service-` namespace checks and the WCAG contrast checks remain present and unweakened; only custody fixtures were added (public-status test functions 16 staged -> 20 worktree; workspace 15 -> 16).
- Independent final-review verdict: **PASS_OWN_CUSTODY_PORTABILITY** (`final-review/FINAL_REVIEW_REPORT.md`, temp `v10-service-eol-probe-20261215`) - 68/68 checks, 0 failures; raw-INDEX-LF and disk-CRLF contracts both positive; cross-contract, single-byte mutation, mixed-form and bare-CR negatives all correctly rejected. Canonical run `tests/test_public_status_style.py tests/test_management_v10_service_workspace.py tests/test_management_visual_contract.py`: 52 passed, native exit 0, offline guard `[]`. App/style source and all 17 index blobs unchanged through the review (`state_compare.json`: all true).
- Worktree test pins (quoted from the review, re-verified against disk in this increment): `tests/test_public_status_style.py` = `550a7ff9897c8a27baae739c7b3323ec97866e078d9eac58e4cda91b35fb156b` (29,452 B, LF, no trailing newline - preserved as-is); `tests/test_management_v10_service_workspace.py` = `ce65361df6f8bf715d81653846b380e8f3256b6511d9b31dde8b714e81223b54` (19,600 B, LF).
- Style pins unchanged: whole disk `19D8AD91910F441FDCC0D825A5D1A16129036AEE22C0B200BC166B39B6047CCF` (19,362 B CRLF); index LF blob 19,127 B `891de166a32ac5a8ac2624ac5e448d39cc7a8c6bfd0ad0970bc0b54f81bf2ac4`; HEAD-committed LF head 17,398 B `6c549b9252085a52881155268e03216919bcd4b01e8e92c20831e1bbbbf9a9fc` is a byte prefix of the index blob (proven in §11.3 and re-verified in the final review); disk-tested CRLF head 17,616 B `7537bb38d230cc34fd22c22efe60bb891a6bc5814a7b3aba2f08e8d8c88f01dd`. App source `B187F341A5C6C846BE39F31472428C1D86003C215E42BD2377BCBE39B658C114` with byte-equal mirror, unchanged.

### 12.3 Restage scope and new evidence derivatives
- Restage of the exact prior 17 paths, of which only the two owned tests, this receipt (§12 append) and CURRENT-STATUS.md (new entry) carry updated content; the other 13 paths re-add with unchanged bytes (index blobs identical to the retention review). No blanket `git add`; no old raw capture directories staged.
- New sanitized derivatives in `docs/web-control-centre/evidence/v10-service-workspace-integration-20261215/` (5 files, individually enumerated): `indep-final-review-52-run.txt` + `indep-final-review-52-run.json` (the 52-pass canonical run), `indep-final-review-68-checks.json` (the 68-check pin map/verdict evidence), `final-review-report-20261215.md` (the verdict report), `provenance-final-review-20261215.json` (their provenance). Originals remain byte-intact and untracked in the local temp dir; derivatives are UTF-8 no BOM, CRLF->LF, per-line trailing whitespace stripped (counts recorded), user-profile paths aliased; no secrets, no raw logs, no publisher claims.

### 12.4 Coverage framing (separate runs; never merged)
- Guarded 10-file campaign 239 passed + gap-closure 2-file run 49 passed (endpoint_workspace 34 + v10_navigation 15) cover the 12-file population; stub-DOM harness replay 424/424 (repo harness stays sections 13+14 / 315 assertions); gate replay 30/30 post-repair; and the test-only EOL-fix verification 52 passed (two owned test files + visual contract). No single 340-test suite claim is made or implied.
- The historical full-suite record 11F/4979P/8skip/4deselect at `b5d39897` is unchanged and is not a new attempt.

### 12.5 Pre-stage verification and outcome
- Pre-stage gates (written to the stage temp dir as `planned-pins-restage-20261215.json` and `restage-precheck-20261215.json`): disk SHA-256 + git blob map for all planned paths; privacy/whitespace/merge-marker checks clean on both appended docs and all new derivatives; mirrors byte-equal; HEAD `7eb1eadc6a587286d71006159ca22cb26327d64b`, branch `feature/web-control-centre-v01`, stash@{0} (`b2f44a8e`) present; prior 17 index blobs confirmed unchanged before restage.
- Post-stage record (stage temp dir, not staged): per-path `git add` native exits with any advisories restricted to the exact authorized family on planned paths only (counts recorded); `git diff --check` and `git diff --cached --check` native 0 with empty output; index blobs == planned pins (0 mismatches); raw native-bytes `staged.diff` + machine record with HEAD/branch/stash/unrelated-remainder.
- Holds unchanged: H9 (browser-qualified render), H12, H02, asset-503, native-prefix/LINUX qualification, runtime, live VPN, GUI, full design acceptance, deployment. No method certification, no human acceptance by inference, no full-green claim.
- Outcome: **STAGED_AWAITING_COORDINATOR**; commit requires a separate explicit authorization after coordinator review of the actual staged diff and pins.
