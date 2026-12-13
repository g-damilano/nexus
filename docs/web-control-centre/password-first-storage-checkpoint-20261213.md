# Password-first storage overlay — integration-readiness checkpoint (2026-12-13)

Record type: docs/evidence fold only. No source or test edits, no commits, no
test re-runs, no external actions. This record confers no new source credit;
source qualification rests entirely on the carried-forward independent review.

## 1. Scope and directive

Produce an integration-readiness checkpoint record for the independently
qualified password-first storage overlay at HEAD `b2f44a8e429a8150e77c98595c518e7e0ba65aeb`
on branch `feature/web-control-centre-v01`, carrying forward the prior
uncommitted committed-launcher-custody record. Constraints honored:

- Zero source/test edits in this fold; zero commits; zero app/mock/browser/Docker
  test re-runs; zero staging; zero push/SSH/network/container/restore actions.
- Evidence from the producer receipt and independent validation is reused by
  unchanged-hash custody only.
- Docker preview/server/storage state untouched.
- Future mechanical commit permission is NOT inferred from this record.

## 2. Git state classification (measured pre-write, read-only)

`git status --porcelain` before this fold wrote anything contained exactly 8
entries / 15 files:

- 1 modified source: `scripts/Start-NexusPasswordFirstCandidate.ps1` (M).
- 1 new source: `tests/management_password_first_storage_offline.ps1` (??).
- 6 known documentation/evidence lane paths (3 docs + 3 evidence dirs,
  10 files): producer receipt lane, independent validation lane, and the
  launcher committed-custody carry-forward lane (exact paths in section 6).

No unrelated or unknown paths were present, so the foreign-lane STOP rule was
NOT triggered; all pre-existing work is preserved untouched. Post-write status
adds only this fold's own paths (section 7): 11 entries / 20 files total.

Runtime cleanliness (all `git diff --exit-code` vs HEAD = 0, i.e. byte-identical):

- `scripts/Start-NexusManagementCandidate.ps1` (core) — unchanged.
- `tests/management_password_first_launch_offline.ps1` (67-harness) — unchanged.
- `scripts/Start-NexusComposeCandidate.ps1` — unchanged.
- `tests/management_launch_candidate_offline.ps1` (committed template) — unchanged.
- `src/`, `nexus/` mirror, `docker/` — unchanged.
- The only delta under `scripts/` + `tests/` is the launcher overlay:
  numstat `227 / 0 / scripts/Start-NexusPasswordFirstCandidate.ps1` (purely
  additive), matching both prior records exactly.

## 3. Source hashes (measured this fold, pre-write; all MATCH the independent
review and producer receipt values)

Worktree sha256:

- `scripts/Start-NexusPasswordFirstCandidate.ps1`
  `6e3ab99f79ac4402dc94e92b3d2a532358050573c269568371ce44f190b0429f`
- `scripts/Start-NexusManagementCandidate.ps1`
  `245eeaa2f1fd935516aa8ac28b208b5b606210f0cf0a055988394bdf6445d6da`
- `tests/management_password_first_launch_offline.ps1`
  `cf9fd2bac8026849b06689efcc811eb66fa49ef15f05af612dc53aed6a27a24b`
- `tests/management_password_first_storage_offline.ps1`
  `8eb67dbd3d608a44a201e14eb65a306f379e3b1e12bfdbfc8b01cbd935bf0750`
- `scripts/Start-NexusComposeCandidate.ps1`
  `1a2942b7175725e4c21a5504c28f955c4effcf4a26b8f90331121fbd1be0f699`
- `tests/management_launch_candidate_offline.ps1`
  `45c731df79ad34f90cae4cf3effbd13fff835f29afbc297b00ff5d9b632ef64a`

HEAD-blob (committed) value for the launcher overlay source:
`a44d2ff3d0075ca9e073ecef28b2edf611848ee57fdc0b2c7446a36795e73c1a` — the
worktree overlay differs from HEAD by exactly the additive storage-profile
section (227 insertions, 0 deletions).

Pre/post consistency: the independent review's pre-run custody values equal the
values measured again in this fold; no source file changed between the two
measurements. Post-write re-measurement (section 7) confirms this fold's
docs-only writes left all six hashes byte-identical.

## 4. Reused lane evidence (no re-runs; unchanged oracle/environment)

Carried forward unchanged-hash custody only:

- Producer receipt: **25/25** storage offline cases exit 0; **67/67** launch
  offline cases exit 0; actual preflight on port 8765 `PREREQUISITES_VERIFIED`
  exit 0; port 18765 `BLOCKED` / `prerequisite_port_failed` exit 1 (pre-existing
  listener PID 6740, preserved untouched).
- Independent validation: **9/9** held-out independent cases exit 0; verdict
  SOURCE-QUALIFIED ONLY. Real preflight (no `-ApproveCreation`): port phase
  performs a temporary loopback 127.0.0.1 `TcpListener` bind (Start then
  immediate Stop) per the unchanged core `Test-NexusLoopbackPort` — TEMPBIND
  truth, not a persistent listener. Evidence path
  `D:\Nexus-preflight-evidence-independent-20261213` absent before and after;
  `creation_authorized=false`, `resources_created=false`; no resources created.
- Independent non-blocking findings carried forward: case-sensitive comparisons
  fail closed; evidence freshness split (overlay does not check absence; core
  `evidence_exists_refuse_resume` does); storage-phase recovery text still names
  the legacy G: host; legacy G:-rooted harness not runnable on this host (no G:
  drive) — old-core preservation therefore rests on byte equality plus the green
  67-harness, which is exactly what the unchanged hashes evidence.

## 5. Fold-specific carried-forward facts

- Observed-host truth: the 25/67/9 results above were produced on the observed
  host under the measured environment; this fold re-ran nothing.
- Existing manual setup completion: **UNKNOWN** (user manual activity).
- Image acquisition: **one-script clean-host H on HOLD**; no supported-installer
  claim is made anywhere in this fold.
- UX acceptance register re-verified this fold (read-only):
  `docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json` holds
  41 requirements with **34 PASS_SCOPED / 2 HOLD / 5 NOT_RUN** — unchanged, no
  status inflation. The H12 static-asset floor remains unfixed (no H12 entry in
  the register; the H12 hold is recorded in CURRENT-STATUS as the unfixed
  ambiguous static-asset floor). No register fix was made in this fold.

## 6. Prior uncommitted committed-launcher-custody record (carried forward)

The prior custody record is known and is carried forward with its exact paths:

- `docs/web-control-centre/password-first-launcher-committed-custody-20261213.md`
- `docs/web-control-centre/evidence/password-first-launcher-committed-custody-20261213/commit-qualification-measurements.txt`
- `docs/web-control-centre/evidence/password-first-launcher-committed-custody-20261213/commit-qualification.ps1`
- `docs/web-control-centre/evidence/password-first-launcher-committed-custody-20261213/pre-post-tree-state.json`

Its recorded pre/post tree state (clean before; exactly its own 2 paths after)
and commit-qualification measurements are preserved as found. Known preserved
discrepancy: the sealed launcher-checkpoint record §8 transcribed an allowlist
blob as `a878c9cd5f1f…` where the measured/committed value is `a878c9cd3f1f…`
(one-character slip at position 9); that sealed record is preserved as-found and
was not edited here.

## 7. This fold's own paths (exact allowlist of NEW/modified files)

New evidence directory `docs/web-control-centre/evidence/password-first-storage-checkpoint-20261213/`:

- `custody-status-stash.txt` — read-only custody/status/stash measurements.
- `allowlist-blob-map.txt` — 15-path allowlist, blob map, privacy + whitespace census.
- `post-write-custody.txt` — post-write status, blob map of fold-owned files,
  post-write hash re-verification.

New record: `docs/web-control-centre/password-first-storage-checkpoint-20261213.md` (this file).

Modified: `docs/web-control-centre/CURRENT-STATUS.md` — append-only; a newest
dated section was appended at the end; no existing line was rewritten.

Exact path count after this fold: **11 status entries / 20 files** (15
pre-existing + 3 fold evidence files + this record + the appended
CURRENT-STATUS.md change).

Privacy and whitespace exceptions (this fold's own files, stated explicitly):

- Privacy: all fold-owned files contain no credentials, tokens, private keys or
  customer-identifying content; pattern scan over the full 15-path allowlist
  returned 0 hits, and the fold's own files were authored without any secret
  material. User temp paths (`C:\Users\giaco\AppData\Local\Temp\opencode\...`)
  appear only as location references, not content.
- Whitespace: every file written by this fold has zero trailing-whitespace
  lines (verified at write time and re-measured post-write). The earlier
  trailing-whitespace exceptions (21 + 5 lines) belong to verbatim capture
  files in other sealed lanes outside this fold's writes and are untouched.

## 8. Stash (metadata only; read-only)

Exactly one stash exists: `stash@{0}` = commit `b65b6e51b1017b8def735b2ce14e880f2581a358`,
base `b2f44a8e429a8150e77c98595c518e7e0ba65aeb`, dated 2026-12-13 20:13:53 +0100,
containing only `scripts/Start-NexusPasswordFirstCandidate.ps1` (+206/−22). The
abandoned full-file rewrite snapshot at
`C:\Users\giaco\AppData\Local\Temp\opencode\pwf-storage-probe\rewritten.ps1`
(46,246 bytes) was verified to exist and was not modified. The stash was NOT
popped, dropped, edited or committed. Stash authorship and authorization remain
UNKNOWN.

## 9. Native process limits of this fold

- Zero application, test, mock, browser, container or network processes were
  launched. Only read-only git queries and file-hash/line censuses ran, under
  Windows PowerShell 5.1 on the observed host.
- No Docker preview/server/storage action, no restore, no SSH, no push, no
  staging, no commit.
- Measurement artifacts were written only under the approved temp directory
  `C:\Users\giaco\AppData\Local\Temp\opencode\pwf-storage-checkpoint\` and the
  fold's evidence directory.

## 10. Readiness verdict and BLOCKED scope

Verdict carried forward unchanged: **SOURCE-QUALIFIED ONLY** (independent
review, unchanged hashes). The storage overlay is qualified as source only;
this docs-only fold adds no source credit and no functional qualification.

Explicitly BLOCKED / held (not qualified here):

- Image acquisition: one-script clean-host H on HOLD; no supported installer claim.
- Deployment, live VPN operation, server provisioning: no authority in this fold.
- Existing manual setup completion: UNKNOWN.
- H12 static-asset floor: unfixed; register unchanged at 34/2/5.
- Any future commit of the 20-file working set: requires fresh explicit
  permission; this record does not grant or imply it.

Unknowns recorded honestly: stash authorship/authorization UNKNOWN; source
authors of the launcher lane UNKNOWN; existing manual setup completion UNKNOWN.

## Evidence

- [Custody/status/stash measurements](evidence/password-first-storage-checkpoint-20261213/custody-status-stash.txt)
- [Allowlist + blob map + privacy/whitespace census](evidence/password-first-storage-checkpoint-20261213/allowlist-blob-map.txt)
- [Post-write custody](evidence/password-first-storage-checkpoint-20261213/post-write-custody.txt)
- [Producer receipt](password-first-storage-receipt-20261213.md)
- [Independent validation](password-first-storage-independent-20261213.md)
- [Prior committed-launcher-custody record](password-first-launcher-committed-custody-20261213.md)