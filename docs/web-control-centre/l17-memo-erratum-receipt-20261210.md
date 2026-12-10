# L17 Memo Erratum Receipt (L32, F3, 2026-12-10)

- **Lane:** L32 (BUILD, docs-only), branch `feature/web-control-centre-v01`.
- **Authorship:** single agent; **no independent-agent review is claimed.**
- **Task:** append a custody-preserving erratum to
  `docs/web-control-centre/pin-drift-disposition-20261209.md` correcting the exclusion
  reason for `tests/test_independent_preformat.py::test_foreign_exception_no_additional_format_callbacks`
  (F3 follow-up of the L23b receipt `full-suite-replay-post-l22-20261209.md`).

## 1. Pinned HEAD at start

| Item | Value |
|---|---|
| Expected HEAD at lane start (task brief) | `1ac15390a2034794126a3df678e9c1b010445a5b` |
| **Observed HEAD at lane start (`git rev-parse HEAD`)** | `5f074578e97acc58081cbbe1cc9ead5ac2101de2` |
| Deviation | Observed HEAD is one commit **ahead** of the expected pin: `5f074578` ("Status fold: L31 landed ...; refill dispatch L32") has `1ac15390` as its direct parent (`git merge-base --is-ancestor 1ac15390 HEAD` exit 0). The intervening commit is a status/dispatch documentation commit, not content; it does not touch either file this lane edits. |
| HEAD after this lane's edits | unchanged (`5f074578...`) — nothing committed or pushed |

## 2. Files touched (exact)

1. `docs/web-control-centre/pin-drift-disposition-20261209.md` — **modified** (additive
   only): one bracketed erratum-pointer paragraph inserted after the original exclusion
   passage (original lines 17–19, text untouched), and a new "## Erratum (2026-12-10,
   F3 per L23b)" section appended at the end. `git diff --stat`: **1 file changed,
   56 insertions(+), 0 deletions(-)** — the original memo body is byte-preserved for
   custody.
2. `docs/web-control-centre/l17-memo-erratum-receipt-20261210.md` — **created** (this
   file; untracked).

Nothing else was touched. Other lanes' live untracked artifacts in the working tree
(`scripts/management_bootstrap_journey.py`, `tests/test_management_bootstrap_journey.py`,
`tests/test_provider_setup_obligations.py`, `docs/web-control-centre/provider-setup-obligations-20261210.md`,
`docs/web-control-centre/evidence/bootstrap-journey-20261210/`,
`docs/web-control-centre/evidence/provider-obligations-20261210/`) were observed in
`git status` and left completely alone — not edited, staged, or cleaned.

## 3. Before/after identity of the edited memo

| State | `git hash-object` (blob) | Bytes on disk |
|---|---|---|
| Before (at pinned HEAD `5f074578`, working tree clean for this file) | `4cb0f41a003269d4eafaef7da4f16ac6017c33ea` | 11790 |
| After (this lane's edit, uncommitted) | `3544690ef3e860e45b7659c5e0f9dcf2aa255514` | 15541 |

The diff against the index is the pure-addition diff shown above; no original line was
deleted or reworded. This receipt file's own blob hash cannot be self-recorded and is
reported in the lane report-back.

## 4. Substance of the erratum (summary)

Corrected reason per L23b receipt §5.2, its "Correction to the L17 memo" paragraph
(lines 138–140), and §10 item 3: the preformat node's gating is **two-layered** —
(1) a real-loguru import dependency satisfied via the `-p zt_real_loguru` campaign
plugin (call-phase signature only reproducible with real loguru preloaded; without the
plugin the node fails at **collection**, exit 4), plus (2) the `LOGR_FACTS` environment
variable (call-phase `KeyError: 'LOGR_FACTS'` when absent). Neither layer is pin drift
and neither is a harness regression. Replay facts cited in the erratum: pin `896b1c0c`,
capture HEAD `f9be1c87`, verify HEAD `f7310564`; python 3.12.10, pytest 9.2.0, loguru
0.8.0, aiohttp 3.14.5; plugin `zt_real_loguru.py` preserved untracked in replay
worktree `H:\nexus-fullsuite-wt`.

## 5. Boundaries observed

- **Docs-only slice: no pytest was run** (neither full-suite nor targeted); no source,
  test, evidence, register, manifest, or `CURRENT-STATUS.md` file was edited.
- No commit, no push, no merge, no deploy, no live operation.
- No credential literal appears in either file written by this lane.
- Verification method: `git status --porcelain` and `git diff` confirm exactly the two
  permitted paths appear in this lane's change set (one tracked modification, one new
  untracked file), with all other entries pre-existing untracked artifacts of other lanes.