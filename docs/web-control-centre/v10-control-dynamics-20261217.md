# V10 control dynamics — local UI refinement receipt (2026-12-17)

Public-safe receipt for the local, uncommitted UI refinement working tree measured against HEAD
`7eaf9800ddf0ab191f28d9f5202b14b011dde733` on `feature/web-control-centre-v01`. No commit, no push,
no merge, no network, no deployment. This is a development receipt, not acceptance.

Evidence: private offline evidence set (session TEMP scratch, outside the repository):
`journeys/EVIDENCE-MANIFEST.txt`, `offline/RECEIPT.md`, `offline/isolated/g3-isolated-summary.txt`.
Full paths, raw stdout/stderr, exit files and per-run hashes are recorded there; this document
restates only public-safe facts and counts. No user-directory paths or private data are reproduced
here.

## 1. Changed scope (working tree vs HEAD)

Scoped refinement, 9 files (raw-byte diff recorded in evidence: 565 insertions / 91 deletions):

- `src/nexus/management/static/app.js`, `index.html`, `style.css` plus byte-identical
  `nexus/management/static/` mirrors (mirror equality re-verified after all runs).
- `scripts/management_composition_browser.py`, `scripts/management_ux_stage02_review_browser.py`
  (selector scoping updated to the new card-identity and card-local copy-status structure).
- `tests/test_management_option_b_scope.py` (+2 markup-ready tests, listed in §3).

Harness-document changes (test-only, no production effect):

- `docs/web-control-centre/option-b-workspace-harness-20261214.js`: +1057 lines vs HEAD,
  insertion-only single hunk (pre-existing sections 17/18 plus the session's three blocks: 18a
  Escape-dispatch fix, 17h2 dirty-draft incomplete-refresh probe, 18f2 Review focus-handoff probe).
  Sections 1–16 prefix and summary tail byte-identical to HEAD; pre-edit state reconstructed
  byte-exactly (SHA-verified) proving the session changed exactly three blocks.
- `docs/web-control-centre/option-b-workspace-repair-harness-20261214.js`: +27 lines, 4 hunks, all
  inside the F2 region (fixture correction, §4).

Not touched by this slice: runtime/config files, `nexus_debug.log`/`nexus_info.log` (pre-existing
working-tree noise), all other repo content. Repo state before/after the offline runs is recorded
identical in evidence; no staging or commits were made.

## 2. UX decisions (bounded slice)

1. **Quick-switch disclosure.** The object rail now lives inside a native
   `<details id="workspace-shortcuts">` ("Quick switch"), closed at rest. The disclosure is
   session-bound (closes on sign-out); any usable rail entry closes it; disabled/blocked entries
   stay inert via `dataset.blocked` markers and never close it.
2. **Focus safety.** Focus is never restored into the rail while the disclosure is closed (a
   closed rail is hidden). The grid name button a selection started from is tracked as the focus
   origin; it is cleared for non-grid selections and on sign-out, so no stale origin survives.
3. **Search affordances.** Clear-search button (`#service-search-clear`) appears only for an
   active query; search placeholder states the matchable fields ("Name, port or exact endpoint
   ID"); toolbar/column-header ids (`#service-toolbar`, `#service-columns`) are markup-ready.
4. **Display-unit coherence.** Toolbar and column headers hide with the grid under an active
   scoped selection; the column header also hides when the rendered grid holds no record.
5. **Blocker explanations.** The scoped overview emits one paragraph per distinct reason; the
   same blocker across the three actions no longer duplicates its explanation.
6. **Header trim.** Redundant "Local management" header text and the Control subtitle removed;
   sign-out actions on their own row.
7. **Service identity and copy scoping.** Card name renders in a scoped identity unit
   (`.nx-v10-service-identity`/`.nx-v10-service-name`); copy-action feedback is the card-local
   `p[role=status]`, with the global `#message` captured before the action and required to remain
   untouched by the copy outcome.
8. **CSS is additive-only.** The normalized HEAD `style.css` is an exact prefix of the candidate
   in both trees (35071 → 36578 chars). New rules use canonical tokens only (44px control token on
   the summary, token gaps, no overlay rail, narrow-width rail scroll). Source intent only — no
   rendered claim (H9 held, §6).

## 3. Offline verification — before/after, exact populations, guards

Environment: Python 3.12.10 (`-B -P`, `PYTHONIOENCODING=utf-8`), Node v24.22.3, guard
`scripts/safe_pytest.py`. Candidate = live worktree; HEAD comparator = immutable git-archive
allowlist copy (538 files, set-equal to the allowlist; evidence pins intact).

- **Guard:** `--check-guard` EXIT=0 in all four trees (parent candidate/HEAD, isolated
  candidate/HEAD): "asyncio internal socketpair allowed; application bind/connect/DNS/process
  blocked before execution". Offline-guard blocked events: `[]` in every run.
- **Group 1** (11 files: v10 control collection, service workspace, navigation, navigation header,
  endpoint editor, providers, option-B scope, option-B workspace, composition, visual contract,
  public status style): candidate **193 passed, EXIT=0**; HEAD **191 passed, EXIT=0**. Delta = the
  two candidate-only passing tests `test_collection_search_and_toolbar_ids_are_markup_ready` and
  `test_workspace_shortcuts_is_a_native_details_wrap_of_the_object_rail`. No regressions.
- **Group 2** (9 files: status workspace, workspace, library workspace, endpoint workspace,
  conflict workspace, option-B providers, UX projection, stage02 review, stage02 capacity
  counterexamples): **301 passed, EXIT=0** in both trees; identical.
- **Group 3** (a02 projection, batch composition): **10 failed / 46 passed, EXIT=1** in both
  trees. Failed node IDs identical by name in every comparison (see §5).
- **Isolated clean-tree G3 re-run** (evidence-gap closure): clean HEAD archive vs clean candidate
  overlay (538 files each; the three static files copied over both src and mirror, 6/6 hash-equal
  to the worktree). Same 10 failed / 46 passed, EXIT=1, identical node IDs. The overlay changed
  nothing in G3.
- **Invariants (`verify_invariants.py`): 11/11 PASS.** CSS HEAD-prefix additive-only in both
  trees; static mirrors byte-identical (app.js 254734 / index.html 41857 / style.css 37023
  bytes); protected functions unchanged HEAD vs candidate (brace-extracted, normalized):
  `requestControl` sha256 `f6706f5c87a2803f…` len 2434, `servicePresentations` `53ec8eb44ebb43f3…`
  len 4436, `controlBlocker` `08b6ebbc99439e83…` len 1159 — identical pairs.
- **Whitespace:** `git diff --check` EXIT=0 for both scoped diffs (autocrlf LF→CRLF advisories
  only; no files modified by the runs).
- Working blob ids (recorded, mirror-equal where applicable): app.js
  `9c9e20c39effe109577ac008068cdd74d2ebb0be`, index.html `912acffd00a1018f21e6dad7583e1c6d83df8ed5`,
  style.css `694fa59a6b485d4c6444286a0f3a56114f2341fc`, option-B scope tests
  `961310b8419e72f590a91167ab16d485470e1b51`, repair harness `c45cb3c4e377bac7e0860f8e58321cf8cdd30fa4`.
  SHA256: app.js `1C71F524985A938E4E59FF82D58453CD23B6CB20D1F753A819C08396A5EF81AB` (unchanged
  through the harness session); workspace harness `89ABC9F43CA3747B2F535D77F3293419F03FCB77D16D6C0D1CA70793013FB76D`
  (2786 lines, LF-only, `node --check` pass).

## 4. Node harness results (all runs, node v24.22.3)

Option-B family (candidate worktree):

- `option-b-providers-harness`, `-marker-owner-harness`, `-repair-harness`, `-residual-harness`,
  `option-b-scope-harness`: **EXIT=0** each (5/5).
- `option-b-workspace-repair-harness` (before fixture correction): **28/30, EXIT=1** — failures
  F2-b (focus not restored to the rebuilt chip) and F2-d (removed rail identity fell back to
  Overview instead of staying out of `<body>`). Attribution probe: same harness against the HEAD
  archive-copy app.js = **30/30, EXIT=0**, attributing the failures to the candidate rail focus
  path (not repaired at that point, per directive).

F2 fixture correction (harness-only, F2 region; original F2 assertions preserved verbatim):

- Root cause confirmed as a fixture gap: the stub DOM defaults `workspace-shortcuts.open=false`
  while the real markup wraps the rail in `<details>`; the production gate
  `if (focusKey && workspace-shortcuts.open)` correctly skips focus restoration into a hidden rail.
- Edits: open the disclosure before the beta-chip focus; two new positive legs (F2-a2 disclosure
  survives the rebuild refresh; F2-c2 still open before the alpha leg); one new negative
  counterexample (F2-g/F2-h: closed disclosure + direct `renderObjectRail()` ⇒ focus must never
  land in the hidden rail).
- After: **35/35, EXIT=0** (was 28/30); `node --check` EXIT=0; scoped diff 3424 bytes, 4 hunks,
  all F2-region; `git diff --check` EXIT=0.
- **Mutation probe** (scratch-only copy of candidate app.js with the open-gate removed):
  **34/35, EXIT=1** with exactly `FAIL F2-h` — the new negative assertion discriminates and is
  not vacuous.
- **Stale `--prefix` gap (retained, not repaired):** the frozen `PREFIX_EDITS` baseline is stale
  versus both trees — pre-edit `--prefix` runs EXIT=2 ("reconstruction failed: edit 1 post-repair
  text not found") on the candidate app.js AND on the HEAD archive-copy app.js (2 runs recorded).
  Frozen code was not changeable under the directive; non-prefix mode is unaffected.

Workspace harness (`option-b-workspace-harness-20261214.js`), three runs:

- Preflight (pre-edit): **698/699, EXIT=1** — sole failure "18a: Escape leaves focus on the
  summary".
- RED (edited harness vs byte-exact `git show HEAD:` app.js extraction): **656/755, EXIT=1**
  (99 failures), including the new probes (17h2 config-fail/rev-2, 18a Escape family, 18f2 scoped
  binding) — the probes bind real behavior.
- Candidate (edited harness vs working-tree app.js): **755/755, EXIT=0**. Assertion delta
  699 → 755 (+56).

## 5. Historical failures unchanged by ID; membership excess

The G3 failed set is the retained historical set — identical node IDs in all four comparisons
(isolated-head vs parent-head, isolated-cand vs parent-cand, isolated-head vs isolated-cand):

- `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]`,
  `[index.html]`, `[style.css]`
- `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]`,
  `[parent-index.html]`, `[parent-style.css]`, `[batch-app.js]`, `[batch-index.html]`,
  `[batch-style.css]`
- `tests/test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`

The a02 reason (clean trees): current static file content no longer matches the frozen
a02-integration-v1 projection — pre-existing at HEAD; no pin changed, no refreeze. The live-tree
run additionally showed `__pycache__`/provider-setup pollution; the clean archive base removes
that noise.

Membership oracle (frozen construction reproduced exactly; all pins verified, no refreeze):
**expected 94, actual 114, excess 20, missing 0 — identical for clean HEAD and clean candidate.**
The excess 20 are tracked source files committed after the frozen `ui-i-composition-v1` snapshot
(the eleven `src/nexus/management/*` modules and the nine `src/nexus/providers/*` members), all
present in the git-archive base — not caches, not candidate dirt. Content-level note recorded for
review (not reached by the failing assert): merged static hash deltas = 3 in both trees; the
frozen proof's merged hashes predate both later HEAD static evolution and the candidate changes.

## 6. Approach validation — frontier and cost (actual counts, no inferred time)

Per `APPROACH-VALIDATION-20261204.md` (bounded trial; proxy counts only — no time/token telemetry
exists, so G12 remains HOLD and no efficiency claim is made).

Frontier actions executed for this increment (ordered): recover state/HEAD identity → scoped UI
edits with mirror parity → preflight baseline (698/699) → RED vs HEAD app.js (656/755) →
candidate run (755/755) → group regression G1–G3 candidate vs HEAD archive → isolated clean-tree
G3 evidence-gap closure → F2 fixture correction + mutation probe → invariant verification → this
receipt. Rejected alternatives: pin refreeze (would erase the stale-pin evidence), full-suite run
(populations exactly as directed), browser runs (H9 held).

Actual run counts for the increment:

- pytest group runs: 8 (G1/G2/G3 × 2 parent trees, G3 × 2 isolated trees) plus collect-only runs.
- Guard checks: 4 (all EXIT=0). Node harness runs: 14 (5 option-B + workspace-repair + head
  attribution probe + F2 corrected + F2 mutation + 2 F2 `--prefix` baselines + workspace-harness
  preflight/RED/candidate). Invariant run: 1 (11 checks). Membership diagnoses: 2 (head/cand).
- Product/validation/custody delta: +2 passing scope tests; +56 harness assertions; 0 production
  regressions in the measured populations; custody deltas (blob ids, SHAs, status readbacks)
  recorded in evidence.

## 7. Holds (all remain open; nothing closed by inference)

- **H9 / installed-app replay:** no browser, no DOM engine, no rendered qualification anywhere in
  this receipt. **Browser and installed-app results are NOT claimed; a separate section will be
  added in a later increment.**
- **H12 stale pins:** the 10 FAILED G3 nodes remain the known stale-pin set; frozen a02/composition
  proofs are stale versus both HEAD and candidate; no refreeze, no repair claimed.
- **`--prefix` RED mode:** remains broken (frozen `PREFIX_EDITS` edit 1 stale vs both trees);
  frozen code untouched.
- **Deployment:** held; no provisioning, live operation or release publication.
- **Native method authority:** unresolved; no G00–G17 method certification (G00/G17 HOLD).
- **Human acceptance:** not inferred; required installed/full, accessibility and human gates
  remain separate and open.

## 8. Browser renderer comparison — RUN (2026-12-18); installed-app qualification still held

Completed 2026-12-18 as a separate increment. Environment: Chrome 158 headless (new headless via
CDP), isolated user-data profiles under the local temp evidence root; shipped CSP and shipped
static bundle served from a local loopback fixture with synthetic data only (no real user or
endpoint data). Two builds compared: the feature-branch candidate and the HEAD baseline
(`7eaf9800`). Scenario scripts and raw outputs (JSON results, request logs, 21 screenshots) are
under the local evidence root `renderer-test/`; as with the other evidence citations in this
receipt, only public-safe facts are restated here.

- **Phase A — responsive overflow:** at 320, 360, 768 and 1440 CSS-px viewports, both candidate
  and HEAD produced no horizontal overflow (document `scrollWidth` <= viewport width; no
  overflowing elements). **PASS both sides.**
- **Phase B — Quick switch + ambiguous chips:** at all four widths the Quick-switch `<details>`
  opened with internal scrolling at narrow widths; disabled ambiguous 9005 chips were not
  clickable (hit tests); Escape closed the disclosure and restored focus to the Quick-switch
  summary at all widths. **PASS.**
- **Phases C/D — focus journeys:** Clear-search restored focus exactly; Back-from-grid restored
  focus to the exact enabled name button (e.g. `saved|svc-beta`); Activity "Review service
  controls" focused grid Configure for saved services, scoped Configure for filtered-out
  services, and retained Stop for runtime-only services. Every journey passed with **zero new
  app HTTP requests** (the one extra request observed in a log was an `icons.svg` no-store
  re-fetch by the test harness, not an app action). **PASS.**

Caveats (recorded honestly; no claim beyond the measured DOM evidence):

1. **Enter-on-summary not exercised:** the CDP driver cannot synthesise a trusted Enter keydown
   on the summary; Space and click were used instead. H9 keyboard qualification therefore remains
   partial.
2. **No visual-acceptance claim:** findings rest on DOM metrics and hit tests; screenshots were
   captured but not visually inspected.
3. **Chrome 158 quirk (accounted for):** content inside a closed `<details>` (slot-assigned) still
   reports layout rects but is not painted, not hit-testable, and adds no overflow; the Phase A
   overflow results account for this.
4. **Installed-app scope:** H9 installed signed-in responsive/keyboard/AT/200%-zoom qualification
   is still open; this section covers the shipped-bundle fixture comparison only.
5. **Pre-existing staleness (no new failure):** the option-B repair harness `--prefix` RED mode
   fails identically on HEAD and candidate ("reconstruction failed: edit 1 post-repair text not
   found") — the frozen-baseline staleness documented in §4 and retained in §7; frozen code
   untouched.

Installed-app replay, accessibility and human acceptance gates remain open per §7; nothing in
this section closes them.