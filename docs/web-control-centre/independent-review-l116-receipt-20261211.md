# L116 independent-review receipt — soundness audit of the L65 image-reproducibility receipt (`5cea65a2`)

- **Lane:** L116 (VALIDATE) — independent soundness review. Single-reviewer audit; the
  orchestrator is sole committer; this lane made NO commits/pushes.
- **Date:** 2026-12-11.
- **Subject:** landing commit `5cea65a2` —
  `docs/web-control-centre/image-reproducibility-l65-receipt-20261211.md` (128 lines) +
  `docs/web-control-centre/evidence/image-reproducibility-l65-20261211/` (6 files, 01–06).
  This is the first recorded link of the H14 image/reproducibility chain to receive independent
  review (L47 reviewed SOUND by L111 at `cbf3327a`; L73 cause under L113 review, in flight;
  L86 epoch lever reviewed by L94; L94 C2 note: L65/L68 middle-layer comparison impossible —
  images gone).
- **Method:** documentation/evidence audit with read-only git + file inspection only. NO docker,
  NO test runs, NO worktrees, NO register/ledger/CURRENT-STATUS edits. Independent regex
  credential scan; blob-hash and pin re-derivation at the L65 build pin.
- **HEAD pin:** review opened at `96961442437ac36ffc73e023b51622e560a3a3ec`; HEAD advanced during
  the window to `9509d3a166149fa6b28782aa042cda49833a7fed` (parallel lanes). All custody checks
  were re-run at the later pin; no commit in either window touches an L65 path.

## Overall verdict: **SOUND** on all four questions, with 3 fold-only advisories (none load-bearing)

Every substantive claim in the L65 receipt traces to its cited evidence or to independently
re-derived git objects; the receipt is notably honest about its cache-reuse limitation (verdict 3)
and about what it did NOT establish; the record coheres with the full H14 chain (L73/L86/L94/L111)
with no contradiction — downstream work narrowed the question without reversing any L65 claim; no
closure or acceptance-by-inference language appears anywhere; hygiene is clean and custody is
intact from landing to HEAD.

| Question | Verdict |
|---|---|
| Q1 claim backing | **SOUND** (all claims traced; advisories A-2/A-3 narrative-class, A-1 scan-count) |
| Q2 H14-chain coherence | **SOUND** (7 checks; L65's PASS preserved by orchestrator dispositions; H14 OPEN everywhere) |
| Q3 no-closure framing | **SOUND** (explicit no-closure; register untouched confirmed; no acceptance-by-inference) |
| Q4 hygiene + custody | **SOUND** (zero credential literals reproduced; byte-identity `5cea65a2`→HEAD confirmed; 1 fold-only advisory) |

## Q1 — Claim backing (full table in evidence 02)

Independent re-derivations (not mere re-reads):

- **Build-pin objects re-derived EXACT:** `14792366…b0c1b` is a valid commit; the three
  build-context blob hashes quoted in the receipt (Dockerfile `bc0596c6…`, dockerignore
  `d6abeeb3…`, pyproject `ebf7829a…`) match `git rev-parse <pin>:<path>` digit-for-digit.
  Dockerfile identical at `e17721d8` (L60 pin) — the "unchanged since e17721d8" claim CONFIRMED;
  L60 evidence file 02 lines 170–172 carry the same hashes at the cited line numbers.
- **Wheel-divergence explanation supported:** pyproject blob identical at both pins while
  `src/nexus` changed between them (3 files, 270 insertions re-derived — the ND-08 status-route
  work), so a different wheel from different source is exactly as expected; L60's wheel
  `1327341f…` (L60 receipt line 29) vs L65's `e6c44e2e…` (log 02 line 93) match the receipt.
- **Load-bearing digests are raw-preserved:** platform manifest `15b4c824…`, config `29c42e9d…`,
  attestation manifests `2d483059…`/`fbfee5fd…`, manifest lists `64e70d7b…`/`86558a9b…` all
  appear in the committed build logs' `#11 exporting` lines — the PASS/NOT-observed verdicts rest
  on preserved raw output, not narrative.
- **Verdict framing is scope-honest:** the "PASS (observed)" is explicitly a cache-stability
  observation (r2 fully cached; verdict 3 discloses this in the receipt AND in ev 04), and
  recomputation determinism is explicitly NOT established. L73's later NOT-digest-stable verdict
  therefore does not retroactively contradict anything L65 claimed.
- **Scope citations verified:** L47 receipt item 5 IS "build qualification NOT_RUN" (line 47);
  the L59 memo DOES name "a rebuild-and-compare slice is the smallest candidate" (line 54).

**Advisories (Q1, none load-bearing):**
- **A-1 (scan-record accuracy, fold-only):** the receipt's scan count ("53 long alphanumeric runs
  = 52 hex + 1 pip path") does not reproduce against committed content — this reviewer's scan
  finds 68 runs in the evidence dir (67 hex + 1 pip-path tail; 16 distinct hex values). The
  CLASSIFICATION and the "no credential literals" conclusion reproduce exactly; the count is
  threshold/regex-dependent and stale relative to the landed files (same class as L89-A6 /
  L113-A-1). Evidence 04.
- **A-2 (narrative-class fields):** RootFS layer list, config fields/Created, and build-record
  Refs are docker-inspect transcriptions (ev 04/05) without preserved raw inspect output —
  L89-A4 class. Mitigations: the load-bearing digests are raw-preserved (above); the first/last
  layers `ace34d1d…`/`5f70bf18…` are independently corroborated by L73's, L94's and L113's
  transcriptions of L65's values; the Created-identical fact is correctly explained as cache
  reuse (ev 04 line 28).
- **A-3 (wording, fold-only):** "both L65 builds agree with each other" on the wheel is
  cache-reuse identity (r2 cached r1's wheel layer), not an independent r2 observation — the
  receipt's own cache disclosure covers it; no independent r2 wheel capture exists.

## Q2 — H14-chain coherence (evidence 03)

Seven read-only checks against CURRENT-STATUS.md and the chain receipts:

1. The CURRENT-STATUS L65 landing entry (lines 2093–2116) transcribes the receipt
   item-for-item, including the cache caveat and "no H14 closure" — faithful, no drift.
2. The orchestrator's L73 disposition (lines 2527–2535) explicitly PRESERVES L65's
   platform-level PASS as scoped, records the fresh-rebuild question NEGATIVE for this
   toolchain, and keeps H14 OPEN with four named remainders — including the permanent
   middle-layer gap ("L65/L68 images gone"), which is exactly L65's own verified-cleanup
   consequence. Coherent.
3. L73's NOT-digest-stable finding does not contradict L65: L65 withheld recomputation
   determinism in writing (verdict 3 + NOT_RUN list). No reversal.
4. Config-identity nuance: L73 attributes cross-build divergence partly to per-build config
   `Created` stamps; L65's identical Created is a disclosed cache-reuse consequence, so no
   conflict.
5. L86 (`1e29bba5`, STILL-DIVERGENT) and L94 (SOUND-for-reframe, C1/C2 concern L86's own
   artifact-shape and isolation wording) change nothing in L65's claims; both corroborate
   image/preview continuity of the protected chain.
6. L111's SOUND review of L47 leaves the item-5 gap that L65 narrows; L65 explicitly declines
   to qualify the `c5796335857b` chain (receipt lines 96–100) — no conflict with L47's scope.
7. H14 remains OPEN at every fold through HEAD; nothing in the chain closes it or claims
   acceptance.

Verdict: **SOUND** — L65's record coheres with the chain; later work narrowed the question
without contradicting it.

## Q3 — No-closure framing

**SOUND.** The receipt states "This is a local build observation only; it is not H14 closure"
(lines 5–8); its Non-claims section (lines 94–107) withholds H14 closure, names the
`c5796335857b` chain as unrebuilt/unre-bound, and records register/status/ledger/src untouched;
the NOT_RUN list (lines 109–115) keeps five honest gaps open. No acceptance-by-inference or
certification language appears anywhere in the receipt or its six evidence files. Register
cross-check: the last commit touching `UX-ACCEPTANCE-REGISTER-v1.json` is `b6b18a92` (L11,
pre-dating L65's landing) — consistent with "register untouched" (evidence 01). The landing
commit subject itself carries "no H14 closure".

## Q4 — Hygiene + custody (evidence 04, evidence 01)

- **Credential scan (independent, reproduced):** ZERO credential-shaped literals across the
  receipt + all 6 evidence files. Hit classification (literals not echoed): the single
  assignment-pattern hit is the scan's own meta-text line in ev 06 §5 (pattern-list prose —
  self-reference class); all long runs are hex digests (16 distinct: git pins, image/manifest/
  config/attestation/wheel sha256) plus the one pip ephemeral wheel-cache path tail in log 02.
  The receipt's "no credential literals" conclusion reproduces; its run COUNT does not
  (advisory A-1 — fold-only).
- **Byte-identity custody: CONFIRMED.** `git diff --stat 5cea65a2..HEAD` restricted to the
  receipt path + evidence dir is EMPTY at both review checkpoints (`96961442` and `9509d3a1`);
  exactly one commit (`5cea65a2`) ever touches either path; that commit contains exactly the 7
  L65 files and nothing else. Custody INTACT.
- **Boundary confirmation:** this lane wrote EXACTLY two paths —
  `docs/web-control-centre/independent-review-l116-receipt-20261211.md` and
  `docs/web-control-centre/evidence/independent-review-l116-20261211/` (5 files, 01–05). No
  commits/pushes; no source/test/doc edits; no CURRENT-STATUS/ledger/register edits; no L113/
  L117/L118/L119 artifacts created or touched (L113's in-flight untracked receipt+evidence dir
  pre-existed and was left untouched); no worktrees, no test runs, no docker.

## Non-claims

- Single-reviewer audit by one agent; NOT an independent-agent review.
- No register change; no CURRENT-STATUS/ledger edit; no H14 closure claim; no acceptance by
  inference — H14 stays OPEN.
- No docker was run: image/container/worktree cleanup claims were checked for internal
  consistency and downstream corroboration (L73/L86/L94/L111 records) only, not re-verified live.
- All findings are ADVISORY to the orchestrator (A-1 scan-count, A-2 narrative-class inspect
  fields, A-3 wheel wording); none is load-bearing; none changes any verdict.

## Evidence index (`docs/web-control-centre/evidence/independent-review-l116-20261211/`)

| file | content |
|---|---|
| 01-pins-and-custody.txt | HEAD/landing/build-pin pins, blob re-derivations, wheel-divergence support, byte-identity diffs at both checkpoints, register/worktree cross-checks |
| 02-claim-backing-table.txt | Q1: every substantive claim of the L65 receipt traced (scope, pin/isolation, recipe, verdict table V1–V9, verdicts D1–D4, binding B1–B2, cleanup C1–C4, scan H1–H3) with BACKED/BACKED*/ADVISORY status |
| 03-chain-coherence-and-no-closure.txt | Q2/Q3: seven chain-coherence checks vs CURRENT-STATUS/L73/L86/L94/L111 + no-closure scan |
| 04-credential-scan.txt | Q4: independent two-pass scan, hit classification (no literals echoed), reproduction of the receipt's scan claim (A-1) |
| 05-verdicts-and-boundary.txt | Per-question verdicts, advisory summary, method limits, write-boundary confirmation |