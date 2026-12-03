# Cancellable first-access worker — early frozen repair

2026-12-03. Base `39282ebd9653736d8d3790200cc75e1b66de4ad0`; no rebase,
integration or push. This is the requested early source/security/cancellation
checkpoint for parent independent review, **not actual-token-lab permission**.

Keep [blocked dialog receipt](first-access-dialog-v1.md), its source snapshot,
first clipping capture, six passing cases,2021ms busy-cancel failure and60.10s
idle timeout unchanged. Keep original1c security source/snapshot and independent
review scope unchanged. No stage05 application source was read or changed.

## Repair boundary

New normal UI actions use one in-process PowerShell5.1 MTA runspace per
operation, not the synchronous legacy dot-source test entry. No new framework,
service, broker, DoEvents, reentrant pump, HTTP auth route or token transport.

- The original interactive/current-user/STA/input-desktop gate remains on the
  UI. Native `Operation.FromUi` can grant an operation only there. The worker
  checks same process/current SID plus cancellation/deadline, **not another
  interactive STA preflight**. Actual MTA worker tests also prove it cannot mint
  another UI permit.
- Initial form creation no longer performs blocking Docker/health proof. It
  identifies the ownership record as **checked on Read**, not pre-verified.
  The authenticated token-free URL is shown after successful proof/presentation.
  Explicit Read remains one-shot. Read/Reveal/Browser disable while pending.
- Authority/source/host/user/live ID/image/nonce/state/mount/bridge/security/
  loopback/health, pre-read boot equality and post-read authority/boot equality
  remain required. Worker checks cancellation between phases, before/after
  native inspections/file reads/health steps, immediately before private Read,
  after Read and before completion. No read/reissue/restart/retry on cancellation.
- Runspace-local inspection wrapper replaces the core's logging Docker runner
  **only in that worker**, accepts inspect/version only and uses bounded,
  cancellation-aware native execution. It cannot issue start/stop/exec there.
  The fixed private token command has its own256-byte stdout AND stderr path,
  exact saved ID/non-root user/static program, strict UTF-8/format/expiry and no
  logging. Existing core/manager and application remain unchanged.
- Health uses no proxy/redirect,2000ms response/deadline,100ms body-read timeout,
 2049-byte cap and cancellation checks; it aborts/disposes its own request.
  It does not authenticate. Actual HTTP stall injection is NOT_RUN here.
- Opaque native operation holds any private result; no public secret property,
  serialized job result, raw token in BeginInvoke/state/event args, worker
  stream, log, URL, argv, environment, file or screenshot. Worker never updates
  controls. UI checks current operation generation, completion/cancellation,
  cleanup and expiry, then presents only on its original UI thread.
- Close/Escape/timer first invalidate generation, cancel and clear/remask.
  Native loop terminates only its own exact private/inspection process object,
  never Docker daemon/management or a process tree. Streams drain boundedly;
  buffers clear on success/failure/cancel. Managed/native string copies are
  **not** promised forensic zeroization.
- Worker join budget is3000ms. The close/join path does not call blocking
  Stop/Dispose on an unfinished pipeline. Unproved termination/drain is
  **UNCERTAIN**, never PASS; no retry.
  Normal UI has fixed visible UNCERTAIN guidance on an available desktop.
  A missing desktop still cannot display anything: no console/secret fallback.

The worker lives inside hash-bound `FirstAccess.ps1` and `NativeFirstAccess.cs`.
The existing new-fresh-launch capsule hashes both. New bytes require a new
fresh bundle; no old capsule/manifests were re-signed, migrated or adopted.
Creator/VBS/core/manager/canonical assets and image033 pin stay unchanged.

## Actual synthetic repair replay

[`Source hashes, exact populations and results`](evidence/first-access-worker-v1/qualification.json).
Frozen inputs:
`G:/NexusQualification/first-access-worker-private-v1/raw-worker-source-v2`.
Both archive options plus staged overlays;2063 owner Git/overlay files.
The preceding worker-v1 snapshot also remains retained. Final v2 adds explicit
UNCERTAIN guidance; native runner bytes are identical and were not retested
merely for that display change.

Actual owned Form + nested MTA runspace + synthetic private child, **9/9
expected-outcome cases**:

| Case | Actual boundary |
|---|---|
| Success | Empty before consent; one read; masked UI-thread presentation and explicit Reveal; clear/dispose |
| Cancel in pre-authority | Responsive cancel, zero private reads, worker drained |
| Cancel in health | Same; health seam waits cooperatively, no actual network |
| Cancel during private Read | Exact synthetic child terminated, both streams drained, no presentation |
| Cancel in post-read proof | Private result disposed, no presentation |
| Cancel in browser preflight | Zero private reads/browser calls; worker drained |
| Completion queued before Close | UI deliberately waits without pumping; Close invalidates queued result, no late presentation |
| Busy deadline | Actual shipped60-second UI timer/operation deadline during a waiting health seam; zero private reads |
| Uncooperative nonsecret4.2s fixture |3000ms join cannot prove cleanup: expected UNCERTAIN, not a successful cleanup. Fixture then boundedly drained/disposed by test |

Repeated Read/Reveal/Browser attempts while pending do not create another job
or read. Synthetic private buffers were checked disposed without displaying
their contents. Nested runspaces leave a synthetic NEXUS_STATE_DIR unchanged;
no application package/profile or protected operator state is loaded. This is
not an OS sandbox or proof against arbitrary same-user code.

Affected native pipe **12/12 PASS**, original orchestration **15/15 PASS**,
capsule **10/10 PASS**, guarded contract **25 PASS**, zero guard events.
Replays are justified by changed native runner/opaque holder/helper boundary.
Legacy15 still tests its original synchronous seam; the new9 tests cover the
normal asynchronous UI path and do not pretend the old15 proved runspace
cancellation. Capsule10 mocks original owned authority as before.
MTA/no-desktop guidance meanings were retained and actual fixed UNCERTAIN
guidance was additionally rendered in the owned failure form.

All fixtures use synthetic NONAUTH code and own controls/processes only.
No actual token/Docker/browser/clipboard operation, uncontrolled keyboard,
new screenshot or old-lab access. Original native114/full suite not replayed.

### Retained implementation/test failures and scope error

- Initial new probe compilation tried to reference an in-memory assembly with
  an empty Location. Corrected the **test-only** probe to use opaque reflection.
- First worker attempt lost its operation argument when dot-sourcing the
  manager's parameter block. It failed before read. Preserve the request before
  dot-source and restore context/path/action; subsequent worker tests pass.
- An erroneous replay command selected the **unchanged owned44 mock harness**
  once (Root `.../do-not-use`).44/44 passed with zero external/native-compilation
  calls. This was unnecessary; retained tool output/mock artifacts are **not
  new repair or convergence credit**. It was not rerun to fabricate a log.
- Final source adds explicit UNCERTAIN wording, with its own guidance replay.
  Earlier frozen worker/native/results remain retained, not overwritten.

## Open gates / next bounded work

This is **PASS_SCOPED_EARLY_WORKER**, awaiting independent affected native/
runspace/late-presentation review. Actual-token lab stays CLOSED.
Current9 are actual form/runspace/process tests but authority/health are test
seams; real observation/HTTP/native Linux reader/token/consume/restart remain
NOT_RUN. Hardware/OS calls that do not return within the join budget yield
UNCERTAIN; no unconditional wall-clock cleanup guarantee is claimed.
Runspace startup/allocation-failure cleanup is source-reviewed only, not fault
injected in the named9; independent review must include that separate path.

The original seven-case complete-dialog harness needs an asynchronous-seam
adaptation/replay preserving its meanings, not a waived or lengthened timeout.
Its old392 results and screenshots remain historical, not promoted to this
source. Actual shortcut replay on the new complete candidate, full pending/
failure rendering/focus, worker-path race/expiry counterexamples beyond the
named9, actual DPI and human accessibility remain separate follow-on gates.
No claim of completed ordinary first access/installation or acceptable
43-character manual entry. No Copy feature, clipboard-history claim, native
method certification, human acceptance, release/live VPN or latest-image claim.
G16 remains parent publication/readback; owner local commit only.
