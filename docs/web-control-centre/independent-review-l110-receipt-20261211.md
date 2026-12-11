# Independent review L110 (VALIDATE) — soundness review of the L55 Q01 installed-regression receipt, 2026-12-11

Lane: L110 (VALIDATE), independent soundness review of
`docs/web-control-centre/installed-regression-q01-l55-receipt-20261211.md` (landed `e17721d8`)
and its evidence dir `docs/web-control-centre/evidence/installed-regression-q01-l55-20261211/`.
Branch `feature/web-control-centre-v01`. Review HEAD pinned at start:
`2e250b62e86a15e952eac356805d512652447b78`; at review end: `22c276f6e2337ebbe6ffe19ac33151e00f17bde4`
(HEAD advanced mid-review via orchestrator commits; all identity checks re-run against the final
HEAD). **Read-only git + file audit only. No test runs, no docker, no probe re-runs, no commits,
no pushes, no register/CURRENT-STATUS/ledger/source/test edits. Orchestrator is the sole committer.**

**This review makes no register change, no gate closure, no methodology certification, and no
human-acceptance claim. Q01 remains NOT_RUN. Findings are advisory to the orchestrator.**

## Verdicts (per review question)

| # | Question | Verdict |
|---|----------|---------|
| 1 | Claim backing | **SOUND** — every substantive claim is backed by its cited evidence file or independently re-derived from git/source; no unsupported claims. Three completeness advisories (N-1..N-3), none undermining any claim. |
| 2 | Q01 state coherence | **SOUND** — the receipt feeds Q01's stage-09 qualification without implying Q01 ran or closed; register (`not_run`/`NOT_RUN`) and CURRENT-STATUS are coherent with it. |
| 3 | No-closure framing | **SOUND** — explicit no-closure banner (§ preamble, §6, §7); zero closure language anywhere; all HOLD gates remain open per their own receipts. |
| 4 | Hygiene + custody | **SOUND** — credential scan independently reproduced (zero keyword hits; hex hits classified as known false-positive classes); byte-identity landing→HEAD→worktree confirmed; write boundary confirmed at exactly two paths. |

**Overall: SOUND** (advisories noted below; no weakness found in any substantive claim).

## 1. Claim-backing table

Evidence dir contents verified: exactly the 7 files the receipt lists, no extras, no missing.
Line-anchored spot checks are in `evidence/independent-review-l110-20261211/verification-log.md`.

| Claim (receipt §) | Cited evidence / re-derivation | Verdict |
|---|---|---|
| Run pin `4fa73187` = L47c landing, matches dispatch (§1) | `git log -1 4fa73187` → "docs(L47c): H14 image qualification receipt…"; CURRENT-STATUS L1804 records dispatch at that landing | SOUND |
| Detached worktree at pin; all runs cwd=worktree; main-tree L54 bytes never read (§1) | `pin-worktree-record.txt` (command + `rev-parse` result); Run B warning paths `H:\nexus-q01-l55-wt\src\nexus\...` (full-suite-stdout L237/241); isolation enforced at safe_pytest.py:170 + ImportCheck hook (verified at pin) | SOUND (advisory N-3: "4952 files" count not re-derivable post-teardown) |
| Worktree clean except campaign plugin `zt_real_loguru.py`, SHA-256 `c56915f7…279934`, source identical, L44 precedent (§1) | Hash **re-computed** from `H:\nexus-fullsuite-wt\zt_real_loguru.py` → identical; L44 receipt line 22 precedent confirmed | SOUND |
| Pin drift disclosed: `4fa73187 → 3922ed75` via 3 commits; `3922ed75` carries src/test changes; results attributed to `4fa73187` only (§1) | `git log 4fa73187..3922ed75` → exactly `4fdb39ef`, `6a298389`, `3922ed75`; `git diff --name-only 3922ed75^..3922ed75` → `src/nexus/management/static/index.html`, `nexus/management/static/index.html`, `tests/test_management_visual_contract.py`; `6a298389` docs-only | SOUND |
| Run 0: dispatched literal, `no tests ran in 1.08s`, exit 5, cause safe_pytest.py:172 default applies only to empty argv (§2) | `harness-run0-…txt` L15–18 verbatim; line 172 verified verbatim at pin: `args = list(sys.argv[1:]) or ["tests"]` | SOUND (advisory N-1: exit code not persisted; consistent with pytest semantics) |
| Run A: dispatch + explicit `tests`, 6 collection errors, exit 2, loguru two-layer dependency, environment-attributable, population not executed (§2) | `harness-runA-…txt` L17–79: exactly the 6 named modules, `loguru._datetime`/`loguru._handler` via `runtime_logs.py:13`, `Interrupted: 6 errors during collection`, `4 deselected, 6 errors in 5.31s`, guard `[]`; CURRENT-STATUS L1002–1009 quoted phrase matches verbatim | SOUND (advisory N-2: historical record says exit 4; observed exit 2 — pytest-era difference, receipt does not rely on it) |
| Run B: L44-canonical invocation, LOGR_FACTS provisioned, full population executed (§2) | `case-log.md` C3 command record; `full-suite-stdout.txt` 256 lines with guard/summary/guard-events lines | SOUND |
| Guard lines verbatim identical in all three runs; `<repo>` literal expected per L44 (§2) | run0 L15/18, runA L15/79, runB L15/255; safe_pytest.py:171 prints the literal (verified at pin); L44 receipt L55–56 quote confirmed | SOUND |
| Run B summary `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 89.12s` (§3, line 254) | `full-suite-stdout.txt` L254 verbatim | SOUND |
| L44 reference totals identical, only elapsed differs (§3, line 244) | L44 evidence `full-suite-stdout.txt` L244: `…91.38s (0:01:31)` — counts identical | SOUND |
| FAILED set 7/7 verbatim match to AMBIGUOUS-H12 floor (L44 L237–243 / L49); zero new failures, zero errors; 4 deselected = NETWORK_TESTS (§3) | L55 L247–253 vs L44 L237–243 compared directly: identical 7 test identities (path prefix differs as disclosed); summary shows no ERROR entries; NETWORK_TESTS at pin = exactly 4 nodes (safe_pytest.py L20–26), deselection mechanism L149–161 verified | SOUND |
| Cleanup note recurred verbatim, environmental (§3) | runB L256 == L44 L246 verbatim | SOUND |
| Delta `bd7145e9..4fa73187`: 14 commits, all docs-only, verbatim list (§4) | `git rev-list --count` → 14; `git diff --name-only` → 38 paths, all under `docs/web-control-centre/`; `git log --format="%h %s"` matches `population-notes.md` §delta verbatim (8 named receipts/memos + 6 status folds) | SOUND |
| P1–P4 probes: statuses, content types, byte counts, all MATCH; no login/token/credentials/mutation (§5) | `http-probe-log.md` records all four with headers/sizes; P2 body = deployment-spec login-free sanitized status; P1 29,962 B + aiohttp/3.14.5 + doctype matches L50 memo line 155; P3 401 / P4 403 consistent with L45/L48 precedents | SOUND (advisory N-3: probes not re-run — read-only boundary forbids contact; records internally consistent) |
| P1 Range deviation disclosed; body not persisted; no credential material (§5) | `http-probe-log.md` L15–20 consistent; L50 memo §2 line 93 specifies "body not persisted" for P1 | SOUND |
| NOT_RUN list: browser U01–U08 (L45 NOT_RUN, token expired, restart forbidden); L48 pre-login only, actual zoom NOT achieved; docker suite = L47/H14 territory; H01/H02 untouched; no post-pin re-run (§6) | L45 receipt L8/57/61; L48 receipt L12/27/35/44–45; L50 memo L57–60 (§1.3) | SOUND |
| Holds unchanged: H12 floor not re-judged; H13/Q03 unchanged; preview closes no HOLD gate (§6) | L49 attribution untouched; CURRENT-STATUS L1619–1621 "no HOLD gate closes by inference from it"; L50 memo §4 L145–146 | SOUND |
| Credential scan zero pattern hits; hex hits = plugin SHA + assertion-diff hashes only; no probe body persisted except P2 JSON (§8) | Scan **independently reproduced** (see §4 below) | SOUND |
| Worktree removed cleanly; no residual state (§8) | `git worktree list` shows no `nexus-q01-l55-wt`; `Test-Path` → False | SOUND |

**Unsupported claims: none found.** Every substantive claim traces to a cited evidence file, a
read-only git re-derivation, or a verified source citation at the run pin.

## 2. Q01 coherence findings

- Register (`UX-ACCEPTANCE-REGISTER-v1.json`, read-only): line 55 `"Q01": {"disposition": "not_run", …}`;
  lines 956–985 entry with `status: "NOT_RUN"`, stage 09. Unchanged at review HEAD — no register
  edit accompanied the L55 landing, and the receipt itself disclaims register edits.
- CURRENT-STATUS (read-only): header currency L194 "H01/H02 and Q01–Q03 NOT_RUN, authority-blocked";
  L1648–1650 stage 09 0/3, register 34 PASS_SCOPED / 2 HOLD / 5 NOT_RUN; orchestrator landing record
  L1898–1915 for `e17721d8` states "**No Q01 closure claim**; register untouched; worktree removed
  cleanly"; L3094–3098 records this L110 dispatch as "Q01 feed-without-closure coherence".
- The receipt's disposition language ("reports observed results only", "Q01 register status remains
  whatever the register says", "results attributed to the `4fa73187` population only; any Q01
  disposition against a later HEAD … requires its own re-run") is exactly feed-framing: it supplies
  observed regression evidence for the orchestrator's stage-09 disposition without asserting the
  gate outcome. **No tension found.** The only wording to watch is the title's "execution receipt"
  (advisory N-4) — scoped by the explicit banner; CURRENT-STATUS already frames it as feed.
- The reframe document (§2.2 stage table, "Q01/Q02 fed by campaign") is not committed at review time
  (pending orchestrator work; L102 reviewed the asserted table). The exact reframe wording is
  therefore unverifiable from the repo — noted for completeness (N-5), outside this review's scope.

## 3. No-closure framing

- Preamble banner: "No Q01 register closure is claimed; disposition is orchestrator/register
  territory." §6: holds unchanged, no register/CURRENT-STATUS/ledger edits. §7 non-claims: no Q01
  closure, no stage-09 oracle satisfaction, no HOLD-gate closure (H01/H02/H12/H13/H14/Q03 all open
  per their own receipts/memos), no checkout→installed-image transfer claim, no equivalence beyond
  observed totals/FAILED set, no disposition decisions.
- The floor is explicitly "disclosed, not re-judged or re-frozen"; H12 attribution remains L49's.
- **Zero closure language anywhere in the receipt or evidence files.** SOUND.

## 4. Hygiene + custody result

- **Credential scan (independently reproduced):** keyword/assignment pattern scan
  (password/secret/api-key/authorization/bearer/cookie/session-token/credential + `:`/`=`) over the
  receipt and all 7 evidence files → **zero matches**, matching the receipt's claim. High-entropy hex
  scan → only the two disclosed false-positive classes: (a) pin/custody hashes (commit SHAs
  `4fa73187…`, `bd7145e9…`; plugin SHA-256 `c56915f7…279934` — re-computed and verified as the
  campaign plugin's file digest), (b) SHA-256 digests inside pytest assertion diffs and assertion
  source echoes in `full-suite-stdout.txt` (test-artifact content for the projection/composition
  tests). No credential literal in any artifact. Only persisted probe body: P2's exact expected
  JSON (27 B), per memo.
- **Byte identity:** `git diff --stat e17721d8..HEAD -- <receipt> <evidence dir>` → empty (run twice,
  against `2e250b62` and final `22c276f6`); `git status --porcelain -- <both paths>` → empty. Receipt
  + evidence are byte-identical from landing commit to HEAD and to the working tree.
- **Worktree state:** no `nexus-q01-l55-wt` in `git worktree list` or on disk; pre-existing worktrees
  (L41 baseline, campaign, L44 fullsuite) untouched.

## Advisories (no soundness defect; for orchestrator awareness)

- **N-1 (evidence completeness):** exit codes (0/5/2/1) are asserted in the receipt/case-log but not
  persisted as artifacts. All are consistent with pytest semantics given the recorded stdout
  (5 = no tests collected; 2 = interrupted during collection; 1 = failures reported). Suggest future
  lanes capture exit codes into the evidence files.
- **N-2 (citation nuance):** CURRENT-STATUS L1006 (cited by the receipt) historically records the
  no-plugin control "fails at collection (exit 4)"; L55 Run A observed exit 2 under pytest 9.2.0.
  The receipt quotes only the matching phrase and does not rely on the exit code; the divergence is
  historical/pytest-era. Worth noting if the orchestrator cites that line's exit code later.
- **N-3 (non-re-derivable observations):** the worktree "4952 files" count and the P1 body content
  (console-only, not persisted) cannot be re-derived post-teardown; both are honestly disclosed and
  internally consistent. Probe re-runs are outside this read-only review's boundary (no preview
  contact), so P1–P4 were verified as records, not re-executed.
- **N-4 (title wording):** "Q01 installed-regression execution receipt" — "execution" is scoped by
  the no-closure banner and §6/§7; the register remains NOT_RUN. Continue framing the receipt as
  stage-09 feed in any disposition wording (CURRENT-STATUS already does).
- **N-5 (scope note):** the reframe's §2.2 wording is not yet in the repo; unverifiable here.

## Boundary confirmation

- This lane wrote exactly two paths: this receipt
  (`docs/web-control-centre/independent-review-l110-receipt-20261211.md`) and the evidence dir
  (`docs/web-control-centre/evidence/independent-review-l110-20261211/`, one file:
  `verification-log.md`). Nothing else created or modified: no source/test/doc edits, no
  CURRENT-STATUS/ledger/register edits, no L102/L104/L105/L106/L107/L108/L109 artifacts created or
  modified, no worktrees, no git state writes, no commits/pushes, no test runs, no docker, no preview
  contact. Disclosure: a repo-wide read-only grep for the reframe §2.2 wording incidentally surfaced
  match lines from the L102 receipt/evidence (another lane's artifacts); they were not used for any
  verdict. One scratch file outside the repo (`$env:TEMP\l110-safe-pytest-4fa73187.txt`, a `git show`
  capture) was created during verification and deleted immediately; disclosed for completeness.
  Post-review `git status --porcelain` shows this lane's two boundary paths plus concurrent-lane
  untracked dirs (L107/L108 appeared during the review; L102/L104/L105 were committed by the
  orchestrator during the review).

## Non-claims

- Single-lane advisory review (L110), not a methodology certification, not an independent-agent
  consensus, not human acceptance.
- No register change; Q01 remains NOT_RUN; no stage-09 gate outcome asserted.
- Findings are advisory to the orchestrator, who is the sole committer and disposition owner.
