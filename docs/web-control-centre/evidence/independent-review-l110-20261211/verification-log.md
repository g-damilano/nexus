# L110 verification log — raw command/result record (read-only review)

Lane L110 (VALIDATE), independent soundness review of the L55 Q01 installed-regression
receipt. Read-only git + file audit. No test runs, no docker, no probe re-runs, no commits,
no register/status/ledger edits. Orchestrator is the sole committer.

## Pins

- Review start HEAD (`git log -1`): `2e250b62e86a15e952eac356805d512652447b78`
  (2026-12-11 13:57:15 +0100, branch `feature/web-control-centre-v01`).
- Review end HEAD (`git log -1`): `22c276f6e2337ebbe6ffe19ac33151e00f17bde4`
  (2026-12-11 14:03:51 +0100). HEAD advanced during the review (orchestrator active);
  all identity checks were re-run against the final HEAD.
- Receipt under review landed at `e17721d8`
  (`git log --oneline -5 -- docs/web-control-centre/installed-regression-q01-l55-receipt-20261211.md`
  → single commit `e17721d8 docs(L55): Q01 installed-regression receipt ...`; same for the
  evidence dir path).
- `git status --porcelain` at review start: only untracked L102/L104/L105 receipt+evidence
  dirs (concurrent lanes; untouched by this review). No modified tracked files.

## Byte identity (receipt + evidence dir: landing commit → HEAD → working tree)

- `git diff --stat e17721d8..HEAD -- docs/web-control-centre/installed-regression-q01-l55-receipt-20261211.md docs/web-control-centre/evidence/installed-regression-q01-l55-20261211/`
  → empty (run twice: against `2e250b62` and against final `22c276f6`).
- `git status --porcelain -- <same two paths>` → empty (working tree matches HEAD).
- Conclusion: receipt + all 7 evidence files byte-identical from landing `e17721d8` to
  HEAD `22c276f6` and to the working tree.

## Evidence dir inventory

`docs/web-control-centre/evidence/installed-regression-q01-l55-20261211/` contains exactly the
7 files the receipt lists: `case-log.md`, `full-suite-stdout.txt` (256 lines),
`harness-run0-dispatched-literal-no-target.txt` (18 lines),
`harness-runA-without-campaign-plugin.txt` (79 lines), `http-probe-log.md`,
`pin-worktree-record.txt`, `population-notes.md`. No extra or missing files.

## Git re-derivations

- Run pin: `git log -1 4fa73187` → `docs(L47c): H14 image qualification receipt ...` — exists,
  L47c landing as claimed.
- Pin drift: `git log --oneline 4fa73187..3922ed75` → exactly 3 commits:
  `3922ed75 fix(ui): skip-link focus target ... (15 passed, guard clean)`,
  `6a298389 docs(L52c): H01 non-Docker journey receipt ...`,
  `4fdb39ef docs(status+ledger): fold L53r aac83d22 + L47c 4fa73187 landings ...`.
  `git rev-list --count 4fa73187..3922ed75` → 3.
  `git diff --name-only 3922ed75^..3922ed75` → `nexus/management/static/index.html`,
  `src/nexus/management/static/index.html`, `tests/test_management_visual_contract.py`
  (+ L54 evidence/receipt docs) — src/test changes confirmed, as the receipt states.
  `git diff --name-only 4fdb39ef^..6a298389` → docs-only (L52c receipt/evidence/status/ledger).
- Delta attribution: `git rev-list --count bd7145e9..4fa73187` → 14.
  `git diff --name-only bd7145e9..4fa73187` → 38 paths, all under `docs/web-control-centre/`;
  no src/, tests/, scripts/, pyproject paths.
  `git log --format="%h %s" bd7145e9..4fa73187` → 14 subjects matching
  `population-notes.md` §delta verbatim (4fa73187, aac83d22, 6bddbd4a, f5ddc4f7, 5a46ed34,
  1dce9509, 8df48353, 62b8b9fb, 90f56d3f, 0ba68447, a8b2d9a5, 9ada5bf1, ae2fb7c3, 8594e387).
- Worktree teardown: `git worktree list` → no `H:\nexus-q01-l55-wt`;
  `Test-Path H:\nexus-q01-l55-wt` → False. Pre-existing worktrees (l41 baseline, campaign,
  l44 fullsuite, fullsuite) untouched by this review.

## Source-citation verification at pin 4fa73187 (`git show 4fa73187:scripts/safe_pytest.py`)

- Lines 20–26: `NETWORK_TESTS` — exactly 4 nodes (metrics collector, runtime proxy,
  openvpn --help probe ×2) — matches "4 deselected are the four NETWORK_TESTS".
- Lines 149–161: `ImportCheck.pytest_collection_modifyitems` deselection of NETWORK_TESTS.
- Line 163–168: `pytest_collection_finish` raises `RuntimeError` on any non-packaged
  `nexus`/`nexus.*` import (ImportCheck hook claim).
- Line 170: `assert Path(nexus.__file__).resolve().is_relative_to(SRC)` — exact.
- Line 171: `print("Packaged imports: <repo>/src/nexus; offline guard active")` — literal
  `<repo>` placeholder confirmed as script behavior.
- Line 172: `args = list(sys.argv[1:]) or ["tests"]` — default `tests` applies only to empty
  argv; Run 0's "no target collected" cause confirmed verbatim.

## Custody hash re-computation

- `(Get-FileHash H:\nexus-fullsuite-wt\zt_real_loguru.py -Algorithm SHA256).Hash` →
  `c56915f7e8765fe99f28c3dafcc5607464f39e7070696e6806aed7c45a279934` — matches the receipt's
  and pin-worktree-record's custody hash exactly (source file still present, untouched).

## Evidence-content spot checks (line-anchored)

- `full-suite-stdout.txt` line 15: `Packaged imports: <repo>/src/nexus; offline guard active`;
  lines 247–253: the 7 FAILED node IDs with `H:\nexus-q01-l55-wt\` prefix; line 254:
  `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 89.12s (0:01:29)`;
  line 255: `Offline guard blocked events: []`; line 256: cleanup note. All verbatim-match
  the receipt §2/§3 citations. Warning paths at lines 237/241 show
  `H:\nexus-q01-l55-wt\src\nexus\...` (worktree isolation corroborated).
- L44 floor reference (`evidence/fullsuite-replay-post-l43-20261210/full-suite-stdout.txt`):
  lines 237–243 = the same 7 node identities with `H:\nexus-fullsuite-l44-wt\` prefix;
  line 244 = `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 91.38s (0:01:31)`;
  line 246 = the same cleanup note. Node-set equality confirmed by direct comparison;
  totals identical; only elapsed time and path prefix differ.
- `harness-run0-...txt`: lines 15/17/18 — guard line, `no tests ran in 1.08s`, guard events `[]`.
- `harness-runA-...txt`: lines 17–79 — exactly 6 collection ERRORs (test_independent_preformat,
  test_runtime_log_api/export/owner/prefilter/source) via `runtime_logs.py:13`
  (`loguru._datetime`) and `test_runtime_log_source.py:8` (`loguru._handler`);
  line 77 `Interrupted: 6 errors during collection`; line 78 `4 deselected, 6 errors in 5.31s`;
  line 79 guard events `[]`. Matches receipt §2 Run A and case-log C2 verbatim.
- Assertion-diff hex content (`full-suite-stdout.txt` lines 107–110, 125–126, 141–142,
  157–158, 166–173, 183–209): SHA-256 digests inside pytest failure output for the
  projection/composition tests (static-asset and inventory-JSON hash comparisons) —
  test-artifact content, matching the receipt §8 disclosure; not secrets.

## Register / CURRENT-STATUS coherence (read-only)

- `UX-ACCEPTANCE-REGISTER-v1.json` line 55: `"Q01": {"disposition": "not_run", ...}`;
  lines 956–985: Q01 entry, stage 09, `status: "NOT_RUN"`, oracle "All applicable critical
  cases pass, no new regression/exclusion, known failures/holds disclosed; exact package and
  evidence" — unchanged; no register edit accompanied the L55 landing.
- `CURRENT-STATUS.md` line 194: "H01/H02 and Q01–Q03 NOT_RUN, authority-blocked" (header
  currency); lines 1648–1650: stage 09 0/3, register 34 PASS_SCOPED / 2 HOLD / 5 NOT_RUN;
  lines 1898–1915: orchestrator landing record for L55 at `e17721d8` including
  "**No Q01 closure claim**; register untouched; worktree removed cleanly";
  lines 3094–3098: L110 dispatch ("L110 reviews the L55 Q01 installed-regression receipt
  (Q01 feed-without-closure coherence)").
- CURRENT-STATUS line 1006 (cited by the receipt as L1002–1009): two-layer loguru dependency
  note, "the no-plugin control fails at collection (exit 4)" — quoted phrase matches
  verbatim; note the historical exit-4 record vs L55's observed exit 2 (advisory N-2).
- CURRENT-STATUS lines 1619–1621 (cited by receipt §6): "The preview is explicitly **not**
  an H14 closure claim and no HOLD gate closes by inference from it" — matches.

## Cross-lane precedent citations (read-only)

- L44 receipt line 22: worktree "clean except untracked campaign plugin `zt_real_loguru.py`
  (copied read-only from `H:\nexus-fullsuite-wt\zt_real_loguru.py`)" — precedent confirmed.
- L44 receipt lines 55–56: "the literal `<repo>` placeholder is expected `safe_pytest.py`
  behavior (same as L41)" — confirmed.
- L45 receipt lines 8/57/61: U01–U08 all NOT_RUN, token expired `2026-12-10T10:44:41Z`,
  restart forbidden — confirmed.
- L48 receipt lines 12/27/35/44–45: post-login panels `[hidden]`, not exercised; actual 200%
  browser zoom NOT achieved — confirmed.
- L50 memo line 155: P1 observation `text/html`, `Server: Python/3.12 aiohttp/3.14.5`,
  29,962 bytes, `<!doctype html>` — matches the probe log's "Matches L50 memo observation
  exactly" claim. L50 memo lines 57–60: `docker_installed_safe_pytest.py` is H14/L47
  territory needing own authorization (memo §1.3) — confirmed. L50 memo lines 145–146 (§4):
  holds unchanged; preview closes no HOLD gate — confirmed.

## Credential scan (independently reproduced)

- Keyword/assignment pattern scan (`password|passwd|secret|api[_-]?key|authorization|bearer|
  cookie|session[_-]?token|credential` followed by `:` or `=`, case-insensitive) over the
  receipt and all 7 evidence files → **zero matches** (matches the receipt §8 claim).
- High-entropy hex scan (`[0-9a-f]{24,}`) → only known false-positive classes:
  (a) pin/custody hashes (git commit SHAs `4fa73187...`, `bd7145e9...`; plugin SHA-256
  `c56915f7...279934` — verified as a file digest of the campaign plugin, re-computed above);
  (b) SHA-256 digests inside pytest assertion diffs / assertion source echoes in
  `full-suite-stdout.txt` (test-artifact content, disclosed in receipt §8).
- No credential literal observed anywhere in the receipt or evidence. The only persisted
  probe body is P2's exact expected JSON `{"management": "available"}` (27 B), per memo.

## Review hygiene

- This review wrote exactly two paths: the receipt
  `docs/web-control-centre/independent-review-l110-receipt-20261211.md` and the evidence dir
  `docs/web-control-centre/evidence/independent-review-l110-20261211/` (this file).
- One scratch file (`$env:TEMP\l110-safe-pytest-4fa73187.txt`, a `git show` capture outside
  the repo) was created during verification and deleted immediately after; no repo artifact
  outside the two boundary paths was touched. L102/L104/L105 untracked dirs were not read,
  created, or modified. No git state writes (no commits, no worktree add/remove, no config).
