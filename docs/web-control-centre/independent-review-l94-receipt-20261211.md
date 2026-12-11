# L94 independent-review receipt — soundness audit of the L86 source-date-epoch receipt (`1e29bba5`)

- **Lane:** L94 (VALIDATE) — independent soundness review. Single-reviewer audit; the
  orchestrator is sole committer; this lane made NO commits/pushes.
- **Date:** 2026-12-11.
- **Subject:** commit `1e29bba5f949b7385024ed448952362da43ba2a7` —
  `docs/web-control-centre/source-date-epoch-stability-l86-receipt-20261211.md` (215 lines)
  + `docs/web-control-centre/evidence/source-date-epoch-stability-l86-20261211/` (13 files).
  This is the verdict source for the pending orchestrator H14 blocker-report reframe
  (verdict STILL-DIVERGENT; epoch lever insufficient; R1–R4 downstream carriers).
- **Method:** documentation/evidence audit with read-only cross-checks only. NO docker
  builds, NO container starts/stops, NO worktree creation, NO test runs. Read-only
  `docker images`/`docker ps` inventory readback; git read-only queries; independent
  regex credential scan. No register change, no H14 closure claim.
- **HEAD pin:** review opened at `c0307711a6a707b001d06e93300f952ccbfdb6cd`
  (≥ expected `1dd88250`; includes L86 `1e29bba5`). HEAD advanced during the window
  (parallel lanes L90/L92/L93/L95 landing + status folds, final `d27acafb`); none touch
  L86 paths. Custody verified: `git diff 1e29bba5 HEAD -- <receipt> <evidence dir>` = empty
  (evidence 01).

## Overall verdict: **SOUND for H14-reframe consumption** — with 1 fold-only factual
correction recommended (C1) and 6 advisories. The core verdict STILL-DIVERGENT (epoch
builds diverge at layers 5–8 of 10; wheel builds byte-identical, 0/109 entries differ,
all stamped 1700000000 = 2023-11-14T22:13:20Z) is fully supported by committed evidence.
No H14 closure or acceptance-by-inference claim appears anywhere in the receipt or its
evidence; nothing in the receipt would license closing H14.

## Per-question verdicts

### Q1 — Core verdict soundness (epoch lever insufficient; divergence persists): **SOUND**

- Evidence 04: layers 0–4 and 9 MATCH (full identical a=b digests), layers 5–8 DIFFER.
  For layers 6–8 the committed b-side captures are truncated to 16-hex prefixes, but every
  prefix diverges from the full a-side digest within the first 8 hex chars, so DIFFER is
  independently confirmable from committed evidence alone — the verdict does not rest on
  unsampled tails (receipt limitation 5 holds; evidence 02 item 1).
- Evidence 06: W1 == W2 byte-for-byte (sha256 `b63b002b…`, size 318983), 0/109 entries
  differ; W3 (no-epoch) `7e274ea1…`, 109/109 differ vs W1. 1700000000 →
  2023-11-14T22:13:20Z independently recomputed EXACT.
- Timing coherence: config Created stamps 52.004 s apart, each inside its recorded build
  window; all four wall-clock mtimes independently converted EXACT (evidence 02 item 4).
- Build isolation: exactly one CACHED line per log (#5 WORKDIR /build), zero cached
  content steps; wheel rebuilt fresh in both builds.
- **C1 (factual error, fold-only, non-verdict-bearing):** receipt §7 and evidence 09
  item 1 claim "no manifest lists were produced" — FALSE per the lane's own logs:
  `#11 exporting manifest list sha256:c25fa1e0…` / `…ecf4113e…` plus attestation manifests
  in BOTH builds (logs 02/03; evidence 02). The image ids ARE manifest-list digests. The
  cleanup conclusion itself is independently verified (live readback: zero l86 residue,
  zero dangling), so this is an artifact-shape misstatement, not a residue failure.
  Recommend a fold-only correction in the H14 reframe.

### Q2 — R1–R4 carrier classification (observation vs inference): **SOUND**, 1 weak sub-chain, 3 advisories

Full table in evidence 03. Net: every carrier rests on at least one committed, independently
checkable observation; no carrier claim is invented; mechanisms are labeled as attribution.
The carrier analysis is, however, a **narrative record** of in-session probes (the
comparison script and raw outputs were not preserved — same class as L89 A4), and §9 does
not carry that caveat.

| carrier | status | note |
|---|---|---|
| R1 COPY dir mtimes [layers 5,6] | OBSERVED (committed digests/counts; mtimes recomputed) | mechanism label + daemon-version attribution INFERRED — see weak sub-chain |
| R2 pip install-time mtimes [layer 7] | OBSERVED at sampled level | full field tally TRUNCATED (disclosed); directories-only-sampling vs dist-info-wall-clock tension NOT disclosed in §9 |
| R3 config Created + History stamps | OBSERVED (config blobs committed; Created exact) | History sweep NARRATIVE |
| R4 useradd/mkdir dir mtimes [layer 8] | OBSERVED at sampled level (18-line tally committed) | unsampled tail generality INFERRED (disclosed) |

- **Weak sub-chain (inherits L89 A5):** the R1/R4 mechanism attribution to "BuildKit does
  not apply the epoch" rests on daemon BuildKit behavior asserted via the buildx CLIENT
  version (v0.39.0), which does not establish the daemon version. The H14 row must carry
  L89's qualifier: *"asserted, method not preserved."* L86 cites "BuildKit (buildx
  v0.39.0)" without the qualifier.
- **Advisory (under-claim, favorable):** logs 02/03 record the IN-IMAGE wheel digest
  directly and IDENTICAL across A and B (size=318786, sha256=`9f9c48ac7583…`) — direct
  observed evidence of in-image wheel-build determinism under the epoch. Receipt limitation
  4 ("in-image wheel stamping inferred, not directly observed") is true only for
  post-extraction stamp inspection and is MORE conservative than the lane's own logs. The
  orchestrator should know the in-image component is log-attested.
- **Advisory (imprecision):** evidence 07's "all sampled differing entries are DIRECTORY
  mtimes" sits in tension with "site-packages dist-info entries observed at wall-clock
  mtimes" (dist-info entries are files). Sampling artifact; disclosed truncation, but the
  tension is not surfaced in §9.
- **Advisory (minor under-claim):** receipt §4 says in-image pip/setuptools versions "not
  individually captured (not claimed)" — the in-image pip 25.0.1 IS observable from the log
  notice "25.0.1 -> 26.3.1" (02:132 / 03:130). setuptools genuinely not captured.

### Q3 — vs-L73 consistency (transcription of `e582fcb7`; A4 handling): **SOUND**, 2 advisories

Full check in evidence 04. Every transcribed number is faithful: L73 image `211e38c3…`;
first/last layers `ace34d1d784c…`/`5f70bf18a086…`; L73 wheel `9d3111c563ae…` size 318786;
**5/109 entries differ** (no-epoch, no-epoch, host probe); one cached WORKDIR step; base
`fd95fa22…1588db`; input blobs `bc0596c6`/`d6abeeb3`/`ebf7829a`/`9949060b`/`94f5be6d`
(all independently re-derived at `e582fcb7`, evidence 01). No number mismatch anywhere.

The 109/109-vs-5/109 distinction is handled correctly: L86's 109-differ is
epoch-vs-no-epoch on the same host; L73's 5/109 is no-epoch-vs-no-epoch; L86 evidence 08
states exactly this. No conflation in the receipt body.

- **Advisory (A4):** L86 cites "L73's finding that pip does not preserve wheel zip
  timestamps" (receipt 5.2; ev 08) WITHOUT flagging that L73's probes are narrative
  records (L89 A4; raw outputs unpreserved). Not an overclaim — L86's own evidence 07
  provides an independent wall-clock observation — but the citation inherits A4's caveat
  silently. The H14 reframe should cite both L73's probe and L86's carrier analysis as
  narrative-recorded.
- **Advisory (C2, fold-only):** receipt §4/evidence 05 claim "a stronger isolation than
  L73 had" — MISSTATED: L73 also had exactly one cached step and zero cached content
  steps; isolation was EQUIVALENT, not stronger (L73 receipt/evidence 04). Evidence 05's
  own parenthetical concedes the equivalence. Non-verdict-bearing.

### Q4 — No-H14-closure + limitations completeness/honesty: **ADVISORY**

- **No closure claims anywhere:** confirmed. §9 explicitly withholds H14 closure; no
  acceptance-by-inference language; cross-host untested ✓; L65/L68 middle-layer comparison
  impossible ✓; `ecf14d49`-vs-`ecf4113e` id discrepancy disclosed ✓; truncations disclosed ✓.
- **Honesty is mostly strong** — in one respect the receipt UNDER-claims (Q2 advisory:
  log-attested in-image wheel identity). That direction is safe.
- **Undisclosed items found (advisories):**
  1. C1 (manifest-list misstatement) contradicts the lane's own committed logs — an
     accuracy defect outside the limitations list (fold-only).
  2. The narrative-only status of the carrier analysis (script/raw outputs unpreserved) is
     disclosed in evidence 07's method lines but NOT carried into §9 limitations.
  3. The directories-only-sampling vs dist-info-wall-clock tension (evidence 07) is not
     surfaced in §9.
  4. The A5 daemon-version caveat is not carried (weak sub-chain, Q2).
- Net: the receipt is honest about its verdict-bearing claims; the gaps are in auxiliary
  prose and inherited caveats. ADVISORY, not WEAK — nothing load-bearing is unsupported,
  and nothing would license closure.

### Q5 — Hygiene + boundary: **SOUND**, 1 advisory

- **Independent credential scan** (evidence 05; two regex passes over all 14 committed
  files, verified identical to `1e29bba5`): ZERO credential literals, zero key blocks,
  zero URL-embedded credentials. Hit classification (literals not echoed):
  - `management.Dockerfile.dockerignore:15` — the dockerignore allowlist entry for the CSS
    file `tokens.css`: a FILENAME, false-positive class. Exactly the single non-self hit
    the receipt §8 claims. Reproduced.
  - Receipt lines 159–166 — §8's own scan-meta-text (heading + pattern-name prose): the
    self-reference class the receipt explicitly discloses. Reproduced.
- **Scan freshness (A6 pattern):** the §8 record is NOT stale — population (14 files),
  non-self hit count/location (1: dockerignore:15), and self-class all reproduce against
  the COMMITTED content. No L89-A6 defect.
- **Advisory:** unlike L73 (which preserved scan evidence file 11), L86 preserved NO raw
  scan output — the record exists only as receipt prose. Accurate and independently
  reproduced here, but single-source narrative (same class as L89 A3/A4).
- **Read-only docker readback** (evidence 06): zero l86 residue CONFIRMED live (no
  `l86-*` tags; zero dangling); protected images intact (`development` `c5796335857b`,
  `l60-v2` `19d54e1969b1` — match receipt); preview container continuity preserved;
  inventory delta vs receipt file 12 is EXACTLY one removed foreign tag
  (`nexus-management:l88-v1`, later parallel-lane teardown), zero additions. No
  `l86-wt` worktree in `git worktree list`.
- **Boundary confirmation:** L94 wrote ONLY its two deliverable paths —
  `docs/web-control-centre/independent-review-l94-receipt-20261211.md` and
  `docs/web-control-centre/evidence/independent-review-l94-20261211/` (6 files, 01–06).
  No commits/pushes. L88/L90/L92/L93/L95/L96/L97/L99 artifacts untouched (the L90/L93
  untracked files noted at lane start landed as `131a4753`/`f184ca28` via the orchestrator;
  L96/L97/L99 untracked artifacts are concurrent parallel-lane writes, not L94's). No
  CURRENT-STATUS/ledger/register edits, no repo source edits, no docker object changes,
  no worktrees created.

## Non-claims

- Single-reviewer audit; not an independent-agent review.
- No register change; no H14 closure claim; no acceptance by inference.
- All findings are ADVISORY to the orchestrator; C1/C2 are fold-only corrections the
  orchestrator may record when folding L94, per the sealed-receipt convention.
- This review did not rebuild anything; the epoch/wheel observations were re-derived from
  committed evidence and live readback only.

## Evidence index (`docs/web-control-centre/evidence/independent-review-l94-20261211/`)

| file | content |
|---|---|
| 01-custody-and-input-identity.txt | HEAD pin, custody diffs, input blob re-derivation at `e582fcb7`, worktree absence, PowerShell pipe-hash caveat |
| 02-internal-consistency-crosschecks.txt | Q1 cross-checks (verdict-supporting) + findings C1–C7 (contradictions/inaccuracies, none verdict-bearing) |
| 03-carrier-attribution-audit.txt | Q2 observed-vs-inferred carrier table for R1–R4 + flagged inference-as-observation candidates |
| 04-vs-L73-transcription-check.txt | Q3 item-by-item transcription table vs L73 receipt/evidence; 109-vs-5 distinction; A4/A6 handling |
| 05-credential-scan.txt | Q5 independent scan (two passes), hit classification, freshness check, raw-scan-preservation advisory |
| 06-docker-readback-and-boundary.txt | Q5 live docker readback (residue/protected images/preview continuity/inventory delta) + git boundary confirmation |