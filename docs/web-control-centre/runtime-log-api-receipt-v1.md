# LOG-A v1 — authenticated runtime-log caller

2026-12-04. Input `0353059a00f8988bafe689def971bca686988673`.
[Frozen contract](runtime-log-api-contract-v1.md).
**Local candidate; qualification/publication pending.**

## Implementation

Trusted optional `runtime_log_source` accepts only the exact qualified class.
GET `/api/runtime-logs` passes through unchanged management protection and returns
the source's fixed64 copied snapshot. No source is supplied by default:503 with
fixed unavailable state/coverage, not healthy-empty. Ordinary source failure also
returns fixed503. Detached and attached windows retain their explicit metadata.
Embedding owner retains source lifecycle; reads, logout and application cleanup
never attach/detach or reconfigure logging. Existing CLI remains unconfigured.

Only mirrored management/server.py changes in production. Qualified LOG-R,
Logger, retry producer, auth middleware, routing, configuration, UI and all other
93 package members stay unchanged. No runtime service, VPN, browser, Docker or
handoff operation. Source snapshots trust canonical in-process class integrity,
not arbitrary plugins or cryptographic producer identity.

## Baseline and first source run

Supported F:Python3.12 interpreter, real Loguru preload, original safe_pytest and
egress_diagnostic_test_cleanup; G:-owned LOCALAPPDATA/TEMP/cache, bytecode off.
Baseline at unchanged input: **4 passed/7.24s**, guard[]:
three existing management tests (public/protected shell, login/logout,
origin/CSRF/query) and existing event-read/no-feedback test.

Frozen production SHA256 (canonical LF):
`a57acde5d997a4b3bc4fbc7e25d9b68176c54266f6d5cdc1f0e28cb11627abee`.
New API tests SHA256:
`74cf3582a192e7ea751fc18abc5eb7734c8ce770f6e51932b68c184bc4e625a4`.
Current exact94 inventory delta is versioned and hash-pinned; original UI-I and
LOG-R authorities are unchanged, no wildcard or ignored extras in its oracle.

First combined source run stopped: **35 passed/1 failed/5.62s**, guard[].
All19 new API cases and16 existing server cases passed. Exact inventory closure
failed on one extra file:
`src/nexus/__pycache__/__init__.cpython-312.pyc`.
File created/modified2026-12-03T11:09:24.030870Z,1268 bytes, SHA256
`f3f404ff581f2c43990b7bf89bc34e4815e7704b334aff076c88c2664a04642d`.
It predates this unit and is not treated as permission to delete operator state.
No source hash failure, policy bypass or application failure was observed.
One preexisting aiohttp request-key recommendation warning remains.
Outer Loguru/closed-stream markers0. The event-read suffix was NOT_RUN.

Origin: qualification custody in this retained worktree, not an excuse to weaken
the exact file-set assertion. Selected recovery: commit frozen source/test/
receipt including this failure, then a fresh Git worktree at that immutable
candidate for only closure and the unrun event-read suffix. Original artifact
remains untouched. No repetition of the35 passing cases; no new environment or
dependency installation. This is a custody correction, not source/oracle repair.

## Replay

Private exact commands/results are retained at
`G:/NexusQualification/runtime-log-api-private-v1`; raw synthetic logs are not
published. Reproducible supported command from checkout, with external G: local/
Temp/opencode, TEMP/TMP/cache and PYTHONDONTWRITEBYTECODE=1:

```text
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P scripts/safe_pytest.py <absolute nodes>
  -q -x -o addopts= -o cache_dir=<fresh external G cache>
  -p loguru -p scripts.egress_diagnostic_test_cleanup
```

Original source population, in order: tests/test_runtime_log_api.py,
tests/test_management_server.py,
tests/test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed,
tests/test_management_events_http.py::test_no_query_credentials_no_mutation_CSRF_regression_no_poll_feedback.
Baseline uses original server nodes named in the preceding paragraph.
Fresh worktree replay selects only the last two nodes.

## Authority and remaining scope

AGENTS/handoff/goal/latest LOG-R receipts recovered; current branch is newer than
historical handoff. Pinned orchestration and recovered-original CALR_ROUTE/
RVR_CALR authority carry verified identities from the immediately preceding
increment. Limited structured comparison, frozen obligations and earliest-cause
counterexample review are substitutes, not full native execution/certification.
G00/native/G17 whole-product holds remain.

Approach: bounded borrowed-source route over NO_CHANGE, automatic global attach
or held viewer work. New family prerequisites exercised by original protection
baseline and actual canonical producer. One existing custody artifact was
detected; exact oracle retained and only affected/unrun checks reopen. Actual
cost/tokens/active/wait time UNKNOWN; no efficiency or convergence claim.
One installed caller seam and independent review remain pending, then coherent
publication/readback/README-only index. Full D02/viewer, default source startup,
ordinary handoff/installation, publisher/acquisition, lifecycle, broader
accessibility/security, final regression/end-to-end/human/live remain separate.
