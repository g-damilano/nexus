# Nexus — first deployment and installation specification

Increment: NEXUS-DEPLOY-20261202-01. Scope: product requirements and OpenCode handoff extension, not a deployable release. Parent: 9bd23a3b4f4193addc0e338b766bab8eac82d426. This addendum extends the existing web control centre and endpoint selection specifications; it does not replace either.

## 0. Local Docker and direct-server deployment, access and interoperability — author refinement (2026-12-06)

Increment NEXUS-DEPLOY-20261206-02. Requirements and staged development blueprint only; parent `d1f6719f2aa46da82ced68ea17d72c71444b1fba`. This section is the current author-directed refinement of sections 1–6. Retain their historical evidence, invariants and accepted functionality. Apply the scope-specific access and installation requirements below. The subsequent author clarification distinguishes local Docker from direct-server deployment: native server installation is the principal server route, not Docker on the server. This corrects the two-Docker interpretation published at ec8345ed3f92d8c60f13279306e9db6f87376298. The current installed single-admin native-server test milestone and explicitly accepted LAN HTTP exception remain intact; do not silently change the installed system, remove authentication, migrate it, or make later role work a prerequisite of that milestone.

### 0.1 Human objective and protected product definitions

Deliver Nexus as an installable connection-routing service, not just an accessible management interface or an inventory of VPN tunnels. Minimise installation and ongoing network-administration effort, while preserving the intended routing, existing network services, security, personal choice and recoverability.

Two primary product delivery routes are mandatory:

- **LOCAL-DOCKER:** one simple local installation script installs or reuses a supported Docker environment, installs the verified Nexus container deployment, enables automatic startup, and opens or supplies the default local web page. The selected local connection scope is routed through the container after guided configuration and verified activation. No routine application Admin/User login separation on a trusted, single-user, loopback-only installation. Provide Simple and Expert views to disclose potentially disruptive functionality progressively.
- **DIRECT-SERVER:** one simple native target-system installation script runs directly on the server or through authenticated SSH, using the same target-side transaction for those two invocation methods. Reuse the existing native Linux package/systemd work: install verified Nexus and required native dependencies, persist state and enable unattended service startup. Docker is not a Nexus prerequisite for this route. Discover the existing environment automatically where possible. Return a verified, usable management URL and safe access instructions. Provide authenticated Admin and User roles, user-specific navigation/routing preferences and a mandatory login-free operational status page.
- Reuse existing native Linux/package and Docker evidence on their respective principal routes. Preserve qualified expert/platform paths. Server Docker may remain an optional compatibility adapter where needed, but is not a primary requirement or a dependency of direct-server delivery. Do not migrate or replace the existing server without separate authority. No destructive migration.
- Use one Nexus engine, versioned configuration/state model, existing web design system and shared installation lifecycle. Do not fork the routing engine or create a second configuration authority. Keep platform-dependent host-network integration behind narrow, qualified adapters.
- Do not equate Simple/Expert (presentation and guarded interaction) with Admin/User (server authorization). Server Users cannot acquire Admin permissions by switching views. Local Expert is not an OS privilege grant. Local no-login is strictly scoped to a trusted single-owner local interface: require explicit safe reconfiguration and authenticated access before any remote/multi-user management exposure. Do not weaken request-origin/Host/CSRF protections or expose an unauthenticated proxy.

### 0.2 Common deployment journey and facilitated server installation

Use one shared idempotent installation lifecycle contract with deployment-specific adapters: local Docker and native direct-server. The direct-server adapter supports local shell and authenticated SSH transports; both run the same target-side installer. Reuse common detection, state, readiness, recovery and evidence logic without forcing identical packaging. Normal path: invoke a verified, version-pinned script → discover host and existing installation → display concise preflight and change plan → obtain explicit consent for consequential privileged/network changes → install or reuse dependencies and verified artifact (local Docker image or native server package) → provision owned network and persistent private state → start management with routing inactive until configured and authorised → check actual management readiness → provide browser entry and actionable recovery → guide profile/account/service selection and connection activation in the same interface → verify actual data path. The script is a deliverable to develop, not an available download or a reason to start live deployment.

Detect platform/architecture, privileges, current Nexus ownership/version; for local Docker detect Docker version/daemon/backend, and for direct-server detect native package compatibility and systemd. Also detect disk/mount/volume permissions, selected interfaces, DNS/resolver chain, occupied ports, Docker networks/subnet capacity, IPv4/IPv6/default and policy routes, VPN/tunnel interfaces, firewall backend, reverse proxies and existing workloads. Preserve unknowns; distinguish discovered fact from inference and permissions from capability. For unsupported or unsafe configurations stop with a small, specific repair proposal; do not disable unrelated services to get a green startup. Inspect only necessary metadata; do not capture credentials, private browsing data or raw secrets.

Reuse installed packages/images only when identity, compatibility and origin are established. On a direct server use native systemd supervision, nonroot management and narrowly scoped network privileges; do not install Docker solely for Nexus. Inspect any existing Docker workloads as protected dependencies. Check release manifest/digest, private key generation and persistence, least privilege and scope-limited capability/TUN requirements; never grant blanket privileged access or mount the Docker socket in the management UI. Pin artifacts, use explicit ownership labels/manifests and nonconflicting port/subnet allocation. Avoid daemon-wide config changes, unnecessary restarts, network pruning, silent firewall rewrites and adopting another installation's resources. Support a nonmutating preflight, a reviewable change set, idempotent retry, backup, rollback, recovery and data-preserving uninstall. Recheck environment immediately before applying. On failure undo only Nexus-owned changes, verify prior connectivity and retained workloads; provide a bounded manual recovery if automatic rollback cannot be verified. No silent direct fallback.

For SSH installation use operator-approved host identity, existing credentials and permission-scoped elevation; no credential storage in script arguments/logs, no agent forwarding by default, and no unreviewed remote command runner. Execute the same target script in direct and SSH paths; preserve SSH/local management access throughout routing changes. Distinguish command completion, container or native-service startup, management readiness, routing readiness and verified end-to-end service. Resume by exact installation identity and phase, not by blind rerun. The ordinary experience is one invocation plus required approvals; do not require manual Compose/JSON/Python editing, a separate wizard or routine SSH intervention thereafter. Learn from actual installer failures and operator effort: record preflight facts, diagnosis, supported remediation and regression fixture; promote a remediation into shared adapters only after evidence of safe applicability. Do not collect telemetry without consent.

On local machines qualify automatic startup on actual supported host environments, including whether the Docker daemon/Desktop backend can start at boot or requires user login. Do not call a container restart-policy test full host-reboot acceptance. Use a stable loopback URL or explicitly resolved collision-safe local port, and provide a launcher or clearly displayed URL. On direct server qualify unattended native systemd service startup and browser reachability after an actual reboot separately. Credentials and preferences must survive restart, recreate and supported update/rollback.

### 0.3 Network integration is a first-class delivery capability

Retain the service-specific endpoint membership, exact selected egress, desired/applied/observed state, legacy parity and shared-tunnel ownership invariants. Route only authorised traffic; protect management and local-network paths from unintended tunnel redirection. The data plane must carry actual selected traffic through Nexus, not merely show a connected profile.

Evaluate candidate ingress integrations in increasing scope: existing HTTP/SOCKS proxy for selected applications; supported host/system proxy integration where applicable; optional host routing/gateway or VPN ingress for broader traffic only after separately authorised, qualified design. A proxy cannot imply all applications/protocols or UDP/IPv6 are covered. Treat actual local managed-device connection routing as the product objective; qualify broad device routing and explicit exclusions on supported platforms rather than declaring the objective satisfied by a browser-only proxy. For the shared server bind each authorised client ingress to its own policy; do not divert the server's unrelated traffic by default. Define and show the effective traffic scope, exclusions and actual egress for each mode. No silent claim of device-wide routing. The exact host capture/gateway mechanism, supported protocols, remote client/VPN ingress and OS coverage remain open implementation decisions; choose by discriminating tests, not convenience of a particular Docker driver or native routing mechanism. Existing routing must remain functional until an explicit safe change; never redirect SSH/control/management access inadvertently.

Establish a shared network compatibility contract: observed topology (host/container namespaces, routes, interfaces, NAT, port mappings and clients), declared traffic scope and exclusions, DNS authority and upstream, selected tunnel/service and observed egress, firewall policy/exposure, protected dependencies, ownership and rollback. Store desired/applied/observed revisions separately, show last verified time and unknown/degraded conditions. For the local route qualify Linux Engine and Docker Desktop separately; Docker Desktop has a VM/backend boundary, so a Linux container route is not proof of host-wide capture. Docker publishes bridge ports through its own firewall/NAT path; UFW INPUT rules alone do not establish container exposure. For direct-server qualify native Linux routing, forwarding, resolver and firewall rules and their interactions with existing container/VPN/reverse-proxy services; no Docker namespace is required for Nexus itself. Inspect actual backend and test allowed and denied connections from relevant origins rather than trusting rule configuration. Reference: https://docs.docker.com/engine/network/packet-filtering-firewalls/ and https://docs.docker.com/desktop/features/networking/.

Required compatibility cases include:
- Pi-hole on the host or another container/device; detect DNS ownership and port 53 conflicts; preserve intended filtering, local names/split DNS and authorised VPN DNS/privacy policy. Explicitly model DNS paths for host, Nexus, selected clients and tunnel; prevent loops, unintended fallback/bypass, DNS leaks and loss of local resolution. Never replace Pi-hole, modify its upstream/blocklists or publish competing DNS services without approval. Test known allowed and blocked names, local records, Pi-hole outage/recovery and tunnel changes; define safe failure if the required resolver is unavailable. DNS integration is not a substitute for traffic routing.
- Existing VPN/WireGuard/OpenVPN, reverse proxy, firewall (including UFW/firewalld and actual Docker iptables/nftables backend), overlapping LAN/VPN/Docker subnets, host services and other containers. Detect conflicts, distinguish compatible configuration from unsupported interaction, propose isolated allocation or explicit alternative, and prove workload and management continuity before/after. Never turn off firewall or override global default route as an automatic repair.
- Verify authorised ingress to actual egress, blocked out-of-scope ingress, DNS behavior, IPv4/IPv6 and supported protocols, tunnel disconnect/reconnect, route changes, reboot, firewall reload and failure/rollback. When safe routing cannot be proved, block traffic governed by the failed routing policy (no silent direct egress); preserve unaffected services and management. Any explicit bypass must be a distinct user choice allowed by policy and visible as bypass, not successful VPN routing.

Support platform-dependent network/firewall operations through an auditable, narrowly privileged installer/adapter, not arbitrary commands from the browser. Use isolated fixtures, actual packet/connection observations and before/after owned-resource diffs; compare NO_CHANGE baseline and candidates with the same traffic tasks. Only separately authorised isolated live network experiments may establish live egress. Declare supported combinations and unknowns; do not promise universal compatibility from a single test.

### 0.4 Local experience: Simple and Expert

Provider setup clarification (author, 2026-12-06): Settings manages multiple
provider-specific accounts and libraries. Start with PIA and the existing
PIA-server profile source. Maintain curated, versioned provider connection
collections in Nexus GitHub as software data libraries, using the standard
OpenVPN format and one shared importer rather than bespoke provider engines.
Selecting a provider and entering its service login once triggers acquisition
of the minimal sample profile, a real login test on one sample connection, and
only after success the full provider setup/library acquisition. Keep credentials
encrypted/private to the installation, never in the repository or release.
Track and keep configured provider libraries current; provider changes may
require a new independent data-library version. Preserve the last good version,
other providers, existing credentials and exact service endpoint selections on
failed updates; no silent widening, deletion or disruptive reconnect. Distinguish
credential rejection from network, tunnel, unsupported-profile and uncertain
outcomes. The sample test does not qualify all endpoints. Preserve explicit
operational permission, isolation and protected live-routing boundaries.
See [implementation and remaining gates](provider-libraries-v1.md); these
requirements do not imply completed setup/update behavior or a published release.

After local installation open the default web interface without routine Nexus account selection, password entry or bootstrap-token retrieval in the qualified single-owner loopback mode. Preserve protected first access for all other scopes and legacy deployments. Use host ownership and loopback/origin/CSRF protection as the access boundary; test unauthorized LAN/remote and cross-origin requests, including malicious websites accessing localhost. No login-free remote admin. If host sharing or remote access is needed, enter an explicitly secured server/access mode rather than simply publishing the local port.

Simple: connection/service status, select permitted routing preferences and endpoint/location, connect/disconnect where safe, clear active/bypass/blocked state, basic recovery and diagnostic guidance. Expert: reveal topology, DNS integration, firewall/routing policy, detailed health/logs, profile/endpoint configuration and lifecycle controls. Avoid duplicate applications or divergent state. For disruptive changes show affected services, expected impact, required OS privileges, validation and recovery plan; require explicit approval and preserve a safe control path. An Expert toggle alone grants neither system privileges nor permission for destructive operations. The boundary between non-disruptive simple actions and expert actions must be derived from actual effects, not arbitrary hiding of useful information. Reuse existing UX specification, design tokens and guided flows; actual renders and user tasks required.

### 0.5 Server experience: Admin, User and individual preferences

After the initial current single-admin functional-interface milestone, qualify the multi-user target. Admin owns shared configuration, service availability, allowed egress policies, permitted access, user management, network integrations, updates and system-level diagnostics. User can select and save their own permitted navigation/routing preferences, including default service/location/endpoint subset and preferences within Admin policy, see their own current route and service status, and use allowed connection services. Exact per-user routing identity must be bound at the data-plane ingress (not inferred from browser UI state or a client-supplied user ID). Determine supported client transport and authenticated session/device binding by experiment; fail closed on missing/ambiguous identity; avoid an open proxy. Distinguish user preferences, administrator policy, applied per-connection decision and observed path; do not imply personalization from saved settings alone.

Enforce authorization server-side at all relevant API/control/data boundaries. Verify A/B accounts with different preferences, concurrent traffic, policy override/revocation, restart, denied cross-user reads/writes, denied global actions, expired sessions, authorized elevation/return and shared-tunnel lifecycle preservation. Use least privileges and scoped audit events; do not expose other users' traffic or preferences. Support in-interface authorized elevation as already specified; no self-promotion. Simple/Expert disclosure is orthogonal and constrained by effective authorization. Preserve the earlier preferred Google/Apple direction, optional later 2FA, local fallback and optional LAN HTTPS scope; do not advance their implementation ahead of the current admin-only milestone. Secure transport for remote access; retain the existing explicitly authorized trusted-LAN HTTP exception as a narrow historical deployment decision, not a general default.

### 0.6 Mandatory server status page — login-free, read-only

Provide a stable, directly reachable status URL, e.g. /status (path candidate), available without login, cookie, account or administrative permission. Like a service-status site, it must answer whether Nexus is operating and which broad functional layer needs attention before the user enters detailed diagnostics. Availability without login does not imply public internet exposure: serve to the intended configured audience; no unapproved port forwarding or external publication. It must never make the admin UI, sensitive telemetry, user settings or routing control public.

Show a concise overall state (operational / degraded / outage / maintenance / unknown), relevant coarse components (management, routing ingress, routing/egress service, DNS dependency where configured), last observation/freshness, and brief sanitized current/previous incident state. Distinguish intentionally disabled/unconfigured service, dry-run, not measured, stale and actual failures; do not report healthy from a running container or a management HTTP200 alone. Use observed component evidence, deterministic aggregation, freshness and a safe bounded read-only projection. An unavailable or stale probe cannot become green. Avoid endpoint IPs, hostnames of internal services, VPN profile names, user identifiers, client IPs, credentials, traffic details, raw logs, stack traces or sensitive configuration. No state-changing endpoints or authentication bypass. Details remain in protected Admin/User scopes as appropriate.

A status surface served only by a failed management process cannot explain its total failure. Evaluate an isolated lightweight health responder and/or an externally located independent monitor capable of detecting host, process or route unreachability, with no privileged control access. A same-host responder may survive a management failure but cannot guarantee access during host/network outage; an independently hosted monitor is a candidate only with separate deployment authority. Display unknown/outage explicitly; no promise of status availability on every failure without qualification. Reuse existing service observations and incident/history model rather than creating divergent diagnostics. Test logged-out fresh browser access, healthy and each seeded fault, partial failure, stale/missing probe, management shutdown, data plane failure, DNS failure, auth isolation, sensitive-field absence, recovery and reachability from the intended client scope. Measure actual detection and recovery time; no invented SLO.

### 0.7 HORE: outcome-first development and measurement contract

Use the recovered Human-Outcome Reverse Engineering candidate R08 (documentation branch checkpoint b104f28ed28eb650b0d585c07ff7576655db3101, methodology index `methodologies/human-outcome-reverse-engineering/README.md`; retain private authority at its owner). R08 core admits context-specific objective → mechanism links with scoped evidence, separates direct outcomes from artifact-test proxies, and does not invent binding numerical thresholds or transfer numbers from unmatched contexts. Apply those operations here as an explicit source-informed design contract; no native HORE runtime execution, independent semantic validation or HORE production adoption is claimed. Preserve direct author requirements versus proposed mechanisms and open design choices. For each context collect matched actual workflow evidence before calibrating performance targets. Use the [structured candidate inputs](deployment-outcome-contracts-v2.json) with the pinned HORE R08 compiler; compilation and intended-environment replay are NOT_RUN here (direct Git access failed DNS; exact source text was recovered through the connector).

| Actor / workflow / environment | Human outcome (author directive or grounded inference) | Candidate direct measurement / required oracle |
|---|---|---|
| Single owner, local Docker installation and reboot | Install once, reach page without routine login, route intended connections, recover easily | Complete install-to-first-verified-route fraction; human minutes/commands and interventions; actual reboot to usable service; observed traffic path; no login in approved loopback mode |
| Server operator, native direct and SSH install | Minimal manual effort and automatic discovery/remediation, no harm to existing workloads | Both transport journeys reach same verified instance/configuration; human interventions and time to usable outcome; workload/DNS/SSH continuity; safe rollback |
| Local operator, Simple/Expert | Find and use required actions without needless complexity or accidental network disruption | Task completion/time/errors and recovery, required choice coverage, explicit consequential confirmation; actual rendered tasks; no inference of satisfaction from test counts |
| Server Admin and two Users, concurrent routing | Admin controls shared system; each User controls only own permitted preferences and gets intended path | Distinct authenticated A/B preferences and actual routes; policy and isolation negative cases; successful self-service and revocation; no cross-user disclosure |
| Unauthenticated status visitor, normal and faulted server | Rapid broad understanding of whether it works and where issue lies | Correct recognition of actual seeded failure, time to diagnosis, status freshness/detection lag, login-free access, no disclosure or protected-control access |
| Operator, Pi-hole/VPN/firewall coexistence and recovery | Preserve intended DNS, routing/security and other services while gaining Nexus | Matched supported workflow fraction, observed DNS/egress and denial paths, before/after service continuity, recovery time; separate no-change comparator |

Direct workflow success and protected invariant checks are required. Test counts, builds, container uptime, mock HTTP and clicks are proxy evidence, not human outcome proof. Freeze actor/workflow/environment, assistance, traffic scope, platform/artifact, comparison endpoints and observation window for each experiment. Record failures and human effort including unsuccessful attempts; separate successful-time distribution. Binding constraints come only from explicit directives and applicable validated standards; no fabricated target minutes, universal success-rate threshold or imported availability percentages. Establish empirical baselines and user-evaluated sufficiency before numerical target promotion. No inferred acceptance from silence.

### 0.8 Additional development units and gates

Use the existing role-gated orchestration and contract-bound unit procedure, not another framework. Recover exact current checkout and affected receipts; preserve the installed native-server milestone and historical holds. Sequence by dependency and value, parallelise independent read-only/design/test units, and re-rank from measured results. IDs below are local blueprint work units, not completed implementation or TM IDs.

| Unit / dependency | Smallest complete result | Gate / release-blocking oracle |
|---|---|---|
| ND-01 profile and authority contract (first; product/architect) | Local versus server deployment profile, ownership/trust and routing-scope matrix; reconcile existing image/state/auth paths | G00–G05; explicit author distinctions, legacy/native milestone preserved; no unintended login removal |
| ND-02 topology and interoperability preflight (after ND-01; researcher/developer) | Reusable read-only host/network/DNS/firewall inventory and conflict/unknown output; compare existing preflight | G06/G08/G09; fixtures plus actual authorised host inspection; no mutation, false readiness or secrets |
| ND-03 shared lifecycle and local Docker installer (after ND-01/02; developer) | Common versioned lifecycle contract, local Docker adapter, reusable preflight/access/recovery, and compatible native target-side transaction interface | G06/G08/G09/G14; fresh and existing/conflict/failed install, idempotent retry, restart and reboot; prior workloads unchanged |
| ND-04 local vertical journey (after ND-03; UX/developer) | Actual loopback page with no routine account gate in trusted profile, Simple/Expert guarded interactions, stable local launch/startup | G06/G07/G09/G13/G14; actual browser and host reboot, negative remote/origin tests, unchanged protected server path |
| ND-05 routing and DNS/firewall integration (after ND-02/03; architect/researcher/developer) | Selected traffic scope and policy, safe ingress/egress, Pi-hole and existing VPN/firewall coexistence, actionable diagnostics/rollback | G06/G08/G09/G10/G13; authorised real traffic/DNS/negative exposure and fault matrix, no silent bypass or SSH loss; platform-specific qualification |
| ND-06 direct native server vertical journey (after ND-01/02 and relevant shared lifecycle interfaces; developer/UX) | Reuse native Debian package/systemd and existing installed admin-only milestone. Direct and SSH install to unattended native service, protected browser access and safe routing integration; no Docker dependency | G06/G08/G09/G13/G14; actual authorised native Linux server, remote browser, client routing and reboot; carry prior exact native evidence where valid, close remaining gaps, do not substitute Docker tests |
| ND-07 server role/personalization (after first functional-interface milestone and ND-01/06; architect/UX/developer) | Admin/User backend boundaries and real user-specific routes/preferences in shared UI | G06/G07/G08/G09; two concurrent identities, policy/denial/revocation/elevation and observed egress |
| ND-08 login-free status (parallel design after ND-01; integrate after observed probes; UX/developer) | Minimal sanitized public projection and independent failure detection design | G06/G07/G08/G09/G13/G14; logged-out access, faults/freshness/management-loss/no disclosure; configured reachability |
| ND-09 complete qualification (after relevant units; reviewer) | End-to-end local and server journeys, persistence, safe upgrade/rollback/uninstall and supported matrix | G00–G17 scoped; actual outcome and recovery, no live/release/merge without authority; human outcome gaps remain explicit |

For ND-05 compare NO_CHANGE, selected-app proxy, supported system proxy and only if needed an approved wider routing adapter on matched workloads. For ND-03 compare current local manual/container path with the local installer. For ND-06 compare existing native installation with the facilitated direct/SSH native path; carry exact prior APT/systemd and workload-preservation evidence, and test missing real browser/traffic/reboot observations. Do not repeat the native packaging work merely to meet a Docker assumption. ND-03 and ND-06 can proceed independently once their common interface and relevant preflight are fixed. For ND-08 compare a same-process status endpoint against a separate minimal responder with identical seeded faults and exposure constraints; consider independent monitor only if required. For ND-04/07 compare actual task flows, not only static screenshots. Record the decision changed by the experiment, earliest failure, negative results, affected requirements, cost/effort, next frontier and replay scope in existing unit receipt. Reuse unchanged verified cohorts; reopen affected evidence where trust/exposure/routing assumptions change. Native named method gaps remain explicit; execute the supplied v0.3 recovery, interpretation, role selection, experiment, review, learning, propagation and persistence steps as the bounded procedure without labelling substitutes as native CALR/INTERPRET/etc.

### 0.9 Custody, authority and closure

The supplied v0.3 attachment is 30,760 bytes, SHA-256 8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7, Git blob d8754b550fbc6033d2319a2e126eec5a9d77d093, identical to the pinned authority identity in the existing handoff and HORE R08. Sections 1–14.4 govern; Kairos-specific 14.5 does not apply. HORE index and exact R08 README/receipt/core source recovered; candidate status and full authority/replay holds retained. No private raw transcript or method bytes copied to public Nexus. Current author delta, including the subsequent correction: local Docker and direct native server as the two principal routes (server Docker optional only), local no routine login with Simple/Expert, server Admin/User personal preferences and mandatory login-free status, network interoperability with existing services. Candidate design decisions: shared lifecycle contract with distinct packaging adapters, explicit traffic-scope adapters, loopback trust, status projection/independent-probe comparison, bounded units and measurement contract. Do not treat them as measured or individually human-approved implementation.

Correction receipt NEXUS-DEPLOY-20261206-03: preserve ec8345ed as historical interpretation, reconcile the author clarification in this section and all active pointers, keep ND-01–09 identifiers and prior evidence. Native server packaging and systemd become primary; shared lifecycle is retained, not shared Docker packaging. No new implementation or acceptance is implied. This documentation increment adds requirements and execution gates only. Source/build/live/installer/server/routing tests NOT_RUN; no independent reviewer or clean convergence claimed. Preserve current admin-password candidate and installed browser handoff HOLD. No live operation, release, source deletion, production merge or credential change. G16 documentation scope requires exact feature commit/path readback and main discovery update; G17 implementation/native method and G06–G15 product acceptance remain unqualified. Record blockers, retained evidence and next recovery action in current index. 

## 1. Human objective and protected requirements

The user explicitly requires simpler first deployment of Nexus, independently of its first-time application configuration, on a local machine, a server, Docker or another appropriate environment. The complete journey starts on a host with no Nexus installation and ends with a verified, usable VPN routing service. The normal operator should not have to clone a source repository, configure a Python environment, compile dependencies, manually create configuration files, write container commands or diagnose routine prerequisite failures. Necessary OS administration and host/network permissions must remain explicit. Headless deployment may require a minimal bootstrap operation; do not promise browser-only access to a host on which nothing is installed. Existing expert/developer CLI and configuration paths remain available and compatible.

Preserve the executive and diagnostic interfaces, advanced disclosure, reusable guided setup, selected endpoint membership, shared-tunnel safety and existing runtime behavior. Provide deployment as a first-class product capability and acceptance gate, not a final packaging exercise. Build the minimum complete install-to-browser slice early, alongside runtime and configuration development when independent, and extend it as the product evolves.

## 2. Current source evidence and gaps

Read from the immutable parent above; no build, installation or live operation executed for this increment.

| Source | Directly observed | Implication |
|---|---|---|
| pyproject.toml (3792491a287e7308ed58e44d308af6963dd360c3) | Python >=3.11; setuptools src layout; runtime, config, secrets and diagnostics entry points | Preserve installed package; add a supported bootstrap/management entry point rather than a second engine. |
| src/nexus/runtime_service.py (6aeb027887399a50020b41050134f1858f6285a2) | Positional configuration file required; runtime constructed and run directly | Add an independent management bootstrap that starts unconfigured; do not depend on live routing. Preserve legacy entry point. |
| docker/Dockerfile.debian (8556a0c9a0b04b4b0710f50333fd4da2cba72987) | Installs OpenVPN and Python dependencies; copies checkout; defaults to pytest | Separate development/test image from a release image whose default entry point starts the management application. Reuse build knowledge. |
| docker/run-runtime.sh (cc3a0e2ea5129fc6610c2aae175d565a74a1c02c) | Exits if configured JSON or requested region directory is absent | Clean-volume initialization cannot use this path unchanged; keep its legacy behavior where required. |
| scripts/start_docker.sh (78df5b07bd38a64194211446b71c825ded41e616) | Builds test image, requires existing config and regions; explicit tunnel device/capability; fixed port publication; interactive shell; contains a literal credential-encryption key | Replace this as the ordinary deployment path, not the only expert path. Do not reuse or package the fixed key. Determine whether it has been used, treat it as exposed if so, and plan authorized credential/key rotation. Never repeat its value in receipts or logs. |
| .dockerignore and .gitignore | No comprehensive release-only input allowlist; region exclusion in Git is not by itself an image secret exclusion | Exclude user config, secrets, profiles, logs and local artifacts from release build context; test image contents. |

The recovered branch tree contains several Debian Dockerfiles and launch scripts; no Compose manifest, graphical installer, platform service packaging or release workflow was identified in that tree. This is source inventory evidence, not a claim about external releases or the installed machine.

## 3. Proposed product delivery architecture

Use one packaged application, one versioned state/configuration schema, and one bootstrap contract. Platform adapters install, start, stop, upgrade and uninstall the same application. Do not create independent platform-specific routing engines or a second configuration authority.

Bootstrap stages: choose target and version -> preflight -> consent to required privilege and changes -> install or start -> initialize persistent directories and instance identity -> start management only -> verify management health -> open or securely communicate browser entry point -> guided in-app setup -> verify routing under separate authorization. An existing instance must be detected and offered explicit repair/upgrade/migration, not overwritten. Make steps resumable and idempotent. Provide a concise result, precise actionable errors, and an authorized redacted diagnostic export. A failed routing dependency must not hide the management UI where safe.

Candidate deployment tiers (not implemented or supported claims):
- Tier 1: Linux native (desktop/server/VPS, service supervisor) and Linux Docker/Compose. Reuse current Debian runtime dependencies. Qualify the clean-host and clean-volume paths first. Provide a version-pinned prebuilt image and ready-to-use Compose manifest with minimal user choices, plus a native package or single verified bootstrap command. Headless entry point must use protected initial access, not an unrestricted public admin page.
- Tier 2: Windows graphical installer with Start Menu launcher and optional automatic start; evaluate native networking versus an already-supported managed Linux backend. Detect OS, architecture, permission, driver/virtualization and container dependencies; show limitations and obtain approval for changes. Do not require Docker/WSL where a qualified native path works.
- Tier 3: macOS package/launcher, NAS/home server container integration, other architectures and virtual machines using qualified adapters. Mark unsupported combinations honestly. Reuse Linux/container path where compatible. Do not provision cloud accounts or infrastructure merely to support installation.
- Expert/developer: retain source, Python package and CLI paths with pinned dependencies and replay instructions. A developer install is not evidence of normal-user deployment success.

## 4. Common first-deployment interaction contract

Normal user: select target (or accept detected target), install location/data location and startup/access preference only if consequential. Defaults should work without configuration decisions. Display detected host and available resources, required permissions, estimated disk requirements only when measured, and actionable blockers. Do not ask for VPN credentials during host installation unless required by an existing migration. Stage first-run profile import/account/service creation inside the existing guided web UI.

Direct-server author clarification (2026-12-06): provide one well-structured
command executed on the target system. No elaborate deployment GUI or separate
wizard is required for this target. The command installs the verified version
and required service/dependencies, preserves private persistent state, checks
actual management readiness, and points to the running web interface (or the
protected tunnel/access instruction when remote). Normal application setup then
continues in that same interface. Optional flags may expose consequential advanced
choices. This does not waive authentication, least privilege, explicit privilege/
port exposure, safe update/rollback or artifact verification; it does not authorize
provisioning a live server or release publication. A proposed command/URL is not
evidence that a downloadable installer is already available.

Local desktop opens the actual management URL after a successful health check. Headless server provides an authenticated access route, using a secure initial local/SSH-tunnel path or explicitly authorized protected remote access. Never publish an unauthenticated management or proxy endpoint. Do not expose management on all host interfaces by default. Require authentication, secure transport for remote access and expiring one-time bootstrap credentials or an equivalent qualified local-admin flow. Distinguish the management port from user-configured service ports. Display chosen URL and recovery path if default management port conflicts. No fixed password/key, no unrestricted command runner, no privileged host/container control socket in the web app.

### Everyday authentication — scope clarification (2026-12-06)

Current delivery priority (latest author clarification, 2026-12-06): **admin
password access only until the first functional-interface testing**. Set the
administrator password once; normal browser sign-in includes explicit Remember
this device, sessions survive management restarts, logout and session revocation
are available, and local administrator recovery is exceptional rather than routine
SSH/token retrieval. No expiring bootstrap token in this instance's everyday
password login. Choose the real password privately, never through chat, argv,
environment variables or public logs.

First-access clarification (author, 2026-12-06): initialise the administrator
password **from the web interface**, not a separate desktop password prompt.
First authorised browser access presents Create administrator password and Confirm
password, then opens Nexus; configured instances use normal sign-in. The existing
administrator/password must never be reset just to display initialisation.
Preserve protected installation-owner authorisation; an anonymous LAN visitor
cannot claim an uninitialised instance. Initial installation authorisation is not
routine login or mandatory 2FA. Reuse the canonical authentication/state model.

Defer Google/Apple sign-in, User roles and admin elevation, personalised routing,
2FA and HTTPS implementation until after that first functional-interface testing.
Their recorded future scope below remains, but is not a dependency of this
single-admin testing milestone. This does not remove authentication or revoke the
explicit trusted-LAN HTTP exception.

Authentication clarification (author, 2026-12-06): **two-factor authentication
(2FA) is optional and a later feature**. Do not require 2FA enrollment for initial
setup, normal password login or LAN access, or make its implementation a dependency
of the everyday-login remediation. A one-time bootstrap/recovery code is not
itself a second authentication factor. The future 2FA method, enrollment and
recovery design remain unselected. This clarification changes requirements only;
it does not implement persistent password login, change current sessions or
disable authentication on the installed server.

Preferred everyday-login direction (author, 2026-12-06): ideally offer **Sign in
with Google** and **Sign in with Apple**. Record this as the desired sign-in
experience, not a claim of provider integration or permission to create provider
applications, incur fees or publish a callback service. Do not hard-wire the
everyday-login remediation to a local-password-only architecture.

Design must preserve an explicitly authorized administrator identity and a local
fallback/recovery route; possession of any Google/Apple account must not grant
Nexus administration. Resolve provider application requirements, approved HTTPS
redirect addresses, identity/session validation and account linking before
implementation. Do not assume a raw LAN HTTP address is an accepted callback or
that this can be added solely by displaying provider buttons. No provider secret
or password belongs in frontend assets or logs. Application-level 2FA stays
optional/deferred; provider-controlled security challenges are not controlled by
Nexus. HTTPS/callback architecture and offline/provider-outage behavior remain
open design dependencies, not authorization to expose this server to the internet.

### Admin and User roles — scope clarification (2026-12-06)

Author requirement: two application access types, **Admin** and **User**.
Implementation is deferred until after the first functional-interface testing;
only administrator password access is in the current delivery slice.
These are authorization roles, separate from Google/Apple or local sign-in
methods; a provider account must not determine administrative authority by itself.

- **Admin:** manages Nexus overall, including system configuration, shared
  services/routing policies and user administration.
- **User:** access is limited to that user's own personalisation, including the
  proposed dynamic personalised routing. No access to another user's personal
  settings or overall administrative controls. Personal routing remains within
  administrator-defined policy and preserves exact endpoint membership,
  shared-tunnel ownership and existing runtime safety requirements.
- **In-interface elevation:** a user can enter an administrative elevation flow
  without leaving the application. Elevation requires authorization as an
  administrator, not self-promotion by selecting an Admin view. Administrator
  authentication/approval, elevation duration and return-to-User behavior remain
  to be designed. Make the effective role explicit; the UI alone must never
  confer authority. Optional later 2FA must not become an implicit requirement.

Before implementation acceptance, qualify server-side role enforcement on every
applicable read/write/control boundary, per-user storage and routing isolation,
denied cross-user/global access, authorized and denied elevation, session
revocation and explicit return to normal scope. Do not trust a client-supplied
role or user ID as authority. Resolve administrative support access to personal
settings explicitly rather than silently granting it through an implementation
shortcut.

This is a product-scope clarification, not implemented multi-user authentication,
personalised routing or elevation. The currently installed bootstrap session has
not acquired new roles, and no live host, credentials or runtime behavior changes
are authorized or claimed by this documentation increment.

### Optional LAN HTTPS — scoped, deployment deferred (2026-12-06)

Author decision: include authenticated LAN HTTPS as an optional deployment mode,
but defer its implementation/deployment qualification. Keep loopback plus SSH
access as the secure default. This decision does **not** authorize exposing the
current installation over HTTP, changing its bind/firewall, procuring a domain,
issuing certificates, distributing trust roots or deploying a proxy.

Required product behavior:

- Explicitly select a stable management hostname/address, LAN interface and port;
  preflight address resolution, address availability and port conflicts. Do not
  assume the router provides local DNS, require a particular hostname, or silently
  bind all interfaces. Certificate identity must match the selected URL; an
  IP-address URL requires the matching IP subject alternative name.
- Offer two certificate/trust paths: a private LAN certificate authority with
  explicit trust installation on each client device, or a domain controlled by
  the operator with publicly trusted certificates, using DNS verification where
  appropriate without inbound internet exposure. Domain ownership, DNS automation
  permissions and client trust remain consequential operator choices, not assumed
  prerequisites already satisfied. Do not teach users to bypass browser warnings.
- Manage protected certificate/private-key storage and automated renewal,
  expiry/failure diagnostics and safe certificate replacement. Protect any DNS
  automation credentials with least privilege; never log or export secrets.
- Retain the same canonical application/state and authentication model. Explicitly
  support the advertised HTTPS Host/Origin and LAN clients, preserving duplicate-
  header, cross-origin, session and CSRF protections. Opening a listener alone or
  rewriting requests to bypass current loopback checks is not a supported mode.
  Select direct TLS versus a narrowly trusted TLS terminator only after bounded
  design/security review; do not trust arbitrary forwarded headers.
- Preserve nonroot application execution, existing unrelated applications and
  private configuration/keys. Make access changes and their impact explicit,
  reversible and recoverable through local administration/SSH. No internet-facing
  management, router port forwarding or UPnP is required or authorized by this mode.
- Keep setup within the existing target-system command and shared configuration
  model, with consequential optional flags and clear verified access instructions;
  no separate elaborate deployment wizard or routine manual JSON editing.

Acceptance before declaring LAN HTTPS usable:

1. Real trusted-client LAN navigation to the selected URL, valid hostname/IP
   certificate chain and authenticated workspace; unauthorized requests remain
   denied. Verify permitted origin and reject wrong Host, foreign Origin,
   ambiguous/forged forwarding headers and invalid CSRF/session capabilities.
2. Missing client trust, wrong certificate identity, expired certificate, failed
   DNS validation/renewal, unavailable network and occupied port produce safe,
   actionable outcomes. No fallback to plaintext management or authentication
   bypass. Verify how client trust is provisioned for the selected platform.
3. Real renewal and replacement/reload, service restart, retained identity/state,
   failed-change recovery and return to loopback/SSH access. Distinguish
   certificate renewal from application authentication-token issuance.
4. Verify exact listener/interface exposure, absence of unintended internet
   exposure, private file/credential handling, and before/after preservation of
   unrelated applications. Qualify native and container adapters separately.

Open decisions: certificate/trust path, actual hostname/domain and DNS provider,
supported client trust distribution, TLS termination and renewal mechanism.
No certificate, HTTPS implementation, LAN/browser acceptance or live host change
is claimed by this requirements increment. The previously recorded native-server
browser handoff HOLD remains separate and unresolved.

Subsequent author clarification (2026-12-06): explicitly activate HTTP on the
specified trusted LAN after plaintext-risk disclosure. This is a narrow opt-in
exception, not a secure transport or a new default. Require an exact private
interface address and allowed client network, retain authentication and exact
Host/Origin/CSRF protections, preserve unrelated applications and local recovery,
and disclose interception risk. Do not expose all interfaces, internet access,
forwarded-header trust or unauthenticated management. See
[LAN access implementation/qualification](lan-access-v1.md). HTTPS remains scoped
and deferred; its earlier deferral is not cancelled by this HTTP request.

Container deployment: image runs without preexisting config or profiles; named or explicitly selected persistent storage for state, profiles, credentials and logs; preserve state on recreate/restart. Use least privilege; management can boot without enabling live VPN or unnecessary tunnel privileges. Qualify required OpenVPN/TUN/network capability for live routing only, with explicit host support/permission checks. No blanket privileged container. Docker host port mapping is a deployment boundary: adding a service in the GUI cannot imply host publication automatically. Define a supported port-range/gateway strategy or bounded deployment reconfiguration mechanism; disclose exposure, check collisions, authenticate/limit access, and never mount the Docker socket merely to make UI configuration convenient. Verify host access and actual service route separately. Test empty/incorrect/missing mounts, existing volumes, permission errors and different host/container networking arrangements.

State and updates: create or recover protected installation identity and encryption key locally; do not bake secrets in images/installers, print them, or copy them into Git. Preserve keys across restart/upgrade; allow authorized backup and restore. Version data schema and deployment artifacts; verify artifact integrity and origin; release manifest should identify version, platform/arch, source SHA and dependency lock/digest. Test rollback of software and compatible state; take an explicit safe backup before migrations. Never delete user data on uninstall by default. Distinguish update available, downloaded, applied and verified; make runtime impact explicit. Provide repair/recovery if startup or upgrade fails. Reuse normal management/diagnostics capability after bootstrap, not a separate analytics dashboard.

## 5. Development order and experiments

A. Audit existing native/container paths, exact environment and baseline tests; establish deployment target matrix and minimum requirements. Recover source authority separately.
B. Early vertical slice: fresh local/isolated Linux/container start -> persistent empty state -> actual accessible management health and guided setup entry; no live VPN. Measure operator steps, missing prerequisites, actual readiness and safe failure. Compare existing manual path (NO_CHANGE) versus candidate single bootstrap/Compose path on the same clean-host tasks. Do not claim comparative usability until tested.
C. Continue service-scoped routing, qualification, executive/diagnostic UI and guided configuration as specified in the existing handoff. Bind install-time and runtime state contracts together; do not wait until the end to integrate packaging.
D. Build reproducible release artifacts and qualified upgrade, backup, rollback and uninstall flows; extend supported platform adapters based on demonstrated need. Test on actual declared hosts and architectures, not a generic mock. Packaging development is authorized; actual host provisioning, live VPN operation, external release publication or production deployment requires separate authorization.
E. Qualify the complete user journey from clean host to verified service and recovery on each declared supported target.

## 6. Acceptance gates and evidence

For every deployment target, record supported OS/architecture, exact artifact hash/version, host/environment, prerequisite/permission scope, clean-install/reinstall/upgrade/recovery result and human interaction burden. A successful container build, a localhost mock or an installer file alone does not satisfy delivery.

Required tests: clean host/empty volume starts actual management interface without manual JSON; missing prerequisite, denied permission, occupied management port, no VPN files and no network have understandable recoverable outcomes; safe initial access and explicit remote exposure; no default secrets or leaked build content; persistent config/profiles/keys and repeatable startup; service port exposure works as stated; legacy config migration and upgrade/rollback preserve data; uninstall does not delete data without explicit approval; independently qualify live VPN capabilities only with authorized isolated tests; full clean-install-to-service workflow and advanced logs remain coherent. Evaluate task success, elapsed time, manual commands, decisions, errors and recovery, with platform-specific qualification ceilings. Do not use click count alone or infer user satisfaction from automated tests.

## 7. Authority and receipt

The attached Adaptive Role-Gated Development Orchestration v0.3 was read as exact local bytes: 30760 bytes, SHA-256 8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7, Git blob d8754b550fbc6033d2319a2e126eec5a9d77d093; matches the pinned private Kairos source in the handoff. Apply its actual recovery, specification, evidence, role and persistence requirements. Native method sources remain a separate authority gate; do not claim native execution or independent-agent validation for this documentation increment. Explicit human requirement: simplify deployment across environments. Inferred candidate implementation: shared bootstrap contract, Linux/Docker first, later platform adapters; not yet human-approved architecture or measured comparative optimum. Source observations above are verified by Git read; no application build, new installer, release, live deployment, runtime modification or test performed. This increment updates AGENTS, handoff and goal, with default-branch index and exact remote verification. G16 may pass for this documentation increment only after readback; G00 native authority, G06–G15 product qualification and G17 execution/replay remain open. Continue from the existing resolver checkpoint without restarting the project.
