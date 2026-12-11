# Independent Review — L67 (VALIDATE) receipt, 2026-12-11

Lane: **L67 (VALIDATE)** — independent, read-only code review of the two most recent landed
source commits. Orchestrator is sole committer; this lane made **no commits and no pushes** and
modified **no source or test file**. Single-reviewer review; advisory to the orchestrator only.

## Pin

- `git rev-parse HEAD` at lane start: **`d1fa5461689d734dc3064270b91b45cb0c530300`**
  (branch `feature/web-control-centre-v01`) — matches the expected pin.
- Commits under review: **`147923668f9ca32c94112780d7dec3f6349b0c1b`** (ND-08 /status route)
  and **`d1fa5461...`** (ND-03 installer-transaction producer, the pin itself).
- Isolation: the main working tree carried concurrent uncommitted L63/L64/L45c edits at lane
  start; **all review used committed blobs only** (`git show <commit>:<path>`, `git diff`,
  `git rev-parse <commit>:<path>`, `git ls-tree`). Test replay ran from a detached scratch
  worktree at the pin (`H:\nexus-l67-wt`), removed at the end (see
  `evidence/independent-review-l67-20261211/worktree-record.txt`).

## Verdicts

| Commit | Verdict |
|---|---|
| `14792366` — feat(status): ND-08 login-free /status route | **CLEAN** (2 advisory observations) |
| `d1fa5461` — feat(lifecycle): ND-03 installer-transaction producer | **CLEAN** (1 advisory observation) |

Per-commit detail with blob/line refs:
`evidence/independent-review-l67-20261211/commit-14792366-findings.md` and
`evidence/independent-review-l67-20261211/commit-d1fa5461-findings.md`.

## Answers to the review questions (summary; evidence in the per-commit files)

**(a) Oracle strength — strong; guarantees are tested, not tautological.**
- ND-08: the frozen literal payload oracle (`EXPECTED_STATUS`, test line 53–70) fails if
  `/status` leaves the public set (→401) or if any sanitized field drifts; fail-closed,
  canary-absence, query-400, non-GET 403/403/405, health/internal regression and
  byte-parity tests all bind to real behavior. Two weak asserts noted (canary test injects
  nothing — sanitization is carried by the frozen-payload oracle; `'" /status"' in source` at
  test line 252 is subsumed by the functional membership test). Neither creates a gap.
- ND-03: every headline guarantee has a failing-if-removed test — effects at most once
  (deepcopy-compare + count==1 across record/retry/recovery), recorded-OK replay strict
  (hostile evaluation against an OK step replays recorded outcome with `replayed: True` and
  zero ledger change), resume at first non-OK step / never zero (plan-UNKNOWN and 6-OK cases),
  conflicts never open (3 conflict observations → BLOCKED `install_entry_conflict`, no `steps`),
  no-echo (identity, observations, evaluation material), and ledger-invariant enforcement
  (`ok_without_effect` corruption → BLOCKED across all three operations).

**(b) Security posture — confirmed from committed blob.**
- Public set at `14792366:src/nexus/management/server.py` line 297 (blob `1f46d30f...`) is
  exactly `{"/", "/health", "/status", "/api/login", "/api/auth"}` plus `ASSETS` membership;
  the commit's server.py diff contains no other route/middleware/session change; internal
  `/api/status` stays session-gated (401, regression-tested).
- The handler (lines 388–407) reads no `request` attribute; observations are literals;
  GET-only registration (line 946). The projection emits only fixed-vocabulary keys and never
  copies extra input fields; refusals are unreachable from hardcoded observations.
- ND-03 is `scripts/`-placed (not routed); its no-echo posture is enforced by pattern-bounded
  identities/codes and fail-closed validation.

**(c) Flags / discipline — all false, fail-closed defaults present.**
- ND-08: all seven FLAGS `False` in every projection result (module lines 125/171/241);
  route payload carries `fixture_only: true`, `overall: "unknown"`.
- ND-03: all seven lifecycle FLAGS hardcoded `False` in every result via `_blocked`/
  `_flags_false`; asserted across all families including a dedicated all-entry-points test.
  Malformed ledger/step/evaluation/identity → BLOCKED or UNKNOWN; unknown never becomes OK.

**(d) Mirror parity at commit — verified by blob identity.**
- `status_projection.py`: `src/nexus` = `nexus` = `scripts/management_status_projection.py`
  = blob `6f316088...` (three-copy parity; scripts copy pre-existed identical from 46f4e535).
- `server.py`: `src/nexus` = `nexus` = blob `1f46d30f...`.
- SHA-256 cross-checks reproduce the receipt digests (projection `27EC7D57...` byte-exact;
  server `A829EDBE...` is the working-tree CRLF digest — blob stores LF under
  `core.autocrlf=true`/`text=auto`; same content, no discrepancy).
- ND-03: mirror obligation N/A as claimed (no src/nexus or nexus/ file changed); frozen
  lifecycle blob `035a567c...` identical parent↔commit and untouched; lifecycle test blob
  `09224f00...` unchanged; new-module blob IDs match the receipt (`6c8fea8b...`, `b78e9c1d...`).

**(e) Receipt accuracy — no overclaim or misattribution found.**
- ND-08 receipt numbers reproduce from committed evidence and runtime replay: 8 new passed;
  31/16/28/45/41 fixture suites; batch-composition 5F/37P identical before/after with the
  identical pre-existing FAILED name; line refs (28, 293–299, 388–407, 946) exact; guard lines
  verbatim in test captures; credential-scan claim (§9) independently reproduced (lines
  142/414 are pre-existing assignments outside the hunks; canaries are declared fake fixtures).
- ND-03 receipt numbers reproduce: 71 passed (static node count = 71 and runtime = 71),
  50/93/87 adjacent results with verbatim guard lines in committed `test-results.txt`.

**(f) Boundary — both commits touch only declared files.** Name-only diffs list exactly the
declared source/mirror/test files plus each lane's own receipt and evidence directory. No
register, CURRENT-STATUS, other-lane or stray writes in either commit.

**(g) Scoped test replay at the pin** (detached worktree, exact harness, guard lines verbatim —
full output in `evidence/independent-review-l67-20261211/test-captures.txt`):
- `tests/test_management_status_route.py`: **8 passed**, exit 0.
- `tests/test_management_deployment_transaction.py`: **71 passed**, exit 0.
- `tests/test_management_status_projection.py`: **31 passed**, exit 0 (adjacent regression).
- `tests/test_management_server.py`: **16 passed, 1 warning**, exit 0 (adjacent regression).
Guard lines observed: `Packaged imports: <repo>/src/nexus; offline guard active` and
`Offline guard blocked events: []` in each run.

## Advisory observations (severity-ranked; none block, all informational)

1. **[Low, ND-03] Conflict-record overwrite on retry.** `retry_step` on a recorded non-OK entry
   replaces the entry with the caller's new evaluation (producer lines 336–341), so a recorded
   CONFLICT can be recovered to OK and the ledger state can move failed→in_progress. Safe at the
   fixture/contract level (caller owns the ledger; no trust boundary crossed) and documented, but
   if this seam later drives a real installer, the conflict-clearing semantics should be
   re-qualified before live use.
2. **[Low, ND-08] Hardcoded management observation.** The route handler hardcodes
   `management: observed/operational`. The payload self-labels `fixture_only: true` and the
   receipt disclaims a qualified health claim, so this is honest — but the hardcode must be
   replaced by real observed probes when they land; worth tracking so it is not mistaken for a
   wired evidence source.
3. **[Cosmetic, ND-08 evidence] Capture noise.** The committed
   `after-test_management_status_route.txt` includes PowerShell NativeCommandError text from
   stderr redirection around the result lines; counts and guard lines are intact.
4. **[Cosmetic, ND-08 tests] Two weak asserts** (canary test injects no hostile input; the
   `in source` string assert at test line 252) — both are subsumed by stronger oracles; no gap.

## Write boundary confirmation (this lane)

Written by L67 only:
- `docs/web-control-centre/independent-review-l67-receipt-20261211.md` (this file)
- `docs/web-control-centre/evidence/independent-review-l67-20261211/` (4 files: per-commit
  findings ×2, test-captures.txt, worktree-record.txt)

No source/test file, no other lane's receipt/evidence, no register, no CURRENT-STATUS, no
git commit/push, no docker, no app run beyond the four scoped pytest invocations in the
detached worktree. Scratch worktree `H:\nexus-l67-wt` created at the pin and removed
(`git worktree remove --force`); out-of-repo scratch blob dumps deleted.

## Credential scan status (this lane, independent)

Scanned all new/changed committed files of both commits against
`password=`, `token=`, `secret`, private-key headers, JWT-shaped `eyJ...`, `AKIA...`,
`api[_-]?key`: **zero credential literals**. Hits are pre-existing `secrets`-module token
generation code outside the ND-08 diff hunks, prose comments, and declared fake hostile
canaries in the new test file. No credential value was read, generated-by-me, or recorded.

## Non-claims

- Single-reviewer review; **not** an independent-agent qualification, **not** a full-suite
  requalification (only the four scoped suites above were replayed; the known pre-existing
  batch-composition 5F/37P was not re-run — its identical before/after capture is taken from
  the committed evidence).
- No gate closure, no register update, no method certification, no human acceptance by
  inference; findings are **advisory to the orchestrator**.
- No live deployment, live VPN, docker or preview action; deployment and ND-06 holds untouched.
- Review is pinned to `14792366` and `d1fa5461`; later lane landings observed moving branch HEAD
  during the review do not alter these verdicts.
