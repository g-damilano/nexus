# Nexus V5-integrated

**2026-12-09/10 - ND-10, ND-07 and ND-04 fixture seams landed; L03 requalification held-with-refreshed-pins:** [ND-10 checkpoint `4f45a28d`](https://github.com/g-damilano/nexus/tree/4f45a28d6ac682aa53e8662d9bd08b8ae4c846bc), [receipt](https://github.com/g-damilano/nexus/blob/4f45a28d6ac682aa53e8662d9bd08b8ae4c846bc/docs/web-control-centre/nd-10-bounded-log-access-seam-20261209.md) — grant-gated bounded redacted log-query seam over injected records, 45 frozen oracle tests exit 0; D02 stays HOLD (no HTTP wiring, no real log-source qualification). [ND-07 checkpoint `b0d96aa4`](https://github.com/g-damilano/nexus/tree/b0d96aa4ba722c1b868cdbe5059621949edf5f58), [receipt](https://github.com/g-damilano/nexus/blob/b0d96aa4ba722c1b868cdbe5059621949edf5f58/docs/web-control-centre/nd-07-role-boundary-fixture-slice-20261209.md) — fail-closed Admin/User capability projection with fixed vocabulary and no cross-subject leakage, 31 oracle tests exit 0; flow-level task-flow comparison deferred to qualified runs. [ND-04 checkpoint `9f92b14b`](https://github.com/g-damilano/nexus/tree/9f92b14b36eb436982dac154d433aca5ce6dd880), [receipt](https://github.com/g-damilano/nexus/blob/9f92b14b36eb436982dac154d433aca5ce6dd880/docs/web-control-centre/nd-04-local-journey-fixture-slice-20261209.md) — `nexus.local-journey/1` loopback-qualified no-gate vs remote gated projection with Simple/Expert disclosure eligibility; integrator replay 30 + 33 sibling = 63 passed exit 0; a review-found raw-echo defect was fixed inside the module before landing. [L03 requalification checkpoint `b6b18a92`](https://github.com/g-damilano/nexus/tree/b6b18a92a8be20395eac16fce7a38ae8f05c182a), [receipt](https://github.com/g-damilano/nexus/blob/b6b18a92a8be20395eac16fce7a38ae8f05c182a/docs/web-control-centre/ux-l03-requalification-20261209.md) — batch-import replay at pinned HEAD found pre-existing stale pins (5 failed / 170 passed, byte-identical across 5 runs, finding not regression); U01–U08 installed-app/browser cases NOT_REPLAYABLE_AT_HEAD without an authorized running target; disposition HOLD with refreshed pins. ND-09 reassessed and deferred (reviewer unit, dependencies authority-held). All authority flags hardcoded False; live-host gates stay PENDING AUTHORIZATION. No runtime, deployment or VPN change. README-only discovery; no runtime main merge or release.

**2026-12-09 - ND-05 routing-scope interoperability fixture seam:** [checkpoint `0b5da5a8`](https://github.com/g-damilano/nexus/tree/0b5da5a8fa833f9bb007672d0d5e9c9f24e96f79), [receipt](https://github.com/g-damilano/nexus/blob/0b5da5a8fa833f9bb007672d0d5e9c9f24e96f79/docs/web-control-centre/nd-05-routing-scope-fixture-slice-20261209.md). Pure fail-closed `scripts/` projection (`nexus.routing-scope/1`): routing-scope adapter choices, conflict detection on the ND-02 vocabulary, and the mandated four-design comparison (NO_CHANGE, selected-app proxy, supported system proxy, only-if-needed wider adapter) on matched fixture workloads; fixed-vocabulary sanitization, all authority flags hardcoded False. Integrator replay: 33 passed + 46 sibling, exit 0, offline guard empty. ND-05 live traffic/DNS/negative-exposure gates stay PENDING AUTHORIZATION. Lean-tracking directive now in force; README-only discovery, no runtime main merge.

**2026-12-09 - ND-08 login-free sanitized status projection fixture seam:** [checkpoint `46f4e535`](https://github.com/g-damilano/nexus/tree/46f4e53514a876798f675ddd385faae823eb2746), [receipt](https://github.com/g-damilano/nexus/blob/46f4e53514a876798f675ddd385faae823eb2746/docs/web-control-centre/nd-08-status-projection-fixture-slice-20261209.md). Pure `scripts/` module projects caller-supplied structured observations into the DEPLOYMENT-SPECIFICATION §0.6 bounded public status contract under frozen `nexus.status-projection/1`: five overall states (operational/degraded/outage/maintenance/unknown), coarse components (management, routing_ingress, routing_egress, conditional dns), observed/unavailable/stale evidence per component, sanitization by fixed vocabulary only (hostile canaries — IPs, hostnames, profile names, client identifiers, credentials, raw logs — never echoed), fail-closed defaults, all seven authority flags hardcoded False, no live status page or browser journey. ND-08 delivery-design comparison executed fixture-only across seven identical seeded faults: same-process endpoint vs separate minimal responder diverge exactly on management_down and total_outage (unknown/not-answerable vs outage/answerable); independent monitor considered-but-deferred; earliest cause is delivery-path dependence on the management process itself. Independent integrator replay at the supported interpreter (Python 3.12.10, pytest 9.2.0): 31 new + 44 sibling smoke = **75 passed, exit 0**, offline guard empty. Developer's first run had three failures from one fixture-layer cause (refusal reason-key vs message-value), disclosed in the receipt; oracle and module semantics unchanged. Fixture evidence only: logged-out access, real seeded faults, measured detection/recovery time, configured reachability and server integration stay PENDING AUTHORIZATION. Exact remote head and blob readbacks verified (`6f316088…`/`9328f823…`/`11b5d959…`); feature status record `41a1bc8e`. L5 applied-revision write boundary and L6 register reconciliation remain in flight. No runtime, deployment or VPN change. README-only discovery; no runtime main merge or release.

**2026-12-09 - ND-06 fixture-only native transaction seam:** [checkpoint `7219c404`](https://github.com/g-damilano/nexus/tree/7219c404b0b91e7ee55b26f416d56b03fdf3a32a), [receipt](https://github.com/g-damilano/nexus/blob/7219c404b0b91e7ee55b26f416d56b03fdf3a32a/docs/web-control-centre/native-transaction-fixture-slice-20261209.md). Pure `scripts/` module maps native Debian/systemd fixture observations to per-phase OK/CONFLICT/UNKNOWN/BLOCKED results under the frozen `nexus.deployment-lifecycle/1` contract imported from `70b4083d`, never duplicated; container-shaped observations rejected (`container_target_not_native`), no Docker substitution, all seven authority flags hardcoded False, no observed-value echo, fail-closed defaults and `host_qualification=PENDING_AUTHORIZATION`. 44-test oracle plus 50 sibling smoke = 94 passed, exit 0, independently replayed by the integrator at the supported interpreter (Python 3.12.10, pytest 9.2.0); offline guard empty. Single-agent slice plus integrator replay; no independent-agent review claimed. One fixture-layer correction during developer replay disclosed in the receipt; oracle and module unchanged. Fixture evidence only: actual native-server qualification (real APT/systemd install, remote browser, client routing, reboot) stays PENDING AUTHORIZATION; G06/G08/G09/G13/G14 unqualified on real hosts. Exact remote head and blob readbacks verified (`d11391c1…`/`11f97e15…`/`d8cb8ef3…`); feature status record `5f4e725a`. L5 applied-revision write boundary and L6 register reconciliation remain in flight. No runtime, deployment or VPN change. README-only discovery; no runtime main merge or release.

**2026-12-09 - Regression receipt and provider read-seam landings:** [receipt checkpoint `7db0bdbe`](https://github.com/g-damilano/nexus/tree/7db0bdbe90e76a4e5e1526308e9e2da290c1464e), [regression receipt](https://github.com/g-damilano/nexus/blob/7db0bdbe90e76a4e5e1526308e9e2da290c1464e/docs/web-control-centre/regression-verification-20261209-v1.md), [read-seam checkpoint `74278053`](https://github.com/g-damilano/nexus/tree/74278053707df3c581f4386ae14533a5a7c4eb73), [read-seam receipt](https://github.com/g-damilano/nexus/blob/74278053707df3c581f4386ae14533a5a7c4eb73/docs/web-control-centre/provider-library-read-seam-v1.md). L3 replays all four registry populations PASS at `d7825bd4`; full suite `9 failed, 3249 passed, 5 skipped, 4 deselected` — all nine reproduce at parent `69b1cec1` (8 content-pin drift, 1 harness-gated), none attributable to the landing; the full-suite obligation stays NOT_RUN-as-PASS. A pre-publication integrator correction to a stale cleanup line was appended and disclosed in the landing commit, not silently rewritten. L2 authenticated `GET /api/provider-library` catalogue read over `ProviderLibrary.catalogue()` with fail-closed `collection_unavailable_or_changed` mapping, 64 KB index cap and no config/state writes; both `server.py` mirrors byte-equal at blob `74fef880…`. Independent integrator replay at the supported interpreter: new file 8/8 and seven-file population 316/316 passed, exit 0, offline guard empty in both runs. Exact remote head and all blob readbacks verified; feature status record `241396c7`. No runtime, deployment or VPN change. README-only discovery; no runtime main merge or release.

**2026-12-09 - ND-03 deployment lifecycle contract seam:** [checkpoint `70b4083d`](https://github.com/g-damilano/nexus/tree/70b4083d0620f8a8e84aea5a324b4c1f17d82c4e), [lifecycle declaration, evaluator and recorded deviations](https://github.com/g-damilano/nexus/blob/70b4083d0620f8a8e84aea5a324b4c1f17d82c4e/docs/web-control-centre/deployment-lifecycle-v1.md). Pure `scripts/` module consuming the frozen ND-01 `deployment_profile_contract()` with no resolver duplication: contract `nexus.deployment-lifecycle/1`, eight ordered phases, deterministic OK/CONFLICT/UNKNOWN/BLOCKED mapping over structured fixture observations, fail-closed BLOCKED default, all seven auth/readiness flags hardcoded False, no secret echo, local-manual/container vs local-installer comparison clause. 50 new fixture tests plus 95 sibling (49 preflight/46 topology) and 15 baseline — 160 combined, all exit 0, independently replayed at commit time; one real first-run test defect corrected without weakening the oracle. Placed outside runtime/mirror surface so no mirror-equality obligation attaches. ND-06 native target-side transaction implementation may now be delegated from this interface; no installer, adapter, host transaction, Docker, network or filesystem write. All three blobs (`035a567c…`/`09224f00…`/`1a61cc1c…`) verified by exact remote readback; feature status record `eaecd4bb`. No runtime, deployment or VPN change. README-only discovery; no runtime main merge or release.

**2026-12-09 - ND-02 management topology/interop preflight seam:** [checkpoint `57633c21`](https://github.com/g-damilano/nexus/tree/57633c2111268da0c410ba53aa6a2a42ebd264b6), [receipt](https://github.com/g-damilano/nexus/blob/57633c2111268da0c410ba53aa6a2a42ebd264b6/docs/web-control-centre/deployment-topology-preflight-v1.md). Read-only declaration and pure deterministic evaluator over the three ND-01 deployment pairs: required inventory domains (ports incl. 8766, DNS/Pi-hole, firewall backend, default route, systemd/Docker, VPN workloads, protected paths) and conflict detection (occupied port, tunnel contention, shadowed DNS, unknown firewall, absent systemd/Docker, ambiguous route, subnet overlap). 46 new tests pass with the 49-test seam and 15-test baseline green; all readiness flags denied, no secrets echoed, inputs immutable. G06/G08/G09 remain product-acceptance HOLD; actual-host inspection PENDING AUTHORIZATION. Feature tip `7439b31c` records exact remote commit and blob readback at that checkpoint. No runtime, deployment or VPN change. README-only discovery; no runtime main merge or release.

**2026-12-06 - Provider-specific Settings sample gate (synthetic only):** [checkpoint `d7825bd4`](https://github.com/g-damilano/nexus/tree/d7825bd44628cbfc2007ea23c5a3aac7f7f0bea9), [source, replay and retained stops](https://github.com/g-damilano/nexus/blob/d7825bd44628cbfc2007ea23c5a3aac7f7f0bea9/docs/web-control-centre/provider-setup-state-v1.md). Separate provider drafts, library versions and setup states; protected API, encrypted transient credentials, current successful sample proof before explicit continuation, cancellation and cleanup holds. Default catalogue empty/verifier unavailable; no live adapter. 311 combined tests pass, separate 55 library tests pass, and all 17 actual headless source-candidate browser checks pass after bounded keyboard-focus diagnosis. Independent source/evidence review accepted; no independent execution or human acceptance. Durable provider accounts, downloads/updates, real verification/full setup, PIA rights/data compatibility and wheel/installed qualification remain open. All 29 changed paths verified by exact GitHub readback. No deployment, administrator/session change, VPN operation, release or runtime main merge. README-only discovery.

**2026-12-06 - Owned provider-library safety foundation; PIA data held:** [checkpoint `69b1cec1`](https://github.com/g-damilano/nexus/tree/69b1cec123c3e75c275ad788cee4259834e06faa), [implementation, setup contract and retained failures](https://github.com/g-damilano/nexus/blob/69b1cec123c3e75c275ad788cee4259834e06faa/docs/web-control-centre/provider-libraries-v1.md). Generic OpenVPN curator, bounded hash/version reader and data-only archive producer, with synthetic fixtures and independent static code-only acceptance. 50 final owned-library checks pass with exit0 and empty offline guards; earlier inventory results carried separately. Copied PIA profiles are NOT published: redistribution basis is unresolved and 35 legacy CRLs failed strict parsing. Public catalogue deliberately empty; private snapshot preserved. Application-wheel build remains held at missing build backend. Settings multi-provider credentials, sample-login-before-full-setup, library downloads and automatic updates remain unimplemented. 19 owned-code/documentation paths verified by exact remote readback; no installed auth/state, runtime, VPN or release changes. README-only discovery.

**2026-12-06 - ND-01 deployment profiles and authority reconciled:** [checkpoint `06234cc0`](https://github.com/g-damilano/nexus/tree/06234cc02b7175b4a85a9b06b5b66527e090af59), [profile, ownership, trust and routing contract](https://github.com/g-damilano/nexus/blob/06234cc02b7175b4a85a9b06b5b66527e090af59/docs/web-control-centre/deployment-profiles-v1.md). Pure resolver in the existing preflight seam separates local Docker from direct/SSH native systemd; Docker is not a server prerequisite. Current protected authentication is unchanged; local no-login, server roles/status and wider routing remain qualification targets, not enabled modes. 60 baseline and 77 after scoped tests pass with captured native exit0 and empty offline guards; independent static contract review accepted. Eight changed feature blobs verified by exact remote readback. No runtime, installed state, networking or VPN change. Next ND-02: bounded read-only topology/DNS/firewall inventory. Installed/profile, native-method, human/full-product and integrated G17 holds remain. README-only discovery; no runtime main merge or release.

**2026-12-06 - Browser-first administrator setup and visible Settings:** [checkpoint `a836b293`](https://github.com/g-damilano/nexus/tree/a836b29364ca67574a89ce45e4aa927334f19546), [implementation, retained failures and independent review](https://github.com/g-damilano/nexus/blob/a836b29364ca67574a89ce45e4aa927334f19546/docs/web-control-centre/admin-password-v1.md). Authorised installation-owner password creation/confirmation in the browser; no anonymous takeover or existing administrator reset. Settings reuses real manual VPN profile import, encrypted endpoint accounts and session revocation while preserving Control/Service status. 172 passing affected tests/1 skip and empty offline guards; native process exit not captured by the warning-stream wrapper. Frozen isolated headless fresh-owner creation, Cancel, password/Remember/logout/restart and Settings task/focus replay passes at desktop/narrow sizes. New source not deployed; installed password and sessions untouched. Automatic provider retrieval awaits identified vendor. Both newer local-Docker/direct-native-server author commits preserved; 30 changed feature blobs verified by exact remote readback. Operator-local browser artifact custody, installed lifecycle/accessibility/human/live and integrated G17 holds remain. README-only discovery; no runtime main merge or release.

**2026-12-06 — Corrected principal deployment routes: local Docker and direct native server:** [verified requirements checkpoint `3b30d6b5`](https://github.com/g-damilano/nexus/commit/3b30d6b542653d2b5d0322bc4cae949f700651fd), [current blueprint and ND-01–09](https://github.com/g-damilano/nexus/blob/3b30d6b542653d2b5d0322bc4cae949f700651fd/docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md#0-local-docker-and-direct-server-deployment-access-and-interoperability--author-refinement-2026-12-06), [HORE candidate input packets](https://github.com/g-damilano/nexus/blob/3b30d6b542653d2b5d0322bc4cae949f700651fd/docs/web-control-centre/deployment-outcome-contracts-v2.json). Local Docker starts automatically, opens the local UI and routes verified in-scope connections; direct native server uses one target command by shell/SSH and existing Debian/systemd capability, without a Docker prerequisite. Shared lifecycle and engine, distinct adapters. Preserve Pi-hole/DNS/firewall/VPN/workload compatibility, local Simple/Expert without routine login, server Admin/User with per-user routing and ungated sanitized status. Existing installed admin-only test milestone preserved. Eight feature documentation blobs exact-readback verified; HORE R08 source-informed candidate inputs, compiler NOT_RUN. No implementation, live deployment, migration, runtime merge or new acceptance claimed. README-only discovery.

**2026-12-06 — Historical deployment interpretation (superseded: direct server is native, not mandatory Docker):** [requirements checkpoint `ec8345ed`](https://github.com/g-damilano/nexus/commit/ec8345ed3f92d8c60f13279306e9db6f87376298), [current deployment blueprint and additional units ND-01–09](https://github.com/g-damilano/nexus/blob/ec8345ed3f92d8c60f13279306e9db6f87376298/docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md#0-docker-first-deployment-access-and-interoperability--author-refinement-2026-12-06). Local Docker and server Docker (direct/SSH), automatic startup and actual selected traffic routing; Pi-hole/DNS/VPN/firewall and existing-workload compatibility. Trusted single-owner loopback local Simple/Expert without routine login; server authenticated Admin/User with per-user preferences and mandatory login-free sanitized status. Preserve native installation and existing admin-only interface milestone; no live migration. HORE R08 source-informed outcome contract and v0.3 role/gate obligations; candidate design, not native HORE execution. Seven feature documentation blobs verified by exact commit readback. New units NOT_RUN; no runtime changes, production merge, deployment or release. README-only discovery.

**2026-12-06 — Admin-only password candidate for first interface testing:** [checkpoint `d1f6719f`](https://github.com/g-damilano/nexus/tree/d1f6719f2aa46da82ced68ea17d72c71444b1fba), [source, rendered evidence and independent review](https://github.com/g-damilano/nexus/blob/d1f6719f2aa46da82ced68ea17d72c71444b1fba/docs/web-control-centre/admin-password-v1.md). Set-once admin password, opt-in remembered devices, restart-persistent sessions, logout/revocation and exceptional local recovery. No-downgrade marker, bounded cancellation-safe hashing and locked create-only setup.143 scoped passes/1 skip plus108 separate contracts; frozen headless actual DOM login/storage/logout/management restart and native96-file prerequisites pass. Earlier source/fixture/transition holds preserved. Real private password confirmation and installed transition remain pending at this checkpoint. Google/Apple, User roles/elevation, personalised routing,2FA and HTTPS implementation deferred until after first functional-interface testing. README-only discovery; no runtime main merge or release.

**2026-12-06 — Everyday authentication direction:** [requirements checkpoint `fff95646`](https://github.com/g-damilano/nexus/blob/fff95646fb929b931c20f93c2210cce493485a76/docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md#everyday-authentication--scope-clarification-2026-12-06). Google/Apple sign-in is the preferred direction; application 2FA is optional and a later feature, not a prerequisite for ordinary login or LAN access. Authorized-administrator identity, local fallback and provider/HTTPS callback design remain open. Requirements only: no provider registration, authentication implementation, runtime test or installed-server change. README-only discovery.

**2026-12-06 — Explicit LAN HTTP activated; HTTPS scoped/deferred:** [checkpoint `83d78e8a`](https://github.com/g-damilano/nexus/tree/83d78e8a3162b024313242d443c8e34a6608b97c), [source, actual results and independent review](https://github.com/g-damilano/nexus/blob/83d78e8a3162b024313242d443c8e34a6608b97c/docs/web-control-centre/lan-access-v1.md). Author explicitly accepted plaintext LAN exposure. Exact private-interface/client-CIDR mode retains default loopback, authentication and Host/Origin/CSRF checks. Actual nonroot native activation plus one narrow UFW rule;42 previous rules unchanged. Eleven direct LAN HTTP cases pass, protected configuration401. Final95 application files/launcher, critical state, original dpkg and unrelated workloads preserved.81 source passes/1 skip plus separate42 security/entry passes. Earlier adapter/recovery holds and timeout preserved; authenticated browser handoff, HTTPS, lifecycle/reboot/live and broader product acceptance remain open. Optional HTTPS certificate/trust/renewal requirements recorded, deployment deferred. README-only discovery; no runtime main merge or public release.

**2026-12-06 — Authorized native installation passes; browser handoff HOLD:** [checkpoint `e62a5b42`](https://github.com/g-damilano/nexus/tree/e62a5b424678c793ea1bc98eae73bcb4043a627f), [installation receipt and independent review](https://github.com/g-damilano/nexus/blob/e62a5b424678c793ea1bc98eae73bcb4043a627f/docs/web-control-centre/native-server-install-v1.md). Verified reversible retirement preserves legacy data. Real Debian13 APT/systemd installation passes after parent-directory packaging repair: enabled nonroot management, owned loopback8766 readiness/401 and exact95 installed files. All38 prior running service PIDs and stable workload observations across61 containers unchanged;11 preexisting unstable records retained separately. Final38 scoped checks pass. Two actual browser attempts stop before login submission; authenticated access/operator handoff remains HOLD and retries stop. SSH tunnel retained; no live VPN, public release, rollback qualification or runtime main merge. Historical Docker HOLD remains separate. README-only discovery.

**2026-12-06 ? Direct-server one-command package candidate; installation HOLD:** [checkpoint `ce4f3aed`](https://github.com/g-damilano/nexus/tree/ce4f3aed33c461112d6290c8ff9dfe23d9f618c5), [source, exact package provenance, tests and retained holds](https://github.com/g-damilano/nexus/blob/ce4f3aed33c461112d6290c8ff9dfe23d9f618c5/docs/web-control-centre/direct-server-command-v1.md). Native Debian12 amd64 first-install .deb producer and systemd adapter reuse retained95 wheel/state; no separate deployment wizard. 37 baseline/22 new offline checks pass; isolated-Python offline install, override refusal, private state and owned-listener health checks implemented. Not a supported or released installer: initial Docker bind failed; one accepted COPY-only transport preserved base/config, then proof exited1 at package prerequisites before app startup. Earliest cause UNKNOWN; no further harness retry, no apt/systemd-host or installed-payload PASS. Stopped isolated container, no ports/host/VPN changes. Independent source/HOLD custody accepted, not native consumer acceptance. Actual authorized Debian12 systemd target, lifecycle/update/rollback, acquisition/trust and full product gates remain open. README-only discovery; no runtime main merge, live provisioning or release.

**2026-12-06 ? Protected-access recovery and actual browser sign-in:** [checkpoint `5dba81a7`](https://github.com/g-damilano/nexus/tree/5dba81a7d985eea54761879da3d9136f5b2020b4), [source, retained failure, actual replay and independent review](https://github.com/g-damilano/nexus/blob/5dba81a7d985eea54761879da3d9136f5b2020b4/docs/web-control-centre/first-access-recovery-v1.md). Creator reopens protected access for the same frozen instance after cancel or timeout, with fresh authority/source/boot/health checks and no restart/reissue. Actual GUI cancel/reopen/60.17s idle/reopen, same boot, real browser form login plus five GET200, protected401 and authenticated Stop/final stopped pass. No engine/image/routing/auth-policy change or VPN action. Initial dead end and harness import HOLD retained; independent static evidence accepted. Normal WSH automated creation, native accessibility/zoom, signed acquisition, direct-server installation and full product/native/human/live acceptance remain open. Next priority: one target-server command installs/starts/verifies Nexus then points to the protected running web interface; no separate deployment wizard. README-only discovery; no runtime main merge, live provisioning or release.

**2026-12-05 ? GUI95 graphical current-image creation works through protected dialog:** [checkpoint `03b336b9`](https://github.com/g-damilano/nexus/tree/03b336b92ddf0c3fddf5bc57557250252348581d), [source, actual Form capture, preserved failures and independent review](https://github.com/g-damilano/nexus/blob/03b336b92ddf0c3fddf5bc57557250252348581d/docs/web-control-centre/graphical95-integrated-v1.md). Advanced current95/explicit-subnet selection is frozen, reviewed and bound through canonical preflight, fresh creation and authenticated verification; legacy defaults retained. Actual source-free Form Check/consent/Create/cold Verify/protected-dialog cancel passes, with exact image/subnet, protected401, released child custody and authenticated Stop/final stopped. Fixed the real cold-verifier event-buffer failure and retained NTFS gate; no image rebuild or engine change. No Read/Reveal/browser/login/VPN action; function-entry qualification is not WSH/shortcut launch, signed installation or full protected browser handoff. Viewer, manual token burden, normal acquisition, native/human, zoom/accessibility/security and end-to-end acceptance remain open. One combined delivery batch; README-only discovery, no runtime main merge or release.

**2026-12-05 — DEP-REC-INCOMPLETE installed recovery fail-closed:** [checkpoint `d08d33fe`](https://github.com/g-damilano/nexus/tree/d08d33feddad3a2d5e14655d05567f8320f99480), [installed refusals, preserved review hold and independent evidence](https://github.com/g-damilano/nexus/blob/d08d33feddad3a2d5e14655d05567f8320f99480/docs/web-control-centre/recovery-incomplete-v1.md). Reuse exact retained95 installation/wheel without application or image rebuild. Three actual installed CLI-function refusals preserve marked critical state/token metadata and refuse marked-source recreation, with exact diagnostics, native lock release and no listener or token read. Two affected source tests and22 exact-guard controls pass; initial process/write-accounting HOLD and cold-import hold retained, independently reassessed and repaired. No app/engine/default change, desktop, Docker, HTTP, VPN, old-instance operation or automatic resume. Not actual power-loss/restore success, console registration, normal installation or whole-product acceptance; protected handoff/viewer/native/human/security/accessibility/end-to-end holds remain. README-only index; no runtime main merge or release.

**2026-12-05 — FA-BOOT incomplete-distribution error containment:** [checkpoint `70f0fbb6`](https://github.com/g-damilano/nexus/tree/70f0fbb6ce38c68009cd8fdceec3cb75efdb7ae8), [baseline disclosure, fixed failures and independent review](https://github.com/g-damilano/nexus/blob/70f0fbb6ce38c68009cd8fdceec3cb75efdb7ae8/docs/web-control-centre/first-access-bootstrap-v1.md). Creator now catches manager/core bootstrap failure before any creator action, returning fixed actionable JSON instead of raw PowerShell error paths/stacks. 25 Python contracts and23 synthetic MAC/schema controls pass; two baseline raw-error cases reproduced and eight candidate full-CLI incomplete-bootstrap refusals pass with empty stderr/canary absent/new paths absent. No usable manager/core pair, Docker, authority, shortcut, desktop, token, browser or VPN execution in these actual cases. Not a sandbox, stream scrubber or artifact authenticity proof; protected handoff, publisher trust, viewer, native/human and final integrated security/accessibility/end-to-end gates remain open. README-only index; no runtime main merge or release.

**2026-12-05 — FA-ISSUE95 actual source-free capsule and entry issuance:** [checkpoint `6c16bd1d`](https://github.com/g-damilano/nexus/tree/6c16bd1d9507d070dbb1bb22a24c5c55e57fb476), [consumer readback, actual installed evidence and independent review](https://github.com/g-damilano/nexus/blob/6c16bd1d9507d070dbb1bb22a24c5c55e57fb476/docs/web-control-centre/first-access95-issuance-v1.md). Creator verifies its emitted capsule with the real consumer and live ownership before publishing the bundle-local shortcut. 25 source contracts and29 native controls (including23 legacy) pass; actual full source-free fresh95 creator issues authenticated ownership/capsule and saved entry. Exact source/network bindings, private runtime ACLs, shortcut metadata, health/protected401 and authenticated Stop/final stopped verified. No shortcut/WSH launch, desktop initialization, token read, login, browser, image rebuild, VPN or old-resource operation. Entry execution, permitted desktop context, protected browser handoff, normal installation, publisher trust, viewer and native/human/full security/accessibility/end-to-end acceptance remain open. README-only index; no runtime main merge or release.

**2026-12-05 — FA-CHECK non-creating first-access bundle prerequisites:** [checkpoint `4717d563`](https://github.com/g-damilano/nexus/tree/4717d56378a5d6df78d65d10f3015bdc39e3151c), [source-free entry qualification and independent review](https://github.com/g-damilano/nexus/blob/4717d56378a5d6df78d65d10f3015bdc39e3151c/docs/web-control-centre/first-access-preflight-v1.md). Optional preflight checks fresh bundle destination and complete eight-file distribution, then reuses canonical Docker readiness; approved copying checks sources before bundle writes. 25 Python contracts,23 prerequisite controls,23 legacy image/attestation controls and six real source-free entry cases pass. Readiness reserves nothing and grants no creation or protected-access authority. No valid positive creator, ownership/capsule/shortcut/token/browser/desktop/VPN operation, image rebuild or old-resource change. Desktop gate, viewer, ordinary installation/protected handoff, publisher trust, Linux-server and native/human/full security/accessibility/end-to-end acceptance remain open. README-only index; no runtime main merge or release.

**2026-12-05 — OWN-NET95 explicit subnet and actual95 management ownership:** [checkpoint `68d9c169`](https://github.com/g-damilano/nexus/tree/68d9c16949205663f6d598f04d6a724771d2e9fa), [source, offline regressions, actual issuance and independent review](https://github.com/g-damilano/nexus/blob/68d9c16949205663f6d598f04d6a724771d2e9fa/docs/web-control-centre/owned-subnet-v1.md). Canonical optional private /28 allocation reused by direct owned launch and Compose; legacy default and authenticated provenance preserved. Fresh actual95 management ownership issued/read back, exact subnet binding, health, protected401 and authenticated Stop/final stopped pass. 71 source plus5 ownership contracts and41/35/44/70 scoped native controls pass; independent source/recipe/evidence review. No token read, login, desktop, first-access capsule/creator, VPN, resource adoption/deletion, daemon pool change or image rebuild. Ordinary protected installation/handoff, permitted desktop context, publisher trust, native/human/security/accessibility and end-to-end service remain open. README-only index; no runtime main merge or release.

**2026-12-05 — FA-IMG95 explicit current-image first-access creation compatibility:** [checkpoint `01e1e2e3`](https://github.com/g-damilano/nexus/tree/01e1e2e3161b9f1bb5c17edfb4eb0b32b1c5f1b9), [source, attestation/refusal checks and independent review](https://github.com/g-damilano/nexus/blob/01e1e2e3161b9f1bb5c17edfb4eb0b32b1c5f1b9/docs/web-control-centre/first-access95-binding-v1.md). Optional exact95 image choice preserves033 default and existing authenticated ownership/capsule protocol. Source25, synthetic real-MAC/schema23 (independently replayed) and three real early-refusal entrypoints pass. No Docker, positive creator, actual95 authority issuance, shortcut, desktop, token, VPN or old-resource operation. No signing/schema/gate weakening, existing-instance adoption or silent GUI retarget. Positive installed95 first access still needs network-allocation and actual permitted desktop prerequisites; normal installation, publisher trust, native/human/full security and end-to-end service remain open. README-only discovery; no runtime main merge or release.

**2026-12-05 — DEP-CHECK canonical source-free prerequisite review:** [checkpoint `1fb379e7`](https://github.com/g-damilano/nexus/tree/1fb379e7e5068088b7871b352fa2b9da31883fbd), [source/actual CLI cases, shared-path health qualification and independent review](https://github.com/g-damilano/nexus/blob/1fb379e7e5068088b7871b352fa2b9da31883fbd/docs/web-control-centre/installation-preflight-v1.md). Optional check-before-consent reports fixed actionable phase blockers using the same canonical checks as actual creation. Readiness grants no launch authority/reservation; no token access, browser or infrastructure changes. Three real CLI outcomes and one fresh95 health/protected-boundary/final-Stop journey qualify the changed composition without repeating closed authentication/persistence cases. No image rebuild, VPN or held desktop/viewer workaround; exact resources retained. Normal installation/protected handoff, publisher trust, native/human/full security-accessibility and end-to-end service remain open. README-only discovery; no runtime main merge or release.

**2026-12-05 — DEP-START95 exact image binding and fresh management startup:** [checkpoint `8b8ad40c`](https://github.com/g-damilano/nexus/tree/8b8ad40c2e7bbab8dc4a6e1709eb185a14639d0b), [source/refusals, actual startup journey and independent review](https://github.com/g-damilano/nexus/blob/8b8ad40c2e7bbab8dc4a6e1709eb185a14639d0b/docs/web-control-centre/image95-startup-v1.md). Canonical producer pairs the qualified95 wheel/image; launcher uses the actual qualified image ID and preserves older qualified paths. One fresh isolated derived18898 journey verifies authentication, nonempty persistence/decryption/mixed membership across restart and final Stop; no image rebuild or VPN. Independent source/recipe/evidence review is not a second live observation. Existing resources remain retained; no daemon/pool/prune/adoption. Ordinary installation/protected handoff, Linux-server deployment, publisher trust, viewer/desktop, native/human/full security-accessibility and end-to-end service remain open. README-only discovery; no runtime main merge or release.

**2026-12-05 — DEP-IMG95 offline installed-artifact qualification:** [checkpoint `d0273e3e`](https://github.com/g-damilano/nexus/tree/d0273e3e8160f2a34a987db03c6575ff2d66b85d), [build, installed evidence, retained preparation failures and independent review](https://github.com/g-damilano/nexus/blob/d0273e3e8160f2a34a987db03c6575ff2d66b85d/docs/web-control-centre/docker95-artifact-v1.md). One offline derivative from the exact retained95 wheel and existing local93 dependency base. Two fixed network-none/nonroot installed-code readers, not management startup: exact95 package/five entries, dependency population, wrapper bytes, Python, image Config and base layers verified. No wheel/dependency rebuild, registry pull, pool change, persistent state or VPN; stopped readers and image retained. Independent installed-evidence review is not a second live observation. Fresh management startup remains gated; ordinary installation/protected handoff, publisher trust, native/human/full security and end-to-end service remain open. README-only discovery; no runtime main merge or release.

**2026-12-05 — DEP-ART reusable qualified-wheel custody preflight:** [checkpoint `881761c8`](https://github.com/g-damilano/nexus/tree/881761c8bc56afafcd3985c31f4ab30cabf88f10), [source, retained counterexample, repair and independent review](https://github.com/g-damilano/nexus/blob/881761c8bc56afafcd3985c31f4ab30cabf88f10/docs/web-control-centre/compose-wheel-preflight-v1.md). Read-only producer API/CLI recognizes exact retained93/95 wheels; same-buffer hash/ZIP binding repairs an independently demonstrated snapshot defect. Source55 and actual retained-wheel CLI-main checks pass; existing93 generation preserved,95 paired with the old image refuses before output. No image allowlist relaxation, build, Docker launch, protected-token access or VPN. Next is the reviewed latest95 image prerequisite, not completed ordinary installation/protected first access. Publisher trust, viewer/desktop, full accessibility/security/native/human and end-to-end service remain open. README-only discovery; no runtime main merge or release.

**2026-12-05 — DEP-NET reviewed isolated subnet and derived startup PASS_SCOPED:** [checkpoint `710ffc59`](https://github.com/g-damilano/nexus/tree/710ffc59071a389827118699179aa5c241865c10), [source/native qualification, actual19-HTTP journey and independent evidence review](https://github.com/g-damilano/nexus/blob/710ffc59071a389827118699179aa5c241865c10/docs/web-control-centre/compose-subnet-capacity-v1.md). User-authorized opt-in private/28 allocation, reviewed against current Docker/host allocations, leaves defaults/core/manager/application unchanged. Actual derived18898 startup, nonempty state/decryption/auth preservation over restart and final exact-ID Stop passed; two Starts/two Stops, four private reads. No daemon/pool restart/change, retained-resource deletion/adoption, image build or VPN operation; old pool-exhaustion HOLD stays historical. Independent source/native and final driver/evidence accepted, not independent live replay. Normal install/protected handoff, latest-artifact integration, publisher trust, full accessibility/security/native/human and end-to-end service remain open. README-only discovery; no runtime main merge or release.

**2026-12-05 — DEP-PORT-H derived-bundle alternate-port Docker qualification:** [checkpoint `a6266a62`](https://github.com/g-damilano/nexus/tree/a6266a62e31a77cdd13e67e3b3275351733d4aee), [actual outcomes, retained preparation holds, recipe and independent reviews](https://github.com/g-damilano/nexus/blob/a6266a62e31a77cdd13e67e3b3275351733d4aee/docs/web-control-centre/compose-port-startup-v1.md). One bounded attempt using the derived source-free bundle and existing exact EF image/canonical93-member application; no image build/pull or VPN. Exact health/auth/persistence/cleanup outcomes and reached scope are in the receipt. Fixture lifecycle is not fabricated product ownership authority or retained-instance adoption. Ordinary installation/protected handoff, latest-artifact integration, publisher trust, full accessibility/security, native methodology and end-to-end service acceptance remain open. README-only discovery; no runtime main merge or release.

**2026-12-05 — DEP-PORT source-free explicit port-conflict recovery:** [checkpoint `9426ad56`](https://github.com/g-damilano/nexus/tree/9426ad56dab5672830cdeffb1781c7e642a54cea), [consumer preparation, native evidence, independent review and retained findings](https://github.com/g-damilano/nexus/blob/9426ad56dab5672830cdeffb1781c7e642a54cea/docs/web-control-centre/compose-port-recovery-v1.md). A bundled PowerShell command prepares one fresh derived Compose candidate at an explicitly chosen loopback port, without producer Python or manual JSON editing. Image, storage, resource names and container security are preserved; launch remains separately consented and rechecks availability. No Docker launch, token read, browser or VPN operation in preparation. Exact outcomes and scope are in the receipt. Ordinary installation/protected first access overall, publisher trust, full accessibility/security, native methodology and end-to-end service acceptance remain open. README-only discovery; no runtime main merge or release.

**2026-12-05 — DEP-REC-H installed recovery CLI loopback qualification:** [checkpoint `5bb18f4e`](https://github.com/g-damilano/nexus/tree/5bb18f4eac4dd5b8f3e1b49bc37b65d1e18c133e), [actual startup evidence, independent reviews and limitations](https://github.com/g-damilano/nexus/blob/5bb18f4eac4dd5b8f3e1b49bc37b65d1e18c133e/docs/web-control-centre/recovery-cli-http-v1.md). Fresh isolated source/destination using the existing repaired95-file artifact; real --recreate-from argument path and aiohttp startup, no VPN. Exact outcomes, retained failures and cleanup are in the receipt; independent evidence review is not independent live replay. No production change or artifact rebuild. Ordinary installation/protected handoff, Docker recovery, integrated accessibility/security, native authority and end-to-end live service acceptance remain open. README-only discovery; no runtime main merge, release or live VPN operation.

**2026-12-05 — DEP-REC offline canonical-state recreation PASS_SCOPED:** [checkpoint `14577811`](https://github.com/g-damilano/nexus/tree/145778115ac5e207b8ec99d7f634066a5c2cb0b3), [expert recovery contract, source/tests, repaired containment witness and installed evidence](https://github.com/g-damilano/nexus/blob/145778115ac5e207b8ec99d7f634066a5c2cb0b3/docs/web-control-centre/state-recreation-v1.md). Opt-in --recreate-from with explicit absent disjoint destination; stopped source and native locks, protected create-only critical copies and failed-copy startup marker. Identity/key/profile/ciphertext data preserved; one verified credential-key path rebound, corresponding revision digests change, fresh authentication and canonical account decryption qualified. Original lexical parent-traversal defect and unsafe candidate remain held; exact witness passes first after repair. Affected37 source and2 selected installed cases pass; independent source/evidence reviews retain their actual scope and wrapper discrepancy. New95-member offline artifact, other93 and five console entries unchanged. Ordinary default startup and legacy engine remain unchanged. Not Docker recreation, in-place overwrite, signed backup format, atomic/crash recovery, normal installer/GUI handoff or full service acceptance. Native/human/live and broader security/accessibility gates remain open. README-only discovery; no runtime merge or live VPN.

**2026-12-05 — SEC-H-HTTP installed loopback PASS_SCOPED:** [checkpoint `4941594c`](https://github.com/g-damilano/nexus/tree/4941594c84140067866c8fe916bf0f3b3d96ae16), [exact wire outcomes, preserved prerequisite/live prefixes and independent reviews](https://github.com/g-damilano/nexus/blob/4941594c84140067866c8fe916bf0f3b3d96ae16/docs/web-control-centre/security-header-http-v1.md). Reuses the exact94-member SEC-H artifact without rebuild, new defaults or runtime changes. One completed fresh journey passes32 HTTP checks: ten duplicate rejections, canonical login/nonempty seed/session/logout, critical six-file/decryption/member preservation and client/listener/native-lock cleanup. Independently driver/public-evidence-reviewed, not independently live-replayed. Distinct parser Host and middleware rejection evidence; qualifier transport/protocol corrections retain original unknown outcomes. Fresh synthetic state only, canonical API writes, no viewer/desktop workaround, Docker adoption or live VPN. The receipt's exact measured outcome and scope govern; this is not ordinary installation/handoff, browser/human or complete security acceptance. README-only discovery; no runtime merge.

**2026-12-05 — SEC-H ambiguous authority-header guard PASS_SCOPED:** [checkpoint `b801fcfc`](https://github.com/g-damilano/nexus/tree/b801fcfcab667c9bb95381f49cd96d33a4565945), [contract, retained baseline, independent review and installed qualification](https://github.com/g-damilano/nexus/blob/b801fcfcab667c9bb95381f49cd96d33a4565945/docs/web-control-centre/security-header-ambiguity-v1.md). Shared middleware rejects repeated Host/Origin/Sec-Fetch-Site/session/CSRF headers before login token consumption or handler mutation, including identical and mixed-case repeats. Original baseline15 failed/8 passed is retained; affected46 pass and installed5 pass with exact94-member closure, other93 and five entries unchanged. Independent adversarial source tests and installed evidence review remain separately scoped; not a real-wire parser, browser, ordinary installation/handoff or whole-product security acceptance. Single-valued/absent optional and unrelated repeated headers preserve existing behavior. No engine, credential persistence or UI/default changes. Deployment acquisition/recreation/recovery, broader security/accessibility, native/human/live and final product gates remain open. README-only index; no runtime merge or live VPN.

**2026-12-05 — Docker exact-image ownership binding and restart PASS_SCOPED:** [checkpoint `93980c2e`](https://github.com/g-damilano/nexus/tree/93980c2ee37b0d61de0a90d98d6ad2336edb4335), [integration, counterexample, independent reviews and actual owned restart](https://github.com/g-damilano/nexus/blob/93980c2ee37b0d61de0a90d98d6ad2336edb4335/docs/web-control-centre/docker-image-binding-integrated-20261205.md). Production native plan accepts exactly old033 and qualified DEP-B ef1bf image strings using ordinal equality. Independent NUL counterexample exposed the original culture-aware comparison; unchanged witness passes first after repair, then40 native cases pass independently. One fresh EF-image lab passes19 HTTP assertions,4 private nonroot reads,2 Starts/2 Stops; same owned container is confirmed stopped with volume/network retained. Critical state/key/ciphertext, account decryption, mixed membership, authority/identity and authentication rotation qualified. Live journey independently driver/evidence-reviewed, not independently daemon-replayed; adapter auth/persistence claims remain false. No retained-instance adoption, image acquisition/pull/build, recreation/update/rollback, ordinary handoff or live VPN claim. EF image is the93-member DEP-B artifact, not the newer94-member logging artifact. Ordinary installation/trust, native/security/accessibility/human/final product gates remain open. README-only discovery; no runtime merge.

**2026-12-05 — DEP-U-W / DEP-R-W Windows artifact compatibility PASS_SCOPED:** [checkpoint `091780cc`](https://github.com/g-damilano/nexus/tree/091780cc075f9cc48449c7463ef98e4285e6ce51), [one shared A-B-A state/backup/auth journey and retained prerequisite failures](https://github.com/g-damilano/nexus/blob/091780cc075f9cc48449c7463ef98e4285e6ce51/docs/web-control-centre/windows-update-rollback-receipt-v1.md). Pinned installed artifact revisions are switched across three successive expert management processes using one seed/state and a protected six-file critical backup. 28 real HTTP assertions pass; critical bytes, managed decryption, exact mixed membership, fresh authentication and cleanup survive both cuts. Backup stays unchanged; no restore performed. Both wheels report package0.1.0: this is hash-pinned artifact-revision compatibility, not a released semver upgrade, package installer transaction, migration or atomic rollback. Producer triplet independently driver/evidence-reviewed, not independently replayed. Original raw-byte/metadata/helper-lookup holds remain preserved. No build/reinstall, production/default changes, viewer/handoff mechanism or VPN operation. Docker binding work proceeds separately under the user's approved scope; actual Docker lifecycle and ordinary installation/trust/native/human/final acceptance remain distinct. README-only discovery; no runtime merge.

**2026-12-04 — DEP-P current-image ownership binding HOLD:** [checkpoint `b004acba`](https://github.com/g-damilano/nexus/tree/b004acba5fb64a0d5e35b3d6ad78ce8af4bdc2c3), [exact native prerequisite refusal and authority boundary](https://github.com/g-damilano/nexus/blob/b004acba5fb64a0d5e35b3d6ad78ce8af4bdc2c3/docs/web-control-centre/docker-restart-receipt-v1.md). Current raw owned core accepts only pinned image033746; requested DEP-B imageef1bf is qualified through a separate Compose startup wrapper, not this ownership entry. Native BLOCKED/image_not_qualified before any Docker CLI call; zero state changes, labs, HTTP requests or restart transitions. Daemon/image availability, storage/port and the full persistence/authentication suffix remain NOT_RUN. No guard change, alternative image/entry, signature rewrite, retained-instance adoption, retry or VPN operation. Separate explicit source/image-binding authorization is needed; prior DEP-B and old-image lifecycle scopes remain valid but do not close this gate. Independent driver/evidence review is not an independent native/Docker replay. Ordinary installation/handoff, publisher trust, Docker recreation/update/rollback, native/human/live and final whole-product gates remain open. README-only discovery; no runtime merge.

**2026-12-04 — LOG-E bounded authenticated runtime-log export PASS_SCOPED:** [checkpoint `0787338c`](https://github.com/g-damilano/nexus/tree/0787338cbf8d4950a1b01e1864c69f1e785d3512), [contract, source/installed qualification and independent review](https://github.com/g-damilano/nexus/blob/0787338cbf8d4950a1b01e1864c69f1e785d3512/docs/web-control-centre/runtime-log-export-receipt-v1.md). GET /api/runtime-logs/export returns the existing fixed64 closed-field snapshot with a fixed JSON attachment filename, not a full archive. Original GET, authentication, logging defaults, source lifecycle and other93 package members remain unchanged. Failures/auth rejects are not downloads; retention/truncation/eviction and volatile-not-health scope remain explicit. Independent source execution and evidence-reviewed producer installed replay are distinguished; no independent shipping or client durable-save claim. Parallel workpackage is integrated after the separately published Windows restart without overwriting its evidence. No held viewer/handoff changes, default activation, live VPN, release or runtime main merge. Full D02, ordinary installation/handoff, trust/acquisition, Docker recreate/update/rollback, native/human and final acceptance remain open. README-only discovery.

**2026-12-04 — DEP-P-W same-version Windows/Python restart PASS_SCOPED:** [checkpoint `4c7d4ff7`](https://github.com/g-damilano/nexus/tree/4c7d4ff7f95da16bcc481f2f640ee6e7d9e6955c), [two-process state/auth preservation receipt](https://github.com/g-damilano/nexus/blob/4c7d4ff7f95da16bcc481f2f640ee6e7d9e6955c/docs/web-control-centre/state-restart-windows-receipt-v1.md). One isolated full process restart reuses the exact installed artifact and same fresh private state. Desired configuration, selected endpoint membership, profiles, instance identity, key and encrypted accounts survive; old authentication is refused and fresh canonical login succeeds. Producer real transition is independently driver/evidence-reviewed, not independently replayed. No production/default/guard changes, build/reinstall, service activation, VPN, viewer or operator-handoff mechanism. This expert Windows management context does not close Docker recreation, software update/rollback, ordinary installation/handoff, publisher trust or final native/human/live/whole-product gates. README-only discovery; no runtime merge.

**2026-12-04 — LOG-H Windows/Python opt-in embedding PASS_SCOPED:** [checkpoint `cb6066b9`](https://github.com/g-damilano/nexus/tree/cb6066b9836d3af599552207ea867a5dae4a88ef), [real loopback HTTP startup/authenticated delivery/cleanup receipt](https://github.com/g-damilano/nexus/blob/cb6066b9836d3af599552207ea867a5dae4a88ef/docs/web-control-centre/runtime-log-host-receipt-v1.md). One producer host journey uses the existing exact94-member installed artifact read-only and fresh synthetic private state. Canonical login, explicit-session runtime-log delivery, logout and owned-listener/source-handler cleanup are qualified over real loopback HTTP. Controlled dry-run retry is not VPN connectivity or health evidence. Independent driver/evidence review is distinguished from producer host execution. No production/default/auth changes, artifact rebuild, ordinary operator handoff, viewer replay, external service or live VPN operation. Ordinary installation/handoff, publisher/image trust, update/rollback, native/human/live and final whole-product acceptance remain open. README-only discovery; no runtime merge.

**2026-12-04 — LOG-O explicit runtime-log source ownership PASS_SCOPED:** [checkpoint `45d23f9f`](https://github.com/g-damilano/nexus/tree/45d23f9f2ea4f48bc0f47d3bc408a02b2551aec7), [startup/cleanup contract, qualification and remaining holds](https://github.com/g-damilano/nexus/blob/45d23f9f2ea4f48bc0f47d3bc408a02b2551aec7/docs/web-control-centre/runtime-log-owner-receipt-v1.md). Trusted embedding can opt into one owned source using an already configured backend; no default logging activation. Ownership attaches at application startup and detaches after control shutdown, including qualified failure/cancellation paths. Default and borrowed-source behavior, authentication, qualified source projection and all other package members remain unchanged. Independent source review and producer installed ownership seam are distinguished in the receipt; no independently replayed shipping claim. No held viewer/handoff changes, CLI enablement, release or live operation. Ordinary installation/handoff, publisher/image trust, lifecycle/update/rollback, native/human/live and final whole-product acceptance remain open. README-only discovery; no runtime merge.

**2026-12-04 — LOG-A authenticated runtime-log caller PASS_SCOPED:** [checkpoint `3b1b3c46`](https://github.com/g-damilano/nexus/tree/3b1b3c46986fcd7d73ad15cf99b530d7802aaaf4), [contract, source/installed qualification and retained custody failure](https://github.com/g-damilano/nexus/blob/3b1b3c46986fcd7d73ad15cf99b530d7802aaaf4/docs/web-control-centre/runtime-log-api-receipt-v1.md). GET /api/runtime-logs reads a fixed64 closed-field snapshot from an explicitly supplied qualified source. Existing protection middleware, logging defaults, qualified LOG-R and other93 package members unchanged. Unconfigured/failing source returns fixed503; detached windows remain explicit. Reads and cleanup never attach/detach borrowed logging. 38 affected cases passed across recorded scopes; independent source6 passed; installed caller1 passed as producer evidence, independently evidence-reviewed. Preexisting ignored bytecode closure failure preserved; exact94 closure passed in a fresh immutable worktree, without deleting the artifact or weakening the oracle. No default host source activation or viewer/handoff changes. Viewer/D02, ordinary installation/handoff, publisher/image trust, lifecycle, native/human/live and final whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — LOG-R opt-in runtime retry source PASS_SCOPED:** [checkpoint `0353059a`](https://github.com/g-damilano/nexus/tree/0353059a00f8988bafe689def971bca686988673), [integration, independent review and retained failures](https://github.com/g-damilano/nexus/blob/0353059a00f8988bafe689def971bca686988673/docs/web-control-centre/runtime-log-source-integrated-20261204.md). One bounded closed-field ConnectionExecutor retry-failure projection; explicit attachment only. Existing93 application files, Logger, defaults, authentication, API and UI unchanged; package now94 members. Original exception-formatting counterexample and installed fixture failure retained, not erased. Not management events, health, durable audit or full D02 logs. API/viewer delivery, ordinary token handoff, publisher/image trust, lifecycle/update/rollback, broader accessibility/security, native/human/live and final whole-product acceptance remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — DEP-B source-free Compose candidate PASS_SCOPED:** [checkpoint `6bc96d67`](https://github.com/g-damilano/nexus/tree/6bc96d67a04c45357b69531ff2c3a9d8807d2ea4), [protected-browser journey and independent raw-LF guard review](https://github.com/g-damilano/nexus/blob/6bc96d67a04c45357b69531ff2c3a9d8807d2ea4/docs/web-control-centre/compose-artifact-integrated-20261204.md), [current stages](https://github.com/g-damilano/nexus/blob/6bc96d67a04c45357b69531ff2c3a9d8807d2ea4/docs/web-control-centre/CURRENT-STATUS.md). Local candidate for existing qualified Windows/Docker Desktop Linux engine: no consumer checkout/Python/manual JSON/Docker argv. Fresh named state/stopped binding before Start, health200/API401/current served7, token-free browser login and empty configuration passed. Current image93 files/five entries/17 unchanged dependencies; producer49 and independent raw-Git-LF49 guard checks pass. Exact equivalent named-volume representation accepted; host binds/devices/extra mounts remain refused. No app/package change. Docker/browser execution remains producer evidence, not independent repeat. Ordinary token handoff, image acquisition and publisher authentication remain held. Original recipe/binding/custody failures retained; raw-LF native and mixed-newline actual Windows execution distinguished. Viewer, genuine200, ordinary installation/update/rollback, native/human/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Batch UI+A02 integrated; source and installed caller seams PASS_SCOPED:** [checkpoint `c542e144`](https://github.com/g-damilano/nexus/tree/c542e1443e19a7895eca1468b156312ff0ee39d8), [combined source and installed evidence](https://github.com/g-damilano/nexus/blob/c542e1443e19a7895eca1468b156312ff0ee39d8/docs/web-control-centre/ui-x-combined-installed-20261204.md), [current stages](https://github.com/g-damilano/nexus/blob/c542e1443e19a7895eca1468b156312ff0ee39d8/docs/web-control-centre/CURRENT-STATUS.md). Independent original U01-U08 critical component mapping complete; all original failures retained. UI-I exact two-direction source composition, all93 mirrors and213 affected tests pass. UI-X one build/install, original U07 and four focus transitions pass independently on combined artifact; exact served7/entry5/package93 and final guards. Account SAVE carried component proof, not rerun; no full regression or human acceptance inferred. Shared8px clearance and paint-aware canonical-corner occlusion retain strict viewport/native focus; no viewer/startup code imported. Viewer, genuine200, ordinary installation/update/rollback, native/human/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Lean contract-bound development units adopted:** [checkpoint `7eda7997`](https://github.com/g-damilano/nexus/tree/7eda79979044fd4b58430029d23758542bfc4a75), [unit boundaries and execution contract](https://github.com/g-damilano/nexus/blob/7eda79979044fd4b58430029d23758542bfc4a75/docs/web-control-centre/DEVELOPMENT-UNITS.md). Goal now requires high-value minimal-context outcomes, exact evidence reuse, closed scoped contracts and smallest justified reopening. No testing overrides or multiplied setup/tests/control cohorts/environments/reviews/publications by unit count; existing canonical oracles retained. Cross-unit and final acceptance gates remain. Documentation policy only; no product/test behavior change or new acceptance claim. L03, viewer, genuine200, ordinary installation/update/rollback, native/human/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Execution approach validation and throughput control:** [feature checkpoint `ba8f392a`](https://github.com/g-damilano/nexus/commit/ba8f392ad3198b3110e093a037b95a3e112536b5), [retrospective evidence and per-increment procedure](https://github.com/g-damilano/nexus/blob/ba8f392ad3198b3110e093a037b95a3e112536b5/docs/web-control-centre/APPROACH-VALIDATION-20261204.md). Nine batch UI review checkpoints assessed; four with zero application execution. Retain critical/independent gates and existing evidence. Changed-prerequisite preflight, earliest-cause routing, independent ready work and measured three-increment trial are added to feature AGENTS/index. Actual savings and future execution unverified; G12/G00/G17 held; no product change, deployment, live operation or convergence credit. README-only index.

**2026-12-04 — Current stage status and recoverable development frontier:** [checkpoint `872fb095`](https://github.com/g-damilano/nexus/tree/872fb095146c90d4aceade0fad3b64c3f5d1b8cb), [updated stages00-09 and exact evidence](https://github.com/g-damilano/nexus/blob/872fb095146c90d4aceade0fad3b64c3f5d1b8cb/docs/web-control-centre/CURRENT-STATUS.md). A02 presentation and batch backend integrated in qualified scopes; batch UI remains owner-only despite substantial independent passes. Exact-byte CDP recovery interrupted by reviewer provider usage limit; no completion packet or additional passes inferred. Existing capacity13+4, discovery, uncertainty37 and controlled delivery61 cohorts remain separately qualified. No tests rerun for this documentation-only consolidation; original failures and missing observations retained. L03, viewer, genuine200, ordinary installation/update/rollback, native/human/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Batch UI capacity/discovery PASS_SCOPED; exact-byte CDP HOLD:** [checkpoint `64bcb61a`](https://github.com/g-damilano/nexus/tree/64bcb61a8625aa7cf1999045ad5b11aecbbdd44a), [current13+4 capacity facts and exact-byte transport limit](https://github.com/g-damilano/nexus/blob/64bcb61a8625aa7cf1999045ad5b11aecbbdd44a/docs/web-control-centre/bulk-import-ui-capacity-discovery-pass-cdp-hold-20261204.md). Owned-readiness21 scenarios qualify; current512 capacity13 plus4 checks complete, exact served7/final guards. Existing/empty/error discovery18 facts each complete. Actual32-file/pending duplicate prefix6 facts then exact-byte task hits4MiB CDP ceiling. Large upload outcome/frame/AFTER not obtained. Explicit finite8MiB owned-test connection authorized; app upload limits/guards unchanged. Remaining critical cases and historical failures stay explicit. Original independent U0721 PASS_SCOPED and prior stopped cohorts remain distinct and preserved. No batch UI integration. A02 combined installed qualification remains unchanged and separate. L03, viewer, genuine200, ordinary installation/update/rollback, native/human/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Batch UI uncertainty/delivery PASS_SCOPED; capacity startup HOLD:** [checkpoint `38dbe454`](https://github.com/g-damilano/nexus/tree/38dbe454d7982a19ea59f4eaf1323f4aae84877e), [37/61 separate fact cohorts and owned-browser pre-task hold](https://github.com/g-damilano/nexus/blob/38dbe454d7982a19ea59f4eaf1323f4aae84877e/docs/web-control-centre/bulk-import-ui-delivery-pass-startup-hold-20261204.md). Corrected explicit suffix intent37 facts and nine controlled delivery variants61 facts pass, both served7 before/after and final guards exact. Not real wire-loss/cancellation proof. Capacity evaluator qualifies, but owned Chrome control-file PermissionError stops before CDP/login/task. Runtime13/metadata seed/taskHTTP/served evidence NOT_RUN. Bounded owned-file launcher readiness correction authorized, no permission/product change or alternate browser. Remaining critical cases and historical failures stay explicit. Original independent U0721 PASS_SCOPED and prior stopped cohorts remain distinct and preserved. No batch UI integration. A02 combined installed qualification remains unchanged and separate. L03, viewer, genuine200, ordinary installation/update/rollback, native/human/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Batch UI retention/fences exercised; suffix fixture HOLD:** [checkpoint `5a9432c3`](https://github.com/g-damilano/nexus/tree/5a9432c3bc02d0930c01abb7b9f8f8352ce96241), [29-fact prefix and actual canonical alias witness](https://github.com/g-damilano/nexus/blob/5a9432c3bc02d0930c01abb7b9f8f8352ce96241/docs/web-control-centre/bulk-import-ui-suffix-fixture-hold-20261204.md). Visible route succeeds; safe ledger retention/File clearing, accepted/uncertain+alias batch/single fences and fresh legacy201 exact body/bytes pass. Expected suffix acceptance fails on canonical West/existing west alias collision; honest blocked row, not established product defect. Explicit reviewed suffix-only new-intent location correction authorized; policy/product unchanged. Original29true/onefalse and missing AFTER/final guard preserved; remaining critical cases NOT_RUN. Original independent U0721 PASS_SCOPED and prior stopped cohorts remain distinct and preserved. No batch UI integration. A02 combined installed qualification remains unchanged and separate. L03, viewer, genuine200, ordinary installation/update/rollback, native/human/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Batch UI lifecycle and matrix PASS_SCOPED; uncertainty route HOLD:** [checkpoint `fa36814d`](https://github.com/g-damilano/nexus/tree/fa36814dd2a93146b068abdea12dc4ad60d7706a), [independent cohorts and visible-task route correction](https://github.com/g-damilano/nexus/blob/fa36814dd2a93146b068abdea12dc4ad60d7706a/docs/web-control-centre/bulk-import-ui-matrix-pass-route-hold-20261204.md). Lifecycle19 facts/seven negatives qualify; first affected installed matrix28 facts pass with exact parsed body/browser200/readback, served7 before/after and final guards. Next uncertainty task6 facts then helper stops on hidden Close after Control correctly returns overview; ledger retained, not established product failure. Uncertainty AFTER/final guard and remaining cases NOT_RUN. Visible Resume/Import/Close route correction authorized; original oracles unchanged. Original independent U0721 PASS_SCOPED and prior stopped cohorts remain distinct and preserved. No batch UI integration. A02 combined installed qualification remains unchanged and separate. L03, viewer, genuine200, ordinary installation/update/rollback, native/human/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Batch UI pure flow qualifies; post-read oracle HOLD:** [checkpoint `ecc83762`](https://github.com/g-damilano/nexus/tree/ecc8376289b44c41f567b0e18c9e27afde9ccd6d), [actual atoms and minimum observation-phase correction](https://github.com/g-damilano/nexus/blob/ecc8376289b44c41f567b0e18c9e27afde9ccd6d/docs/web-control-centre/bulk-import-ui-watermark-oracle-hold-20261204.md). Pure8 facts/four contradictions pass. Lifecycle8 true/one false compound: actual original parser413/UNKNOWN, then extra post-read watermark equality fails. Canonical aiohttp read legitimately adjusts buffers; construction check moves before parse, no parser limit or product change. Exact size/clone/strict/error/no-import oracles retained. Repeated fixture work earns no product convergence. Lifecycle/matrix NOT_RUN; application0, no new served/frame/HTTP evidence. Not product failure or observer qualification. Original independent U0721 PASS_SCOPED and prior stopped cohorts remain distinct and preserved. No batch UI integration. A02 combined installed qualification remains unchanged and separate. L03, viewer, genuine200, ordinary installation/update/rollback, native/human/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Batch UI pure resume-contract oracle HOLD, no app run:** [checkpoint `25f2960c`](https://github.com/g-damilano/nexus/tree/25f2960cd6bf402b702227cfe315084d9553aca2), [exact partial flow controls and minimum oracle correction](https://github.com/g-damilano/nexus/blob/25f2960cd6bf402b702227cfe315084d9553aca2/docs/web-control-centre/bulk-import-ui-flow-oracle-hold-20261204.md). Four real-stream flow facts pass; exact-one-resume conjunction fails without retained atom values. Callback uniqueness is not the required resume contract; no runtime callback count or successful resume inferred. Test-only semantic correction and per-atom capture authorized; stub, parser limits, UI predicates and product unchanged. Lifecycle/matrix NOT_RUN; application0, no new served/frame/HTTP evidence. Not product failure or observer qualification. Original independent U0721 PASS_SCOPED and prior stopped cohorts remain distinct and preserved. No batch UI integration. A02 combined installed qualification remains unchanged and separate. L03, viewer, genuine200, ordinary installation/update/rollback, native/human/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Batch UI observer lifecycle fixture HOLD, no new app run:** [checkpoint `60ce5235`](https://github.com/g-damilano/nexus/tree/60ce5235acbf0be9e3c24253384bb60eec349e26), [exact partial controls and minimum fixture recovery](https://github.com/g-damilano/nexus/blob/60ce5235acbf0be9e3c24253384bb60eec349e26/docs/web-control-centre/bulk-import-ui-observer-fixture-hold-20261204.md). Seven actual cloned-parser control facts pass; oversized-body fixture construction fails at bare-protocol flow control before handler. Remaining controls and matrix NOT_RUN; application0, no new served/frame/HTTP evidence. Not product failure or observer qualification. Versioned socket-free fixture correction authorized; real parser limits, oracles and product unchanged. Original independent U0721 PASS_SCOPED and prior stopped cohorts remain distinct and preserved. No batch UI integration. A02 combined installed qualification remains unchanged and separate. L03, viewer, genuine200, ordinary installation/update/rollback, native/human/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Original U07 independent replay passes; followup observer HOLD:** [checkpoint `234fe1f8`](https://github.com/g-damilano/nexus/tree/234fe1f8a775a937de2e93c243d484a2a473fc4c), [independent facts, status provenance and bounded recovery](https://github.com/g-damilano/nexus/blob/234fe1f8a775a937de2e93c243d484a2a473fc4c/docs/web-control-centre/bulk-import-ui-u07-replay-tooling-hold-20261204.md). Fresh exact-wheel custody raw3403/package93/entry5/no bytecode passes; prior zero-execution custody hold retained. Original controls12 negatives reject; FIRST unchanged original U07 completes21 facts, served7 exact and zero events. Followup11 true/one false stops on observer post-handler JSON read: handler200 became delivered500. Not a product defect or planned delivery-loss qualification; stopped AFTER/final checks remain missing. Observer-only correction and affected replay authorized; unchanged UI predicates and historical failures retained. No batch UI integration. A02 combined installed qualification remains unchanged and separate. L03, viewer, genuine200, ordinary installation/update/rollback, native/human/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Repaired batch UI independent preapplication custody HOLD:** [checkpoint `4248f795`](https://github.com/g-damilano/nexus/tree/4248f795f2025478625211dbe43e0de61cb5d02d), [exact zero-execution review and bounded recovery](https://github.com/g-damilano/nexus/blob/4248f795f2025478625211dbe43e0de61cb5d02d/docs/web-control-centre/bulk-import-ui-custody-hold-20261204.md). Owner22b549de contains feedback retention/capacity/shared cross-route fence repairs; producer facts are not independent acceptance. Independent raw3403/declared93/entry5 verify, but79 extra bytecode files stop before controls/application0; served assets not obtained. No stale-code or UI-defect inference. Fresh no-compile installation from the same verified wheel authorized; original artifacts/failures retained. No batch UI integration. A02 combined installed qualification remains unchanged and separate. L03, viewer, genuine200, ordinary installation/update/rollback, native/human/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Combined installed workspace qualification PASS_SCOPED:** [checkpoint `8da6e342`](https://github.com/g-damilano/nexus/tree/8da6e342c79e63f9e2fc5eddd08db84668b76cc7), [independent scope and exact source projection](https://github.com/g-damilano/nexus/blob/8da6e342c79e63f9e2fc5eddd08db84668b76cc7/docs/web-control-centre/a02-selective-integration-20261204.md). Reviewed workspace delta only; all other A01 bytes and backend preserved, no viewer or unaccepted batch UI copied. Original282P/one literal source failure retained; exact native Enter contract versioned,15/15 targeted checks pass. Explicit source composite, not283-pass run; original zero-test invocation retained. Combined installed editor45/45 and native216/216; accounts30/30 and native46/46 pass as separate fact cohorts. Raw3441/package93/entry5 and four served7 pairs exact, zero guard/page errors. Single-agent combined validation, not independent whole-product acceptance. L03 UI feedback-loss repair remains on its separate owner branch. Backend37 independent/482P1S combined remains qualified separately. Independent A02 non-zoom presentation scope passes; broader holds remain. Genuine200 NOT_RUN and inherited viewer HOLD remain. Presentation-only source/UI integration qualified in declared scope; no human or full-product acceptance. Graphical execution stays stopped at the desktop gate; no actual creation or ordinary-install acceptance. Prior369-case backend/A01 replay remains separate. Viewer independent review, full regression, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — A02 presentation selectively integrated, held viewer excluded:** [checkpoint `361032e6`](https://github.com/g-damilano/nexus/tree/361032e6170c0e7bfd7a8bccd8fc2a2371bc0e1c), [independent scope and exact source projection](https://github.com/g-damilano/nexus/blob/361032e6170c0e7bfd7a8bccd8fc2a2371bc0e1c/docs/web-control-centre/a02-selective-integration-20261204.md). Reviewed workspace delta only; all other A01 bytes and backend preserved, no viewer or unaccepted batch UI copied. Original282P/one literal source failure retained; exact native Enter contract versioned,15/15 targeted checks pass. Explicit composite, not283-pass run; original zero-test invocation retained. Combined installed replay pending. L03 UI feedback-loss repair remains on its separate owner branch. Backend37 independent/482P1S combined remains qualified separately. Independent A02 non-zoom presentation scope passes; broader holds remain. Genuine200 NOT_RUN and inherited viewer HOLD remain. No source/UI integration or human acceptance. Bulk-import backend work continues separately. Graphical execution stays stopped at the desktop gate; no actual creation or ordinary-install acceptance. Prior369-case backend/A01 replay remains separate. Viewer independent review/full installed replay, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Guided batch UI independent critical feedback failure retained:** [checkpoint `1618dff0`](https://github.com/g-damilano/nexus/tree/1618dff0dd35660fb909f977015e3cb0152ea0e9), [U07 witness and unchanged original review](https://github.com/g-damilano/nexus/blob/1618dff0dd35660fb909f977015e3cb0152ea0e9/docs/web-control-centre/bulk-import-ui-feedback-hold-20261204.md). One installed task19 facts pass/one fails: completed five-row outcomes disappear after account review/return, falsely showing No batch submitted. Raw secrets clear correctly; bounded nonsecret-feedback/fence repair routed. L03 UI and integration HOLD, remaining cases NOT_RUN. Backend37 independent/482P1S combined remains qualified separately. A02 owner19038539 repairs explicit context return; independent final-artifact review pending. Genuine200 NOT_RUN and inherited viewer HOLD remain. No source/UI integration or human acceptance. Bulk-import backend work continues separately. Graphical execution stays stopped at the desktop gate; no actual creation or ordinary-install acceptance. Prior369-case backend/A01 replay remains separate. Viewer independent review/full installed replay, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Guided batch UI prototype published, independent review pending:** [checkpoint `e921e0fe`](https://github.com/g-damilano/nexus/tree/e921e0fe3ac0fed20fa4b7e0fd79da17977d22c7), [producer source/render/replay custody](https://github.com/g-damilano/nexus/blob/e921e0fe3ac0fed20fa4b7e0fd79da17977d22c7/docs/web-control-centre/bulk-import-ui-prototype-20261204.md), [owner0860f08b](https://github.com/g-damilano/nexus/tree/0860f08ba57a5401f1d067457dbf6e5e09605c7b). Exact12-file export includes four actual synthetic review/results frames; producer70 source checks and named installed task cohorts pass. Independent batch UI review underway; no L03/feature integration/human/native-picker acceptance. Backend37 independent/482P1S combined remains qualified separately. A02 owner19038539 repairs explicit context return; independent final-artifact review pending. Genuine200 NOT_RUN and inherited viewer HOLD remain. No source/UI integration or human acceptance. Bulk-import backend work continues separately. Graphical execution stays stopped at the desktop gate; no actual creation or ordinary-install acceptance. Prior369-case backend/A01 replay remains separate. Viewer independent review/full installed replay, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Bounded batch backend integrated and scoped-qualified:** [checkpoint `a937c7b8`](https://github.com/g-damilano/nexus/tree/a937c7b83e04e68459ec9fd230a835e4a267bc43), [independent37 and combined482P/1S evidence](https://github.com/g-damilano/nexus/blob/a937c7b83e04e68459ec9fd230a835e4a267bc43/docs/web-control-centre/bulk-import-backend-independent-20261204.md). Server-owned ordered batch preserves accepted prefix and fences uncertain writes; existing single-file and membership authority preserved. Original producer/collection failures retained; zero guard events, raw3354/package93 postflight exact. Guided batch UI/installed/human qualification remain open. A02 producer fixes native summary Enter but stops on another strict focus boundary; not accepted. Genuine200 NOT_RUN and inherited viewer HOLD remain. No source/UI integration or human acceptance. Bulk-import backend work continues separately. Graphical execution stays stopped at the desktop gate; no actual creation or ordinary-install acceptance. Prior369-case backend/A01 replay remains separate. Viewer independent review/full installed replay, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — A02 focus repaired; native disclosure review stopped:** [checkpoint `7b4e0a3e`](https://github.com/g-damilano/nexus/tree/7b4e0a3ea5499098a8c4b006c365357814cdbac4), [independent facts and actual failure frame](https://github.com/g-damilano/nexus/blob/7b4e0a3ea5499098a8c4b006c365357814cdbac4/docs/web-control-centre/a02-independent-disclosure-hold-20261204.md). Original72/216 exercises45/45 each pass unchanged focus oracle. T6 stops2P/1F: native Enter does not open scope disclosure. No added write; actual failure PNG and all earlier failures retained. Narrow form-guard repair routed; A02 not accepted. Accounts and remaining T6 NOT_RUN. Genuine200 NOT_RUN and inherited viewer HOLD remain. No source/UI integration or human acceptance. Bulk-import backend work continues separately. Graphical execution stays stopped at the desktop gate; no actual creation or ordinary-install acceptance. Prior369-case backend/A01 replay remains separate. Viewer independent review/full installed replay, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — A02 independent workspace review stopped:** [checkpoint `db33fc4a`](https://github.com/g-damilano/nexus/tree/db33fc4a7ee9cde7c9d01593481124f323d6471f), [strict native-focus boundary and original packet](https://github.com/g-damilano/nexus/blob/db33fc4a7ee9cde7c9d01593481124f323d6471f/docs/web-control-centre/a02-independent-focus-hold-20261204.md). Inventory edge exceeds viewport by0.296875 CSS px; centre unoccluded, human impact not inferred. Candidate27/28 reached facts pass, later candidate cases NOT_RUN; original baseline failure retained. CSS-only focus-clearance repair routed without lowering the oracle. A02 not accepted. Genuine200 NOT_RUN and inherited viewer HOLD remain. No source/UI integration or human acceptance. Bulk-import backend work continues separately. Graphical execution stays stopped at the desktop gate; no actual creation or ordinary-install acceptance. Prior369-case backend/A01 replay remains separate. Viewer independent review/full installed replay, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — A02 workspace prototype source and paired-render custody:** [checkpoint `506f03fd`](https://github.com/g-damilano/nexus/tree/506f03fde4efbc5217df922dda016cfd9ba864e6), [receipt and original70-entry packet](https://github.com/g-damilano/nexus/blob/506f03fde4efbc5217df922dda016cfd9ba864e6/docs/web-control-centre/a02-prototype-custody-20261204.md), [owner source c80f22e2](https://github.com/g-damilano/nexus/tree/c80f22e2d09a3089938249da63d263ff43e18c46). Producer critical63/64 to64/64, economy2/16 to16/16;18 actual synthetic app renders retained. Workspace-only independent review pending; genuine200 NOT_RUN and inherited viewer HOLD remain. No source/UI integration or human acceptance. Bulk-import backend work continues separately. Graphical execution stays stopped at the desktop gate; no actual creation or ordinary-install acceptance. Prior369-case backend/A01 replay remains separate. Viewer independent review/full installed replay, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Repaired viewer independent-review blocker:** [checkpoint `096c758b`](https://github.com/g-damilano/nexus/tree/096c758b9226a60e8d25d1996ec93fb55094cf95), [candidate5 scope and tooling HOLD](https://github.com/g-damilano/nexus/blob/096c758b9226a60e8d25d1996ec93fb55094cf95/docs/web-control-centre/events-ui-review-blocked-20261204.md). Producer original regression22 passes, UI12/12 and source20/20 are not independent acceptance. No independent result inferred from review tooling errors; no further retry or routing around the block. Viewer remains an unaccepted owner-branch prototype; A02 workspace and bulk-import work continue separately. Graphical execution stays stopped at the desktop gate; no actual creation or ordinary-install acceptance. Prior369-case backend/A01 replay remains separate. Viewer independent review/full installed replay, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Graphical qualification stopped at actual desktop gate:** [checkpoint `b6f60e3b`](https://github.com/g-damilano/nexus/tree/b6f60e3bee6dc4c22a92f5160a0a69be5ce55010), [cold real initialization](https://github.com/g-damilano/nexus/blob/b6f60e3bee6dc4c22a92f5160a0a69be5ce55010/docs/web-control-centre/graphical-creation-initialize-origin-v1.md), [retained WSH diagnostics](https://github.com/g-damilano/nexus/blob/b6f60e3bee6dc4c22a92f5160a0a69be5ce55010/docs/web-control-centre/graphical-creation-wsh-diagnostic-v3-cohort.md). Actual native desktop gate rejected; preserve it, no production repair or further graphical replay. Prior WSH cause remains unproved; no actual creation or ordinary-install acceptance. Known hosts absent; production13 unchanged. Diagnostic host0/EOFs are not product success. Repaired viewer awaits independent qualification; A02 paused. Prior369-case backend/A01 replay remains separate. Viewer independent review/full installed replay, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Canonical WSH initial-entry HOLD retained:** [checkpoint `ce2102de`](https://github.com/g-damilano/nexus/tree/ce2102de6b66ebb3679b59f60fe9f4643af0e713), [one actual cohort and exact boundary](https://github.com/g-damilano/nexus/blob/ce2102de6b66ebb3679b59f60fe9f4643af0e713/docs/web-control-centre/graphical-creation-wsh-outer-v2-cohort.md). Exact-self preparation and launcher/app discovery passed; initial safe EDIT state unproved. No UI action, retry or forced cleanup. Known hosts absent; production13 unchanged. Observer1/outer EOFs do not establish internal EOFs or app/launcher exit0. Viewer stale-session critical failure remains unaccepted; repair underway, A02 paused. Prior369-case backend/A01 replay remains separate. Viewer independent review/full installed replay, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Event-viewer independent critical failure retained:** [checkpoint `d3bd57c5`](https://github.com/g-damilano/nexus/tree/d3bd57c5726ff4cf97b956d3f0e8fe467b823d7f), [original oracles and stale-session counterexample](https://github.com/g-damilano/nexus/blob/d3bd57c5726ff4cf97b956d3f0e8fe467b823d7f/docs/web-control-centre/events-ui-independent-failure-20261204.md). 21 facts pass, one critical fact fails,18 NOT_RUN; eight controls pass. Delayed startup A200 overwrites B frontend CSRF; next B plan403 despite valid backend session. Viewer not accepted for qualified integration; narrow repair routed, A02 paused. Original first failures retained. Prior369-case backend/A01 replay remains separate. Viewer independent review/full installed replay, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — Creation qualifier current disposition:** [checkpoint `772c39df`](https://github.com/g-damilano/nexus/tree/772c39df3102d8bf38955f2ba5c0d91964b350a4), [Affected4/4 and WSH preparation HOLD](https://github.com/g-damilano/nexus/blob/772c39df3102d8bf38955f2ba5c0d91964b350a4/docs/web-control-centre/creation-affected-current-20261204.md). Original WSH failure retained; exact-owned normal close, no forced cleanup. Versioned test-only guard761 pure controls pass; new preparation stopped before launch. No actual creation acceptance. Prior369-case backend/A01 replay remains separate. Viewer independent review/full installed replay, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**2026-12-04 — A01/event backend integrated:** [checkpoint `846945f5`](https://github.com/g-damilano/nexus/tree/846945f59d983a924646f6296569f11bdbf700d3), [369-case affected replay](https://github.com/g-damilano/nexus/blob/846945f59d983a924646f6296569f11bdbf700d3/docs/web-control-centre/events-a01-integration-20261204.md), [independent composite core review](https://github.com/g-damilano/nexus/blob/846945f59d983a924646f6296569f11bdbf700d3/docs/web-control-centre/events-core-composite-review-20261204.md), [creation Emergency scope](https://github.com/g-damilano/nexus/blob/846945f59d983a924646f6296569f11bdbf700d3/docs/web-control-centre/creation-emergency-qualified-20261204.md). Original failed cohorts retained. Viewer independent review/full installed replay, runtime logs, ordinary installation/update/rollback, human/native/live and whole-product gates remain open. README-only index; no runtime merge or live operation.

**Emergency producer case and repaired event-core handoff:** [complete exceptional-custody producer case](https://github.com/g-damilano/nexus/blob/ff13a7199f3752760da64cbe760b940131e7958d/docs/web-control-centre/creation-emergency-producer-pass-20261204.md), [A07 configuration-independent read repair](https://github.com/g-damilano/nexus/blob/ff13a7199f3752760da64cbe760b940131e7958d/docs/web-control-centre/events-config-read-repair-handoff-20261204.md). Conditional plain-string event-read line is sole test change; production13 payloads unchanged, original oracle reverse parity verified. Pending native child, visible responsive emergency, deferred Close/Escape, historical UNKNOWN and normal host/stream completion pass; independent review pending, broaderGUI/WSH/actual creation CLOSED. Core954/efff source227/installed227 preserve205 plus22; original parent2 pass first both, fixed service-context503. Backend93-file core remains separate owner/unintegrated pending independent review and combined qualification; fullD02/runtime/UI scope held. Original failures/cache recovery retained. Exact source/owner/integration readbacks verified; README-only main, no runtime merge/live VPN.

**A01 blocker composition qualified in named scope:** [paired/installed/full qualification](https://github.com/g-damilano/nexus/blob/532e4ae1291d1b69febe164b5fb9743796a7afe6/docs/web-control-centre/a01-qualified-20261204.md). Same1/5/25 tasks:210 critical/42 composition/6 strict controls pass; all39 baseline composition failures corrected with prior passes retained. Parent actual mixed POST/PUT/persistence/genuine100/200% zoom and all92/5 before-after equality pass. Frozen b985 full2534P/5S/4D preserves all2539 prior outcomes;raw2830 source paths/hashes unchanged postflight. C01/C03/S07 expanded A01 scope only, not human/full-product acceptance. [A07 review failure](https://github.com/g-damilano/nexus/blob/532e4ae1291d1b69febe164b5fb9743796a7afe6/docs/web-control-centre/events-config-read-finding-20261204.md): actual unfiltered history/export return400 under corrupt config,2 original guarded failures retained; coreca232/df7 owner published but NOT integrated, repair pending. Parent-created cache retained, exact source recovery disclosed. Exact feature83 paths/owner/core source readbacks verified; README-only main, no runtime merge/live VPN.

**A01 immutable installed candidate and corrected hash provenance:** [artifact/source custody](https://github.com/g-damilano/nexus/blob/b985f7c62a295e870d9133d38ade587fbee6496d/docs/web-control-centre/a01-blocker-artifact-v1.md). Sourcef182 raw2819/all92/all5, wheel7e84af63 exact; independent same-task review pending. Canonical app9b6f3627 agrees across Git/source/wheel/install; earlier0710 working-CRLF annotation was wrong, first parent Docker assertion failed before Docker operations, failure retained without artifact replacement.230 working-source protections pass with decoded parity, not a relabelled raw replay. [Creation qualifier report boundary](https://github.com/g-damilano/nexus/blob/b985f7c62a295e870d9133d38ade587fbee6496d/docs/web-control-centre/creation-emergency-report-boundary-20261204.md) narrows nonreturn to test JSON/write; exact host/helper absent after one parent-only cleanup. Pure file diagnosis/conditional read-only fixture repair only, actual creation CLOSED. Exact owner/source/artifact/integration readbacks verified; README-only main, no runtime merge/live VPN.

**A01 bounded blocker-composition candidate:** [source and frozen independent baseline](https://github.com/g-damilano/nexus/blob/f182380e8bbc2a5b67b06ae48e0d2207a0ed6be9/docs/web-control-centre/a01-blocker-composition-candidate-v1.md). Independent NO_CHANGE six tasks at1/5/25:210 critical facts pass,39 composition failures/3 passes,6 strict controls pass; original attempts and sources retained. Candidate changes only mirrored renderServices: share canonical visible explanations by installation/service scope, preserve per-action aria-describedby and distinct reasons, omit duplicate unknown wording; authority/control/action/state policies unchanged. Scoped source230 passes/zero guard events. Installed candidate paired replay and genuine zoom pending; no A01/human qualification claimed. Exact source62 paths read back; README-only main, no runtime merge or live VPN.

**A05 final guarded regression:** [2534-pass exact population and diagnostic scope](https://github.com/g-damilano/nexus/blob/4b0183c39d9dc1e8c6d40e62aa6d8a039cd51bb6/docs/web-control-centre/egress-binding-truth-qualified-20261203.md). Frozen baa0 source2744 Git files,92 mirrors,2534 passed/5 skipped/4 deselected,zero guard events.2510 prior outcomes unchanged,one explicitly strengthened supported-capability fixture FAIL-to-PASS,28 new passes; original body/failures retained. Supported-host binding/route/leak and live proof remain HOLD. [Creation phase diagnostic](https://github.com/g-damilano/nexus/blob/4b0183c39d9dc1e8c6d40e62aa6d8a039cd51bb6/docs/web-control-centre/creation-emergency-phase-parent-20261203.md) reached emergency modal return, not a final critical PASS; downstream nonreturn unresolved. Exact retained qualifier parent/sole console helper absent after one parent-only cleanup, no product release claimed; actual creation CLOSED. Next bounded blocker-composition and redacted event-core work retain holds. Exact feature/owner/integration readbacks verified; README-only main, no runtime merge or live VPN.

**A05 diagnostic-truth correction integrated:** [contract, exact source and parent original counterexample](https://github.com/g-damilano/nexus/blob/7ec1d787f461b6544750b001ac1c639f6335f762/docs/web-control-centre/egress-binding-truth-integration-v1.md). Best-effort matching IP no longer logs verified tunnel egress or runtime leak=clear; additive binding evidence requires actual socket-factory evidence/HTTP success/known identity. Legacy routing/fallback/result meanings and strict namespace path unchanged. Producer source30/installed30/affected216 pass in overlapping scopes; parent unchanged original log-truth oracle1/1 passes with zero guard events. Original failure and fixture body retained; supported-capability fixture strengthened, not skipped. Final integrated full replay pending; no actual supported-host route/binding/leak proof or live authority. Exact owner/source/artifact/integration/feature readbacks verified; README-only main, no runtime merge or live VPN.

**Stage07 core qualified in named scope:** [D01/D03/D04 qualification and reproducible independent packet](https://github.com/g-damilano/nexus/blob/f2e92cc6bf2696acc3bde7ecd4a80172db8ec608/docs/web-control-centre/ux-stage07-qualified-20261203.md). Canonical2 producer/independent/parent evidence joins exact92 package bytes; full2505P/one unchangedF/5S/4D preserves2499 prior outcomes plus12, installed mixed create/edit/persistence/genuine100/200% zoom passes. Independent7 tasks/60 proof entries/6 strict controls and85 hash-bound replay files are retained. D02 full logging stays HOLD;34 scoped passes/2 holds/5 not-run are not product completion. [Exceptional creation remains held](https://github.com/g-damilano/nexus/blob/f2e92cc6bf2696acc3bde7ecd4a80172db8ec608/docs/web-control-centre/creation-emergency-parent-cleanup-20261203.md): original oracle nonreturn preserved; exact qualifier parent/sole console helper absent after one parent-only cleanup, no product release claimed. A01/A02, A05, ordinary-install/live/human/native gates remain. Exact feature92 paths and owner/intermediate readbacks verified; README-only main, no runtime merge or live VPN.

**Stage07 integrated evidence and creation request repair:** [full/installed/independent exact scopes](https://github.com/g-damilano/nexus/blob/190cea15e3e4da42f3f4e151e7c77b566ca8e32c/docs/web-control-centre/ux-stage07-integrated-20261203.md), [request preservation](https://github.com/g-damilano/nexus/blob/190cea15e3e4da42f3f4e151e7c77b566ca8e32c/docs/web-control-centre/graphical-creation-request-repair-v1.md). Frozen a033 full2505 passed/one unchanged failure/5 skipped/4 deselected, all2499 prior outcomes plus12. Actual Docker mixed POST/PUT/persistence and genuine100/200% browser zoom pass, installed92/5 before/after equal. Initial navigation timeout retained; read-only diagnosis and targeted continuation pass with original oracles, no application change. Independent canonical2 seven tasks/60 proof entries/six controls pass named scopes; replay packet/final disposition pending. Request-import repair6/6 mocked checks passes; modal original fault unqualified, actual creation CLOSED. Full logs/ordinary-install/live/human/native holds explicit. Exact owner/feature/intermediate readbacks verified; README-only main, no runtime merge or live VPN.

**Stage07 producer branches and acceptance currentness:** [remaining candidate2 evidence](https://github.com/g-damilano/nexus/blob/f8f17354ce6f6e21a6c68423e8b9814b7a9a05a9/docs/web-control-centre/evidence/ux-remediation/stage07/producer-final-affected-receipt.md), [append-only 41-case disposition](https://github.com/g-damilano/nexus/blob/f8f17354ce6f6e21a6c68423e8b9814b7a9a05a9/docs/web-control-centre/acceptance-currentness-20261203.md). Owner21317/integrationa033 retains source unchanged and positive bounded recovery outcomes plus original interrupted/setup failures. All case statuses/oracles preserved; Stage05/06 exact publication pointers resolve historical pending custody only. Stage07 independent/full/installed qualification pending; first parent browser attempt timed out on initial navigation before DOM create/edit, evidence retained, no product pass claimed. Full logs/ordinary-install/live/human gates remain held. Exact feature/owner/intermediate readbacks verified; README-only main, no runtime merge or live VPN.

**Creation repair remains gated:** [modal source and request-shadow finding](https://github.com/g-damilano/nexus/blob/805d1bae6426b358fe0b2c37fcb4637d690f1dc8/docs/web-control-centre/graphical-creation-modal-repair-v1.md). Minimal single-modal repair implemented but CA-GUI-01 replay failed before fault; not qualified. CA-PREFLIGHT-02 directly proves imported defaults overwrite requested name/port; private request preservation approved next, not included. Callback scope under diagnosis; failures/source freezes retained. No retained test hosts or Docker/token/port/browser operations, actual creation CLOSED. Exact owner/integration readback verified; README-only main, no runtime merge or live VPN.

**A05 egress diagnostic classification:** [source consumers and actual counterexample](https://github.com/g-damilano/nexus/blob/0300370c73c15269e0de648e407b388d5b8a5408/docs/web-control-centre/egress-binding-classification-20261203.md). Missing interface binding plus mocked matching IP still logs verified tunnel egress; guarded file-only test1fails/zero audit events. No live leak/admission failure observed. Legacy post-warmup diagnostic consumer is separate from strict namespace binding path. Original known failure retained; no routing/runtime policy changed. Cleanup/recorder failures separately preserved; bounded diagnostic-truth and platform-branch correction pending. Exact readback verified; README-only main, no runtime merge, release or live VPN.

**Reconciled current frontier:** [canonical Stage07 and CA-GUI-01 hold](https://github.com/g-damilano/nexus/blob/6eac37da486b84c1b25488909e20a7ced2fda28f/docs/web-control-centre/status-custody-creation-hold-20261203.md). Status candidate2 verifies2537 raw Git blobs/92 files/5 entries, producer affected tests pass; independent/final qualification pending. Creation18 pure/native checks pass, but forced primary disposal loses visible modal custody; minimal repair approved, actual creation closed. Exact synthetic stuck host terminated by parent only after identity/time/zero-child proof, not product cleanup success. Concurrent UX audit8ce02348 preserved byte-for-byte with both histories, no force push; A01-A10 rectification gates retained. Exact feature/owner/evidence readback verified; README-only main, no runtime merge, release or live VPN.

**Development verification and rectification audit:** [UX verification audit, 3 December](https://github.com/g-damilano/nexus/blob/8ce023481e83b3cf6a7c324f2f4d7e7a65be2004/docs/web-control-centre/design-system/UX-VERIFICATION-AUDIT-20261203.md), [component index](https://github.com/g-damilano/nexus/blob/8ce023481e83b3cf6a7c324f2f4d7e7a65be2004/docs/web-control-centre/INDEX.md). 31/41 recorded scoped passes, 5 HOLD, 5 NOT_RUN; preserve qualified core, correct residual repeated blockers, close canonical Stage07 artifact/affected replay, investigate retained egress-binding test and complete real qualification/normal deployment/logs/human acceptance. Source/render/evidence review only, no new application execution or runtime change.

**Independent early evidence:** [Stage07 baseline and creation custody](https://github.com/g-damilano/nexus/blob/5f1bc67e04c7e5a8ab2a63f68d6908fe379e36cd/docs/web-control-centre/independent-status-creation-20261203.md). Status baseline2 actual tasks/18 facts/4 controls and all92/all5 custody pass; no Stage07 acceptance. Graphical creation13-file custody/two real native failure probes pass scoped UNKNOWN retention; exceptional Form NOT_RUN at unchanged desktop gate, no bypass. Canonical Stage07 artifact and broader synthetic creation pending. Public baseline derivative withholds private protected-file digest values; original hashes/locators and facts retained. Exact readback verified; README-only main, no runtime merge or live VPN.

**Stage07 early functional source:** [status/recovery receipt](https://github.com/g-damilano/nexus/blob/42643103d96b930c304fd13e8ad29f1984e41175/docs/web-control-centre/evidence/ux-remediation/stage07/producer-core-receipt.md). Scoped request summaries, service-control handoff and focused installation-wide history tasks; producer262/status14/recovery11 pass in recorded cohorts. D01-D04 and full logs remain HOLD. Candidate1 exported CRLF text; no raw-Git-LF package claim. Canonical raw-LF candidate2 is being frozen before independent/broad replay. Logs explicitly unavailable, not delivered. Exact owner/source readback verified; README-only main, no runtime merge, release or live VPN.

**Graphical fresh creation early candidate:** [source, consent and custody](https://github.com/g-damilano/nexus/blob/5e52b2dbcb69e6b4d29f9e2745c9830c8d0ebbf1/docs/web-control-centre/graphical-creation-candidate-v1.md). Local double-click entry reuses existing creator/fixed033 image; four early synthetic groups pass, one fixture invocation and pending Close16ms with custody. No actual Docker/port/token/browser operation. After consent cancellation is explicitly deferred; existing exact-owned failure Stop stays disclosed. Independent/broader-fault/WSH/actual-creation/distribution/ordinary-install gates remain held. App/core/first-access bytes unchanged. Exact owner/feature readback verified; README-only main, no runtime merge or live VPN.

**Stage06 single-file core qualified:** [functional result and exact evidence](https://github.com/g-damilano/nexus/blob/4681c5fb735d1074554402190245174887d58490/docs/web-control-centre/ux-stage06-qualified-20261203.md). L01/L02 PASS_SCOPED: contextual explicit account targets, draft/CAS preservation, import/account fault handling, secret-clearing exits/auth, cleanup and canonical stale-row boundary. L03 batch/optional refinements remain HOLD/NOT_RUN. Full2493 pass/one unchanged known failure/5skip/4deselect retains all2481 prior semantic outcomes plus18. Actual offline Docker mixed create/edit with proof and genuine100/200% editor/Import/Accounts pass, all92/all5 before/after. First fixture/evaluator/driver failures preserved. Separate native health HTTP12/12 cases pass without production changes. Exact readback verified; native/human/ordinary-install/live and remaining stages held; README-only main, no runtime merge or release.

**Current bounded increments:** [Stage06 contextual candidate](https://github.com/g-damilano/nexus/blob/7f1bb6cef8744a7af7fd0737f043970fb83665e5/docs/web-control-centre/ux-stage06-candidate1-20261203.md) and [actual first-access IO](https://github.com/g-damilano/nexus/blob/7f1bb6cef8744a7af7fd0737f043970fb83665e5/docs/web-control-centre/first-access-actual-io-v1.md). Stage06 separates Import/Manage accounts, reviewed endpoint handoff and secret-clearing exact return; producer776 source/1194 installed pass, L01-L03 independent/full/Docker/zoom pending. Separate fresh18792 production masked read passes; private qualifier login200/protectedGET200/reuse401, second helper reports consumed code unavailable. Protected state/authority unchanged; one Start/one Stop, exact container stopped with volume/bridge retained. No browser/clipboard/code capture/export. Old033 image lineage only; ordinary installation/human/expiry/race/stall/native/live remain held. Exact feature/owner readback verified; README-only main, no runtime merge or release.

**Stage06 independent baseline:** [actual tasks and bounded correction](https://github.com/g-damilano/nexus/blob/2bce770bd13b231bba4076e5b9cc7dd045ae78a6/docs/web-control-centre/ux-stage06-baseline-20261203.md). Two exact-a2 installed tasks confirm working import/draft return/explicit account targets and Stage05 review. Library-close retains an unsaved password in a hidden input; no observed leak. Five strict capacity tests pass;92 files/5 entries/7 served assets verified before/after. False text predicate and preparation exposure retained; unexecuted branches NOT_RUN. No Stage06 acceptance. Exact readback verified; README-only main, no runtime merge or live VPN.

**First-access startup repair scoped closure:** [source and independent proof](https://github.com/g-damilano/nexus/blob/5b1679a0fa61dd3eb104ca3329becebfb648b895/docs/web-control-centre/first-access-startup-integrated-20261203.md). FA-WORKER-IR-01 CLOSED_PASS_SCOPED: unchanged3-control failure oracle,7 property/Open/scheduled cases and3 independent disposal/Opening expected-UNCERTAIN cases pass; custody retained, no late presentation/retry. GUI7/shortcut evidence keeps older helper cohort. Only one fresh exact-owned management-only real-IO experiment authorized next; no ordinary-install/browser/clipboard/live or arbitrary-cleanup guarantee. Exact owner/feature readback verified; README-only main, no runtime merge or release.

**First-access worker allocation HOLD:** [FA-WORKER-IR-01 source and counterexample](https://github.com/g-damilano/nexus/blob/5df5acdba593e3e95be558ae05d6f03fa20a4f7c/docs/web-control-centre/first-access-worker-hold-20261203.md). Off-UI cancellation subset passes, but independent two startup allocation-fault cases expose uncancelled permit/undisposed runspace before try; in-try BeginInvoke positive control cleans up. No observed secret leak/auth bypass/orphan child. Minimal exception-safe repair underway; real-token lab CLOSED. Stage05 qualified frozen full remains its exact earlier scope, not this worker tree. Exact owner/feature readback verified; README-only main, no runtime merge, release or live VPN.

**Stage05 qualified scoped checkpoint:** [recovery, final population and artifact](https://github.com/g-damilano/nexus/blob/a2bf7131b14e4ef0156f4db7af5561e517b4713f/docs/web-control-centre/ux-stage05-qualified-20261203.md). R01-R07 PASS_SCOPED: explicit B/D/L choices, reviewed CAS/incarnation, truthful uncertain-save reconciliation, auth/cleanup and observed replacement-race repair. Independent source cohorts retained. Integrated full2475 passed/one unchanged known failure/5 skipped/4 deselected retains all2408 prior semantic outcomes plus73. Actual offline Docker mixed create/edit with mandatory proof, persisted intent and genuine100/200% focused editor/library pass; all92/all5 before/after verified. Interrupted run, asset-hash and duplicate-import failures retained. Unobserved external ABA/operator continuity/native/human/ordinary installation/live and stages06-09 remain held. Exact readback verified; README-only main, no runtime merge or release.

**Stage05 independent repair checkpoint:** [composite review](https://github.com/g-damilano/nexus/blob/debfa78ec3205fc3572128c2325966f1230c6adf/docs/web-control-centre/ux-stage05-independent-repair-20261203.md). Candidate5 closes the observed replacement CAS continuity gap:3 affected installed scenarios pass, with seven unchanged candidate4 recovery outcomes retained under exact cohorts. Original failure oracle passes unchanged; all92/all5 independently verified. Final full regression and combined Docker/genuine zoom remain pending; no stage acceptance or global external ABA/operator-continuity claim. Exact owner/feature readback verified; README-only main, no runtime merge, release or live VPN.

**Stage05 candidate4 observed-race HOLD:** [counterexample and correction boundary](https://github.com/g-damilano/nexus/blob/2f1c95b393d300da6d74f30e0c1f3b16658f9cd7/docs/web-control-centre/ux-stage05-replace-observation-hold-20261203.md). Opt-in canonical incarnation and effective comparison-base labels implemented; producer622 source/1194 installed pass. Coordinator actual file-only counterexample fails: final replacement CAS observes different bytes, rejects write, but restored original bytes resurrect old proof. This is observed continuity loss, not the declared unobserved external ABA limit. Minimal invalidation repair and candidate5 replay required; R01-R07 remain HOLD. Assertion and separate Windows log-cleanup failure retained. Exact owner/feature readback verified; README-only main, no runtime merge, release or live VPN.

**First-access complete-dialog HOLD:** [retained failure and repair boundary](https://github.com/g-damilano/nexus/blob/4d8db5b58bb6b8a45003d0c943a117a1001c4b72/docs/web-control-centre/first-access-dialog-integration-20261203.md). Six of seven actual synthetic full-form cases and graphical entry/MTA guidance pass, but blocking Read delayed100ms Cancel until2021ms; idle60.10s timeout does not prove busy deadline. HOLD_BUSY_CANCEL; real-token lab remains CLOSED. Bounded cancellable off-UI repair authorized; no late presentation, retry, reissue or management restart. Early security PASS stays scope-limited. No real Docker/token/browser/clipboard access. Exact owner/feature readback verified; README-only main, no runtime merge or live VPN.

**Protected first-access early security checkpoint:** [scope and evidence](https://github.com/g-damilano/nexus/blob/299eaaa9b084137b38e2adf079b069126db46918/docs/web-control-centre/first-access-security-integration-20261203.md). Clipboard-free native candidate uses consented private bounded pipes and authenticated exact-owned authority; canonical browser login stays manual. Independent12 pipe/15 orchestration/10 authority, native transfer guards and2 expiry/disposal probes pass; synthetic scan0 findings. Coordinator23 new integrated Python contracts pass,2321 raw blobs/92 mirrors verified. Complete dialog/shortcut, real token/consumption/restart, browser, manual-entry usability and ordinary installation remain unqualified. Exact owner/feature readback verified; README-only main index, no runtime merge, deployment, release or live VPN.

**Stage05 partial recovery checkpoint:** [evidence and frontier](https://github.com/g-damilano/nexus/blob/548cdc3de0fb2d94843ff277c462d064d9c63404/docs/web-control-centre/ux-stage05-premetadata-20261203.md). Native base/draft/latest choices, review without auto-save and uncertain-save reconciliation are implemented. Independent single actual comparison/CAS experiment passes; producer602 scoped/1194 installed and compatibility48+35 pass; coordinator9 new contracts pass with92 package/root/wheel/installed pairs and5 entries verified. R01-R07 remain HOLD: canonical incarnation fencing, second-race semantics and final uncertain/identity replay pending. No full-suite/Docker/zoom acceptance inferred. Exact owner/feature readback verified; README-only main indexing, no runtime merge, deployment, release or live VPN.

**Exact-owned management lifecycle - bounded checkpoint:** [integration](https://github.com/g-damilano/nexus/blob/2dabb3e4ea89715cd3fc1399bbf60dd4ecf81c98/docs/web-control-centre/management-owned-integration-20261203.md), [actual journey](https://github.com/g-damilano/nexus/blob/fa00724cb81ea055ccc1dc876acd5e3b444b9799/docs/web-control-centre/management-owned-qualification-v1.md). Authenticated readonly ownership and exact live identity/security gate consented same-ID Status/Stop/Start; no adoption/recreate/delete/retry or app-token transport. Owner actual idle restart preserves synthetic config/profile/key/identity and invalidates old session, with10 real invalid-authority refusals and zero state calls. Independent70+44 native mocks pass; coordinator actual G file/ACL/handle/MAC/hardlink replay and5 new static contracts pass. Independent file API remains NOT_RUN in its own mocked-only scope; coordinator replay is separately attributed. Fixed image is stage02, not current stage04. Ordinary installer/first-access/latest-image/browser/real-daemon-fault/broader-lifecycle/native/human/live holds remain; stage05 conflict recovery continues. Exact owner/feature readback verified. README-only main index; no runtime merge, provisioning, release or live VPN.

**Stage04 exact endpoint selection/disclosure - verified bounded qualification:** [receipt](https://github.com/g-damilano/nexus/blob/a80bb1a9eadd86748e3d51d9a7d0fc5a88a05eca/docs/web-control-centre/ux-stage04-qualified-20261203.md), [acceptance register](https://github.com/g-damilano/nexus/blob/a80bb1a9eadd86748e3d51d9a7d0fc5a88a05eca/docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json), [actual Docker UI/zoom](https://github.com/g-damilano/nexus/tree/a80bb1a9eadd86748e3d51d9a7d0fc5a88a05eca/docs/web-control-centre/evidence/ux-remediation/stage04/integration-container). P01-P06 PASS_SCOPED: separate location disclosure, explicit whole-location/search scope and always-reachable selected problems, with actual exact blocked/missing removal and no silent membership change. Producer35 mixed/456 scoped/1194 installed, inventory0/1/72 and stage03 compatibility48 pass; independent final8 pass. Same-image protected Docker lifecycle, visible mixed DOM create/edit, persisted exact intent and genuine100/200% editor/library pass; all92 package files/all5 entries bound before/after. Final raw-LF:2402 passed, sole unchanged known failure,5 skips/4 deselections;2408 selected preserve all2341 prior semantic cases and outcomes plus67. One pre-UI zoom PermissionError and all original capacity/locator failures retained; unchanged serialized zoom retry passes without a full-test rerun. Exact owner/reviewer/feature source readback verified. Stage05 conflict/uncertain-save recovery is next and remains mandatory. Native/full-G17, ordinary installer/first-access/lifecycle/latest-image, full accessibility/human/live and whole-product gates remain held. README-only index; no runtime merge, deployment or release.

**LAUNCH-IR-01 independently qualified - strict native branch only:** [receipt](https://github.com/g-damilano/nexus/blob/2e37ddf1277d36eefcfdbf1f3bfc182352f470d7/docs/web-control-centre/management-launch-cleanup-qualified-20261203.md), [exact review and replay sources](https://github.com/g-damilano/nexus/tree/2e37ddf1277d36eefcfdbf1f3bfc182352f470d7/docs/web-control-centre/evidence/management-launch-cleanup-independent-v1). Frozen repaired ec75cd7c passes independent70 native mocks and5 separate exact cleanup assertions. Original defect canary remains unchanged and correctly exits1/counterexample_not_reproduced, not relabelled PASS. Missing/wrong-type liveness stays unknown/refused; only strict boolean false plus exact ID proves nonrunning. Original failure/source/54 protections retained. No independent real Docker/socket/browser execution or whole lifecycle claim. Exact-owned-ID lifecycle development resumes; ordinary installer/first-access/browser/lifecycle/latest-image/real-daemon/native/human/live holds remain. Exact evidence/source readback verified; README-only main index, no runtime merge, deployment or release.

**Launcher LAUNCH-IR-01 repair candidate - independent replay pending:** [integration](https://github.com/g-damilano/nexus/blob/59694795dc8c2b3ebf2099f184e7d2c45ec9b148/docs/web-control-centre/management-launch-cleanup-integration-20261203.md), [owner source and evidence](https://github.com/g-damilano/nexus/blob/ec75cd7cd0f1f31cf6b2a4af09049c741ebd2c4d/docs/web-control-centre/management-launch-cleanup-repair-v1.md). Cleanup now requires strict boolean current liveness and exact identity plus boolean false after cleanup. Missing/null/string/numeric/object proof remains unknown/refused rather than a stopped claim. The old script fails the new assertion; repaired original54 and extended70 native mocks plus5 static Python cases pass. Independent repaired-canary replay and LAUNCH-IR-01 closure remain pending; lifecycle is paused. No real Docker/browser/network or unchanged full-suite replay; prior Docker success is not execution of these changed bytes. Exact owner/feature readback verified. Ordinary installer/token handoff/lifecycle/latest-image/daemon-fault/native/human/live holds remain; README-only main index, no runtime merge, deployment or release.

**Launcher independent review - LAUNCH-IR-01 HOLD:** [finding and exact native counterexample](https://github.com/g-damilano/nexus/blob/581b1aca74e02661d5a67bcca179233f39afd240/docs/web-control-centre/management-launch-review-hold-20261203.md). Independent54 native mocks pass, but an added native canary reproduces false nonrunning cleanup custody when State.Running is absent. Affected recovery assurance is HOLD pending strict boolean liveness repair and independent replay. Not a false management-health success or demonstrated operator-container incident; reviewer performed no Docker/browser/network operation. Original fresh-launch evidence and stage03 scoped UX remain valid in their recorded boundaries; stage04 work continues. No runtime repair claimed in this receipt. Exact source/evidence readback verified; README-only main index, no deployment/live VPN/release or runtime merge.

**Fresh-state Windows management launch candidate - bounded checkpoint:** [integration](https://github.com/g-damilano/nexus/blob/f76d52c9931a2b1660ccd5c4446fdad94df4d98c/docs/web-control-centre/management-launch-integration-20261203.md), [standalone adapter and actual evidence](https://github.com/g-damilano/nexus/blob/d1b4565e46e0d68b5de11f040c386fc8529f2f88/docs/web-control-centre/management-launch-candidate-v1.md). A single PowerShell5.1 script now requires creation consent and fresh named state, verifies exact stopped-container binding/security before start and actual health before token-free browser request. One actual protected management launch and repeat refusal preserve state; owner54 native mocked and46 guarded Python cases pass, plus5 new integrated raw-LF contract cases. No host Python/checkout imports, image build/pull, adoption/retry/reset/deletion or token transport. Fixed qualified image is stage02 lineage, not current stage03-image launch qualification. Independent frozen-adapter review remains pending; normal installer delivery, simplified first access, actual browser display, lifecycle/persistence, latest-image integration and real daemon-fault qualification remain held. Exact owner/feature readback verified; README-only main index, no runtime merge, deployment, release or live VPN.

**Stage 03 focused workspace - verified bounded qualification:** [receipt](https://github.com/g-damilano/nexus/blob/09b7d0fee0dbb645a7b744c7fe170c814234fdef/docs/web-control-centre/ux-stage03-qualified-20261203.md), [acceptance register](https://github.com/g-damilano/nexus/blob/09b7d0fee0dbb645a7b744c7fe170c814234fdef/docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json), [actual Docker UI/zoom](https://github.com/g-damilano/nexus/tree/09b7d0fee0dbb645a7b744c7fe170c814234fdef/docs/web-control-centre/evidence/ux-remediation/stage03/integration-container). E01-E04 PASS_SCOPED: one focused editor/draft, Back/Resume/library continuity, explicit save/discard and safe authorization-loss clearing with truthful notice. Producer48 workspace/36 auth/5 server500, independent final11 and1194 installed pass. Same-image protected Docker HTTP/lifecycle, mixed-location DOM create/edit, persisted intent and genuine editor/library100/200% zoom pass; all92 package files and all5 registrations bound before/after. Final raw-LF regression:2335 passed, sole unchanged known failure,5 skips/4 deselections;2341 selected retain all2142 prior semantic cases plus199. Recorder formatting failures preserved and repaired from the existing log without rerunning tests; only two established collection-time IDs narrowly aliased. Exact owner/feature source readback verified. Stage04 selection is next; stage05 reconciliation remains mandatory, not delivered by preservation/fencing. Native/full-G17, ordinary installation/update/rollback, live VPN, full accessibility/human and whole-product acceptance remain held. README-only index; no runtime merge, deployment or release.

**Docker state-mount observation and preflight - bounded checkpoint:** [integration receipt](https://github.com/g-damilano/nexus/blob/e3736c9a38183ac84c03787bcee8338e4b0d4b91/docs/web-control-centre/deployment-mount-integration-20261203.md), [owner evidence](https://github.com/g-damilano/nexus/blob/91a764608f7241fdeceee7f8c0d13b26901a0f08/docs/web-control-centre/deployment-mount-preflight-v1.md). Actual protected management boots with Docker-injected anonymous state despite missing/wrong mount declarations. Recreation selects fresh state; old volumes remain retained, with no data-deletion claim. Pure preflight detects missing/wrong bindings but is not installer enforcement. Owner 71 scoped tests and coordinator 50 new raw-LF tests pass, zero guard events; all 92 package files and five console registrations bound. No new image/pull or runtime policy change. Fresh-state launcher enforcement is next; ordinary installation/update/rollback/live/native/human acceptance remain held. README-only index, no runtime merge or release.

**Stage 03 focused zoom validation capacity - not product acceptance:** [receipt](https://github.com/g-damilano/nexus/blob/72c7b98b81ab70670ce2d9dbda89dac23653ec34/docs/web-control-centre/ux-stage03-zoom-capacity-20261203.md), [source](https://github.com/g-damilano/nexus/blob/72c7b98b81ab70670ce2d9dbda89dac23653ec34/scripts/management_workspace_zoom.py). 37 focused evaluator tests plus all 29 retained zoom cases pass (66 total), zero offline guard events. Independent static review found no material blocker; its asset-binding precision note led to explicit pre/post checks at both 100% and 200%. The new correction has component tests, not independent actual-browser replay. Actual frozen-candidate replay remains NOT_RUN; E01-E04, stage03 delivery and full-product/native/human gates are not promoted. No packaged runtime changes, Docker actions, deployment, release or runtime merge. README-only index.

**Stage 02 executive composition and bootstrap boundary ? verified bounded checkpoint:** [integration receipt](https://github.com/g-damilano/nexus/blob/975e539882db45ca525b9259f2e649f766500b1f/docs/web-control-centre/ux-stage02-integration-20261203.md), [acceptance register](https://github.com/g-damilano/nexus/blob/975e539882db45ca525b9259f2e649f766500b1f/docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json), [actual combined UI/zoom](https://github.com/g-damilano/nexus/tree/975e539882db45ca525b9259f2e649f766500b1f/docs/web-control-centre/evidence/ux-remediation/stage02/integration-container), [component index](https://github.com/g-damilano/nexus/blob/975e539882db45ca525b9259f2e649f766500b1f/docs/web-control-centre/INDEX.md). C01-C03 PASS_SCOPED: action-led cards/details, contextual library and preserved exact copy/focus/retained cleanup; independent final9, paired32/32 at1/5/25 and1194 installed pass. Combined raw-LF:2136 passed, sole unchanged known failure,5skips/4deselections;2071 prior semantic cases retained plus71 additions, with two collection-time timestamp IDs explicitly qualified. Actual same-image protected Docker HTTP/lifecycle, mixed-location DOM create/edit, persisted intent and genuine200% zoom pass. All92 package files and all5 generated console registrations separately bound; direct bootstrap entry preserves policy. One offline derivative build, no pull/canonical-release rebuild claim. Exact feature/owner readback verified; this README-only publication clears the bounded stage02 dependency for stage03, not native/full-G17, ordinary installation/update/rollback, live VPN, full accessibility/human or whole-product acceptance. No runtime merge, deployment or release.

**Installed startup diagnostic repair:** [one-line console entry boundary and qualified artifacts](https://github.com/g-damilano/nexus/blob/cec9007def9af1e2714a6adc0220ec5e84e73d1a/docs/web-control-centre/deployment-entry-boundary-v1.md). The installed management command now enters the existing bootstrap directly. Actual default-workdir root rejection and bounded read-only-storage guidance pass, with protected state, collision isolation and recovery preserved. All92 package files unchanged; generated Linux/Windows launchers and all5 registrations separately verified. Raw-LF owner regression:2034 passed, one unchanged known failure,5skips/4deselections; four actual Windows CLI cases pass. One offline derivative image build from the qualified local base; no pull or canonical-Dockerfile release rebuild claim. Source10blobs verified. Independent decision review is static, not independent Docker execution. Ordinary installation/update/rollback/live and human/native acceptance remain held; combined UX integration continues. README-only index, no runtime merge/deployment/release.

**Stage 02 independent baseline and review capacity ? not UI acceptance:** [source and retained counterexamples](https://github.com/g-damilano/nexus/blob/a8b8f756c075a4b6aacd60d6b7b409d3ee35753b/docs/web-control-centre/ux-stage02-validation-capacity-20261203.md), [actual baseline](https://github.com/g-damilano/nexus/blob/a8b8f756c075a4b6aacd60d6b7b409d3ee35753b/docs/web-control-centre/evidence/ux-remediation/stage02/independent-baseline/observations.json). Baseline reproduces the default ledger/library defects and preserves retained Stop. The 93-case evaluator rejects missing rerender, wrong action-focus and still-open task evidence; original failures are retained. Fresh exact raw-LF full source: 2065 passed, sole unchanged known failure, five skips/four deselections; all1978 previous selected cases plus93 retained. Product assets and backend are unchanged. Actual frozen-candidate replay and C01-C03 remain pending; author implementation and independent Docker repair continue separately. No human/native/installation/live acceptance, runtime merge, deployment or release. README-only index.

**Docker failure/recovery checkpoint ? startup diagnostics HOLD:** [receipt and retained findings](https://github.com/g-damilano/nexus/blob/cc26d170ad045b92fe0c01715e351edd2f48e96b/docs/web-control-centre/deployment-failures-v1.md), [owner source](https://github.com/g-damilano/nexus/tree/cc26d170ad045b92fe0c01715e351edd2f48e96b). Actual port collision isolation, read-only-state preservation and read-write recovery pass; import-time logging masks useful storage errors and the default root-mode rejection. F01/F02 remain held, not compensated by persistence tests. No production change in this checkpoint. Ten changed blobs verified remotely; full owner Windows population: 2008 passed, sole unchanged known failure, five skips/four deselections. Bounded startup entry-point repair is next; ordinary installation/live routing remain unqualified. README-only index; no runtime merge, deployment or release.

**Stage 01 publication confirmed:** [exact readback and bounded stage-02 transition](https://github.com/g-damilano/nexus/blob/2745eeb5b0cb149206b4197d05cf77e202639eca/docs/web-control-centre/ux-stage01-publication-20261203.md). Four integrated commits, 387 path records and 315 remote blobs verified; owner branches and README-only index verified. Stage 02 may proceed within the existing gates; native/full-product and human acceptance remain held.

**UX stage 01: qualified combined service-state/action projection** — [checkpoint](https://github.com/g-damilano/nexus/commit/b94e57a583e079c74d98f474236e5df64d2a2ff2), [integration receipt](https://github.com/g-damilano/nexus/blob/b94e57a583e079c74d98f474236e5df64d2a2ff2/docs/web-control-centre/ux-stage01-integration-20261203.md), [acceptance register](https://github.com/g-damilano/nexus/blob/b94e57a583e079c74d98f474236e5df64d2a2ff2/docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json), [actual Docker UI and persisted intent](https://github.com/g-damilano/nexus/tree/b94e57a583e079c74d98f474236e5df64d2a2ff2/docs/web-control-centre/evidence/ux-remediation/stage01/integration-container), [component index](https://github.com/g-damilano/nexus/blob/b94e57a583e079c74d98f474236e5df64d2a2ff2/docs/web-control-centre/INDEX.md). Independent false-availability counterexamples repaired; original failures retained. Combined Windows: 1972 passed, sole unchanged known failure, five skips/four deselections; all preceding selected cases preserved. Installed Windows: 1194 passed. Corrected installed Linux fixtures: 1908 passed, four existing skips/four unchanged deselections, superseding the earlier five fixture failures without changing production safeguards. Actual management-only Docker mixed-location create/edit, exact HTTP trace and persisted configuration, 92-file installed custody, restart/recreation/idle-SIGKILL persistence and real 200% browser zoom pass. Stage 02 executive composition is next; stages 02–09 are not delivered by this checkpoint. Ordinary installation/update/rollback, live VPN, full accessibility, native-method authority and human acceptance remain open. Docker data remains on authorized G: storage. README-only index update; no runtime merge into main, deployment or release.

**Development round 23: actual Docker management, persistent lifecycle and real browser-zoom validation** ? [integrated checkpoint](https://github.com/g-damilano/nexus/commit/7bdf86750e9016892377872c15f424af0abc1a21), [integration receipt](https://github.com/g-damilano/nexus/blob/7bdf86750e9016892377872c15f424af0abc1a21/docs/web-control-centre/round-23-integration.md), [exact raw-Git Docker qualification](https://github.com/g-damilano/nexus/blob/7bdf86750e9016892377872c15f424af0abc1a21/docs/web-control-centre/round-23-raw-git-docker-qualification.md), [Windows regression](https://github.com/g-damilano/nexus/blob/7bdf86750e9016892377872c15f424af0abc1a21/docs/web-control-centre/evidence/round23/integration-raw-lf-windows.log), [retained Linux failures](https://github.com/g-damilano/nexus/blob/7bdf86750e9016892377872c15f424af0abc1a21/docs/web-control-centre/evidence/round23/raw-git-full-linux-sanitized.log), [actual 200% zoom](https://github.com/g-damilano/nexus/blob/7bdf86750e9016892377872c15f424af0abc1a21/docs/web-control-centre/browser-zoom-qualification-20261203.md), [component index](https://github.com/g-damilano/nexus/blob/7bdf86750e9016892377872c15f424af0abc1a21/docs/web-control-centre/INDEX.md). Explicit container transport preserves the canonical application and authentication; host-loopback-only publication, non-root/read-only/capability-free management, protected HTTP access and persistent restart/recreation/idle-SIGKILL pass. All 92 installed package files match raw Git. Scoped installed Linux: 73 passed, one Windows-only skip. Integrated Windows: 1935 passed, one retained known failure, five skipped, four deselected; all 1872 baseline cases retained. Full installed Linux remains HOLD: 1899 passed, five retained failures, four skips/four deselections. Real 100%/200% installed Control/Status and 43-case reviewed zoom evaluator pass in bounded scope. Major UX remediation remains separately gated and under independent review, not delivered by these screenshots. Ordinary installation, complete accessibility, native authority, full regression/live routing and human acceptance remain open. Docker data stays on the authorized G: drive. No VPN operation, release or runtime merge into main; README index only.


**Gated UX remediation: recovered baseline and parallel Docker/UX development** ? [recovery receipt](https://github.com/g-damilano/nexus/blob/de5caeda6cdd8ac5e2f408fc2777d31929b96748/docs/web-control-centre/ux-remediation-recovery-20261203.md), [independent work/integration boundary](https://github.com/g-damilano/nexus/blob/de5caeda6cdd8ac5e2f408fc2777d31929b96748/docs/web-control-centre/parallel-development-20261203.md), [mandatory plan](https://github.com/g-damilano/nexus/blob/de5caeda6cdd8ac5e2f408fc2777d31929b96748/docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md), [critical acceptance register](https://github.com/g-damilano/nexus/blob/de5caeda6cdd8ac5e2f408fc2777d31929b96748/docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json), [exact-byte regression](https://github.com/g-damilano/nexus/blob/de5caeda6cdd8ac5e2f408fc2777d31929b96748/docs/web-control-centre/evidence/ux-remediation/baseline-raw-lf-full.log). Latest specification recovered without discarding Docker work. Fresh Windows baseline: 201 raw-Git input hashes and 91 mirrors verified; 1866 passed, one established failure, five skipped, four deselected, no blocked guard events. Independent agent lines have explicit file ownership and shared integration gates. This checkpoint is recovery/regression evidence, not UX stage closure, ordinary installation, release, live VPN or human acceptance. Native authority/full-product holds remain. README index only; no runtime merge into main.


**Development round 22: isolated Linux environment preflight BLOCKED** - [blocker receipt](https://github.com/g-damilano/nexus/blob/a1e78215c5e476bc391c824a0ca95c19d1b81d43/docs/web-control-centre/round-22-linux-environment-blocker.md), [read-only preflight](https://github.com/g-damilano/nexus/blob/a1e78215c5e476bc391c824a0ca95c19d1b81d43/docs/web-control-centre/evidence/round22/environment-preflight.json), [Windows regression](https://github.com/g-damilano/nexus/blob/a1e78215c5e476bc391c824a0ca95c19d1b81d43/docs/web-control-centre/evidence/round22/scoped-windows-baseline.log), [component index](https://github.com/g-damilano/nexus/blob/a1e78215c5e476bc391c824a0ca95c19d1b81d43/docs/web-control-centre/INDEX.md). Read-only checks found no running Linux distribution/container target: Docker CLI is not on PATH; Podman 6.1.1 has one stopped WSL machine. Existing unrelated workloads were not started or modified. User authorization for a dedicated Nexus-only test machine, or an available authorized isolated Linux target, is required before installation/protected-browser/persistent-restart qualification can execute. Fresh Windows bootstrap/packaging regression: 50 passed, one permission-scope skip, zero guard events. This is a verified blocker receipt, not functional development, Linux acceptance or convergence. No infrastructure creation/start, SSH connection, image/container run, live VPN, deployment, release or runtime merge; README index only.


**Development round 21: separate-process crash/restart custody and preserved scratch repair** - [source checkpoint](https://github.com/g-damilano/nexus/commit/3fe0b37e2cb482a501f7b6a01c8183a280e9b772), [component index](https://github.com/g-damilano/nexus/blob/3fe0b37e2cb482a501f7b6a01c8183a280e9b772/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/3fe0b37e2cb482a501f7b6a01c8183a280e9b772/docs/web-control-centre/round-21-process-custody.md), [frozen regression](https://github.com/g-damilano/nexus/blob/3fe0b37e2cb482a501f7b6a01c8183a280e9b772/docs/web-control-centre/evidence/round21/final-regression.log), [installed replay](https://github.com/g-damilano/nexus/blob/3fe0b37e2cb482a501f7b6a01c8183a280e9b772/docs/web-control-centre/evidence/round21/final-installed.log), [installed UI regression](https://github.com/g-damilano/nexus/blob/3fe0b37e2cb482a501f7b6a01c8183a280e9b772/docs/web-control-centre/evidence/round21/browser-final/report.json), [actual process crash replay](https://github.com/g-damilano/nexus/blob/3fe0b37e2cb482a501f7b6a01c8183a280e9b772/docs/web-control-centre/evidence/round21/process-final.json), [retained process failure](https://github.com/g-damilano/nexus/blob/3fe0b37e2cb482a501f7b6a01c8183a280e9b772/docs/web-control-centre/evidence/round21/process-before.json). Ten actual separate-process cases include nine forced Windows worker terminations and a separate-writer CAS check. Direct worker PID equality and immutable source hashes distinguish real crashes from venv-launcher termination or single-process object restart. A reproduced post-scratch-write recovery dead end is corrected: explicit guided repair preserves exact bounded canonical-shape scratch and pending bytes before replacement/removal; contents are never adopted and ambiguous evidence still holds. Fresh processes restore only historical observations, lose old review/session capabilities and preserve config/identity/key. Full regression: 1866 passed, one retained Windows failure, five skipped, four deselected; installed replay: 1193 passed. Fifteen installed Chromium regression scenarios/eighteen responsive captures also pass. Synthetic observations are not live routing proof. Windows process termination at instrumented boundaries is not power-loss, OS/kernel crash or Linux/POSIX certification. Actual Linux, normal installation-to-service, full accessibility/zoom, native authority and whole-product acceptance remain HOLD. No live VPN changes, deployment, release or runtime merge; README index only.


**Development round 20: guided encrypted archive export and explicit capacity recovery** - [source checkpoint](https://github.com/g-damilano/nexus/commit/9d5e594f4778b508a53b1593ff5c580b36d92c4a), [component index](https://github.com/g-damilano/nexus/blob/9d5e594f4778b508a53b1593ff5c580b36d92c4a/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/9d5e594f4778b508a53b1593ff5c580b36d92c4a/docs/web-control-centre/round-20-archive-custody.md), [frozen regression](https://github.com/g-damilano/nexus/blob/9d5e594f4778b508a53b1593ff5c580b36d92c4a/docs/web-control-centre/evidence/round20/final-regression.log), [installed replay](https://github.com/g-damilano/nexus/blob/9d5e594f4778b508a53b1593ff5c580b36d92c4a/docs/web-control-centre/evidence/round20/final-installed.log), [installed custody UI replay](https://github.com/g-damilano/nexus/blob/9d5e594f4778b508a53b1593ff5c580b36d92c4a/docs/web-control-centre/evidence/round20/browser-final/report.json), [mobile removal review](https://github.com/g-damilano/nexus/blob/9d5e594f4778b508a53b1593ff5c580b36d92c4a/docs/web-control-centre/evidence/round20/browser-final/360x800-archive-removal-review-full.png), [retained negative review](https://github.com/g-damilano/nexus/blob/9d5e594f4778b508a53b1593ff5c580b36d92c4a/docs/web-control-centre/evidence/round20/review-before.log). Fixed authenticated archive listing and exact encrypted evidence download lead to saved-copy acknowledgement, read-only review and explicit one-use removal of one selected local archive. There is no automatic deletion/rotation; the server never claims that a download was saved durably. Session/time/inventory/installation checks after authentication hold changed evidence. Capacity recovery resumes guided history repair without changing current history, keys, configuration or VPN runtime. Full regression: 1819 passed, one retained Windows failure, five skipped, four deselected; installed replay: 1146 passed. Fifteen installed Chromium scenarios/eighteen responsive captures passed, including the prior history workflow; runtime admission/execution remains synthetic. Actual Linux/crash/power-loss, normal installation-to-service, full accessibility/zoom, native authority and whole-product acceptance remain HOLD. No live VPN changes, deployment, release or runtime merge; README index only.


**Development round 19: authenticated guided history backup and repair** - [source checkpoint](https://github.com/g-damilano/nexus/commit/c869ecf0d3c6a5e9a1ab9335967abcdba351b4ef), [component index](https://github.com/g-damilano/nexus/blob/c869ecf0d3c6a5e9a1ab9335967abcdba351b4ef/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/c869ecf0d3c6a5e9a1ab9335967abcdba351b4ef/docs/web-control-centre/round-19-guided-history-recovery.md), [frozen regression](https://github.com/g-damilano/nexus/blob/c869ecf0d3c6a5e9a1ab9335967abcdba351b4ef/docs/web-control-centre/evidence/round19/final-regression.log), [installed replay](https://github.com/g-damilano/nexus/blob/c869ecf0d3c6a5e9a1ab9335967abcdba351b4ef/docs/web-control-centre/evidence/round19/final-installed.log), [installed recovery UI replay](https://github.com/g-damilano/nexus/blob/c869ecf0d3c6a5e9a1ab9335967abcdba351b4ef/docs/web-control-centre/evidence/round19/browser-final/report.json), [mobile confirmation render](https://github.com/g-damilano/nexus/blob/c869ecf0d3c6a5e9a1ab9335967abcdba351b4ef/docs/web-control-centre/evidence/round19/browser-final/360x800-repair-preview-full.png), [retained negative review](https://github.com/g-damilano/nexus/blob/c869ecf0d3c6a5e9a1ab9335967abcdba351b4ef/docs/web-control-centre/evidence/round19/review-before.log). Instance-bound encrypted backup download, validated session/context/time-bound single-use restore previews and explicit confirmation preserve displaced corrupt bytes in private bounded encrypted archives. Imported records remain historical with a new observer epoch; no runtime or configuration restore. Stale context, foreign/tampered uploads, capacity and uncertain outcomes hold without automatic retry or evidence rotation. Full regression: 1737 passed, one retained Windows failure, five skipped, four deselected; installed replay: 1064 passed. Eight installed Chromium scenarios/nine responsive captures passed; runtime admission/executor outcomes remain synthetic, not live VPN proof. Archive export/rotation, actual Linux/crash/power-loss, normal installation, full accessibility/zoom, native authority and whole-product acceptance remain HOLD. No live VPN changes, deployment, release or runtime merge; README index only.


**Development round 18: bounded durable request and incident history** - [source checkpoint](https://github.com/g-damilano/nexus/commit/0525a2a824a491da714efdcd1f4ac27043687c9c), [component index](https://github.com/g-damilano/nexus/blob/0525a2a824a491da714efdcd1f4ac27043687c9c/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/0525a2a824a491da714efdcd1f4ac27043687c9c/docs/web-control-centre/round-18-durable-history.md), [frozen regression](https://github.com/g-damilano/nexus/blob/0525a2a824a491da714efdcd1f4ac27043687c9c/docs/web-control-centre/evidence/round18/final-regression.log), [installed replay](https://github.com/g-damilano/nexus/blob/0525a2a824a491da714efdcd1f4ac27043687c9c/docs/web-control-centre/evidence/round18/final-installed.log), [authenticated restart UI replay](https://github.com/g-damilano/nexus/blob/0525a2a824a491da714efdcd1f4ac27043687c9c/docs/web-control-centre/evidence/round18/browser-final/report.json), [mobile restart-gap render](https://github.com/g-damilano/nexus/blob/0525a2a824a491da714efdcd1f4ac27043687c9c/docs/web-control-centre/evidence/round18/browser-final/360x800-restart-gap-full.png), [retained negative regression](https://github.com/g-damilano/nexus/blob/0525a2a824a491da714efdcd1f4ac27043687c9c/docs/web-control-centre/evidence/round18/pre-compatibility-regression.log). Fixed private atomic/CAS snapshots retain bounded metadata with seven-day eligibility, restart gaps and configuration/route-generation isolation. Restored incidents are historical only, never fresh availability or inferred recovery; corrupt/missing/unknown/pending state is held without reset. Full regression: 1681 passed, one retained Windows failure, five skipped, four deselected; installed replay: 1008 passed. Seven installed Chromium scenarios/twelve responsive captures passed. Restart replay uses fresh app/runtime-adapter/session instances and a real HTTP listener restart in one Python process; executor/admission claims remain synthetic. Actual Linux/POSIX, process-kill/power-loss, high-traffic snapshot performance, normal installation, native authority and whole-product acceptance remain HOLD. No live VPN changes, deployment, release or runtime merge; README index only.


**Development round 17: passive runtime service diagnostics and request incidents** - [source checkpoint](https://github.com/g-damilano/nexus/commit/b94b285e3d9d9941c756531eb2b953bd7dd8a09e), [component index](https://github.com/g-damilano/nexus/blob/b94b285e3d9d9941c756531eb2b953bd7dd8a09e/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/b94b285e3d9d9941c756531eb2b953bd7dd8a09e/docs/web-control-centre/round-17-runtime-diagnostics.md), [frozen regression](https://github.com/g-damilano/nexus/blob/b94b285e3d9d9941c756531eb2b953bd7dd8a09e/docs/web-control-centre/evidence/round17/final-regression.log), [installed replay](https://github.com/g-damilano/nexus/blob/b94b285e3d9d9941c756531eb2b953bd7dd8a09e/docs/web-control-centre/evidence/round17/final-installed.log), [actual installed UI replay](https://github.com/g-damilano/nexus/blob/b94b285e3d9d9941c756531eb2b953bd7dd8a09e/docs/web-control-centre/evidence/round17/browser-final/report.json), [mobile recovery render](https://github.com/g-damilano/nexus/blob/b94b285e3d9d9941c756531eb2b953bd7dd8a09e/docs/web-control-centre/evidence/round17/browser-final/360x800-available-full.png), [negative review](https://github.com/g-damilano/nexus/blob/b94b285e3d9d9941c756531eb2b953bd7dd8a09e/docs/web-control-centre/evidence/round17/review-before.log). Canonical dispatch observations now project fresh last-request availability, bounded process-lifetime history and request incidents/recovery; strict provenance, selected membership, generation/config/profile bindings and monotonic expiry fail closed. Gaps and dry-run are unknown, not uptime. Full regression: 1628 passed, one retained Windows failure, five skipped, four deselected; installed replay: 955 passed. Eight Chromium scenarios/nine responsive captures passed with no guard events, page errors or overflow. Runtime observer/API/UI are real installed code; admitted lifecycle and executor outcomes are synthetic, not live VPN qualification. No active probe or default runtime activation. Durable history, actual Linux/systemd/normal installation, full accessibility/zoom, native authority and whole-product acceptance remain HOLD. No live VPN changes, deployment, release or runtime merge; README index only.


**Development round 16: opt-in service packaging and preserved candidate rollback** - [source checkpoint](https://github.com/g-damilano/nexus/commit/e0c280e2d9acce221be492f27bf6af42ed4fba7e), [component index](https://github.com/g-damilano/nexus/blob/e0c280e2d9acce221be492f27bf6af42ed4fba7e/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/e0c280e2d9acce221be492f27bf6af42ed4fba7e/docs/web-control-centre/round-16-service-packaging.md), [frozen regression](https://github.com/g-damilano/nexus/blob/e0c280e2d9acce221be492f27bf6af42ed4fba7e/docs/web-control-centre/evidence/round16/final-regression.log), [installed replay](https://github.com/g-damilano/nexus/blob/e0c280e2d9acce221be492f27bf6af42ed4fba7e/docs/web-control-centre/evidence/round16/final-installed.log), [real-wheel validation](https://github.com/g-damilano/nexus/blob/e0c280e2d9acce221be492f27bf6af42ed4fba7e/docs/web-control-centre/evidence/round16/real-wheel-validation.json), [negative controls](https://github.com/g-damilano/nexus/blob/e0c280e2d9acce221be492f27bf6af42ed4fba7e/docs/web-control-centre/evidence/round16/review-before.log). Static non-root management/optional restricted helper units, independently expiring policy, validated socket activation, complete wheel integrity and versioned candidate upgrade/rollback preserving canonical state and dirty custody. Candidate selection is `applied=False`, not host installation. Full regression: 1583 passed, one retained Windows failure, five skipped, four deselected; installed replay: 910 passed. Real final wheel validation/staging/selection passed offline. All 87 packaged/root-mirror pairs and 182 executable/deployment identities verified. Management-only defaults and UI unchanged. Actual Linux/systemd/root operation, normal-user installation, live routing and whole-product acceptance remain HOLD. No host service enabled, live VPN, deployment, release or runtime merge; README index only.


**Development round 15: supervised helper bootstrap and crash custody candidate** - [source checkpoint](https://github.com/g-damilano/nexus/commit/6fd9b8d786998273b920d13c01b960396ccba786), [component index](https://github.com/g-damilano/nexus/blob/6fd9b8d786998273b920d13c01b960396ccba786/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/6fd9b8d786998273b920d13c01b960396ccba786/docs/web-control-centre/round-15-supervised-bootstrap.md), [frozen regression](https://github.com/g-damilano/nexus/blob/6fd9b8d786998273b920d13c01b960396ccba786/docs/web-control-centre/evidence/round15/final-regression.log), [installed replay](https://github.com/g-damilano/nexus/blob/6fd9b8d786998273b920d13c01b960396ccba786/docs/web-control-centre/evidence/round15/final-installed.log), [negative controls](https://github.com/g-damilano/nexus/blob/6fd9b8d786998273b920d13c01b960396ccba786/docs/web-control-centre/evidence/round15/review-before.log). Explicit supervisor permission/capability preflight, inherited Unix listener adoption, durable dirty-before-open/clean-before-ack custody, bounded drain and separately authorized observed restart recovery. Five offline lifecycle/cleanup/persistence counterexamples reproduced and corrected; original review assertions pass unchanged. Frozen regression: 1511 passed, one retained Windows failure, five skipped, four deselected; installed population: 835 passed. Privilege/kernel/Unix activation/namespace I/O are mocked: actual Linux isolation, crash/power-loss durability and normal installation remain unqualified. Default management bootstrap, HTTP server and UI are unchanged. No root service/socket/namespace provisioning, live VPN, infrastructure startup, deployment, release or runtime merge into main; README index only.


**Development round 14: least-authority probe boundary candidate** - [source checkpoint](https://github.com/g-damilano/nexus/commit/e2862a888dbcb0318fd9afac804e600ece663b11), [component index](https://github.com/g-damilano/nexus/blob/e2862a888dbcb0318fd9afac804e600ece663b11/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/e2862a888dbcb0318fd9afac804e600ece663b11/docs/web-control-centre/round-14-probe-boundary.md), [frozen regression](https://github.com/g-damilano/nexus/blob/e2862a888dbcb0318fd9afac804e600ece663b11/docs/web-control-centre/evidence/round14/final-regression.log), [installed replay](https://github.com/g-damilano/nexus/blob/e2862a888dbcb0318fd9afac804e600ece663b11/docs/web-control-centre/evidence/round14/final-installed.log), [negative control](https://github.com/g-damilano/nexus/blob/e2862a888dbcb0318fd9afac804e600ece663b11/docs/web-control-centre/evidence/round14/review-before.log). Fixed-vocabulary unprivileged management/root helper candidate uses kernel peer identity, independent authorization, canonical read-only scope/account resolution and ticketed cleanup; requests cannot supply commands, paths, credentials or permission. The denied-open observation-authority counterexample and unbounded pending-call measurement were corrected. Frozen regression: 1458 passed, one retained Windows failure, five skipped, four deselected; installed population: 782 passed. In-memory streams/fake kernel identity/driver only: actual Linux privilege separation, Unix socket activation, worker isolation and live evidence remain unqualified. Bootstrap, HTTP server and UI are unchanged; management-only defaults remain. README index only on main; no runtime merge, live VPN operation, infrastructure startup, deployment or release.


**Development round 13: concrete Linux namespace probe candidate** - [source checkpoint](https://github.com/g-damilano/nexus/commit/8884513fec4e727dbab322d272702a7be6be509f), [component index](https://github.com/g-damilano/nexus/blob/8884513fec4e727dbab322d272702a7be6be509f/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/8884513fec4e727dbab322d272702a7be6be509f/docs/web-control-centre/round-13-namespace-probe.md), [frozen regression](https://github.com/g-damilano/nexus/blob/8884513fec4e727dbab322d272702a7be6be509f/docs/web-control-centre/evidence/round13/final-regression.log), [installed replay](https://github.com/g-damilano/nexus/blob/8884513fec4e727dbab322d272702a7be6be509f/docs/web-control-centre/evidence/round13/final-installed.log), [negative controls](https://github.com/g-damilano/nexus/blob/8884513fec4e727dbab322d272702a7be6be509f/docs/web-control-centre/evidence/round13/counterexamples-before.log). Opt-in trusted Python adapter uses an already provisioned dedicated namespace, target/kernel-bound expiring permission, the canonical OpenVPN executor, a hash-checked private profile bundle, device-bound DNS/TLS and retained cleanup custody. Four offline counterexamples reproduced and corrected. Frozen regression: 1367 passed, one retained Windows failure, five skipped, four deselected; installed population: 691 passed. All namespace/process/network operations in tests were replaced: actual Linux/kernel/OpenVPN/isolation and least-privilege acceptance remain unqualified. Default bootstrap remains management-only. README index only on main; no runtime merge, live VPN operation, infrastructure startup, deployment or release.


**Development round 12: managed credential profiles and trusted acquisition** - [source checkpoint](https://github.com/g-damilano/nexus/commit/cff45d819d70e4a0fe4017ce1216eed74b9ceb14), [component index](https://github.com/g-damilano/nexus/blob/cff45d819d70e4a0fe4017ce1216eed74b9ceb14/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/cff45d819d70e4a0fe4017ce1216eed74b9ceb14/docs/web-control-centre/round-12-onboarding-acquisition.md), [frozen regression](https://github.com/g-damilano/nexus/blob/cff45d819d70e4a0fe4017ce1216eed74b9ceb14/docs/web-control-centre/evidence/round12/final-regression.log), [installed replay](https://github.com/g-damilano/nexus/blob/cff45d819d70e4a0fe4017ce1216eed74b9ceb14/docs/web-control-centre/evidence/round12/final-installed.log), [onboarding browser](https://github.com/g-damilano/nexus/blob/cff45d819d70e4a0fe4017ce1216eed74b9ceb14/docs/web-control-centre/evidence/round12/onboarding-browser.json), [negative controls](https://github.com/g-damilano/nexus/blob/cff45d819d70e4a0fe4017ce1216eed74b9ceb14/docs/web-control-centre/evidence/round12/quarantine-before.log). Explicit managed import accepts bare auth-user-pass syntax without credential-file access; account configuration is still not authentication. Trusted acquisition validates all endpoint observations and cleanup before proof publication, and quarantined probe resources fence peer activation while preserving Stop. Frozen regression: 1284 passed, one retained Windows failure, five skipped, four deselected; installed population: 608 passed. Five onboarding, seven account and sixteen control scenarios plus prior import/editor recovery passed with synthetic inputs/fake probes only. No concrete platform probe driver or OS-isolation qualification is delivered; default bootstrap remains management-only. README index only on main; no runtime merge, live VPN operation, deployment or release.


**Development round 11: encrypted accounts and trusted runtime integration** - [source checkpoint](https://github.com/g-damilano/nexus/commit/48cf5cc946dfb9ec10222896965469f560eba8da), [component index](https://github.com/g-damilano/nexus/blob/48cf5cc946dfb9ec10222896965469f560eba8da/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/48cf5cc946dfb9ec10222896965469f560eba8da/docs/web-control-centre/round-11-accounts-integration.md), [frozen regression](https://github.com/g-damilano/nexus/blob/48cf5cc946dfb9ec10222896965469f560eba8da/docs/web-control-centre/evidence/round11/final-regression.log), [installed replay](https://github.com/g-damilano/nexus/blob/48cf5cc946dfb9ec10222896965469f560eba8da/docs/web-control-centre/evidence/round11/final-installed.log), [account browser evidence](https://github.com/g-damilano/nexus/blob/48cf5cc946dfb9ec10222896965469f560eba8da/docs/web-control-centre/evidence/round11/accounts-browser.json), [control compatibility](https://github.com/g-damilano/nexus/blob/48cf5cc946dfb9ec10222896965469f560eba8da/docs/web-control-centre/evidence/round11/control-browser.json). Guided account configuration now saves exact-endpoint encrypted credentials using the instance key and canonical configuration. A trusted Python factory binds the existing runtime to actual configuration, credentials, library and instance DNS state without starting it; authorization/evidence default to deny. Frozen regression: 1093 passed, one retained Windows failure, five skipped, four deselected; installed population: 469 passed. Seven account and sixteen control browser scenarios plus prior import/editor recovery passed with synthetic credentials/proofs and fake VPN transport only. Default bootstrap remains management-only; real qualification acquisition, credential-profile onboarding, supported installation/recovery and full accessibility remain open. README index only on main; no runtime merge, live VPN operation, deployment or release.


**Development round 10: guarded browser controls** - [source checkpoint](https://github.com/g-damilano/nexus/commit/81006800a5111ec8fdf9aa7c38f0e810c66e089c), [component index](https://github.com/g-damilano/nexus/blob/81006800a5111ec8fdf9aa7c38f0e810c66e089c/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/81006800a5111ec8fdf9aa7c38f0e810c66e089c/docs/web-control-centre/round-10-browser-control.md), [frozen regression](https://github.com/g-damilano/nexus/blob/81006800a5111ec8fdf9aa7c38f0e810c66e089c/docs/web-control-centre/evidence/round10/final-regression.log), [installed replay](https://github.com/g-damilano/nexus/blob/81006800a5111ec8fdf9aa7c38f0e810c66e089c/docs/web-control-centre/evidence/round10/final-installed.log), [control browser evidence](https://github.com/g-damilano/nexus/blob/81006800a5111ec8fdf9aa7c38f0e810c66e089c/docs/web-control-centre/evidence/round10/final-browser-report.json), [import/editor compatibility](https://github.com/g-damilano/nexus/blob/81006800a5111ec8fdf9aa7c38f0e810c66e089c/docs/web-control-centre/evidence/round10/final-compatibility-browser.json). Service cards now use canonical plan/action/state contracts with exact disruption review, stale-state labels and retained cleanup independent of configuration fetch failures. Frozen synthetic regression: 893 passed, one retained Windows failure, five skipped, four deselected; installed component population: 268 passed. Fifteen installed control scenarios and unchanged import/editor recovery replay passed. Default management still has no runtime binding; real account/evidence acquisition, verified availability, supported installation/recovery and full accessibility remain open. Main receives README only; no runtime merge, live VPN operation, deployment or release.


**Development round 09: guarded managed service control** - [source checkpoint](https://github.com/g-damilano/nexus/commit/c9dfbc0c4ed4aad555002122fd8b36c0875f1e57), [component index](https://github.com/g-damilano/nexus/blob/c9dfbc0c4ed4aad555002122fd8b36c0875f1e57/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/c9dfbc0c4ed4aad555002122fd8b36c0875f1e57/docs/web-control-centre/round-09-managed-control.md), [frozen regression](https://github.com/g-damilano/nexus/blob/c9dfbc0c4ed4aad555002122fd8b36c0875f1e57/docs/web-control-centre/evidence/round09/final-regression.log), [installed control replay](https://github.com/g-damilano/nexus/blob/c9dfbc0c4ed4aad555002122fd8b36c0875f1e57/docs/web-control-centre/evidence/round09/final-installed.log), [test-only HTTP supplement](https://github.com/g-damilano/nexus/blob/c9dfbc0c4ed4aad555002122fd8b36c0875f1e57/docs/web-control-centre/evidence/round09/http-acceptance-supplement.json). Exact qualification/runtime-file binding, single runtime authority, scoped stop and physical reconnect guards now back protected plan/action/state endpoints. Frozen synthetic replay: 882 passed, one retained Windows failure, five skipped, four deselected; installed-wheel control/lifecycle population: 245 passed. Default management still has no runtime binding or usable VPN controls. Account/evidence acquisition, browser controls, live qualification and supported installation/recovery remain open. README index only on main; no runtime merge, deployment or release.


**Development round 08: shared controller lifecycle** - [source checkpoint](https://github.com/g-damilano/nexus/commit/f9825ce2816b689428d3844fa0a546c70a6d6511), [component index](https://github.com/g-damilano/nexus/blob/f9825ce2816b689428d3844fa0a546c70a6d6511/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/f9825ce2816b689428d3844fa0a546c70a6d6511/docs/web-control-centre/round-08-shared-lifecycle.md), [frozen regression](https://github.com/g-damilano/nexus/blob/f9825ce2816b689428d3844fa0a546c70a6d6511/docs/web-control-centre/evidence/round08/publication-regression.log), [installed lifecycle replay](https://github.com/g-damilano/nexus/blob/f9825ce2816b689428d3844fa0a546c70a6d6511/docs/web-control-centre/evidence/round08/publication-installed.log). Explicit service ownership now connects warmup, request dispatch, scoped recovery and stop/restart; shared controllers cover direct/redistributed ingress and partial startup rolls back safely. Frozen synthetic replay: 680 passed, one retained Windows failure, five skipped, four deselected; installed-wheel lifecycle population: 151 passed. No runtime-control UI/API is enabled; live VPN/CONNECT, installation/recovery and complete product qualification remain open. Main receives this README index only, with no runtime merge, deployment or release.


**Development round 07: guided profile import** - [source checkpoint](https://github.com/g-damilano/nexus/commit/45c9285a6e8d4e5269d145b45b2935ec4029d8c1), [component index](https://github.com/g-damilano/nexus/blob/45c9285a6e8d4e5269d145b45b2935ec4029d8c1/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/45c9285a6e8d4e5269d145b45b2935ec4029d8c1/docs/web-control-centre/round-07-profile-upload.md), [frozen regression](https://github.com/g-damilano/nexus/blob/45c9285a6e8d4e5269d145b45b2935ec4029d8c1/docs/web-control-centre/evidence/round07/publication-regression.log), [installed browser evidence](https://github.com/g-damilano/nexus/blob/45c9285a6e8d4e5269d145b45b2935ec4029d8c1/docs/web-control-centre/evidence/round07/publication-browser.json). Authenticated create-only single-profile import now feeds the existing guided editor, without overwriting profiles, selecting new endpoints, changing saved intent or starting VPNs. Frozen source: 575 passed, one retained Windows failure, five skipped, four deselected. Installed synthetic browser replay covers rejection/conflict/retry, draft preservation, refresh recovery and session expiry. Account setup, runtime controls, clean deployment, actual zoom/full accessibility and live qualification remain open. This is a README-only index update on main; no runtime merge or release.


**Development round 06: protected management bootstrap** - [source checkpoint](https://github.com/g-damilano/nexus/commit/07d4cdc087276bb9280c861c2167a08e36278cc7), [recoverable component index](https://github.com/g-damilano/nexus/blob/07d4cdc087276bb9280c861c2167a08e36278cc7/docs/web-control-centre/INDEX.md), [receipt](https://github.com/g-damilano/nexus/blob/07d4cdc087276bb9280c861c2167a08e36278cc7/docs/web-control-centre/round-06-bootstrap-work.md), [frozen regression](https://github.com/g-damilano/nexus/blob/07d4cdc087276bb9280c861c2167a08e36278cc7/docs/web-control-centre/evidence/round06-frozen-corrected-regression.log), [installed canonical browser replay](https://github.com/g-damilano/nexus/blob/07d4cdc087276bb9280c861c2167a08e36278cc7/docs/web-control-centre/evidence/round06-reviewed-browser.json). Feature branch only: protected login, guided mixed-endpoint create/edit, desired-only status and canonical UI. Management replay: 202 passed, one platform skip; frozen regression: 432 passed, one known Windows failure, four skipped, four deselected. Live service controls, complete accessibility, clean-host installation and release remain unqualified. Main receives this README index only; no runtime merge or deployment.


Nexus is an asynchronous, modular transaction routing layer that accepts raw proxy traffic, wraps it into a canonical transaction envelope, executes it against VPN-backed endpoints, and records detailed telemetry for adaptive routing. The system is designed to run entirely in dry-run mode by default, making it safe to develop and exercise the full control-flow without touching the network.

This document walks through the overall architecture, highlights the responsibilities of each module, and explains how to operate and extend the platform.

## Web control centre (planned)

The control-oriented browser interface is a design-only development increment on [`feature/web-control-centre-v01`](https://github.com/g-damilano/nexus/tree/feature/web-control-centre-v01). See the [UX specification v0.2](https://github.com/g-damilano/nexus/blob/4d90512584946651a8123a2fa3368c412c6d0a62/docs/web-control-centre-v02.md) for protected requirements, candidate workflows, architecture, development frontier and qualification holds. This does not change the current runtime or indicate implementation or release readiness.

The [endpoint selection specification v0.3](https://github.com/g-damilano/nexus/blob/4c6ac5318de9473cf04c2a65f4a201473847cff9/docs/web-control-centre-endpoint-selection-v03.md) extends the service setup design with qualified profile inventory, location and individual endpoint selection, and service-scoped routing and failover.

[Development round 01 — source reconciliation and scoped routing contract](https://github.com/g-damilano/nexus/blob/ddd9f308efed0ebebcc8b39f668f84cfc3c7962e/docs/web-control-centre/round-01-source-and-routing-contract.md) records the verified source-tree comparison, routing and shared-tunnel lifecycle boundaries, proposed acceptance tests and outstanding execution holds.

[Development round 02 — explicit endpoint resolver](https://github.com/g-damilano/nexus/blob/82b429cf8e5f6e7122e9309170499543b99c739c/docs/web-control-centre/round-02-endpoint-resolver.md) records the first component implementation, 14 passing scoped tests, exact source custody of the orchestration directive, and the pending integrated runtime and registry qualification. Runtime changes are confined to the feature branch; this is an index-only update.

**OpenCode development handoff (current):** [repository instructions](https://github.com/g-damilano/nexus/blob/9440b898632caff5ce66386a78885f7f70c1e2e4/AGENTS.md), [continuation dossier](https://github.com/g-damilano/nexus/blob/9440b898632caff5ce66386a78885f7f70c1e2e4/docs/web-control-centre/OPENCODE-HANDOFF.md), [compact goal prompt](https://github.com/g-damilano/nexus/blob/9440b898632caff5ce66386a78885f7f70c1e2e4/docs/web-control-centre/OPENCODE-GOAL.txt), [first deployment specification](https://github.com/g-damilano/nexus/blob/9440b898632caff5ce66386a78885f7f70c1e2e4/docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md), and [mandatory visual design system v1.0](https://github.com/g-damilano/nexus/tree/9440b898632caff5ce66386a78885f7f70c1e2e4/docs/web-control-centre/design-system). Continue on `feature/web-control-centre-v01`; preserve all later runtime development receipts. Design assets include original SVG mark/icons, tokens, components, static reference screens and validation fixture; browser/product qualification remains open. [Previous handoff checkpoint](https://github.com/g-damilano/nexus/commit/92b27bd036ca0884162aaefc9658355335942209).

**Design qualification:** [reference render and CSS repair](https://github.com/g-damilano/nexus/blob/a71376da1d0875fe9c776761368a796015f08344/docs/web-control-centre/design-system/round-06-render-qualification.md), [updated assets](https://github.com/g-damilano/nexus/tree/a71376da1d0875fe9c776761368a796015f08344/docs/web-control-centre/design-system), [replay evidence](https://github.com/g-damilano/nexus/tree/a71376da1d0875fe9c776761368a796015f08344/docs/web-control-centre/design-system/evidence). All six offline viewport stress checks pass after repair; ordinary URL loading and actual installed UI qualification remain open. No runtime change.

**Endpoint selector component:** [source](https://github.com/g-damilano/nexus/blob/be054d78870d87c085d7ef8a9e22d1e01c6508d8/docs/web-control-centre/design-system/endpoint-picker.js), [integration contract](https://github.com/g-damilano/nexus/blob/be054d78870d87c085d7ef8a9e22d1e01c6508d8/docs/web-control-centre/design-system/endpoint-picker-qualification.md), and [browser test evidence](https://github.com/g-damilano/nexus/blob/be054d78870d87c085d7ef8a9e22d1e01c6508d8/docs/web-control-centre/design-system/evidence/picker-report.json). Scoped synthetic browser interactions: 76/76 checks passed at four widths; server integration and live qualification remain open.

**Task-centred UX/UI improvement review v1:** [actual interface analysis, ranked improvements and paired task validation](https://github.com/g-damilano/nexus/blob/feca1d7fc4af062230985352da5a5e91cdf94431/docs/web-control-centre/design-system/UX-IMPROVEMENT-REVIEW-v1.md), [current component index](https://github.com/g-damilano/nexus/blob/feca1d7fc4af062230985352da5a5e91cdf94431/docs/web-control-centre/INDEX.md). Review grounded in current interface source and actual historical installed-browser screenshots through round 21; all seven UI asset blobs unchanged at round 22. Prioritize concise service/action projection, focused guided editor, expandable exact endpoint selection, contextual library and safe draft conflict recovery without removing backend protections. Proposed improvements are not implemented or human-qualified. Documentation only.

**Gated UX/UI implementation plan v1:** [ten-stage implementation directive](https://github.com/g-damilano/nexus/blob/1becb49c2b5b1259266e09a5772b172968476526/docs/web-control-centre/design-system/UX-IMPLEMENTATION-PLAN-v1.md), [41 planned acceptance cases](https://github.com/g-damilano/nexus/blob/1becb49c2b5b1259266e09a5772b172968476526/docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json), [agent instructions](https://github.com/g-damilano/nexus/blob/1becb49c2b5b1259266e09a5772b172968476526/AGENTS.md) and [current component index](https://github.com/g-damilano/nexus/blob/1becb49c2b5b1259266e09a5772b172968476526/docs/web-control-centre/INDEX.md). Trace each UX01–UX11 finding to source, hard invariants, before/after execution and non-compensatory acceptance. All cases NOT_RUN for this documentation increment; no implemented fix, convergence, runtime or deployment change.


---


**Development round 03:** [integrated service endpoint boundaries](https://github.com/g-damilano/nexus/blob/c7ef2f7403f4618550dab9db5db4ac8bac0f7e0e/docs/web-control-centre/round-03-service-routing.md), [replay evidence](https://github.com/g-damilano/nexus/tree/c7ef2f7403f4618550dab9db5db4ac8bac0f7e0e/docs/web-control-centre/evidence/baseline-20261202), and [active goal](https://github.com/g-damilano/nexus/blob/c7ef2f7403f4618550dab9db5db4ac8bac0f7e0e/docs/web-control-centre/OPENCODE-GOAL.txt). Routing code is on the feature branch only. Offline regression: 227 passed, 1 pre-existing Windows failure, 3 skipped, 4 deselected. Protected management bootstrap is an early next target; no live VPN, deployment or browser-product acceptance.


**Development round 04:** [conservative profile inventory](https://github.com/g-damilano/nexus/blob/f37f5c3ae23f0f4ab4aca7fbcee753b2a31c5626/docs/web-control-centre/round-04-static-inventory.md) and [101 passing offline tests](https://github.com/g-damilano/nexus/blob/f37f5c3ae23f0f4ab4aca7fbcee753b2a31c5626/docs/web-control-centre/evidence/round04-inventory.log). Static validity is not live tunnel/DNS/traffic qualification. No deployment or runtime change on main.


**Development round 05:** [credential-preserving desired configuration transactions](https://github.com/g-damilano/nexus/blob/42f69f369cc571b22401e462b7bab4324bcef03b/docs/web-control-centre/round-05-configuration-store.md) and [89 passing offline tests](https://github.com/g-damilano/nexus/blob/42f69f369cc571b22401e462b7bab4324bcef03b/docs/web-control-centre/evidence/round05-final-configuration.log). No live runtime apply; credentials and unrelated legacy settings are preserved. Protected browser bootstrap is in development; no release or production runtime change.

## Table of Contents

1. [System Overview](#system-overview)
2. [How to Use Nexus](#how-to-use-nexus)
3. [Nexus CLI](#nexus-cli)
4. [Architecture by Module](#architecture-by-module)
    - [Proxy Layer](#proxy-layer)
    - [Wrappers](#wrappers)
    - [Controllers](#controllers)
    - [Executors](#executors)
    - [Tracers](#tracers)
    - [Utilities](#utilities)
    - [Database](#database)
5. [Asynchronous Flow](#asynchronous-flow)
6. [Dry-Run Behaviour](#dry-run-behaviour)
7. [Logging, Metrics, and Feedback Loops](#logging-metrics-and-feedback-loops)
8. [Testing Strategy](#testing-strategy)
9. [Running the Test Suite](#running-the-test-suite)
10. [Extensibility Notes](#extensibility-notes)
11. [Containerised Deployment with Real VPNs](#containerised-deployment-with-real-vpns)
12. [Synthetic VPN Debug Script](#synthetic-vpn-debug-script)

---

## System Overview

At a high level Nexus:

- Listens for HTTP/SOCKS traffic through the **ProxyListener**.
- Wraps inbound payloads into a standard transaction document using protocol-specific **Wrappers**.
- Coordinates queueing, retries, timeout enforcement, and endpoint selection in **Controllers**.
- Executes connections against VPN endpoints via **Executors**, respecting dry-run and credential policies.
- Records structured attempts, connection events, and aggregated metrics through **Tracers** backed by the **Database** layer.
- Uses adaptive scoring in the **VPNRegistry** so future connection decisions incorporate historical performance data.

Every module honours the naming ontology and dry-run toggles defined in the JSON specification, and all queues/cancellation policies are explicitly encoded through shared helper types.

---

## How to Use Nexus

### 1. Prerequisites

- Python 3.11+ (the project is tested on Python 3.13)
- `pip` or `uv` for dependency management
- Optional: `openvpn` binary if you plan to disable dry-run and connect to real VPN endpoints

### 2. Install Dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# install the package so entry points like `nexus-runtime` are available
pip install -e .
```

The project ships a `pyproject.toml`, so extras can be installed in a single
command:

```bash
pip install -e '.[test]'
```

### 3. Prepare the Environment

The configuration file `config.py` contains sensible defaults (e.g., `LISTENER_HOST`, `PROXY_PORTS`, `REGIONS_DIR`). Override them via environment variables if needed:

```bash
export NEXUS_LOG_LEVEL=DEBUG
export NEXUS_DRY_RUN=true   # keep true for safe development
```

To populate VPN endpoint files, run the populator with a manifest (dry-run by default):

```python
from pathlib import Path
from nexus.utilities import VPNPopulator

populator = VPNPopulator(regions_dir=Path("regions"), dry_run=True)
manifest = {"us/example.ovpn": "<sha256>"}
await populator.sync_with_github(manifest, dry_run=True)  # plan only
```

### 4. Start the Orchestrated Runtime (Dry-Run)

The `NexusRuntime` class wires every module together and spins up a listener for
each configured port. A minimal bootstrap script looks like:

```python
import asyncio
from nexus.runtime import NexusRuntime

async def main():
    runtime = NexusRuntime(dry_run=True)
    await runtime.start()
    # keep running until cancelled
    try:
        await runtime.run_forever()
    except KeyboardInterrupt:
        await runtime.stop()

asyncio.run(main())
```

> **Note:** Run the service via the package entry points (e.g.
> `python -m nexus.runtime_service /path/to/config.json` or by importing
> `NexusRuntime` from an installed package). Invoking `python runtime.py`
> directly from the source tree places the package directory on `sys.path`, so
> the absolute imports (`from nexus...`) cannot be resolved and Python raises
> `ModuleNotFoundError`.

### 5. Load Settings from a Configuration File

For long-running deployments create a JSON configuration (see
`nexus_config.sample.json`) and load it via `NexusRuntime.from_config`:

```python
import asyncio
from nexus.runtime import NexusRuntime

async def main():
    runtime = NexusRuntime.from_config("/etc/nexus/config.json")
    await runtime.run_forever()

asyncio.run(main())
```

`NexusRuntime.from_config` seeds the in-memory `CredentialsStore` using any
credentials declared in the JSON file, so the service can accept requests as
soon as it starts.

Configuration keys:

- `host`: bind address for all proxy listeners.
- `dry_run`: default dry-run flag.
- `metrics_interval`: seconds between telemetry snapshots.
- `port_map`: mapping of exposed proxy ports to logical regions. Assign `"*"`
  as the region for any listener that should pull from the aggregated,
  region-agnostic pool while leaving other ports mapped to explicit regions.
- `vpn_pool_roles`: declares how many connections Nexus should maintain for each
  role (`main`, `backup`, `discovery`). Provide counts per region, with the
  special `"*"` region acting as the default for any listener lacking a
  dedicated block. Operators size the `main` pool based on expected traffic,
  while `backup` and `discovery` remain fixed at `1` to guarantee a hot standby
  and a crawler endpoint. Each region entry may also specify a
  `rotation_interval` (seconds) that controls how often the controller refreshes
  main/backup/discovery assignments. During failover the controller promotes the
  single backup into the main pool, moves the failing main into discovery (after
  resetting its tunnel), and elevates the previous discovery endpoint to serve
  as the new backup.
- `port_redistribution`: optional mapping of ingress ports to a list of proxy
  ports that should receive redistributed traffic. When set, any request that
  lands on the ingress port is reassigned to one of the target ports at random,
  allowing a single public endpoint to fan out across multiple VPN backends.
- `metrics_server`: `{ "enabled": bool, "host": str, "port": int }` for
  Prometheus scraping. When enabled, install and configure Prometheus (for
  scraping) and Grafana (for dashboards) so the exported metrics can be
  consumed.
- `credentials`: declares VPN credentials that should be preloaded into the
  runtime. Each entry must include an `endpoint` identifier (matching whatever
  your `ConnectionExecutor` expects) and either clear-text `username`/`password`
  pairs or encrypted tokens (see below). When using encrypted values, set
  `fernet_key_env` to the name of an environment variable that exposes the
  decryption key at boot. The sample configuration demonstrates the expected
  structure.
- `vpn_dns_fallback`: optional array of IP addresses that should be used when a
  VPN tunnel does not advertise DNS servers. Provide well-known resolvers (for
  example `8.8.8.8` and `1.1.1.1`) to ensure runtime transactions continue to
  resolve hostnames even when the `.ovpn` inventory omits `dhcp-option DNS`
  directives.

#### Secure credential loading

In production you typically want Nexus to start without manual intervention
while also avoiding clear-text credentials in configuration files. The runtime
supports encrypted credentials backed by the `cryptography` package:

1. Generate a Fernet key and store it securely (for example in a secrets
   manager, environment variable, or permission-restricted file). Once the
   package is installed you can use the bundled CLI:

   ```bash
   export NEXUS_CREDENTIAL_KEY="$(nexus-secrets generate-key)"
   ```

   For long-lived services it is common to persist the key to disk and let the
   process manager expose it as an environment variable during boot:

   ```bash
   sudo install -m 600 /dev/null /etc/nexus/fernet.key
   sudo nexus-secrets generate-key | sudo tee /etc/nexus/fernet.key > /dev/null
   # systemd example: EnvironmentFile=/etc/nexus/nexus.env with NEXUS_CREDENTIAL_KEY=$(</etc/nexus/fernet.key)
   ```

   Alternatively, reference the key file directly from the runtime configuration
   by setting `credentials.fernet_key_file` (see below) so Nexus can reload the
   secret after a reboot without placing the clear value in the JSON.

2. Encrypt each username/password pair using the same helper:

   ```bash
   nexus-secrets encrypt "$NEXUS_CREDENTIAL_KEY" my-username
   nexus-secrets encrypt "$NEXUS_CREDENTIAL_KEY" my-password
   ```

3. Paste the resulting tokens into `nexus_config.sample.json` (or your custom
   config) under `credentials.entries`. At startup the runtime will decrypt the
   secrets using the key referenced by `fernet_key_env` **or** loaded from the
   optional `fernet_key_file` path and preload the `CredentialsStore`, enabling
   autonomous operation without additional API calls.

Clear-text credentials are still accepted for local testing—simply provide
`username` and `password` fields and omit encryption-specific settings.

##### Configuration helper CLI

Instead of editing JSON by hand, you can generate and maintain runtime
configuration files using the bundled helper (`nexus-config`):

```bash
# create a new configuration with custom ports and metrics settings
nexus-config init nexus_config.json \
  --host 0.0.0.0 \
  --no-dry-run \
  --metrics-enabled \
  --metrics-host 0.0.0.0 \
  --metrics-port 9000 \
  --port 8081="US East" \
  --port 8082="UK London"

# add encrypted credentials; the key is read from the environment
export NEXUS_CREDENTIAL_KEY="$(nexus-secrets generate-key)"
nexus-config add-credential nexus_config.json \
  "US East" \
  --encrypt \
  --fernet-key-env NEXUS_CREDENTIAL_KEY

# store a Fernet key reference so restarts can read it from disk
sudo nexus-secrets generate-key | sudo tee /etc/nexus/fernet.key > /dev/null
nexus-config add-credential nexus_config.json \
  "UK London" \
  --encrypt \
  --fernet-key-file /etc/nexus/fernet.key \
  --remember-key-file

# update or remove mappings and credentials later as needed
nexus-config set-port nexus_config.json 9090 "US Denver"
nexus-config remove-credential nexus_config.json "US East"
```

If you prefer not to install the package globally you can continue using
`python -m nexus.utilities.secret_tools` and
`python -m nexus.utilities.config_tools` to access the same functionality.

When `--encrypt` is supplied the CLI will prompt for the username and password
unless they are provided via `--username`/`--password` or from files. The
utility respects stored Fernet keys, environment variable names, and supports
replacing existing entries with `--replace`.

### `nexus_config.json` structure and editing guide

The runtime expects a single JSON document that mirrors the schema below. Every
top-level key is optional unless marked as **required**, but omitting a section
means the related feature is disabled at startup.

| Key | Type | Required | Purpose |
| --- | ---- | -------- | ------- |
| `host` | string | ✓ | Listener bind address shared by all proxy ports. Use `0.0.0.0` to listen on every interface. |
| `dry_run` | boolean | ✓ | Toggles real VPN connections. Set to `true` for integration testing. |
| `metrics_interval` | integer |  | Seconds between controller telemetry snapshots. |
| `port_map` | object | ✓ | Maps exposed proxy ports (as strings) to human-friendly region labels such as `"US East"` or `"UK London"`. Assign `"*"` to any listener that should pull from the aggregated, region-agnostic pool. |
| `vpn_pool_roles` | object | ✓ | Declares connection counts per region and role (`main`, `backup`, `discovery`). Supports a wildcard region (`"*"`) for defaults and optional `rotation_interval` values that govern how frequently role assignments are refreshed. |
| `metrics_server` | object |  | Enables Prometheus metrics when `{ "enabled": true }`. Configure `host`/`port` to match your scraping setup. |
| `credentials` | object |  | Seeds the in-memory credential store. Supports Fernet encryption via `fernet_key_env` or `fernet_key_file` and an `entries` array of endpoint secrets. |
| `port_redistribution` | object |  | Optional ingress fan-out map where each key is an ingress port and the value is a list of proxy ports that should receive reassigned traffic. |
| `vpn_dns_fallback` | array |  | List of DNS IP addresses used when VPN tunnels omit DNS settings. |

#### Nested sections at a glance

- **`port_map`**: keys must be quoted strings (JSON forbids bare numbers). The
  value is a descriptive label used throughout the rest of the document. Use
  `"*"` for any listener that should tap into the global pool built from every
  region; all other ports should reference explicit regions (for example
  `"UK London"`).
- **`vpn_pool_roles`**: every entry mirrors the structure of the top-level
  default. Provide counts per role, and rely on the wildcard `"*"` region for
  listeners that do not have an explicit block. You may also specify
  `rotation_interval` to control how often Nexus refreshes role assignments.
  During failover the controller promotes the backup tunnel to main, moves the
  failing main into discovery, and elevates the previous discovery tunnel to
  serve as the new backup.
- **`credentials.entries`**: each object must include an `endpoint` that matches
  a region label from `port_map` or a runtime endpoint identifier. Populate
  either `username`/`password` (plain text) or `username_encrypted`/
  `password_encrypted` (Fernet tokens). Remember to keep the encryption key in
  sync with `fernet_key_env` or `fernet_key_file`. Declare an entry with
  `"endpoint": "*"` to provide a shared set of credentials used whenever a
  region-specific secret is unavailable.
- **`port_redistribution`**: declare ingress ports (for example `"8443"`) and
  list the proxy ports that should receive redistributed requests (`[8080,
  8081]`). The runtime will pick one of the targets at random per request.

#### Editing workflow

1. **Make a copy** of `nexus_config.json` or start from
   `nexus_config.sample.json` when crafting a new environment.
2. **Update `port_map`** first so you have canonical region labels. Ensure that
   each listener port is unique and that regions exist (e.g. `"UK London"`).
3. **Adjust `vpn_pool_roles`** to reflect capacity planning. Match the region
   names to your `port_map` entries, keep `backup` and `discovery` at `1`, and
   size the `main` count according to expected load. Use the wildcard `*`
   definition to cover any listener that lacks an explicit regional override.
4. **Provision credentials** by adding objects to `credentials.entries`. Encrypt
   values with `nexus-secrets encrypt` when running outside of development and
   set the corresponding Fernet key reference.
5. **Validate the JSON** with `python -m json.tool nexus_config.json` or your
   editor’s linting before deploying changes. The runtime logs a descriptive
   error and refuses to start if the document is malformed.
6. **Restart the runtime** so it reloads the updated configuration. When using
   systemd or Docker, this typically means `systemctl restart nexus` or
   re-running the container.

Following this workflow keeps every subsystem aligned and prevents mismatches
between listener ports, region pools, and credential endpoints.

### 6. Issue a Test Request

With the listener running in dry-run mode, you can exercise the full pipeline without real VPN connections:

```bash
curl -i http://127.0.0.1:8081/healthcheck
```

You should receive a 200 response with the original payload echoed from the dry-run executor.

### 7. Inspect Metrics and History

The controllers expose aggregated metrics for monitoring or debugging:

```python
import asyncio
from nexus.controllers.transaction_controller import TransactionController

async def show_metrics():
    controller = TransactionController()
    await controller.start()
    metrics = await controller.transaction_metrics()
    print(metrics)

asyncio.run(show_metrics())
```

Similarly, connection-level aggregates are available through the `ConnectionTracer` instance attached to `ConnectionController`.

### 8. Toggle Dry-Run (Advanced)

To execute real VPN connections:

1. Populate credentials via `CredentialsStore.set_credentials(endpoint_id, username, password)`.
2. Ensure `.ovpn` files exist under `regions/<region>/<ip>.ovpn`.
3. Set `dry_run=False` when instantiating controllers/executors or by calling `set_dry_run(False)` on the top-level `ProxyController` or `ProxyListener`.

> **Warning:** Real connections spawn subprocesses and expect OpenVPN binaries to be available. Exercise caution and test in controlled environments.

### 9. Collect Logs & Metrics

- Console: structured, colourised output through Loguru.
- Files: `nexus_info.log` and `nexus_debug.log` rotate automatically (configurable via env vars).
- Metrics: when the metrics server is enabled, Prometheus can scrape
  `http://<metrics-host>:<metrics-port>/` and Grafana can visualise those time
  series (`nexus_connection_*`, `nexus_transaction_*`).

Use these logs to trace transaction IDs end-to-end.

### 10. Shut Down Cleanly

When using `NexusRuntime`, call `await runtime.stop()` to close listeners,
drain controller queues, and stop tracer workers. If you instantiated modules
manually, invoke each controller's `shutdown()` method and `ProxyListener.stop()`
to ensure orderly teardown.

### 11. Containerised Deployment with Real VPNs

The Debian-based integration image doubles as a lightweight deployment target
that can connect to real VPN endpoints. The container now ships with OpenVPN
and the Linux networking utilities required for establishing tunnels, so you
can mount production configuration files and `.ovpn` bundles to exercise the
system end-to-end.

1. **Build the image (once):**

   ```bash
   docker build -f docker/Dockerfile.debian -t nexus-tests .
   ```

   Additional Dockerfiles are available for specialised environments:

   - **Debian Bullseye parity:** mirrors the standard image but pins to
     `debian:bullseye-slim` for workloads that require the older base system.

     ```bash
     docker build -f docker/Dockerfile.debian-bullseye -t nexus-tests-bullseye .
     ```

   - **OpenVPN with OpenSSL 1.1.1:** keeps the Bookworm base image while
     pulling `libssl1.1` and the Bullseye OpenVPN packages so tunnels run
     against the legacy crypto stack when strict certificate handling under
     OpenSSL 3.x is an issue.

     ```bash
     docker build -f docker/Dockerfile.debian-openssl111 -t nexus-tests-openssl111 .
     ```

   Ensure Docker Desktop is running with the Linux engine enabled (on Windows
   you can switch engines from the Docker Desktop UI or via `& "C:\\Program
   Files\\Docker\\Docker\\DockerCli.exe" -SwitchLinuxEngine`).

2. **Prepare a runtime configuration:**

   Copy the provided template and replace the placeholder credentials with
   encrypted values or plain strings as required. Set `dry_run` to `false` to
   enable real VPN dial-outs.

   ```bash
   cp docker/nexus_runtime.vpn.json nexus_config.json
   # edit nexus_config.json to point at your regions, ports, and credentials
   ```

   If you rely on encrypted credentials, expose the Fernet key via
   `NEXUS_CREDENTIAL_KEY` or set `credentials.fernet_key_file` inside the JSON.

3. **Mount VPN region files:**

   Place your `.ovpn` bundles in a directory (for example `~/nexus-regions`).
   The runtime reads from `NEXUS_REGIONS_DIR`, so mount the directory into the
   container and export the environment variable accordingly.

4. **Launch the runtime container:**

   ```bash
   docker run --rm -it \
     --cap-add=NET_ADMIN \
     --device /dev/net/tun \
     -v "$PWD/nexus_config.json:/etc/nexus/config.json:ro" \
     -v "$HOME/nexus-regions:/data/regions:ro" \
     -e NEXUS_CONFIG=/etc/nexus/config.json \
     -e NEXUS_REGIONS_DIR=/data/regions \
     -e NEXUS_LOG_DIR=/var/log/nexus \
     -e NEXUS_CREDENTIAL_KEY="$NEXUS_CREDENTIAL_KEY" \
     -p 8080:8080 \
     -p 9102:9102 \
     nexus-tests \
     nexus-run-runtime
   ```

   The helper script `nexus-run-runtime` (installed into `/usr/local/bin`) boots
   the runtime using the mounted configuration, creates a writable log
   directory, and ensures the regions path is exported to the application. The
   `--cap-add` and `--device` flags grant the permissions OpenVPN requires to
   manage the `tun` interface.

5. **Verify connectivity:**

   ```bash
   curl -i http://127.0.0.1:8080/healthcheck
   ```

   Incoming proxy traffic is forwarded through the mounted VPN profiles. Watch
   `docker logs` (or the `/var/log/nexus` volume) for connection lifecycle
   events. Prometheus metrics remain available on port `9102` when enabled in
   the configuration.

When you're finished testing, stop the container with `Ctrl+C`. Because all
state lives in the mounted volumes (configuration, regions, and logs), you can
iterate quickly without rebuilding the image.

---

### OpenVPN configuration tester script

The repository also includes a standalone helper for validating raw OpenVPN
profiles before wiring them into Nexus. The script lives at
`scripts/ovpn_tester.py` and exercises every `.ovpn` file in a folder using the
local `openvpn` binary:

```bash
python scripts/ovpn_tester.py /path/to/ovpn-directory \
  --timeout 60 \
  --log-dir ./ovpn-logs
```

Key behaviour:

- Files are tested sequentially with a configurable timeout (default 45
  seconds). Processes are terminated automatically if they exceed the timeout.
- Log output is tailed and summarised in the console. Each failure prints the
  last few log lines in-line so authentication or TLS issues are easy to spot.
  Provide `--log-dir` to persist full OpenVPN logs for later inspection;
  otherwise temporary log files are discarded after each run. The console
  summary still shows the final 20 lines of the OpenVPN log for additional
  context.
- When OpenVPN emits a known signature (for example `asn1 encoding routines::`
  `utctime is too short`, `CRL not loaded`, or similar ASN.1 errors) the tester
  automatically generates a temporary copy of the profile with its CRL
  normalised. Inline `<crl-verify>` blocks and file-based directives are both
  re-encoded using the Python `cryptography` library when available, with a
  fallback to the system `openssl` CLI for legacy encodings. Line endings are
  normalised, the retry points at the sanitised CRL, and the console output
  reports the remediation attempt without dumping the full PEM. If neither
  parser accepts the CRL the script surfaces guidance so you can regenerate it
  manually.
- Supply `--openvpn-path` if the binary is not discoverable on `PATH`.
- On Windows environments point `--openvpn-path` to the actual
  `openvpn.exe` (for example `"C:\\Program Files\\OpenVPN\\bin\\openvpn.exe"`).
- Profiles that require `auth-user-pass` credentials can be exercised by
  passing `--auth-user` and `--auth-pass`. The script writes the credentials to
  a temporary file with restricted permissions for the duration of each test
  and removes it immediately afterwards.

The tester requires the same privileges as a normal OpenVPN invocation (e.g. it
may need to run as `root` on Linux) and will terminate with a non-zero exit code
if any profile fails to connect.

### Synthetic VPN debug script

`scripts/debug_vpn_flow.py` validates that credentials and inventory wiring look
correct by spinning up a `NexusRuntime`, warming connections, and issuing one or
more synthetic transactions. By default it monkeypatches the
`ConnectionExecutor` to avoid touching the real OpenVPN binary or external
services, which makes it safe to run on any workstation:

```bash
python scripts/debug_vpn_flow.py \
  --username my-user \
  --password my-pass \
  --attempts 3
```

Pass `--region`, `--endpoint-id`, or `--hostname` to mimic specific inventory
entries. Each attempt prints whether warm-up created an active connection and
displays the stubbed transaction result.

To confirm that the diagnostic script behaves the same way as the live runtime,
append `--via-controller`. Transactions will then traverse the
`ConnectionController` queueing and endpoint-selection logic before reaching the
`ConnectionExecutor`, matching the production path. Pair this with
`--trace-flow` to emit a chronological trace of executor calls (connect,
OpenVPN spawn, request execution, and disconnect) so you can diff the sequence
against runtime logs when investigating discrepancies. When you need *complete*
parity with the production routing stack, add `--via-proxy`. This routes the
synthetic request through the `ProxyController`, `TransactionController`, and
`ConnectionController` chain, reproducing the wrapping, retry metadata, and
controller lifecycle that the runtime executes for real traffic.

When you want to exercise an actual `.ovpn` profile and authenticate against a
real VPN endpoint, provide `--real-openvpn` along with `--ovpn-file` and your
credentials. The script will launch the real `openvpn` binary and wait for the
tunnel to report that the initialisation sequence completed. Pair this with
`--target-url` to send the same HTTP transactions that the production runtime
issues, making it easy to reproduce DNS resolution problems or upstream
timeouts. For example, to test the configuration shown below using the supplied
credentials:

1. Save the profile to disk:

   ```bash
   cat > pia.ovpn <<'EOF'
   # paste the provided configuration block here
   EOF
   ```

2. Run the debug helper with one of the common VPN flow checks below (quote the
   profile path when it contains spaces):

   - **Warm tunnel handshake and synthetic request via the controller stack** –
     exercises queueing, retries, and tracing without touching the real
     OpenVPN binary:

       ```bash
       python scripts/debug_vpn_flow.py --username pXXXXXXX --password 'YYYYYYYYYYY' --attempts 2 --via-controller --via-proxy --trace-flow
       ```

   - **Real tunnel handshake with a production-style HTTP probe** – mirrors the
     runtime defaults while minimising optional diagnostics:

       ```bash
       sudo python scripts/debug_vpn_flow.py --username pXXXXXXX --password 'YYYYYYYYYYY' --ovpn-file "./regions/US East/138-199-10-9.ovpn" --real-openvpn --target-url http://www.google.com/ --via-proxy --attempts 1
       ```

   - **Real tunnel plus DNS and latency validation** – layers on resolver
     checks so you can diff VPN-provided DNS behaviour against the host:

       ```bash
       sudo python scripts/debug_vpn_flow.py --username pXXXXXXX --password 'YYYYYYYYYYY' --ovpn-file "./regions/US East/138-199-10-9.ovpn" --real-openvpn --target-url http://www.google.com/ --dns-test-host www.google.com --ping-host 1.1.1.1 --retain-tmp
       ```

   The flags above focus on the most common investigations. Run
   `python scripts/debug_vpn_flow.py --help` to see the complete list of
   toggles when you need to tailor the flow further.

Use `--retain-tmp` (as shown in the DNS example) to persist the temporary
working directory under `debug-vpn-artifacts/` for post-mortem analysis (e.g.,
to collect the generated auth file or the copied configuration).

> **Note:** Running against a real profile requires the `openvpn` binary and the
> appropriate privileges (typically root on Linux). Substitute your own
> credentials when testing production endpoints.

Additional flags make the script mimic the runtime more closely when debugging
network failures:

- `--target-url` – send a real HTTP request through the VPN instead of using the
  synthetic stub. Combine with `--request-header`, `--request-body`,
  `--timeout-ms`, or `--connect-timeout-ms` to mirror problematic calls.
- `--via-proxy` – route the transaction through the full proxy/controller stack
  (recommended when comparing with `nexus-run-runtime`).
- `--ping-host 8.8.8.8` – run latency checks after warm-up; the script defaults
  to pinging `8.8.8.8` when `--target-url` is present unless you pass
  `--disable-default-ping`.
- `--disable-verify-ssl` – disable TLS validation for quick connectivity
  experiments.
- `--dns-test-host` – force DNS diagnostics for a specific hostname (defaults to
  the `--target-url` host). The helper now dumps `/etc/resolv.conf`, performs
  lookups via both the system resolver and any VPN-provided nameservers, and
  reports the results.
- `--force-system-resolver` – clear the captured VPN DNS servers so the
  transaction uses the host resolver. Pair this with a `--target-url` retry to
  confirm whether the VPN-provided nameservers are responsible for failures.
- `--vpn-dns 8.8.8.8` – manually inject one or more resolvers when the tunnel
  does not advertise any. Repeat the flag to provide multiple addresses (for
  example `--vpn-dns 8.8.8.8 --vpn-dns 1.1.1.1`) and verify whether lookups
  succeed once the override is in place.
- `--require-vpn-dns` – exit immediately if the OpenVPN output does not include
  DNS push directives (useful when validating inventory that should provision
  resolvers).
- `--skip-dns-diagnostics` – disable the resolver checks entirely when you only
  care about HTTP execution.

The helper prints any DNS servers advertised by OpenVPN so you can confirm that
runtime transactions reuse them. When real requests fail, the output includes
the precise exception message, ping results, DNS diagnostic summaries, and
whether the VPN workspace was cleaned up successfully. If the warm-up logs note
that no DNS servers were captured, rerun the helper with `--vpn-dns` to supply
known-good resolvers (for example the same addresses you can reach via `ping`).
This quickly proves whether name resolution is the root cause before you adjust
the `.ovpn` inventory or runtime configuration. Once you confirm the addresses
that work reliably, add them to the `vpn_dns_fallback` array in
`nexus_config.json` (or pass them to `NexusRuntime(vpn_dns_fallback=...)`) so the
production runtime benefits from the same resolver override.

#### Test prompts for `debug_vpn_proxy.py`

The forthcoming `scripts/debug_vpn_proxy.py` helper leans on the proxy stack,
so keep its behaviour aligned with the unit tests below. Each entry lists the
`pytest` prompt to run alongside the scenario it validates:

| Prompt | Scenario exercised |
| --- | --- |
| `pytest tests/test_proxy_controller.py::test_wrap_transaction_injects_defaults` | Confirms proxy wrapping populates retry metadata, history, and region hints for synthetic requests. |
| `pytest tests/test_proxy_controller.py::test_execute_transaction_records_history` | Verifies proxy execution records `proxy.execute` events and returns controller results. |
| `pytest tests/test_proxy_controller.py::test_wrap_transaction_redistributes_port` | Ensures ingress redistribution selects the expected target port before forwarding. |
| `pytest tests/test_proxy_controller.py::test_proxy_controller_status_flags_missing_endpoints` | Checks the status summary surfaces regions that lack any resolved VPN endpoints. |
| `pytest tests/test_proxy_controller.py::test_proxy_pipeline_reaches_connection_executor` | Exercises the full proxy→transaction→connection pipeline, proving the executor receives staged transactions. |
| `pytest tests/test_proxy_executor.py::test_proxy_executor_dry_run_short_circuit` | Validates the executor short-circuits in dry-run mode without touching downstream controllers. |
| `pytest tests/test_proxy_executor.py::test_proxy_executor_delegates_to_controller` | Confirms non-dry-run invocations delegate to the configured controller. |
| `pytest tests/test_proxy_listener.py::test_proxy_listener_processes_request` | Sends an HTTP request through the listener to ensure wrapping, queuing, and execution succeed end-to-end. |
| `pytest tests/test_proxy_listener.py::test_proxy_listener_queue_drop_returns_error` | Simulates queue saturation and expects the listener to emit a structured overload response. |
| `pytest tests/test_proxy_listener.py::test_proxy_listener_returns_structured_error_on_failure` | Forces controller failures and confirms the response body includes diagnostic metadata. |
| `pytest tests/test_proxy_listener.py::test_proxy_listener_healthcheck_get_returns_status` | Exercises the `/health` GET path so status telemetry remains accurate. |
| `pytest tests/test_proxy_listener.py::test_proxy_listener_healthcheck_head_is_empty` | Ensures the HEAD variant returns the correct headers while omitting a body. |
| `pytest tests/test_proxy_listener.py::test_proxy_listener_healthcheck_path_is_normalised` | Verifies extra path segments on the health endpoint are normalised rather than treated as errors. |
| `pytest tests/test_proxy_listener.py::test_proxy_listener_healthcheck_reports_degraded_status` | Checks degraded registry conditions bubble up via the health response. |
| `pytest tests/test_proxy_listener.py::test_proxy_listener_handles_unexpected_listener_errors` | Injects unexpected listener exceptions and confirms the 500 response preserves traceability. |

Example configuration shared in support requests:

```ovpn
#####################################################################################
#  This file is automatically generated by LJPc                                     #
#  Please take a look at https://github.com/Lars-/PIA-servers for more information  #
#####################################################################################

client
dev tun
proto udp
remote 156.146.41.10 1198
resolv-retry infinite
nobind
persist-key
persist-tun
cipher aes-128-cbc
auth sha1
tls-client
remote-cert-tls server

compress
verb 1
reneg-sec 0
<crl-verify>
-----BEGIN X509 CRL-----
MIICWDCCAUAwDQYJKoZIhvcNAQENBQAwgegxCzAJBgNVBAYTAlVTMQswCQYDVQQI
EwJDQTETMBEGA1UEBxMKTG9zQW5nZWxlczEgMB4GA1UEChMXUHJpdmF0ZSBJbnRl
cm5ldCBBY2Nlc3MxIDAeBgNVBAsTF1ByaXZhdGUgSW50ZXJuZXQgQWNjZXNzMSAw
HgYDVQQDExdQcml2YXRlIEludGVybmV0IEFjY2VzczEgMB4GA1UEKRMXUHJpdmF0
ZSBJbnRlcm5ldCBBY2Nlc3MxLzAtBgkqhkiG9w0BCQEWIHNlY3VyZUBwcml2YXRl
aW50ZXJuZXRhY2Nlc3MuY29tFw0xNjA3MDgxOTAwNDZaFw0zNjA3MDMxOTAwNDZa
MCYwEQIBARcMMTYwNzA4MTkwMDQ2MBECAQYXDDE2MDcwODE5MDA0NjANBgkqhkiG
9w0BAQ0FAAOCAQEAQZo9X97ci8EcPYu/uK2HB152OZbeZCINmYyluLDOdcSvg6B5
jI+ffKN3laDvczsG6CxmY3jNyc79XVpEYUnq4rT3FfveW1+Ralf+Vf38HdpwB8EW
B4hZlQ205+21CALLvZvR8HcPxC9KEnev1mU46wkTiov0EKc+EdRxkj5yMgv0V2Re
ze7AP+NQ9ykvDScH4eYCsmufNpIjBLhpLE2cuZZXBLcPhuRzVoU3l7A9lvzG9mjA
5YijHJGHNjlWFqyrn1CfYS6koa4TGEPngBoAziWRbDGdhEgJABHrpoaFYaL61zqy
MR6jC0K2ps9qyZAN74LEBedEfK7tBOzWMwr58A==
-----END X509 CRL-----
</crl-verify>

<ca>
-----BEGIN CERTIFICATE-----
MIIFqzCCBJOgAwIBAgIJAKZ7D5Yv87qDMA0GCSqGSIb3DQEBDQUAMIHoMQswCQYD
VQQGEwJVUzELMAkGA1UECBMCQ0ExEzARBgNVBAcTCkxvc0FuZ2VsZXMxIDAeBgNV
BAoTF1ByaXZhdGUgSW50ZXJuZXQgQWNjZXNzMSAwHgYDVQQLExdQcml2YXRlIElu
dGVybmV0IEFjY2VzczEgMB4GA1UEAxMXUHJpdmF0ZSBJbnRlcm5ldCBBY2Nlc3Mx
IDAeBgNVBCkTF1ByaXZhdGUgSW50ZXJuZXQgQWNjZXNzMS8wLQYJKoZIhvcNAQkB
FiBzZWN1cmVAcHJpdmF0ZWludGVybmV0YWNjZXNzLmNvbTAeFw0xNDA0MTcxNzM1
MThaFw0zNDA0MTIxNzM1MThaMIHoMQswCQYDVQQGEwJVUzELMAkGA1UECBMCQ0Ex
EzARBgNVBAcTCkxvc0FuZ2VsZXMxIDAeBgNVBAoTF1ByaXZhdGUgSW50ZXJuZXQg
QWNjZXNzMSAwHgYDVQQLExdQcml2YXRlIEludGVybmV0IEFjY2VzczEgMB4GA1UE
AxMXUHJpdmF0ZSBJbnRlcm5ldCBBY2Nlc3MxIDAeBgNVBCkTF1ByaXZhdGUgSW50
ZXJuZXQgQWNjZXNzMS8wLQYJKoZIhvcNAQkBFiBzZWN1cmVAcHJpdmF0ZWludGVy
bmV0YWNjZXNzLmNvbTCCASIwDQYJKoZIhvcNAQEBBQADggEPADCCAQoCggEBAPXD
L1L9tX6DGf36liA7UBTy5I869z0UVo3lImfOs/GSiFKPtInlesP65577nd7UNzzX
lH/P/CnFPdBWlLp5ze3HRBCc/Avgr5CdMRkEsySL5GHBZsx6w2cayQ2EcRhVTwWp
cdldeNO+pPr9rIgPrtXqT4SWViTQRBeGM8CDxAyTopTsobjSiYZCF9Ta1gunl0G/
8Vfp+SXfYCC+ZzWvP+L1pFhPRqzQQ8k+wMZIovObK1s+nlwPaLyayzw9a8sUnvWB
/5rGPdIYnQWPgoNlLN9HpSmsAcw2z8DXI9pIxbr74cb3/HSfuYGOLkRqrOk6h4RC
OfuWoTrZup1uEOn+fw8CAwEAAaOCAVQwggFQMB0GA1UdDgQWBBQv63nQ/pJAt5tL
y8VJcbHe22ZOsjCCAR8GA1UdIwSCARYwggESgBQv63nQ/pJAt5tLy8VJcbHe22ZO
sqGB7qSB6zCB6DELMAkGA1UEBhMCVVMxCzAJBgNVBAgTAkNBMRMwEQYDVQQHEwpM
b3NBbmdlbGVzMSAwHgYDVQQKExdQcml2YXRlIEludGVybmV0IEFjY2VzczEgMB4G
A1UECxMXUHJpdmF0ZSBJbnRlcm5ldCBBY2Nlc3MxIDAeBgNVBAMTF1ByaXZhdGUg
SW50ZXJuZXQgQWNjZXNzMSAwHgYDVQQpExdQcml2YXRlIEludGVybmV0IEFjY2Vz
czEvMC0GCSqGSIb3DQEJARYgc2VjdXJlQHByaXZhdGVpbnRlcm5ldGFjY2Vzcy5j
b22CCQCmew+WL/O6gzAMBgNVHRMEBTADAQH/MA0GCSqGSIb3DQEBDQUAA4IBAQAn
a5PgrtxfwTumD4+3/SYvwoD66cB8IcK//h1mCzAduU8KgUXocLx7QgJWo9lnZ8xU
ryXvWab2usg4fqk7FPi00bED4f4qVQFVfGfPZIH9QQ7/48bPM9RyfzImZWUCenK3
7pdw4Bvgoys2rHLHbGen7f28knT2j/cbMxd78tQc20TIObGjo8+ISTRclSTRBtyC
GohseKYpTS9himFERpUgNtefvYHbn70mIOzfOJFTVqfrptf9jXa9N8Mpy3ayfodz
1wiqdteqFXkTYoSDctgKMiZ6GdocK9nMroQipIQtpnwd4yBDWIyC6Bvlkrq5TQUt
YDQ8z9v+DMO6iwyIDRiU
-----END CERTIFICATE-----
</ca>

disable-occ
```

For production parity while running the full Nexus runtime, you can enable the
same connection-flow tracer by exporting `NEXUS_TRACE_CONNECTION_FLOW=1` before
starting the service. The runtime will attach the tracer to its
`ConnectionExecutor` instance and print the invocation order (connect, spawn,
execute, disconnect) once shutdown completes, which you can compare directly
against `scripts/debug_vpn_flow.py --trace-flow` output.


---

## Nexus CLI

To simplify day-to-day operations, Nexus provides a single command-line
interface that walks you through configuring, bootstrapping, and supervising the
runtime. Invoke it via the module entry point (from the project root run
`PYTHONPATH=. python -m nexus.cli`) or directly execute the script:

```bash
python cli.py --help
```

Key subcommands:

- `setup`: create a default `nexus_config.json` and ensure supporting
  directories (e.g., logs) exist. Use `--force` to overwrite an existing file.
- `configure`: launch an interactive wizard (or honour CLI flags when run with
  `--non-interactive`) to customise ports, redistribution, metrics, and dry-run
  preferences.
- `run`: start the runtime once using the specified configuration file.
- `autorun`: continuously supervise the runtime and restart it after unexpected
  exits. Flags such as `--restart-delay` and `--max-restarts` control the
  supervisor's behaviour.

All commands honour `--config` to select an alternative configuration path,
making it easy to manage multiple environments. Replace `python cli.py` with
`PYTHONPATH=. python -m nexus.cli` if you prefer module-style invocation.

---

## Architecture by Module

### Proxy Layer

| Component | Path | Purpose |
|-----------|------|---------|
| `ProxyListener` | `proxy/proxy_listener.py` | Accepts inbound aiohttp requests, performs backpressure control via `AsyncQueue`, and forwards raw payloads to the controller. Handles structured error responses when queues are saturated. |
| `ProxyController` | `proxy/proxy_controller.py` | Chooses the appropriate wrapper, injects canonical metadata (UUIDs, timestamps, retry settings), invokes the transaction pipeline, and unwraps responses into raw HTTP bytes. Propagates dry-run state to downstream components. |
| `ProxyExecutor` | `proxy/proxy_executor.py` | Bridges proxy-level transactions to the `TransactionController`; provides a dry-run shortcut that simulates success without hitting the rest of the stack. |

### Wrappers

- **BaseWrapper** (`wrappers/base_wrapper.py`): Defines the canonical transaction schema, injects defaults, and performs result validation.
- **HTTPWrapper** (`wrappers/http_wrapper.py`): Implements HTTP-specific wrap/unwrap logic, preserving HTTP invariants such as the `Host` header and content length.

Wrappers expose `set_dry_run` so they can toggle validation or simulated behaviours consistently.

### Controllers

| Component | Responsibilities |
|-----------|------------------|
| `TransactionController` | Orchestrates per-transaction state machine, enforces retry/idempotency rules, records attempts via the tracer, and exposes aggregated metrics through `transaction_metrics()`. |
| `ConnectionController` | Maintains per-region queues, selects VPN endpoints based on registry scoring, coordinates retries/swaps, and records outcomes through the connection tracer. |

Both controllers inherit from `BaseController` for queue management, retry helpers, and lifecycle controls (`status`, `shutdown`, `restart`).

### Executors

- **TransactionExecutor** (`executors/transaction_executor.py`): Converts transaction requirements into connection queue submissions, handling retry/back-off with configurable policies.
- **ConnectionExecutor** (`executors/connection_executor.py`): Manages the VPN lifecycle (connect/disconnect/inject credentials). In dry-run mode it synthesises latency and success responses; otherwise it would invoke an OpenVPN client using credentials provided at runtime.

Executors inherit shared behaviour from `BaseExecutor`, including queue processing, retry wrappers, and timeout handling.

### Tracers

- **TransactionTracer** (`tracers/transaction_tracer.py`): Buffers attempt and result records, writes to the database (unless dry-run without an injected handler), and aggregates metrics such as success rate and average latency.
- **ConnectionTracer** (`tracers/connection_tracer.py`): Records connection events, maintains metrics for Prometheus/Graphana, diagnoses drops, and feeds data back into the VPN registry scoring system.

Both tracers extend `BaseTracer`, which provides async queueing, worker lifecycle management, and structured error helpers.

### Utilities

| Utility | Path | Highlights |
|---------|------|-----------|
| `VPNRegistry` | `utilities/vpn_registry.py` | Discovers regions/endpoints, tracks adaptive scores with exponential smoothing, and provides ordered endpoint selection respecting freshness bonuses. |
| `VPNPopulator` | `utilities/vpn_populator.py` | Synchronises `.ovpn` files from external manifests with dry-run support, SHA-256 hashing, and concurrency limits. |
| `CredentialsStore` | `utilities/credentials_store.py` | Thread-safe in-memory credential cache with dry-run flag for future secure store integration. |
| `Logger` facade | `utilities/logger.py` | Centralised Loguru-based logger with consistent field names for downstream metrics pipelines.

### Database

- **DBHandler** (`database/db_handler.py`): SQLite-backed persistence layer supporting shared in-memory DSNs for dry-run usage. Provides asynchronous wrappers for `write`, `batch_write`, `read`, and schema migration metadata.
- **DBMapper** (`database/db_handler.py`): Maps tracer payloads into concrete row structures (`transaction_attempt`, `connection_event`, `transaction_result`).
- **DBInfo**: Lightweight structure storing DB path and schema version.

---

## Asynchronous Flow

The pipeline strictly follows the JSON spec ordering:

1. `ProxyListener.on_request_received`
2. `ProxyController.wrap_transaction`
3. `TransactionController.receive_wrapped_transaction`
4. `TransactionController.dispatch_to_executor`
5. `TransactionExecutor.execute_transaction`
6. `ConnectionController.queue_transaction`
7. `ConnectionExecutor.perform_connection`
8. `ConnectionController.report_result`
9. `ConnectionTracer.record_connection_status`
10. `TransactionController.receive_execution_result`
11. `TransactionTracer.record_transaction_result`
12. `ProxyController.unwrap_result`
13. `ProxyListener.send_response`

Queues (`AsyncQueue`) enforce module-specific `max_size`, `concurrency`, and `backpressure` policies (block, drop, or retry), ensuring backpressure is consistently applied across the stack.

---

## Request Flow Diagram

```mermaid
flowchart LR
    A[Client Request] -->|HTTP/SOCKS| B(ProxyListener)
    B --> C{Queue Policy}
    C -->|accepted| D[ProxyController.wrap_transaction]
    D --> E[TransactionController.receive_wrapped_transaction]
    E --> F{Retry & Timeout}
    F -->|dispatch| G[TransactionExecutor.execute_transaction]
    G --> H[ConnectionController.queue_transaction]
    H --> I[ConnectionExecutor.perform_connection]
    I --> J[ConnectionController.report_result]
    J --> K[ConnectionTracer.record_connection_status]
    J --> L[TransactionController.receive_execution_result]
    L --> M[TransactionTracer.record_transaction_result]
    L --> N[ProxyController.unwrap_result]
    N --> O[ProxyListener.send_response]

    K --> P[VPNRegistry.update_scoring_metrics]
    M --> Q[TransactionController.transaction_metrics]

    subgraph Observability
        K -.-> R[Prometheus Collector]
        M -.-> R
        R -.-> S[Metrics Server / Prometheus]
    end

    subgraph Feedback
        P -.-> H
        Q -.-> F
    end
```

The diagram captures the primary control-flow, the observability branch feeding
Prometheus/Grafana, and the feedback loops that adjust endpoint selection and
retry policies based on accumulated telemetry.

---

## Dry-Run Behaviour

Dry-run switches are available on every major module. When `dry_run=True` (default):

- Network operations are stubbed (e.g., `ConnectionExecutor.perform_connection` returns synthetic success).
- Database writes are skipped unless an external handler is injected.
- Log messages remain structured but note the dry-run flag for observability.

The dry-run status cascades from the proxy layer down the dependency graph so the entire pipeline can be toggled with a single setting.

---

## Logging, Metrics, and Feedback Loops

- **Structured Logging**: `utilities/logger.get_logger` binds module, transaction ID, endpoint, and dry-run flags. Log files rotate automatically (`nexus_debug.log`, `nexus_info.log`).
- **Tracers & DB**: Transaction/connection tracers buffer payloads and persist them via `DBHandler`. In dry-run mode without an external handler they still maintain in-memory aggregates.
- **Feedback Loops**:
  - `ConnectionTracer.aggregate_connection_metrics` feeds into `VPNRegistry.update_scoring_metrics`.
  - `TransactionTracer.aggregate_transaction_metrics` is exposed through `TransactionController.transaction_metrics()` for higher-level decision making.
- **Prometheus Hooks**: `ConnectionTracer` can forward metrics to a Prometheus-compatible collector if provided.

---

## Testing Strategy

The project ships with a comprehensive pytest suite covering:

- **Unit tests**: Wrappers, proxy components, controllers, executors, tracers, and utilities.
- **Async behaviour**: Queue backpressure, cancellation, concurrency stress.
- **Integration**: Full proxy → controller → executor → tracer → database flow, including dry-run and endpoint swap scenarios.
- **Failure simulation**: Latency spikes, connection drops, HTTP 5xx cascades, credential failure paths.

All tests pass under Python 3.13 with the provided fixture configuration (`pytest-asyncio` in strict mode).

---

## Running the Test Suite

From the project root:

```bash
pip install -r requirements.txt  # if dependencies are required
pytest
```

To exercise a subset (for example integration tests only):

```bash
pytest tests/test_integration.py
```

Logs are emitted to the console and written to rotating files in the repository root; review them for additional telemetry during test runs.

### Diagnostics CLI

Install the project in editable mode to expose the bundled diagnostics entry point:

```bash
pip install -e '.[test]'
nexus-diagnostics diagnostics --include-optional
```

The tool provides four core commands:

- `diagnostics`: Inspect Python/runtime metadata and verify that required dependencies are importable.
- `test`: Invoke the pytest suite (pass additional flags after `--`).
- `smoke`: Start the Nexus runtime in dry-run mode to confirm it can boot and shut down cleanly.
- `container`: Build a Debian-based Docker image and execute the test workflow inside the container.

All commands support a `--json` flag for machine-readable output.

### Containerised feedback loop

For a reproducible environment that avoids managing local dependencies, launch the diagnostics container:

```bash
nexus-diagnostics container
```

The command performs the following steps:

1. Builds the Docker image declared in `docker/Dockerfile.debian` (Debian bookworm + Python 3.11 virtualenv).
2. Mounts your working copy into `/workspace` inside the container.
3. Installs Nexus in editable mode with the `[test]` extra and runs `pytest` with any forwarded flags.

Forward additional pytest flags after `--`:

```bash
nexus-diagnostics container -- -k smoke
```

To open an interactive shell in the prepared environment, override the command executed in the container:

```bash
nexus-diagnostics container --command bash
```

The Docker image uses a persistent virtual environment at `/opt/nexus-venv`, so subsequent runs reuse installed wheels while still executing tests against your live source tree.

#### Manual Docker workflow

If you prefer to interact with Docker directly, the repository ships the required artefacts in `docker/`:

```bash
# From the repository root
docker build -f docker/Dockerfile.debian -t nexus-tests .
# Runs `pytest -q` by default inside the prepared virtual environment
docker run --rm -t nexus-tests
```

On Windows hosts Docker Desktop occasionally switches to the Windows container
engine, which leaves the Linux engine unreachable and produces errors such as
`open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file
specified`. The message indicates the Linux engine's named pipe is missing,
which happens when Docker Desktop is running the Windows engine or has not yet
started its backend service. Use the bundled PowerShell helper to switch back
to the Linux engine and execute the build in one step:

```powershell
powershell -ExecutionPolicy Bypass -File docker/run-tests.ps1
```

Pass `-SkipRun` to build the image without starting the container, or forward a
custom `DockerCli.exe` path via `-DockerCliPath` when Docker Desktop is not
installed in the default location.

To reuse your local checkout without rebuilding the image for every change, mount the project directory and request an interactive shell:

```bash
docker run --rm -it -v "$(pwd)":/workspace nexus-tests bash
pytest -q
```

> **Windows note:** The Docker build sanitises the container entrypoint by stripping any Windows-style carriage returns. You can
> therefore clone the repository with default Git settings on Windows and still run the Linux container without manual edits.
> Use `docker/run-tests.ps1` when Docker Desktop reports connectivity errors to
> the Linux engine.

The build context honours `.dockerignore`, keeping images lean while still capturing all Python modules and test fixtures required for editable installs.

#### Running the runtime inside Docker

The same image can launch the Nexus runtime so you can route traffic through a
container without installing dependencies locally. A dry-run configuration
tailored for containers lives at `docker/nexus_runtime.docker.json` and exposes
an HTTP proxy listener on port `8080` plus Prometheus metrics on `9102`.

Build the image as usual, then override the container command to start the
runtime and publish the ports you want to reach from the host:

```bash
docker build -f docker/Dockerfile.debian -t nexus-tests .
docker run --rm -it \
  -p 8080:8080 \
  -p 9102:9102 \
  nexus-tests \
  nexus-runtime docker/nexus_runtime.docker.json
```

The runtime stays in dry-run mode, so you can forward requests to the container
and observe how Nexus processes them without touching external VPN endpoints.
Pass your own configuration file (mounted via `-v`) to exercise different port
maps, disable dry-run, or enable additional features.

---

## Extensibility Notes

- **New Protocols**: Implement a subclass of `BaseWrapper` and register it with the `ProxyController` wrapper registry. Ensure the subclass honours validation and dry-run semantics.
- **Additional VPN Providers**: Extend `VPNPopulator` by adding provider-specific fetchers that return manifest hashes. The registry will automatically ingest new `.ovpn` files after sync.
- **Alternative Persistence**: Inject a custom `DBHandler` into tracers for non-SQLite backends. The mapper interface keeps payloads uniform.
- **Observability Pipelines**: Supply a Prometheus collector to `ConnectionTracer` or bind additional sinks through the metric callback hook.

The project avoids absolute paths (relative to `transaction_system/regions`) and adheres to consistent camelCase naming so new modules can integrate without violating the ontology.

---

## Running as a Daemon

To operate Nexus as a background service on a dedicated host:

1. Copy `nexus_config.sample.json` to `/etc/nexus/config.json` (or another
   writable location) and adjust the port map, dry-run flag, and metrics server.
2. Create a virtual environment and install dependencies as described above.
3. Author a service script that loads the configuration via
   `NexusRuntime.from_config`. A simple `systemd` unit might look like:

   ```ini
   [Unit]
   Description=Nexus Transaction Router
   After=network.target

   [Service]
   WorkingDirectory=/opt/nexus
   ExecStart=/opt/nexus/.venv/bin/python -m nexus.runtime_service /etc/nexus/config.json
   Restart=on-failure
   User=nexus

   [Install]
   WantedBy=multi-user.target
   ```

   where `nexus/runtime_service.py` is a tiny wrapper that reads the config and
   calls `run_forever()`.
4. Enable the metrics server (`"metrics_server": {"enabled": true, ...}`) and
   point Prometheus at `http://<server>:<port>/`. Grafana dashboards can then
   visualise the exported `nexus_*` metrics.
5. Update credentials or port mappings by editing the configuration file and
   restarting the service. The runtime rehydrates all dependencies on startup so
   the service autonomously maintains its state across restarts.

With these steps the runtime behaves like a daemon, brokering requests from
client machines and continuously exposing observability endpoints.

---

## Summary

Nexus encapsulates a fully asynchronous transaction pipeline with deterministic queuing, adaptive retries, and telemetry-first design. The dry-run default makes it safe to iterate rapidly, while the structured tracer/database layers ensure future production deployments can capture the high-fidelity metrics required for intelligent routing and diagnostics.
