# Contract-bound development units

ND-01 contract and pure resolver: [profile reconciliation](deployment-profiles-v1.md).
This resolves the product/architecture dependency, not installed profile support.
Next ND-02 reuses the existing preflight seam; no default authentication change
or inferred live-routing qualification.

New author-directed deployment units: [ND-01–09, outcome contract and dependency order](DEPLOYMENT-SPECIFICATION.md#08-additional-development-units-and-gates). Apply the unit contract below to the new local Docker/direct native server, interoperability, access and status work; preserve previous native direct-server evidence and current installed admin-only testing milestone. No new unit is implemented or qualified by this requirements delta.

Current bounded delivery: **DIRECT-SERVER** — one target-system install command,
existing application/systemd/state authority and protected interface handoff;
no deployment wizard, live provisioning or release publication by inference.
[Native package source, pure tests and explicit consumer HOLD](direct-server-command-v1.md).
Producer checks pass; isolated package proof stops before application startup,
further harness retry held; actual APT/systemd target qualification required.
Previous **FA-RECOVERY** source/tests/actual browser evidence published5dba81a7:
[receipt](first-access-recovery-v1.md). Do not repeat closed recovery cohorts.

## Purpose and evidence

Human directive: maximise each subunit's useful contribution while minimising
its context and breadth; deliver a complete, reusable result, then move on.
This refines execution, not the product requirements or acceptance ceiling.
It applies within the pinned orchestration, AGENTS and existing goal.
Use the concurrent [bounded throughput trial](APPROACH-VALIDATION-20261204.md)
for approach validation and its three-increment reassessment. Record its small
cost/frontier fields in the same unit receipt; do not create a second ledger,
preflight population or reporting cycle. Actual cost unavailable stays unknown.

The current work demonstrates reuse of unchanged backend/UI cohorts and narrow
affected replays. Repeated fixture corrections also show coordination/context
waste. This supports adopting the approach, **not a measured token-saving claim**.

## Unit contract — one small card, not another framework

Before execution, state:

- **Outcome:** one useful observable capability, correction or decisive qualification.
- **Boundary:** owned paths/interface or state transition; immutable input versions;
  only necessary dependency manifests and governing constraints.
- **Preserve:** relevant invariants; dependency results carried with exact versions.
- **Oracle:** observable success, counterexamples, affected commands and stop condition.
- **Authority:** permitted product/test/fixture changes, environment and reviewer role.
- **Exit:** source/tests/compact receipt, exact publication/readback, residual gates
  and the conditions that would invalidate this result.

Split a proposed unit if it needs unrelated contracts or independent acceptance
decisions. Do not split a working outcome into disconnected implementation,
testing and documentation tasks that leave an unusable half-result.
Choose by expected operator value/dependency release/uncertainty reduction against
total execution, context, integration and future maintenance cost. Avoid invented
numeric precision. Prefer the smallest sufficient high-value outcome.

## Execution and closure

**Lean means no multiplication of overhead.** Unit boundaries select applicable
canonical checks; they do not redefine acceptance. Reuse existing harnesses,
fixtures, oracles, installations and exact version-bound results where valid.
No unit-specific bypass, skip/xfail, relaxed threshold, fake success, duplicate
oracle or production-default override to make a unit pass.

Do not create a wrapper, framework, evaluator-control cohort, reviewer session,
environment rebuild, manifest copy or publication cycle merely because a unit
exists. Shared setup and combined execution are preferable where isolation and
request/result attribution remain valid. Reference existing evidence instead of
copying or rerunning it. Requalify a tool only when its relevant behavior changes.
Any additional test/run/tool must resolve a named new risk, changed dependency
or missing acceptance observation; otherwise omit it. Record reused evidence as
carried, not freshly executed. A necessary overlapping setup is not new coverage.

Fixture corrections remain versioned test maintenance, never an override of the
contract or deletion of its failure. Do not split units so finely that duplicated
setup, context, review and reporting cost exceeds the independence gained.

1. Resolve only relevant indexed immutable inputs. Do not reload all history;
   investigate additional dependencies only when a concrete seam requires them.
2. Execute one active outcome per worker. Delegate independent units only when
   their write sets and contracts permit it; avoid duplicate investigations.
3. Freeze semantic oracles before implementation/replay. The unit may explicitly
   authorise routine fixture-name, locator or observation corrections within its
   test boundary. Retain the original failure, justify/version the correction,
   then rerun only its affected checks. No parent round-trip is needed inside
   that authority. Product defects route to their owner.
4. Stop for safety/permission blocks, new authority, changed product contracts or
   unexpected scope. Do not bypass safeguards or silently relax an oracle.
5. Carry unchanged, hash-bound evidence; test changed behavior, negative controls
   and directly affected interactions. New callers or changed dependencies require
   seam checks, not automatic reruns of every dependency's internal suite.
6. Publish one coherent source/tests/receipt checkpoint for the bounded increment,
   including failed attempts. Verify exact remote content and discovery index.
   Do not create a new broad handoff/publication for every subordinate assertion.
7. Mark **CLOSED_SCOPED** only for the named verified contract. Keep it immutable.
   Reopen only on an actual defect, contract change or evidence invalidation;
   identify the affected dependency closure and reuse everything outside it.

“Closed” is not a promise that code can never change. It means no speculative
rework or repeated qualification. Unexecuted independent/human/platform gates
stay explicit. Cross-unit regression and final coherent installation/security/
accessibility/end-to-end acceptance remain required at meaningful integration
checkpoints; local passes cannot replace them.

## Current decomposition

Start from the latest [status](CURRENT-STATUS.md) and [index](INDEX.md), not old
stage tables. The rows below are work boundaries, **not acceptance claims**.

| Unit | Standalone outcome and minimal closure evidence | Dependency/state |
|---|---|---|
| UI-F | Verify actual visible focus after batch validation and results at320/1440; active-element/geometry/occlusion evidence, not title visibility. | Active reviewer; carry all completed functional cohorts. |
| UI-Q | Seal batch candidate's eight-family critical coverage, exact artifacts and residuals in one compact final review packet. | UI-F plus carried boundary/account evidence. No app replay merely to assemble a packet. |
| UI-I | Selectively compose the accepted batch presentation/lifecycle delta with A02, preserving both contracts and excluding viewer/startup changes; exact source/mirror projection plus affected tests. | UI-Q acceptance. One known HTML integration overlap; no whole-owner-app copy. |
| UI-X | Verify combined installed artifact at the actual batch↔editor/account seams: exact drafts/members, results/fences and served bytes. | UI-I. Reuse component internals; reopen only demonstrated integration defects. |
| LOG-V | Resolve permitted independent viewer qualification against its frozen contract. | Separate safety/tooling prerequisite; do not route around existing block. Does not block unrelated units. |
| LOG-R | Qualify one approved redacted runtime-log source/adapter and its secret-filtering contract, distinct from volatile management events. | PASS_SCOPED in [integration receipt](runtime-log-source-integrated-20261204.md), closure conditional on exact remote readback. Independently qualified source; producer isolated installed shipping independently evidence-reviewed. No default/API/viewer wiring or full D02 closure. |
| LOG-A | Authenticated bounded read of an explicitly supplied qualified runtime-log source, with no logging ownership or default activation. | PASS_SCOPED in [receipt](runtime-log-api-receipt-v1.md): affected38 cases, independent source6, installed producer1 independently evidence-reviewed; closure requires exact remote readback. No viewer/full D02 closure. |
| LOG-O | Explicit trusted backend opt-in owns one source from startup through control shutdown and final cleanup, leaving defaults/borrowed ownership unchanged. | PASS_SCOPED in [receipt](runtime-log-owner-receipt-v1.md): producer12 affected, independent6 selected, installed producer1 independently evidence-reviewed; closure requires exact remote readback. No CLI/default activation, viewer or handoff work. |
| LOG-H | One supported Windows/Python installed embedding journey over actual owned loopback HTTP, through login/log delivery/logout/cleanup. | PASS_SCOPED in [receipt](runtime-log-host-receipt-v1.md): producer real host journey independently driver/evidence-reviewed, not independently replayed; closure requires exact remote readback. Reuses existing artifact read-only, no production/default changes, ordinary installation/handoff, viewer or VPN claim. |
| LOG-E | Authenticated bounded JSON attachment of the same qualified fixed64 runtime snapshot, with no new source/projection/disk export or viewer. | PASS_SCOPED in [receipt](runtime-log-export-receipt-v1.md): producer11, independent6 selected, installed producer1 independently evidence-reviewed; serialized merge preserves restart work. Closure requires exact remote readback. Not client durable-save/full D02 acceptance. |
| DEP-B | Source-free current-image candidate on existing Windows Docker/Linux engine: fresh named state→protected browser, exact artifact/binding/auth evidence. | CLOSED_SCOPED in the indexed DEP-B receipt. Prerequisite/image acquisition, ordinary token handoff and other targets remain distinct work, not implied support. |
| DEP-P | Qualify state/key/config preservation across one supported restart/recreate transition. | PASS_SCOPED same-container EF restart in [integration](docker-image-binding-integrated-20261205.md): independently source/native40 accepted after retained NUL counterexample repair; one actual19-HTTP/four-private-read journey independently driver/evidence-reviewed. Two Starts/two Stops, final fresh container stopped with state/network retained. Exact remote readback passed at `93980c2e...`, README-only main index `a6ffc005...`. Original image-gate HOLD remains historical; recreation/update/rollback, ordinary handoff and newer94-member image unqualified. |
| DEP-P-W | Same-version full process restart in the already qualified Windows/Python expert management context, preserving nonempty state/key/accounts and rotating authentication. | PASS_SCOPED in [receipt](state-restart-windows-receipt-v1.md): producer19 HTTP assertions independently driver/evidence-reviewed; independent pure29 passed; closure requires exact remote readback. Does NOT close Docker DEP-P/recreate/update/rollback or ordinary installation. |
| SEC-H | One shared early rejection of ambiguous authority/security headers, preserving canonical login/session/state behavior. | Source46, installed5 and independent8 held-out cases PASS_SCOPED after preserved baseline15FAIL/8PASS. Independently source/installed-evidence accepted, exact publication passed at `b801fcfc...`, README-only main `0ffb4544...`. Reviewer fixture failure retained; separate wire unit below, no browser/full-security claim. See [contract/receipt](security-header-ambiguity-v1.md). |
| SEC-H-HTTP | One fresh actual installed Windows loopback wire journey, rejecting duplicate fields while preserving token/session and nonempty state. | Producer32 PASS_SCOPED after retained unknown2/3-request prefixes and qualifier/recipe repairs. Independently recipe/evidence accepted and published at `4941594c...`, main README-only index `c9c98dd2...`. Prior94 artifact only, no production change/rebuild/independent live replay. See [receipt](security-header-http-v1.md). |
| DEP-REC | Offline stopped canonical critical-state recreation to an absent disjoint private directory, then existing expert management startup. | Repaired source518760cb: affected37 source, independent8 observed cases and installed2 PASS_SCOPED, source/installed-evidence independently accepted. Original containment failure/unsafe artifact retained HOLD. Published14577811, main README-only05b5b944; 41 exact blobs. New95 artifact; key-path-only metadata rebinding, preserved ciphertext/key/id/profiles, fresh auth; partial copies cannot boot. Not Docker/GUI/atomic recovery/live acceptance. See [contract/receipt](state-recreation-v1.md). |
| DEP-REC-H | Real installed --recreate-from startup and loopback/auth/state/cleanup integration on fresh resources. | Producer ten HTTP assertions PASS_SCOPED, graceful child exit0, exact source bytes and reused95 artifact. Original audit-hook initialization failure retained with zero child/HTTP; evaluator-only repair actual-hook-preflighted and independently recipe accepted. Independent final driver/evidence ACCEPT_SCOPED_INSTALLED_STARTUP_EVIDENCE; published5bb18f4e, main README-only9ae9f36a, 29 exact blobs. No independent live replay, rebuild/production change, console-exe/GUI/installer, Docker recovery or VPN/service acceptance. See [receipt](recovery-cli-http-v1.md). |
| DEP-PORT | Source-free ordinary-installation port-conflict recovery through explicit fresh bundle preparation. | Initial13/native18 retained; independent native confirms space-alias empty-dir mutation, refutes dot prediction and confirms image-policy mismatch. Repaired original path3/native28/generator13 plus actual source-free CLI3 pass. Independent six native cases/final evidence accepted; published9426ad56, 60 exact blobs, main README-onlycd7cb6d8. No Docker/app/token/browser actions or complete installation/first-access claim. See [receipt](compose-port-recovery-v1.md). |
| DEP-PORT-H | Derived source-free bundle through actual alternate-port management startup/auth/persistence/cleanup on fresh Docker resources. | Historical default-pool HOLD, owned volume retained/no container/HTTP; blocked evidence independently accepted/publisheda6266a62 (29 exact blobs), README-only mainedf93203. Not retroactively PASS. User-authorized fresh DEP-NET now supplies a reviewed explicit subnet; old attempt untouched. See [receipt](compose-port-startup-v1.md). |
| DEP-NET | Explicit reviewed per-network private/28 to recover isolated Docker capacity and qualify derived alternate-port startup. | Source Python32/native35/independent32 accepted; default path/core/manager/app unchanged. Actual one fresh derived18898 journey19HTTP/four private reads, restart state/decryption/auth preservation, two Starts/two Stops/final stopped. Independent final driver/evidence accepted; published710ffc59/32 exact blobs/README-only maind3c7275c. No daemon/pool changes, deletion/adoption, build or VPN; normal install/first access/full gates open. See [receipt](compose-subnet-capacity-v1.md). |
| DEP-ART | Shared exact-artifact custody preflight before latest95 Docker integration. | Read-only API/CLI recognizes retained93/95 wheels; snapshot-binding counterexample repaired, same11 witnesses+44source pass (55), independent55 accepted. Actual CLI-main2+95/old-image refusal pass; image eligibility unchanged. Published881761c8/31 exact blobs/README-only mainf5954dce. No installed startup/protected handoff acceptance. See [receipt](compose-wheel-preflight-v1.md). |
| DEP-IMG95 | Exact retained95 wheel on existing Docker dependency base, before startup binding. | One offline derivative image9c24a361…ff5cfc14, exact95/five entries/17 distributions/wrappers/Python/image Config/base layers PASS. Two fixed network-none code readers exited0/stopped/retained, no management/HTTP/state/VPN. Independent final evidence accepted (22 public consistency checks); publishedd0273e3e/41 exact blobs/README-only main5fc80241. Subsequent binding/startup is separate DEP-START95. See [receipt](docker95-artifact-v1.md). |
| DEP-START95 | Bind current qualified95 wheel/image to canonical producer/launcher and qualify one fresh startup. | Source57/native18 and independent source/recipe accepted. Actual fresh derived18898 Compose19HTTP/four private reads, nonempty persistence/decryption/auth/mixed2of3 over restart, two Starts/two Stops/final stopped. Independent final evidence accepted; published8b8ad40c/33 exact blobs/README-only main41a1a07a. No build or VPN; ordinary protected handoff/installation/full gates remain open. See [receipt](image95-startup-v1.md). |
| DEP-CHECK | Shared canonical prerequisite diagnosis before consent, then approved-path recheck. | Source57/native22 and independent source/recipe accepted. Actual3 CLI outcomes and fresh health200/protected401/one Start/Stop/final stopped PASS; independent final evidence accepted (78 public consistency checks), published1fb379e7/44 exact blobs/README-only main6872ee17. No token/login/state read, GUI or VPN; ordinary installation/handoff remains open. See [receipt](installation-preflight-v1.md). |
| FA-IMG95 | Explicit qualified95 image choice in existing authenticated first-access creator, preserve old default. | Source25/native23/independent23 plus3 actual early-refusal entrypoints pass; published01e1e2e3/16 exact blobs/README-only mainf6d3f033. No positive creator/desktop/token IO. See [receipt](first-access95-binding-v1.md); OWN-NET95 separately qualifies management issuance, not first-access capsule/handoff. |
| OWN-NET95 | Reusable explicit subnet in canonical owned launch, actual fresh95 management ownership. | Source71+5 ownership contracts, owned41/Compose35/core70/legacy-owner44 offline PASS; independent implementation/recipe/final evidence accepted. Actual fresh95 signed ownership issuance/readback, exact IPAM, health/protected401/owned Stop/final stopped PASS; zero tokens/desktop/login, no first-access capsule/creator. Published68d9c169/26 exact blobs/README-only main851d1ac5. See [receipt](owned-subnet-v1.md). |
| FA-CHECK | Non-creating first-access bundle readiness and early incomplete-source refusal. | Source25/new-native23/legacy-native23 and six real source-free entry cases PASS; new bundle/evidence absent, source bytes exact. Published4717d563/17 exact blobs/README-only main34aff3e2. No desktop/token or positive creator at this checkpoint. See [receipt](first-access-preflight-v1.md). |
| FA-ISSUE95 | Consumer-verified fresh capsule before entry publication, actual full source-free creator. | Source25/native29 (incl23 legacy)/independent29 and one actual fresh95 full creator PASS. Fresh ownership/capsule readback, source/live network binding, private runtime ACLs, saved `.lnk` metadata, health/protected401 and authenticated Stop/final stopped. No entry launch/desktop/token/login/browser. Published6c16bd1d/19 exact blobs/README-only mainc704ff62. See [receipt](first-access95-issuance-v1.md). |
| FA-BOOT | Normalize manager/core CLI bootstrap failures before any creator action. | Source25/native23 and eight actual full-CLI refusals PASS; two baseline raw canary disclosures reproduced. Initial observer failure retained/repaired without changing candidate oracles. Published70f0fbb6/17 exact blobs/README-only mained42a933. No desktop, Docker or valid positive creation. See [receipt](first-access-bootstrap-v1.md). |
| DEP-REC-INCOMPLETE | Installed CLI-function refusal of incomplete state/start and marked-source recreation. | Exact retained95/no production change. Source2/22 guard controls/three actual installed refusals PASS; critical state/token metadata unchanged, marker retained, OS lock released. Holds retained/reassessed; publishedd08d33fe/21 exact blobs/README-only mainde9969d1. No listener/HTTP/child process/Docker/desktop/token read. Not successful restore or actual power-loss testing. See [receipt](recovery-incomplete-v1.md). |
| GUI95 | Graphical opt-in current95/subnet path through protected-access dialog, one delivery batch. | Reused baseline/candidate UI groups and8 preflight cases; actual GUI Check/Create/cold Verify/dialog-cancel/image+subnet binding/protected401/owned Stop PASS. Fixed cold worker buffer and preserved explicit NTFS gate; old failed attempt authenticated/stopped/retained. No Read/browser/login in original scope; published03b336b9/29 exact blobs/README-only mainc7bddda8. See [receipt](graphical95-integrated-v1.md). |
| DEP-U | Qualify one version-pinned update transition with preservation and failure recovery. | Exact installation/version pair; no release publication. |
| DEP-R | Qualify rollback of that same version pair and compatible state, with safe backup/readback. | DEP-U; independent rollback outcome, not implied by successful update. |
| DEP-U-W / DEP-R-W | One shared Windows expert A→B→A artifact-revision compatibility journey, protected critical backup and two separately asserted cuts. | Producer28 HTTP assertions PASS_SCOPED at `aa25d74b56037834e982964bc029425a0d58676a`; independently driver/evidence-reviewed ACCEPT_SCOPED, not host-replayed. Exact remote custody passed at `091780cc...`, main README-only index `9e3d729d...`. Both artifacts declare0.1.0; not released-semver/installer/atomic rollback or restore qualification. Original prerequisite holds retained. See [integration scope](windows-artifact-compatibility-integrated-20261205.md). |
| DEP-D | Qualify uninstall on that target without deleting operator data by default. | Exact install/state contract; isolated owned fixtures only. |
| ACC-Z | Qualify genuine200% zoom on the coherent installed UI using an actually supported mechanism. | Working zoom prerequisite; no CSS/half-width substitute or old timeout retry loop. |
| ACC-S | Execute remaining security and accessibility acceptance obligations as separately frozen risk/interaction units. | First enumerate missing original cases; split by contract, not a broad “audit everything” task. No blocked probes. |
| E2E | Verify the final coherent installation→configuration→service/recovery journey and retained regression population. | Relevant units complete. Live VPN/human/platform gates require their own evidence and authority. |

Each platform gets explicit qualified support; success on one does not certify
others. Graphical work stays held until a suitable desktop context and authority
exist. Do not expand these rows into new infrastructure before a concrete task
needs it. Future findings can refine unit boundaries without changing fixed points.

## Compact handoff and efficiency check

Return: outcome/status; changed commit/paths; exact executed tests/facts and
overlap; evidence manifest; failed attempts; residuals; next executable unit.
Use immutable links instead of copied narratives or private data.
Track only actionable waste: repeated unchanged runs, unnecessary context reads,
handoff cycles and reopened units with their causes. No token benchmark or
convergence claim without actual measurement.
