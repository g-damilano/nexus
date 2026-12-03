# A05 — affected compatibility and final producer handoff

**LOCAL_ONLY; diagnostic-truth and named compatibility PASS_SCOPED.**
Exact application remains `ef55842c75b401aedaf327fa194ca68d44ced0ff`.
Early immutable artifact/custody was committed at
`8530bfaa8926b46d6acecc57fb8dde910ac534eb` and announced before this replay.
No production repair or new wheel/candidate was needed after that handoff.

[Core contract and retained baseline](egress-binding-truth-core-v1.md),
[canonical artifact](egress-binding-truth-artifact-v1.md),
[exact affected population](evidence/egress-binding-truth-v1/affected-validation.json).

## Actual affected legacy replay

**216 passed,3 existing deselected,5 warnings in10.73s; exit0; zero offline
guard events.** Executed against the frozen raw source, not a changed working
tree. Exact216 node IDs/outcomes, eight file hashes, command and log hash are
retained. The populations overlap core30 and must not be added as unique cases.

Files:
`test_connection_executor.py`, `test_runtime.py`, `test_service_routing.py`,
`test_service_routing_review.py`, `test_shared_controller_lifecycle.py`,
`test_managed_runtime_adapter.py`, `test_namespace_probe.py`,
`test_namespace_probe_review.py`.

These preserve legacy request/DNS/connection diagnostics, runtime warmup/fallback
selection, exact service membership, shared ownership/cleanup, managed adapter
non-diagnostic admission separation, strict namespace permit/route/socket-binding
denial and custody assertions. Kernel/socket/process/HTTP boundaries in those
tests are simulated; no actual supported namespace or host route was qualified.
The namespace fatal-binding/no-default-route-fallback counterexamples pass
unchanged; strict production worker/probe bytes remain untouched.

The original three existing network/process exclusions are exactly:

- `test_connection_executor.py::test_spawn_openvpn_filters_redirect_gateway_by_default`
- `test_connection_executor.py::test_spawn_openvpn_honours_redirect_gateway_flag`
- `test_runtime.py::test_runtime_proxies_upstream_response`

No new skip/xfail/exclusion or lowered connector assertion. Existing BasicAuth
deprecation warnings remain; unrelated modernization was not added.
The known Windows binding node's outcome is intentionally changed by explicit
supported-capability simulation plus stronger fake setsockopt evidence. Its
original body/hash and observed failing history remain, not an unchanged-outcome
claim. All other original assertions in these files are retained.

## Concrete delivered truth and compatibility

The unchanged original diagnostic log counterexample passes in source and
installed core30. A default-route matching IP can still retain legacy
`leak_detected=False`/observed IP, but **cannot** log verified tunnel egress or
produce a runtime `leak=clear` claim. This corrects interpretation, not routing.
Unknown expected identity, HTTP errors, unobserved binding/factory creation,
unsupported/denied/request-time binding failures and mixed fallback/conflicting
observations are explicitly unverified. Positive unit evidence includes an
actual fake socket-factory setsockopt, HTTP success and known identity match.
Mandatory-field, missing-probe/HTTP/count, truthy-nonbool and skipped negatives
exercise the actual runtime consumer and reject false positive summaries.

Original result fields/booleans, first-observed IP, probe entry cardinality/order,
same-URL fallback/retry, URLs/timeouts/redirect rules, warmup/routing behavior,
credentials/defaults/shared lifecycle and strict admission path are preserved.
New binding/verification fields are additive and diagnostic-only. No new
positive security/availability authority or persisted schema migration.
Detailed field meanings, fixed unverified reasons and changed log-summary
wording are documented in the core receipt.

## Final artifact and custody

Canonical source:
`G:/NexusQualification/egress-binding-truth-runtime/candidate1-source-raw`;
installed: `.../candidate1-installed`.
Wheel: `.../candidate1-artifacts/nexus_router-0.1.0-py3-none-any.whl`,
SHA256 `3ae7d561fe0415bb6f6ca6d88541e7240392d1a8ef1b2619a914e95f7d7b2ef8`.

After affected replay, **all2,602 raw committed source files, all92 source/root/
wheel/installed pairs and all5 console entries match the initial clean
preflight**. Other90 package files, strict namespace paths and canonical UI/
tokens/assets remain raw-identical. Working mirrors are binary equal.
Both archive flags remain explicit; pytest cache is outside frozen source.
Original source/cache contamination and failed postflight remain preserved,
alongside baseline, fixture/cleanup failures and the first13.17s observation.
No source/manifest was normalized or evidence erased to manufacture a pass.

## Next owner and explicit holds

Ready for parent/independent exact-candidate review. Parent owns integration
**after Stage07 qualification**, final full population and publication/index.
No owner merge/rebase/push here. Stage07 remains clean/preserved; no first-access,
creation, existing Docker labs, operator profile/credential/data, host/global
dependency/permission, live VPN, main runtime merge or release operation.

No full2499, installed1194, browser, Docker, native114 or old GUI replay.
Actual supported-host SO_BINDTODEVICE/route/HTTP evidence and operational
strict qualification remain **HOLD/NOT_RUN**; simulated capability does not turn
this Windows host into Linux or prove leak prevention. No live traffic/leak/
strict-admission failure was observed by these tests. This is single-agent
producer validation, not independent-agent acceptance or native-method
certification. Ordinary installer/live/full-product/human/native G00/G17 and
G16 remote publication remain separately held. No skip-only disposition of the
historical failure and no blanket full-suite all-green claim.
