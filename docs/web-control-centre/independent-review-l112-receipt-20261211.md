# Independent review L112 — ND-03 installer-transaction receipt (lane L62) — 2026-12-11

Lane: L112 (VALIDATE). Single-reviewer soundness audit. READ-ONLY: no commits, no pushes,
no register/ledger/CURRENT-STATUS edits, no test runs, no docker, no network, no source/doc
edits. Writes confined to exactly two boundary paths: this receipt and
`evidence/independent-review-l112-20261211/` (verification-record.txt, custody-drift.txt).

## Pins and scope of audit

- Subject: `docs/web-control-centre/nd03-installer-transaction-l62-receipt-20261211.md`
  (dispatch named it `...20261210.md`; the landed file is dated 20261211 — discrepancy
  recorded, not material) + evidence dir `evidence/nd03-installer-transaction-l62-20261211/`
  (4 files: test-results.txt, pins.txt, mirror-parity.txt, design-notes.md — exactly the
  four the receipt cites).
- Landing commit: `d1fa5461` (only commit touching the receipt/evidence paths).
- Audit HEAD pins: c012942 -> 97baf0b7 -> **c5b65118** (HEAD moved three times during the
  audit by the orchestrator's other-lane folds; byte-identity re-checked at the final pin).
- Deployment context read: DEPLOYMENT-SPECIFICATION.md (lines 23/27/29/31/110),
  deployment-lifecycle-v1.md (frozen pins). ND-03 is a contract/producer slice within the
  deployment lifecycle contract; deployment authority remains separately held.

## Per-question verdicts

| Q | Question | Verdict |
|---|---|---|
| 1 | Claim backing | **SOUND** (advisories A-1, A-2, A-3 below) |
| 2 | Scope discipline | **SOUND** (advisory A-4 on pin currency for downstream consumers) |
| 3 | No-closure framing | **SOUND** |
| 4 | Hygiene + custody | **SOUND** (advisories A-2, A-3, A-5, A-6) |

Overall: **SOUND**. No unsupported substantive claim found; all advisories are
accuracy/completeness notes, none load-bearing for the qualified observations.

## Claim-backing table

| # | Claim (receipt line) | Cited evidence | Independent re-verification | Verdict |
|---|---|---|---|---|
| C1 | New additive module `scripts/management_deployment_transaction.py`, contract `nexus.deployment-transaction/1` (L17-18) | file itself | Exists; tracked at HEAD; contract/vocabulary declarations at module L42-54 | Backed |
| C2 | 8 ordered install steps mapped to spec line 23 (L22-23) | design-notes.md | INSTALL_STEPS = exactly 8 entries (module L42-43); spec line 23 contains the cited journey clauses verbatim. "One-to-one" (design-notes) is loose — line 23 also carries script-invocation, browser-entry/recovery and selection clauses not among the 8 steps | Backed w/ advisory A-1 |
| C3 | 4-entry fresh/existing/conflict/failed matrix (L22-23) | design-notes.md | MATRIX_KINDS = 4 entries (module L47); classified via frozen evaluator phases only | Backed |
| C4 | `failure_not_recorded` subtlety vs `failed_installation_claims_ready` (L26-29) | module + frozen lifecycle | Module L104-129 distinguishes them exactly as described; frozen evaluator defines `failure_not_recorded` (lifecycle module L91) | Backed |
| C5 | Retry/resume semantics: record-once, strict replay of recorded OK, resume-at-k, exact-identity, completed never revive (L30-39) | design-notes.md + module | Behavior described consistently in module and design-notes; fixture-level qualification (as the receipt itself states); later declaration fix 846937d2 made replay-plus-re-evaluation explicit without contradicting this description | Backed (fixture-level) |
| C6 | All seven lifecycle FLAGS hardcoded False in every result (L40-42) | module | Frozen FLAGS has exactly 7 entries; `_flags_false` applied on every result path (module L63-69, L20) | Backed |
| C7 | No-echo + snake_case pattern-bounded codes (L41-42) | module + tests | IDENTITY_PATTERN bounded (L54); code pattern comment (L56); test fixture exercises a rejected non-snake_case code placeholder | Backed |
| C8 | 71 fixture tests passed, exit 0, guard lines verbatim (L43, L71) | test-results.txt | Verbatim output present (71 passed, both guard lines); landing commit subject declares integrator replay. Static structure (48 defs + 9 parametrize at landing; PAIRS=3) is consistent but exact expansion not re-derived (test execution out of L112 scope) | Backed w/ advisory A-7 |
| C9 | Lifecycle baseline 50 passed, unchanged (L72) | test-results.txt + frozen blob | Frozen test blob 09224f00... verified unchanged at HEAD and matching deployment-lifecycle-v1.md L78; verbatim 50-passed output present; 30 defs + 12 parametrize structurally consistent | Backed |
| C10 | Adjacent regressions 93 + 87 passed (L73-74) | test-results.txt | Exit + guard lines present verbatim, but the two adjacent runs record NO cmd/node-id lines (only the new-file run and an abbreviated baseline cmd are recorded) | Backed w/ advisory A-2 |
| C11 | Delta attribution: baseline exactly 50 before and after; delta purely additive (L76-79) | test-results.txt + frozen blobs | Frozen lifecycle module+test blobs unchanged (hash-verified); re-run recorded in evidence | Backed |
| C12 | Frozen lifecycle blob 035a567c... unchanged, matching deployment-lifecycle-v1.md pin (L55-56) | pins.txt + lifecycle doc | `git hash-object` exact match; deployment-lifecycle-v1.md L22 and L77 cite the same blob | Backed |
| C13 | New-module blobs 6c8fea8b... / b78e9c1d... at capture (L59-62) | pins.txt | `git rev-parse d1fa5461:<path>` matches BOTH exactly at the landing commit. At final HEAD the blobs are 94f70e9d... / eaa018c4... — drifted via documented orchestrator commits 4568e8e2 (+3 tests) and 846937d2 (declaration-only), population now 74. Receipt is accurate as a historical record; see A-4 | Backed at landing w/ advisory A-4 |
| C14 | Harness command form, never bare pytest (L66-67) | test-results.txt | Verbatim cmd line present for the new-file run | Backed |
| C15 | `scripts/` deliberately outside packaged+mirror per test_log_access_seam.py line 458 (L83-85) | seam test | Line 458 comment verified verbatim at the exact cited line; `git ls-files \| grep deployment` shows no nexus/ counterparts for any deployment module/test | Backed |
| C16 | Mirror scan pairs=97 diffs=0 (L86-87) | mirror-parity.txt | diffs=0 RE-DERIVED (105 tracked src/nexus pairs at HEAD, all byte-equal, missing=0). The count 97 is NOT reproducible (105 at HEAD, 104 at capture, py-only 88/87) | Substance backed w/ advisory A-5 |
| C17 | Credential scan of both new files: zero matches; no credential material anywhere (L91-93) | receipt claim | Independent scan: test file 0 hits; module 1 PROSE hit (comment containing the word "secret" at L57) — "zero matches" slightly understates; "no credential material" HOLDS | Backed w/ advisory A-3 |
| C18 | HEAD moved during lane by doc commits only, f0f52fa7 -> 2514237e, touching no file this lane depends on (L100-103) | pins.txt | All four commits resolve; 2514237e is an ancestor of HEAD; no file this lane depends on changed in the range — load-bearing claim HOLDS. But the range includes 838163b8 (fix(ui)) touching the index.html mirror pair + test_management_visual_contract.py; pins.txt's "docs/receipts and the concurrent L61 file" omits the index.html pair and misattributes the visual-contract test to L61 (it came from the L57 favicon commit) | Backed w/ advisory A-6 |
| C19 | Spec line 27/29/31/110 citations (design-notes) | spec | All verified verbatim/faithful (see verification-record.txt) | Backed |
| C20 | ND-06 native consumer HOLD stands; nothing qualifies a real host or consumer (L104-105) | receipt non-claims | Consistent with every deliverable examined; no host/live qualification claimed anywhere in receipt or evidence | Backed (negative claim, consistent) |

Unsupported claims: **none**.

## Scope-discipline findings (Q2)

- The receipt cleanly separates fixture-level qualification from anything host/live:
  explicit "No host execution, no systemd adapters, no live behavior, no docker
  operations"; "nothing in this slice qualifies a real host or consumer"; design-notes
  "Boundary honesty" section repeats it. No over-reach toward deployment/live-ops
  conclusions anywhere in the receipt or its four evidence files.
- The receipt does not touch the UX acceptance register, gates, or deployment authority;
  it frames itself as a producer-seam slice feeding the ND-03 lifecycle contract.
- Advisory A-4 (currency, not scope): the receipt's module blob pins are capture-time.
  Downstream consumers of the deployment section of the pending blocker-report must cite
  the CURRENT HEAD blobs (94f70e9d... / eaa018c4..., 74-test population) rather than the
  L62 pins; the drift is documented in `custody-drift.txt` and was made by the
  orchestrator's own follow-up commits, each disclaiming closure.

## No-closure framing (Q3)

- Explicit non-claims section: no H2/H3 closure claim, no installer one-script artifact
  claim (deferred to ND-07), **no ND-03 closure** ("fixture-qualified only; host-level
  qualification remains outstanding"), register untouched, "no acceptance is inferred".
- The landing commit d1fa5461 touched exactly 7 files (receipt + 4 evidence + 2 new
  source files) — no register, ledger, CURRENT-STATUS or other-lane file.
- Verdict: SOUND. Nothing here closes H01/H02, any ND gate, or infers acceptance.

## Hygiene + custody (Q4)

- Credential scan (receipt + all 4 evidence files, regex over credential-literal classes):
  **no credential literals**. Hits classified: receipt 5 = prose about credentials
  ("credential scan", "secret material cannot ride a code" etc.); design-notes 1 = same
  prose class; 40-hex strings in receipt/pins/mirror-parity = git blob/commit SHA-1
  digests (known false-positive class, classified not echoed); test-results.txt clean.
  Canary-style placeholder `PRIVATE_TOKEN` appears only in the test FILE (outside the
  scanned set) as a rejected non-snake_case code fixture — not a credential literal.
- Byte-identity landing -> HEAD: `git log --oneline -- <receipt path>` shows d1fa5461 as
  the only commit; `git diff --stat d1fa5461..HEAD -- <receipt path + evidence dir>` is
  EMPTY at the final audit pin c5b65118. Receipt + evidence are byte-identical since landing.
- Custody advisories: A-4 (module pins stale at HEAD via documented drift), A-5 (pairs=97
  count not re-derivable; diffs=0 substance holds), A-6 (pins.txt/receipt HEAD-range
  characterization imprecise — index.html pair from 838163b8 omitted, visual-contract test
  misattributed to L61; load-bearing "no dependency changed" holds).
- Frozen custody re-verified at HEAD: lifecycle module 035a567c... and lifecycle test
  09224f00... both exact, matching deployment-lifecycle-v1.md.

## Boundary confirmation

- This lane wrote exactly two paths:
  1. `docs/web-control-centre/independent-review-l112-receipt-20261211.md` (this file)
  2. `docs/web-control-centre/evidence/independent-review-l112-20261211/`
     (verification-record.txt, custody-drift.txt)
- Zero modifications elsewhere: no source/test/doc edits, no register/ledger/CURRENT-STATUS
  edits, no L107/L108/L109/L110/L111 artifacts created or touched (other-lane untracked
  files observed at status pins were left untouched), no worktrees, no commits/pushes, no
  test runs, no docker, no network contact.
- Both L112 write paths were credential-scanned after writing: hits are digest/prose
  classes only (classified in verification-record.txt convention); no credential literals.

## Non-claims (of this review)

- Single-reviewer audit; not an independent-agent qualification.
- No register change; no gate closure (H01/H02 or any ND gate); no acceptance inferred.
- Test outcomes were NOT re-run (out of L112 scope); backing for C8-C11 rests on verbatim
  recorded evidence, frozen-blob identity, landing-commit declarations, and static
  structural consistency.
- All findings are advisory to the orchestrator; nothing herein authorizes deployment,
  live operation, or main-branch merge.

## Advisories (consolidated)

- A-1: design-notes "one-to-one" mapping of 8 INSTALL_STEPS to spec line 23 is loose
  (line 23 carries additional clauses); receipt wording "mapped to line 23" is fair.
- A-2: test-results.txt omits cmd/node-id lines for the two adjacent regression runs.
- A-3: receipt's "zero matches" source-file scan understates one prose-comment hit
  (module L57); "no credential material" holds. Same class as prior scan under-description advisories.
- A-4: L62 module blob pins (6c8fea8b.../b78e9c1d..., 71 tests) are capture-time; current
  HEAD is 94f70e9d.../eaa018c4... with 74 tests via documented commits 4568e8e2 + 846937d2.
  Downstream deployment-section citations should use current pins. See custody-drift.txt.
- A-5: mirror-scan "pairs=97" not re-derivable (105 tracked pairs at HEAD / 104 at capture);
  the substantive diffs=0 claim was independently re-derived and holds.
- A-6: pins.txt/receipt characterization of the f0f52fa7..2514237e range omits the
  index.html mirror pair (from 838163b8, L57 favicon fix) and misattributes
  test_management_visual_contract.py to "concurrent L61"; "doc commits only" is imprecise.
  Load-bearing claim (no file this lane depends on changed) verified true.
- A-7: exact 71-test expansion not statically re-derived (parametrize stacking makes the
  static estimate ~68); backed by verbatim harness output + integrator-replay declaration.
