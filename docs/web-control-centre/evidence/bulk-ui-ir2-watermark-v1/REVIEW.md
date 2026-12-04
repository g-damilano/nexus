# v4 flow qualification PASS; lifecycle post-read-watermark oracle HOLD

**HOLD in validation-control oracle, not product FAIL. No new application run.**

## New cohorts and actual measurements

Pure flow v4 completed once: **8 true facts**, four synthetic contradictions rejected, EOF and explicit repeat-resume idempotence passed. Fresh post-drain atoms: paused=false, pause_calls=1, resume_calls=2, buffered_bytes=0, watermarks65536/131072, drained_length131073 and exact bytes=true. Fresh final atoms after EOF/explicit repeat: paused=false, resume_calls=4, EOF=true. These are **new measurements**, not recovered values for the old4true/onefalse failure, whose missing atoms remain missing.

The entire bounded observer lifecycle cohort then began once, as authorized: **8 true facts/one false compound predicate**, STOP. Seven repeated original facts are explicit overlap prerequisites, not new unique coverage. The eighth true fact is actual original-parser oversized rejection with body UNKNOWN, one parse and no additional importer invocation.

Failure gate: `oversize_actual_json_clone_413_not_flow_stub`. Its conjunction includes:

```python
req.content.get_read_buffer_limits() == (2**16, 2**17)
```

The saved current-cohort atoms BEFORE the assertion show:

| Atom | Actual |
|---|---|
| Stream watermarks after canonical read |3145728 /6291456 |
| Buffered bytes |0 |
| Paused flag |false |
| Pause/resume callback counts |1 /2 |
| Current entry parser calls |1 |
| Current parser error |HTTPRequestEntityTooLarge |
| Current handler-return status |413 |
| Current body status |NOT_OBTAINED |
| Observation-failed flag |false |
| Total parser calls / importer calls |7 /1 |

The single importer call belongs to the initial valid control; the oversized control's unchanged assertion separately verified no additional importer call. Returned statuses are socket-free fixture responses, **not browser-delivered HTTP statuses**.

The post-read-watermark equality atom is demonstrably false. Other conjunct-specific comparisons not separately persisted must not be retrospectively filled from inference. The complete conjunction remains failed; no correction/retry followed.

## Origin: extra post-read assertion conflicts with canonical aiohttp behavior

Installed aiohttp `web_request.py:747–751` calls `self._payload.set_read_chunk_size(self._client_max_size)` when reading a request. `streams.py:179–183` raises low/high watermarks to n/2n when n exceeds the current low watermark. The actual unchanged batch route clones with client_max_size3145728; its canonical read legitimately produces the observed3145728/6291456 watermarks.

The fixture still **constructs** real StreamReader with limit2**16. No reviewer code changed the StreamReader, request clone, canonical parser, strict constants, MAX+1 payload or size budget. The v3-added gate incorrectly demanded that internal watermarks remain65536/131072 **after canonical request.read**, although that library read intentionally changes them. This is a control-oracle conflict, not evidence of a product limit bypass or flow-stub fabrication.

The original `_json` error/actual handler413 and UNKNOWN body were observed and recorded. Full observer qualification is still HOLD: the additional provenance conjunction failed, and later critical controls did not execute. Do not convert that failed conjunction into PASS or bypass it by adopting its successful prefix.

## Explicit NOT_RUN suffix

Fixture early-return/no-parse, direct parser-error propagation, concurrent reverse completion, repeated request association, sink/response-record failure preservation, seven lifecycle contradictory traces and final guard gate were NOT_REACHED. No new matrix/app/browser/listener/frame/HTTP-delivery/served7 BEFORE or AFTER. Remaining family/capacity13/cross-route/fresh single tasks remain NOT_RUN.

Current failure progress now retains phase/partial facts/actual safe atoms/exception name. Full raw bodies, request-clone objects/identities and private logs are not public; no missing earlier runtime atoms are backfilled.

## Unchanged source/artifact and history

Only authorized test resume predicate/idempotence/counterexamples and validation-layer progress observability changed. FlowProtocol/StreamReader/ParserObserver v2/followup_driver_v2/evaluators/framework/application/wheel/limits/guard unchanged. Observer SHA256 `e6d58482fa4ac8c16f01c16040df1e47befc956d4e4cf1b36a33f46e216ed25d`; app adapter SHA256 `e561acb0c0934ffbf600acc0b247315794b8b0279c0ec2c0f61942c027f88185`. Frozen v4 diff SHA256 `b3873b06529cafc4779f4db743e2950d9b349d8a34e654797a688108d3a9cef5`.

Same owner22b549de69e31c870108f22c62e946a730ec4d13/product2b459af9a309fe81a3bff222778d40fcfce460c1; wheelSHA256 `3e84eae6c771e953b1a279354fec3888f9f1a272149452b6c18df09441bd8d62`. Fresh owned root/state; artifact93 source/root/wheel/install pairs/exact nexus set/actual metadata5/no bytecode passed pre/post. Raw3403 prior proof carried, not rescanned.

Prior immutable cohorts remain distinct:
- Original independent U0719true/1false, suffix NOT_RUN/servedAFTERmissing.
- biui-ir2 supplied-cache HOLD:0 app/controls NOT_RUN.
- biui-ir2b original U0721 PASS_SCOPED/strict evaluator/served7 pre/post; original12 and retained26 controls passed. Its separate followup11true/onefalse handler200/browser500/AFTERmissing remains unchanged.
- biui-ir2c7 true lifecycle facts plus oversized fixture construction AssertionError and NOT_RUN suffix.
- biui-ir2d4 true/one false exact-count conjunction; old per-atom values still NOT_RETAINED.
- Producer old capacity6true/onefalse and corrected old13 remain historical, not current runtime proof.

No original U07/original12/retained26/source/backend/full/oldcapacity cohort repeated. Seven lifecycle prerequisite facts repeated only as authorized; no unique-coverage inflation. No deps/framework/global environment/sourceworktree/branch/index/push or production repair. No viewer/session/auth/security/nativeDesktop/Docker/VPN/operator/clipboard/live/OSpicker/genuinezoom/wireloss/provision/release. No L03/full/native/G00/G17/human acceptance.

**Handoff:** parent must adjudicate the post-canonical-read watermark predicate separately. Keep construction-limit and actual parser size/error/clone/strict/body-association obligations; do not freeze a library-internal post-read watermark contrary to its implementation. No automatic correction, assertion weakening or further execution was performed. Parent owns publication/next authority.

Public packet is explicit safe facts/diffs/pins/commands/control evidence, not raw private logs/bodies/profiles/state/identities.
