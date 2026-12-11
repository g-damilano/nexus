# Independent review L90 — soundness audit of lane L84's L46 coverage reconciliation receipt (2026-12-11)

Lane: L90 (VALIDATE — independent retrospective review). Orchestrator is sole committer;
**this lane made no git commits or pushes**. Date: 2026-12-11 (UTC). Branch
`feature/web-control-centre-v01`; review HEAD pin `18b7d2da` (L85 audit). Reviewed
subject: lane L84's receipt at commit `eb49dfa9`
(`docs/web-control-centre/l46-coverage-reconciliation-l84-receipt-20261211.md` +
`docs/web-control-centre/evidence/l46-coverage-reconciliation-l84-20261211/`,
4 evidence files; 5 files total).

Write boundary (exact): this receipt +
`docs/web-control-centre/evidence/independent-review-l90-20261211/`. Nothing else was
written by this lane. No register/CURRENT-STATUS/ledger/source/test/doc edits. No docker,
no app, no browser, no test-suite runs — documentation/evidence audit with read-only git
checks only. Concurrent-lane untracked artifacts (L86/L87/L88/L89 dirs) observed and left
untouched; L88's docker journey was never interfered with.

## Verdict summary

| # | Review question | Verdict |
|---|---|---|
| Q1 | Subsumption by L45c = 0; no L46 case partially touched by any u0X result | **SOUND** (one advisory wording nuance in the map, see below) |
| Q2 | N1/N2 "COVERED ELSEWHERE" by L51r as real wall-clock observations | **SOUND** |
| Q3 | N3 recommendation: L60 adjacent facts only; interrupted element uncovered; new bounded lane justified | **SOUND** |
| Q4 | L69 frontier item 1 "UNCHANGED"; blocker shifted to execution authority; L59 §3 item 5 predates L51r | **SOUND** (one advisory nuance on "neither consumed nor partially consumed") |
| Q5 | Internal consistency + hygiene: evidence backs claims; dispositions complete; credential scan; byte-identity | **ADVISORY** — core conclusions fully backed, but three citation/accuracy defects found (F-1…F-3 below); none overturns a disposition |

Overall: L84's substantive reconciliation is sound and independently re-verified. Three
citation/accuracy defects (all non-conclusion-changing) are recorded for the orchestrator
to correct in a docs fold. No closure claims are made by this review.

## Q1 — Subsumption re-verification: SOUND

Independently re-read all nine L45c artifacts (`u01`–`u08-results.json`, `baseline.json`,
plus `u01-empty-inventory.json`) at `docs/web-control-centre/evidence/installed-browser-replay-full-l45c-20261211/`,
not the L45c receipt prose. Findings (evidence file `01-subsumption-recheck.txt`):

- All eight U0X cases are pure browser replay against the already-installed preview at
  `http://127.0.0.1:8765/`. No case performs container restart/recreate, image swap,
  uninstall, lockout probing, wall-clock token-expiry waiting, or clean-host install.
- The two cases closest to L46's domain are correctly excluded by L84:
  - U04's in-page fetch-wrapper patches target `/api/profiles/batch`-class import-write
    delivery loss — application delivery honesty, not `/api/login` auth lockout (N1).
  - U05's refresh-recovery/retry chain (Attempt 6) is UI-level batch retry after a lost
    delivery — not bootstrap-token expiry (N2/N2b).
- U07's "lifecycle" wording is UI/app lifecycle (file clearing, fences, history; library
  exit disposes batch inputs per `u05-results.json` line 41 and `u07-results.json`
  line 30) — not container lifecycle. Grep over all `u0*-results.json` for
  `lifecycle|restart|recreate|uninstall|lockout|429|expir|clean-host` returns only these
  UI-level hits; zero container-lifecycle observations.
- **No L46 case (N1, N2, N2b, N3, N4) is partially touched by any u0X result that L84
  missed.** Subsumption = 0 confirmed.
- Advisory nuance (recorded, not a subsumption): `baseline.json` lines 59/64/65 record that
  the L45c *lane* performed an authorized `docker restart nexus-preview` at 01:22:48Z to
  re-issue a fresh ~900 s bootstrap token (expires_at ~01:37:48Z), with a single
  token-bearing login succeeding inside the TTL, zero 401s, and `login_failure_budget: 0`
  burned. That is lane setup touching the lifecycle/expiry domain, not a U0X case
  observation. L84's receipt §2 wording is correctly case-scoped ("Its U01–U08 cases
  perform no container restart…"); the per-case map's looser "It performed NO container
  restart" (map line 23) is imprecise against baseline.json's own record. Conclusion
  unaffected.
- Digest criticality: u02/u03 record a 62-char sha256 (`9b9ff09c…1d92`, missing `0f`),
  matching L85's F-2; u05/u06/u08 record the full 64-char digest; u07 references it only
  by ellipsis. This confirms the "treat recorded fields critically" instruction was
  warranted, but does not affect subsumption (the digest identifies UI bytes, not case
  coverage).

## Q2 — N1/N2 coverage by L51r: SOUND (genuine observations, not adjacent)

Verified `docs/web-control-centre/container-lifecycle-followup-l51r-receipt-20261211.md`
(landed `f0f52fa7`, 2026-12-11 04:09:58 +0100) and its evidence dir
(`01-case-lockout.txt`, `02-case-expiry.txt`, `case-log.md`):

- **N1 lockout — real observation.** Case A: 5× fixed 401 at 01:05:40Z; 6th attempt → 429
  fixed cooldown text; a *valid* token during the block also gated 429 with the token NOT
  consumed (block precedes credential handling); recovery 200 at 01:06:52Z ≈ 12 s after
  failure5 + 60 s cooldown. Real wall-clock cooldown on a real isolated container
  (`nexus-l51r-lockout`, own volume/port). L51r honestly separates observed (threshold=5,
  cooldown=60 s, valid-credential gating) from inferred (internal counter reset,
  `server.py:415–431`) and does not claim repeated-block behavior. COVERED ELSEWHERE holds.
- **N2 900 s expiry — real wall-clock observation.** Case B: token1 StartedAt 00:52:24.7Z,
  `expires_at` 01:07:26.3Z (T0+901.5 s); pre-expiry login 200 at 01:03:38.9Z (714 s after
  issuance, consumed). token2 reissued via `docker restart` (StartedAt 01:04:55.5Z,
  `expires_at` 01:19:56.8Z = T1+901.3 s); post-expiry probe at 02:20:10.4Z → 401 with the
  token provably unused (state files present, `expired: True`, margin 3613.4 s) and not
  consumed by the refusal. Expiry elapsed by real wall clock — no simulation, no
  shortening. COVERED ELSEWHERE holds.
- The disclosed deviation is accurately characterized by L84: the post-expiry probe ran
  ~60 min late (PowerShell local-Kind vs UTC ticks bug slept ~4000 s instead of ~400 s),
  so the refusal is still genuine but **no near-boundary observation exists** — which is
  exactly why L84 keeps N2b (tight-boundary) open as a separate tracked item. L84 did not
  over-claim N2 as boundary-qualified.
- Caveat inherited correctly: the 401 text does not distinguish expired/used/foreign;
  expiry attribution rests on observed state (unused token + `expires_at` in past) — an
  inference L51r labels as such, and L84 inherits without upgrading it.
- Verdict: N1/N2 are genuine PASS observations on real instances, not adjacent/observational
  coverage. L84's classification is sound.

## Q3 — N3 recommendation: SOUND

Verified `docs/web-control-centre/upgrade-rollback-h02-l60-receipt-20261211.md` (landed
`2514237e`) against the register:

- L60's per-step table (receipt §3, lines 38–46): 7 steps, all PASS; step 6 "Uninstall
  residual" is explicitly **PASS (observation)** — post-removal state of the volume, no
  product uninstaller command run; receipt line 76 states whether a supported uninstall
  path exists "remains open for H02 disposition". L84's "step 6 is residual observation,
  not a qualified supported uninstall path" is accurate.
- **No interrupted operation mid-flight anywhere in L60.** The only mid-lane abort
  (receipt §5) was a harness defect (PowerShell 5.1 quoting) on the *first* volume, before
  any image swap, destroyed with its volume, and disclosed as producing no product
  interruption observation. L60's §6 also discloses that "upgrade/rollback" here means
  stop-on-A/start-on-B with the same volume — no launcher/systemd paths.
- Register H02 (`UX-ACCEPTANCE-REGISTER-v1.json`): id line 942; scenario line 951
  "Empty volume, denied permission, occupied port, existing state, **interrupted
  upgrade/rollback/uninstall**."; status **NOT_RUN line 953**. The "interrupted" qualifier
  is a named scenario element L60 did not exercise. L84's line references (951, 953) are
  exact. PARTIALLY covered (adjacent facts only) is the correct disposition.
- Orchestrator-decision citation: L84 attributes "H02 stays NOT_RUN; uninstall-path
  question RETAINED OPEN" to a status fold it cites as `1a6b2d5a`. The semantic claim is
  correct — commit `1a6e9d7a` (10:37:37 +0100) has subject "…H02 disposition recorded —
  stays NOT_RUN, L60 local-Docker observation input noted, uninstall-path question retained
  open" — but the cited hash `1a6b2d5a` **does not resolve** in this repository (see F-2).
  The recommendation's substance stands on the register and L60 receipt regardless.
- Recommendation #1 (dispatch a NEW bounded lane for the N3 interrupted-variant via the
  L60-style isolated local-Docker precedent: own name prefix, own volume/ports, preview
  untouched, disposition-only/no-closure): sound. It is the only uncovered L46-family item
  with a precedent non-preview execution path, and L84 correctly leaves the dispatch
  decision to the orchestrator. Note: L88 is already dispatched for N3 by the orchestrator;
  this review is retrospective on L84 and does not attempt to redirect L88. Had the
  recommendation been unsound, this review would have said so — it is not.

## Q4 — L69 frontier item 1 characterization: SOUND (one advisory nuance)

Verified `docs/web-control-centre/goal-state-reconciliation-l69-20261211.md` §6/§7 and
`docs/web-control-centre/nd-compliance-reconciliation-l59-20261211.md` §3 item 5:

- L69 §6 item 1 (lines 153–157): the L46 NOT_RUN persistence/retry cases are
  "**Conditional on the L45c outcome** — if L45c's U01–U08 replay covers the same cases,
  queue them in the integrated round instead". §7 line 186 blocks it on L45c
  "YES (duplicate-avoidance)". L84's quote of the condition is faithful.
- Condition resolution: L45c landed (`fd7838eb`) and provably covers zero of the open set
  (Q1). The condition is **NOT met** — verified. Frontier item 1 is therefore not consumed
  by L45c and remains open. L84's "unchanged / recorded-open" is correct **with respect to
  the L45c-subsumption condition**, and its blocker-shift ("no longer wait for L45c; now
  owner authorization / orchestrator dispatch, since the preview session has no recovery
  path") is an accurate and useful refinement. The preview-no-recovery claim is consistent
  with the inherited record (initialise consumed the single bootstrap token; admin password
  unrecoverable by design) and could not be re-verified live within this lane's
  no-docker/no-app constraint — recorded as inherited, not independently re-observed.
- **Advisory nuance:** the receipt's phrase "neither consumed nor partially consumed" is
  true only for the L45c condition. The frontier item's *work set* was already partly
  consumed before L69 was written: L51r executed N1/N2 on isolated namespaced containers —
  precisely the execution shape L59 §3 item 5 and L69 item 1 describe. L84 itself records
  this in `01-case-list-provenance.txt` lines 50–53 ("the open set after L51r's landings is
  smaller than the frontier wording implies") and tracks the reduced 5-item open set
  (N1, N2, N2b, N3, N4) consistently. Read as a whole the receipt is internally consistent;
  a reader of §3 alone could miss that "unchanged" is condition-scoped. Advisory only.
- Provenance note verified: L59 (43cee469) landed 04:01:24 +0100; L51r (f0f52fa7) landed
  04:09:58 +0100 — `git merge-base --is-ancestor 43cee469 f0f52fa7` exit 0, so L59 §3
  item 5 **predates** the L51r landing by ~8.5 minutes and was written while L51r was in
  flight. L84's claim that the frontier wording overstates the open set is correct.

## Q5 — Internal consistency + hygiene: ADVISORY (three citation/accuracy defects)

Full detail in `evidence/independent-review-l90-20261211/03-consistency-hygiene.txt`.

**Backing of claims:** every substantive receipt claim traces to one of the four evidence
files, and each evidence file's factual assertions were re-verified against primary
sources this lane (u0X JSONs, L46/L51r/L60/L59/L69 receipts, register, git history). The
counts table (SUBSUMED 0 / COVERED ELSEWHERE 2 / PARTIALLY 1 / NOT COVERED 2) matches the
per-case map exactly; all five tracked items (N1, N2, N2b, N3, N4) carry an explicit
disposition; no contradictory dispositions found.

**Credential scan — independently reproduced, clean.** Own pattern set (JWT `eyJ…`,
credential assignments, ≥32-hex, PEM private-key headers, cloud keys AKIA/sk-/ghp_/xox,
Bearer headers) over all 5 L84 files: zero hits except three distinct 40-hex git commit
hashes (`c81249e9…`, `e4e046d4…`, `b4e57172…`), each appearing exactly twice (receipt +
`00-head-pin.txt`). This matches L84's own `03-credential-scan.txt` claims
("zero credential hits; only long-hex matches are three git hashes each appearing twice").
No credential literals anywhere in the five files.

**Byte-identity HEAD ↔ `eb49dfa9`:** `git diff --stat eb49dfa9 HEAD --` over the receipt
path and evidence dir is empty (exit 0); `git status --porcelain` over the same paths is
empty. All five artifacts are byte-identical between the landing commit and current HEAD.

**Defects found (advisory; none changes a disposition):**

- **F-1 — L03 register status misattributed (4 occurrences).** Receipt line 98 claims
  "L03 = PASS_SCOPED (line 823…)"; map lines 16–17 claim "L03 (line 830) PASS_SCOPED";
  receipt line 144 and map line 136 say "L03 remains/untouched at PASS_SCOPED". Actual
  register at the pinned commit (identical to HEAD — register diff empty across
  `c81249e9..eb49dfa9..HEAD`): line 823 `"status": "PASS_SCOPED"` belongs to **L02** (id
  line 811); **L03's** id is line 830 and its status field is **`"status": "HOLD"` at line
  843**, with the history entry (line 845) stating "entry remains HOLD pending
  requalification against current HEAD UI bytes" and the index line 48 giving disposition
  "hold". L84 appears to have lifted L02's status field onto L03. The "no register change /
  no closure" conclusions are unaffected (the register is indeed untouched), but the
  "Register status verified this lane" statement is wrong about L03 and the two L84
  artifacts disagree with each other on the line number. Orchestrator should correct in a
  docs fold; any downstream fold citing "L03 = PASS_SCOPED" from L84 should be re-checked.
- **F-2 — invalid commit hash `1a6b2d5a` (4 occurrences).** Receipt lines 23 and 95,
  `00-head-pin.txt` line 23, and `02-per-case-map.md` line 69 cite `1a6b2d5a`, which does
  not resolve (`git log`/`git cat-file` fail). The intended commit is `1a6e9d7a` (10:37:37
  +0100), whose subject matches L84's quoted text verbatim ("fold L79 846937d2 + L45c
  fd7838eb + L80 c81249e9 landings; dispatch L82/L83/L84…; H02 disposition recorded — stays
  NOT_RUN…"). Same class of defect as L85's F-2 (62-char digest in u02/u03): recorded
  fields need critical treatment. Semantics unaffected.
- **F-3 — post-receipt commit count undercount (2 occurrences).** Receipt lines 27–30 and
  `00-head-pin.txt` lines 40–44 state "two further concurrent-lane docs commits" between
  `e4e046d4` and `b4e57172` naming `dda9ad91` and `b4e57172`. The range actually contains
  **three**: `e582fcb7` (10:57:07 +0100, L73 no-cache landing — folded by `dda9ad91`),
  `dda9ad91` (11:03:48), `b4e57172` (11:06:00). All three are docs-only (e582fcb7's stat
  touches only `docs/web-control-centre/evidence/nocache-cause-l73-20261211/`), so the
  "none touches any source cited by this lane" claim still holds; the enumeration is
  incomplete.
- Minor wording nuance (already noted under Q1): map line 23 "It performed NO container
  restart" vs baseline.json's recorded authorized setup restart; receipt §2's case-scoped
  wording is the accurate one.

**Positive confirmations:** lane pins `c81249e9`/`e4e046d4`/`b4e57172` all exist and are
ancestry-consistent (`c81249e9` ancestor of `e4e046d4` ancestor of `b4e57172`; intervening
commits docs-only as claimed, modulo F-3's count); all cited landings exist
(`62b8b9fb` L46, `f0f52fa7` L51r, `2514237e` L60, `43cee469` L59, `fd7838eb` L45c,
`4568e8e2` L72, `846937d2` L79, `d1fa5461` L62); the `remaining-slice-ledger` zero-L46-grep
claim reproduces (0 matches); register line refs for H01 (939 NOT_RUN) and H02 (951/953
NOT_RUN) are exact; L84's write-boundary statement matches the committed file set (5 files,
447 insertions in `eb49dfa9`).

## Boundary confirmation and non-claims

- This lane wrote exactly two artifacts: this receipt and
  `docs/web-control-centre/evidence/independent-review-l90-20261211/` (four evidence files:
  `00-review-method.txt`, `01-subsumption-recheck.txt`, `02-defects-and-verifications.txt`,
  `03-consistency-hygiene.txt`). Nothing else touched; no source/test/doc,
  register, CURRENT-STATUS or ledger edits; no commits or pushes (orchestrator is sole
  committer); no credential literals written.
- **Single-reviewer audit.** No independent-agent review claimed or performed.
- **No docker, app, browser or test-suite execution.** All findings are from committed
  documentation, evidence files and read-only git history. Live-state claims (preview
  session expiry, no recovery path) are inherited from L84/L45c records, not re-observed.
- **No register change** (verified untouched across the range), **no closure claims** for
  any case, gate, register entry or frontier item, and no new queueing.
- Findings are **advisory to the orchestrator**: F-1/F-2/F-3 are correction candidates for
  a docs fold; the N3 dispatch decision (L88 in flight) remains the orchestrator's; this
  review does not redirect any dispatched lane.
- L88's docker journey was not interfered with; its containers were never touched.
