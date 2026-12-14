# Requirement–NOW reconciliation — 2026-12-14 (docs-only)

Purpose: reconcile requested requirements/NOW against actual repository state at current HEAD — a
currentness reconciliation only, not terminal/completion/acceptance/certification/deployment
authority. This lane ran no tests and made no source/test/register edits. Citations are plain paths
and immutable commit/blob IDs only; no private source, raw logs or credentials reproduced.

## 1. Identity and currentness baseline

- HEAD verified `0ca1637ca510d0dfc1c8d67ebe8ffbed7e272879` ("integrated Option B replay"), docs-only
  (7 paths, all under `docs/web-control-centre/`), parent `454981460c59b704e1563e039a849065f0b63ba2`.
  An earlier explorer typo `0ca1677` is wrong; the correct ID is `0ca1637c…`.
- Latest recorded full replay (`integrated-option-b-45498146-replay-20261214.md`): at source commit
  `45498146` — **10 failed / 4774 passed / 8 skipped / 4 deselected**, 4796 collected, native exit 1,
  guard `[]`. Failed set exactly equals the 10-node AMBIGUOUS-H12 baseline by node-id
  (`evidence/integrated-option-b-45498146-replay-20261214/failed-nodeids.txt`); 0 new, 0 gone.
- Requested-vs-actual subject mismatch, recorded without amend: requested commit subject
  "docs(validation): record integrated Option B replay"; actual HEAD subject is exactly
  "integrated Option B replay" (verified `git log -1 --format=%s`). The mismatch is in the subject
  text only — not a source/doc commit distinction — and no amend was made.
- Stale claim corrected: `BLOCKER-REPORT-20261211.md` 29–32 ("latest replay 7F/4009P at `d27acafb`",
  "seven AMBIGUOUS") superseded — the family stands at 10 nodes (7 sealed-pin + 3 style.css drift);
  delta attributed in receipt §4.
- Working tree (lanes actively writing): 18 untracked paths — 22 parked native-replace files
  (unchanged), local-transport lane files + `evidence/provider-local-transport-independent-20261214/`
  (3 files, re-test in progress), runner contract file, this report — plus `stash@{0}` (WIP on `b2f44a8e`).
  Nothing parked or lane-owned was touched by this lane.

## 2. Active lanes and dispatch snapshot — observed counts, not "always 5"

| Lane | Files (verified custody) | State |
|---|---|---|
| Local transport BUILD | `src/nexus/providers/local_transport.py` + mirror `nexus/providers/local_transport.py` (blob-identical `92d1f2be…`), `tests/test_provider_local_transport.py`, receipt `provider-local-transport-receipt-20261214.md` + evidence dir (2 files); an independent re-test evidence dir (3 files) appeared mid-session | Receipt: DONE at slice level (inert injectable transport for existing `InactiveAcquisition` consumer; 99 passed = 21 new + 78 pre-existing, guard `[]`); uncommitted; books expected 94-member-closure drift as held. Not judged/duplicated here. |
| Runner contract (disjoint) | `provider-sample-runner-contract-20261214.md` (correction 1, HEAD `0ca1637c`) | Verdict NOTREADY for driver packet; pure outcome adapter may be built offline; real driver UNQUALIFIED; blocking decisions D1–D3 (§7); write boundary opens only after D1–D3 (§8). No source delivered. |
| This report lane | This file + ~10-line `CURRENT-STATUS.md` append | Docs-only; coordinator may commit if coherent. |

Parked, untouched: the **22 native-replace files** (16 evidence across 4 dirs, 3 receipts,
`scripts/management_native_replace_transaction.py`, `tests/test_management_native_replace_transaction.py`,
`probe-debug.js`) and `stash@{0}`. Not duplicated or judged here; disposition in §5. Current
dispatch (observed counts, not fixed): see §9. No filler lanes.

## 3. The 41-row acceptance register — current disposition

Register `design-system/UX-ACCEPTANCE-REGISTER-v1.json`, verified counts: **41 = 34 PASS_SCOPED /
2 HOLD / 5 NOT_RUN** (matches `BLOCKER-REPORT-20261211.md` 24–25; `CURRENT-STATUS.md` 1650). NOT_RUN
is not renamed HOLD. Currentness rule (register `currentness_record` A09-CURRENTNESS-20261203; lines
8–14): every PASS_SCOPED belongs only to its linked historical cohort, never automatically to this
or later HEAD; carry-forward needs affected source + actual evidence. Dispositions: S07/C01/C03
`reopened_composition` (A01); E01/E04/P05/L02 `usability_followup`; rest `historical_scope`.
D01/D03/D04 keep PASS_SCOPED but currentness carry-forward is held (per-case `hold`).

| ID | Status | Cohort anchor | Currentness limit / remaining obligation |
|---|---|---|---|
| B00 | PASS_SCOPED | UX-00-01-LOCAL | historical_scope; new affected import/mirror/population freeze |
| B01 | PASS_SCOPED | UX-00-01-LOCAL | historical_scope; current changed-task baseline |
| S01 | PASS_SCOPED | UX-01-INTEGRATED-20261203 | historical_scope; current auth/server/status observation |
| S02 | PASS_SCOPED | UX-01-INTEGRATED-20261203 | historical_scope; current delayed/mismatched/expired integration |
| S03 | PASS_SCOPED | UX-00-01-LOCAL | historical_scope; current auth/fence observation |
| S04 | PASS_SCOPED | UX-00-01-LOCAL | historical_scope; current simultaneous read-failure composition |
| S05 | PASS_SCOPED | UX-00-01-LOCAL | historical_scope; new auth/session variants |
| S06 | PASS_SCOPED | UX-00-01-LOCAL | historical_scope; current combined refresh/recovery/auth |
| S07 | PASS_SCOPED | A01-INTEGRATED-20261204 | reopened_composition; current keyboard/touch under changed auth/shell |
| C01 | PASS_SCOPED | A01-INTEGRATED-20261204 | reopened_composition; current one/many-service hierarchy replay |
| C02 | PASS_SCOPED | UX-02-INTEGRATED-20261203 | historical_scope; current Settings return/hidden-forms/auth |
| C03 | PASS_SCOPED | A01-INTEGRATED-20261204 | reopened_composition; current responsive/clipboard/assistive evidence |
| E01 | PASS_SCOPED | UX-03-INTEGRATED-20261203 | usability_followup; current task/decision-economy pairs |
| E02 | PASS_SCOPED | UX-03-INTEGRATED-20261203 | historical_scope; new session variants |
| E03 | PASS_SCOPED | UX-03-INTEGRATED-20261203 | historical_scope; current roundtrip/cost |
| E04 | PASS_SCOPED | UX-03-INTEGRATED-20261203 | usability_followup; expanded acceptance UNKNOWN (320px predicate) |
| P01 | PASS_SCOPED | UX-04-INTEGRATED-20261203 | historical_scope; current search/group/indeterminate render |
| P02 | PASS_SCOPED | UX-04-INTEGRATED-20261203 | historical_scope; current account/review composition |
| P03 | PASS_SCOPED | UX-04-INTEGRATED-20261203 | historical_scope; current eligibility/fence, no live inference |
| P04 | PASS_SCOPED | UX-04-INTEGRATED-20261203 | historical_scope; current server/config/fence payload |
| P05 | PASS_SCOPED | UX-04-INTEGRATED-20261203 | usability_followup; full geometry/keyboard/assistive open |
| P06 | PASS_SCOPED | UX-04-INTEGRATED-20261203 | historical_scope; current stale-inventory/Stop composition |
| R01 | PASS_SCOPED | UX-05-INTEGRATED-20261203 | historical_scope; current two-client review/save |
| R02 | PASS_SCOPED | UX-05-INTEGRATED-20261203 | historical_scope; current inventory/server race |
| R03 | PASS_SCOPED | UX-05-INTEGRATED-20261203 | historical_scope; current canonical-op interleaving |
| R04 | PASS_SCOPED | UX-05-INTEGRATED-20261203 | historical_scope; current identity/race; unobserved ABA outside claim |
| R05 | PASS_SCOPED | UX-05-INTEGRATED-20261203 | historical_scope; current committed-write/lost-delivery |
| R06 | PASS_SCOPED | UX-05-INTEGRATED-20261203 | historical_scope; current confirmed-refresh failure |
| R07 | PASS_SCOPED | UX-05-INTEGRATED-20261203 | historical_scope; current auth/cleanup |
| L01 | PASS_SCOPED | UX-06-INTEGRATED-20261203 | historical_scope; current batch fence/import composition |
| L02 | PASS_SCOPED | UX-06-INTEGRATED-20261203 | usability_followup; current provider/batch/secrecy composition |
| L03 | HOLD | UX-06 + B/BX/BR/BP | BLOCKED_ACCEPTANCE; current requalification needs authorized target; BP exclusions |
| D01 | PASS_SCOPED | S/SI | carry-forward held; current auth/status integration open |
| D02 | HOLD | S + LA/LE/V | Register text "Implementation UNKNOWN" is historical — current source EXISTS (log query/export + bounded UI, `d5d2552f`/`945d80bc`); remaining: source/query contract + viewer blocked by V |
| D03 | PASS_SCOPED | S/SI | carry-forward held; current protections/preservation open |
| D04 | PASS_SCOPED | S/SI | carry-forward held; current recovery/Stop composition open |
| H01 | NOT_RUN | C/N | full current install→browser journey; deployment authority missing |
| H02 | NOT_RUN | C/N | upgrade/rollback consumer contract UNKNOWN; host mutation blocked |
| Q01 | NOT_RUN | F + Q | installed/browser/final qualification; H12 re-freeze prerequisite |
| Q02 | NOT_RUN | Q | full current viewport/zoom/keyboard/contrast matrix |
| Q03 | NOT_RUN | AP | human-owner acceptance; automation cannot substitute |

The **7 unmet IDs: L03, D02 (HOLD) + H01, H02, Q01, Q02, Q03 (NOT_RUN)**. NOT_RUN is never recorded
as HOLD; blocked prerequisites differ per row (table above, §10).

## 4. Coverage: 41 register rows + 95 plan-line units

`evidence/terminal-reconciliation-20261211/acceptance-now.md` mapped all 41 rows and all 95 operative
plan-line units at pin `8ff4ae67` (denominator verified: 95/95 mapped, 0 unmapped). **Mapping is not
satisfaction**: resolving every evidence reference maps zero requirements; compound obligations
remain unfulfilled/UNKNOWN, and a compound UNKNOWN must never be recorded as HOLD (register disposition
values and acceptance-now lines 13–18, 237–241). Missing installed/human evidence does not turn
unimplemented capability into authority HOLD either.

## 5. Completed source commits (cite-only)

Account reuse `e255d004`; durable completion backend `ee762047` + final-boundary holds `57582cfa`;
protected logs `d5d2552f` + bounded log UI `945d80bc`; canonical status `d189dea2`. All are ancestors
of HEAD; none grants deployment/live authority or closes D02/H gates. ND03's committed source
producer is **`scripts/management_deployment_transaction.py`** (tracked in `git ls-files scripts`).
The parked `scripts/management_native_replace_transaction.py` + its test is a NEW untracked
replacement candidate — REJECT/partial from earlier work, **not** ND03 and not a "63-green usable"
artifact; no new claims made here. Neither is a complete one-script clean-host bootstrap.

## 6. H12 and re-freeze authority

The 10 failed nodes: **9 static-pin drift nodes** (a02 projection ×3; batch parent ×3; batch slice ×3
over app.js/index.html/style.css) **+ 1 membership-closure node**
(`test_all_94_composed_package_members_and_mirrors_are_closed`, pinned 94;
`tests/test_management_batch_composition.py:62–111`). This characterization comes from committed
receipts and node ids — **no fresh pyc/bytecode replay was performed** to re-derive it. Sealed memo
`pin-drift-disposition-20261209.md` lines 144–162: re-freeze may create NEW versioned successors
(`a02-integration-v2`, `ui-i-composition-v2`, `inventory-extension-v3` + fresh deltas) **only under
separate explicit authorization**, all seven tests refreshed in one increment, immutable assertion
strength; until then the failures stay AMBIGUOUS/HOLD — no refresh, no weakening, no waiver.

## 7. Authority holds vs source-design UNKNOWNs

Authority holds (cited, current): **H9** — UI-F→UI-Q→UI-I→UI-X owner-artifact/browser STOP
(`BLOCKER-REPORT-20261211.md` 63; stub-DOM is not browser qualification); H13 — credential
rotation/history scrub needs separate authority, no values reproduced; live gates H2/H3/H5/H6/H7/H17
need deployment/host/live authorization; **G00/G17** — procedure/terminal certification not
established (`evidence/terminal-reconciliation-20261211/procedure-authority.md` 54–55).
Source-design UNKNOWNs (safely designable if the coordinator admits them — NOT automatically HOLD):
**H02/operational update-rollback consumer contract** (offline consumer design; `acceptance-now.md`
P:141 row) and the **ND08-probe-class** open questions; D02's backend is "not categorically
held" for implementation. Consequently: it is false to claim all source gaps are held or that no
further work exists — the active BUILD lanes and these UNKNOWNs are live counterexamples.

## 8. Method authority (v0.3 governing; v0.7 invoked this session)

Governing: pinned Kairos v0.3, commit `afbfb5a8…`, blob `d8754b55…`, SHA-256 `8e0522f9…`
(handoff line 12; rechecked `BLOCKER-REPORT-20261211.md` 84–85); §14.5 Kairos-specific.
v0.7: the user invoked v0.7 and its steps were used this session as **procedural practice, not
certified**. Pin locally verified in `D:\GitHub\barrys-desk` (NOT a Nexus object): commit
`1a740f21124d7cc7968fc7eef626bc67450c81e7` (exists there; subject "UX-049 dominant departure
nudge") and blob `f362ae1489fb44cf57a6bd8651ddea516c2f2e60` (exists there) confirmed via
`git -C D:\GitHub\barrys-desk cat-file -t`; two byte representations (raw `7f2e1b03…`, CRLF→LF
`f362ae14…`) per `procedure-authority.md` 17–25. Native certification NOT claimed. Public
attribution/adoption DEFER is a **product-status axis**, distinct from method authority — no
DEFER claim is made for v0.7 on the basis of the unverified 2026-12-11 position.

## 9. Dispatch record — five real audits, no filler, no fixed count

Five real audit sessions dispatched 2026-12-14 (actual record): requirement-board
`ses_d8d350b87ffebJk3DZ62rmBh8a`, H12 `ses_d8d34cdefffehCmrnd8sShRLte` (typo corrected
2026-12-14: this file previously read `ses_d8d34cdefffehCmrnd8sShRLteH12`; the trailing
`H12` was a transcription artifact — the actual session ID ends `…RLte`; no other
audit/session claim changes), provider
`ses_d8d34a272ffegcTV1BkxJlEjRo`, lifecycle `ses_d8d347681ffeR45O5VUrC6M8WQ`, custody
`ses_d8d344cceffePLonQsvwLDSAkx`. Plus BUILD transport, VALIDATE session
`ses_d8d231591ffeyMHyLMr636a0bs`, runner contract (NOTREADY) and this document. The 2026-12-11
reconcile audits (`terminal-reconciliation-20261211/`) are historical, citable, and NOT a
substitute for the actual dispatch record. No filler, no permanent "5 lanes".

## 10. Remaining blockers per gate (current)

| Gate | Obligation | Blocking input |
|---|---|---|
| H1 | Native CALR/AKSA/DoE/INCREMENTAL method authority; G00/G17 | Method authentication |
| H2/H3 | Real-host topology; lifecycle/failed-install/reboot | Host mutation authority |
| H4 | Native/direct-server journey; browser path | Expired preview scope; no target |
| H5/H6/H7 | Live traffic/DNS/Pi-hole; native browser/reboot; logged-out status | Live authorization |
| H8 | ND-09 integrated qualification | Deployment/UI/reviewer/method gates |
| H9 | Owner-artifact/browser STOP chain | Authority hold (design system controlling) |
| H10 | H01/H02/Q01/Q02 NOT_RUN; Q03 human | Platform qualification; human owner |
| H11 | L03 requalification; D02 contract/viewer; D01/D03/D04 carry-forward | Authorized target; V safety restriction |
| H12 | 10-node AMBIGUOUS family | Separate explicit re-freeze authorization |
| H13 | Credential exposure scrub/rotation | Separate explicit authority |
| H14 | Image reproducibility (epoch insufficient) | Build/run remediation out of scope |
| H15/H16 | Provider packaging equivalence; publication/push | Deployment + publish authority |
| H17 | U01–U08 replay | Running authorized target/session |
| G00/G17 | Procedure compliance; terminal certification | Authenticated method pin |

## 11. Uncertainty queue (exact, unresolved — not HOLD, not closures)

1. **"109-vs-94" membership drift — verified read-only** (no test replay needed): `git ls-files
   src/nexus` at committed HEAD returns **109** tracked files (no `__pycache__` entries; untracked
   `local_transport.py` EXCLUDED from the tracked count). Closure pin is **94**
   (`test_management_batch_composition.py:71–111`). Provider members (`acquisition.py`,
   `public_data.py`, …) landed in prior commits — the inventory change is known/committed, not a
   hypothetical.
2. **Cleanup semantics gap**: the runner SOURCE contract proves process/workdir filesystem custody
   only — engine `_cleanup_connection` deletes the auth file and work-dir children
   (`provider-sample-runner-contract-20261214.md` §2 line 17, §4 matrix, §5). Route/DNS/tun
   teardown remains **UNKNOWN and NOT complete**; "process exit + tempfile deletion NEVER means
   route/DNS/tun cleanup confirmed". The local transport's FD close in generator `finally` is
   Python-level descriptor custody only — it does not prove OS-level cleanup. Live cleanup held.
3. **D1–D3** (isolation mechanism; environment-identity source; time-budget ownership) unsettled;
   driver implementation NOTREADY until the coordinator decides.

## 12. Limits

No tests re-run; receipts cited, not re-derived; no register promotion; no terminal/exhaustive claim.
Committing this report remains a coordinator decision.
