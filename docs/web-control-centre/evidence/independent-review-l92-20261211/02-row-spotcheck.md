# L92 evidence 02 — per-requirement row spot-check (memo §3 vs register/ledger at pin)

Method: register blob 6b812c13… is identical at 43cee469, 0fefb182, 195ef60d and HEAD
(evidence 00 §1), so reading the working-tree register == reading it as of the memo pin.
9 rows of memo §3 checked (>= 8 required). "Match" = status field, per_case disposition/audit
text, cohort pins and links all agree with the register/ledger as verified.

| # | Memo §3 row | Memo claim | Register/ledger actual (verified) | Match |
|---|---|---|---|---|
| 1 | H01 | register NOT_RUN; per_case not_run A06; L52c (6a298389) qualified nothing; stays NOT_RUN | status NOT_RUN; per_case L53 not_run A06; 6a298389 subject "no H01 closure" | YES |
| 2 | H02 | register NOT_RUN; per_case not_run A06; L60 7 steps PASS at e17721d8, input-only, register untouched; orchestrator weighs scoped PASS vs NOT_RUN | status NOT_RUN; per_case L54 not_run A06; 2514237e subject verbatim-matches (v2 pinned e17721d8, excludes later 838163b8, register untouched); uninstall-path question present verbatim in L60 receipt | YES |
| 3 | Q01 | register NOT_RUN; per_case not_run A09 "frozen final … pending"; L55 run@4fa73187 + L58 run@3922ed75 totals 7F/3850P/8S/4D; population grew (+71/+42/+28) after 3922ed75 | status NOT_RUN; per_case L55 verbatim; e17721d8/4ff95bae subjects match; ancestry 3922ed75 -> d1fa5461/3f4c643b/4b50f056 all 0 | YES |
| 4 | Q02 | register NOT_RUN; per_case not_run A10 "full human/assistive/end-to-end acceptance pending"; L66 rendered-UI input, dispositions orchestrator territory | status NOT_RUN; per_case L56 verbatim; 6a174d2e subject "register untouched" | YES |
| 5 | Q03 | register NOT_RUN; per_case not_run A10; paired task outcomes + human review; ledger §2a "Q03 remains human-owner review" | status NOT_RUN; per_case L57 verbatim; ledger line 78 verbatim | YES |
| 6 | L03 | register HOLD; per_case hold, "requalification against current HEAD UI bytes pending"; UI bytes changed 29962→29976→30020; L45c in flight | status HOLD; per_case L48 hold + audit verbatim; byte arithmetic exact (evidence 00 §4) | YES |
| 7 | D02 | register HOLD; per_case hold A03/A07 "honest log absence does not deliver logs"; L61 adds no-log-endpoint exposure fact | status HOLD; per_case L50 verbatim | YES |
| 8 | H11 (ledger gate) | HOLD D01–D04 incl. D02; two-axis note: status-field D01/D03/D04 PASS_SCOPED vs per_case hold, not divergence | ledger line 59 verbatim; register tally implies D01/D03/D04 status PASS_SCOPED (only L03/D02 HOLD); per_case L49–52 hold | YES |
| 9 | H10 (ledger gate) | register H01/H02/Q01–Q03 NOT_RUN set; §2a partially runnable; H02/Q01/Q02 disposition orchestrator, H01/Q03 unchanged | ledger line 58 + §2a line 78 verbatim-consistent | YES |

Header claims also checked: 41 requirements, 34 PASS_SCOPED / 2 HOLD (L03, D02) / 5 NOT_RUN
(H01, H02, Q01, Q02, Q03) — exact (tally + occurrence counts 54/5/27 match evidence 04).
Ledger-gate rows H4/H7/H12/H14/H17 additionally cross-checked against ledger §2/§2a
(evidence 00 §6) — all consistent. No row misstates status, cohort, or link.
