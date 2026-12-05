# Independent repaired recipe review

Verdict: **ACCEPT_SCOPED_REPAIRED_INCOMPLETE_RECIPE**

Date: 2026-12-05. This accepts the pinned recipe for the three authorized installed-main refusal calls, not their as-yet-unexecuted outcomes. The original `REVIEW.md` HOLD remains intact as historical evidence. Production base `70f0fbb6ce38c68009cd8fdceec3cb75efdb7ae8` is supplied unchanged; no network or Git publication verification performed.

## Exact reviewed inputs

SHA-256:

- `docs/web-control-centre/evidence/recovery-incomplete-v1/replay.py`: `7ab3387fed582aab57d3e0db297fd208c60c803f85201f12c56b07d37a889d26`
- Same directory `guard_controls.py`: `fbd32d9c46657a3dab37ea20739bad6bcf7da48cb143437e1401b64ddd357281`
- Retained `initial-held-replay.py`: `f1aaef0a2f9256b648b051db73d28d04e1bd76911f406f40bebcb53f48f2e64a` (exact original held recipe).
- Public `installed-v2-custody.json`: `6a2d82f503a3a7debf1af967f5df62266561eb70c047959fd3975bbd9f8965e4` (unchanged).

Prior independent 95-file/custody/wheel proof is reused, not counted as a new package replay. The recipe itself checks private/public custody equality, all 95 installed file hashes, and wheel SHA-256 `302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33` before fixture creation; package hashes and Nexus module origins are checked again after calls. Any changed artifact requires those checks and affected review, not a rebuild by assumption.

## Both original blockers closed at recipe level

1. Process audit guard now includes Popen/system/posix_spawn/pty.spawn plus prefixes covering os.spawn, Windows os.startfile and /2, os.exec, os.fork and os.forkpty. Socket events remain denied except socket.__new__. This is Python audit coverage, not an OS sandbox or a claim to block unaudited native process/network calls.
2. Every armed write-open is now recorded regardless of ROOT membership, using normalized full paths; unknown integer-fd opens are recorded as None and refused. Only the exact current case's normalized lock path is allowed. The final oracle requires a nonempty captured set equal to that path, not a basename match. Unexpected writes raise immediately and prevent a success report. This is write-open accounting, not proof that all filesystem metadata or native effects are unchanged.

Token pathname checks are case-insensitive and deny both read-only and read/write opens. Setup-only creation of a fresh token remains permitted; token contents are not snapshot-read. The all-file snapshot function and package function are AST-identical to the held recipe.

## Independent validation performed

- Read the complete repaired recipe and synthetic controls; AST parsing PASS.
- Ran only `F:/GitHub/nexus/.venv/Scripts/python.exe -B -I G:/NexusQualification/integrate-ux-docker-v1/docs/web-control-centre/evidence/recovery-incomplete-v1/guard_controls.py`.
- Result: **19 PASS**: 12 process/network refusals, one exact lock allowed, four recorded/refused unexpected write-opens (external same-basename, other fixture lock, non-lock file, unknown fd), two token read refusals.
- Controls extract the exact two guard functions by AST and invoke them with synthetic event arguments. They do not install the application recipe's audit hook, import Nexus, open the represented fixture files, or actually launch/connect anything. These are guard unit controls, not an end-to-end audited-operation test.
- Confirmed fresh execution root `G:/NexusQualification/recovery-incomplete-v1/installed` absent at inspection. Recipe still creates it with `exist_ok=False`; no reuse/deletion of existing application state.

## Unchanged execution contract

Actual installed `main(argv)`, real parser/imports/native Windows ACL and locks, no app/server override. Cases remain complete marked startup, partial marked startup, and complete marked recovery source to absent destination. Exact stderr/exit 1, empty stdout, no blocked events or token reads, unchanged fixture snapshots/marker, absent destination and reacquirable native locks remain mandatory. The prior installed call-order analysis remains applicable; repaired instrumentation does not change these expectations.

Application recipe **NOT_RUN** by this reviewer. Existing source test result 2 passed / 35 deselected and initial selection exit 4 remain carried historical producer evidence, not rerun or independently earned credit. No source edits, package rebuild, application/fixture/key/token access, Docker, desktop, network, service, VPN, or subagents used. Only this new external review artifact written.

Acceptance permits only the already-authorized bounded three-case replay at this exact recipe identity and unchanged retained95 custody. A failed assertion/guard event must retain its actual failure and stop; no inferred pass, weakened oracle, or extra application run is authorized here.

Controlled markers represent an interrupted state, not actual power loss or recovery fault injection. No automatic repair/protected-handoff acceptance. Native G00–G17, human, desktop/viewer, actual interruption/restore, ordinary installation, integrated/end-to-end, security and accessibility holds remain separate and unchanged. Exact private/native method authority was not newly recovered; this is independent scoped source/recipe review only.

Approach: focused repair re-review and synthetic controls selected over source churn, rebuild or broad replays because the earliest causes were observer gaps. No new product acceptance closed until installed results are obtained. Actual time/provider cost unavailable; no measured efficiency claim. No commit, remote readback or index update.
