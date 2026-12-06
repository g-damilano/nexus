# Nexus — first deployment and installation specification

Increment: NEXUS-DEPLOY-20261202-01. Scope: product requirements and OpenCode handoff extension, not a deployable release. Parent: 9bd23a3b4f4193addc0e338b766bab8eac82d426. This addendum extends the existing web control centre and endpoint selection specifications; it does not replace either.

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
