# Deployment bootstrap obligations map (L27, EXPLORE)

Lane: L27 explore-only obligations map. Single agent; no independent-agent review
claim. Base: `e0eaa8146be513bd7cd4895afd0778b2e6f45551` (branch
`feature/web-control-centre-v01`). Write boundary: this file only; all other
paths read-only. No commit, push, merge, deploy, live server provisioning or
live VPN interaction performed. Untracked worktree entries belong to other
lanes and were left untouched.

Authority: [DEPLOYMENT-SPECIFICATION §0](DEPLOYMENT-SPECIFICATION.md) refinement
of 2026-12-06 plus correction receipt NEXUS-DEPLOY-20261206-03 (native
packaging/systemd primary; shared lifecycle retained, not shared Docker
packaging). Two principal routes: local Docker and direct native server
(direct/SSH), reusing native systemd capability and the installed admin-only
milestone. ND-01–09 obligation order per spec lines 106–118.

## 1. ND-01–09 obligation table

Evidence classes: LANDED-source (implemented in repo, replayed by frozen oracle
or offline tests) · FIXTURE-ONLY (pure seam, no real-world observation) ·
DEFERRED · MISSING (no implementation located). Authority class: RUNNABLE-NOW
means repo-local replay only; HOLD-live-qualification means the ND's release
gate requires real host/browser/traffic observation or explicit author authority
and no fixture evidence may substitute.

| Unit | Obligation (spec row) | Implementation state and file evidence | Evidence class | Authority class |
|---|---|---|---|---|
| ND-01 profile/authority contract (first) | Local vs server profile, ownership/trust/routing-scope matrix; reconcile image/state/auth paths | [deployment-profiles-v1.md](deployment-profiles-v1.md); pure profile resolver in existing deployment-preflight seam (`scripts/management_deployment_preflight.py`); 60 baseline / 77 offline tests, native exit 0 | LANDED-source (pure resolver, offline replay) | RUNNABLE-NOW repo-local; actual target/profile acceptance HOLD-live-qualification |
| ND-02 topology/interop preflight (after ND-01) | Read-only host/network/DNS/firewall inventory, conflict/unknown output | [deployment-topology-preflight-v1.md](deployment-topology-preflight-v1.md); declaration + pure evaluator `scripts/management_topology_preflight.py` | FIXTURE-ONLY (source+fixture per CURRENT-STATUS) | RUNNABLE-NOW repo-local; actual authorised host inspection HOLD-live-qualification |
| ND-03 shared lifecycle + local Docker installer (after ND-01/02) | Versioned lifecycle contract, local Docker adapter, preflight/access/recovery, native target-side transaction interface | [deployment-lifecycle-v1.md](deployment-lifecycle-v1.md); `scripts/management_deployment_lifecycle.py`; Docker route artifacts `docker/compose.management.yaml` (loopback-only 8766 publish, read-only rootfs, uid 10001, state volume) and `docker/management.Dockerfile` (self-declared "not a published/supported release") | FIXTURE-ONLY (source+fixture; image gate not run) | RUNNABLE-NOW repo-local; image-level `docker build/run` qualification HOLD-live-qualification (CURRENT-STATUS 809–816) |
| ND-04 local vertical journey (after ND-03) | Actual loopback page, no routine account gate in trusted profile, Simple/Expert guarded interactions, stable launch | Landed `9f92b14b`, 30 oracle tests; `scripts/management_local_journey.py`; journey flags hardcoded False, PENDING_AUTHORIZATION | LANDED-source (oracle replay); journey flags not enabled | RUNNABLE-NOW repo-local oracle only; actual browser and host reboot HOLD-live-qualification |
| ND-05 routing/DNS/firewall integration (after ND-02/03) | Traffic scope/policy, safe ingress/egress, Pi-hole and VPN/firewall coexistence, diagnostics/rollback | Landed `0b5da5a8`, 33 oracle tests; `scripts/management_routing_scope.py` pure fail-closed projection | FIXTURE-ONLY; live gates PENDING_AUTHORIZATION | RUNNABLE-NOW repo-local; authorised real traffic/DNS/negative-exposure and fault matrix HOLD-live-qualification |
| ND-06 direct native server journey (after ND-01/02) | Reuse native Debian package/systemd and installed admin-only milestone; direct/SSH to unattended native service; no Docker dependency | Landed `7219c404` fixture-only native transaction seam; `scripts/management_deployment_native_transaction.py`; native assets `scripts/server-install-v1/` (postinst/preinst/prerm/postrm, nexus-server-status) and `src/nexus/management/service_assets/` (nexus-management.service, nexus-probe.service/.socket, nexus.sysusers, service-contract.json) with `nexus/` mirrors | FIXTURE-ONLY | RUNNABLE-NOW repo-local; actual authorised native Linux server, remote browser, client routing, reboot HOLD-live-qualification; carry prior exact native evidence where valid, no Docker substitution |
| ND-07 server role/personalization (after ND-01/06) | Admin/User backend boundaries, real per-user routes/preferences in shared UI | Landed `b0d96aa4` fixture-only pure module `scripts/management_role_boundary.py` | FIXTURE-ONLY | RUNNABLE-NOW repo-local; two concurrent identities and observed egress HOLD-live-qualification |
| ND-08 login-free status (parallel design) | Minimal sanitized public projection, independent failure detection | Landed `46f4e535`, 75 passed; `scripts/management_status_projection.py` plus status browser/custody/compatibility scripts | LANDED-source (offline suite) | RUNNABLE-NOW repo-local; logged-out access, faults/freshness/management-loss, configured reachability HOLD-live-qualification |
| ND-09 complete qualification (reviewer, after relevant units) | End-to-end local and server journeys, persistence, upgrade/rollback/uninstall, supported matrix | DEFERRED per CURRENT-STATUS (2026-12-09): ND-09 is a reviewer/end-to-end unit; a fixture-only seam would resolve no named risk. Not "next to build". | DEFERRED | HOLD-live-qualification entirely; remains explicit human/reviewer outcome gap |

Auxiliary: ND-10 bounded log-access seam landed `4f45a28d` (fixture-only, 45
oracle tests, `scripts/log_access_seam.py`); D02 register stays HOLD (no HTTP
wiring, no real log source qualification). It supports, but does not close, any
ND row.

Counts: LANDED-source 3 (ND-01, ND-04, ND-08) · FIXTURE-ONLY 5 (ND-02, ND-03,
ND-05, ND-06, ND-07) · DEFERRED 1 (ND-09) · MISSING 0. Every landed row keeps
its live qualification HOLD; no fixture evidence here equals any live gate.

## 2. Clean-host bootstrap journey walkthrough (install → first access → browser → service)

Journey per spec §1: a host with no Nexus installation ends with a verified,
usable VPN routing service, with no source checkout, manual Python/JSON setup or
hand-written container commands for the normal operator; expert CLI/config paths
retained.

| Stage | Repo-local evidence today | Minimum missing repo-local pieces |
|---|---|---|
| Install | Local Docker route: `docker/management.Dockerfile` + `compose.management.yaml` (candidate, loopback-only). Native route: `scripts/server-install-v1/` maintainer scripts + systemd assets. Windows local candidate bundles: `scripts/creation-v1/` (Git-byte-verified only, no installer/publisher trust claim) and `scripts/first-access-v1/` (fresh candidate bundle; no Start Menu/Desktop/system installation). Historical expert path `scripts/start_docker.sh` contains a literal credential-encryption key — treat as exposed, never reuse or package the key, never repeat its value. | (a) A release build-context input allowlist check: `management.Dockerfile` copies whole `src/nexus`; verify against `management.Dockerfile.dockerignore` that no user config/secrets/regions/logs enter the context (static, fixture-verifiable). (b) One documented ordinary-install procedure per route that starts from an installed artifact (retained wheel/image) rather than a checkout — currently split across DEP-CHECK/DEP-ART/DEP-IMG95/DEP-START95 receipts, not composed into a single journey projection. |
| First access | `src/nexus/management/bootstrap.py`: never starts routing runtime; unconfigured instances issue a short-lived local bootstrap token; encryption key is private instance state (not an environment-wide fixed key). Admin password must be created from the web interface (spec 188–195); an existing admin is never reset to display initialization. Installed admin-password candidate and browser handoff HOLD preserved per correction receipt. | (c) Ordered install→first-access handoff projection joining the lifecycle declaration with the first-access/FA-* declarations (FA-CHECK, FA-ISSUE95, FA-BOOT, GUI95 rows are separately PASS_SCOPED; the composed handoff order is not yet a single fixture-verifiable projection). No new auth semantics — the local no-login profile remains a target, not a current switch (ND-01). |
| Browser | `src/nexus/management/server.py` + static UI (`tokens.css`, `components.css`, `index.html`, `app.js`, mark/icons) bound to design system v1.0; `nexus-management` console script (`pyproject.toml` line 45); loopback-only publish 127.0.0.1:8766→8766 in compose. | None new at repo level; visual/UX acceptance stays in the gated UX remediation lane (plan v1 + acceptance register), not duplicated here. |
| Service | Native: systemd units + sysusers + service-contract.json under `service_assets/` (mirrored in `nexus/`). Docker: entrypoint `nexus-management --container-gateway`, restart policy, read-only rootfs, tmpfs /tmp. Legacy `docker/run-runtime.sh` exits when configured JSON or region directory is absent (spec line 141) — clean-volume initialization cannot use it unchanged; management entrypoint intentionally avoids it. | (d) Explicit declaration that the service stage of the ordinary journey never routes through `run-runtime.sh` or `start_docker.sh`, with the legacy behavior preserved for expert use only. Structural parsing of `run-runtime.sh` remains the only completed check (L20 residual); bash execution is HOLD. |

Journey verdict: every stage has landed repo-local evidence, but no single
artifact yet presents the composed install→first-access→browser→service path as
one ordered, fixture-verifiable projection. That composition — not new runtime
behavior — is the minimum remaining repo-local gap. Final E2E journey
(DEVELOPMENT-UNITS row E2E) remains gated on relevant units plus live/platform
authority.

## 3. Candidate bounded slices (proposals; write boundaries for future authorized work)

Each slice is repo-local, fixture/simulation-verified with the local supported
Python interpreter, frozen oracle tests replayed exit 0, compact receipt, and
mirror equality preserved if `src/nexus` is touched. None touches live host,
Docker engine, VPN, credentials or defaults.

1. **S1 — release build-context audit (ND-03 support).** Pure read-only checker
   comparing `management.Dockerfile` COPY inputs and `management.Dockerfile.dockerignore`
   against a fixture inventory of user config/secrets/regions/logs; fixture-only
   conflict/unknown output. Write boundary (if authorized):
   `scripts/management_release_context_audit.py`, frozen oracle tests, receipt.
2. **S2 — bootstrap journey projection (E2E support).** Pure fixture module
   composing lifecycle + status projection + first-access declarations into one
   ordered journey projection with explicit missing-piece output (the four gaps
   above as named items). Fixture-only; no new production behavior. Write
   boundary: `scripts/management_bootstrap_journey.py`, oracle tests, receipt.
3. **S3 — server-install contract check (ND-06 support).** Static/idempotence
   contract check of `scripts/server-install-v1/` maintainer scripts against
   `service_assets/service-contract.json` declarations (fixture host state).
   Write boundary: `scripts/`, oracle tests, receipt.
4. **S4 — legacy-path separation declaration (service stage).** Fixture-verifiable
   declaration that ordinary journey service start uses management entrypoint
   only, with `run-runtime.sh`/`start_docker.sh` restricted to legacy expert
   paths and the fixed key excluded from any packaging path. Write boundary:
   declaration module + oracle tests + receipt; source only if S1–S3 land first.

Priority order: S2 first (closes the composed-gap named in §2, resolves no live
risk by itself but organizes existing PASS_SCOPED rows), then S1, then S3, then
S4. ND-09 is not a slice: it stays deferred as a reviewer/end-to-end unit per
CURRENT-STATUS (2026-12-09).

## 4. Explicit HOLD list (never equate fixture evidence with these)

- **Live server provisioning / direct-SSH native install** — ND-06 gate: actual
  authorised native Linux server, remote browser, client routing, reboot. No
  fixture or Windows-local evidence substitutes; prior exact native APT/systemd
  evidence carries only where valid.
- **Image-level `docker build`/`run` qualification** — ND-03 image gate out of
  authority (CURRENT-STATUS 809–816); compose/Dockerfile artifacts remain
  candidates, not a supported release path.
- **Bash execution of `docker/run-runtime.sh`** — verified by structural parsing
  only (L20 residual); no execution, no modification of its legacy behavior.
- **Live VPN operation** — no tunnel start, no real traffic, DNS or firewall
  coexistence observation (ND-05 gates); no silent bypass or SSH-loss testing.
- **Actual browser and host-reboot journey** — ND-04 flags remain hardcoded
  False / PENDING_AUTHORIZATION.
- **Credential/key work** — `scripts/start_docker.sh` literal key treated as
  exposed; value never repeated in receipts or logs; rotation and usage history
  require separate authority; the fixed key is never reused or packaged. New
  code paths (bootstrap.py) use private instance state only.
- **Release, merge to main, production deploy** — all HOLD; documentation index
  updates on the default branch require separate G16-scope authorization; this
  receipt is a feature-branch documentation increment only.
- **ND-09 closure** — deferred reviewer/end-to-end unit; no fixture-only seam,
  no inference-based certification or human acceptance.

## Replay scope and holds

Replay: none — documentation-only explore lane; no code, tests or state touched.
Read population: DEPLOYMENT-SPECIFICATION.md (§0, ND table lines 106–124),
CURRENT-STATUS.md (per-ND landing entries, L20 residual, ND-09 deferral),
DEVELOPMENT-UNITS.md (current decomposition rows DEP-*/FA-*/E2E), landed ND
receipts, docker/, scripts/ inventory, src/nexus/management (bootstrap.py,
service_assets). Holds: all §4 items; single-agent work — no independent review
claimed; ND-09 deferred, not scheduled. Next frontier: author selection among
S1–S4 write boundaries, or continued independent work elsewhere while any slice
scope is held.
