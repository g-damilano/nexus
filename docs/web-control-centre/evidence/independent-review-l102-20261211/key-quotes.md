# L102 key quotes (exact, with locators)

Pinned HEAD 72109a9e5da268b80b48148362444f7c30247ab2.
PLAN = docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md (blob 4f13e1666a844688f8e134760b332e23b5260a91)
REGISTER = docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json (blob 6b812c13489d1c89b3548cbafd7c47d0bcaa5189)

## Plan stage exit lines (stage structure, Q1)

- PLAN line 46 (§4, stage 00): "Exit: B00/B01 pass for recovered scope, or explicit blocker. No unrelated refactor."
- PLAN line 66 (§5, stage 01): "Exit: S01–S07, preserved control/browser/diagnostic tests. No false availability, hidden cleanup, unexpected mutation or unsafe action. Do not proceed to card redesign until state/action contract qualified."
- PLAN line 77 (§6, stage 02): "Exit: C01–C03 and existing visual, account, control and compatibility suites. No regressions, no fabricated data. Require improved information hierarchy and reduced irrelevant exposed content on paired tasks, not a subjective \"looks better\"."
- PLAN line 88 (§7, stage 03): "Exit: E01–E04, smoke/editor, profile import and control compatibility; actual saved config roundtrip, no runtime action from view transitions/save, exact retained draft."
- PLAN line 100 (§8, stage 04): "Exit: P01–P06, existing profile/editor/account/control tests. No lost or widened IDs, no readiness inflation. Validate actual HTTP payload and persisted bytes, not only checkbox CSS."
- PLAN line 111 (§9, stage 05): "Exit: R01–R07; all existing configuration/HTTP/security tests plus browser cases. Zero silent draft loss within authorized scope; zero unreviewed mutation, zero hidden retry, no lost unrelated fields. This is mandatory P0; do not call focused editor complete with cancel/reopen as the only conflict path."
- PLAN line 122 (§10, stage 06): "Exit: L01–L03; existing accounts, credential onboarding and import browser/security tests. Batch capability and optional name schema explicitly pending until independently qualified. Draft exactness and no secret leakage critical."
- PLAN line 133 (§11, stage 07): "Exit: D01–D04, existing diagnostics/history/archive custody and process-recovery tests. Full log implementation remains HOLD if backend unavailable; UI honesty is not delivery of logs."
- PLAN line 142 (§12, stage 08): "Exit: H01–H02 only in verified scope. Live/platform/product gate remains HOLD until actual execution. No production deployment/release authorized here."
- PLAN §13 (stage 09) has NO explicit "Exit: Q01–Q03" line. Its gating language: line 148: "Required all applicable critical IDs in register PASS in actual named scope, zero new critical failures/regressions, every previously identified P0 defect independently corrected, no silent exclusions." and "Unresolved native authority and whole-product gates remain explicit."; line 150: "No human usability claim from automated replay; obtain user review of actual interface before claiming human acceptance."

## Register currency rule and scope line (Q2)

- REGISTER line 8: "Every PASS_SCOPED below belongs only to its linked historical execution cohort, never automatically to this or a future HEAD. Old observed/closure pending text is retained; append-only publication/current-disposition records qualify it."
- REGISTER line 60: "Acceptance obligations with scoped stage00–06 execution records. PASS_SCOPED identifies named actual installed/test evidence, not human acceptance or full-product closure. Historical producer observations/failures/HOLDs remain recorded; current disposition is the linked execution_record. Promotion requires exact source/default-index publication. Stage06 L03 and stages07–09 remain NOT_RUN/HOLD. All cases critical to their stated scope."
  - Note: the "stages07–09 remain NOT_RUN/HOLD" phrasing coexists with requirements D01/D03/D04 status PASS_SCOPED; the line-8 rule makes append-only current-disposition records (UX-07-INTEGRATED-20261203 case_disposition, lines 94–99) the qualifiers. See receipt Q2/Q4 advisories.

## L03 — stage 06 HOLD (Q1 exit match, Q4 consistency)

- REGISTER line 48 (currentness per_case): disposition "hold"; audit: "A08 corrected 20261209: bounded L03 critical acceptance U01-U08 PASS_SCOPED on owner 24f271ea and batch UI selectively integrated at f6bf7577 supersede 'batch remains unimplemented'; requalification against current HEAD UI bytes pending"
- REGISTER lines 830–849 (L03 requirement): status "HOLD"; execution_history (line 845) includes: "Automated batch-import replay at pinned HEAD 101638e6: 5 failed / 170 passed / 1 warning, exit 1, failures are pre-existing stale pins in test_management_batch_composition.py (finding, not regression); U01-U08 are installed-app/browser cases NOT_REPLAYABLE_AT_HEAD without an authorized running target. Disposition: HOLD with refreshed pins; browser/installed-app requalification requires separate authorization."
- REGISTER L03 observed: "...entry remains HOLD pending requalification against current HEAD UI bytes and a separate evidence-grounded proposal." (via currentness line 48 and requirement observed field).

## D02 — stage 07 HOLD (Q1 exit match, Q4 consistency)

- REGISTER line 50 (currentness per_case): disposition "hold"; audit: "A03/A07; honest log absence does not deliver logs; LOG-R source integration PASS_SCOPED 20261204 is source-only, not full D02 logs"
- REGISTER D02 requirement (lines 869–889): status "HOLD"; current_disposition: "Honest normal/Advanced disclosure independently and parent-installed qualified; full logging/filter/export remains unimplemented HOLD/A07. LOG-R runtime retry source integration (2026-12-04, PASS_SCOPED) is source-only - explicitly not full D02 logs - with remote readback pending."
- REGISTER D02 observed (tail): "Full authenticated bounded redacted logs/filter/export delivery, assistive/keyboard/zoom and independent final qualification remain HOLD."
- REGISTER line 217 (UX-07-PRODUCER-FINAL-CANDIDATE2 closure): "LOCAL_ONLY producer handoff ready; D01-D04 stage statuses remain HOLD pending independent/parent scoped qualification. No new feature blocker from NOT_RUN and no stage/full-log acceptance inferred."
- REGISTER lines 95–98 (UX-07-INTEGRATED-20261203 case_disposition): "D01": "PASS_SCOPED canonical2 freshness/generation/discrete observations; producer process evidence explicitly separate"; "D02": "HOLD full logs; PASS_SCOPED normal/Advanced and honest unavailability disclosure only"; "D03"/"D04": PASS_SCOPED.

## H01/H02/Q01–Q03 — genuinely NOT_RUN (Q3)

- REGISTER H01 (lines 928–941): status "NOT_RUN"; NO execution_record, NO execution_history. Oracle: "Actual usable authenticated management without unsafe exposure, no runtime start or token leakage. Hold unavailable platform."
- REGISTER H02 (lines 942–955): status "NOT_RUN"; NO execution_record, NO execution_history. Oracle: "Actual qualified target and recovery/persistence, no unintended user-data loss or unsupported platform claim."
- REGISTER Q01 (lines 956–986): status "NOT_RUN"; NO execution_record, NO execution_history.
- REGISTER Q02 (lines 987–1005): status "NOT_RUN"; NO execution_record, NO execution_history.
- REGISTER Q03 (lines 1006–1026): status "NOT_RUN"; NO execution_record, NO execution_history. Scenario: "Paired NO_CHANGE vs candidate on identical operator tasks; human review of actual UI." Oracle: "Observed task completion, decisions, time/actions, recovery and no harmful outcomes; no synthetic human acceptance claim."
- REGISTER lines 53–57 (currentness per_case): H01 "not_run" — "A06; narrower management/IO scopes do not qualify ordinary installation"; H02 "not_run" — "A06; complete applicable recovery/update journey pending"; Q01 "not_run" — "A09; frozen final full/installed/critical-case qualification pending, narrower prior suites retained"; Q02 "not_run" — "A10; full human/assistive/end-to-end acceptance pending"; Q03 "not_run" — "A10; paired task outcomes and human review are not historical suite totals".
- PLAN line 137 (§12 platform-authority blocker): "Current round22 preflight is a real blocker: no running authorized Linux/container target; no permission to start unrelated stopped Podman/WSL machine. Do not start/create infrastructure or change host permissions without explicit authority." (exact text verified against PLAN line 137 at pinned HEAD).

## D01/D03/D04 status-field vs retained HOLD language (Q2/Q4 nuance)

- REGISTER D01 (line 850) status "PASS_SCOPED", execution_record UX-07-PRODUCER-FINAL-CANDIDATE2; observed tail: "Full independent/parent qualification remains HOLD."
- REGISTER D03 (line 890) status "PASS_SCOPED"; observed tail: "Foreign backup/expired-preview browser focus and final independent/integration scope remain HOLD."
- REGISTER D04 (line 908) status "PASS_SCOPED"; observed tail: "Broader expiry/foreign/retained-Stop/accessibility and independent/parent qualification remain HOLD."
- REGISTER lines 49/51/52 (currentness per_case): D01/D03/D04 disposition "hold" with "PASS_SCOPED (named historical scope); full independent/parent/live qualification pending" style audits.

## L01/L02 observed tails (Q2 nuance)

- REGISTER L01 (line 792) status "PASS_SCOPED"; observed tail: "...independent final/parent full/Docker/zoom remain HOLD."
- REGISTER L02 (line 811) status "PASS_SCOPED"; observed tail: "...final independent/integration acceptance HOLD."
