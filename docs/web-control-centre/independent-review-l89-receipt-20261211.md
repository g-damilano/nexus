# L89 independent-review receipt — soundness audit of the L73 no-cache cause receipt (`e582fcb7`)

- **Lane:** L89 (VALIDATE) — independent soundness review. Single-reviewer audit; the
  orchestrator is sole committer; this lane made NO commits/pushes.
- **Date:** 2026-12-11.
- **Subject:** commit `e582fcb7` (`e582fcb7ba8823716cf40078efa19c86c50b2a2a`) —
  `docs/web-control-centre/nocache-cause-l73-receipt-20261211.md` +
  `docs/web-control-centre/evidence/nocache-cause-l73-20261211/` (11 files).
- **Method:** documentation/evidence audit with read-only cross-checks only. NO docker
  builds (L86 builds concurrently — deliberately not competed with); upstream source and
  issue verification via read-only fetches; `docker images/ps/volume/network ls` name/tag
  readback only; git read-only queries. No register change, no H14 closure claim.
- **Custody check:** `git show --stat e582fcb7` = exactly the receipt + 11 evidence files
  (779 insertions, no other paths). `git diff e582fcb7 HEAD -- <both paths>` EMPTY;
  working-tree receipt blob `78eb26aa…` == `e582fcb7` blob. Artifacts byte-identical
  between HEAD and `e582fcb7` (file 05 of this dir). Note: branch head moved during the
  audit (b72ab800 → bc1d5c9a, other lanes' landings); L73 paths unaffected.

## Overall verdict

**SOUND for consumption by the H14 blocker-report reframe**, with five ADVISORY findings
and one WEAK sub-chain (version attribution). No blocking defect found; no evidence file
contradicts the receipt; no credential literals anywhere in the 12 committed files.

## Per-question verdicts

### Q1 — Source-citation soundness: **SOUND** (2 minor advisories)

Cross-checked against `raw.githubusercontent.com/moby/buildkit/v0.35.1/...` (tag exists,
HTTP 200) — file 01 of this dir:

| Citation | Claim | Result |
|---|---|---|
| `convert.go:1500-1501` | RUN gets `llb.IgnoreCache` | VERIFIED EXACT (and `llb.IgnoreCache` appears exactly once in the whole file — RUN is the only convert.go op that can receive it) |
| `convert.go:1597-1654` | `dispatchWorkdir` emits `llb.Mkdir` File op, never IgnoreCache | VERIFIED EXACT (function spans 1597-1654; Mkdir with WithParents/WithUser/WithCreatedTime; no IgnoreCache) |
| `convert_copy.go:334-336` | COPY/ADD get IgnoreCache | VERIFIED, **off by one line** (actual 335-337) — advisory A1 |
| `edge.go:199-205` | `probeCache` refuses IgnoreCache ops | VERIFIED (signature at 199; refusal at 203-205) |
| `edge.go:641-650` | forced-rerun deps do not expose cache keys | VERIFIED; quoted comment matches verbatim (guard at 648-650) |
| file 02: `convert.go:512-514`, `edge.go:588`, dockerui `IsNoCache` semantics | per-stage ignoreCache; root-edge skip; empty `--no-cache` = all stages | ALL VERIFIED (`IsNoCache` at `dockerui/config.go:503-512`; `[]string{}` "means all stages" at line 223) |
| file 02: master behaves the same | not version-specific | VERIFIED (master `dispatchWorkdir` at same line 1597; Mkdir, no IgnoreCache) |

Upstream issues (file 02 of this dir): **docker/buildx#2387** (closed+locked, "docker build
--no-cache uses cache anyway"), **docker/buildx#2525** (closed tracking issue — tonistiigi
closed #2387 "in favor of" it), **moby/buildkit#5644** (open — tonistiigi verbatim: "CACHED
… really means 'This step did not need to run'"), **moby/buildkit#4437** (open — "--no-cache
always invalidates COPY and ADD"). All real, on-topic; specific claims about them (lock
state, authorship, tracking relationship) verified. **Advisory A2:** the `DOCKER_BUILDKIT=0`
workaround appended to the thaJeztah attribution in file 02 comes from a different thread
comment (777dimas, 2024-12-11), not thaJeztah's 2023-07-31 comment — minor attribution
imprecision; the paraphrase of thaJeztah's actual comment is accurate. No mis-citation of
issue numbers (the receipt cites #2387 correctly).

### Q2 — Internal consistency: **SOUND** (2 minor advisories)

File 03 of this dir. All receipt claims traced to evidence:
- Build log shows exactly ONE cached step (#5 WORKDIR /build), all content steps fresh —
  VERIFIED in file 03 (lines 19-20 vs 27-107).
- Digest table (base MATCH; manifest/config/wheel DIFFERS; first/last rootfs MATCH; middle
  unverifiable) — VERIFIED against file 04, and file 04's L65/L68 reference digests are
  faithful transcriptions of the L65/L68 receipts (all 11 values cross-checked).
- File 07 layers[0]/layers[9] match L65's recorded first/last exactly; Created
  08:53:48Z falls inside the recorded build window 08:53:22-08:54:06 UTC — timeline
  internally consistent (Created/LastTagTime/Identity monotonic).
- Double-build probe facts (size 318983 both, digests differ, 5/109 dist-info entries
  timestamp-divergent) — consistent between file 04 A2 and file 05, with file 05's explicit
  caveat that the probe establishes mechanism, not byte-parity with the image wheel.
- **Advisory A3:** build timing (~43.8 s) and exit 0 rest solely on file 05's provenance
  record — file 03's raw log has no timestamps/exit line. Single-source but honestly cited.
- **Advisory A4:** both probes (host wheel probe; in-image mtime probe at 08:53:41 UTC) are
  recorded as narrative in files 04/05 with specific numbers, but their raw outputs were not
  preserved as evidence files (probe dirs removed). The mechanism claim is plausible and
  source-consistent, yet not independently re-derivable from the committed evidence.

No claim in the receipt lacks an evidence-file anchor (exception: Q3's version chain, below).
No evidence file contradicts the receipt.

### Q3 — Version attribution ("BuildKit v0.35.1 bundled with Docker Desktop 29.10.1"): **WEAK chain**

- File 01 line 50 records `docker buildx version: v0.39.0 …` — that is the **buildx client
  plugin** version; it does NOT establish the daemon-side BuildKit version (with the docker
  driver, BuildKit runs inside dockerd; buildx version reports the plugin, a different
  version string).
- The assertion "BuildKit version: v0.35.1" (file 01 line 52; file 05 lines 33-34) has NO
  captured command output or cited source behind it in any evidence file — no
  `docker buildx inspect`, no `docker version` server-components excerpt, no Docker Desktop
  release-notes reference is preserved.
- The receipt's open item 4 ("patch level beyond the version string is not independently
  verified") partially acknowledges the gap, but its wording presumes the version STRING
  itself is established — the evidence does not show how.
- **Mitigation (why this does not sink the receipt):** the source-level mechanism was
  independently verified at tag v0.35.1 AND on master (identical `dispatchWorkdir` behavior),
  so the causal explanation is robust to modest version drift; and the receipt's verdict
  ("fresh builds NOT digest-stable on this toolchain") is an empirical observation that does
  not depend on the exact BuildKit version. Recommendation: the H14 row should carry the
  version attribution as "asserted, method not preserved" rather than "verified".

### Q4 — Open-items honesty: **SOUND** (1 advisory)

Tested each listed item (file 03 of this dir):
- Item 1 (middle layers): honestly open — L65's receipt indeed recorded only "10 layers,
  ace34d1d… → 5f70bf18…" (count + first/last); per-layer comparison impossible post-hoc.
  Not over-stated.
- Item 2 (SOURCE_DATE_EPOCH): correctly listed as untested by L73; L86 is testing it
  separately — L89 did not duplicate (L86's images `l86-epoch-a`/`l86-epoch-b` observed in
  readback, untouched).
- Item 3 (cross-host), item 6 (raw attestation field diff): honestly scoped.
- Item 5 (Config.History/diff_ids): supported — file 08's inspect-derived Config section
  genuinely contains no History/diff_ids fields.
- Item 4 (patch level): see Q3 — **Advisory A5:** the open-items list should additionally
  note that the METHOD establishing the bundled BuildKit version string is not preserved
  (currently item 4's wording presumes the string is established). Nothing else material is
  missing; nothing listed is over-stated as open.

### Q5 — Credential hygiene + boundary: **SOUND** (1 advisory)

File 04 of this dir (independent re-scan, all 12 committed files):
- ZERO credential literals, key blocks, tokens, or URL-embedded credentials. The ONLY hit
  class is the pattern word "credential": receipt lines 110/113/130 (heading, body,
  evidence-index line — the known false-positive class, confirmed) and file 11's own
  pattern-text lines (self-excluded by L73, correctly). Evidence files 01-10: zero hits.
- **Advisory A6:** file 11's scan RECORD is stale vs the committed receipt — it claims
  "1 raw hit" at "line 124" and "51642 total bytes", but the committed receipt has three
  pattern-word lines (110/113/130) and the true scanned total is 51926 bytes (43122
  evidence + 8804 receipt). The 284-byte/6-line delta indicates the scan ran against a
  slightly shorter draft predating the final receipt (file 06 notes the receipt was written
  after it). Substance unaffected; record precision affected.
- Cleanup claims self-consistent with read-only readback (file 05 of this dir): no l73-*
  images/containers/volumes/networks; `nexus-management:development c5796335857b` and
  `nexus-management:l60-v2 19d54e1969b1` present with unchanged IDs; preview container
  `4e3fe5827e9c` Up on 127.0.0.1:8765->8766/tcp; `git worktree list` has no l73 entry
  (consistent with the removal claim). Not re-checked (zero-impact): the health-endpoint 200
  and the probe-temp-dir removal.
- Boundary: L89 touched ONLY this receipt + `evidence/independent-review-l89-20261211/`
  (files 01-05). No source/test/doc edits, no CURRENT-STATUS/ledger/register edits, no
  other-lane artifacts created (L85/L86/L88 untouched; `H:\nexus-l86-wt` never entered).
  No credential literals written by this lane.

## Advisory summary (for the orchestrator)

- **A1** `convert_copy.go` citation off by one line (334-336 vs actual 335-337); logic verbatim correct.
- **A2** `DOCKER_BUILDKIT=0` workaround attribution in file 02 imprecise (thread comment, not thaJeztah's).
- **A3** Build timing/exit single-sourced (file 05 only; raw log lacks timestamps).
- **A4** Both probes narrative-recorded; raw probe outputs not preserved.
- **A5** Open-items list should note the version-string-establishing method is not preserved (Q3).
- **A6** File 11's scan record stale vs the committed receipt (hit count/line pointer/byte total); substance clean.

## Non-claims

Single-reviewer audit (not independent-agent multi-review); no docker builds performed; no
register/CURRENT-STATUS change; no H14 closure claim; all findings advisory to the
orchestrator, who remains sole committer.

## Evidence index

| File | Content |
|---|---|
| 01-source-citation-crosscheck.txt | upstream v0.35.1 + master line-range verification, IsNoCache semantics |
| 02-upstream-issues-verification.txt | the four cited GitHub issues: titles, states, comment verification |
| 03-internal-consistency-crosschecks.txt | receipt-vs-evidence tracing, L65/L68 digest cross-check, timeline, file 11 discrepancy |
| 04-credential-scan.txt | independent credential scan of all 12 committed files |
| 05-docker-readback-and-custody.txt | read-only docker/git readback, cleanup claims, byte-identity, version-chain analysis |