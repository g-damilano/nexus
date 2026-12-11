# L101 — Independent soundness review of the L85 audit receipt (2026-12-11)

Lane: L101 (VALIDATE). Reviewer: single-agent independent review. **No register change, no closure
claims, no test runs, no docker.** Findings are advisory to the orchestrator (consumer: the pending
blocker-report reframe's evidence-quality row, which cites L85's F-1…F-7). Orchestrator is sole
committer; this lane made no git commits or pushes.

Reviewed artifact: `docs/web-control-centre/independent-review-l85-receipt-20261211.md` (landed
`18b7d2da`) + `docs/web-control-centre/evidence/independent-review-l85-20261211/`
(`audit-log-l85.txt`). Underlying audited artifact: the L45c receipt `fd7838eb` and its evidence dir.
Evidence dir: `docs/web-control-centre/evidence/independent-review-l101-20261211/` (`l101-checks.txt`).

Pins pinned at review start: HEAD `72109a9e` (as dispatched); HEAD moved concurrently during review
to `1a377907` (L100 fold + dispatch entries) — all custody checks below re-run at the later HEAD and
hold identically.

## 1. Q1 — F-advisory soundness (F-1…F-7): **SOUND** — all seven CONFIRMED, none overstated, none double-counted

Each F was re-verified against the L45c evidence files at HEAD (line citations re-checked; digests
independently reconstructed from the fixture shape at `tests/test_managed_service_control.py:55`):

| F | L85 claim | Verification at HEAD | Classification |
|---|---|---|---|
| F-1 | Receipt §4 U04 sha readback (`9b9ff09c…1d92`) not recorded in `u04-results.json` | `u04-results.json` contains **zero** hex runs ≥32 chars; container_readback entries (lines 24/39/51) carry size/mode/existence only. Receipt line 50 does claim the sha. Value independently plausible: 79-B reconstruction hashes to the confirmed 64-char digest | **CONFIRMED** (minor evidence-chain gap) |
| F-2 | u02/u03 record a 62-char digest; true is the 64-char value in u05/u06/u08 | `u02-results.json:41` and `u03-results.json:18` measured at exactly **62** chars (`f0` dropped after `9b9ff09c`); local reconstruction of the 79-B fixture hashes to `9b9ff09c…1d92` (64 chars) == u05:32-33, u06:17-18, u08:57/:92; 94-B reconstruction == u02:42 (u02b) exactly; both sides of each `match: true` carry the same 62-char string (self-consistent, disposition-safe) | **CONFIRMED** (cosmetic) |
| F-3 | §6 "complete" list omits 4 file-recorded anomalies | All four present in the files and absent from §6's 15 items (re-read): (1) u02:23 resource-timing limitation; (2) u08:16 first-pass name-audit artifact (item 10 is the different stale-read anomaly); (3) u05:40 polling early break (item 8 covers click non-firings only); (4) u07:54 history-open focus observation | **CONFIRMED** (minor completeness) |
| F-4 | U07 focus-observation treated more strictly than U08's BODY-focus item | u07:54 "recorded as observation, no assertion" vs §6 item 14 admitting U08 BODY-focus "recorded as-is"; asymmetry real; L85 discloses it as borderline | **CONFIRMED** (advisory wording) |
| F-5 | "synthetic-f/g/h/i NOT created" window-true but present-tense | Receipt line 50 present tense; synthetic-g created 06:14:53Z by U05 Attempt 6 (receipt line 51; final-state line 56 lists it). True for the V2/V3 window only | **CONFIRMED** (advisory wording) |
| F-6 | §8 "~08:45Z" vs quoted "Up 8 hours" implies check after ~09:22Z | startedAt 01:22:48Z (baseline.json:58); elapsed at 08:45Z ≈ 7h22m — under docker's truncating duration display the quote is inconsistent with the stated check time. Caveat: display semantics not re-derivable here; L85's own §D "Up 9 hours" at ~10:07Z (elapsed 8h44m) sits in the same ambiguity class. The inconsistency-as-disclosed stands | **CONFIRMED** (advisory timing note, immaterial) |
| F-7 | U01/U02 window overlap; U02 start unanchored | u01:4 window ends 04:31Z (probe-dir mtime bound); u02:4 starts 04:25Z with first container anchor 04:31:08Z; both marked approximate; ~6-min overlap, no contradiction | **CONFIRMED** (advisory estimate slack) |

No F is wrong, double-counted, or severity-inflated. F-3/F-4 overlap on the same u07:54 item but are
distinct findings (omission vs admission-asymmetry), not double-counting. L85's severity labels
(minor/cosmetic/advisory) all match the evidence.

**However — two items L85's own audit missed** (they do not falsify any verdict; details in §7):
N1 (receipt U01-row summary quote anachronism) and N2 (baseline.json 61-char "sha256"). N1 means
Q1's enumeration "backed … except U04's sha readback" is incomplete by one item; N2 means L85's §E
digest-length diligence was not applied uniformly to baseline.json.

## 2. Q2 — Q-verdict soundness: **SOUND** (Q1/Q2/Q4/Q5 SOUND, Q3 PARTIAL all coherent)

- **Q1 SOUND** — defensible for dispositions: every §4 disposition except U04's sha readback is
  backed (re-verified via F-1 and the §1 spot-checks below); the U04 gap is explicitly disclosed
  inside the verdict, so SOUND-with-gap is honest, not over-claimed. The one incompleteness is N1
  (a quote-level inconsistency, no disposition effect) — advisory, verdict stands.
- **Q2 SOUND** — the nine corrected anchors are internally consistent with every result file's
  `executed_utc` window and mtimes as recorded (u02:4 probe/a-b, u03:4 c, u04:4 d/e, u05:4 g,
  u06:4 j, u08:4 k/l); L85's live-container re-verification (audit-log §D) is a lane-executed
  record that this review cannot re-run (read-only, no docker) — accepted as recorded and internally
  consistent with baseline.json (ns-precision startedAt) and the PNG-mtime records. No over-claim:
  approximate windows and the host-clock flag are correctly carried.
- **Q3 PARTIAL** — coherent and correctly scoped: the omission claim holds against all four cited
  lines (F-3 above), none undermines a disposition, and L85 itself labels item 4 borderline. The
  PARTIAL (not WEAK) grading is right: 15 items accurate, completeness claim fails only on
  file-recorded non-asserted/tooling items.
- **Q4 SOUND** — spot-checks all hold: receipt §9 vs u07:50 ("retained as carried, not newly
  closed"), known-delta consistency (receipt §2/§6-9/§9-2, u08:6/99, baseline provenance blobs —
  all three blob IDs verified as real objects at the cited commits), U04 simulation labeling
  (u04:7 honesty_note), Boundary-17 scoping (u02:51), U01 partiality (u01:14 "not claimed"), U08
  BODY-focus observation-only (u08:44), inference labeling (u08:102-104), sessionStorage-only-key
  (u07:48). No over- or under-claim found.
- **Q5 SOUND** — hygiene conclusion independently re-confirmed by this review's own scan (§6): zero
  credential literals across receipt + audit log + all 14 L45c artifacts. F-2's "no hygiene impact"
  classification is right. N2 does not change the conclusion (digest-length typo, not credential).

## 3. Q3 — Fold-only correction fidelity: **FAITHFUL**

CURRENT-STATUS.md L85 fold (lines 2608–2633, "L85 landed at `18b7d2da`") checked clause-by-clause
against the receipt: verdict mapping exact; "except U04's sha readback" mirrors receipt §8 item 1
(and inherits N1's incompleteness); F-2 detail matches §5 exactly including line cites
(`u02-results.json:41`, `u03-results.json:18`), the 62-vs-64-char distinction, the u02b 94-B match,
and the truncated digest form `9b9ff09cf0f6105c7b…1d92`; F-1/F-3/F-4 (merged)/F-5/F-6/F-7 summaries
are faithful condensations with no severity inflation; "Disposition effect: none on L03/H17" matches
receipt §9. No in-place edits: `git log` over the L85 receipt + evidence paths shows exactly one
commit (`18b7d2da`); `git diff --stat 18b7d2da..HEAD` over both paths is empty at HEAD `1a377907`.
The sealed-receipt rule was respected. One advisory: the fold's "no drift since 08:45Z" echoes the
receipt's §8 header, which F-6 itself flags as internally imprecise — carried faithfully, not a fold
defect.

## 4. Q4 — Pin custody: **INTACT**

- `18b7d2da`, `fd7838eb`, `6d88b0b9`, `bc1d5c9a`, `c81249e9`, dispatch pin `f5ddc4f7…`, lane-HEAD
  pin `3922ed75…` are all valid git objects; `fd7838eb` and `18b7d2da` are ancestors of HEAD;
  dispatch pin is an ancestor of `fd7838eb` (evidence §A/§B).
- All 14 L45c artifact blobs at HEAD are byte-identical to the audit-log §A list (0 differing), and
  the L85 receipt/audit-log blobs are unchanged since landing (evidence §C).
- Cited provenance blobs verified as real objects at their claimed commits: `18d99398…` ==
  `fd7838eb:…/app.js`; `3d53a3a0…` == `f5ddc4f7:…/index.html`; `45dbe511…` == `3922ed75:…/index.html`
  (evidence §B). Context note (not a defect): `fd7838eb:…/index.html` is `18811bb9…` (changed by
  `838163b8`, favicon, after the baseline was written); baseline.json scoped its claims to the
  dispatch pin and lane HEAD at observation, and L85 never cites the landing-commit index blob.
- L85's §0 statement ("diff restricted to L45c receipt + evidence dir is empty") reproduces exactly.

## 5. Q5 — No-closure framing + hygiene: **CLEAN**

- The L85 receipt claims **no** register change, **no** closure, **no** acceptance: §9 explicitly
  disclaims single-reviewer scope, test re-execution, browser re-execution, HTTP/login/token actions,
  commits, and reserves all dispositions/register states to the orchestrator. The fold likewise
  states "Disposition effect: none on L03/H17 (unchanged, orchestrator-only)". No closure-by-
  inference anywhere in the receipt, audit log, or fold.
- Credential scan (this review's own, patterns per evidence §G): L85 receipt 0 run-hits; audit log
  18 hits, all classified — 16× 40-hex git blob IDs, 2× 64-hex sha256 digests, 1× 62-hex (the F-2
  example), 1× 53-char prose enumeration ("password/passwd/passcode/…") — **zero credential
  literals**; L45c artifacts: 0 credential-pattern hits, hex runs are blob IDs/digests only (plus
  N2's 61-char typo, not credential-shaped). Known false-positive classes (digests, blob IDs,
  pattern prose) classified, not echoed as secrets.
- This review's writes are exactly the two boundary paths (receipt + this evidence dir); `git status`
  shows only other lanes' untracked artifacts (L99/L102 dirs), untouched by this lane.

## 6. Verdict summary

| Question | Verdict |
|---|---|
| 1. F-advisory soundness (F-1…F-7) | **SOUND** — all seven CONFIRMED; none overstated/unsupported/double-counted |
| 2. Q-verdict soundness (Q1/Q2/Q4/Q5 SOUND, Q3 PARTIAL) | **SOUND** — all coherent; Q1's exception-enumeration incomplete by one quote-level item (N1, advisory) |
| 3. Fold-only correction fidelity | **FAITHFUL** — no drift, sealed receipt untouched post-landing |
| 4. Pin custody | **INTACT** — all pins/blobs valid; byte-identity from landing to HEAD |
| 5. No-closure framing + hygiene | **CLEAN** — no closure claims; independent scan clean |

**Overall:** the L85 audit is sound. Its seven advisories are all supported by the evidence it cites,
its five verdicts are coherent, its fold representation is faithful, and its pin/blob custody claims
reproduce exactly at HEAD. The blocker-report reframe's evidence-quality row may rely on L85's
F-1…F-7 as recorded, with two additive advisories from this review (N1, N2 below) — neither changes
any L85 verdict or any L45c disposition.

## 7. Findings of this review (advisory; for the orchestrator)

| ID | Severity | Finding |
|---|---|---|
| N1 | Minor (missed receipt inconsistency) | L45c receipt §4 U01 row (line 47) quotes "7 existing profiles inspected · … 1 account setup required … at that time", but `u01-results.json:9` / `u01-empty-inventory.json:7` record "0 existing … 0 account setup" at U01 time (profiles dir empty at baseline; first writes 04:56:56Z). "7/1" first appears at U06 (~06:49Z) — a later-summary quote misattributed to U01. L85 noted the u01 files carry the 0-profile line but did not reconcile the receipt quote; Q1's "except U04's sha readback" enumeration is therefore incomplete by one item. No disposition effect; same cosmetic class as F-2. |
| N2 | Cosmetic (missed digest-length defect) | `baseline.json:27` records the app.js working-tree hash as "sha256 36D077EF…31585" — **61 chars**, an invalid SHA-256 length (same class as F-2). L85 §E classified baseline provenance hashes as sha256 digests without a length check. The blob-identity claims (40-hex, verified §4) are unaffected; the "served file byte-identical" phrase cannot be re-verified from the typo'd hash. `baseline.json:34`'s hash is a valid 64 chars. No hygiene impact. |

## 8. Non-claims of this review

Single-reviewer audit (no independent-agent review performed); no register/ledger/CURRENT-STATUS
change; no test-suite execution, no docker, no browser re-execution, no app HTTP calls; live-container
observations in L85's audit log accepted as lane-executed records (not independently re-run); no git
commits or pushes by this lane; findings advisory only — all dispositions and register states remain
the orchestrator's to decide.