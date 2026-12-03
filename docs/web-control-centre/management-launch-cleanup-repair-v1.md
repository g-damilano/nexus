# LAUNCH-IR-01 — strict cleanup liveness proof

Date: 2026-12-03. Owner branch `work/deployment-mount-preflight-v1`.
Parent `d1b4565e46e0d68b5de11f040c386fc8529f2f88` remains immutable/published.
Coordinator integration `f76d52c9931a2b1660ccd5c4446fdad94df4d98c` and README-only
main `df31733a359cb7e2355751f7ef98c6fc6fedf847` are reported verified. Read the
new parent directive and independent frozen-source review before this change.
AGENTS, pinned v0.3 hash and existing native-method limitations remain unchanged.
No merge/rebase/reset, main/index, other-worktree or application/mirror change.

## Finding and minimum originating-layer repair

Independent review reproduced **LAUNCH-IR-01** on exact d1:
after40 failed mocked health checks, return exact-owned inspection JSON with
`State.Running` omitted only during cleanup. PowerShell treats missing as null:
the old code skips Stop and accepts `-not $null`, falsely claiming
`owned_container_nonrunning_retained` while the simulated object remains running.
This is a custody-proof defect, **not** a false management-health success or a
demonstrated real operator-container incident. Original54 passes and actual
fresh launch remain valid historical observations; they do not close this hold.

Only the cleanup proof boundary changed:
- Require current `State.Running -is [bool]` **before** deciding whether to Stop.
- Stop once only if that proven boolean is true, targeting the same exact ID.
- Afterwards require exact expected ID **and** strict boolean false.
- Missing/null/string/numeric/object state yields
  `unknown_or_refused_requires_owned_resource_review`, never a stopped claim or
  blind Stop. Existing name/image/nonce/ID fences, no retries and no deletion
  remain intact.

No owned-instance lifecycle implementation was in progress or discarded. It is
paused at this recoverable repair checkpoint. No ownership manifest, adoption,
new credential policy or broader behavior is added here.

## Frozen inputs and actual tests

Repaired raw-LF inputs:
- `G:/NexusQualification/launch-cleanup-repair-v1/after/Start-NexusManagementCandidate.ps1`
  — SHA-256 `4261079dab4791bc6ff0d77828a395441196aef53df4753ab70f0fee9fbe4279`.
- Same directory, `management_launch_candidate_offline.ps1`
  — SHA-256 `a30baee4c4b1f89d21e0a5f2fa2474c53df871fa0e0bcf078b4be405e7ffea9b`.

Before source/native inputs were recovered as exact d1 Git bytes. Repaired
inputs are exact Git-index bytes. All original54 Run-Case bodies are retained
**verbatim**, checked against the frozen d1 test. Independent canary remains
unchanged at `G:/NexusQualification/launch-adapter-review-v1/cleanup-proof-canary.ps1`,
SHA-256 `07a04f4fb963c9a708b13742b7611b0ff814e32020614f1ef1caaac21bd78284`.
That canary's hardcoded reviewer paths were not edited by this owner.

| Replay | Actual result |
|---|---|
| New missing-proof assertion against exact old d1 source | **Expected failure**, exit1; old false cleanup claim reproduced |
| Exact original54 frozen tests against repaired source | **54/54 PASS** |
| Extended repaired-source native scope | **70/70 PASS** |
| Supported guarded Python static/canonical contract scope | **5 passed**, 0.07s; zero guard events |

Sixteen additions: seven malformed/missing current-state cases with zero Stop
calls and the simulated daemon still running; seven post-Stop malformed/missing
proof cases with exactly one Stop and no retry; strict-false current and
post-Stop positive controls. The first new case reproduces the independent
missing-property canary condition exactly. None of the original54 assertions was
weakened or removed. The same expectation fails before and passes after.

All native execution uses mocked external seams, with only synthetic event
files below fresh G: test roots. **Zero real Docker/socket/browser/native
compilation calls**, no old resource inspection, no port probe, no full suite.
No pytest network/process guard expansion. Native mocks are not an OS sandbox.
Child-only LOCALAPPDATA/TEMP/TMP and all new source/log/test data remain G:.

Allowlisted exact source identities, case populations, before failure and log
hashes: [qualification.json](evidence/management-launch-cleanup-repair-v1/qualification.json).
Raw private evidence: `G:/NexusQualification/launch-cleanup-repair-v1`.
No keys/tokens/config/protected fingerprints or raw private host logs published.

## Disposition and replay

Logical repair is **PASS_SCOPED** for these counterexamples and original
protections. Independent repaired-canary replay remains with parent/reviewer;
its hold is not inferred closed by this owner's passes. There is deliberately
no new real-Docker evidence for the changed source, and prior real fresh-success
evidence is not relabelled as an execution of these new bytes.

Replay the frozen original/extended PowerShell tests with `-Adapter` pointing to
the frozen repaired script and a **new** explicit G: test root. All external
seams remain mocked. The supported Python safe launcher runs only
`tests/test_management_launch_candidate_contract.py`.
Keep the expected old-source failure and immutable independent canary.

G16 for this repair awaits parent review/push/exact remote/index readback.
G00 native method, ordinary installation/token handoff, lifecycle/persistence,
actual browser, real daemon fault/timeout, live/release/human and whole-product
gates remain held. Next: independent canary validation of this small commit;
only then resume the separately authorized exact-owned-ID lifecycle slice.
