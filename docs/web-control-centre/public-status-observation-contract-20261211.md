# Public status — consumed canonical observation contract v1

**READY FOR BOUNDED BUILD of read-only historical/coarse request evidence and the
explicit DNS-unknown correction below. NOT ready for current public routing/DNS
health, all-ND-08 acceptance or deployment.** This is product/architect design
only: no source/test changes or execution.

## 1. Authority, recovery and exact source boundary

Read-only recovery HEAD `4e0aa8cc8054cddc449eb8f0459d4d7b7344bd22`.
Integrator is landing accepted acquisition safety work; preserve its uncommitted
validator evidence and sequence any later shared-server edits after release.
Diff from frontier input `e3819d4f` is empty for the relevant status/diagnostics/
configuration/adapter/history/projection sources and route tests.

Governing requirements: DEPLOYMENT-SPECIFICATION.md81–85 and115; canonical
semantics round-17-runtime-diagnostics.md38–77 and
round-18-durable-history.md30–77. Preserve AGENTS/goal/development units/design
system and installed-admin milestone. No UI work or native-method certification.

Immutable input blobs at recovery HEAD:

| Path | Git blob |
| --- | --- |
| `src/nexus/management/diagnostics.py` | `958bc357d1899b5fe5d5f35f9e51e712b7402e21` |
| `src/nexus/management/status_projection.py` | `6f3160884d3791df05b3ce29bd2aefb53251c251` |
| `scripts/management_status_projection.py` | `6f3160884d3791df05b3ce29bd2aefb53251c251` |
| `src/nexus/management/server.py` | `024101d7c1b05f430b08a658e1869470c12f9038` |
| `src/nexus/management/configuration.py` | `5eec75d414f9c4a7cb3901c7ca263a41f2f6e560` |
| `src/nexus/management/runtime_adapter.py` | `03e61f87116150016c548ca42c0406098cbdba12` |
| `src/nexus/management/diagnostic_history.py` | `f9b0416dcb2ceda6f9efabe3a9c572dd72cec8e0` |
| `tests/test_management_status_route.py` | `014971eb097003e35be680cdf7deb0d54c9a0b92` |
| `tests/test_management_status_projection.py` | `9328f823be30f810a28ae43316071230e4232bf5` |
| `tests/test_service_diagnostics.py` | `882b611e83db58667096067af60e64414c774543` |
| `tests/test_service_diagnostics_review.py` | `5f3d1ee25f97c5372832d59fe982d54d6337ef03` |

The queued boundary report is
`evidence/terminal-reconciliation-20261211/status-source-boundary.md`.
This contract resolves its six questions for a useful **consumed** safe subset;
it does not silently promote unavailable currentness or independent probes.

## 2. Actual inputs, consumers and effects

Observed source facts:

- Diagnostics begin/completion binds a passive request to source **and route
  target**, exact intents/members/profiles, controller identities, live flags and
  epoch. A response below500 is available **last-request** evidence; exception/5xx
  is degraded request evidence, not proof the VPN or DNS is down.
- Already-retained in-memory records contain event `observed_at`, canonical
  monotonic tick, binding/invalidation/epoch and bounded incident/history data.
  Restore deliberately loses binding/tick; open incidents become coverage_lost.
- Authenticated `diagnostics.snapshot` performs retention/persistence,
  fresh saved-intent/binding/profile checks and sticky invalidation/incident
  coverage changes. `manager.service_status()` also triggers those effects.
- `ConfigurationStore._read()` itself changes `_identity_revision` on read
  failure or foreign bytes; `snapshot()` calls it. Neither is a pure public read.
  Raw file hash alone cannot replace this identity/currentness contract.
- `RuntimeServiceAdapter.validate` compares intent to runtime configuration.
  `profile_fingerprints` resolves exact members and reopens bounded static
  profile/dependency data; it is not a stored boolean or independent connectivity.
  Proxy route-membership validation and runtime admission are separate required
  dependencies. Mode/lifecycle alone is never availability.
- The current public handler calls no canonical observations: it fixes routing
  unavailable and **asserts DNS configured=False without a source**. Existing
  pure v1 projection cannot represent unknown DNS configuration.

Available safe inputs now: defensive bounded copies of existing in-memory
observations/incidents, existing epoch/invalidation/tick values and one pair of
trusted clock readings. No need for a configuration read, runtime/control
snapshot, observer, history load/save, profile inspection or probe in public GET.
History already loaded by existing startup is not reloaded by this operation.

**Full current public attribution is NOT yet an available pure input.** Exact
fresh saved intent/revision and full runtime/route/profile binding must be
qualified together without mutating identity trust. This slice supplies **null
currentness context**, not a cached approval or unchecked binding=True.

## 3. Six decisions, with conservative attribution/privacy

| Question | Frozen decision for this slice |
| --- | --- |
| Source/redistribution attribution | One `request_path` evidence object. Never split a passive source-to-target request into independently measured ingress, egress or DNS health. Existing routing component health stays unknown. |
| Multiple services | No positive/negative service-availability aggregation. Request-path state remains unknown even if every retained outcome is available, or only one/latest success exists. Last sample time is a chronological marker only, selected regardless of outcome. No per-service output/count/ID or any/latest-success green. |
| Last-request vocabulary | Do not translate available into operational or request-degraded into outage. Public metadata records the **presence/time/eligibility** of passive request evidence, not a current outcome. Private authenticated vocabulary/semantics stay unchanged. |
| DNS false versus unknown | Public default is **unknown configuration/evidence**, never false/unconfigured from absence or from a successful request. An explicitly known false remains distinct in the new projection contract; no production source for false/true is added here. |
| Incidents/privacy | At most one fixed current/previous summary. Current is unknown without current binding. Previous may say request_issue_observed if an eligible retained canonical incident exists; never expose IDs, counts, reasons/text, event series or resolution times. Absence is unknown, not incident-free or resolved. |
| Pure saved-intent/currentness | Public passes null. Shared evaluator still requires exact structured saved intent/revision and fresh full binding/profile equality to establish currentness when used by authenticated snapshot. No check is removed to make access look pure. |

No current public health producer, positive aggregation rule or independent
monitor is invented. These are deliberate safe-output decisions, not a
redefinition of passive availability or authority to hide real health faults.

## 4. Canonical non-mutating access and authenticated parity

Add a defensive `ServiceDiagnostics.observation_view` over existing memory,
consumed immediately by the public handler. Its clock inputs are explicit scalar
wall/monotonic readings. The caller may read the existing diagnostics clock
functions once; that is clock access, not a timer/observer. Clock failure yields
unknown/null metadata, never an invented observation time.

Extract **one pure currentness evaluator** from existing snapshot logic.
Inputs include the selected retained record/event, clock scalars, invalidation/
historical flags and optional structured expected-intent/current-binding facts.
Authenticated snapshot prepares those facts using **all existing checks**, then
uses the evaluator and retains all existing effects/results. Public view passes
null facts and never resolves live objects/callbacks to fabricate them.
Do not accept an HTTP currentness flag or add an unused optional public-provider
hook. The evaluator must not itself call stores/adapters/profile readers.

Authenticated parity is a critical requirement: preserve retention/persist call
boundaries, invalidated stickiness, open→coverage_lost behavior, generation/
before_restart labels, reason text, result schema and TTL predicate. This is
bounded extraction, not cleanup/refactoring of the private diagnostics design.
Do not change private negative-clock/malformed-input behavior incidentally.

The new public view:

- Reads bounded existing memory only (at most128 records,64 samples and32
  incidents each); does not serialize or return a private DTO wholesale.
  Unsupported shapes/bounds fail closed to safe unknown metadata.
- Uses the existing seven-day constant from canonical history policy as
  **public eligibility filtering on copies**, including memory-only records.
  It does not delete records, increment truncation flags, save or claim physical
  expiry of retained disk bytes. Private authenticated retention remains exactly
  as before, including its existing store/no-store distinction.
- Reuses the60s monotonic freshness boundary (`0 <= age <60`); it does not use
  response time, saved_at, file mtime, config revision or HTTP200 as event time.
- Never changes records/incidents/gaps/order, sequence/epoch/invalidation,
  storage state, config identity/incarnations/tokens, files or runtime objects.
  No `_retention`, `_persist`, `_binding`, observer/control methods, history
  load/save, configuration snapshot/read, request probe, task or scheduled timer.
- Returns only the closed safe summary in §5, defensively detached. Protected
  private history, controller references and binding material stay internal.

Public observation cannot introduce sticky invalidation because it is read-only;
existing sticky invalidation remains respected. Therefore currentness is unknown
even if a previously changed file/controller appears restored. Public reads
cannot resurrect a current/green badge; authenticated invalidation behavior must
remain unchanged and be replayed.

## 5. Explicit public v2 contract and stable time semantics

Introduce `nexus.status-projection/2` **for this consumed route**, with a pure
public projector in the existing projection module. Keep the v1 fixture API
`project_status` and its seeded-fault/design comparison results unchanged,
including its existing invalid-input behavior. Reuse canonical vocabulary/
sanitization, not a second health service. Maintain packaged/root/script mirror
parity; no runtime imports from scripts.

The v2 response exact top-level fields:

```text
contract: "nexus.status-projection/2"
overall: "unknown"
design: "same_process_status_endpoint"
answerable: true
components: [management, routing_ingress, routing_egress, dns]
observation_scope: "passive_request_history_only"
request_path: <closed object below>
flags: <existing qualification flag names, all false>
```

Components retain their existing three-field shape. Management remains
`operational/observed` **only for the serving process**; both routing components
remain `unknown/unavailable`, regardless of passive success/failure. DNS defaults
`unknown/unavailable`, not `unconfigured/unavailable`.
The v2 pure projector distinguishes `dns_configured=None` (unknown) from an
explicit known False (unconfigured); True alone still cannot establish DNS
health. Public server supplies None, without inspecting configuration or DNS
presence. Reject malformed tri-state types rather than treating falsy as False.
Overall cannot become green in this slice.

V2 replaces misleading `fixture_only` with the explicit observation_scope above;
it does not turn qualification flags on. Actual retained canonical evidence need
not be fixture data, but is not independently measured/qualified health.

`request_path` exact fields:

```text
state: "unknown"
evidence_kind: "passive_runtime_request" | "unavailable"
last_observed_minute: null | bounded integer UTC Unix-seconds minute anchor
freshness: "unavailable" | "unknown" | "unverified" | "stale" | "historical"
binding: "unknown" | "historical"
incidents: {current: "unknown", previous: "unknown" | "request_issue_observed"}
```

Only actual eligible canonical history samples can supply last_observed_minute:
take the greatest valid retained event time, **without selecting by outcome**,
and floor it to the existing60-second interval. The integer represents interval
`[anchor,anchor+60)`, not a fabricated request at the anchor. This is an explicit
privacy precision reduction, not a new freshness/monitoring threshold.
No exact age, remaining TTL, timestamp series or request rate is exposed.

Fixed rules:

1. No eligible sample: time null, evidence unavailable, freshness unavailable,
   binding unknown. No adapter/runtime/history also gives that result.
2. Wall now/event time must be finite, nonnegative and within the existing
   retained-history numeric bound; future event time/rollback or unusable wall
   clock gives unknown freshness/null time, not an older apparent current sample.
   Invalid/missing canonical evidence kind/outcome is never admitted as a sample.
3. With a valid event, restored/before-epoch/unbound or already-invalidated record
   gives historical freshness/binding, even if its wall time is recent.
4. Otherwise use its canonical monotonic age: negative/nonfinite/missing age gives
   unknown freshness; age>=60 gives stale; age<60 gives **unverified**, never fresh/
   current/operational, because exact saved-intent/current binding is unavailable.
   Its actual coarse event time may remain known when only monotonic age fails.
5. Equal latest times across records use conservative freshness precedence
   unknown > historical > stale > unverified. No service-name/sequence tie-break
   leaks identity; historical binding only when all tied samples are historical,
   otherwise unknown. This classifies last retained evidence, not service health.
6. Incident eligibility uses existing seven-day last_observed_at semantics.
   Any eligible canonical open/resolved/coverage_lost request incident may support
   previous=request_issue_observed, independent of the chosen sample. Current
   remains unknown. No claimed current outage, automatically resolved incident
   or incident-free interval. No incident timestamps or detailed chronology.
7. Repeated reads without new events do not move the observation time. Only
   age/retention classification may change as the existing clock rules require.

No service/endpoint IDs, addresses, ports, regions, filenames, profiles, user/
client identity, counts, traffic detail, event/incident IDs, sequences, raw reason
text, exceptions, revisions, generations/epochs, fingerprints/controller identity,
storage metadata, secrets, raw history or documents are returned. Construct the
safe object by allowlist; never dict-update public output with private records.

## 6. Exact DNS/route oracle delta, not weakened old tests

The old route's literal expected payload asserts v1, DNS unconfigured and no
observation fields. That reflects the old hardcoded handler, **not a verified
DNS configuration source**. Replace its route expectation only under this
versioned contract delta with a new literal v2 payload: unknown DNS, explicit
scope and the null/unknown no-sample summary. Retain exact-body/key/type/value,
canary exclusion and never-green assertions; do not delete/relax them or accept
either v1/v2 opportunistically.

V1 pure fixture projection tests retain old expectations, including rejecting
None DNS. Add explicit v2 tests: None→unknown, known False→unconfigured,
True-without-observation→unknown; bool-versus-invalid falsy values distinguished.
This does not assert actual DNS unconfiguration or independent health.
GET/HEAD/no-login/no-cookie/no-CSRF posture, no-store, Host/origin/query rules,
non-GET403/405 conventions and protected API isolation remain unchanged.
Existing /health and authenticated status/UI contracts are not changed.

## 7. Proposed exact future BUILD boundary and one validation round

Subject to integrator authorization/owner sequencing, smallest complete change:

- Paired `src/nexus/management/diagnostics.py`, `nexus/management/diagnostics.py`:
  shared evaluator and defensive non-mutating observation view.
- Paired `src/nexus/management/status_projection.py`,
  `nexus/management/status_projection.py`, plus
  `scripts/management_status_projection.py` mirrored fixture seam: explicit v2
  public projection while v1 behavior stays exact.
- Paired `src/nexus/management/server.py`, `nexus/management/server.py`:
  `/status` consumes canonical view, passing null currentness and DNS unknown;
  safe fixed fallback if diagnostics/clocks/view unavailable. No other API work.
- `tests/test_management_status_route.py`: explicit literal v2 contract delta,
  unchanged protection/privacy/oracle strictness.
- NEW `tests/test_public_status_observation.py`: canonical view/evaluator/public
  consumer side-effect/time/privacy/currentness tests using existing fixtures.
- New bounded BUILD receipt/evidence only, separately authorized then.

Everything else read-only, especially configuration/identity, runtime/adapter/
profile inventory/registry/controller, diagnostic history storage, accounts,
UI/static, probes/workers/packaging/acquisition and existing sealed evidence/
indices. No optional currentness-provider framework or blanket source refactor.

One fresh affected baseline, then one coherent candidate replay through supported
Python/canonical safe harness/plugins: existing status projection/route,
service diagnostics/review and diagnostic history/review populations plus the
new file. No full-suite, acquisition replay or unrelated installation/recovery
checks. Inspect fixture side effects first; existing simulated requests may
create evidence before the public read, never in response to it. Separate
independent exact-candidate review; no same-file writes during validation.

Critical frozen oracles (all **NOT_RUN in this design phase**):

- Actual logged-out GET/HEAD consumes retained canonical observations; default
  null summary and new DNS unknown match literal v2 exactly. V1 comparisons and
  all authenticated diagnostics outputs/effects remain unchanged.
- Source-side poison guards prove public GET never calls config `_read`/snapshot,
  adapter/binding/profile/observer/control methods, retention/persist/history
  load/save or network. No new identity tokens, files, tasks or timers.
- Compare records/incidents/gaps/invalidation/order/sequence/epoch/storage state,
  config identity/incarnations/rollbacks and state files before/after repeated
  public reads; detached response mutation cannot affect canonical memory.
- Samples are genuine canonical passive evidence from existing fixture
  begin/completion before GET. Available/degraded latest samples, mixed services,
  newest success hiding older failure and redistribution **all** leave overall/
  routing/request health unknown, with no service count/ID or false DNS outcome.
- No data, invalid data/bounds, missing adapter, restored history, prior epoch,
  foreign/change in config/member/profile/controller and effectful currentness
  dependencies cannot produce current public evidence. Assert null context was
  supplied, not merely that a cached boolean happened to be false.
- TTL at59.999 versus60, negative/nonfinite monotonic age, finite/wall rollback,
  seven-day inclusive cutoff versus expired, and no-store memory filtering:
  classification/time facts correct; no retention deletion or persisted writes.
- Repeated reads do not refresh time; saved_at/HTTP time/mtime/config revision
  cannot substitute. Coarse timestamp is derived only from a real retained sample.
- Incident open/resolved/coverage_lost/ties/expired cases give only fixed
  previous/unknown state; no fabricated resolution or raw chronology.
- Hostile canaries in every private field/error cannot enter exact public
  allowlist. No per-service arrays/counts/IDs, private timestamps/DTOs or secrets.
- Authenticated matched before/after fixtures preserve sticky invalidation,
  expiry, retention/persistence and incident mutation semantics using the same
  evaluator; pure/public path creates none of those effects.

No rendered/UI, real client scope, management-loss responder, seeded live
faults/detection lag, independent monitor, subjective usability or full product
acceptance follows from these in-process tests.

## 8. Precise deferred prerequisite, not a blanket HOLD

To upgrade beyond this public historical/unknown-bound slice, first qualify:

1. A canonical side-effect-free saved-intent capture of exact current bytes,
   validated services and revision **with explicit lineage/non-resurrection
   semantics**, without `_read` invalidating or snapshot minting identity trust.
2. A fresh side-effect-free value capture covering the same full source/target
   runtime intent, active controllers/admission/mode, redistribution membership
   and selected profile/dependency evidence as existing `_binding`.
3. A separately frozen conservative service/component attribution and independent
   DNS evidence source. Passive request success alone is still insufficient.

This contract does not authorize implementing those producers or substituting
raw file hashes/cached fingerprints. If any required effect-free input is
unavailable, pass null and report unknown. Current code access has been recovered;
the gap is the **qualified pure capture interface**, not missing credentials,
an actual-host permission HOLD or a reason to defer all implementation.

The canonical view is useful now because `/status` actually consumes real
retained request time/history without mutation or privacy leakage, and stops
falsely declaring unknown DNS unconfigured. It meets a bounded portion of the
specified public evidence requirement while explicitly not claiming current
health. No unused helper-only increment.

No source/tests, requests, probes, clocks or history operations executed in this
product/architect pass. Only this new contract file written; no network/live/
credentials/Docker/deployment/workers/occupancy/commits/push. Costs/savings
UNKNOWN; no new functional or independent acceptance. Next action: integrator
authorizes the bounded consumed BUILD and exact versioned test delta after
current shared-source validation/publication is released.
