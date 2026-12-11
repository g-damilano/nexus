# Public current capture — frozen independent constraints

2026-12-11. **CONTRACT_ONLY / IMPLEMENTATION_DEFERRED / TESTS_NOT_RUN.**
Committed inspection baseline `e5968b85a57aef333732b972d121b5fe8ee4fb6b`;
source checkpoint `e255d004fbba1faee206924330772a8afd64a3cc`.
No moving producer contract or source counterpart was inspected.
Separate producer/reviewer roles, same reviewer agent/model; not model diversity.

## Authority and integrator decision delta

Committed `public-status-observation-contract-20261211.md:318–331` and existing
PSO-01–14 govern the residual: pure exact saved intent with lineage, full fresh
source/redistribution-target runtime/profile evidence, and separate health/DNS
authority. The last requirement is **not** supplied by passive binding.

Authoritative steering selects producer §7 option1 as described by the
integrator: **whole public path stays pure AND strong seen-loss non-resurrection
is retained**, including A→B→A where a public read observed B. No public-read
revocation and no weakening to “canonical-owner changes only.”

Positive current attribution is unavailable for externally mutable inputs until
a qualified independent owner supplies the necessary loss/revocation authority.
Keep unavailable inputs unknown/null; a later A hash cannot restore authority.
Do not claim a pure function with unchanged retained state can remember that an
earlier invocation saw B. This is a dependency/observability constraint, not
permission to mutate public state, add an observer or build speculative machinery.

The integrator also **defers broad negative-only implementation**: no BUILD,
tests, helper-only delivery or config/runtime/proxy/registry/profile-locking
expansion is released now. Queue these constraints for a meaningful integrated
successor. This is not an authority HOLD, all-blocked assessment or acceptance
of a positive-current implementation. Existing useful historical/unknown PSO
behavior and its scope remain unchanged.

## Immutable source observations

- Configuration `_read` can invalidate `_identity_revision`; management_snapshot
  can mint/replace incarnation trust. Neither is a pure public producer.
  `_snapshot` validates saved intent but does not itself establish lineage.
  Rollback clears lineage even when old bytes return. The documented unobserved
  external ABA limit cannot excuse the stronger **public-observed B** case.
- ServiceIntent contains service ID/config revision/desired revision/port/member
  tuple/region, not incarnation. Hash equality and matching intent alone cannot
  supply the missing lineage/non-resurrection fact.
- Diagnostics `_binding` captures both source and target intents/fingerprints,
  source proxy identity/admission, both active service IDs, live adapter/component
  modes, route/subset validation and target-controller reference. It invokes
  adapter/profile/route methods; do not relabel it pure without qualifying them.
- Profile fingerprints resolve exact selected membership and inspect profile plus
  external dependencies under the existing static policy/managed-auth opt-in.
  ProfileInventory avoids registry refresh and boundedly reads files; this is
  static evidence, not connectivity or coherent cross-file/runtime lineage.
- Shared evaluator serves authenticated snapshot and the public observation view.
  Public currently passes context=None. Authenticated snapshot deliberately has
  retention/persistence/invalidation and fresh `_binding` effects; malformed
  monotonic subtraction can raise before its guarded block.
- Existing public route skips session lookup for GET/HEAD and supplies DNS None.
  Existing public schema/coarse event/privacy rules are not authority for new
  currentness vocabulary or component-health claims.

## Frozen semantic constraints for the queued integrated successor

All PCC obligations below are **NOT_RUN / QUEUED**, not implementation acceptance.
They refine the applicable PSO critical obligations; they do not replace them.

| ID | Required semantic oracle |
| --- | --- |
| PCC-01 Consumed evidence | Actual public GET/HEAD must consume qualified saved-intent plus runtime/profile captures and pass their justified facts to the same canonical evaluator. An unused helper, cached approval, supplied fixture context or recent passive event cannot establish current attribution. Until complete qualified inputs exist, context remains null/unknown. |
| PCC-02 Whole-path purity | Public middleware, capture, evaluator and projection cannot mutate config identity/incarnations/rollback authority, diagnostics/history/incidents/retention/storage, runtime/controllers/registry/caches, sessions/auth, files or worker state. No config `_read`/identity-minting projection, effectful binding/refresh/control/snapshot, history load/save, private auth/credential read, probe, observer, task or timer. A qualified effect-free bounded file read is distinct from calling a side-effectful config reader. |
| PCC-03 Strong lineage/non-resurrection | Legitimately trusted A→changed B observed by public read→byte-identical A must **not** restore current attribution from old records. Public B read itself cannot revoke/mint/invalidate. Unreadable/malformed/foreign/reverted config, rollback, reconstructed owner, removed/recreated same-ID service and controller/profile/member loss cannot create trust. Positive externally mutable authority remains unavailable until the independent-owner prerequisite actually covers these observations. No hash/mtime/recent-time/incarnation-string substitute. |
| PCC-04 Exact saved intent | Capture exact current bytes/revision and canonically validated services/membership/desired revisions/regions/redistribution plus qualified original lineage. Reject conflicting/duplicate/malformed/ambiguous or unstable inputs rather than salvage a matching subset. Read-only capture must neither initialize missing configuration nor alter identity continuity. Detached typed values alone are not lineage proof. |
| PCC-05 Source AND target | Source-only success cannot bind redistributed traffic. Capture and compare both saved/runtime intents, ordered/exact selected membership as canonical semantics require, source/target lifecycle/admission/controller ownership and identities, source route map, destination membership subset and live component modes. Self-route and distinct-target cases remain distinguishable. Missing/replaced/stopped/foreign target evidence fails closed. Any stricter public requirement must not silently rewrite authenticated policy. |
| PCC-06 Full profiles/dependencies | Fresh exact selected endpoint resolution and complete profile/dependency evidence for BOTH intents, same static policy/managed-auth setting/root and bounds. Profile or CA/cert/key/CRL dependency loss/change, root/registry remap, blocked/linked/special/oversize/unstable reads or incomplete member sets cannot be replaced by old fingerprints/mtime or profile-hash-only matching. Never expose file contents/paths or read account credential files to create this evidence. |
| PCC-07 Consistency/loss window | Saved bytes, owner lineage, source/target runtime, route/controller/admission/mode and profile evidence must describe one qualified point/interval. Mixed A/B snapshots, interleaved loss/replacement/restoration and uncertainty during capture return unknown; no read-current-and-rebase/retry loop. Source/target loss after one subcapture cannot be hidden by another matching subcapture. State scope/linearization and external-writer limits must be explicit, not presumed solved by one lock or no await. |
| PCC-08 Detachment/failure | Returned/nested values are detached; consumer mutation cannot alter canonical state or future reads. Do not deepcopy/serialize live controller/binding objects or invoke arbitrary object methods to summarize them. Missing producer, exceptions, malformed shapes, invalid clocks and bounds yield fixed sanitized unknown, no reflected reason/secret or fallback positive. Preserve complete before/after value/reference/file facts. |
| PCC-09 Exact authenticated parity | Shared evaluator must actually consume the new qualified public context without changing existing AUTH outputs, exception behavior, currentness prerequisites, retention/persist counts, sticky invalidation, open→coverage_lost, restart labels or fresh binding effects. Public reads inserted before AUTH leave its later results/effects unchanged. Preserve negative/malformed-clock behavior, store/no-store retention and restored/foreign/reverted-intent cases; do not “improve” private policy during extraction. |
| PCC-10 Evidence is not health | A valid bound recent passive request is not continuous service/VPN/ingress/egress health, independent DNS evidence or incident-free proof. Overall/component/request health and DNS remain under their existing unknown ceilings unless separately authorized qualified attribution is delivered. Never promote green from passive success, saved applied revision, active controller or current profile alone. |
| PCC-11 PSO privacy/version/access | Preserve login-free/no-session GET/HEAD, security admission/no-store, exact allowlisted public schema, all false qualification flags, outcome-neutral actual coarse event minute, conservative ties/TTL/retention/fixed incident metadata and v1 behavior. No service/member/controller/config/profile IDs, hashes/incarnations, paths, arrays/counts/private chronology or capture DTO escape. Any public enum/schema delta needs an explicit versioned literal oracle; never accept old/new opportunistically. |
| PCC-12 Bounded integrated qualification | Maintain packaged import owner and source/root/script parity as applicable, no duplicate control plane, monitor or provider. Demonstrate real positive capture only when the independent-owner prerequisite is qualified; negative-only scaffolding is not the authorized next delivery. Preserve prior failures/sealed evidence and distinguish source review, synthetic replay, installed/human/live acceptance. |

In particular, A→B→A public-observed loss, source AND target, exact authenticated
parity and privacy are non-compensatory: happy-path binding cannot offset a
failure in any of them.

## Concrete unanswered questions — queued, not a new architecture round

1. **Independent owner and loss coverage:** which already qualified or explicitly
   authorized owner can supply revocation/continuity evidence covering the
   public-observed-B case without effects on that public read? What input
   guarantees justify any later positive? Until answered/qualified, externally
   mutable current attribution stays unavailable; no substitute is selected here.
2. **Coherent capture boundary:** what exact snapshot/linearization guarantee
   covers current saved bytes plus source AND target/runtime/route/profile
   dependencies, and what external-write/ABA windows remain unknown? Baseline
   object references/profile hashes alone do not answer this.
3. **Consumed public representation:** if a later qualified successor introduces
   current attribution, what exact evaluator facts and public binding/freshness
   vocabulary/versioned literal delta express it without health promotion or
   private identity leakage? The present PSO contract does not authorize that
   representation by inference.

These are prerequisites for a later positive integrated successor, not demands
to solve them now or review the moving producer document. The current decision
already settles purity/non-resurrection and defers the broad negative-only build.

## Minimal future validation boundary

After explicit committed producer-contract agreement and exact source handoff,
review actual changed seams/tests before execution. Start from the existing
affected status projection/route/new PSO/diagnostics/history review closure;
add only directly changed configuration-lineage, runtime/profile/route seam
controls and minimal held-outs for PCC-01–12. Freeze exact node population then,
based on real edits/dependency closure—not a new count/framework now.
Use the existing supported safe harness and synthetic files/controllers; no
fullsuite, PAB, acquisition or PSO replay in this contract-only turn.

Future capture tests must separate legitimate pre-read owner activity from
poisoned public reads, and compare full config identity/incarnations/rollback,
source/target/controller/member/profile evidence, diagnostic/history/session/
file state plus subsequent AUTH parity. Preserve any failed observed-B sequence;
never weaken its oracle to canonical-only changes. No new standalone test or
locking infrastructure is proposed.

## Custody and limits

Committed blobs inspected (paths under src/nexus unless stated):

| Input | Blob |
| --- | --- |
| docs/web-control-centre/public-status-observation-contract-20261211.md |b6072dd60e67863036ba24ed7f30e6babcfd46d8 |
| management/configuration.py |5eec75d414f9c4a7cb3901c7ca263a41f2f6e560 |
| management/diagnostics.py |6651af520316ef111c8d2175aca36c90174ac40f |
| management/runtime_adapter.py |03e61f87116150016c548ca42c0406098cbdba12 |
| management/server.py |5513544155f53e4a7f175b7392da9f589320303e |
| management/status_projection.py |7307f0ee3ef6a21a59f59630f051a7a84ffbbb6c |
| management/service_control.py |f270ffe88a9b07cacf078ab4e1bec4fec2143553 |
| proxy/proxy_controller.py |7298185bf535a46194786295432d0fc8f5543a68 |
| utilities/profile_inventory.py |359ee8b7a85f16aae5625ae7270853970bbe0472 |
| utilities/vpn_registry.py |47f792c5726adabc155b19799327b4b15024bd8d |

Only this NEW validation document written. No moving producer contract read,
tests/collection/requests/source changes, old-record/status/register edits,
commits/push/UI/network/live/real credentials/Docker/workers/occupancy actions.
Existing untracked producer documents left untouched. No current-positive,
component/DNS, all-ND-08/native/installed/human/live/release/Q01/G17 acceptance;
existing integration7H12 remains. Product obligations closed0; costs UNKNOWN.

**Exit: constraints frozen; negative-only build deferred; positive capture
prerequisites queued.** Await committed producer contract/source handoffs when
the integrator releases a meaningful integrated successor; do not poll or execute.
