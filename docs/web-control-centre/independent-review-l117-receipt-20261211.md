# Independent review (lane L117, VALIDATE) — nocache-reproducibility receipt (L68, `bd0ec57b`)

Date: 2026-12-11. Branch: `feature/web-control-centre-v01`.
Review HEAD pinned at start: `96961442437ac36ffc73e023b51622e560a3a3ec`.
Reviewed artifacts: `docs/web-control-centre/nocache-reproducibility-l68-receipt-20261211.md` +
`docs/web-control-centre/evidence/nocache-reproducibility-l68-20261211/` (8 files, all enumerated and read).
Position in chain: middle link of H14 image/reproducibility chain (L47 → L65 → **L68** → L73 → L86 → L94).
Read-only audit: no commits, no pushes, no register/ledger edits, no test runs, no docker (images gone).
Findings are advisory to the orchestrator; single-reviewer audit, not independent-agent certification.

## Overall verdict: **SOUND** (all four questions SOUND; two fold-only advisories, no verdict impact)

## Q1 — Claim backing: **SOUND**
Every substantive claim traced to cited evidence; key identity claims independently re-derived from git
(evidence `00`, `01` in my dir):
- Headline INVALIDATED verdict: evidence 02 lines 19–20 literally show `#5 [2/7] WORKDIR /build` /
  `#5 CACHED` despite `--no-cache`; exit-0 build; all content steps fresh (02 lines 27–107). ✓
- Pin/isolation: lane-start pin `3f4c643b` (L64 ND-04) confirmed; ancestry `5cea65a2 → 3f4c643b` true;
  diff `14792366..3f4c643b` re-derived as docs/scripts/tests-only; all five build-context identities
  (src tree `94f5be6d…`, pyproject `ebf7829a…`, README `9949060b…`, Dockerfile `bc0596c6…`,
  dockerignore `d6abeeb3…`) re-derived identical at both pins via `git ls-tree`. ✓
- Comparison table: every row matches evidence 03 and the L65 evidence file (wheel `e6c44e2e…` vs
  `e466fefe…`, both size 318786; base identical; platform/config/attestation/manifest-list differ);
  exported digests match 02 lines 112–119; 1.14MB context matches L65 r1/r2 logs. ✓
- Cleanup/preview claims: internally consistent across 00/00b/05 (rmi id == manifest-list id in 02);
  docker state not re-runnable (images gone) — accepted as recorded, honestly scoped. ✓
- **Unsupported claims: none found.**

## Q2 — H14 chain coherence: **SOUND**
- Receipt matches CURRENT-STATUS's L68 landing entry (`bd0ec57b`, lines 2197–2220) element-for-element.
- L73's cause analysis (WORKDIR = `llb.Mkdir`, never receives `llb.IgnoreCache`) explains the receipt's
  observed #5-cached/#10-fresh split without contradicting it — the receipt correctly declined to
  investigate the cause ("not investigated here"). No retroactive conflict.
- L86's disclosed limitation "L65/L68 middle-layer comparison impossible (images gone)" is consistent
  with the receipt's own cleanup record (tag removed). Informational note: the images-gone statement
  lives in L86's landing note (line 2746), reviewed by L94; L94's C2 correction concerns L86's
  "stronger isolation" wording, not this receipt.
- H14 stays OPEN in every later entry (2531, 2692, 2742); the receipt never claims closure. ✓

## Q3 — No-closure framing: **SOUND**
No register change, gate closure, or acceptance by inference is claimed anywhere: explicit
non-claims (receipt lines 103–114) state no H14 closure, no reproducibility verdict (the stop-rule
fired; "it did not run"), L65's NOT_RUN items remain open, register/status/ledger untouched.
`bd0ec57b` touched only 9 docs paths — verified.

## Q4 — Hygiene + custody: **SOUND**
- Custody: receipt + evidence landed solely at `bd0ec57b` (2026-12-11 08:15:45 +0100, 9 files/861
  insertions); `git log -- <path>` shows no other touching commit; `git diff --stat bd0ec57b..HEAD`
  for both paths is EMPTY → byte-identical landing→HEAD. ✓
- Independent credential scan (evidence `02` in my dir): no credential literals in receipt or any of
  the 8 evidence files. 40 unique long runs recount exactly: 28 sha256 digests (64-hex) + 7 git SHAs
  (40-hex) + 4 pre-existing docker name identifiers (32-hex) + 1 container-internal pip cache path
  hash (50-hex). Pattern hits are self-referential labels inside evidence 06 (which excluded itself
  from its own scan and disclosed that). Known false-positive classes classified, not echoed. ✓

## Advisories (fold-only; orchestrator discretion)
- **A-1**: evidence `06-credential-scan.txt` line 21 says the 12 non-64-hex runs are "all 40-hex";
  the pip wheel-cache run is 50 hex chars. Totals (12; 28+12=40) correct; descriptor imprecise only.
  No effect on the no-credentials verdict.
- **A-2**: dispatch-prompt attribution nuance — "L94 C2 notes … images gone" actually maps to L86's
  disclosed limitation (CURRENT-STATUS line 2746) as reviewed by L94. Record-keeping only; no bearing
  on the receipt under review.

## Non-claims
Single-reviewer audit (L117); no register/status/ledger change; no closure claims of any kind;
no test runs, no docker operations; findings advisory to the orchestrator, who is sole committer.

## Evidence index (this review)
`docs/web-control-centre/evidence/independent-review-l117-20261211/`:
`00-git-custody-checks.txt`, `01-claim-backing-trace.txt`, `02-credential-scan-l117.txt`,
`03-chain-coherence.txt`.
