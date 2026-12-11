# Independent review of L88 receipt (lane L95, VALIDATE) — 2026-12-11

**Overall verdict: SOUND** (with 4 minor advisories; none affects any substantive claim). Advisory only — no register change, no H02 closure, single-reviewer audit.

## Pin and provenance

- Session-start HEAD pinned: `1dd88250a4ff35bcd687afba28742ad72a4401fa` (expected landed commit). During review HEAD drifted to `f184ca28` (concurrent L90/L93 orchestrator commits — untouched by L95).
- `git diff --name-only 1dd88250 HEAD`: zero L88 paths — receipt and evidence dir byte-identical across the range. **CONFIRMED.**
- Read-only audit only: `git`, file reads, `docker ps/inspect/images`, `docker volume ls`, `Get-NetTCPConnection`, one read-only `GET /health` against preview. No mutations of any kind.

## Per-question verdicts

### Q1 — Timing basis: **SOUND** (advisory A1)

Arithmetic verified against evidence 03: first chunk sent `12:22:38.5177225`, kill issued `12:22:40.0935837` → Δ = **1575.86 ms ≈ 1576 ms** (receipt's claim exact). 48 bytes at 8 bytes/250 ms = 6×250 = 1500 ms + ~76 ms overhead — coherent with "mid-drip at step 6, 48/114". Container exited 137, oom=false, finished `11:22:40.7228Z`. The drip-body technique rationale holds: with kill delivery ≥ observed ~629 ms (and the cited 1.1 s probe calibration), a send-then-kill would land after the ~58–61 ms scrypt and post-commit; the drip kept the handler inside request-body reading, and the connection aborted at offset 64 (< 114), so scrypt never ran → pre-commit. **W1 classification sound**: kill landed mid-request-body, nothing committed, confirmed independently by evidence 04's recorded listing.

- **A1 (advisory):** the 1.1 s kill-delivery probe and the 5-run scrypt calibration are disclosed as lane measurements but their raw outputs are not preserved in evidence 01–07; observed delivery in this run was ~629 ms (kill issue → container finished). Conclusion unaffected either way (even 1.1 s delivery lands ~2.7 s into a ~3.3 s drip).
- Also noted, not a defect: the drip write failed at offset 64 rather than 48 because two more chunks went out during the ~630 ms kill-delivery gap; consistent, and the receipt's "48/114" refers to kill-issue time.

### Q2 — Post-kill state claims: **SOUND** (advisory A2)

Method is recorded ("read-only inspector containers" — the only sound approach for an exited container; docker exec is impossible). Crucially, the absence claims rest on a **recorded full listing** (names/owners/modes/sizes: `.management.lock`, `configuration.json`, `credential.key`, `diagnostic-history/`, `instance-id`, logs, `profiles/`) plus explicit `MARKER_ABSENT / AUTHJSON_ABSENT / BOOTSTRAP_TOKEN_ABSENT / BOOTSTRAP_AUTH_ABSENT / pending-file count: 0` checks — **not bare absence-of-output**. Volume linkage is corroborated: instance-id sha256 `ab45a8e5...` identical pre-kill (03) and post-kill (04). Bootstrap-file absence is correctly attributed to login consumption (03's post-login listing), not the kill.

- **A2 (advisory):** the inspector container's invocation line (run/mount flags) is not preserved verbatim in 04; only its output is. The hash match makes the volume linkage sound regardless.

### Q3 — Resume vs spec lines 29/110: **SOUND** — neither overclaim nor underclaim

Read both lines directly:
- Line 29 contains "Resume by exact installation identity and phase, not by blind rerun." Receipt's "consistent with line 29 **for the W1 window**" matches evidence exactly (identity sha256 preserved across kill+restart; phase re-derived from persisted state → bootstrap + fresh token + setup_required; idempotent retry completed). Scoped correctly.
- Line 110 (ND-03 oracle): "fresh and existing/conflict/failed install, idempotent retry, restart and reboot; prior workloads unchanged." The receipt's "consistent with ND-03 for this window" is honest because it explicitly discloses that only `docker restart` on an existing container was exercised and launcher/systemd/reboot paths are untouched.
- Fresh-bootstrap-token regeneration is labeled as observed behavior ("regenerated per prepare_state"), **not** claimed as spec-sanctioned. Correct handling. (Line 31's "credentials survive restart" concerns configured credentials, none of which existed pre-commit — no tension.)

### Q4 — W2 disclosure + evidence-07 scrub: **SOUND**

W2 is bounded honestly in three places (§3, §6, §9): ms-wide, not deterministically reachable with this harness, source-level observation only, not executed — no W2 result is claimed anywhere. Independent scan of files 01–07 (regex `[A-Za-z0-9_-]{32,}`) found only: git SHAs, Docker container/image IDs, sha256 digests, the instance-id hash (recorded evidence), filenames, and the `REDACTED-CREDENTIAL-LITERAL-SCRUBBED-BY-L88` marker (2× in 05, matching the disclosed session+csrf scrub; 1× in 07 disclosure). **No credential-shaped literal remains; scrub disclosure is complete; no undisclosed secret anywhere.** CLEAN — independently confirmed.

### Q5 — Cleanup + continuity + hygiene: **SOUND** (advisory A3)

Cross-checked against current read-only docker state:
- `nexus-l88-a` / `nexus-l88-vol` / `l88-v1` image: all absent; port 18774 has no listener; `H:\nexus-l88-wt` absent (worktree list clean, `Test-Path` False). Zero residue. **CONFIRMED.**
- Preview `4e3fe5827e9c...`: running, StartedAt `2026-12-11T01:22:48.359897483Z` — identical to evidence 01/06 (never restarted); `/health` 200; port map 127.0.0.1:8765→8766. **CONFIRMED untouched.**
- Protected images intact: `development c5796335857b`, `l60-v2 19d54e1969b1`. **CONFIRMED.**
- **A3 (advisory, hygiene):** receipt §5's Phase A timestamps are mis-transcribed — receipt says `12:20:54/12:20:56/12:20:57` and readiness "1005 ms"; evidence 03 records `12:22:34.6/12:22:36.8/12:22:37.8` and "1020 ms" (~101 s and 15 ms off). All Phase B/C times in the receipt match evidence exactly. No substantive claim depends on the Phase A block; evidence 03 remains authoritative. Recommend the orchestrator note this in any future reframe consuming these times.

- **A4 (advisory):** the receipt's §2 lane pin `eb49dfa9` differs from the review-expected landing pin `1dd88250` — this is by design (L88 built from the dispatch-era pin in a detached worktree, with ancestor proof and no build-relevant path drift recorded in evidence 01); noted only so the reframe consumes the correct provenance chain.

## Boundary confirmation

L95 wrote exactly two paths: `docs/web-control-centre/independent-review-l95-receipt-20261211.md` and `docs/web-control-centre/evidence/independent-review-l95-20261211/01-review-checks.txt`. Pre-existing dirty state (`CURRENT-STATUS.md` modification, L90 receipt+evidence dir) belongs to other lanes/orchestrator and was not touched. No commits, no pushes, no source/test/doc/register edits, no docker mutations, no worktree creation, no other-lane artifacts created.

## Non-claims

Single-reviewer audit (not independent-agent multi-review); no register disposition; H02 stays NOT_RUN; findings advisory to the orchestrator only.

## Evidence

`docs/web-control-centre/evidence/independent-review-l95-20261211/01-review-checks.txt` — all verification outputs (arithmetic, spec-text checks, independent credential scan, current docker state, boundary record).