# L102 independent derivation of the stage table

Lane L102 (VALIDATE), 2026-12-11. Read-only audit at pinned HEAD
72109a9e5da268b80b48148362444f7c30247ab2 (matches the expected pin >= 72109a9e).

Sources (worktree blobs verified identical to HEAD blobs):
- docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md (blob 4f13e1666a844688f8e134760b332e23b5260a91)
- docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json (blob 6b812c13489d1c89b3548cbafd7c47d0bcaa5189)

Method: each of the register's 41 `requirements[]` entries was parsed read-only;
the per-requirement `status` field and `stage` field were extracted (see
requirement-status-extraction.tsv) and rolled up per stage. No register content
was trusted from the orchestrator's asserted table; the table below is derived
solely from the register JSON and the plan's stage sections.

## Derived stage table (from register `requirements[].status`)

| Stage | Plan section / title | IDs | Register statuses | Derived stage state | Asserted state | Match |
| --- | --- | --- | --- | --- | --- | --- |
| 00 | §4 Stage 00 — freeze and reproduce | B00, B01 | PASS_SCOPED x2 | DONE 2/2 | DONE 2/2 | YES |
| 01 | §5 Stage 01 — service-state and action projection | S01–S07 | PASS_SCOPED x7 | DONE 7/7 | DONE 7/7 | YES |
| 02 | §6 Stage 02 — executive composition | C01–C03 | PASS_SCOPED x3 | DONE 3/3 | DONE 3/3 | YES |
| 03 | §7 Stage 03 — focused configuration workspace | E01–E04 | PASS_SCOPED x4 | DONE 4/4 | DONE 4/4 | YES |
| 04 | §8 Stage 04 — endpoint selection | P01–P06 | PASS_SCOPED x6 | DONE 6/6 | DONE 6/6 | YES |
| 05 | §9 Stage 05 — conflict and uncertain-save recovery | R01–R07 | PASS_SCOPED x7 | DONE 7/7 | DONE 7/7 | YES |
| 06 | §10 Stage 06 — contextual library and account workflows | L01–L03 | L01 PASS_SCOPED, L02 PASS_SCOPED, L03 HOLD | PARTIAL 2/3 — L03 HOLD | PARTIAL 2/3 — L03 HOLD | YES |
| 07 | §11 Stage 07 — service status, advanced and recovery | D01–D04 | D01 PASS_SCOPED, D02 HOLD, D03 PASS_SCOPED, D04 PASS_SCOPED | PARTIAL 3/4 — D02 HOLD | PARTIAL 3/4 — D02 HOLD | YES |
| 08 | §12 Stage 08 — deployment and protected first access | H01, H02 | NOT_RUN x2 | NOT_RUN 0/2 | NOT_RUN 0/2 | YES |
| 09 | §13 Stage 09 — integrated qualification and closure | Q01–Q03 | NOT_RUN x3 | NOT_RUN 0/3 | NOT_RUN 0/3 | YES |

Totals (derived): PASS_SCOPED = 2+7+3+4+6+7+2+3 = 34; HOLD = {L03, D02} = 2;
NOT_RUN = {H01, H02, Q01, Q02, Q03} = 5. Grand total 41 = register requirement
count. Asserted totals 34/2/5 with HOLD exactly {L03, D02} and NOT_RUN exactly
{H01, H02, Q01, Q02, Q03}: CONFIRMED by independent derivation.

## Plan-side membership checks

- Plan defines exactly ten stages (00–09, sections §4–§13); the asserted table
  contains all ten. No stage defined by the plan is omitted; the register uses
  only stage values "00".."09" (no stage the table omits).
- Exit-line ID membership in the plan matches the register `stage` fields:
  §4 "Exit: B00/B01", §5 "Exit: S01–S07", §6 "Exit: C01–C03", §7 "Exit: E01–E04",
  §8 "Exit: P01–P06", §9 "Exit: R01–R07", §10 "Exit: L01–L03", §11 "Exit: D01–D04",
  §12 "Exit: H01–H02 only in verified scope". No ID is assigned by the table to a
  stage other than the one the plan/register assign.
- Nuance: §13 (stage 09) has no explicit "Exit: Q01–Q03" line; the Q-ID→stage-09
  membership is established by the register `stage` field ("09" on Q01/Q02/Q03,
  lines 956/988/1007) plus §13's acceptance-order language ("Required all
  applicable critical IDs in register PASS in actual named scope"). The table's
  attribution is consistent, though plan-side it rests on register membership
  rather than an exit line.

## Currency caveat (register line 8 rule)

Register line 8: "Every PASS_SCOPED below belongs only to its linked historical
execution cohort, never automatically to this or a future HEAD." The derived
"DONE" labels are therefore status-field derivations scoped to named historical
cohorts. Carry-forward-to-current-HEAD pending is recorded for S07/C01/C03
(per_case disposition "reopened_composition", register lines 25–28) and
E01/E04/P05/L02 ("usability_followup", A02 audit). D01/D03/D04 observed text
retains "Full independent/parent qualification remains HOLD" style language.
The asserted table does not misstate the status derivation; its "DONE" framing
must be read with these cohort qualifiers (see receipt, Q2 advisory).
