# L93 (VALIDATE) receipt — independent soundness review of the L76 receipt (landed 98913cd9), 2026-12-11

Lane: **L93 (VALIDATE)** — independent read-only audit of `docs/web-control-centre/independent-review-l76-receipt-20261211.md` (landed commit `98913cd9`), the citation source for finding #2 relied on by L79's HEAD assertion and test comment, and the last citation-source receipt in the retry_semantics chain without an independent review. Orchestrator is SOLE committer: **L93 made no commits, no pushes**; findings are advisory only.

## Pins

- HEAD pinned at lane start: **`520c13a74822102ced06e1e2ce587acf582d9857`** on `feature/web-control-centre-v01` (satisfies the brief's "520c13a7 or later").
- Review target: L76 receipt landed at `98913cd9471dec18603f2225001b6e962efe3111` ("docs(L76): independent review of 4568e8e2 … 3 advisory findings …"), 7 files, +418/-0 — receipt + 6 evidence files, no source/test/register entries.
- Chain commits re-verified as valid objects (`git cat-file -t` → commit): `4568e8e2` (review target of L76), `ec1c24a4`, `b7d01b27`, `846937d2` (L79 reconciliation), `b4e57172` (L83 review), `195ef60d`, `85576202`, `520c13a7` (L91 landing). `git merge-base --is-ancestor 4568e8e2 HEAD` exit 0.
- Dirty tree at lane start: only other lanes' untracked dirs (`evidence/interrupted-lifecycle-l88-20261211/`, `evidence/source-date-epoch-stability-l86-20261211/`) — **not read, not touched**.

## Verdicts per review question

**Q1 — Finding #2 verbatim + internal soundness: SOUND.**
Verbatim (receipt lines 96-98):

> 2. **Contract declaration vs behavior**: `retry_semantics` string (producer line 92) omits
>    the non-OK re-evaluation that the docstring documents and the new tests pin. Fine at
>    fixture level; must be reconciled at real-installer qualification (L67 advice stands).

Cross-check against the producer history (raw output in
`evidence/independent-review-l93-20261211/verification-output.txt`):
- At L76's pin `4568e8e2`, producer blob is `6c8fea8b5419b219569727adc58010c29a2c619b`
  (identical at `4568e8e2^` — confirming L76's "unchanged by the commit" claim), and
  line 92 reads exactly `retry_semantics="idempotent_replay_of_completed_steps",` —
  the re-evaluation clause is absent, as the finding states.
- The `retry_step` docstring (producer 314-322) documents "A step recorded non-OK is
  re-evaluated (recovery)" (line 319, verbatim) — the declaration-vs-docstring gap the
  finding describes is real and precisely located.
- At `846937d2` the declaration was reconciled to the two-part literal
  `"idempotent_replay_of_completed_steps plus re-evaluation_of_recorded_non_ok_entries"`
  (blob `94f70e9da09cab82ad0cbdd8dc242e22de59fe48`, verified by `git rev-parse`).
- The finding's characterization **matches the actual pre-reconciliation text** at the
  pin L76 recorded. Internally coherent: declaration gap, docstring documentation, and
  test pins all verified at the cited locations.

**Q2 — All findings enumerated, evidence-backed, retro-consistency: SOUND.**
The receipt carries 3 numbered advisories (lines 90-101) plus embedded advisories in
Q1/Q3:
1. **Redundant test (c)** — backed: verified at blob `061e99f2` that
   `test_open_guard_still_refuses_conflict_entries_despite_retry_overwrite` (lines
   659-673) repeats the exact three observations and assertions of the pre-existing
   parametrized `test_conflict_entries_never_open_a_transaction` (old blob 220-230,
   untouched). Both tests still exist at HEAD (blob `eaa018c4`); not stale.
2. **Contract declaration vs behavior** — backed (see Q1) and **discharged, not
   contradicted**: `846937d2`'s commit message explicitly cites "L76 advisory #2"; the
   L79 receipt cites this receipt as its source ("landed `98913cd9`"); L83 (`b4e57172`)
   reviewed `846937d2` all-SOUND; L91 (`520c13a7`) verified "L76 finding #2 linkage
   faithful" with verbatim quotes on both sides. The chain is consistent.
3. **Reporting granularity (loop-in-one-test vs parametrized)** — backed by the code of
   test (c) (three observations looped in one function); still true at HEAD; cosmetic.
Embedded advisories also check out: the "negative companion" framing note (the test's own
comment says "Negative companion"), and the Q3 caveats that line 110 is a roadmap row and
line 29 governs resume — both verified verbatim against the spec blob at the pin (355
lines; line 29 contains "Resume by exact installation identity and phase, not by blind
rerun"; line 110 is the ND-03 row quoted).
No finding L76 claimed is now stale or mischaracterized. One cosmetic nit: receipt Q2
calls the "re-evaluated (recovery)" quote the "module docstring" — it is the `retry_step`
function docstring (the q2 evidence file states this correctly); the cited phrase and line
range are accurate. Advisory only.

**Q3 — Replay/observation claims: SOUND (no suites re-run by L93).**
- Recorded numbers: baseline **71 passed** exit 0, post **74 passed** exit 0, +3 = 74,
  both guard lines verbatim. Consistent with `test-capture.txt` (both runs captured,
  guard lines present, exit lines recorded) and with `q4-receipt-accuracy.md`
  (673 lines / 51 test functions / 9 parametrize decorators — all independently
  re-counted by L93 at blob `061e99f2`; 48→71 and 51→74 expansions consistent).
- Harness command recorded in `test-capture.txt` matches the canonical pattern:
  `scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin` (never bare pytest).
- The baseline swap's CRLF/BOM caveat (hash-object `e880ee9a…` differs by encoding,
  content semantics identical) is honestly disclosed in the capture.

**Q4 — Blob/pin custody: SOUND.**
- Lane-start pin `4568e8e2…` valid; mid-review pins `cd02c16d`, `56c80890`, `210aac99`
  all valid commits; lane-end `8c4166e5` valid (docs-only since, as stated).
- Blob citations all verified by `git rev-parse <pin>:<path>`: producer `6c8fea8b…` at
  `4568e8e2` and `4568e8e2^`; test `b78e9c1d…` → `061e99f2…`; lifecycle
  `035a567c3bdd7f58f1bb8966cceee68bbb24ea07` = `scripts/management_deployment_lifecycle.py`
  at the pin, untouched. `+96/-0` single additive hunk `@@ -575,3 +575,99 @@` confirmed;
  `test-file-diff.txt` byte-identical to the actual diff (5240 chars both, exact match
  after trim — L93 re-verified); evidence dir of `4568e8e2` exactly 5 files (commit stat).
- No invalid or mismatched pin found anywhere in the receipt.

**Q5 — Hygiene + byte-identity + boundary: SOUND.**
- Credential scan (L93, independent) of the receipt + all 6 evidence files against
  `password\s*=`, `token\s*=`, `secret`, `BEGIN [A-Z ]*PRIVATE KEY`, `eyJ`, `AKIA`,
  `api[_-]?key`, `PRIVATE_TOKEN`: evidence dir **zero hits**; receipt has exactly two
  hits — line 106 (the scan's own self-referential pattern list) and line 109 (the
  `PRIVATE_TOKEN` fixture-canary **name** only, no value). Both benign, matching the
  receipt's own scan disclosure. No credential literal read, generated, or recorded.
- Byte-identity: `git diff 98913cd9..HEAD -- <receipt path> <evidence dir>` is EMPTY;
  receipt blob `d2e8f43d…` identical at `98913cd9` and HEAD; all 6 evidence blobs
  unchanged. Custody intact through 520c13a7.
- L93's own writes are exactly the two boundary paths (this receipt + the evidence dir
  below). No source/test/doc edits, no CURRENT-STATUS/ledger/register edits, no L86/L88/
  L90/L92 artifacts created or touched, no worktrees, no test runs, no docker.

## Retro-consistency summary

L76 (98913cd9) → L79 (846937d2, cites "L76 advisory #2", reconciles declaration, blob
`94f70e9d`) → L83 (b4e57172, all-SOUND review of 846937d2) → L91 (520c13a7, blob chain
identical to HEAD, "L76 finding #2 linkage faithful"). The test comment at
`tests/test_management_deployment_transaction.py` lines 82-85 cites "L76 finding #2" and
matches the finding's wording. Every link verified; no contradictions, no stale claims.

## Non-claims

- **Single-reviewer read-only audit** of one receipt (L76/98913cd9) and its citation
  chain; not an independent-agent panel; no suites re-run (L76's recorded counts were
  checked for internal consistency against its evidence files only).
- **No register change; no closure claims** (no H-gate, no method certification, no
  human acceptance by inference); the L76 receipt's own non-claims stand as recorded.
- **Findings are advisory to the orchestrator** (sole committer); nothing here authorizes
  a module change, merge, or deployment.