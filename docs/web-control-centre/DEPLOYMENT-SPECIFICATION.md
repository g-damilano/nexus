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
