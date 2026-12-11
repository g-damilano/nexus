# Independent Review — L72 (VALIDATE) receipt: retry-semantics oracle pin, 2026-12-11

Lane: **L119 (VALIDATE)** — independent, read-only soundness review of
`docs/web-control-centre/retry-semantics-oracle-l72-receipt-20261211.md` (the L72 BUILD receipt
for the retry-conflict-overwrite oracle) and its evidence directory
`docs/web-control-centre/evidence/retry-semantics-oracle-l72-20261211/` (5 files, all enumerated
and reviewed: semantics-note.md, test-file-diff.txt, test-results-post.txt,
test-results-baseline-and-midflight.txt, credential-scan-l72.txt). Orchestrator is SOLE committer:
this lane made **no commits, no pushes, no register edits, no test runs, no docker**. Findings are
advisory to the orchestrator only. Family context: same oracle family as L74 (reviewed SOUND by
L103), L75 (reviewed SOUND by L115 at 96961442), L80 (reviewed SOUND by L108); the related L76
declaration-lineage receipt was reviewed SOUND by L93 — L72 itself had NOT been independently
reviewed before this lane.

## Pins

- Review HEAD `git rev-parse HEAD`: **`96961442437ac36ffc73e023b51622e560a3a3ec`**
  (branch `feature/web-control-centre-v01`).
- L72 landing commit: **`4568e8e2`** ("test(ND-03): pin retry/CONFLICT semantics per L67 finding
  #1 — overwrite sequence, overwrite-window-closes, open-guard companion (+3 tests, 74 passed);
  verdict: deliberate fixture-level tolerance, module untouched; seam still fixture-only, no
  H2/H3/H6 closure"). Lane-start pin `bd0ec57b` is an ancestor; the lane-end pin `8c4176e5` and
  the intervening docs-only landings all re-derived (evidence `pin-and-blob-checks.txt` §1).

## Verdicts

| Question | Verdict |
|---|---|
| 1. Claim backing | **SOUND** — 25/25 substantive claims verified; zero unsupported claims |
| 2. Source verification | **SOUND** — oracle tests exist as described; all cited producer/spec line refs exact at the landing blob; post-landing drift is the documented L79 declaration only |
| 3. No-closure framing | **SOUND** — explicit no-closure/non-claims sections; no register change, gate closure, or acceptance by inference anywhere |
| 4. Hygiene + custody | **SOUND** — hygiene clean (independent scan confirms zero credential literals); custody intact (receipt + evidence byte-identical landing→HEAD) |

**Overall: SOUND.** Advisory observations A-1..A-6 below are fold-only; none alter any verdict.

## Q1 — Claim backing

Full per-claim table with verification detail: `evidence/independent-review-l119-20261211/claim-trace-l119.txt`
(claims C1–C25). Highlights:

- **Pins/blobs (C1–C5)**: all re-derived exactly — test blob `b78e9c1d…` and producer blob
  `6c8fea8b…` identical at all four lane pins (and at `d1fa5461`, matching the L67 record); frozen
  lifecycle blob `035a567c…` (`scripts/management_deployment_lifecycle.py`) identical at
  `bd0ec57b` and HEAD; the working-tree producer SHA-256 `26B72A89…` **re-derived byte-exact** from
  the blob content (LF-only; a first PowerShell-based attempt mismatched and was corrected via
  byte-exact cmd extraction — recorded in the evidence file).
- **Pinned semantics (C6–C10)**: every producer line reference verified verbatim against blob
  `6c8fea8b` at landing: 56–58 (pattern-bounded codes), 220–222 (OK⊆effects invariant), 241–243
  (open-time BLOCKED `install_entry_conflict`), 267–273 (`_next_state` failed rule), 297–300
  (completed/already-recorded), 314–321 (docstring recovery declaration, line 319), 330–335 (OK
  replay), 336–346 (in-place overwrite). Spec lines 29/110 verified verbatim at HEAD in
  `DEPLOYMENT-SPECIFICATION.md` (355 lines, same as the L76 pin). The defect-vs-tolerance
  conclusion is evidence-backed, not inferred.
- **Tests added (C11–C13)**: landing diff stat is exactly +96/−0, single additive hunk
  `@@ -575,3 +575,99 @@`; the evidence diff was re-derived from git and matches line-for-line
  (104/104); the three named tests exist at HEAD (lines 598, 633, 662) with the described
  assertions.
- **Test results (C14–C17)**: baseline 71P / post 74P captures present with both guard lines
  verbatim (guard text originates in `scripts/safe_pytest.py` lines 171/178). Runtime counts were
  NOT re-run under this lane's boundary (advisory A-4); static corroboration is strong: def-test
  delta is exactly +3 (48→51) matching the collected delta 71→74, the absolute def-vs-collected
  gap is explained by 9 parametrize decorators (unchanged count), and independent recorded counts
  exist at L67 (71 at the same test blob), L79 (74) and L112 (74-test population). The mid-flight
  oracle-strength capture (1F/73P, `assert 'OK' == 'CONFLICT'`) is internally consistent and the
  failed draft name is absent from the final file (0 occurrences at HEAD), exactly as narrated.
- **Boundary/scan/non-claims (C19–C25)**: landing commit file list (7 files: test file, receipt,
  5 evidence files) matches the declared write boundary exactly; the non-claims are explicit
  disclaimers (see Q3).

**Unsupported claims: none.** No over-reach found in any section.

## Q2 — Source verification (spot-checks at HEAD, read-only)

- The three oracle tests exist at HEAD in `tests/test_management_deployment_transaction.py` as
  described: `test_retry_overwrite_of_recorded_conflict_pins_failed_to_in_progress` (598),
  `test_retry_overwrite_window_closes_once_entry_is_ok` (633),
  `test_open_guard_still_refuses_conflict_entries_despite_retry_overwrite` (662); section header
  comment at 583–595 cites the L67 finding #1. All helpers used (`open_fresh`, `ok`,
  `observations`, `IDENTITY`, `read_only_flags`, `deepcopy`) exist in the file.
- Producer spot-checks against `scripts/management_deployment_transaction.py` at the landing blob
  (see Q1); the open-time conflict matrix (`classify_install`, lines 150–181) and the three
  conflict observations used by the negative companion test are consistent with the semantics note.
- **Post-landing drift, classified (not a receipt defect)**: `git diff 4568e8e2..HEAD` on the test
  and producer files shows exactly one source of drift — `846937d2` (L79 declaration receipt:
  contract `retry_semantics` string extended to "…plus re-evaluation_of_recorded_non_ok_entries";
  one pre-existing assertion updated to match). Both hunks sit ABOVE the L72 section, so the L72
  oracle section is **byte-intact landing→HEAD**. That L79 change is the documented resolution of
  L76's spec-fidelity caveat #2 and was reviewed SOUND by L93 — future readers should cite the HEAD
  declaration string, not the landing-era one (advisory A-6).
- **Dispatch-note correction (advisory A-5)**: the dispatch note said "L80 appended tests at the
  end of the same test file" — `c81249e9` (L80) actually touched
  `tests/test_management_topology_preflight.py`, NOT this file. The only post-landing drift in the
  L72 test file is `846937d2`. This mirrors the L115 drift-A-2 pattern (additive append, section
  byte-intact) but with a different append source; recorded so the ledger does not mis-attribute.

## Q3 — No-closure framing

**SOUND.** The receipt makes NO register change, NO gate closure (explicitly "No H2/H3/H6 closure
and no other gate closure"), NO method certification, NO human acceptance by inference, and frames
itself as a single-agent BUILD slice, not an independent-agent qualification. It explicitly
disclaims qualification of the retry/conflict-clearing semantics for real installers and keeps
L67's re-qualification advice standing ("these tests pin current behavior, they do not qualify it
for live use"). Deployment/live and ND-06 holds are explicitly untouched. The landing commit
touched no register, no CURRENT-STATUS, no other lane's files — the no-closure framing matches the
committed file list.

## Q4 — Hygiene + custody

- **Credential hygiene (independent scan, `hygiene-scan-l119.txt`)**: same pattern set as the lane's
  scan, run over the receipt + all five evidence files + the committed diff content. Result: ZERO
  credential literals — the lane's claim is CONFIRMED. All 8 pattern hits are self-referential
  pattern-name enumerations (receipt line 109; scan record lines 12–13) — false-positive class,
  classified not echoed. The pre-existing declared-fake canary name quoted in the scan record is a
  fixture identifier outside the diff hunk, consistent with L67's classification. Test-code
  identifiers introduced are pattern-bounded snake_case fixture codes only. No credential literal
  was written by this lane either.
- **Byte-identity / custody**: receipt and all five evidence files are **byte-identical from
  landing `4568e8e2` to review HEAD** (`git log -- <receipt>` lists only the landing; `git diff
  --stat 4568e8e2..HEAD -- <receipt> <evidence dir>` is EMPTY). Test/producer blobs at HEAD differ
  from landing only via `846937d2` (documented, reviewed SOUND by L93) — custody of the L72
  artifacts themselves is intact.
- **Boundary confirmation (this lane)**: written/changed by L119 only, exactly two paths:
  1. `docs/web-control-centre/independent-review-l119-receipt-20261211.md` (this file)
  2. `docs/web-control-centre/evidence/independent-review-l119-20261211/` (3 files:
     claim-trace-l119.txt, pin-and-blob-checks.txt, hygiene-scan-l119.txt)
  Nothing else touched: no source/test/doc edits, no CURRENT-STATUS/ledger/register edits, no
  other lane's artifacts (the pre-existing untracked L113/L114 dirs were neither created nor
  touched), no worktrees, no test runs, no docker, no commits, no pushes. Scratch blob/diff
  extractions were made outside the repo in the system temp area and removed at lane end.

## Advisory observations (fold-only; none alter any verdict)

- **A-1** (enumeration completeness): the receipt's intervening-landing list covers
  `bd0ec57b..8c4176e5`; a further docs-only fold `0fefb182` (CURRENT-STATUS.md +47) sits between
  the lane-end pin and the landing `4568e8e2`. The receipt's claims do not extend to that range,
  so nothing is unsupported — noted for ledger completeness only.
- **A-2** (capture artifact): `test-file-diff.txt` lines 64–65 contain CP850-rendered mojibake for
  the em-dash in a test comment (evidence bytes U+00D4 U+00C7 U+00F6 where the committed file
  carries U+2014). Known false-positive class (cf. L104 advisory A-1); content-equivalent, zero
  semantic impact.
- **A-3** (historical working-tree observations): the receipt's notes about an uncommitted
  `M CURRENT-STATUS.md` and untracked l70/l71/l45c evidence dirs were true of the lane-end working
  tree but are not re-derivable at HEAD (those dirs are now committed; CURRENT-STATUS is clean).
  Consistent with the timeline; non-load-bearing.
- **A-4** (runtime counts not replayed here): the 71/74 pass counts are capture-based; this lane
  ran no tests per its boundary. Static corroboration: exact +3 def delta, parametrize-consistent
  absolute counts, and three independent recorded counts (L67/L79/L112). Recorded, not a gap.
- **A-5** (drift attribution): L80's append went to `tests/test_management_topology_preflight.py`,
  not to the L72 test file; the sole post-landing drift in the L72 file is `846937d2` (L79).
  Recorded so the drift note is not mis-attributed to L80.
- **A-6** (citation currency): the semantics note's citation of `retry_semantics =
  "idempotent_replay_of_completed_steps"` (producer line 92) is exact AT LANDING; at HEAD the
  declaration was extended by L79. Future consumption should cite the HEAD string (mirrors L112's
  A-4 reframe guidance).

## Non-claims

- Single-reviewer audit; **not** an independent-agent qualification, **not** a full-suite
  requalification (no tests were run by this lane; counts are taken from committed captures plus
  static re-derivation).
- **No register change, no gate closure, no method certification, no human acceptance by
  inference**; findings are advisory to the orchestrator only.
- No source/test/doc edits, no ledger/CURRENT-STATUS edits, no other-lane artifact creation or
  touch, no worktrees, no commits, no pushes, no docker, no live deployment, no app run.
- Verdicts are pinned to review HEAD `96961442…` and landing `4568e8e2`; later lane landings do
  not alter these verdicts.