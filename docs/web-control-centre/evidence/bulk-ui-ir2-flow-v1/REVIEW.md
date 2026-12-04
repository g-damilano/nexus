# Flow fixture v3 — pure control oracle HOLD; lifecycle/app NOT_RUN

**HOLD in validation tooling, not product FAIL.** The FIRST pure flow-control cohort stopped at its fifth predicate. No observer lifecycle cohort or application/browser/listener ran in this new attempt. No fix, retry, alternate route or oracle change followed.

## Exact new result and observation boundary

Four recorded facts true:
- Original real StreamReader low/high watermarks65536/131072 unchanged.
- Feeding exactly high-water bytes did not pause.
- One additional byte caused pause.
- Drain returned exactly131073 expected bytes.

Next `below_low_water_resumes_on_drain` failed:

```python
not protocol._reading_paused and protocol.resume_calls == 1
```

The conjunction was frozen before execution. **Individual `_reading_paused` and `resume_calls` values were NOT_RETAINED** at this failure. Do not infer a specific runtime atom or retrospectively claim two callbacks, lack of resume, or successful resume from this failed predicate.

The requirement is pause/resume contract correctness, not exactly one invocation of `resume_reading()`. The newly authored control imposed that additional exact-count condition. Source inspection shows aiohttp may invoke resume for each drained buffer chunk below its low watermark; the stub counts invocations rather than paused-to-resumed transitions. This is a source-grounded explanation of a likely **control-oracle defect**, not an observed runtime callback count or a qualified stub/observer result. No product/actual transport failure is established.

Actual private stderr ends with AssertionError `below_low_water_resumes_on_drain`; raw four-true/one-false progress and exact source/pins remain. EOF keyword compatibility, entire lifecycle cohort, its seven repeated prerequisite facts and all previous suffix controls are **NOT_RUN**. Matrix and later families/current-artifact capacity/fences remain NOT_RUN. No actual frame/HTTP delivery/served7 before/after exists for this attempt.

## Authorized delta and immutable custody

New owned root/state capacity. Only bare BaseProtocol in the socket-free control fixture was replaced by explicit predecoded FlowProtocol (`connected`, paused flag, pause/resume methods). Real StreamReader limit2**16 and actual cloned route3MiB/MAX+1 payload/strict-constant policy unchanged. Added pure contract checks and additional actual-parser413 provenance check; the latter was never executed.

ParserObserver v2 SHA256 `e6d58482fa4ac8c16f01c16040df1e47befc956d4e4cf1b36a33f46e216ed25d` and followup_driver_v2 SHA256 `e561acb0c0934ffbf600acc0b247315794b8b0279c0ec2c0f61942c027f88185` stayed byte-unchanged. Evaluators/framework/application/wheel unchanged; no production/guard/parser/limits repair.

Frozen tiny control diff SHA256 `cb736bb2da9b7c686c369e56299aa92e0907e4767a9a4cf3046b2a9a9d9904fd`; exact helper/control/source hashes in flow-fixture-pins.json. Source/fixture-oracle change after failure:0. No watermark/budget increase, suppressed exception, fabricated413, skipped predicate or retry.

Same candidate owner22b549de69e31c870108f22c62e946a730ec4d13/product2b459af9a309fe81a3bff222778d40fcfce460c1; wheelSHA256 `3e84eae6c771e953b1a279354fec3888f9f1a272149452b6c18df09441bd8d62`. Narrow pre/post verification passed all93 src/root/wheel/install pairs/exact nexus file set/no bytecode and actual five metadata entries. Prior raw3403 proof carried, not rescanned.

Earlier cohorts remain immutable and distinct:
- Original independent U0719true/1false, suffix NOT_RUN/served AFTER missing.
- biui-ir2 zero-app custody HOLD ZIP `f115e555a08e4b8520d8945bd89d3820b6f15019df56ccccad8da3662c5ec295`.
- biui-ir2b original U0721 facts PASS_SCOPED/strict evaluator/served7 before-after, original12/retained26 controls; separate followup11true/one false predicate, handler200/browser500/AFTER missing. ZIP `d8735f957b54695b738e51d98dcc17cfee817c51c01c03a5d848c57ef6b97841`.
- biui-ir2c seven true lifecycle facts plus uncaught oversized fixture construction AssertionError and untouched suffix; ZIP `dc42885b6c4482b20d2f220a34f46f2d1cfb2152e6ddbda443ef7015b3d0f705`.
- Old producer capacity6true/1false and corrected old13 never promoted to current-candidate runtime proof.

No U07/original12/retained26/lifecycle7 rerun occurred here; only new pure flow checks ran. No source/backend/full/old-capacity populations. No deps/global environment/framework/sourceworktree/branch/index/push changes. No viewer/session/auth/security/nativeDesktop/Docker/VPN/operator/clipboard/live/OSpicker/genuinezoom/wireloss scope. No native/full/human/G00/G17/L03 closure.

## Handoff

Validation-owner review is needed for this new exact callback-count predicate and missing per-atom failure capture. Preserve this first failed conjunction and its source; do not retrofill runtime atoms or claim observer qualification. No further execution authorized by this report. Parent owns publication and any narrowly approved next correction.

Public packet is explicit safe facts/diffs/control-source/command-hash derivatives only. No raw body/profile/state/identity/canary/private logs. Full private evidence remains in this owned root.
