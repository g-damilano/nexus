# L122 — Independent review of the L45c installed-browser full-replay receipt (2026-12-11)

Lane: L122 (VALIDATE), **single-agent review**. Orchestrator is sole committer; **this lane made no git commits or pushes**. Method: read-only git + file audit only — no docker, no network, no test runs, no worktrees, no register/CURRENT-STATUS/ledger/source/test edits.

Subject: `docs/web-control-centre/installed-browser-replay-full-l45c-receipt-20261211.md` (landed `fd7838eb`, sha256 `38B42585…22AB` at review) + evidence dir `docs/web-control-centre/evidence/installed-browser-replay-full-l45c-20261211/` (13 files: 10 JSON + 3 PNG; sha256 inventory in `evidence/independent-review-l122-20261211/artifact-inventory-sha256.txt`).

Custody: HEAD pinned at review start `fd08cfd4b00d46a4cb173a1bea129dc6a5ee9f82`; HEAD moved during review by orchestrator commits (`26bf149d` status fold + L121/L122/L123 dispatch, `25a6a158` docs L118 review, then `fe9993e5` L123 review, `128a7f7c` L120 review, `36b4a339` status reconcile, `998dce70` docs L121 ND05 integration + status fold) → last checked pin `998dce70`. Subject paths **byte-identical landing→HEAD**: single-commit log `fd7838eb` for both paths; full byte-identity (diff/log/status empty) verified at `fd08cfd4`, `25a6a158` and `36b4a339`; at `998dce70` verified subject-untouched via `git log 36b4a339..HEAD -- <subject paths>` EMPTY. No intervening commit touches the subject at any checked pin. 66 commits in range at `25a6a158` (64 at initial pin).

## Prior coverage (L85) — relationship, not duplication

L85 (CURRENT-STATUS.md lines ~2610–2631) already reviewed this same receipt: Q1/Q2/Q4/Q5 SOUND, Q3 PARTIAL, findings F-1..F-7, none falsifying dispositions. This review does not repeat L85's completed tracing. Carried forward as known (verified present, not re-found as new):
- **F-1 (L85):** receipt §4 U04 "sha readback 9b9ff09c…1d92" outruns `u04-results.json` `container_readback` (existence/size/mode only; no sha field).
- **F-2 (L85):** 62-char digests at `u02-results.json:41` and `u03-results.json:18` (2 each); my census confirms exactly two 62-hex runs in each file; true 64-char digest appears in u05/u06/u08. Note: u02/u03 digest diverges from u05/u06/u08 after char 9 (`cf610` vs `cf0f6`), so the 62-char values are not simple truncations of the 64-char one.

**Delta of this review** (not in L85's list): findings N-1, N-2 (citation-level), plus advisories N-3, N-4, N-5. All advisory, fold-only; no disposition falsified; no register change.

## Verdicts

| Question | Verdict | Basis |
|---|---|---|
| Q1 — claim backing | **ADVISORY** | All 8 dispositions substantively backed; 2 new citation discrepancies (N-1, N-2) + 1 attribution drift (N-4); F-1/F-2 carried; none falsifies a disposition |
| Q2 — H17/H10 coherence | **SOUND** | Register/STATUS align; disclosed pin-era served bytes; no H10/H7 claims made |
| Q3 — no-closure framing | **SOUND** | Observation-level vocabulary only; §9 disclaims certification/acceptance; register untouched |
| Q4 — hygiene / custody | **SOUND** | Custody exact; scans clean (PNG binary sweep performed by this lane: 0 suspicious strings); one digest-length transcription defect N-3 (advisory) |

## Q1 — claim backing (detail)

Per-case disposition verification against evidence files (full tracing in `evidence/independent-review-l122-20261211/verification-audit-log.txt` §3–§7):

| Case | Receipt disposition | Backing |
|---|---|---|
| U01 | Partial | Backed, **except N-1** (quoted inventory line misquotes U01-time state); empty-inventory captured; error variant NOT_RUN honest |
| U02 | Executed | Backed: 9 probes A–I, mtimes 04:56:56Z, 0600/0700 |
| U03 | Executed | Backed: accepted/duplicate_existing/unsupported; u03c unpublished; sha match |
| U04 | Executed — controlled simulation | Backed: V1 real write 05:44:39Z realResponseStatus 200; V2/V3 zero wire, synthetic-f/g/h/i not created; **F-1 carried** (sha-readback claim) |
| U05 | Executed | Backed: verbatim refresh notice, 11 rows, 5 fenced, Attempt 6 synthetic-g 06:14:53Z sha match |
| U06 | Executed | Backed: one POST 201, sha, contextual return; **N-4** attribution drift on secret-sink check |
| U07 | Executed (named subset) | Backed: 3 fence tests 0 wire, lifecycle clear 12 rows, history verbatim; **except N-2** (fence quote wrong variant) |
| U08 | Executed (named subset) | Backed: geometry 44px/0-overflow at 320+1440, focus chains, validation focus→BODY labeled unqualified, Attempt 7/8, mtimes 08:31:32Z/08:38:13Z, screenshot sizes match |

Final-state consistency: 9 published profiles (a,b,c,d,e,g,j,k,l) ✓; 8 batch attempts ✓; 3 probe dirs ✓; lane-end summary line matches u08 phase_b ✓; inventory progression 0→2→3→5→6→7→8→9 monotone across files ✓ (the receipt's U01 row quoting "7" contradicts this progression at U01 time — N-1).

### New findings (advisory)

- **N-1 — U01 misquote.** Receipt §4 U01 row quotes the inventory summary "7 existing profiles inspected · 0 blocked or missing · 1 account setup required · all connectivity unverified" *at that time*. `u01-results.json` (L9) and `u01-empty-inventory.json` (L7) record at U01 time (02:26–04:31Z, pre-imports): "**0** existing profiles … **0** account setup required". The "7 existing / 1 account setup" wording appears only in `u06-results.json` post_state (~06:49Z, post synthetic-j). Misquote/misattribution; disposition (Partial, empty-inventory captured, error variant NOT_RUN) unaffected.
- **N-2 — U07 fence quote wrong variant.** Receipt §4 U07 row presents "Previously accepted or unconfirmed targets are fenced. Do not resend." as the verbatim observed fence blocker. `u07-results.json` records the observed verbatim as the single-file fence message (`app.js:2311`): "This target is fenced by a retained accepted or unconfirmed batch result. No file was read or request sent…". The receipt's string matches the batch-blocker source text (`app.js:1870/2040`) but there it reads "Do not resend **them**." — wrong variant + dropped word; the quoted string appears nowhere in the evidence dir. Substance (3 fence tests, 0 wire exchanges, files retained) fully backed.
- **N-3 — baseline.json digest length.** The served `app.js` sha256 in `baseline.json` is recorded at **61 chars** (invalid SHA-256 length); recomputed true digest of `src/nexus/management/static/app.js` (file unchanged landing→HEAD, worktree clean) is 64 chars; recorded value drops 3 chars ("9E5"), prefix/suffix identical. Provenance claim holds independently: blob `18d99398…` verified via `git ls-tree` at both pins.
- **N-4 — U06 attribution drift (minor).** File table and §4 U06 row attribute the secret-sink check to `u06-results.json`; the qualification block is `u07-results.json` `secret_sink_qualification` (L45–49). Evidence exists; wrong file attributed.
- **N-5 — era-relative server.py citations.** §7 cites `server.py:432` (login-failure zeroing) and SESSION_SECONDS at pin-era lines — valid at `f5ddc4f7`/`3922ed75` (verified via `git show`), but after `14792366` (06:07Z, ND-08) the current/landing version has zeroing at L445/L457 and SESSION_SECONDS at L39. Meanwhile the U02 probe-C citation `server.py:683-685` matches the **post-14792366** version (pin-era gate sat at 658–660). Two vintages cited without a version note. All cited logic exists in current source (token-success branch zeroes the counter at L457); the 0-burned-budget inference is unaffected.

## Q2 — H17/H10 coherence

- Register `UX-ACCEPTANCE-REGISTER-v1.json`: L03 disposition **"hold"** (L48); execution_history records U01–U08 as installed-app/browser cases **NOT_REPLAYABLE_AT_HEAD** without an authorized running target (L845/847). The receipt does not touch the register and does not claim to discharge the pending requalification — its replay ran on dispatch-pin-era bytes (`index.html` blob `3d53a3a0…` lacks the `3922ed75` tabindex change, +14 B), disclosed §2/§6-item-9 with explicit skip-link non-claim. **No tension.**
- CURRENT-STATUS H17 entries (owner re-scope ~1619–1625; L45 no-closure 1774; L45c landing fold 2441–2452; L85 disposition-effect-none 2632): every fold element matches the receipt (U02–U08 executed with stated limits, U01 partial, U04 simulation, tabindex delta, timestamp corrections, budget-0 inference class, no register closure, container left running, session expiry ~09:30Z). **Consistent.**
- H10 (1617: partial — H01/H02/Q01/Q02 local, Q03 human-owner) and H7 (3253: PENDING AUTHORIZATION): the receipt makes **no** H10/H7 claims; no conflict with pending blocker-report reframe feeds.
- "Not re-runnable at HEAD" position coherent: the replay was executable only because an authorized running target existed during the lane; the injected session expired ~09:30Z with no authorized recovery path; served UI bytes were pin-era, not HEAD. Receipt claims nothing beyond observed outcomes.

## Q3 — no-closure framing

§4 header: "No register closure is claimed; L03/H17 stand as the register says." §9: no closure of any register item; no skip-link claim; no real wire-loss/VPN/runtime claims; no full-AX qualification; no Boundary-17 full coverage; no method certification or human acceptance by inference; single-agent observations only. Disposition vocabulary is observation-level throughout (OBSERVED_PASS / Executed / Partial / NOT_RUN / "recorded as-is" / "not qualified as pass or defect"); u07 secret-sink verdict: "qualification retained as carried, not newly closed". No PASS_SCOPED, no closure, no acceptance-by-inference language anywhere in the receipt. **SOUND.**

## Q4 — hygiene and custody

- Keyword sweep (receipt + all 13 evidence files): every hit descriptive ("none recorded", "<REDACTED>" for the bootstrap password, "CSRF values never reproduced", field names, method descriptions). **Zero credential literals.** Nothing to redact in this review's artifacts.
- Hex census: 40-char runs = git commit/blob SHAs (all resolve to real objects via `git cat-file -t`); 64-char runs = SHA-256 digests (baseline asset hashes; u05/u06/u08 readback digests — all valid length, all match re-derived working-tree hashes); 62-char runs = F-2 carried; 61-char run = N-3 (new). All classified as SHA/digest false-positive class or transcription defects; no secret-like values.
- **PNG binary sweep (performed by this lane, resolving the prior caveat):** ASCII strings ≥8 chars across `u08-320.png` (23499 B), `u08-1440.png` (50295 B), `u08-1440-results.png` (50280 B) scanned for credential keywords — **0 suspicious strings** in all three; sizes match `u08-results.json` claims. Corroborates receipt §8 and L85's 14-artifact scan.
- Custody: byte-identical at every HEAD pin checked through last-checked pin `998dce70` (custody detail above); receipt text reviewed == text at landing (disputed quotes confirmed present at `fd7838eb` via `git show`); all source citations valid against current files (`app.js` blob unchanged pin→landing→HEAD; profile libs unchanged; CSP string confirmed at `server.py:364`).
- Timestamp anchors: all 9 §5 anchors match result files to the second; `baseline.json` `written_utc` 02:26:12Z honestly flagged host-clock/unverified in receipt §5 and cited as unverified anchor by u01. **SOUND** (with N-3 advisory).

## Non-claims of this review

- Single-reviewer audit; no independent-agent review performed here. No gate closure claims (L03/H17/H10/H7/ND gates all stand as the register and CURRENT-STATUS say). Findings are advisory to the orchestrator; no register/CURRENT-STATUS/ledger change made or recommended as a closure.
- No test runs, no docker/container operations, no network access (nexus-preview on 8765 untouched — verified by non-contact only). No re-execution of any U-case; this review is documentary/citation-level.
- L85's F-1..F-7 are not re-adjudicated beyond F-1/F-2 verification of presence; the remaining L85 findings stand as recorded there.

## Boundary confirmation

Writes limited to exactly: `docs/web-control-centre/independent-review-l122-receipt-20261211.md` (this file) + `docs/web-control-centre/evidence/independent-review-l122-20261211/` (`verification-audit-log.txt`, `artifact-inventory-sha256.txt`). No other file created, modified or removed. Other-lane worktree state (untracked L120/L123 artifacts; modified CURRENT-STATUS.md from intervening orchestrator work) observed but untouched. No commits, no pushes.

Evidence: `docs/web-control-centre/evidence/independent-review-l122-20261211/verification-audit-log.txt` (full per-check tracing, §1–§10) and `artifact-inventory-sha256.txt` (sha256 of all 13 subject evidence files + the subject receipt).
