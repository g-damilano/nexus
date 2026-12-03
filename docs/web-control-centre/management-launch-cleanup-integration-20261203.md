# Launcher cleanup liveness — bounded repair integration

Increment `NEXUS-DEPLOY-LAUNCH-IR01-INTEGRATED-20261203`.
Owner `ec75cd7cd0f1f31cf6b2a4af09049c741ebd2c4d` integrated unchanged as
`92519bae` after the independently published
[original finding](management-launch-review-hold-20261203.md).

Read the [repair receipt](management-launch-cleanup-repair-v1.md) and
[owner qualification](evidence/management-launch-cleanup-repair-v1/qualification.json).
Only the PowerShell cleanup branch and native counterexamples change.
Application/backend/auth/state/routing, all92 package/root pairs, first-access
policy and fresh-launch authority remain unchanged.

## Corrective behavior and executed scope

Cleanup now requires a strict boolean current `Running` before deciding to Stop.
Only proven true can trigger one exact-owned-ID Stop. A stopped claim then
requires the same ID and strict boolean false after inspection. Missing/null/
string/numeric/object state yields unknown/refused custody, never a stopped
claim or blind retry. Name/image/nonce/ID ownership fences and no deletion remain.

The same new missing-proof assertion fails against oldd1 and passes against
repaired source. Owner original54 native cases pass unchanged; extended70 native
cases pass, including seven malformed/missing current values, seven malformed/
missing post-Stop values and two strict-false positive controls. Guarded Python
static/canonical scope passes5, zero guard events.

These are actual native mock assertions, not real daemon fault injection.
No Docker/browser/socket/native compiler or old resource execution occurred.
Earlier fresh-Docker success is not relabelled as execution of the new script.
No unchanged full regression or Docker replay is needed for this local proof
correction. Lifecycle implementation remains paused at this repair boundary.

Coordinator exact committed-byte readback matches the frozen repaired inputs:

- Adapter SHA-256:
  `4261079dab4791bc6ff0d77828a395441196aef53df4753ab70f0fee9fbe4279`.
- Native tests SHA-256:
  `a30baee4c4b1f89d21e0a5f2fa2474c53df871fa0e0bcf078b4be405e7ffea9b`.
- Frozen directory: `G:/NexusQualification/launch-cleanup-repair-v1/after`.

Independent repaired-artifact replay was explicitly assigned against these exact
identities. It must preserve the original defect-reproduction canary and record
strict expected/observed repaired results separately; the original canary's
defect-reproduction exit expectation is not a repaired PASS oracle.
**Independent replay and LAUNCH-IR-01 closure are pending in this checkpoint.**
No duplicate native/Python runs were performed by the coordinator.

## Gates and frontier

G06/G10 pass only for the owner's named logical repair checks. G16 needs exact
owner/feature remote readback and README-only main index. LAUNCH-IR-01 assurance
remains HOLD until independent replay. Ordinary installer/token handoff, actual
browser, lifecycle/persistence, latest-stage03-image launch, real uncertain
daemon recovery, native/full-product/human/live/release gates remain held.

After independent repair qualification, resume only the separately authorized
exact-owned-ID Status/Stop/Start slice; no adoption/recreate/update/deletion or
new application policy. Stage04 endpoint work continues independently.
