# L111 independent-review receipt — soundness audit of the L47 H14 image-qualification receipt (`4fa73187`)

- **Lane:** L111 (VALIDATE) — independent soundness review. Single-reviewer audit; the orchestrator is sole committer; this lane made NO commits/pushes.
- **Date:** 2026-12-11.
- **Subject:** landing commit `4fa73187f2ac07b98755a0b72746fc481b41be61` — `docs/web-control-centre/h14-image-qualification-l47-receipt-20261211.md` (90 lines) + `docs/web-control-centre/evidence/h14-image-qualification-l47-20261210/` (8 files). This is the ORIGINAL image-qualification record behind the H14 OPEN gate (epoch follow-ups: L73 `e582fcb7` → L86 `1e29bba5` → L94 review).
- **Method:** documentation/evidence audit with read-only cross-checks only. NO test runs, NO docker commands, NO worktrees, NO register/ledger/CURRENT-STATUS edits. Independent regex credential scan; git custody re-derivation; hexdump re-decode of evidence 05's script source.
- **HEAD pin:** review pinned at `55764d7e6928bf98eee362abf0ec38d49e2312d4` (`git log -1`). Landing `4fa73187` is a verified ancestor (`git merge-base --is-ancestor` exit 0; 96 commits between landing and HEAD).

## Overall verdict: **SOUND** on all four questions, with 3 advisories (none load-bearing)

Every substantive claim in the L47 receipt is backed by its cited evidence files; the receipt's honesty section is accurate and, in two places, MORE conservative than strictly required; the record coheres with the later H14 chain (L73/L86/L94) and is not contradicted by it; no closure or acceptance-by-inference language appears anywhere; hygiene is clean and custody is intact from landing to HEAD.

| Question | Verdict |
|---|---|
| Q1 claim backing | **SOUND** (19/19 claim groups verified; 2 minor advisories A-1, C3/F-1) |
| Q2 H14-chain coherence | **SOUND** (no drift; later work corroborates, never contradicts) |
| Q3 no-closure framing | **SOUND** (explicit no-closure; register D02 verified "hold" at HEAD) |
| Q4 hygiene + custody | **SOUND** (zero credential literals; byte-identity landing→HEAD confirmed) |

## Q1 — Claim backing (full table in evidence 02)

All 8 evidence files were read in full by L111. Nineteen claim groups were traced (C1–C19 in evidence 02); every one is SUPPORTED by the cited files. Highlights of independent re-derivations (not mere re-reads):

- **Evidence 05 hexdump re-decoded** (evidence 01): the 1352-hex-char string on file-05 line 71 decodes to exactly 676 bytes whose SHA256 is `17786ceb…` — matching the recorded HOST_SHA256, the byte-exact-transfer claim, and the current repo blob (`docker/run-runtime.sh` blob `cc3a0e2e…` identical at `4fa73187`, HEAD, and working tree; 676 bytes; SHA `17786ceb…`). The receipt's fidelity-resolution narrative (678→676 bytes, PowerShell re-encoding) is internally sound.
- **Ancestry substance verified**: `62b8b9fb` (evidence-era pin) IS an ancestor of `f5ddc4f7` (L47c lane pin) and of HEAD; `git diff --stat 62b8b9fb..4fa73187 -- src nexus tests` is EMPTY; all 7 intervening commits are docs-only (subjects and changed paths). The receipt's "no source/test changes intervened" claim holds.
- **Image/preview identity cross-links**: short ID `c5796335857b` (file 07) = prefix of the full sha256 in file 01; preview ID `4e3fe5827e9c…` in files 01/06/07 identical; timestamps mutually coherent (UTC/local conversions check out).
- **Honesty section (receipt lines 56–60) verified claim-by-claim**: EXIT=130 attribution IS inferred (evidence shows an unhandled-traceback surfacing, no expected-code statement); the container_transport.py host-pinning note IS a source-reading claim present in file 03; no image→commit binding exists in the evidence; no login was performed anywhere; file 06's `nexus-l46-case1` section IS empty (line 11 is the file's last line). Every caveat the receipt raises is real.

**Advisories (Q1):**
- **A-1 (omission, non-contradicting):** file 03 line 23 carries a `NO_ASSET_REF_FOUND` marker in the first-pass asset section; the receipt doesn't mention it. The receipt's asset claim rests on the explicit second-pass GETs (all 200), so nothing is overclaimed.
- **C3/F-1 (internal enumeration inconsistency):** receipt line 12 and evidence 07 line 11 say "5 docs-only commits intervened" listing `6bddbd4a, f5ddc4f7, 5a46ed34, 1dce9509, 8df48353`. But `git rev-list --count 62b8b9fb..f5ddc4f7` = **4**; `6bddbd4a` is NOT an ancestor of the pinned `f5ddc4f7` — it committed ~9 minutes later (01:38:32 vs 01:29:28 +0100) and is an ancestor of HEAD. The 5-set matches the range `62b8b9fb..6bddbd4a`. The substance (ancestor ✓, docs-only ✓, zero src/test drift ✓) is unaffected; the count/enumeration is inconsistent with the stated pin. Fold-only if the orchestrator restates it.

## Q2 — H14-chain coherence (evidence 03)

- **Ledger §2a** (lines 62/79/88): H14 = "formal qualification record pending… not yet an H14 closure claim"; the L47 record fits that slot exactly. Coherent.
- **CURRENT-STATUS**: the L47c landing entry (lines 1819–1832) mirrors the receipt item-for-item, including the EXIT=130 inference caveat and "register untouched — H14/D02 closures remain gated". The post-L73 disposition (lines 2527–2535) keeps H14 OPEN with build-side stabilization as the remaining lever — the same gap L47 marked NOT_RUN (item 5). Coherent.
- **L86** (`1e29bba5`, STILL-DIVERGENT): references the same protected image `c5796335857b…` and preview `4e3fe5827e9c` as intact — corroborating L47's retention/continuity records. L86's rebuild-divergence findings do NOT retroactively invalidate any L47 scoped PASS: L47 qualified the RUN SURFACE of an existing image and explicitly refused to claim build stability or image→commit binding (line 58) — the exact limit L86 later made concrete. **No contradiction, no drift.**
- **L94** (review of L86, SOUND-for-H14-reframe): its live readback also confirms the protected image and preview continuity intact at a later window. Nothing in L94 contradicts the L47 record.
- H14 remains OPEN across every fold through HEAD; the receipt claims nothing that later work reverses.

## Q3 — No-closure framing

SOUND. Receipt line 64: "a local run-surface qualification record only… does NOT close H14"; enumerated remainders (build-side qualification, native/Linux execution, real routing/VPN/NET_ADMIN, human-owner acceptance, register integration); explicit "no HOLD gate closes by inference"; D02 stated to remain HOLD. Verified at HEAD: register `UX-ACCEPTANCE-REGISTER-v1.json` D02 disposition = "hold" (line 50), unchanged; H14 is a ledger/CURRENT-STATUS gate id, not a register entry. No acceptance-by-inference language anywhere in the receipt or its evidence; the landing commit subject itself carries "register untouched".

## Q4 — Hygiene + custody (evidence 04, evidence 01, evidence 05)

- **Credential scan** (independent, two regex passes over all 9 files): ZERO assignment-pattern, JWT-shaped, private-key, token-assignment, or URL-credential hits. All 19 long-string hits are known false-positive classes — git pins, container IDs, image sha256, script/log SHA256 hashes, public base-image build-env hashes (GPG_KEY/PYTHON_SHA256), and the file-05 hexdump (decoded: script source, not a credential). The bootstrap token appears only as the file PATH `/var/lib/nexus/bootstrap-token`. The receipt's own scan claim (line 82) reproduces exactly. No literals echoed in this review.
- **Byte-identity landing→HEAD**: `git diff --stat 4fa73187..HEAD -- <receipt> <evidence dir>` = EMPTY. Both paths touched by exactly one commit (`4fa73187`); no later commit modified them. Custody INTACT.
- **Advisory F-3 (retro-verifiability):** all 8 evidence files + receipt landed in ONE commit, so git alone cannot prove files 01–06 were byte-unmodified between L47's original writes and L47c's landing (the append-only claim). Corroboration exists (CURRENT-STATUS landing entry; evidence 07's content consistent with 01–06 as committed), but the claim is era-record, not git-verifiable — same class as L106 A-4.
- **Boundary:** L111 wrote exactly the two dispatch paths (this receipt + `evidence/independent-review-l111-20261211/`, 5 files). Zero modifications elsewhere. Pre-existing parallel-lane untracked artifacts (L107/L108 dirs and receipt; later L109 dir and receipt appearing mid-window) were NOT touched, created, or removed. No commits, no pushes, no register edits, no docker, no test runs, no worktrees.

## Non-claims

- Single-reviewer audit; not an independent-agent review.
- No register change; no gate closure claim; no acceptance by inference — H14 stays OPEN, D02 stays HOLD.
- Live docker state was NOT re-verified by L111 (no docker in this lane's method); docker-dependent claims were checked for internal consistency and cross-file corroboration only (L94's later readback independently corroborates image/preview continuity).
- Findings are ADVISORY to the orchestrator: A-1 (unmentioned probe marker), F-1 (commit-count enumeration vs pin), F-3 (append-only retro-verifiability). None is load-bearing; none changes any verdict.

## Evidence index (`docs/web-control-centre/evidence/independent-review-l111-20261211/`)

| file | content |
|---|---|
| 01-custody-and-git-verification.txt | HEAD/landing pins, ancestry re-derivations, byte-identity diff, run-runtime.sh blob + hexdump re-decode, timestamp coherence, F-1/F-3 findings |
| 02-claim-backing-table.txt | Q1: 19 claim groups C1–C19 traced to evidence files, each with verification detail |
| 03-h14-chain-coherence.txt | Q2/Q3: ledger, CURRENT-STATUS, L86, L94 coherence checks; no-closure scan; register D02 verification |
| 04-credential-scan.txt | Q4: two-pass independent scan, hit classification (no literals echoed), receipt-scan reproduction |
| 05-boundary-and-verdicts.txt | Q4: L111 write boundary, untouched parallel-lane artifacts, subject-integrity confirmation |