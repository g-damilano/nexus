# L115 receipt — independent review of the L75 topology-oracle hardening receipt (2026-12-11)

Lane L115 (VALIDATE). Single-agent independent soundness review of
`docs/web-control-centre/topology-oracle-hardening-l75-receipt-20261211.md` and its
evidence directory. Advisory to the orchestrator (sole committer): **no commits, no
pushes, no register edits, no source/test/doc edits, no test runs, no docker.**
Read-only git + file audit only. Findings advisory; nothing here closes a gate or
changes the register.

**Overall verdict: SOUND (all four questions).** Zero unsupported claims, zero
substantive drift, zero closure framing, clean hygiene/custody. Four advisories
(A-1..A-4) recorded for the orchestrator, none blocking.

## 1. Pins and custody

- **HEAD pinned at lane start:** `97baf0b7d14f43786573200afbf7545a873f3fb6`.
- **HEAD moved mid-review** to `4e9f6ec2a9f14f04b73dee4fd7aa40a1f727d427` (orchestrator
  fold of L110 + dispatch of L114/L115). The movement is docs-only (CURRENT-STATUS.md,
  L110 receipt, L110 evidence dir) and touches **none** of the review targets. Final
  verification state re-checked at `4e9f6ec2`.
- **Receipt landing commit:** `56c80890ab9603427f3183abc66ea610f5ee6` — the sole commit
  touching the receipt path (`git log --oneline -- <receipt>` returns exactly this one
  commit); verified ancestor of HEAD (`git merge-base --is-ancestor`, exit 0). Commit stat:
  receipt (116 lines) + 3 evidence files (59/68/48 lines) + `tests/test_management_topology_preflight.py`
  (+58/−1). Module file absent from the commit — consistent with the receipt's
  module-unmodified claim.
- **Byte-identity landing → HEAD:** `git diff --stat 56c80890..HEAD -- <receipt> <evidence dir>`
  is **empty** at both pins. Receipt and all three evidence files are byte-identical from
  landing to HEAD.
- **Blob identities re-derived independently (not taken from the receipt):**
  - module `scripts/management_topology_preflight.py`: `d222271499feb84f7ca225eed410a7a890816416`
    at `8c4176e5`, at `56c80890`, and in the HEAD working tree (`git hash-object`) — all three
    match the receipt's claim and L71's recorded id.
  - tests pre-edit at pin `8c4176e5`: `f8b2edced95f4739d474164412a1b1dd43c9047b` — matches the
    patch pre-image (`index f8b2edce..`) and L71's recorded blob.
  - tests post-edit at landing `56c80890`: `ecf410df29675612e71eecbeacfa3a8bae5b6ee6` — matches
    the receipt's claim and the patch post-image.
  - tests at HEAD: `144ceba41b0216ebebb45e9290bda1429dbb5d2a` — differs from the receipt's blob
    **only** via `c81249e9` (L80 dynamic-import oracle, purely additive append after line 438 +
    trailing-newline fix). See advisory A-2; no contradiction (receipt verdicts are scoped to
    the slice and pin `8c4176e5`).
- **L71 source advisory:** `independent-review-l71-receipt-20261211.md` landed at `8c4176e5`
  (verified via git log) and reviews `4b50f056` — as the L75 receipt states. Its three
  advisory items were read and used as the L75 receipt's cited source.

## 2. Per-question verdicts

| # | Question | Verdict |
|---|----------|---------|
| 1 | Claim backing | **SOUND** — every substantive claim in the L75 receipt is backed by its cited evidence files and/or independently re-derived from committed blobs (table below). Zero unsupported claims. |
| 2 | Source verification at HEAD | **SOUND** — both hardened oracles exist exactly as described; module rule and import set verified at HEAD; line citations (module 221–223, test 386–438, mutation lambda line 320) all exact. Only drift is the post-landing additive `c81249e9` append, which does not touch L75 content. |
| 3 | No-closure framing | **SOUND** — the receipt claims no register change, no gate closure, no acceptance by inference; §7 explicitly disclaims H5/H14 closure, register edits, DNS/Pi-hole interop acceptance, and independent review; the landing commit message likewise says "no H5/H14 closure". |
| 4 | Hygiene + custody | **SOUND** — credential scan: zero hits in all three evidence files; the receipt's 5 pattern hits are §6 scan-prose category names and the `PRIVATE_TOKEN` canary *name* reference (known false-positive classes — classified, not echoed); 8 hex-digest hits are SHA/blob ids (known false-positive class). Byte-identity landing→HEAD confirmed at both pins. |

## 3. Claim-backing table (Q1)

| # | Claim (receipt section) | Cited evidence | Independent verification performed | Verdict |
|---|------------------------|----------------|-----------------------------------|---------|
| 1 | Pin `8c4176e5`; L71 advisory landed there reviewing `4b50f056`; module blob `d2222714…` byte-identical to L71's record and the committed blob (§1) | `observed-behavior-l75.md` | `git rev-parse 8c4176e5:` — module `d2222714…` ✓, tests `f8b2edce…` ✓; `git log -- independent-review-l71-receipt…` → `8c4176e5` ✓ | SOUND |
| 2 | All three L71 advisory items re-verified against the working tree at the pin before any edit; every claim matched (§1) | `observed-behavior-l75.md` | All three re-derived by this reviewer from the pin blobs: (a) contradiction rule at module 221–223 preceding the `publishes` branch ✓; (b) sole import `ipaddress`, no relative/function-level imports ✓; (c) vocabulary test the only ND-05 new test lacking `read_only_flags` ✓ | SOUND |
| 3 | Oracle 1: `test_contradictory_dns_declaration_with_multiple_occupants_fails_closed` — two occupants, mixed `dns_owner`, `nexus_publishes_dns=True`; asserts UNKNOWN / `insufficient_observation` / `domains["dns_ownership"]=="UNKNOWN"` / in `unknown_domains` / **no `conflicts` key** / six flags False (§2.1) | `test-diff-l75.patch` | Patch shows the test verbatim as described ✓; module: UNKNOWN branch returns `insufficient_observation` + `unknown_domains` and the `conflicts` key exists only on the CONFLICT branch (module lines 394–402) ✓; `read_only_flags` helper asserts six named fields `is False` (test lines 48–51) ✓ | SOUND |
| 4 | Oracle 1 discrimination: deleting the contradiction rule would yield CONFLICT `port_53_occupied_by_existing_listener`; the case proves the rule is not single-case-specific (§2.1) | `test-diff-l75.patch`, `observed-behavior-l75.md` | Statically derivable from module source: with lines 221–223 removed, the declared shape (server_present=False, occupants non-empty, publishes=True) falls into `if publishes:` → `if occupants:` → that exact CONFLICT code (module 224–226) ✓. Original mutation case verified distinct: single occupant, `nexus_publishes_dns=False` (`clean_host` fixture, observed-behavior lines 24–27) ✓ | SOUND |
| 5 | Oracle 2: `test_module_imports_are_pinned_to_the_approved_stdlib_set` — AST scan via `module.__file__`, asserts import set exactly `{"ipaddress"}`, rejects relative imports (§2.2) | `test-diff-l75.patch` | Patch shows the test verbatim ✓; module at HEAD has exactly one import statement, `import ipaddress` at line 16 (grep over the whole file; module unchanged since `4b50f056`) ✓ | SOUND |
| 6 | Cosmetic item: `read_only_flags(result)` appended as a single line to the vocabulary test — "the only new test that omitted it"; no parametrization structure touched (§2.3) | `test-diff-l75.patch` | Diffed `4b50f056^` vs `4b50f056` test blobs: 9 new test functions, 8 call `read_only_flags`, the vocabulary test is the sole omission ✓; patch adds exactly one line there ✓; parametrize list untouched (17 mutation entries intact, lines 304–320 at landing) ✓ | SOUND |
| 7 | New section occupies test lines 386–438 (§2) | `test-diff-l75.patch` | Hunk `@@ -379,4 +379,60 @@` → new-file range 379–438; labelled comment block begins at 386; defs at 398 and 424; file ends at 438 ✓ | SOUND |
| 8 | Primary run **76 passed** (74 pre-existing = 46 baseline + 28 ND-05, + 2 new), adjacent **49 passed**, both guard lines verbatim, exit clean (§3) | `test-output-l75.txt` | Capture file shows 76 passed / 49 passed, both guard lines verbatim in both runs, deprecation warning disclosed as environmental ✓; 46+28=74 independently re-counted by L71 (Q5 of the L71 receipt) ✓; +2 is directly observable from the patch (two new functions, no parametrize change) ✓. Not re-run by this reviewer (lane boundary forbids test runs) — see A-3 | SOUND (evidence-backed) |
| 9 | Adjacent-file isolation: L72's in-flight file is `test_management_deployment_transaction.py`, a different file, not run or edited by L75 (§3) | `test-output-l75.txt` | Landing commit stat contains only the topology test file among tests ✓; the transaction file is not in the commit ✓ | SOUND |
| 10 | Module unmodified: absent from `git status`, empty diff, blob identical pre/post (§4) | `test-output-l75.txt` | Module absent from the landing commit stat ✓; working-tree `git hash-object` = `d2222714…` = blob at `8c4176e5` = blob at `56c80890` ✓ | SOUND |
| 11 | Boundary: exactly three paths written (test file, receipt, evidence dir); all other lanes' artifacts untouched (§5) | landing commit stat | Commit stat shows exactly those five files (receipt + 3 evidence + test) ✓; no other paths in the commit ✓ | SOUND |
| 12 | Mirror parity N/A — tests-only, `src/nexus` and `nexus/` untouched (§5) | landing commit stat | No `src/` or `nexus/` paths in the commit ✓ | SOUND |
| 13 | Credential scan: zero hits in anything written by this lane; `PRIVATE_TOKEN` canaries are pre-existing baseline assertions (§6) | all evidence files + receipt | This reviewer's scan: 0 credential-pattern hits in all three evidence files; receipt hits are §6 prose (scan-category names, canary name) — classified false-positive classes; the patch's single hunk starts at line 379, so baseline canary lines (82–343) are provably untouched ✓ | SOUND |
| 14 | Non-claims (§7) | — | Verified against the receipt text and commit message: no closure/register/acceptance/independent-review claims anywhere ✓ | SOUND |

## 4. Source-verification findings (Q2)

- **Module (`scripts/management_topology_preflight.py`) at HEAD:** contradiction rule at lines
  221–223 (`if not server_present and occupants: return "UNKNOWN", None`) sits **before** the
  `if publishes:` branch at line 224 — exactly as the receipt and observed-behavior note state.
  Sole import `import ipaddress` at line 16. Blob `d2222714…` unchanged from `4b50f056` through
  pin `8c4176e5`, landing `56c80890`, and HEAD working tree.
- **Tests at the landing blob (`ecf410df…`):** both oracle functions exist verbatim as the patch
  shows; mutation lambda `lambda o: o["dns_ownership"].update({"dns_server_present": False})` is
  at **line 320 exactly** (the 17th of 17 parametrize entries — matching L71's "17 mutations"
  count; L71's own "~line 322" was an approximation, superseded by L75's exact citation);
  `clean_host()` carries a single occupant `{"process": "router", "dns_owner": True}` with
  `nexus_publishes_dns: False` — matching the observed-behavior note's distinctness argument.
- **Drift (flagged, not fixed):** `c81249e9` (L80, landed after L75) appended
  `test_module_has_no_dynamic_import_or_code_execution_vectors` after line 438 and fixed the
  file's trailing newline. `git diff 56c80890..HEAD -- tests/test_management_topology_preflight.py`
  shows the change is **purely additive at the file tail**; the entire L75 section (386–438) is
  byte-intact at HEAD. The HEAD blob `144ceba4…` therefore differs from the receipt's recorded
  post-edit blob — expected post-landing evolution, no receipt contradiction (advisory A-2).
- **No substantive drift** between receipt claims and current code; every line citation checked
  is exact at the relevant blob.

## 5. Hygiene and custody (Q4)

- **Credential scan** (receipt + all three evidence files; pattern set
  password/secret/token/api key/private key/credential/Bearer/PRIVATE KEY block):
  - evidence files: **0 hits** each.
  - receipt: 5 hits, all in §6 — the scan-category enumeration (line 90) and the
    `PRIVATE_TOKEN` canary *name* reference (lines 92–94) plus the section header (87, 93).
    Classified: scan prose + canary-name reference — known false-positive classes. No credential
    **literal** appears anywhere in the four files; nothing echoed by this review.
  - hex-digest class: 8 hits, all SHA-1/blob-id custody references (receipt lines 10, 17, 20, 70;
    observed-behavior lines 6, 9, 56; test-output line 46). Classified: custody digests — known
    false-positive class.
- **Byte-identity:** receipt + evidence dir identical from landing `56c80890` to HEAD `4e9f6ec2`
  (empty `git diff --stat` at both the initial pin `97baf0b7` and the moved HEAD). Single-commit
  custody confirmed.
- **Boundary confirmation:** this lane wrote exactly two paths —
  `docs/web-control-centre/independent-review-l115-receipt-20261211.md` and
  `docs/web-control-centre/evidence/independent-review-l115-20261211/` (this receipt +
  `verification-log-l115.txt`). Zero modifications elsewhere: pre-existing working-tree state at
  lane start (modified `CURRENT-STATUS.md` by the orchestrator, untracked L109/L110 artifacts) was
  left untouched; the orchestrator's mid-review commit (`4e9f6ec2`) absorbed those entries
  independently of this lane. No source/test/doc/register/ledger edits, no worktrees, no test
  runs, no docker, no commits/pushes. Post-write `git status` check recorded in the evidence dir.

## 6. Advisories (non-blocking, for the orchestrator)

- **A-1 (harness custody):** the recorded harness interpreter `J:\GitHub\nexus\.venv\Scripts\python.exe`
  lives outside the repository and its version/hash is not recorded in the receipt or evidence.
  Consistent with prior lanes (L71 used the same harness), so not a defect of this receipt; noted
  for future receipts if interpreter pinning is ever required.
- **A-2 (blob drift visibility):** the receipt's post-edit test blob `ecf410df…` no longer matches
  the HEAD blob `144ceba4…` due to the additive `c81249e9` (L80) append. The receipt does not claim
  HEAD-identity (verdicts are scoped to the slice and pin), so this is not a discrepancy — future
  reviewers should re-derive rather than expect a match.
- **A-3 (replay non-repetition):** the 76/49 pass counts are backed by the capture file, L71's
  independent recount, and the patch delta, but were **not re-run by this reviewer** (lane boundary
  forbids test runs). The backing chain is coherent; a replay remains available to the orchestrator
  if desired.
- **A-4 (citation nit, resolved):** L71 advisory 1 cited the mutation "~line 322"; L75's
  observed-behavior note cites line 320, which this reviewer verified as exact at the landing blob.
  No action needed; recorded only to show the two citations were reconciled.

## 7. Non-claims

- Single-reviewer audit of one receipt; not a full-suite replay (no test runs by this lane).
- No register change; `UX-ACCEPTANCE-REGISTER-v1.json`, `CURRENT-STATUS.md` and the ledger are
  untouched by this lane. No acceptance by inference; no H5/H14 closure implied.
- Verdicts apply to the L75 receipt and its evidence as landed at `56c80890`, re-verified at HEAD
  `4e9f6ec2`; they do not cover subsequent landings (e.g. `c81249e9` was reviewed only for drift).
- Findings are advisory to the orchestrator, who remains sole committer.

## 8. Evidence directory

`docs/web-control-centre/evidence/independent-review-l115-20261211/`:
- `verification-log-l115.txt` — verbatim command captures: pins, landing-commit custody,
  byte-identity diffs, blob re-derivations, oracle/test line citations, credential-scan
  classification, and the post-write boundary status check.
