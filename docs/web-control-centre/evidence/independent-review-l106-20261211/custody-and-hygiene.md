# L106 review evidence — custody, pin chain, hygiene, docker continuity (read-only)

Date: 2026-12-11. Lane L106 (VALIDATE). Reviewer HEAD pin (self-pinned, read-only):
`2e250b62e86a15e952eac356805d512652447b78` (expected "dc7304ce or later" — satisfied; 2e250b62
is the orchestrator fold that dispatched L106 itself).

## 1. Audited artifacts and blob pins

| File | Blob at HEAD (ls-tree) | Worktree hash-object | Match |
| --- | --- | --- | --- |
| docs/web-control-centre/container-lifecycle-qualification-l46-receipt-20261210.md | 7fa5df5c3ff7a8daa88353af97ae79ba1557252d | 7fa5df5c3ff7a8daa88353af97ae79ba1557252d | yes |
| docs/web-control-centre/evidence/container-lifecycle-qualification-l46-20261210/case-log.md | 8f39870788d3b8b0c2beffd29b0d8aef750d0c0c | 8f39870788d3b8b0c2beffd29b0d8aef750d0c0c | yes |

The receipt cites exactly ONE evidence file (case-log.md). The evidence directory contains
exactly that one file (glob enumeration). No prose reference to a nonexistent evidence file.

## 2. Landing commit and byte-identity

- Landing commit: `62b8b9fbfc785438cd3b8659d434108c813ffab1` ("docs(L46): container lifecycle
  qualification receipt — 6 local-Docker cases PASS observed, NOT_RUN honest, H01/H02 not closed
  by this subset"). Author/committer: orchestrator identity (Giacomo Damilano) — consistent with
  the campaign sole-committer rule; the L46 lane itself committed nothing, as its receipt states.
- `git show --stat 62b8b9fb`: exactly 2 files, +252 lines — the receipt (68) and case-log (184).
  Nothing outside the L46 boundary was committed by that commit.
- `git log --oneline 62b8b9fb..HEAD -- <both L46 paths>`: empty.
- `git diff --stat 62b8b9fb..HEAD -- <both L46 paths>`: empty.
- `git status --short` on both paths: clean (no worktree drift).
=> Byte-identical from landing to HEAD. Custody INTACT.

## 3. Pin-chain verification (receipt lines 5–7 claims)

- Receipt claims HEAD pin at receipt time `90f56d3f8117...`; verified: `90f56d3f` is the direct
  parent of the landing commit (`git log -1 62b8b9fb~1` = 90f56d3f) and an ancestor of HEAD.
- Receipt claims session-start HEAD `ae2fb7c3...` with four intervening docs commits
  (9ada5bf1, 0ba68447, a8b2d9a5, 90f56d3f). Verified: `git log --oneline ae2fb7c3..90f56d3f`
  returns exactly those four commits, in that order, docs-only. Claim ACCURATE.
- Receipt line 68 claims a pre-existing modification to
  docs/web-control-centre/remaining-slice-ledger-20261209.md was "left alone (outside boundary)".
  Not retroactively verifiable from current state: the ledger is clean at HEAD and its most recent
  recorded change is 9ada5bf1 (inside the claimed intervening window, before the landing commit).
  Verifiable facts consistent with the claim: the landing commit contains no ledger change; the
  ledger was not modified by L46's commit. Classified unverifiable-but-consistent (advisory A-4 in
  the receipt), not a defect.

## 4. Register non-closure verification

- UX-ACCEPTANCE-REGISTER-v1.json at HEAD: disposition map lines 53–54 keep H01/H02 at
  `"disposition": "not_run"`; case entries lines 928–954 keep `"status": "NOT_RUN"`.
- `git diff --stat 62b8b9fb..HEAD -- docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json`:
  empty — register untouched since the L46 landing through current HEAD.
- "H03" does not exist: grep for H03 across docs/web-control-centre returns zero matches; the
  register contains only H01/H02 in the H-series. The review dispatch's "H02/H03" label appears to
  be a mislabel of the actual stage-08 NOT_RUN pair (H01/H02). The receipt correctly references
  only H01/H02.
- Register scenario text corroborates the receipt's scope statements: H01 (line 937) includes
  "Actual supported clean-host install ... and reissue/restart"; H02 (line 951) includes
  "occupied port, existing state, interrupted upgrade/rollback/uninstall" — matching the receipt's
  reasons for non-closure (lines 17–18) and its NOT_RUN items.

## 5. Hygiene scan (credential-shaped literals)

Method: regex `[A-Za-z0-9+/_=-]{40,}` over both audited files (plus manual read of every token-
adjacent line). Results, classified, not echoed:

- 3 path strings (receipt lines 10, 15, 68 — repo-relative doc paths): benign, not credentials.
- 2 occurrences of a 64-hex instance-id sha256 digest (case-log lines 102, 107; identical value,
  used as the restart-persistence state check): KNOWN FALSE-POSITIVE CLASS — a state-file digest,
  not a credential value. Identical before/after restart is exactly the claim under test.
- Case-log line 14 / receipt line 61: docker image id `c5796335857b` (12 hex, below threshold) —
  docker image ID class, benign.
- All bootstrap token / csrf / session values appear only as "token (redacted)", "<redacted>", or
  as file names and byte counts (bootstrap-token 44 bytes, bootstrap-auth.json 114 bytes). No value
  is printed, persisted, or echoed anywhere in either file.
=> HYGIENE CLEAN. No credential-shaped literal remains; no scrub marker needed.

## 6. Docker continuity (read-only)

- `docker ps -a --filter name=nexus-l46`: zero containers.
- `docker volume ls --filter name=nexus-l46`: zero volumes.
- `docker ps --filter name=nexus-preview`: Up (owner preview alive; L46 cleanup claim of
  "preview untouched / Up 2 hours" is consistent with current state — uptime now reflects later
  restarts, not an L46 action).
=> The cleanup record in the receipt/case-log matches observable current docker state.

## 7. Boundary confirmation (this review's writes)

Exactly two paths written by L106:
1. docs/web-control-centre/independent-review-l106-receipt-20261211.md
2. docs/web-control-centre/evidence/independent-review-l106-20261211/ (this directory)

Pre-existing untracked artifacts of other lanes (evidence/independent-review-l102-20261211/,
...l104-20261211/, ...l105-20261211/ and their receipts) were observed in `git status` and NOT
touched. No source/test/doc edits, no register/ledger/status edits, no worktrees, no test runs,
no docker mutations (read-only docker ps/volume listing only), no commits.