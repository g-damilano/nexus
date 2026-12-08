# Nexus development instructions

Scope: this feature branch. Do not treat this file as authorization to change live Nexus, deploy, or merge into main.

## Authoritative development policy

The [Industrial Agentic Production procedure](INDUSTRIAL-AGENTIC-PRODUCTION.md), adopted by the author on 2026-12-08, is the authoritative production policy for all development on this repository: orchestrator/subagent authority, production-line structure, work orders, checkpoints, validation and delivery gates. Where earlier working logic (for example reconstructed IPC-ASD v0.3 pipeline notes) differs, this procedure takes precedence. The pinned Kairos methodology remains the source for G00–G17 gates and documentation/custody requirements; this procedure does not waive them. Maintain the authoritative production record at [production-record-v1.md](docs/web-control-centre/production-record-v1.md).

## Recover before changing code

1. Read [OpenCode handoff](docs/web-control-centre/OPENCODE-HANDOFF.md), then the linked product specifications and receipts. Resolve the current feature branch head and compare it with the handoff checkpoint. Preserve intervening work.
2. Recover the exact author directive Adaptive Role-Gated Development Orchestration v0.3 from the authorized private Kairos repository, using its pinned source and hash in the handoff. Recover native method authority separately. If access is missing, record the limitation and proceed only on independent, safely scoped work. Do not publish private source, raw conversation evidence, credentials or private logs in this public repository.
3. Run baseline and scoped tests with the local supported Python interpreter. Preserve an exact result and test population. Do not treat earlier reported results as a substitute for replay.
4. Execute the next bounded development slice, not another broad redesign. Continue through product, UX, implementation and validation roles as appropriate. Distinguish single-agent review from independent-agent review.
5. At every substantive increment, commit source/tests/receipt on the feature branch, verify exact remote readback, and update the default-branch documentation index only. Never merge runtime changes into main without express authorization.

## Protected requirements

Control-oriented executive interface; service-health diagnostic interface; explicit advanced disclosure for logs and technical settings; reusable guided configuration for first run and all later changes; qualified inventory from existing VPN files; selection by location and individual endpoint, including arbitrary mixed subsets; strict endpoint membership across runtime and failover; preserve legacy engine behavior and configuration; safe shared-tunnel lifecycle; minimal operator effort without reducing meaningful control; no normal CLI/JSON editing after supported installation.

Use the existing engine and one canonical control plane. The packaged source is src/nexus; nexus/ is a historical root mirror. Verify import and test paths. Preserve mirror equality until retirement is separately qualified. Do not silently change defaults, credential persistence, routing scope, or live behavior.

Read the pinned methodology for actual procedures and G00–G17. Use its documentation and source-custody requirements, not just method names. No method certification or human acceptance by inference.

## Deployment is part of the product

Read [Deployment specification](docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md). Treat the clean-host installation-to-browser-to-service journey as a protected requirement, distinct from first-run configuration. Develop the minimum real bootstrap path early alongside the existing runtime/UI work. Reuse one application and state schema; prioritize qualified Linux native and Docker/Compose, then platform installers/adapters based on evidence. Normal deployment must not require source checkout, manual Python/JSON setup or hand-written container commands; retain expert paths. Use protected first access, least privilege, persistent state, safe updates/rollback and explicit port exposure. Never reuse a fixed credential-encryption key. Packaging/testing in isolated scope is distinct from actual server provisioning, live VPN operation or release publication, which require separate authority.


**Current deployment authority:** [Local Docker and direct-server deployment, access and interoperability (2026-12-06)](docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md#0-local-docker-and-direct-server-deployment-access-and-interoperability--author-refinement-2026-12-06). Two principal routes: local Docker and direct native server (direct/SSH); reuse native systemd capability and current installed admin-only milestone. Route integration, Pi-hole/firewall coexistence, local Simple/Expert with qualified loopback no-login, server Admin/User per-user routing and mandatory login-free sanitized status are required. Follow ND-01–09 in the specification; no live deployment or unqualified acceptance.

## Visual design baseline (mandatory)

Read [Nexus design system v1.0](docs/web-control-centre/design-system/README.md) before any UI or installer work. Reuse its actual tokens, components, mark, icon sprite and reference compositions. Preserve executive/diagnostic mode hierarchy, guided endpoint selection, semantic status and progressive disclosure. Bind to real backend evidence; never ship the static reference as a working dashboard. Render and qualify actual application screens, document deviations and test accessibility and responsiveness. Positive evaluation of the prior visual concept is directional, not complete visual or functional acceptance.

## Gated UX remediation (mandatory)

Follow [UX implementation plan v1](docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md) and [acceptance register](docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json). Reconcile latest code and baseline; implement bounded stages, test every applicable critical case and preserve all invariants. Retain exact before/after evidence, actual installed app replay, existing test populations and failures; no cosmetic-only closure, weakened oracle or new untested production behavior. Keep deployment/live and native-method holds separate. Continue independent work when blocked.

Launch prompt: [OPENCODE-GOAL.txt](docs/web-control-centre/OPENCODE-GOAL.txt).

## Execution approach validation (bounded process trial)

Apply [VALIDATE_EXECUTION_APPROACH](docs/web-control-centre/APPROACH-VALIDATION-20261204.md) at each bounded increment: compare frontier actions, preflight changed/unproven family prerequisites, capture atoms, diagnose earliest cause, preserve critical and independent gates, record actual cost and newly closed acceptance obligations in existing receipts. Reassess after three-increment pilot. No speculative infrastructure, broad unnecessary repetition, safety-block circumvention or measured-efficiency claim without evidence. Continue independent authorized work when one scope is held.
