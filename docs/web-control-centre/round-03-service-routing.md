# Round 03 — integrated service endpoint boundaries

Receipt: NEXUS-DEV-20261202-03. Initial source: `9bd23a3b4f4193addc0e338b766bab8eac82d426`.
Reconciled parent: `92b27bd036ca0884162aaefc9658355335942209`.
Owner: Nexus, `feature/web-control-centre-v01`. No deployment, merge, live VPN,
credential mutation or operator acceptance.

## Recover, interpret and select

Recovered AGENTS, handoff, both product specifications and rounds 01–02 from the
feature branch. Preserved all intervening work. The attached v0.3 directive
matches the pinned private source byte-for-byte; see
[authority recovery](method-authority-recovery.md). Do not copy private sources
into this public repository.

New human directive: reassess the goal at each round and choose the next target
by the fastest verified route to usable software. This is now in
[the persistent goal](OPENCODE-GOAL.txt).

Before persistence, remote readback detected a concurrent deployment-requirement
commit. Recovered its AGENTS, handoff, goal and deployment specification; used a
feature-branch fast-forward, with no runtime merge into main. Preserved the
clean-host/empty-volume bootstrap requirement. It changes the ranked frontier:
protected management bootstrap and packaging must proceed early, not last.

**Previous understanding:** the resolver existed, but engine paths remained
regional. **New observation:** packaged imports can be shadowed by the root
mirror; direct constructor validation can also silently erase malformed
false-valued intent. **Interpretation delta:** membership is an engine boundary,
not a UI filter. Test the packaged source and trusted listener identity.
**Consequence:** reuse one resolver throughout the existing engine and retain a
small safe replay launcher. Do not build a second engine or polish an inert UI.

Bounded obligations, derived from endpoint specification sections 2–4:

| ID | Obligation | Owner and oracle |
| --- | --- | --- |
| S01 | Keep absent selection distinct from empty and invalid intent | Config; roundtrip and invalid-constructor cases |
| S02 | Never select a higher-scoring unselected endpoint | Controller; seed, retries, promotion, refresh, dispatch cases |
| S03 | Support disjoint same-location and mixed-location sets | Proxy/runtime; distinct controllers and warmup populations |
| S04 | Reject route metadata that widens ingress membership | Proxy; bound listener and subset redistribution cases |
| S05 | Preserve legacy region behavior and source mirrors | Existing tests and exact mirror comparison |
| S06 | Do not imply live connectivity, atomic apply or shared lifecycle qualification | Explicit assurance limits below |

Remaining requirements in the two specifications remain mandatory, not excluded
by this bounded table.

### Procedure routing and alternatives

Coordinator, architect and developer scopes ran in the parent agent. Separate
subagents handled authority recovery, baseline/replay capacity, configuration,
controller implementation, static inventory and adversarial review. Delegation
does not establish different models, methodological certification or human
acceptance.

Recovered original CALR_ROUTE and RVR_CALR procedures were read. Their current
authority is unresolved. Apply their scoped representation-selection and
counterexample/repair operations below; do not claim full native execution or
convergence. Other unavailable methods use explicitly bounded source audit,
requirement interpretation, qualitative action comparison and synthetic tests
as substitutes, not native AKSA/DoE/INCREMENTAL or certified KICE/INTERPRET.

CALR_ROUTE scope: express the membership contract (L1 decisions with L2
cross-component boundaries). PDL is normative for this bounded contract:

1. Read saved service intent from the configured listener.
2. IF membership is absent, retain the legacy regional resolver.
3. ELSE resolve only saved IDs against the current registry.
4. Remove cached candidates that are absent or have changed object identity.
5. Reject activation of an explicit empty selection.
6. Reject redistribution unless its destination set is a subset of ingress.
7. Recheck candidates before dispatch. Never fill an unavailable set regionally.
8. Treat inventory, execution, availability and acceptance as separate evidence.

Representation option register (G0 relevance, G1 sufficiency, G2 necessity,
G3 lifecycle economy, G4 compatibility, G5 verifiability):

| Option | G0–G5 | Disposition |
| --- | --- | --- |
| O0 PDL only | PASS/PASS/PASS/PASS/PASS/PASS for bounded contract | Selected; tests exercise decisions directly |
| O1 PDL + decision table | PASS/PASS/FAIL/FAIL/PASS/PASS | Deferred; add if branching outgrows the short contract |
| O2 PDL + DMN | PASS/PASS/FAIL/FAIL/PASS/UNKNOWN | Deferred; no executable DMN tooling or demonstrated need |
| O3 PDL + BPMN | FAIL/UNKNOWN/FAIL/FAIL/PASS/UNKNOWN | Not applicable to this local resolver contract |
| O4 PDL + statechart | PASS/PASS/UNKNOWN/UNKNOWN/PASS/UNKNOWN | Deferred to mutation/shared lifecycle increment |
| O5 PDL + formal model | PASS/UNKNOWN/UNKNOWN/UNKNOWN/PASS/UNKNOWN | Deferred; reconsider for concurrency invariants |
| O6 other language | UNKNOWN/UNKNOWN/UNKNOWN/UNKNOWN/UNKNOWN/UNKNOWN | No justified candidate; discovery remains bounded |

RVR_CALR scoped alternatives: A0 NO_CHANGE (regional engine with UI filtering)
cannot enforce S02 by source inspection. A1 shared resolver at existing
boundaries is selected. A2 synthetic region aliases obscure real location and
duplicate ownership. A3 independent engines increase lifecycle and regression
cost. Qualitative comparison only; no fabricated timing or cost score.
Distinct eligible convergence rounds: zero. No five/ten-round convergence
claim; the current source-authority and product gates remain open.

## Implementation and integration

- Frozen `ServiceConfig` records stable service ID, optional explicit IDs,
  desired revision and optional recorded applied revision. `services` is keyed
  by existing listener port. Empty membership can persist as a draft but cannot
  activate. Missing and malformed input never mean wildcard.
- Shared validation checks service identity, revisions, listener association and
  explicit-ingress redistribution. Direct runtime and proxy construction use it.
- Runtime passes saved service intent into the existing proxy/controller stack.
  Warmup resolves each explicit scope separately, including mixed locations, and
  rechecks membership between attempts. Legacy warmup remains region-based.
- Proxy binds runtime-created controllers to their actual listener. It overwrites
  wrapper route identity and verifies explicit redistribution at selection and
  controller dispatch. Explicit services have distinct tracer keys.
- Connection controllers use one candidate helper for seed, backfill, retry
  diagnostics, selection, promotion and refresh. Cached removed/replaced objects
  are pruned. Dispatch rechecks inventory membership. One-member pools do not
  invent independent backup/discovery members.
- Changes in packaged `src/nexus` are mirrored in `nexus`; root retirement is
  not authorized by this increment.
- Follow-up lifecycle inspection found the legacy listener's `CONNECT` path
  opens a direct socket outside the VPN executor. Explicit-selection ingress
  and ingress redistributing to an explicit service now reject that path with
  503 before opening a socket. Legacy behavior is unchanged. VPN-bound CONNECT
  remains a mandatory implementation/qualification frontier, not delivered
  functionality. A synthetic negative control asserts no socket is opened.
- `scripts/verify_github_checkpoint.py` performs authenticated exact immutable
  remote byte readback. It is read-only and checks the branch head and parent.
  This removes repeated manual custody comparisons, not product tests.

## Evidence and corrections

The first parent integration replay reported 7 failed, 89 passed: six new
fixtures omitted required `hostname`; the seventh exposed a legacy minimal
registry without `port_region_map`. Corrected fixtures and conditional registry
access; retained the legacy test. Explicit src-pinned replay then reported
96 passed in 4.43 seconds.

The reviewer supplied eight failing counterexamples: false-valued non-mapping
`services` bypassed constructor validation through `or {}`. Corrected both
constructors to default only on `None`. A ninth legacy compatibility case passed.
These are actual negative controls; their failures are not discarded as user
underspecification. Failure origin: implementation at the constructor boundary.

Final replay and dependency evidence: see the versioned evidence accompanying
this receipt. No real inventory, private logs or credentials are evidence here.
The final offline regression after runtime/CONNECT additions reported
227 passed, 1 failed, 3 skipped, 4 deselected in 7.57 seconds; zero blocked
events. The sole failure is the same Windows `SO_BINDTODEVICE` expectation
reproduced at the frozen baseline (146 passed, 1 failed, 3 skipped,
4 deselected). Do not describe either result as a wholly passing suite.

## Assurance and fastest-route reassessment

Revision fields do not implement atomic apply, verified applied state, live edits,
restart rollback or migration. Loaded immutable intent is the tested scope.
Cached controller replacement on live revision changes is not qualified.
Registry removal/replacement is tested; automatic filesystem watching and
profile-revision invalidation remain inventory work. No live endpoint is
qualified. Failure-triggered executor disconnect remains shared-resource work;
do not expose independent live service stop/reset until ownership is qualified.
Credential serialization has not been changed or qualified for management writes.

Project gates (not the original RVR gate numbering): G00 HOLD for remaining
authority. G01–G05 scoped requirements/architecture evidence only. G06/G08/G09
limited to the recorded synthetic replay population, not full-product PASS.
G07/G13/G14/G15 HOLD: no usable browser product or human UX evidence.
G10–G12 scoped evidence/learning/cost rationale, no measured lifecycle optimum.
G16 pending exact commit readback and main index. G17 scoped replay only;
whole-product native dependencies and installed/live qualification remain HOLD.

Next target ranking:
1. Close this increment's reproducible replay and exact GitHub custody.
2. Build protected management-only bootstrap and empty persistent state as the
   early clean-host/container-to-browser slice; audit release input/secret
   exclusion in parallel. Do not release or provision a user host.
3. Qualify shared endpoint ownership and VPN-bound CONNECT; complete conservative
   inventory and one canonical atomic config/credential transaction boundary.
4. Connect the smallest browser create/edit/control/status workflow to those
   shared services without implying live safety from a dry-run vertical slice.
5. Extend guided repair, diagnostics, supported installation/update/rollback and
   isolated live qualification only with separate authorization.

Reassess this order after each measured observation. Do not let documentation
or method discovery displace independent functional development.
