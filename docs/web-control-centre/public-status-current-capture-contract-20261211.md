# Current public request attribution — source-capture contract

**CONTRACT ONLY.** Pure source interfaces and a consumed negative-evidence
integration are specified below. **Positive continuity/current-binding BUILD is
not frozen:** §7 isolates one required semantic decision, not a blanket native/
private/live-authority HOLD. BUILD of any part awaits integrator agreement,
independent contract reconciliation and source ownership.

## 1. Recovered frontier and preserved evidence

Input `e255d004fbba1faee206924330772a8afd64a3cc`; initially clean.
Source/test/script diff at that pin was empty. SAR independent replay owns its
current candidate/evidence; no account/setup source or validator work is touched.

Read the goal, current UX implementation plan/invariants, current-status tail
through the saved-reuse landing, post-feature frontier rank2, original public
observation contract318–331 and independent PSO findings252–265. The older
current-status opening and historical plan pins do not supersede later receipts.
Reuse the committed PSO custody and scoped220-case result, not another audit or
replay. Existing integrated7F/4281P/H12 evidence predates saved-reuse source and
is not a current full-head green result.

Relevant immutable source blobs at this input:

| Packaged path | Git blob |
| --- | --- |
| `management/configuration.py` | `5eec75d414f9c4a7cb3901c7ca263a41f2f6e560` |
| `management/runtime_adapter.py` | `03e61f87116150016c548ca42c0406098cbdba12` |
| `management/diagnostics.py` | `6651af520316ef111c8d2175aca36c90174ac40f` |
| `management/server.py` | `5513544155f53e4a7f175b7392da9f589320303e` |
| `management/service_control.py` | `f270ffe88a9b07cacf078ab4e1bec4fec2143553` |
| `runtime.py` | `dc9af70cbae04f4dfc76bda315511b09f0a5a438` |
| `proxy/proxy_controller.py` | `7298185bf535a46194786295432d0fc8f5543a68` |
| `utilities/profile_inventory.py` | `359ee8b7a85f16aae5625ae7270853970bbe0472` |
| `utilities/vpn_registry.py` | `47f792c5726adabc155b19799327b4b15024bd8d` |
| `management/profile_library.py` | `41871dccde313523f492e65dd1c64aa2dbf0cc9b` |

Paths are under `src/nexus/`; preserve the historical root mirror. No code,
test collection/execution, clock/credential/profile operation or application
request was run for this contract.

## 2. Nearest complete outcome and alternatives

Outcome sought: a canonical **capture-to-evaluator-to-/status** path that compares
the exact saved source **and redistribution target** against the runtime and
fresh static profile/dependency evidence without mutating identity/diagnostics.
It must not turn passive success into component health or make an unconsumed
capture helper the deliverable.

| Candidate | Decision |
| --- | --- |
| NO_CHANGE | Preserves qualified historical v2 but never examines exact current sources; keeps the named frontier gap. |
| Cached revision, recent timestamp, lifecycle or controller reference | Reject: none supplies complete identity/continuity/profile/source+target authority. |
| New watcher/probe/monitor or read-time identity repair | Reject: forbidden effects/new operational behavior, not this source outcome. |
| Point-in-time detached captures consumed to reject contradicted attribution | Minimum safe complete integration: genuine source mismatch can affect the existing historical/unknown classification; no positive continuity inference. Conditional BUILD candidate in §§3–6. |
| Full positive current-binding capture | Requires explicit resolution of §7. Owner-produced mutation seals solve canonical changes, but do not alone solve a negative discovered only by a pure public read. |

No current health, DNS source, new public token/field/count/ID, service aggregation,
incident chronology or UI is proposed. Even if positive attribution later becomes
possible, overall/routing/request health stays unknown until separately frozen
attribution policy. Existing v2 fields/vocabulary and coarse actual-event minute,
retention and fixed incident metadata remain the public boundary.

## 3. Observed ownership and necessary consistency rules

### Configuration

`_lock` is a path-scoped process RLock. `_read()` invalidates `_identity_revision`
on unreadable/foreign bytes. `_record_identity()` mints/retains incarnation trust
only after commit or explicit management observation. `_transact()` updates that
trust; rollback deliberately clears it. `management_snapshot()` may mint it.
Neither public capture nor its caller may invoke those effectful paths.

New `ConfigurationStore.capture_intent()` shall use the existing RLock and a
separate non-mutating exact-byte read/parser. It shares unique-JSON decoding,
`_validate` and allowlisted service parsing, not a second configuration schema.
Do not call RuntimeConfig.load, decrypt accounts, normalize/persist defaults or
return the document. Validate exact saved services and redistribution from the
same byte acquisition. Compare recorded lineage without updating it.

Read coherence requires bounded ordinary-file/path/descriptor checks before/
after acquisition, exact same bytes/revision throughout the capture, and final
comparison at the composition boundary. A bound must be explicitly chosen from
the supported config protocol before BUILD; no arbitrary low cap/truncation that
changes existing saved-config acceptance. Read failure/unstable or unsupported
file kind returns uncertainty, never empty intent. Metadata is a race-detection
constraint, not lineage authority.

Output is a frozen value object:

```text
SavedIntentCut(
  whole_configuration_revision,
  explicit ServiceIntent values for all relevant source/target services,
  exact redistribution pairs,
  recorded_identity_revision, relevant incarnation values,
  lineage_state = recorded_matching | absent | contradicted,
  read_consistency = coherent | uncertain
)
```

No credentials/raw bytes/paths/rollback tokens/live objects escape. Incarnations
and revisions are private inputs only. `recorded_matching` means existing
canonical state agrees at this cut, **not** certification that no foreign
transition occurred. Capture cannot establish or revive lineage. Unknown service,
anonymous/legacy membership or missing target is not guessed into explicit intent.

### Runtime/source and target

The runtime lifecycle asyncio lock does not cover all relevant changes:
`stop_service` withdraws active admission and closes the proxy **before**
waiting for it. Proxy services/redistribution are copies, not automatically the
same mappings as runtime services. Registry membership and profile bytes are
separate owners. Existing management control lock alone proves none of these.

New `RuntimeServiceAdapter.capture_route(saved_cut, observation_seal)` must copy
values for both source and target, including:

- Exact `ServiceIntent` values and adapter whole-config revision; compare both
  services, desired revisions, ordered exact endpoint tuples, port/region and
  saved redistribution membership. Saved applied claims are not observations.
- Runtime services/port map/redistribution **and** the proxy's services/route
  membership, including target membership containment. Reuse a pure membership
  predicate shared with existing route validation; never invoke route/control
  actions as a read.
- Source controller ownership, target controller ownership, source ingress,
  source admission, both active-service admissions, adapter/runtime/executor/
  proxy/transaction execution modes currently required by `_binding`.
- Current registry exact membership/path mapping and both selected sets'
  fresh static fingerprints, not just the source.

Compare immutable scalar identities/lifecycle seals as well as current values.
Controller references alone are not continuity. Reject a missing target or
mode/route/intent disagreement; do not silently relax existing private checks.
Stop-request/cleanup/lifecycle-in-progress facts can deny capture conservatively;
they cannot positively prove tunnel health.

For a supported same-event-loop runtime, capture is synchronous with **no await**.
If lifecycle/control work is in progress or ownership/thread affinity is unknown,
return uncertain rather than wait for an apparently settled snapshot. The
stop-before-lock path must already withdraw admission/revoke its diagnostic
generation at that boundary. No asyncio lock is held across file inspection and
no RLock across an await. A `.locked()` observation is not itself ownership proof:
no-yield execution and supported single-loop writers are required.

### Profiles/registry

`ProfileInventory.inspect` is static prequalification, not connectivity. It
reopens bounded profiles/dependencies using existing safety/policy rules and
returns evidence over content/policy/limit/dependencies; `checked_at` is not
proof of currentness. Registry exact resolution is read-only but its index and
mutable endpoint records do not have a common profile-write transaction lock.
ProfileLibrary replacement likewise has no shared cross-object read lock.

New `capture_selected` must detach exact registry identity/path mapping, inspect
all selected source/target profiles and dependencies, and perform a closing
membership/content/ownership cut. Factor existing static classification so the
capture emits no additional checked-at/observation timestamp; preserve existing
inspect outputs. Never open credential files, execute profile hooks, refresh/
score/discover endpoints, or substitute cached evidence. Inline secrets/paths
remain local, only private fingerprints escape.

Canonical profile imports/registry replacement need a shared **root-scoped**
read/write guard and owner generation for supported consistency; a guard local
to a newly constructed ProfileInventory is ineffective. Existing write paths
acquire that guard, revoke generation before replacement and leave it revoked
on uncertainty. No new import/write is triggered by capture. External writers
do not honor it: detect unstable cuts where possible and retain explicit
external-writer/undetected-ABA limitations, never claim a general filesystem
transaction from two equal scans.

## 4. Composition, lineage seals and null fallback

`Management.capture_request_context` is the actual composition owner. At app
binding, it associates the **same canonical** store/control/adapter/diagnostics;
no HTTP provider hook or alternate state plane. It performs:

1. Detached diagnostic record/epoch/binding-evidence cut, without deepcopying
   controllers or invoking callbacks.
2. Saved-intent cut under config RLock; supported runtime cut without awaiting.
3. Fresh selected profile/dependency cut under shared canonical profile guard.
4. Closing saved/runtime/registry/profile/diagnostic cuts. Any mutation,
   missing fact, shape/bound failure, owner ambiguity or exception yields null
   positive context. Do not retry until two scans happen to agree.

A full capture is valid only within this synchronous composition; never cache it
or use its response time as a new observation. Cross-owner locks require a single
documented ordering: config guard → profile-root guard, with runtime/diagnostic
cuts on their owner loop. Existing writer lock order must be audited against
that order before integration; never wait for asyncio work beneath those guards.
On incompatibility return uncertain rather than acquire reversed locks.

New diagnostic **private** value seals would be attached only by the existing
begin/completion path after full source+target capture agrees at both boundaries.
They must include process/diagnostic epoch, canonical store identity/incarnations,
owner mutation generations, exact source/target intents, route and both profile
evidence sets. Restore has no such live seal. Do not retroactively attach a seal
to old history merely because its hashes match current files.

Canonical owner mutation generations are revocation counters, not availability.
They advance at actual config lineage reset/commit/rollback, runtime start/stop/
controller/admission changes and canonical profile/registry replacement.
Owner-side diagnostic bookkeeping may be designed without changing file schema,
credentials, runtime actions or defaults. Pure public capture cannot advance,
prime, repair or clear them. No random read-time token, cached approval or
reinstated old generation after rollback. §7 still applies to external negatives.

Shared evaluator input becomes a **value-only** context with exact saved and
runtime facts plus explicit consistency/continuity classification. The public
caller passes null whenever positive authority is unavailable; no boolean
`binding=True`, raw file digest or controller object is an acceptable context.
The pure evaluator performs all comparisons, not the HTTP formatter.

Authenticated snapshot remains the effect owner: existing retention/persist
boundaries, current checks, result schema/reasons, private malformed/negative
clock behavior, sticky invalidation and incident coverage mutations must be
preserved. It may adapt its existing fresh `_binding` result into the same value
evaluator, retaining opaque references only locally for existing identity checks.
Do not make private parity contingent on a new public lineage seal or stronger
public uncertainty policy. No private health/result redefinition by extraction.

## 5. Minimum consumed integration without a false positive

Until §7 is resolved, the safe candidate is **negative attribution integration**:

- The real session-free `/status` GET/HEAD calls the composition for already
  retained sample evidence. The source functions above actually execute where
  their ownership is supported; unsupported cuts yield uncertainty.
- A complete, coherent current cut that **contradicts** exact recorded
  source/target intent, membership, mode/admission or profile evidence makes that
  sample historical/unknown-bound in the existing memory-copy projection.
- An unavailable/incoherent source does not assert a mismatch: positive context
  is null and existing unknown/unverified fallback remains. Already historical/
  invalidated/restored evidence stays historical.
- An equal cut is still not positive continuity. The shared evaluator consumes
  the detached facts and returns “consistent at cut, continuity unknown”; it
  cannot return a public current/green binding. No original successful observation
  can be refreshed by these reads.
- Existing coarse greatest-event/tie/TTL/retention/incident/privacy rules remain.
  No component or DNS success inference, new vocabulary or telemetry fields.

This is a consumed rejection capability, not delivery of full current public
attribution. Integrator must agree that its immediate utility warrants the source
surface, rather than split off another helper-only increment. If it does not,
queue all capture implementation with the complete positive successor; do not
ship unconsumed infrastructure.

PSO source-poison rules need an explicit **versioned input-boundary delta**:
the approved new non-mutating captures may read static config/profile bytes.
Original `_read`/snapshot/management identity APIs, effectful `_binding`/adapter
calls, account decryption, session/auth lookup, history operations, probes/tasks/
timers/control/observer installation remain forbidden on public reads. Do not
delete the old poison oracle or casually allow every configuration/profile API.
Old exact literal schema and authenticated effects remain critical unchanged
oracles; new static-read admission is qualified separately, not called PSO parity.

## 6. Proposed precise future source boundary

For a consumed negative integration, after source release/agreement:

- Configuration mirrors: non-mutating read/cut sharing parser/validation;
  no changes to `_read`, `_record_identity`, transactions or rollback semantics.
- Runtime-adapter mirrors: detached supported route cut/comparison.
- Runtime and proxy-controller mirrors: minimal read cuts/shared pure route
  predicate and, if agreed together, diagnostic-only canonical lifecycle seals.
  No action ordering, listener/tunnel lifecycle or admission relaxation.
- Registry, profile-inventory and profile-library mirrors: detached exact
  membership/static-policy cuts and shared canonical root guard at existing
  writers; no import safety/default/policy change.
- Diagnostics and server mirrors: capture composition consumed by public view/
  shared evaluator, and existing-observer seal custody if positive design is
  agreed. Authenticated effects stay in their existing owner.
- NEW focused capture integration tests and a NEW BUILD receipt/evidence.

These are proposed files, not present write permission. A positive version that
uses config generation notifications additionally needs narrowly specified
config-owner bookkeeping; that source diff must be agreed before BUILD.
No service-control action refactor, accounts/provider setup, UI/static/status
projector schema, history storage, packaging/harness, existing tests, default
catalogue, register/status/index or sealed-evidence edit is authorized here.
No library/endpoint namespace, persisted schema, key/default, routing/live behavior
or worker changes. Preserve exact source mirrors and existing source custody.

## 7. Exact unresolved decision for positive continuity

This is not a request for host/network/private-source permission. It is a
read-only/stateful-contract incompatibility requiring owner interpretation:

```text
Event E was bound to saved/runtime/profile state A.
Pure public read sees B (or an unreadable required dependency) and rejects E.
State later returns to A before another canonical authenticated/control event.
No public-read mutation, watcher, task or owner notification recorded the loss.
```

At the last step the persistent and in-memory inputs may be identical to the
first step. A deterministic pure function cannot distinguish that history from
“always A”. Returning positive continuity from those inputs resurrects evidence
after a **seen** contradiction. Hash/time/reference checks do not solve it.

Existing `_read` solves its *observed* config case precisely by mutating
`_identity_revision`; public capture is expressly forbidden from doing that.
Config incarnations and owner mutation seals help canonical transitions but
cannot record a negative seen only in the pure path. Filesystem mtimes/ctime or
equal double scans are not a substitute for an observed-loss authority.
This is distinct from the already documented **unobserved** external ABA limit.

Required decision:

1. **Keep whole public path pure and strong seen-loss non-resurrection:** positive
   continuity remains unavailable for externally mutable sources unless a
   qualified owner supplies revocation independently. Implement only the honest
   negative/equal-but-unverified outcome, or batch with such an owner later.
2. **Authorize an explicit deny-only continuity revocation on public-observed
   loss:** that would require a separately versioned relaxation of whole-route
   purity and an exact private diagnostic fence (never config identity minting,
   history persistence or requalification). Not authorized or selected here.
3. **Weaken “observed loss” to canonical-owner observations only:** would allow
   positive cuts after a public-only contradiction/reversion. This is a material
   semantics change, not inferred from an external-ABA footnote or selected here.

No capture API may quietly choose2/3. Null fallback/negative capture under1 is
safe, but must not be renamed full current binding. Common writer guards and
event seals are designable source changes, not a blanket authority HOLD; they
do not erase this specific remaining question.

## 8. Frozen independent oracles for the agreed successor

All **NOT_RUN** here. Bind execution to the exact future committed composition,
with a fresh affected baseline and one coherent candidate/independent round.
Reuse canonical supported interpreter/safe harness, generated temporary files,
real owned runtime adapters and in-process HTTP. No new harness, full PSO/PAB/
acquisition/full-integration audit or live sample/probe campaign.

- **CC01 Consumed:** actual GET/HEAD invokes real coherent saved/source/target/
  selected-profile cuts and the same pure evaluator used privately. Mutating a
  required input changes the actual public historical/unknown decision. No
  helper-only or HTTP-supplied facts; positive unknown explicit under §7.
- **CC02 Purity:** poison every original identity/config/history/control/session/
  account/observer/task/probe path. Approved captures may read only their bounded
  source bytes/value fields; complete canonical identity/incarnations/rollbacks,
  diagnostic storage/records/incidents, runtime/registry/session values and file
  bytes/metadata remain unchanged. Returned cuts cannot mutate live objects.
- **CC03 Saved authority:** same original byte acquisition validates exact
  service and redistribution intent. Missing/malformed/duplicate/foreign/rollback/
  same-bytes-new-incarnation/source-unknown cases cannot mint lineage. Capture
  does not call management_snapshot or `_record_identity`. Unrelated config
  edits still invalidate whole-config equality.
- **CC04 Both route ends:** source/target changes independently in desired
  revision/members/region/port/controllers/admission/modes/proxy mappings and
  redistribution containment deny equality. No target omission, lifecycle-only
  inference, controller-reference shortcut or static-valid⇒live inference.
- **CC05 Profile consistency:** real selected profiles plus every dependency,
  policy/limit/root/registry mapping participate. Changed/missing/unsafe/linked/
  blocked/racing members give null or contradiction according to reached facts,
  never cached success. Nonselected files are not credential fallbacks.
- **CC06 Ownership/interleaving:** start awaits, stop-before-runtime-lock,
  close-admission, target restart, registry swap and profile replacement during
  cuts cannot produce a mixed positive snapshot. No awaits under RLocks,
  reversed lock order, retry-until-equal, cross-thread assumption or new tasks.
- **CC07 Continuity:** explicit A→B→A with the *pure read observing B*, canonical
  foreign read/rollback/reprojection, changed-then-restored profile/controller,
  restart and restored history. Freeze expected dispositions using §7 decision;
  old events cannot receive new seals. Do not substitute an unobserved ABA case.
- **CC08 Auth parity:** matched original private outputs/exceptions/reasons,
  current source+target checks, 60s freshness, sticky invalidation, coverage_lost,
  retention/persist counts and negative/malformed clock cases. New public source
  uncertainty cannot silently tighten or relax authenticated health semantics.
- **CC09 Public privacy/time:** literal v2 fields/types unchanged; no source ID/
  count/path/incarnation/fingerprint/controller/generation/raw DTO/exception/
  secret crosses HTTP. Actual event minute only, no capture-time refresh; seven-
  day eligibility/60s/ties and incident summary remain. Health/DNS stay unknown.
- **CC10 Access/custody:** session-free GET/HEAD and all existing shared admission,
  no-store/security headers, protected APIs/non-GET behavior; exact mirrors/
  dependencies and original sealed PSO/SAR evidence preserved. No installed/
  browser/current-health/native/all-ND08/G17 acceptance from source tests.

Method limits: pinned v0.3 applicability remains as recovered in existing
handoff/method-authority receipts; full current native procedure authority is
partial and not freshly retrieved in this no-network/no-private-source phase.
Substitute is source-grounded contract/ownership reasoning and independently
checkable counterexamples, not native method certification. This limits claims,
not the designability of the safe source interfaces.

Only this NEW contract is written. No source/tests/old receipts/status/register,
worktree/commits/push/network/private source/real credentials/live/Docker/
worker/occupancy changes. Costs/savings UNKNOWN, new acceptance0. Next action:
integrator agreement on §5's consumed negative outcome and §7's continuity
meaning, then explicit future source ownership/contract handoff—not BUILD now.
