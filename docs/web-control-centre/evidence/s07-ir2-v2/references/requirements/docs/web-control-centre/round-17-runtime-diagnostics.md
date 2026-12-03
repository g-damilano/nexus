# Round 17 — passive runtime request availability and incident history

Receipt NEXUS-DEV-20261203-17. Parent checkpoint:
`acff7e9bfa3549485b50de4968c8dc0898cf1bed`. Feature branch only.

## Recovery, interpretation and bounded choice

Recovered AGENTS, handoff, goal, deployment/design obligations, round 16 source
and publication receipts. Authenticated remote head matched the parent above;
the older handoff baseline is not the current implementation. Unrelated local
CI/probe/evidence/log work remains excluded.

Exact private directive v0.3 and separate native recovery index were rechecked:
SHA-256 `8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`
and `e4fc10e45a461f2a0dcc44be13087e9eb5f7d0cc9e407ceb657994dbb207cf73`.
Private copies remain private. Latest native ownership/procedures remain held
as in [method recovery](method-authority-recovery.md); this is bounded role
work, negative testing and independent review, not native certification.

The human explicitly requested runtime-backed service availability/history,
integrated diagnostic validation and exact publication without live VPN changes.
Existing status returned only unknown, no history and no incidents. NO_CHANGE
preserves honesty but cannot explain observed request failures/recovery.
An active periodic probe would need new traffic permission and external targets.
Reading raw tracer logs would mix attempts, dry-run records and unbound results,
with secret/body retention risk. Selected a narrow passive terminal-result
observer at canonical proxy dispatch, a bounded per-service journal and the
existing authenticated status projection. No new engine, database, event bus,
proof-acquisition endpoint or configurable command framework.

Fresh offline baseline: **37 passed**, zero guard events (`baseline.log`).
The parent performed coordinator/product/architecture/UX/developer roles
sequentially. An independent reviewer owned separate executable counterexamples.
No separate human, UX-agent or platform acceptance is inferred.

## Requirements and implemented contracts

R17-01: Only the trusted `RuntimeServiceAdapter` installs diagnostics on the
canonical runtime's newly constructed proxy controllers. Defaults remain
management-only, with unknown availability when no integration/observations
exist. No HTTP mutation accepts observations or caller-provided proof.

R17-02: Capture ingress and configured route before awaiting dispatch; recheck
active service admission, exact source/target configuration and membership,
proxy generation, current profile fingerprints and strict live flags afterward.
Redistribution may not widen membership. A stopped/replaced service or changed
profile/configuration cannot inherit another generation's current availability.
Snapshot additionally checks the current canonical saved intent and opaque
configuration revision; an observed invalidation cannot resurrect old samples.

R17-03: Success needs the canonical live HTTP execution result's explicit
`execution_scope=live`, a selected source/target endpoint and an integer HTTP
status. Runtime live mode alone is insufficient. Dry-run synthetic success,
missing provenance, unselected endpoint and malformed status do not become
available. Python test adapters can still assert synthetic live results: this
is an integration contract, not cryptographic proof or OS/network qualification.

R17-04: A completed request with HTTP status below 500 is an **available last
request sample**, not a continuous health check or proof of all endpoint health.
A terminal dispatch exception or 5xx is **degraded request evidence**, not a
confirmed VPN outage. User destination behavior and local dispatch/tracing
errors can cause a request incident. No uptime percentages or invented healthy
intervals are calculated. No active requests, tunnels or timers generating
network traffic were added.

R17-05: Freshness expires after 60 monotonic seconds. Nonfinite/rolled-back
wall clocks, nonfinite/negative monotonic age, long requests and stale evidence
cannot sustain a current badge. History retains discrete prior samples while
current availability becomes unknown. Incidents resolve only on a later
completed request in continuous same-generation evidence; gaps, invalidation
or restart leave recovery unknown, not automatically resolved.

R17-06: At most 128 service records, 64 samples and 32 incidents per retained
service, with truncation disclosure and defensive projection copies. Journal
custody is **process lifetime only**: restart loses it, not proof of incident-free
service. No credentials, URLs, error text, request identifiers, headers or bodies
are copied into observations. This is not a durable incident database.

R17-07: Optional observer begin/completion exceptions cannot alter the original
dispatch result or exception. Existing configuration, credentials, routing
selection, ownership, authorization and shared-tunnel teardown stay canonical.
The only executor result addition labels the genuine live HTTP response path;
it does not change how routing/execution is performed.

R17-08: Executive cards and the diagnostic view use the same freshness-aware
status projection. Diagnostic lists show actual request samples, bounded
coverage, incident/recovery labels and unknown gaps. Use existing design tokens,
state classes, icons and text-only DOM construction; no static healthy fixtures
are shipped. Browser timers expire visible health without generating traffic or
requiring Refresh. Technical lifecycle evidence remains separate from health.

## Evidence and corrective learning

Initial five-file integrated replay: **114 passed**, zero guard events.
Independent owned population then exposed a wall-clock validation mismatch:
snapshot accepted positive infinity while completion rejected it. Parent replay
retained **1 failed, 24 passed**, zero guard events (`review-before.log`).
Correction adds exact numeric type and finite wall-time validation at snapshot.
The original owned review assertions remain unchanged. Source/review identities
and a reverse patch retain the original negative candidate.

Corrected six-file integrated replay: **139 passed**, zero guard events
(`corrected-scoped.log`). It includes canonical runtime/proxy-to-authenticated
HTTP flow, two-service isolation, provenance rejection, request incidents and
recovery, profile/revision/generation/mode changes, late stop completion,
expiry, bounded retention, defensive copies and observer isolation.
Populations overlap; do not sum them or treat repetition as convergence.

Actual Chromium replay is separate from pytest. The harness uses an installed
candidate outside checkout, real runtime observer/journal/API/UI, newly allocated
synthetic state, simulated admitted lifecycle and mocked executor outcomes.
It uses existing exact-browser-process and loopback/CDP allowlists. No VPN,
external destination, privileged helper or service is run. Browser virtual time
tests installed expiry timers; this is not an actual wall-clock wait or zoom
qualification. An initial `-P -m scripts...` invocation lacked an explicit
repository import root and failed before application startup; replay supplies
that root explicitly while selecting installed Nexus first.

An exhausted CDP virtual-time budget initially paused a subsequent screenshot
evaluation. That harness attempt was not accepted as a completed replay;
timer-expiry testing now runs after viewport captures. The completed preliminary
installed replay passed eight scenarios and nine responsive captures with zero
guard events, blocked page requests or page errors (`browser-initial/report.json`).
Final browser lifetime accounting anchors freshness at **refresh request start**,
so transport/other-projection delays do not extend TTL.

Actual render inspection then found a generic old Refresh notice saying “all
connectivity remains unverified” alongside a successful passive request sample.
The notice now states that Refresh itself sends no traffic or qualification.
Prior successful source/installed results, viewport images and their exact
186-input population are retained under `pre-notice-*` and `browser-pre-notice/`;
the reverse patch reconstructs that input. This is a UX/interpretation correction,
not evidence that the prior whole interface was accepted.
The historical pre-notice package's `browser-final/report.json` locator denotes
the report now retained at `browser-pre-notice/report.json`; resolve that prior
claim there, not against the new final report.
Discrete ordered samples deliberately replace hypothetical continuous timeline
bins: unknown gaps cannot be assigned an uptime colour. Canonical palette,
components, mark, sprite, shell and technical-disclosure hierarchy are preserved.

## Reproduction and qualification ceiling

Final raw-Git frozen tree: `22f074057487d0016da8f56e4bcd4b837205e026`.
All **186 executable/deployment inputs** match frozen Git blobs and bytes;
all **88 packaged files** match wheel, isolated installation and root mirror
without newline conversion. The **7 shell/style/token/mark/sprite/bootstrap**
inputs not affected by this slice are unchanged from the parent. Actual
`app.js`, status projection, adapter and observer code are changed and replayed,
not covered by an “unchanged UI” claim.

- Full guarded regression: **1628 passed, 1 failed, 5 skipped, 4 deselected**;
  selected population **1634**, zero guard events (`final-regression.log`).
  The sole failure is retained Windows
  `test_probe_egress_identity_binds_interface`, not a new diagnostic failure.
- Explicit **30-file installed-wheel replay: 955 passed**, zero guard events,
  with observed isolated imports (`final-installed.log`). There are **45 new
  cases**, 20 parent integration cases and 25 independent counterexamples.
  Independent replay of the unchanged owned 25-case population also passed;
  its exact earlier source hash and scope remain in `independent-review.json`.
- Real final wheel validation/staging/verification/selection passed before the
  expensive regression; candidate selection still has `applied=False`.
- Final actual installed Chromium replay: **8 scenarios / 9 viewport-state
  captures / 18 PNGs**, all at 360×800, 768×1024 and 1440×900. Zero page overflow,
  unnamed controls, sub-44px interactive targets, page errors, blocked page
  requests or guard events. Asset hashes match the tested wheel; all screenshot
  hashes are retained (`browser-final/report.json`). Parent inspected actual
  mobile incident and desktop recovery renders. No human acceptance, actual
  200% zoom or comprehensive accessibility claim follows from those checks.

Repeated pre-notice and final populations are not additive or clean convergence
rounds. See `final-population.json`, `final-package.json`,
`real-wheel-validation.json` and the source/reconstruction manifests for exact
environment, file populations and evidence identity.

```text
python -P scripts/safe_pytest.py tests/test_service_diagnostics.py tests/test_service_diagnostics_review.py tests/test_managed_runtime_adapter.py tests/test_management_server.py tests/test_management_visual_contract.py tests/test_proxy_controller.py -o addopts= -q -ra --tb=short
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
python -m pip wheel --no-deps --wheel-dir <private-artifacts> <raw-Git-frozen-source>
python -m pip install --no-deps --target <isolated-install> <wheel>
python -m scripts.management_diagnostics_browser --installed <isolated-install> --browser <owned-Chromium-executable>
```

Run the module with an explicit repository import root when using Python `-P`.
Frozen guard SRC must point at the isolated install, ROOT at frozen tests;
the package evidence lists the exact installed population. Reuse actual
canonical helpers, not arbitrary HTTP-supplied observations. Guards are
defensive allowlists, not OS sandboxes. Test fixtures asserting live scope do
not establish real VPN connectivity or isolation.

G01–G05 have scoped contracts above. G06/G08/G09 rely on executable integration
and exact frozen populations; G10 retains negative input and output.
G07/G14 require actual installed renders, with actual zoom and full accessibility
held separately. G11 learns that producer provenance, observer lifetime and
coverage must remain distinct; G12 reuses dispatch, coordinator, HTTP status,
tokens and existing browser harness rather than adding a monitoring platform.
Native G00, full G17, G13 whole-product delivery and G15 sufficiency remain HOLD.
G16 requires source/index/readback and independent custody.

Future required work: durable incident custody with explicit retention/restart
semantics, separately authorized real Linux/systemd/installation qualification,
live service and route evidence, normal-user install/update/recovery and complete
accessibility/zoom. This increment does not silently enable live runtime in
normal bootstrap, certify service uptime, deploy a host or merge runtime into main.
