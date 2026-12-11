# L113 Independent Review Receipt — L73 nocache-cause lane (2026-12-11)

Lane: L113 (VALIDATE). Role: single-reviewer read-only soundness audit of the L73
nocache-cause receipt (`docs/web-control-centre/nocache-cause-l73-receipt-20261211.md`,
evidence dir `docs/web-control-centre/evidence/nocache-cause-l73-20261211/`), part of the
H14 image/reproducibility chain. Method: read-only git + file audit only — NO docker, NO
test runs, NO worktrees, NO commits (orchestrator is sole committer). Nothing was rebuilt;
all re-derivations come from committed evidence plus read-only git.

Pins: review opened at `bb5fec44715fa89d38bfcc3a7afec0af3fffc799` (branch
`feature/web-control-centre-v01`); L73 landed at `e582fcb7ba8823716cf40078efa19c86c50b2a2a`;
L73 build pin `210aac99e0b685a368a0c330bf26f38579e92e39`.

## Per-question verdicts

| # | Question | Verdict |
|---|----------|---------|
| Q1 | Claim backing — every substantive claim checked against cited evidence | **SOUND** (4 fold-only advisories, none verdict-bearing) |
| Q2 | H14-chain coherence, incl. L94-C2 "equivalent isolation" accuracy | **SOUND** — L94-C2 accurately describes what L73 recorded; chain coheres, H14 stays OPEN |
| Q3 | No-closure framing | **SOUND** — zero closure/acceptance claims anywhere in the receipt; 6 honest open items |
| Q4 | Hygiene/custody (scan + byte-identity + write boundary) | **SOUND** (one advisory: scan meta-record stale vs landed receipt; conclusion still reproduces) |

## Q1 — Claim-backing table (summary; full table in evidence 02)

All 20 enumerated claims were checked. Load-bearing claims verified digit-for-digit:

| Claim | Verdict | Basis |
|-------|---------|-------|
| C7: exactly one cached step (#5 WORKDIR), zero cached content steps | BACKED | ev 03 re-audited line-by-line; single CACHED line |
| C8: BuildKit v0.35.1 `llb.IgnoreCache` scope (RUN/COPY only, not WORKDIR) | BACKED* | ev 02 source citations internally consistent and predictive of the observed pattern; upstream not re-fetched in this lane (stated limit) |
| C11: comparison table (base MATCH; manifest/config/wheel DIFFERS; RootFS 10 layers first/last MATCH L65) | BACKED | L65/L68 values re-verified against their own receipts; L73 values against ev 03/07; all exact |
| C12: config Created per-build inside the recorded build window | BACKED | timing arithmetic independently recomputed and confirmed |
| C16: fresh recomputation NOT digest-stable; "difference with established cause, not a defect claim" | BACKED | follows from C11–C15, correctly scope-hedged |
| C17: six open items | BACKED | each matches its evidence; item 2 later answered by L86 (STILL-DIVERGENT), item 1 recorded permanent |

Advisories (fold-only, non-load-bearing):

- **A-1** — scan meta-record stale: ev 11 records 1 raw hit at receipt line 124 / 51642 bytes, but the landed receipt has 3 pattern-word lines (110, 113, 130) and the boundary is 51926 bytes; the scan ran against an earlier draft. The conclusion (0 literals, clean) still reproduces under this review's independent scan (evidence 04).
- **A-2** — pin-label transposition: receipt line 11 / ev 01 line 17 attach `3f4c643b` to L65 and `14792366` to L68; the lane receipts say the opposite (L65 pin `14792366…`, L68 pin `3f4c643b…`). Substantively inert — all five build-input blobs are byte-identical at all four pins (independently re-derived), so comparability holds regardless of labeling (evidence 01).
- **A-3** — narrative-record classes: build window/exit-0 and BuildKit version ("re-verified in build log header" — the committed log carries no such line), the controlled wheel probe, in-image mtime probe, and cleanup live-state items are recorded in evidence prose with raw captures not preserved (L89/L94-A4 class). Direction is consistent with independent observations elsewhere (L86 cadence, L94 live readback); the receipt already discloses the BuildKit binary patch-level limit.
- **A-4** — receipt line 14 "stronger isolation than L68": route-level framing; L68 and L73 had identical cache profiles (L73's own ev 04 line 11 concedes "same single cached step, same cause"). Same wording class L94-C2 corrected in L86 — non-load-bearing here since the verdict rests on the zero-cached-content-steps fact.

## Q2 — H14-chain coherence

- **L94-C2 verification: ACCURATE.** L94 says L86's "stronger isolation than L73 had" misstates the facts because L73 also had exactly one cached step (#5) and zero cached content steps, making isolation EQUIVALENT. What L73 recorded supports this exactly (receipt lines 43-44; ev 03 single CACHED line; ev 04 line 11 concession). L94's characterization of L73 is faithful (evidence 03).
- L73 never claims stronger isolation than L86 (L86 postdates it), so no forward-inconsistency.
- Chain state cross-checked read-only: L65 (not digest-stable, middle-layer gap open) → L68 (invalidated by stop-rule) → L73 (cause established; not digest-stable; no closure) → L86 (epoch insufficient; STILL-DIVERGENT) → L94 (SOUND-for-reframe, C1/C2). Orchestrator disposition "H14 stays OPEN" and the permanent middle-layer gap (CURRENT-STATUS 2507-2543) are consistent with every link. No over-reach detected downstream of L73.

## Q3 — No-closure framing

SOUND. The receipt makes no H14 closure, reproducibility-closure, acceptance, or
certification claim anywhere (verdict lines 20-21; limits section 79-91). The verdict
"DIFFERENCES RECORDED" with "cause established at source level" is precisely scoped:
cause of the WORKDIR cache-hit is established for BuildKit v0.35.1 on this host; image
digest stability is explicitly NOT achieved and remains open. All six open items are
honest, evidence-matched, and none was later silently converted into a claim by
downstream receipts (L86/L94 preserved the gap).

## Q4 — Hygiene / custody

- **Credential scan: CLEAN — conclusion reproduces.** Independent pattern scan over
  receipt + evidence files 01-10: zero credential-shaped literals; only the pattern word
  "credential" in scan-meta prose (3 lines). `GPG_KEY=…` in ev 08 is the python base
  image's public env value — known false-positive class, classified not echoed. Caveat:
  L73's scan RECORD is stale (advisory A-1, evidence 04).
- **Byte-identity custody: CONFIRMED.** `git diff --stat e582fcb7..HEAD` restricted to
  the two L73 paths is EMPTY at every checkpoint during this review (including final
  `96961442`); zero post-landing commits touch either path; ls-tree blob IDs for all 12
  paths identical at landing and at HEAD (evidence 01).
- **Write boundary: CONFIRMED.** L73's landing commit contains only the receipt + 11
  evidence files, all docs. This lane wrote EXACTLY two paths (this receipt + evidence
  dir `independent-review-l113-20261211/`, files 01-04). Pre-existing untracked artifacts
  of parallel lanes (L107/L109/L110/L111/L112/L115) were not touched. No register, no
  CURRENT-STATUS, no source/test files modified.

## Non-claims

- Single-reviewer audit by one agent; NOT an independent-agent review.
- No register change; no CURRENT-STATUS edit; no closure or acceptance claim — all
  findings are ADVISORY to the orchestrator.
- H14 remains OPEN. Nothing was rebuilt, re-run, or executed; upstream BuildKit source
  was audited for internal consistency only, not re-fetched.
- Findings A-1…A-4 are fold-only suggestions; disposition rests with the orchestrator.

## Evidence index (this lane)

| File | Content |
|------|---------|
| 01-custody-and-pin-verification.txt | pins, ancestry, blob identity at 4 pins, custody diffs, label transposition, ev 09/10 delta |
| 02-claim-backing-table.txt | full C1-C20 claim enumeration with cited-evidence checks |
| 03-h14-chain-analysis.txt | L94-C2 verification, isolation-profile comparison, chain-state cross-check |
| 04-credential-scan.txt | independent scan method/results, A-1 discrepancy detail, this-lane boundary check |
