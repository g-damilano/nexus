# L79 (BUILD) receipt — retry_semantics contract declaration reconciliation, 2026-12-11

Lane: **L79 (BUILD)** — bounded contract-declaration reconciliation converting
independent-review advisory finding #2 from `docs/web-control-centre/independent-review-
l76-receipt-20261211.md` (landed `98913cd9`). Orchestrator is SOLE committer:
**L79 made NO commits, NO pushes**; the source/test changes sit uncommitted in the
working tree for the orchestrator.

## Pins

- Lane-start `git rev-parse HEAD`: **`98913cd9471dec18603f2225001b6e962efe3111`** on
  `feature/web-control-centre-v01`.
- HEAD moved during the lane via two docs-only landings of other lanes
  (`ec1c24a4` CURRENT-STATUS/dispatch, `b7d01b27` L77 receipt): `git merge-base
  --is-ancestor 98913cd9 HEAD` exit 0; `git diff 98913cd9..HEAD --stat --` on both
  L79 target files is EMPTY — the slice targets are untouched since the pin.
- Target blobs at pin: producer `6c8fea8b` (matches L76's verified producer blob),
  test `061e99f2` (matches L76's post-commit test blob). Working copies after edit:
  producer `94f70e9d`, test `eaa018c4` (git hash-object).
- Isolation: other lanes' untracked receipts/evidence (L69, L73 worktree, L77, L45c)
  were never read or touched. L73 docker activity ignored (separate worktree).

## Declaration old → new (producer line 92, `install_transaction_contract`)

- OLD: `retry_semantics="idempotent_replay_of_completed_steps"`
- NEW: `retry_semantics=("idempotent_replay_of_completed_steps plus "
  "re-evaluation_of_recorded_non_ok_entries")` — concatenated at compile time to the
  fixed literal `"idempotent_replay_of_completed_steps plus
  re-evaluation_of_recorded_non_ok_entries"`. No dynamic content.
- Wording basis: module docstring's "re-evaluated (recovery)" vocabulary (`retry_step`,
  lines 314-321) and L72's pinned semantics note; both retry behaviors are now named,
  matching the behavior the `4568e8e2` tests pin (CONFLICT→OK recovery, failed→
  in_progress overwrite). Full basis in
  `evidence/retry-semantics-declaration-l79-20261211/declaration-note.md`.
- **Nothing else changed**: no evaluator logic, no flags, no control flow, no other
  contract fields (`resume_semantics`, `install_steps`, `matrix_kinds`, lifecycle
  consumption all byte-identical). Diff is exactly +2/-1 producer, +4/-1 test
  (`git diff --stat`: 6 insertions, 2 deletions across the two files).

## Assertion-update disclosure

**One pre-existing assertion was updated deliberately** (no new test added; count
stays 74): `tests/test_management_deployment_transaction.py` line 82 inside
`test_install_transaction_contract_declares_steps_matrix_and_semantics` asserted the
old literal exactly; it now asserts the new literal, with a two-line comment citing
L76 finding #2. Scope item 3's "otherwise ADD one bounded test" branch was NOT taken
because the assertion existed.

## Test results (exact harness, never bare pytest)

Command: `$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B
-P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin
tests/test_management_deployment_transaction.py`

- **74 passed**, exit **0** (run twice: once pre-normalization, once on the final
  CRLF working copies — identical results).
- Guard lines verbatim: `Packaged imports: <repo>/src/nexus; offline guard active`
  and `Offline guard blocked events: []`.
- Zero regressions: same 74-test population as the `4568e8e2` post-capture L76
  independently replayed. Only extra output: the pre-existing pytest-asyncio
  `asyncio_default_fixture_loop_scope` deprecation warning (environment noise L76
  already noted; not a failure).
- Full capture: `evidence/retry-semantics-declaration-l79-20261211/test-output.txt`
  (includes `EXIT=0`).

## Mirror status (checked, not assumed)

- Repo-wide glob `**/management_deployment_transaction*`: only
  `scripts/management_deployment_transaction.py` exists.
- Grep for `management_deployment_transaction` under `src/nexus`: zero matches.
  Recursive search of `nexus/` (historical root mirror) for `*deployment*`: zero
  files. `git ls-files`: all `management_deployment*` entries live under `scripts/`
  and `tests/` only.
- **No packaged counterpart exists** → no mirror parity obligation; the scripts/-only
  status established by L67/L62 is re-confirmed. Detail in the declaration note.

## Line-ending hygiene note

`core.autocrlf=true`, `text=auto`: committed blobs are LF; checkout produces CRLF.
The edit tool initially normalized the working copies to LF; both were restored to
CRLF before the final test run and diff capture, so the working tree matches what git
would check out and the diff contains only the intended hunks (verified: stat 6+/2-).

## Credential scan status (this lane)

All files written or modified by L79 (producer, test, this receipt, 4 evidence files)
scanned against `password\s*=`, `token\s*=`, `secret`, `BEGIN [A-Z ]*PRIVATE KEY`,
`eyJ`, `AKIA`, `api[_-]?key`: **zero credential literals**. The only pattern hits are
benign prose: the pre-existing comment at producer line 57 ("arbitrary caller/secret
material", untouched by the diff) and this scan paragraph's own pattern listing
(self-referential, as L76 recorded). No credential value was read, generated, or
recorded. The pre-existing `PRIVATE_TOKEN` fixture canary in the test file is
untouched (not in either diff hunk).

## Write boundary confirmation (this lane)

Written by L79 only:
- `scripts/management_deployment_transaction.py` (modified, uncommitted)
- `tests/test_management_deployment_transaction.py` (modified, uncommitted)
- `docs/web-control-centre/retry-semantics-declaration-l79-receipt-20261211.md` (this file)
- `docs/web-control-centre/evidence/retry-semantics-declaration-l79-20261211/`
  (diff.txt, test-output.txt, declaration-note.md, pins.txt)

Not touched: CURRENT-STATUS, ledger, acceptance register, any other lane's files, any
receipt/evidence outside this lane's names. No git commit, no push, no docker, no app
run, no live anything, no scratch worktrees created.

## Non-claims

- **No evaluator logic change**: `retry_step`, `record_step`, `open_transaction`,
  `resume_transaction`, classification and validation are byte-identical; only the
  contract declaration literal and its test assertion changed.
- **No H2/H3/H6 or other gate closure**; no method certification; no human acceptance
  by inference; register untouched.
- **Seam remains fixture-only**: contract/producer level, pure, no host execution;
  the recovery semantics are NOT qualified for real installers. L67's standing
  re-qualification advice stands; this slice discharges only L76's advisory #2
  (declaration-vs-behavior reconciliation), which L76 required before any real
  installer consumes the seam.
- Findings/changes are for the orchestrator, who is the sole committer; nothing here
  authorizes a merge or deployment.
