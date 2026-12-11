# Acceptance/NOW reconciliation — incremental mapping

Integrator transcription of returned search-only lane reports.
Base for first batch: `8ff4ae67`. No tests or operational actions.
Reference existence is not acceptance. Register statuses are unchanged.

## Coverage accounting

Initial inventory: 41 register rows + 95 operative plan source-line units.
The latter are grouped line units, not atomic clauses. All 129 row evidence
references resolve at `efdb84f8`; that fact alone mapped zero requirements.

First actual batch: 13 row mappings below. Of 41 rows, 28 remain unmapped.
The 95 plan units do not yet have a complete independent mapping; associated
plan citations below are not counted as full plan completion.
UNKNOWNs are not HOLD, and currentness blocks do not erase historical passes.

## Immutable evidence keys

All paths relative to docs/web-control-centre:

| Key | Commit | Path |
|---|---|---|
| A | `532e4ae1` | a01-qualified-20261204.md |
| AP | `532e4ae1` | a01-paired-installed-20261204.md |
| S | `f2e92cc6` | ux-stage07-qualified-20261203.md |
| SI | `190cea15` | ux-stage07-integrated-20261203.md |
| B | `c542e144` | bulk-import-ui-critical-acceptance-20261204.md |
| BX | `c542e144` | ui-x-combined-installed-20261204.md |
| BR | `b6b18a92` | ux-l03-requalification-20261209.md |
| BP | `fd7838eb` | installed-browser-replay-full-l45c-receipt-20261211.md |
| LA | `3b1b3c46` | runtime-log-api-receipt-v1.md |
| LE | `0787338c` | runtime-log-export-receipt-v1.md |
| V | `096c758b` | events-ui-review-blocked-20261204.md |
| N | `e62a5b42` | native-server-install-v1.md |
| C | `62b8b9fb` | container-lifecycle-qualification-l46-receipt-20261210.md |
| F | `de3e01e1` | fullsuite-replay-head-l99-receipt-20261211.md |
| Q | `8df48353` | rendered-browser-checks-l48-receipt-20261210.md |

R = design-system/UX-ACCEPTANCE-REGISTER-v1.json.
P = design-system/UX-IMPLEMENTATION-PLAN-v1.md.
Both read at the batch pin; R:8–14 bars automatic historical carry-forward.

## Batch 1: thirteen rows

| ID / source | Evidence and source applicability | Missing obligation / disposition / basis |
|---|---|---|
| L03, R:830–848, P:117–122 | B:3–47/BX:3–38 original bounded installed import; BR:50–61 currentness reopening; BP:29–31 matches current app.js but not current markup | BLOCKED_ACCEPTANCE for full current installed replay, BP:24 expired session and current exclusions. Boundary17/U01 error variant still missing. BODY-focus observation uses a different validation variant: exact fixture/oracle matching UNKNOWN, not a proven regression. |
| D02, R:869–888, P:130,133 | S:21–23 disclosure only; LA:9–20/LE:33–38,81–95 qualified API/export. Routes remain at server.py:743–759,963–964; markup:215 says unavailable | Implementation UNKNOWN, not absent backend. Production schema compatibility between retry-only LOG source (runtime-log-source-contract-v1.md:18–39) and fixture log_access_seam.py:1–32 unresolved. Viewer qualification blocked by V:24–34 safety restriction; no retry/reroute. Independent backend work not categorically prohibited. |
| H01, R:928–940, P:139–142 | C:30–35 Docker subsets; N:155–178 real retained95 Debian installation, not expanded current bytes | BLOCKED_ACCEPTANCE for current ordinary install/browser/expiry journey. N:192–208,230–234 stops browser retries pending diagnosis/preflight; current no deployment/credential/network boundaries also apply. No diagnosed source fix yet. |
| H02, R:942–954, P:141–142 | C:30–35 partial lifecycle; C:49–52 interruption unrun; N:176–178,234–236 no updater qualification | Implementation UNKNOWN. server-install-v1/preinst:2–8,36–49 is first-install-only; removal scripts preserve state, not proof of upgrade/rollback consumer. Actual-host qualification blocked under P:137,141/current authority. Deployment lane must determine offline consumer source contract; not acceptance-only. |
| Q01, R:956–986, P:146,148 | F:6–17,68–108 records 7F/4009P; no relevant source/test population delta through batch pin | BLOCKED_ACCEPTANCE: installed/browser/negative controls and seven-failure disposition outstanding. pin-drift-disposition-20261209.md:47–62,91–95 requires versioned re-freeze. Another identical checkout replay would not close Q01. |
| Q02, R:988–1005, P:150 | Q:23–45 pre-login responsive/AX/keyboard subsets, not real 200% zoom/authenticated views; current favicon/#main source fixes exist | BLOCKED_ACCEPTANCE for current installed fixes and full task/zoom matrix; expired session/current exclusions. Do not reimplement existing fixes from stale evidence alone. |
| Q03, R:1007–1025, P:150 | AP:22–37 automated paired tasks; AP:75–79 explicitly retains human acceptance | BLOCKED_ACCEPTANCE: actual user review/current complete tasks absent; P:150 requires human evidence. Automation cannot substitute. |
| S07, R:397–413, P:65–66 | A:9–19,45–53/AP:24–37; renderServices/blocker/action regions exact vs A | COVERED_SCOPED implementation; BLOCKED_ACCEPTANCE current keyboard/touch/control evidence under changed auth/shell. R:25 reopens, R:8–10 requires current carry-forward. No missing blocker implementation found. |
| C01, R:415–436, P:75–77 | A:3,16–35,45–53/AP:24–37; renderServices/renderAdvanced exact | COVERED_SCOPED cards; BLOCKED_ACCEPTANCE current one/many-service hierarchy/normal/Advanced replay, R:26/R:8–10. No redesign justified by currentness alone. |
| C03, R:459–480, P:73,76–77 | AP:30–37,48–60; app.js:1013–1020 configured-address copy,1064–1094 keyed focus restoration preserved | COVERED_SCOPED controls/copy/focus; BLOCKED_ACCEPTANCE current desktop/mobile/cleanup/clipboard/assistive evidence, R:28/R:8–10. |
| D01, R:850–867, P:128–129,132–133 | S:15–16,34–45/SI:32–39 discrete observations; renderStatus regions exact, later server/status integration changed | COVERED_SCOPED passive sample rendering, not uptime; BLOCKED_ACCEPTANCE current binding/expiry/generation/restart via changed integration. R:49/R:8–10. |
| D03, R:890–906, P:131–133 | S:17–18/SI:26–39 selected encrypted archive/preview/expiry context; history/archive/recovery core unchanged, auth/server changed | COVERED_SCOPED protections; BLOCKED_ACCEPTANCE current auth/foreign/expiry/focus/preservation requests and bytes. R:51/R:8–10. |
| D04, R:908–926, P:131–133 | S:19–20/SI:26–39 capacity/uncertainty/return/Stop cohorts; core task/archive regions unchanged, auth/server changed | COVERED_SCOPED recovery; BLOCKED_ACCEPTANCE current selected deletion/uncertainty/focus/retained Stop under read failures. R:52/R:8–10. |

At this pin app.js blob is `18d99398096c3eceaa341682afb8be4c6249c63c`;
index.html is `18811bb9964c255ef088fc9e8a1630b872c29c45`.
Markup differs from BR/BP by favicon and main-focus changes; unchanged function
regions are not whole-artifact acceptance. Future BUILD dependency changes
must be considered separately, not attributed to this frozen batch.

## Queued continuation

Remaining 28 rows: B00/B01, S01–S06, C02, E01–E04, P01–P06,
R01–R07, L01/L02. Then finish explicit mapping of all 95 plan units.
D02 schema/backend question, H02 consumer question and L03 fixture/oracle
equivalence remain named unresolved work-selection dependencies.
No terminal conclusion follows from this batch.
