# Receipt — Independent review of L51r container-lifecycle receipt (lane L97, VALIDATE)

Date: 2026-12-11 (UTC). Branch: `feature/web-control-centre-v01`.
HEAD pinned by this lane: `f184ca28346ccf9e79f2c6da450dfa97d1b24f01` (matches the expected pin "f184ca28 or later").
Review target: `docs/web-control-centre/container-lifecycle-followup-l51r-receipt-20261211.md`, landed at `f0f52fa77fc86ce221b8e9e597864bc6d6f2fb48` (existence, authorship date 04:09:58+0100, and 6-file/306-line stat verified; ancestry `f5ddc4f7 → 6bddbd4a → … → e17721d8 → 43cee469 → f0f52fa7` verified).

Purpose: independent soundness check of the L51r receipt as the coverage source for L46 N1 (auth lockout) and N2 (token expiry), on which L84 (Q2) and L90 (Cases A/B) relied. Feeds the frontier section of the pending blocker-report reframe.

Boundary honored: this lane wrote exactly two paths — this receipt and `docs/web-control-centre/evidence/independent-review-l97-20261211/` (5 files). No source/test/doc edits, no CURRENT-STATUS/ledger/register edits, no other lanes' artifacts (untracked `independent-review-l94-*` / `independent-review-l96-*` observed via git status, not touched), no commits/pushes (orchestrator is sole committer), no test runs, no docker builds/starts/stops — only read-only `docker inspect` of `nexus-preview` and the protected image for continuity, and read-only git/file audit. No credential literals written by this lane.

Evidence directory: `docs/web-control-centre/evidence/independent-review-l97-20261211/`
- `00-pin-ancestry-byte-identity.txt` — HEAD pin, ancestry, intervening-commit claim, byte-identity f0f52fa7→HEAD.
- `01-arithmetic-checks.txt` — independent recomputation of every timing/margin/arithmetic claim.
- `02-source-citation-check.txt` — every `server.py`/`bootstrap.py` line citation checked at f0f52fa7 and at HEAD.
- `03-credential-scan.txt` — independent credential scan (counts + classification only).
- `04-docker-continuity-read-only.txt` — read-only preview/image continuity check.

## Per-question verdicts

| Q | Subject | Verdict |
|---|---------|---------|
| 1 | N1 lockout observation soundness | **SOUND** (advisories A-1, A-3, A-7) |
| 2 | N2 expiry observation soundness | **SOUND** (advisory A-2: one wrong derived number, conclusions unaffected) |
| 3 | Probe-timing disclosure | **SOUND** (disclosure present, correctly scoped, not minimized; cannot have altered recorded N1/N2 numbers) |
| 4 | Observation-vs-inference boundary | **SOUND** (no closure/register/H02/N2b coverage claims; classification table below) |
| 5 | Hygiene + boundary | **SOUND** (zero credential-shaped hits; artifacts byte-identical f0f52fa7→HEAD; writes exactly the two boundary paths) |

Overall: the L51r receipt is **sound as the coverage source for L46 N1 and N2**. All advisories are fold-only documentation nits; none undermines either core observation.

## Q1 — N1 evidence-backing table

| Receipt claim | Raw backing | Verdict |
|---|---|---|
| 5× POST /api/login with foreign token → 401 ×5 | `01-case-lockout.txt` lines 3–7, each stamped 01:05:40Z, verbatim 401 body `Invalid, used or expired token. Restart management for a new local token.` | BACKED (observation) |
| 6th attempt → 429 lockout | line 8, 01:05:40Z, body `Wait one minute before trying local login again.`; threshold 5 corroborated by source `server.py:428` at f0f52fa7 (`login_failures >= 5`) | BACKED (observation; threshold observation + source-consistent) |
| Valid token gated during block (429 on *valid* credentials) | line 9: valid-token probe → 429, same text | BACKED (observation) |
| Token NOT consumed during block | line 10: `bootstrap-token still present: True`. Case B (02-case-expiry.txt lines 9–10) shows a successful login deletes both state files, so post-probe presence ⇒ unconsumed is sound. Advisory A-7: Case A checked only `bootstrap-token`, not both files | BACKED (observation; single-file check noted) |
| Recovery: valid token → 200 after cooldown | line 11: 200, `authenticated=True`, 01:06:52Z, csrf/session REDACTED | BACKED (observation) |
| "Recovery ≈ 12 s after failure5 + 60 s" | Independent recomputation: success − block-start(01:05:40.2807635Z) = 71.719 s; minus modeled 60 s = 11.719 s ≈ 12 s. The wording transparently shows it is computed from `failure5 + 60 s`, not directly measured (no probe between 01:05:40Z and 01:06:52Z) | CONSISTENT (derived; hard observed bound = acceptance no later than 71.7 s after 5th failure) |
| "cooldown = 60 s wall-clock" listed under **Observed** | Strictly, observed is a ≤71.7 s bound; the exact 60 s rests on the 429 body text ("Wait one minute") + source `server.py:429` (`time.time() + 60`). Triple-corroborated but an inference presented under an observation heading — Advisory A-1 | MINOR CONFLATION, non-material |
| Timing real wall-clock vs computed | Raw file carries sub-second precision (header 01:05:40.2807635Z) plus dual local/UTC stamps; recovery stamp 01:06:52Z is an independent probe read, not computed. Case A completed 01:05:40–01:06:52Z, i.e. BEFORE Case B's late-wait window — the disclosed ticks bug cannot have touched N1 numbers | REAL WALL-CLOCK (recovery-offset is derived, as labeled) |

Advisory A-3 (case-log only): `case-log.md` line 50 contains the dangling clause "a single further failure after recovery did not re-lock within this lane's window" — no such post-recovery failure attempt exists in the raw evidence (`01-case-lockout.txt` ends at the 200). The same sentence self-hedges ("inference beyond direct observation is NOT claimed; only the observed 200 recovery is recorded"), and the receipt itself (lines 63–65) correctly labels the internal reset as inference and disclaims repeat-lockout behavior. Receipt-level treatment is honest; the case-log clause is sloppy, not an overclaim.

## Q2 — N2 evidence-backing table and arithmetic

| Receipt claim | Raw backing | Verdict |
|---|---|---|
| token1 `expires_at` = T0 + 901.5 s | T0 = StartedAt 00:52:24.742106442Z; `expires_at` epoch 1796951246.2663562 → 01:07:26.266Z (independent conversion). Δ = 901.524 s | CORRECT |
| Window explanation (~1.5 s listener prep; default 900 s) | `bootstrap.py:183` `token_lifetime: int = 900` verified in source (unchanged f0f52fa7..HEAD); `bootstrap.py:233` computes `expires_at = time.time() + token_lifetime` at `prepare_state` (app start, ~1.5 s after container start). So expires_at = T0 + ~1.5 + 900 = T0 + 901.5 — the receipt explains the window precisely; "+901.5 s from StartedAt" is coherent with a 900 s window | EXPLAINED, CONSISTENT |
| Pre-expiry success: login 01:03:38.9594425Z → 200 | 02-case-expiry.txt line 9. Margin to expiry = 227.307 s = 3 min 47.3 s (receipt: "~3 min 47 s before expiry" CORRECT); login is 674.2 s after T0 / 672.7 s after prepare_state — unambiguously pre-expiry | BACKED (observation); margin arithmetic CORRECT |
| "714 s after issuance" (receipt line 71; case-log line 100) | Recomputation gives 674.2 s (from T0) or 672.7 s (from prepare_state). "714" is wrong by ~40 s — Advisory A-2. It is a derived display number only; the PASS rests on the verified 227.3 s pre-expiry margin and the recorded 200 | ARITHMETIC ERROR, non-material to conclusions |
| Token1 consumed after success | line 10: both `bootstrap-token` and `bootstrap-auth.json` present: False | BACKED (observation) |
| token2 reissued via `docker restart` | line 12: new StartedAt T1 = 01:04:55.45112215Z; health 200 after restart (line 14). Restart-reissue behavior attributed to L46 case 3 and recorded as methodology (receipt deviation #2) | BACKED (observation; reissue semantics cross-referenced, not re-derived here) |
| token2 expiry T1 + 901.3 s | `expires_at` 1796951996.7571628 → 01:19:56.757Z (independent conversion); Δ = 901.306 s | CORRECT |
| Post-expiry refusal: 401 at 02:20:10.3576764Z, token provably unused | line 16: state check before probe — file present, `expired: True`, margin 3613.4 s (independent: 1796955610.125 − 1796951996.757 = 3613.368 ✓); line 17: 401 with verbatim body; line 18: both files still present after refusal ⇒ token not consumed by the refused login | BACKED (observation) |
| Expiry attribution | Receipt lines 78–80: the 401 text does not distinguish expired/used/foreign; attribution rests on observed state (unused token + `expires_at` in past) and is "labeled as such" — correctly scoped inference, not presented as direct observation | HONEST SCOPING |

## Q3 — Probe-timing disclosure verdict

**Verdict: SOUND — disclosure present, correctly scoped, not hidden or minimized.**

- Present: receipt "Deviations from L46 methodology" item #1 (lines 84–88) and case-log phase-2 deviation note (lines 93–99) both disclose the ~60-minute-late probe, the PowerShell local-vs-UTC ticks bug (~4000 s sleep instead of ~400 s), and the consequence. It is the FIRST listed deviation, with the cause named precisely.
- Correctly scoped: the disclosure limits only the tight-boundary sub-item — "NOT_RUN sub-item: tight-boundary probe within seconds of expiry" (receipt lines 87–88; case-log lines 98–99 "What is NOT observed: a near-boundary probe..."). It does not touch N2's core claim, which requires: (a) token1 honored pre-expiry under real time (227.3 s margin, 200), (b) natural expiry elapsed by real wall clock with no simulation/shortening (evidence line 19), (c) post-expiry refusal of a provably unused token (401 + state files intact). All three hold independent of when the phase-3 probe landed. The receipt's "still genuine" reasoning (lines 86–87) matches what the raw evidence supports.
- Effect on recorded N1/N2 numbers: none plausible.
  - N1 ran 01:05:40–01:06:52Z on a separate container (`nexus-l51r-lockout`), entirely before the late-wait window (expiry 01:19:56.757Z → probe 02:20:10.36Z).
  - Case A's own wait is internally consistent with correct wall-clock behavior: success landed 71.7 s after block start; a ~10× ticks error in Case A's wait would have placed success near 01:07:5xZ. (Minor: the receipt does not explicitly state Case A's wait mechanism — advisory A-8; the timing evidence is consistent regardless.)
  - N2's issuance/expiry figures (T0, T1, both `expires_at` epochs) were recorded at issuance/state-check time, before the buggy sleep; the recorded margin 3613.4 s was computed from an honest real `now` (1796955610.125 → 02:20:10.125Z, independently verified), i.e. the lateness is faithfully reflected rather than papered over.
- Not minimized: the receipt keeps the open sub-item explicit and does not claim boundary-precision anywhere. Consistent with L84 Q2 and L90's re-verification, which treated N2b as open.

## Q4 — Observation-vs-inference boundary

**Verdict: SOUND.** No register change, closure, spec-conformance certification, or H02/N2b coverage is claimed. Classification of the notable boundary statements:

| Statement (location) | Classification | Assessment |
|---|---|---|
| "These observations inform register H01/H02 evidence but close nothing: register files were not modified" (receipt lines 26–27) | Scoping statement, explicitly disclaims closure | OK — informs, does not claim H02 coverage |
| "No claim of register closure" / "No register closure is claimed" (receipt lines 9, 121) | Explicit disclaimer | OK |
| NOT_RUN sub-item retained: "tight-boundary probe within seconds of expiry" (receipt lines 87–88) | Open-item preservation | OK — N2b not claimed covered |
| "Case A ... PASS (observed)" / "Case B ... PASS (observed, real wall-clock)" (receipt lines 52, 67) | Observation labels | Justified by raw evidence (Q1/Q2 tables) |
| "cooldown = 60 s wall-clock" under "Observed" (receipt line 61) | Mild inference-as-observation conflation (A-1); corroborated by 429 text + source + ≤71.7 s bound | Advisory |
| "Inference (not directly observed): internal reset of login_failures to 0 ... no exponential backoff ... longer repeat-lockout behavior NOT observed, not claimed" (receipt lines 63–65) | Correctly labeled inference with disclaimers | OK |
| "expiry attribution rests on the observed state ... an inference from observed state, labeled as such" (receipt lines 78–80) | Correctly labeled inference | OK |
| "block precedes credential handling" (receipt line 58) | Source-structural claim (`server.py:385–386` at f0f52fa7) + empirically corroborated by the 429-on-valid-token observation | OK |
| "only path that increments login_failures" (receipt lines 94–97 / case-log deviation #4) | Code-mode inference (true in bootstrap mode; admin-password path also increments at `server.py:415` but is unreachable without an admin); presented as scope note with cites | Acceptable; inference, labeled as deviation/scope |
| Preview restart "attribution: external actor — inferred, not proven" (03-cleanup.txt lines 23–24; case-log lines 119–120) | Explicitly labeled inference; event itself observed via read-only inspect | OK |
| Cleanup emptiness / preview HTTP 200 / image retained (receipt lines 99–111) | Sanitized status observations with recorded outputs | OK |
| case-log line 50 dangling "a single further failure after recovery did not re-lock" (A-3) | Unsupported observation clause, self-hedged in the same sentence; raw evidence ends at the 200 | Advisory (case-log-level; receipt-level treatment honest) |

No spec-conformance certification (e.g., ND-xx, design-system) is asserted anywhere in the receipt; it limits itself to L46 NOT_RUN item execution. No H02 coverage claim: H02 is referenced only as "inform ... evidence but close nothing", and the boundary-precision sub-item stays NOT_RUN.

## Q5 — Hygiene + boundary result

**Verdict: SOUND.**

- Independent credential scan (receipt + all 5 evidence files, patterns P1–P5 in `03-credential-scan.txt`): **0 credential-shaped hits**. All high-entropy hits classified: 4 distinct public commit SHAs (40-hex), 1 image digest (64-hex, disclosed), 6 epoch timestamps, 1 disclosed non-credential fixture literal (case-log only). Zero `token=/verifier=/csrf=/session=<value>` patterns. The receipt's own scan claim (lines 113–119) is independently confirmed. `01-case-lockout.txt` echoes no token material at all. Nothing real-looking was found; nothing was echoed by this review (classification counts only).
- Byte-identity: `git diff --stat`/`--name-status` f0f52fa7 → HEAD (f184ca28) over the receipt and the evidence directory are **empty** — all 6 artifacts byte-identical since landing.
- Docker continuity (read-only, permitted scope): `nexus-preview` = `4e3fe5827e9c...`, running, StartedAt 01:22:48.359Z, RestartCount 0 — unchanged since the receipt's observation window; protected image `sha256:c5796335...` still present. No mutating docker command issued by this lane.
- Boundary confirmation: this lane's writes are exactly `docs/web-control-centre/independent-review-l97-receipt-20261211.md` and the 5 files under `docs/web-control-centre/evidence/independent-review-l97-20261211/`. Pre-existing untracked `independent-review-l94-*`/`independent-review-l96-*` artifacts (other lanes) were not touched. One temp file (server.py extraction at f0f52fa7, in the approved temp dir, no credentials) was created for citation checking and deleted. No commits, no pushes, no register/ledger/CURRENT-STATUS edits.

## Advisory register (fold-only; orchestrator's call)

- **A-1**: receipt line 61 lists "cooldown = 60 s wall-clock" under *Observed*; strictly observed is a ≤71.7 s recovery bound — the 60 s value is message-text + source-backed inference (triple-corroborated, non-material).
- **A-2**: receipt line 71 / case-log line 100 "714 s after issuance" is arithmetically wrong (correct: 674.2 s from StartedAt, 672.7 s from prepare_state). Derived display number only; PASS rests on the verified 227.3 s pre-expiry margin.
- **A-3**: case-log line 50 dangling clause about a post-recovery non-relock failure has no raw-evidence backing (raw file ends at the 200); self-hedged in the same sentence; receipt lines 63–65 handle it honestly.
- **A-4**: lane-start pin characterization — the lane's own preflight (00:49:43Z) already recorded HEAD `6bddbd4a`, while the receipt/case-log present `f5ddc4f7` as lane-start pin and treat intervening docs commits as landing mid-run. Provenance imprecision; both docs-only; no observation affected. ("Eight intervening commits" f5ddc4f7..e17721d8 = 8: VERIFIED; auth-lifecycle code untouched across them: VERIFIED; `3922ed75` = index.html + one test: VERIFIED.)
- **A-5**: `00-preflight.txt` is UTF-16 encoded (git marks it binary); other evidence files are plain text. Cosmetic.
- **A-6**: source line citations (245/280, 299–301, 385–386 implied, 415–431, 427–431, 474–475, 970–971) are exact at f0f52fa7-era `server.py` but drifted at HEAD (block check → 410, increment paths → 440/452–457, invalid-body → 997); `bootstrap.py:183` remains valid. Consumers should pin citations to f0f52fa7-era source.
- **A-7**: Case A "token NOT consumed" proof checks `bootstrap-token` presence only (single file); Case B's consumption record shows both state files delete on success, so the inference is sound, but a two-file check would have been stronger.
- **A-8**: receipt does not explicitly state Case A's wait mechanism; the 71.7 s observed spacing is consistent with correct wall-clock waiting regardless.

## Non-claims

Single-reviewer audit (this lane only; not an independent-agent multi-review). No register change made or recommended as executed. No closure claims of any kind — N2b (tight-boundary probe) and the L46 items' downstream acceptance remain open/with the orchestrator. All findings are advisory to the orchestrator; per sealed-receipt practice the L51r receipt was not edited (advisories recorded here for fold). No live deployment, no docker mutation, no credential material reproduced.