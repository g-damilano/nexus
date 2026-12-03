# Round 09 — guarded managed service-control backend

Receipt: NEXUS-DEV-20261203-09. Owner: `feature/web-control-centre-v01`.
Recovered head: `8d0d3c4961ad623ccf0603e43e5177726b21f3ec`.
Scope: backend development and fake-process/request validation, not live VPN use.

## Objective, recovery and bounded choice

Extend the verified lifecycle into one managed backend. Do not create a second
engine, turn static evidence into readiness, expose inert controls, or activate
VPNs while developing. Default management still constructs **no runtime adapter**
and cannot start a service. Browser control integration remains a later slice.

Read AGENTS, handoff, goal, deployment requirements and round 08 custody. Fetch
matched the owner head. Authenticated private blob recovery again matched the
pinned orchestration attachment and SHA-256
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
Native methodology limits remain under `method-authority-recovery.md`. Actual
substitute: bounded architecture review and synthetic counterexample testing;
no native-method certification or convergence claim.

Frozen published-source baseline: **129 passed**, zero guard events; exact
seven-file population and source checkpoint in `evidence/round09/baseline.log`.
Unrelated CI/probe work and local superseded evidence were preserved.

NO_CHANGE cannot manage a service. Exposing legacy whole-runtime start/stop
would conflate service intent with global tunnel effects. Selected a small
qualification/state coordinator over the canonical runtime, plus authenticated
HTTP plan/action boundaries. One coarse mutex serializes configuration writes
and managed commands. Responsiveness/concurrent-operation UX is not qualified.

## Authority and qualification contract

`ManagedServiceControl` defaults to no adapter/provider/context. The trusted
Python embedding hook is not a request parameter, environment permission switch
or operator-supplied proof. Normal installation does not enable it.

Start requires:

- Exact saved configuration revision, service identity, desired revision and
  explicit nonempty endpoint membership.
- Actual runtime metadata matching that intent; the adapter's configuration-file
  revision is a **trusted construction binding**, not a substitute for a future
  qualified canonical configuration/account/bootstrap factory.
- Live mode on both runtime and its canonical executor. Unknown/mixed/dry-run
  settings cannot be live-qualified.
- Every selected profile statically valid, with exact profile/dependency evidence
  matching both the approved library **and the runtime's resolved files**.
- Trusted execution context with current account/environment revisions and an
  explicit authorization decision.
- Explicit live proof for that exact service/configuration/revision/membership/
  file evidence/context, covering authentication, tunnel, DNS and traffic.
  Proof defaults to unverified. It must be finite, not future-dated or expired,
  with a maximum 300-second interval. This is a new conservative activation
  policy, not a change to legacy engine defaults.

These are activation guards, not a continuous traffic-health monitor. No real
proof issuer, account UI, credential migration or live probe is delivered here.
All positive qualification fixtures are **simulated trusted claims**, not
acquired live evidence or human authorization. Qualification is rechecked around
activation; changed inputs trigger target-only rollback, not false apply.

## Runtime and ownership integration

- `RuntimeServiceAdapter` wraps the same `NexusRuntime`, executor, listeners and
  shared controller cache from round 08. Per-service start warms selected members
  before admission, then opens only that listener. Failure rolls back only that
  service. Failed cleanup retains references and blocks a new start until retry.
- One process-lifetime private authority binds the runtime. A second binding,
  binding during a held lifecycle transition, incompatible global runtime state
  and bound global start are rejected. Service start/stop check that identity
  before mutations and under the lock. Unbound expert/legacy behavior remains
  available. Administrative global stop remains permitted, not a service action.
- Direct and redistributed ingress consult active destination admission and the
  canonical shared controller generation. A stopped destination cannot be
  recreated by traffic; restart refreshes old local cache references.
- Service stop settles only its listener, transaction work and own service owner.
  It must not shut down peer controllers merely reachable by redistribution.
- Stop plans retain adapter-reported routing dependents even outside the
  coordinator ledger, without pretending to adopt their state. Impact
  acknowledgements bind exact target/action/control revision/impact. They are
  concurrency/intent acknowledgements, not proof of human acceptance.
- Physical reconnect is blocked for overlapping managed/runtime peers, external
  owner claims/pins or legacy use. A late peer can still arrive after planning:
  actual stop must return a verified `ReleaseResult` without retained endpoints
  before restart. Retained/unobserved release never becomes a fake physical reset.
- Stop uses retained applied/cleanup intent even if desired configuration is
  invalid, edited, removed, or qualification/authorization has expired.
  Reconnect does not silently apply new desired configuration.

## State and HTTP boundaries

The coordinator exposes desired intent, process-lifetime last successful applied
intent, retained cleanup intent, pending operations and lifecycle observations.
`availability` stays **unknown**. Current runtime admission and execution scope
are reported separately; an administrative stop/mode change invalidates a stale
active projection. Adapter success without confirmed admission is not applied.
New process/ledger state is unknown, not an inferred stopped or available service.
Recorded applied revisions in saved JSON are never adopted as observations.

No control operation rewrites the saved file or credentials. The configuration
store's existing persistence-only response remains compatible; the new control
projection owns runtime lifecycle facts. Configured-runtime browser presentation,
crash recovery and durable applied-state reconciliation remain unqualified.

Authenticated endpoints:

| Method/path | Contract |
| --- | --- |
| `GET /api/service-control` | Desired/applied/retained/observed snapshot and control revision. |
| `POST /api/service-control/plan` | Preview exact target and impact; no runtime mutation. |
| `POST /api/service-control/action` | Start/stop/reconnect with expected configuration/control revisions and optional required impact token. |

POST fields are exactly `service_id`, `action`, `expected_configuration_revision`,
`expected_control_revision`; action additionally permits `impact_token`. Client
proofs, authorization, adapter and dry-run assertions are rejected. Existing
header-session, Host/Origin, CSRF, duplicate-JSON and bounded-body protections
apply before command handling. Configuration saves share the same mutex.
Cleanup awaits owned service shutdown; raw failures/paths/credentials are not
returned. Default bootstrap still prints no-VPN startup truthfully.

## Reviews, counterexamples and execution

Parent: coordinator, qualification/state module, component and HTTP-to-runtime
integration tests. Separate agents: canonical runtime adapter and HTTP wiring.
Separate reviewer: qualification/runtime/impact boundaries and counterexamples.
Do not promote parent execution to independent review.

- First combined development replay: **177 passed**, zero guard events.
- Independent review reproduced **3 failures**: a proof over one library
  authorized different execution files with identical IDs; an untracked runtime
  routing dependent disappeared from stop impact; an untracked shared runtime
  peer did not block reconnect. Corrected the actual evidence binding and
  authoritative impact checks. All three unchanged safety assertions then
  passed, zero guard events. Initial prototype source was not frozen; these
  aggregate negative findings are not a claim of complete historical replay.
- Static review then found a competing direct-start adoption race. Exclusive
  runtime authority and held-lifecycle binding fences now prevent it.
- Post-review seven-file replay: **214 passed**, zero guard events, including
  authenticated control -> real coordinator/adapter/runtime -> fake listener/
  OpenVPN-process integration. Two services shared one fake tunnel; stopping A
  preserved B, and stopping B released it. Saved configuration bytes did not
  change. No listening socket, VPN, DNS/traffic probe or provisioning was used.
- Additional checks invalidate stale admission/mode projections and prevent a
  success response without actual runtime admission. Runtime/executor mode
  mismatch now fails closed. Adapter component replay: **58 passed**, zero guard
  events; a test-only readonly-property assignment was corrected to use the
  existing `set_dry_run()` interface, not a product policy change.

Earlier `frozen-*`, `installed-control.log`, `package.json` and `publication-*`
artifacts describe their exact earlier source trees. Identical-source repeats
are not new coverage or clean convergence rounds; populations overlap and must
not be summed. Final execution-source artifacts are recorded separately below.

## Final execution evidence

`final-regression.log` / `final-population.json`: **882 passed, 1 retained
Windows interface-binding failure, 5 skipped, 4 reviewed capability deselections**,
zero guard events. Exact selected population: **888**; source tree
`40f2729f9d180225159013ff52f20d2d4d00574b`. No baseline failure was removed
or newly marked skipped.

The wheel from that same tree passed **245 installed control/lifecycle tests**,
zero guard events. Every installed package file matched the wheel and the observed
import root was `installed/nexus/__init__.py`. See `final-installed.log` and
`final-package.json`.

After that broad replay, only the authenticated integration test was expanded:
once A stops and B is exclusive, B reconnect must release the prior fake process,
warm a new generation, and then stop it. This targeted installed replay passed
**1 test**, zero guard events, exercising all three authenticated actions across
the real manager/adapter/runtime with fake process/listener boundaries.
`http-acceptance-supplement.json` records the sole test-source blob delta and
matching wheel hash; **no runtime package byte changed**. Its source tree is
`84eb872e9cd063ff4b4005664e971be3cd758905`. This is composite broad/scoped
evidence, not a claimed new whole-suite run or an extra non-overlapping test.
Pre-commit custody checks must apply that explicit delta to the broad manifest.

The final independent review replay passed the original three counterexamples
and found no further material issue in its bounded proof/impact/authority/mode
recheck. It did not execute the parent full/installed populations. No actual
qualification, live service, configured-runtime browser usability or release
acceptance follows from these results.

## Reproduction and qualification ceiling

Use the supported Python interpreter and the offline launcher:

```text
python -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short
python -m pip wheel --no-deps --wheel-dir <private-output> <frozen-source>
python -m pip install --no-deps --target <private-install> <candidate-wheel>
```

For installed replay load the unchanged launcher with `importlib.util`, keep
`ROOT` at frozen source/tests, set `SRC` to the isolated installation, set
`sys.argv` to the explicit files listed in the package manifest, invoke `main()`
and report `nexus.__file__`. Compare every installed `nexus/` file against wheel
bytes first. Manifests include exact source blobs, selected node IDs/counts,
dependency versions and artifact hashes. No bit-reproducible release or normal
clean-host installation is claimed.

G06/G08/G09 are scoped to simulated qualification and fake runtime/transport
execution. G00 native authority, complete G13/G14/G15/G17, live interface/service
qualification, account setup, supported installation/recovery/update/rollback
and actual zoom/full accessibility remain HOLD. G16 awaits commit, exact GitHub
readback and README-only main indexing. No production merge or live VPN operation.

Next: qualified account/evidence acquisition and a guided browser integration of
these exact plan/action/state contracts. Do not bypass absent evidence to make
Start appear usable. Keep deployment and recovery on this same application/state;
Docker and repository Actions holds remain unchanged.
