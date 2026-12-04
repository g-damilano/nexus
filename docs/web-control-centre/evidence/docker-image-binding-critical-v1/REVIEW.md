# Exact image binding — independent HOLD_SOURCE / LIVE_HOLD

Candidate `0fbb1bb09a436e6403b3fa7782e77e661afe54bd`;
base `b004acba5fb64a0d5e35b3d6ad78ce8af4bdc2c3`.
**Requested unchanged native32 passed, but a necessary pure-plan exactness probe
reproduced a critical counterexample to the frozen two-exact-string contract.**
Do not approve this immutable candidate as closed-policy SOURCE_PASS_NATIVE.
No source/oracle repair, retry, further native test or live suffix followed.

## First critical counterexample

Actual pinned System32 PowerShell5.1/x64, exact candidate raw core:

| Atom | Observed |
|---|---|
| Canonical EF string positive | PLAN_ONLY |
| Perturbation | same string plus ONE trailing U+0000 |
| Input type / length delta | string / +1 |
| Ordinal equality to canonical | false |
| PowerShell case-sensitive equality | true |
| Required result | BLOCKED / image_not_qualified |
| Actual result | PLAN_ONLY / explicit_named_state_declared |
| Returned plan.image retains variant ordinally | true |

Probe exit1, stderr empty, outer0.719s. Only pure Get-NexusLaunchPlan was called:
no manager/lifecycle/Docker/HTTP, consent, authority or state operation.
Actual values are in `exactness-results.json` as semantic booleans/labels only,
not a raw NUL-bearing argument or private data.

Earliest cause: core's `-cne` comparisons at34–36 are case-sensitive but not
ordinal. Their culture-aware equality treats this distinct string as equal.
The type check correctly rejects nonstrings/arrays but cannot reject this
string variant. The field is returned unchanged in an eligible plan.
This directly violates contract lines10–16: ordinal equality to EXACTLY two
strings and rejection of every other image. A native32 pass does not compensate.

The additional one-risk probe was necessary source review of the ORIGINAL
strict-string obligation, not a new product requirement or changed candidate
oracle. It preserves the unchanged32 harness and all source bytes. Canonical
positive control and one unknown-string counterexample were paired in one
separate pure-plan invocation; no second32 cohort or broad security probe.
No actual Docker argument acceptance/execution, resource operation, HMAC bypass
or malicious-host exploit is claimed. This is a policy-gate counterexample before
those phases. The inherited comparison semantics do not satisfy the newly
reopened explicit ordinal closed-set contract.

## Unchanged requested native32 result

**32/32 PASS, exit0, stderr empty, outer3.985s** on first independent invocation.
System32 PS5.1/x64 -NoProfile -NonInteractive, same final unchanged harness:
- 2 literal-image positives AND owned no-consent entry refuses before callbacks;
- 16 unknown/tag/prefix/trailing-space/LF/case/type/array negative cases;
- 6 unchanged-priority state/target/name/port controls;
- 2 actual fresh synthetic writer/readback authorities for old and EF images,
  each mocked same-ID Stop/Start, immutable authority bytes;
- 6 signed/unsigned tamper/source/host/launch-evidence refusal controls.

Actual native parser compares function populations and proves all12 other core
function source extents byte-identical. Real native host/source hashes, HMAC,
file writer/ACL/read-only protection and handle reader are exercised in new
G-owned fixtures. Existing fixture Docker/storage/network/port/health/browser
definitions are reused unchanged; four saved actual authority functions are
restored after fixture loading. Core/owned legacy full case bodies are NOT run.
Start/Stop/health counters in public results are MOCK calls, not live operations;
adapter auth/persistence remain false. Real Docker/HTTP calls0.

Raw six-file bundle was recovered by exact immutable commit/path, NOT parent or
owner index/working files. Independent invocation reproduces native_replay's
final parameter semantics directly; native_replay itself was NOT executed
because its candidate lookup uses Git index. No worktree/index override/clone.
Fresh owned TEMP/TMP/LOCALAPPDATA/module/compiler cache precede Add-Type.
No execution-policy override, elevation, ACL relaxation, global environment
change, Docker query, socket or browser operation.

`native-plan.json` records exact command/env/cwd/timeout and pre-run manifest;
`native-results.json` retains all32 public case outcomes/counters.
No timeout/locator/source/oracle correction occurred in independent native32.
Outer times are elapsed proxies, not active/provider costs.

## Source custody and unchanged protections

Core raw-LF SHA256,24484 bytes:
`f8ca6b5406d3c32d845239b8dadcbe14cef757bf0b0aac698b6f452e1f898846`.
Manager raw-LF SHA256,24668 bytes:
`86b80e09fbf06a720e969360438d84a4461eba311c5ce78ff7d9f23e99deb691`.
Final test SHA256:
`991b3a74a7b1ba9909c81253abdddff9e9e443f54aa7ee9ebb2cca751edff8bf`.
Baseline core:
`1f0032df723aee895b5bf1eb293fc773071bd36ec89c231366096d7d1e037bee`.

Full candidate core equals baseline plus TWO count-one byte replacements ONLY:
description and image predicate. No AST-only equivalence substitute. Manager
equals baseline bytes. Raw LF/readback/pins freeze preceded each execution.
Native32 manifests agree with producer final pins; all packaged94/mirrors
unchanged. Existing current closure need not change: core PS is not in nexus
package. Exact commit differences/source/fixture pins in `frozen-inputs.json`.
Uncommitted parent autonomy documents were neither read as candidate nor changed.

Same unchanged manager Launch and manifest reconstruction use new core plan.
HMAC/source/host/evidence/live-binding, consent, ownership and hardening code are
unchanged. The signed baseline-core fixture returns source-stale UNKNOWN before
state calls and never refreshes authority. This exercises a fresh synthetic
old-hash fixture, not any retained old real manifest. Old source authority is
intentionally stale under new core: no migration/adoption/rehash/re-signing.
Two literal-image compatibility/native authority facts remain valid despite
the distinct-string rejection defect; they are not complete eligibility proof.

## Producer fixture failure retained and assessed

Baseline old positive / EF no-consent blocked2 observations carry; not replayed
independently. Original candidate native exit1/stderr nonempty/full summary
absent remains **FAIL**, not32 passes or permission fixed. AccessDenied attribution
is carried from immutable receipt; private raw diagnostics were NOT inspected.
Public initial result itself records no detailed failed-case payload/count.

Final harness constructs separate malformed synthetic authorities BEFORE first
write, with fresh keys, leaving actual writer-issued read-only authorities and
ACLs unchanged. It compares original issued bytes afterward. This is appropriate
fixture-construction correction within approved production/native coding scope,
not a repeat of the blocked write, permission change, source-policy bypass or
weakened reader/MAC/source oracle. It does not require renewed user approval for
normal approved coding. Corrected/final32 producer runs overlap; do not sum96
unique cases or erase initial failure. Independent32 overlaps their final cohort;
the additional exactness probe is separately retained as failing evidence.

## Read-only / execution commands and scope ceilings

Owned review reconstruction and actual independent invocations:

```powershell
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/docker-image-binding-independent-v1/recover.py
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/docker-image-binding-independent-v1/run-native.py
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P G:/NexusQualification/docker-image-binding-independent-v1/run-exactness.py
```

Exact final unchanged PS command is preserved in native-plan; exact pure probe
command and hash in exactness-plan. Private authority/key/MAC/host SID/GUID,
fingerprints, native diagnostics and fixtures stay excluded from public packet.
Only fixed case labels/counters/booleans and public source/code pins are exported.

**Return to originating production predicate under already approved scope**:
address actual ordinal exactness, preserve this counterexample and freeze a new
source/test candidate for affected requalification. No repair performed here and
no extra approval request imposed by reviewer. Immutable candidate currently
HOLD, not source-approved for proceeding to the actual recipe.

Parent resource gate remains unreleased: image availability/daemon/context/
storage/ACL/port, actual EF Launch/HTTP seed/owned Stop→Start/persistence/auth/
final Stop ALL NOT_RUN. Native32 cannot establish live eligibility/readiness.
Original bcb/b004 intentional image-gate HOLD remains historical and unchanged.
DEP-B EF app93 is not newest app94; no build/pull/tag/distribution claim.
Retained original bundles and prior70/49/44 carry only exact earlier scopes,
not freshly replayed cohorts or compensating evidence for this critical failure.

Prior authority recovery/AGENTS/handoff/goal carry; no new native-method
certification. G00/latest native/G17, G12 measured cost and whole-product/ordinary
installer/first access/UI/viewer/human/live VPN/update/rollback remain held.
Actual active/wait/compute/tokens/provider cost UNKNOWN. No efficiency claim,
old-resource operation, parent/owner/index/main write, push, agents or release.
Parent owns source repair/integration and eventual coherent publication/readback.
