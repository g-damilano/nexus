# Direct-server qualification receipt — ND-06 legs + routing-gate probe (2026-12-20)

Scope: host 192.168.1.16 (Debian 13 trixie, x86_64, systemd 257), post-reboot state. This receipt records: (a) ND-06 first-sign-in journey against the current-HEAD build, (b) ND-06 reboot leg, (c) ND-06 client-routing leg verdict (NOT_RUN — product-architecture gate) with a zero-mutation deployment-equivalence probe, (d) wheel-provenance custody-gap disclosure and its resolution, (e) running-service-unit count reconciliation, (f) host anomalies A1–A4 with dispositions, (g) a login-contract correction. It is not a release publication and not a merge into main. Prior receipt: docs/web-control-centre/direct-server-deployment-receipt-20261220.md (purge + requalify + install of artifact-v5, superseded below).

## 1. Current-HEAD rebuild and install (context for the journey)
The previously deployed build (source 518760cb…, wheel 302b52d1…) predates HEAD and lacked the password-first endpoints. A current-HEAD rebuild was executed from raw-blob HEAD extraction (4e24555c…): wheel nexus_router-0.1.0-py3-none-any.whl sha256 ac97df09d4f1d02797568d9202e892cf723c66e6de78a66b048ab169aaf23640 (446,060 B, 118 members); deb nexus-server_0.1.0+candidate.a5e72d51e097_all.deb sha256 e79f6f755bd12a09b4662988fc8da0f8637754e6b5c55104df996584181e0126 (443,436 B). Offline build, v2 proof, builder output, repo-v2 container replay PASS (PASS_NATIVE_DEB_PAYLOAD_AND_INSTALLED_CURRENT_MANAGEMENT); /proof/replay.py byte-identity 5b76e124… verified. Purge by design never removes the nexus-management system account, so a post-purge install is refused ("Existing Nexus service identity found; no account adoption is allowed"); the completed precedent path (purge2-results/run-steps.ps1 steps 08a–10: userdel -r nexus-management, groupdel [exit 6 benign — primary group auto-removed], daemon-reload, reset-failed) was applied. Install exit 0; ii nexus-server 0.1.0+candidate.a5e72d51e097; release-dir wheel digest match ac97df09…; journal 0 tracebacks; helper exit 0; loopback-only bind; portfolio-control-tower untouched.

## 2. Wheel-provenance custody-gap disclosure and resolution
docs/web-control-centre/evidence/direct-server-command-v1/REVIEW.md:15 pre-flagged a wheel-origin custody risk: the deployed wheel's origin was not recorded in the original command-v1 evidence chain. The rebuild resolves this: the new wheel ac97df09… was built from raw-blob HEAD extraction of 4e24555c…, its digest was verified host-side in the release dir, and the installed build passed the first-sign-in journey (§3). No source-equivalence claim is made in committed documents; the custody gap is closed by this rebuild's provenance record.

## 3. ND-06 first sign-in journey — PASS (2026-12-20)
Evidence: H:\NexusQualification\direct-server-native-v1\head-rebuild-install-results\ (23 files, secret-audited — password and tokens never written). Journey: GET / 200 + /api/auth mode=setup; negative probes 403 (evil Origin, cross-site Sec-Fetch-Site); POST /api/admin/initialise 200 (password not echoed); post-init /status 200, /api/auth mode=password remember_days=30, /api/session 200, /api/status 200, login screen shown, setup-reopen probe 401; fresh state files admin-auth.json + admin-password-required, no legacy bootstrap-token. Admin password held chat-only (never in repo or evidence).

## 4. ND-06 reboot leg — PASS (2026-12-20)
Evidence: H:\NexusQualification\direct-server-native-v1\reboot-leg-results\ (36 files: 33 numbered logs 01–33d + _helper.ps1 + _poll.ps1 + SUMMARY.md; secret-audited). Timeline: baseline boot 2026-12-06 21:49:01 → detached reboot trigger 00:32:10 UTC → new boot 2026-12-20 00:33:08 (~58 s downtime). All checks PASS: nexus-management auto-started active+enabled with NO manual start (key ND-06 check); bind loopback-only 127.0.0.1:8766 (ss readback, python pid=757); host + tunnel health 200 via /health; app login 200 (token redacted); authenticated /api/status 200; portfolio-control-tower Up/healthy; failed units unchanged (same 2 known pre-existing, no NEW failures); journal for current boot a single clean "Started nexus-management.service" line — the Dec 6 / Dec 19 "Cannot start local management… port is occupied" signature did NOT recur; dpkg still ii.

### 4a. Anomalies A1–A4 (recorded, dispositions)
- A1 — /api/health → 401 is a path defect, not a service defect: the app registers /health at server.py:1865 and the public set is {"/", "/health", "/status", "/api/login", "/api/auth"} at server.py:904; /api/health is unregistered, so the protect middleware 401s it. Correct public health is /health → 200. Future evidence must use /health.
- A2 — nextcloud-nextcloud-1 Exited(2) post-reboot (ExitCode=2, Restart=always, OOMKilled=false, ~0.75 s fast crash). Independent of nexus; outside the ND-06 watchlist; NOT touched; recorded for separate investigation.
- A3 — boot device-unit timeout dev-disk-by-uuid-52d42d48-… (stale UUID disk reference). Did not block nexus; verify/clean fstab separately.
- A4 — transient post-boot states self-resolved (sparkyfitness-server restart loop, homarr unhealthy — known pre-existing, untouched).

## 5. ND-06 client-routing leg — NOT_RUN (product-architecture gate)
Verdict: the routing leg is NOT executable against the deployed build. This is a product gap (the ND-05 qualification/runtime-binding wiring remainder), not a host-state failure. No routing qualification is claimed; G06–G15 holds remain until the wiring increment closes the gate.

Code evidence chain (verified at HEAD 4e24555c… = deployed wheel source):
- bootstrap.py:363-365 calls create_app(state, port) with no control_factory argument.
- server.py:801 create_app has control_factory=None default; server.py:606 builds ManagedServiceControl(self.store, state.profiles_path) with no adapter.
- service_control.py:184 — adapter=None yields runtime_binding "unavailable"; :185-189 — no qualification acquirer yields qualification_acquisition "unavailable"; :207 — non-stop acts return live_runtime_unavailable (also :387 blocker).
- integration.py:156 build_managed_control and qualification.py:67 QualificationAcquirer have zero callers/instantiation sites in src/ (library-only; the docstring reserves them for a "future authorized qualification component").
- server.py route table (1862-1904) has zero qualification/probe endpoints.
- probe_service.py:255-267 is a separate opt-in PolicyFile-gated CLI ("separately qualified Linux only"), not installed or enabled by the deb.

Zero-mutation deployment-equivalence probe (evidence: H:\NexusQualification\direct-server-native-v1\routing-gate-probe-results\, 12 files, secret-audited; window 2026-12-20 00:37:19Z–00:41:30Z; zero host mutations — all GETs plus one session-establishing login POST; two prior diagnostic attempts were rejected server-side by their own gates before any state change):
- GET /health → 200 {"management": "available"}.
- GET /api/auth → 200 {"mode": "password", "remember_days": 30}.
- POST /api/login → 200 (session established; token in memory only).
- GET /api/service-control → 200, verbatim snapshot: {"control_revision": 0, "configuration_revision": "c60b272b1225da1ea03f6b44cfb99373a91e578778ae12a75923aa00534d0223", "configuration_state": "available", "runtime_binding": "unavailable", "qualification_acquisition": "unavailable", "services": []} — matches the source chain above; services: [] is consistent with no services configured (per-service records/blockers live inside services[] entries).
- GET /api/status → 200; keys management/runtime_observation/services; values available / not_collected / {}; no credential-like keys.
- GET /api/inventory → 200 {"endpoints": [], "live_verification": "not_run"}.
- GET /api/configuration → 200; keys recorded only (revision:String, services:Object[], state:String, runtime_applied:Boolean).

## 6. Login-contract correction (discovered during the probe)
The deployed build's POST /api/login accepts body {password, remember} (not username+password), returns {authenticated, csrf, session} in the JSON body (not an X-Nexus-Session response header), and requires an Origin header (server.py protect(), :913-915; invalid-body gate :1924-1925). The source-governed contract was used for the probe and is recorded in 03-login.log. This corrects the prior working assumption about the auth mechanics; no cookies are set, authenticated GETs use the X-Nexus-Session header, mutations use X-Nexus-CSRF.

## 7. Running-service-unit count reconciliation (measured only)
Current measured (probe, post-reboot): 38 loaded units listed — both command variants (systemctl list-units --type=service --state=running [--plain] --no-pager | tail -n1), single-session recheck 08c 38/38 with full listing (nexus-management.service present and active). Earlier claims (head-rebuild-install-results, read-only): 42 (step8-final-snapshot.txt:9, snapshot dated 2026-12-20 00:22:52 UTC, post-install pre-reboot); 42 (step5-install-verification.txt:49); 41 (step4b-diagnose.txt:39); 40 (step1-preflight.txt:26, step2-purge.txt:95). Discrepancy 42 → 38 = −4 over ~16 minutes spanning a reboot: EXPLAINED (different measurement time/method), with a documented reservation — the earlier evidence records bare counts but not the command used, so method equivalence is inferred, not proven; the host demonstrably exhibits second-scale unit churn (39↔38 observed within ~1 s between 08a/08b), and a reboot naturally changes the running-service set. No unexplained anomaly remains. All count claims in this receipt use measured values only.

## 8. Open items after this increment
- ND-05 qualification/runtime-binding wiring increment: closes the routing gate (build_managed_control/QualificationAcquirer wiring + probe/qualification endpoints); required before any routing-leg qualification. This is the next bounded slice.
- G06–G15 remain HOLD until live qualification completes (first sign-in + reboot legs now closed; routing NOT_RUN).
- LAN exposure: SSH tunnel is the qualified path for now; any bind change to 0.0.0.0 requires requalification.
- Owner-authorized local Docker preview NOT RESPONDING (http://127.0.0.1:8765/api/status failed twice): preview-replayable items (H4/H10/H14 partial, D02 sanitized-status probe) wait for bring-up; H01/H02/Q01–Q03 register blocks gated on it.
- Image-level docker build/run qualification (ND-03 image gate): PENDING AUTHORIZATION.
- No-login profile enablement (ND-01 target): PENDING AUTHORIZATION.
- ND-09 reviewer/end-to-end unit: explicit human/reviewer outcome gap.
- Held items unchanged: H12 full-population reds (10 hash-pin + 8 loguru, pre-existing, proven at HEAD); nexus_config.json credential literals (×2) + git-history scrubbing/rotation (separate authority); native method authority G00/G17; E01/E04 hold substance; producer sealed T6/N216 cohort unreplayable; provider deep remainder (O-PROT-1 provider_setup.py changes held, O-DEP-8, SL-5c).
- Host-side observations needing separate authority (recorded, untouched): nextcloud-nextcloud-1 Exited(2) fast crash (A2); stale dev-disk-by-uuid-52d42d48-… boot device-unit timeout (A3, fstab cleanup).

This receipt cites evidence outside the repo by path; no secrets, no credentials, no private logs are committed here.