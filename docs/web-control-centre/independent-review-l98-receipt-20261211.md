# Independent Review L98 — Soundness Audit of the L58 Full-Suite Replay Receipt

- **Lane:** L98 (VALIDATE), branch `feature/web-control-centre-v01`
- **Date:** 2026-12-11
- **Authorship:** single-agent independent review. No independent-agent review is claimed beyond this lane.
- **Subject:** `docs/web-control-centre/fullsuite-replay-post-l54-l58-receipt-20261211.md` (lane L58,
  landing commit `4ff95bae`) and its evidence dir
  `docs/web-control-centre/evidence/fullsuite-replay-post-l54-l58-20261211/` (8 files + manifest).
- **Purpose:** the L58 receipt is the ORIGIN of the H12 7-failure AMBIGUOUS pin-drift failure set that
  the pending orchestrator blocker-report reframe cites indirectly (via L81's floor and L87's
  staleness advisory). This audit is load-bearing for the H12 row's wording.
- **Method:** read-only git + file audit only. **No test runs, no suite replay, no docker, no
  commits/pushes.** Orchestrator is sole committer. Full command/output record:
  `evidence/independent-review-l98-20261211/read-only-audit-log.txt`.
- **Lane-start pin:** HEAD `5cb28d263c180c85b6e8ac027d3673a3a2acf6fd` (`git rev-parse HEAD`), as
  expected ("5cb28d26 or later"). Pre-existing working-tree state (` M CURRENT-STATUS.md`, untracked
  `independent-review-l95-20261211/`) observed and NOT touched.

## Verdicts

| # | Question | Verdict |
|---|---|---|
| 1 | Failure-set integrity (7 failures, evidence-backed, AMBIGUOUS coherent) | **SOUND** |
| 2 | Population + counts; L58→L81 transcription | **SOUND** (advisory notes A1–A3 below; no name/count drift) |
| 3 | Harness compliance | **SOUND** |
| 4 | Pin custody | **SOUND** (advisory: no git blob hashes recorded by L58; L98 verified them) |
| 5 | No-closure framing + hygiene | **SOUND** |

## Q1 — Failure-set integrity: SOUND

The 7 failures as recorded (receipt §4) match `full-suite-stdout.txt` lines 237–243 verbatim
(worktree-absolute `H:\nexus-l58-wt\` prefix, normalized in the receipt; direct file read confirms):

| # | Failed node (worktree-relative) | Evidence backing | Failure text |
|---|---|---|---|
| 1 | `tests\test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]` | stdout L237; body L61–73 | `matches_projection('app.js', …)` False — projection mismatch vs static asset bytes |
| 2 | `…::test_only_reviewed_workspace_delta_is_projected[index.html]` | stdout L238; body L74–86 | same assertion, index.html bytes |
| 3 | `tests\test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]` | stdout L239; body L87–102 | sha256(asset) `07264d24…dcfd45` ≠ proof `merged_sha256` `a08039bb…3d7` |
| 4 | `…[parent-index.html]` | stdout L240; body L103–118 | sha256(asset) `879dfd5b…f6e8` ≠ proof `merged_sha256` `a3450cb9…3a48d` (both shown truncated in pytest output) |
| 5 | `…[batch-app.js]` | stdout L241; body L119–134 | same hash pair as #3 |
| 6 | `…[batch-index.html]` | stdout L242; body L135–150 | same hash pair as #4 |
| 7 | `…::test_all_94_composed_package_members_and_mirrors_are_closed` | stdout L243; body L151–220 | inventory chain asserts pass to the final set equality; `actual == expected` fails with extra `src/nexus` files (`admin_auth.py`, `qualification_fence.py`, `providers/library.py`, `providers/README.md`, `state_recreation.py`, …) not covered by the sealed proof |

**AMBIGUOUS coherence:** the evidence supports *ambiguity*, not a definite regression or definite
pass. Each failure is a genuine assertion failure (so not "definite pass"), showing packaged static
assets / package inventory drifting from sealed proof-record hashes (so consistent with pin-drift).
The receipt neither re-pins, resolves, nor attributes root cause — it verifies the floor holds
verbatim and cites the classification chain "L44 §3.3, L41 §4". The chain is intact: the L41 receipt
(`integration-baseline-receipt-20261210.md`, Lane L41) §4 classifies all 7 as "in-set AMBIGUOUS"
(no re-pinning per mission item (a)); the L43 receipt carries the same classification forward.
No failure is under- or over-characterized: the receipt is careful to say the set is *exactly* the
known floor with zero new failures, and every claim maps to stdout lines.

## Q2 — Population + counts; L58→L81 transcription: SOUND

- Summary line (stdout L244): `7 failed, 3850 passed, 8 skipped, 4 deselected, 6 warnings in 92.00s
  (0:01:32)` — matches receipt §3 verbatim. Arithmetic: 7+3850+8 = 3865 executed, +4 deselected =
  3869 collected; internally consistent. `full-suite-exit.txt` = `EXITCODE=1 WALL_SECONDS=96.25`
  (exit 1 consistent with failures; wall ≥ summary, overhead-consistent).
- Delta claims re-verified against git: `bd7145e9..3922ed75` = **17 commits**; exactly one touches
  non-docs paths (`3922ed75`: `src/nexus/management/static/index.html`, `nexus/` mirror,
  `tests/test_management_visual_contract.py`) → "16 docs-only + 1 source" holds. The index.html
  change is one line in each of src+mirror; the test-file diff is +4 lines extending an existing
  test body with **no `def test_` or `parametrize` additions** (the only pattern match is the hunk
  header's existing function name) → Δpassed = 0 fully explained. `safe_pytest.py` at the pin
  contains `NETWORK_TESTS`/deselect logic, consistent with "4 deselected".
- **L58→L81 transcription: faithful.** L81's scope cites L58 as "7 failed / 3850 passed / 8 skipped /
  4 deselected" — matches L58 stdout L244 exactly. L81's `floor-reference-l58.txt` is byte-for-byte
  identical to L58 §4's 7 names (same order, backslash paths, parametrizations). L81's own
  `failure-names-l81.txt` + `failure-name-comparison.txt` (IDENTICAL-SET, 7 vs 7) confirm carry-forward.
  **No name or count drift** between the two receipts. L87's +1 staleness advisory on `c81249e9` is a
  separate finding and is not double-counted here; L58's own numbers were transcribed correctly.

## Q3 — Harness compliance: SOUND

- Canonical invocation recorded (receipt §1): `-B -P scripts/safe_pytest.py -q -o addopts= -p
  pytest_asyncio.plugin -p zt_real_loguru tests`, cwd = isolated worktree — includes `-o addopts=`,
  `-p pytest_asyncio.plugin`, explicit `tests` target. Matches `pin-worktree-record.txt`.
- Guard lines recorded verbatim and present in evidence: L5 `Packaged imports: <repo>/src/nexus;
  offline guard active` (the literal `<repo>` placeholder is confirmed expected behavior — verified
  at blob `dbce382a…` (safe_pytest.py @ `3922ed75`) line 171) and L245 `Offline guard blocked events:
  []` (empty — no integrity failure).
- Deviations disclosed and preserved as evidence: (1) literal dispatch without target → `no tests ran`,
  exit 5 (`deviation-aborted-…-stdout.txt` / `-exitcode.txt`; root cause `args = list(sys.argv[1:]) or
  ["tests"]` at line 172 verified at the pin blob); (2) guard-line paraphrase vs literal placeholder;
  (3) tempdir-cleanup PermissionError note (best-effort path). No unrecorded deviation found.
- Nothing was re-run by L98 (per boundary).

## Q4 — Pin custody: SOUND

- Lane-start pin recorded: `3922ed75…759` (§1, `pin-worktree-record.txt`). Finalization pins
  recorded: `f0f52fa7…` (§1) and `61a952f9…` (§7/§9). All cited pins are valid git objects
  (`git cat-file -t` → commit for all 10 checked, incl. L81's `195ef60d`/`fd7838eb`/`b7d01b27` and
  the L55 receipt landing `e17721d8`). Ancestry checks all exit 0: `3922ed75→f0f52fa7`,
  `→61a952f9`, `→HEAD(5cb28d26)`, `e17721d8→f0f52fa7`, `b7d01b27→195ef60d`, `3922ed75→195ef60d`.
- Blob checks at the replay pin: `3922ed75:src/nexus/management/static/index.html` =
  `3922ed75:nexus/management/static/index.html` = `45dbe511…3326` (mirror parity holds);
  `tests/test_management_visual_contract.py` = `f2da3065…863`; `scripts/safe_pytest.py` = `dbce382a…52d`.
- **Byte-identity landing↔HEAD:** landing commit found via `git log --oneline -- <receipt>` =
  `4ff95bae`; `git diff --stat 4ff95bae..HEAD -- <receipt> <evidence dir>` is EMPTY and
  `git status --porcelain` on those paths is EMPTY → all artifacts byte-identical since landing.
  The evidence `hash_manifest_sha256.txt` was independently recomputed: **all 8 entries MATCH**
  current files. No invalid or mismatched pins found.

## Q5 — No-closure framing + hygiene: SOUND

- No closure claimed: receipt §Scope ("No gate closure is claimed; the 7 known-HOLD failures remain
  OPEN"), §4 ("claims no resolution and closes no gate"), §8 ("Nothing in this receipt resolves them,
  certifies any method, or accepts any gate by inference… H12 gate closure remains blocked pending its
  own qualified disposition"). No register change claimed. Authorship honestly single-agent;
  orchestrator sole committer. Consistent with the H12 re-freeze-authority requirement (versioned
  re-freeze, never refreshed in place — per the L69 memo row that already cites L58 as carry-in only).
- **Credential scan (independent):** pattern `(?i)\b(password|passwd|token|secret|credential|
  passphrase|api[_-]?key)\b\s*[:=]\s*\S` over all 8 evidence files + the receipt (10 files) →
  **0 hits**. The receipt's "0 candidates" claim is reproduced. Classification notes: the receipt's
  §6 prose contains the pattern name itself (no `:`/`=` after the words — no self-match); stdout
  contains `let csrf = "";` inside a truncated JS echo (empty literal, `csrf` outside the word list);
  `LOGR_FACTS` is a temp path, not a secret. No credential literal written or echoed by this lane.
- **Boundary confirmation:** L98 wrote exactly two paths — this receipt and
  `evidence/independent-review-l98-20261211/read-only-audit-log.txt`. No source/test/doc edits, no
  CURRENT-STATUS/ledger/register edits, no other lane's artifacts created or touched (L86/L88/L90/
  L92–L97 dirs untouched), no worktrees, no test runs, no docker, no commits/pushes.

## Advisory notes (non-blocking, for the orchestrator)

- **A1 (cosmetic):** L58 §5 prose lists elapsed times "(89.12s / 91.38s / 92.00s)" while its table
  row order is L44/L55/L58; per `delta-reconciliation.md` §2, L44=91.38s, L55=89.12s, L58=92.00s.
  All values correct; only the prose ordering doesn't follow the table order.
- **A2 (evidence completeness):** L58 §6 records the credential-scan result in prose but preserves no
  scan artifact file inside its evidence dir (L81 later added `credential-scan.txt`). The claim is
  sound — independently reproduced by L98 (0 hits) — but a scan artifact would have been stronger.
- **A3 (custody granularity):** L58 records commit pins + evidence SHA-256 manifest + plugin SHA-256,
  but no git blob hashes for cited files. L98 verified the relevant blobs at `3922ed75` (above), so
  custody holds; recording blob hashes would close the gap for future lanes.

## Non-claims

Single-reviewer audit only; no register change; no closure claims; no method certification; all
findings are advisory to the orchestrator, who remains sole committer. The H12 row's wording may rely
on this receipt: the 7-failure AMBIGUOUS pin-drift set, its evidence backing, and the L58→L81
transcription are verified SOUND, with three non-blocking advisories recorded above.