# Independent direct-server package review

## Initial architecture decision — 2026-12-06

**ACCEPT WITH REQUIRED CORRECTIONS for bounded developer packaging work; NOT accepted as a supported installation or release.** A native `.deb` containing the retained application wheel, a management-only unit and offline maintainer scripts is a legitimate minimal route to `sudo apt install ./artifact.deb`. A separate deployment GUI, new application engine, bootstrap framework or privileged web helper is unnecessary.

Scope: independent static architecture/source review only. No tests, Docker, token reads, service operations or host configuration changes performed. Builder/source/tests for this increment did not yet exist when this assessment was written. Parent reports HEAD `5dba81a7d985eea54761879da3d9136f5b2020b4`, remote verification, pinned private directive recovery and 37 baseline passes; these are **parent-provided**, not independently replayed here. A read-only `git rev-parse HEAD` failed with Git dubious ownership; no safe-directory configuration or workaround attempted. Private directive/native authority was not independently recovered by this reviewer; no native-method certification.

Read: repository AGENTS context; handoff, goal, deployment specification, design-system README, approach-validation procedure; canonical `src/nexus/management/service_packaging.py`, management unit/sysusers, bootstrap startup, `/health`, packaging review tests, and project dependencies. No GUI changes proposed, so visual replay is outside this increment.

## Essential corrections / acceptance conditions

1. **Boot persistence currently has a concrete source blocker.** `src/nexus/management/service_assets/nexus-management.service:1–30` has no `[Install]` / `WantedBy`. `systemctl enable` cannot establish the proposed boot persistence from this unit. Either make the smallest canonical asset change (mirror too), rebuild/requalify the wheel, or explicitly generate a narrowly documented package-owned boot-target link as an adapter without claiming the template itself supports enablement. Do not quietly modify rendered canonical bytes while continuing to claim exact wheel asset identity. Test the actual packaged linkage; shell syntax alone cannot establish it.

2. **Separate builder revision from wheel source provenance.** Wheel digest `302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33` identifies bytes, not their source commit or origin. Record retained wheel source checkpoint/evidence separately from current package-builder source. A `0.1.0+git.<source12>` version must explain which source it denotes. Verify the pinned wheel digest before building and before privileged installation; bind asset and wheel hashes in the manifest. A self-contained SHA manifest detects accidental changes, not authenticated origin. No public trust/release claim without separately authorized artifact distribution and origin verification.

3. **Fresh-install refusal and dpkg retry semantics are different.** Refuse upgrades/adoption before unpacking, including existing exact unit overrides/drop-ins, persistent state, release paths and user/group conflicts. But a failed `postinst configure` is commonly retried after files/account/venv already exist. Define safe same-package configure retry or an explicit non-destructive recovery limitation; do not treat retained state as disposable to make a retry pass. Never overwrite/reset keys or recursively chown/delete unknown state. Symlink checks must cover relevant parent components and dangling links, not just `-e` at leaves.

4. **Maintainer-script dispatch must respect dpkg's lifecycle.** Explicitly handle installation/configure/removal and reject unqualified upgrade paths; abort-install/abort-upgrade/deconfigure callbacks must not accidentally start or stop services. Restrict removal to the exact management unit owned by this package. Preserve state and locally created identity on remove/purge; disclose that a later install intentionally refuses preserved installations until qualified recovery exists. Do not hide stop/start errors or print success after failures.

5. **Readiness must not accept an unrelated listener.** Existing `/health` returns only `{"management":"available"}` (`server.py:333–334`). Require bounded HTTP timeouts, exact expected response, management unit active/nonzero MainPID and a stable successful observation after startup. A preexisting listener should cause a clear port-conflict failure, not a success URL. This still does not cryptographically prove process/listener identity; stronger provenance requires additional evidence, not a claim inferred from an HTTP 200. Check service activity after the HTTP result as well, since a failing bind may race against another responder.

6. **Pin the supported OS family and qualify the apt-managed environment.** `Architecture: all` covers package payload architecture, not universal Linux support. Declare an initial Debian-family distribution/version scope; check Python >=3.11, system-site dependency imports from the actual venv and `pip --no-index --no-deps` behavior. No build-time or install-time wheel execution as root beyond the intentionally privileged offline package installation procedure; suppress dependency downloads. Depending on `systemd-sysv` can cause init-system changes: reject a non-systemd host before any installation command and disclose the requirement. `preinst` alone is too late to promise apt made no prerequisite changes. No need for OpenVPN/TUN or live routing dependencies for management-only startup.

7. **Root paths and status helper must remain bounded.** Package code/unit/wheel/venv root-owned and not service-user writable; only StateDirectory writable by management, mode 0700. Use explicit fixed paths and sanitized executable resolution for privileged scripts. The helper must be read-only, accept no arbitrary path/command and print no token, key or logs. Use Python stdlib health checking if avoiding a new curl dependency. Do not install or activate probe units/policy as collateral.

8. **Make the first-access result usable without weakening protection.** Print the actual loopback URL only after readiness, fixed bootstrap-token file location, expiry/reissue instruction and explicit SSH local-forward guidance with placeholders. Never print token contents, public-bind instructions as defaults, or remote success without a tunnel. Fixed-port collision may remain an actionable refusal in this first slice; automatic alternate-port/configuration machinery is unnecessary. Record the normal protected token-copy step rather than implying the single apt command completes authentication or application setup.

## Minimum combined validation, not a new framework

- One deterministic build/readback cohort: actual `.deb` via native `dpkg-deb` parsing/extraction, ar/tar layout, modes/owners, allowlist, hashes, wheel source/builder provenance and shell syntax. Check repeat-build byte equality only under identical declared inputs.
- One shared negative-script cohort: non-systemd prerequisite refusal, occupied/existing installation and symlink conflicts; assert no changes before refusal. Dispatch/retry/state-preservation assertions can be static plus explicitly mocked lifecycle checks in the same cohort.
- Real PID1-systemd fresh installation/start/boot-persistence, dependency installation, UI/login and reboot/restart/removal remain required target acceptance. An isolated non-systemd container cannot qualify these. `--network none` can qualify artifact parsing/offline refusal, not apt dependency acquisition or a clean-host install.
- If no authorized systemd target is available, retain the candidate and exact evidence and mark direct-server delivery **HOLD**, not PASS. Do not launch a privileged container, provision a host or bypass guards to remove this hold.

## Deliberately deferred / too expensive for this slice

No general package framework, multi-distribution adapters, download/bootstrap hosting, release signing infrastructure, full synthetic systemd emulator, deployment GUI, native method recovery project, broad engine regression, or VPN tests. Safe upgrade/rollback remains a product requirement but may be explicitly unsupported/refused here; blocking upgrade is not qualification of safe update/rollback. Existing source-hash/offline package tests do not close fresh-host delivery or human acceptance.

## Review frontier

Earliest actionable defects: missing boot-enable linkage; ambiguous retained-wheel versus builder provenance; unspecified configure retry and dpkg callback behavior. Resolve these in the proposed builder/tests, then return the actual changed source, exact artifact/test evidence and receipt to **this same reviewer session** for one combined final static review. No new reviewer sessions needed. Review execution time/provider cost telemetry unavailable; no efficiency claim.

## Actual source review — 2026-12-06

**HOLD: native package acceptance pending two bounded source corrections.** The proposed isolated nonroot, network-disabled parsing/installed-application replay is an appropriate qualification scope, but must not be labelled accepted native deployment. Do not spend that replay on the known wrong endpoint; repair/rebuild first. This review does not itself authorize Docker execution.

Reviewed actual `scripts/package_linux_server.py`, all five `scripts/server-install-v1` executable/script files and `.gitattributes`, all 184 lines of `tests/test_linux_server_package.py`, the shared wheel inspector, and external `direct-server-native-v1/artifact/package.json`. Parent's 21 passing new tests and 37 baseline passes are reported evidence, not reviewer execution. Candidate metadata reports `nexus-server_0.1.0+candidate.8b7773c9c941_all.deb`, SHA256 `ea0bc1b569b6779fd02d478b5c72251d948091b1a3914afb1feb2db5c610bcb7`; this review has not independently hashed/extracted that `.deb`.

### Blocking concrete defects

1. **Health URL is incorrect, including in its test oracle.** `scripts/server-install-v1/nexus-server-status:49` requests `GET /api/health`; `tests/test_linux_server_package.py:163–164` explicitly asserts that same wrong path. The actual retained95 wheel's `nexus/management/server.py` has only `app.router.add_get("/health", health)` and exempts `/health`, not `/api/health`, from authentication. Independently confirmed by read-only ZIP entry reading of the exact retained wheel at `G:/NexusQualification/state-recreation-installed-v2/artifacts/nexus_router-0.1.0-py3-none-any.whl` using .NET ZIP APIs; no target code imported/executed or credentials read. The proposed package will never finish successful readiness against that unmodified application. **Fix:** use `/health`, repair the test oracle, and in the already planned real installed-wheel replay exercise the actual helper health contract as well as protected-route refusal. Keep the original failing/review evidence; rebuild package and update hashes.

2. **Existing unit override protection is incomplete.** `preinst:17–26` refuses exact unit files in `/etc`, `/usr/lib` and `/lib` but does not refuse `/run/systemd/system/nexus-management.service`, nor unit-specific `.service.d` drop-in directories in those locations. Such an existing drop-in can set `User=root`, replace ExecStart or weaken protection even with no preexisting base unit/account/state. The package would adopt that configuration and start a service unlike the claimed canonical nonroot unit. **Fix:** reject existing exact management unit and its unit-specific drop-in directories at the relevant persistent/runtime systemd locations, including dangling symlinks. Add compact negative guards in the existing cohort; do not build a general systemd policy framework. Actual effective unit identity/hardening still needs later real-systemd qualification.

### Resolved / accepted in bounded scope

- The adapter now explicitly appends only `[Install] / WantedBy=multi-user.target` to rendered wheel-owned management unit bytes; unchanged canonical wheel assets plus the exact appended-section assertion make the deviation visible. This addresses the architectural enablement omission at source level, not boot evidence.
- Retained wheel source commit and builder base/files are separate; candidate version no longer pretends to identify wheel source. Fixed wheel SHA, qualified95 inventory and RECORD/asset validation are reused. Publisher authentication remains honestly false.
- Root-owned package payload, exact management-only sysusers/unit, offline wheel install and no helper/probe unit activation remain suitably narrow. Configure retry reuses the fixed release/venv and uses enable/start rather than restarting an already-active instance. Its safety is source-inspected only; no dpkg retry/lifecycle execution demonstrated.
- Removal scripts contain no state/account deletion and dispatch callbacks explicitly. Preserved-state reinstall refusal is an intentional limitation, not a repair/update capability.
- PID-owned procfs socket checks before/after health are materially stronger than unrelated HTTP-200 checking. Post-response activity/MainPID recheck is still absent; retain it as a small robustness improvement, not a substitute for fixing the URL.

### Remaining limitations and replay boundary

- Existing tests mostly exercise synthetic archives and mocked readiness; the maintainer-script preservation test is lexical, not proof of refusal, retry, remove or purge semantics. Nonroot `preinst` refusal never reaches the existing-path checks and cannot qualify them.
- The proposed image-local venv/application launch can qualify exact installed package population, correct health route, protected unauthorized response and listener ownership. It cannot qualify apt dependency acquisition, dpkg maintainer execution, sysusers permissions, actual unit hardening, enablement, reboot, software/state rollback or complete clean-server delivery. Keep those HOLD separately.
- `preinst` cannot prevent apt from first resolving/installing declared dependencies on an unsupported host. Retain that user-facing caveat; “no installation was started” in its manager errors means no Nexus unpack, not no prerequisite OS changes.
- Builder identity hashes its own script and maintainer/helper files, not every imported validator; exact commit/receipt custody remains necessary. Determinism is conditional on identical declared bytes/environment, not a release provenance guarantee.
- A first-install-only local candidate with no authenticated published acquisition path is useful development progress, not the final one-command remotely obtainable product.

Reopen this same review after the two fixes and rebuilt artifact. One combined isolated replay remains proportionate; no additional agent, framework or per-case environment required. No application/tests/Docker/systemd operations or token reads performed by this reviewer.

## Corrected source and fixed replay review — 2026-12-06

**ACCEPT_SCOPED_NATIVE_PACKAGE_AND_ISOLATED_REPLAY** — static source/recipe acceptance only, not a replay result or qualified native installation. Both concrete blockers above are resolved in the inspected source. No additional edge cohorts or unchanged backend test replay requested.

- Helper now requests canonical `/health`; mocked oracle and new canonical-source contract assertion agree. This also matches the previously independently inspected retained wheel route.
- `preinst` now obtains UnitPath from the running manager with a sanitized environment and rejects the exact management unit plus unit-specific, dash-prefix and global service drop-in directories throughout that path. Both existing entries and dangling symlinks refuse. This resolves adoption of the previously missed runtime/drop-in overrides; conservative refusal of a global override is intentional.
- All inspected maintainer systemctl invocations and readiness systemctl subprocesses use fixed/sanitized PATH/environment. Venv creation uses isolated Python and pip uses `--isolated --no-index --no-deps --ignore-installed`; canonical application wheel remains unchanged.

Read the complete 184-line `tests/linux_server_package_replay.py`, corrected helper/preinst/postinst/prerm/postrm, amended test tail, `artifact-v2/package.json` and `freeze-v2.json`. Independently computed read-only file hashes:

- Actual artifact `artifact-v2/nexus-server_0.1.0+candidate.60d3aaa014b8_all.deb`: `cb9c537b52a2de41183eacb8532ace9c53f356032358f0bc43467e61d50c04ba`, matching declared metadata.
- Workspace replay and copied `proof-v2/replay.py`: both `333ccadb4943532d97512521c06a0424fc99d30c4d8b21eaaee5d61e4ba80b5a`, matching freeze.

Parent reports 22 tests passed in 3.25s with empty guard events; reviewer did not execute these. Old candidate/evidence remains retained.

### Approved recipe boundary and evidence interpretation

The fixed replay is bounded to actual `dpkg-deb` parsing/extraction, maintainer shell syntax/nonroot refusal, extracted actual override-check block against synthetic roots, an offline versioned venv, exact95 installed file hashes, real nonroot canonical bootstrap, `/health`, unauthorized protected request, and the packaged helper's real procfs listener-owner function. It stops only its own application child. The synthetic override checks are honestly identified, not evidence that a real systemd manager was exercised.

Proceed only under the stated external launch constraints: existing pinned local95 image without pull/build; fresh owned container, uid10001, network none, read-only root, no capabilities/new privileges, bounded resources, fresh tmpfs work/state and read-only proof/artifact mounts. No published host port, host state/service mount, Docker socket, TUN, root execution, source-write mount or existing resource adoption. The replay itself does not enforce all those external controls: final evidence must retain the actual launch configuration/image identity and container termination result. This assessment accepts that specified contract, not an unseen Docker command or additional operational authority.

Success would qualify **payload and installed nonroot management**, not `nexus-server-status.ready()` against actual systemctl: the replay directly checks health and calls `owned_listener`, without emulating systemd. Nonroot preinst refusal and synthetic block execution likewise do not qualify privileged maintainer lifecycle. Keep actual apt acquisition/install, sysusers/unit effective hardening, manager PID1, startup/reboot, configure retry, remove/purge, upgrade/rollback, authenticated publisher acquisition and full clean-host delivery on HOLD. The earlier optional activity/MainPID post-check remains a robustness note, not a new blocking cohort.

No runtime, tests, Docker, service operations or credentials accessed by this reviewer. Return the one combined replay result and exact launch/custody evidence here for final evidence review; do not relabel this static acceptance as execution PASS.

## Pre-execution v3 custody alignment — 2026-12-06

**ACCEPT_SCOPED_NATIVE_PACKAGE_AND_ISOLATED_REPLAY remains applicable to v3**, with the identical boundaries and outstanding native-host gates above. No new cohort or repeat backend tests requested.

Inspected isolated-Python shebang and its added assertion. Independently hashing the helper after only reversing `#!/usr/bin/python3 -I` to the prior shebang gives exactly prior reviewed helper SHA `6b6b080f7ebef7fd8313f076e29da2bc09bfedc5bb00ae8be1160b0f459c4e4c`: no helper logic change. Independently computed current raw hashes match `freeze-v3.json`:

- `artifact-v3/nexus-server_0.1.0+candidate.0a57c6885660_all.deb`: `e7c9f51100b43cff27b52470688039e66066718701fa7781046042389e9e7893`.
- `scripts/server-install-v1/nexus-server-status`: `a8eaabf62bb800bfdd6e0a7b7476fff20a682416f2d32b5f0bf95414608015ed`.
- `tests/test_linux_server_package.py`: `c422ae5fb9021c3c51281d41fda3347cd69ef6d1566f1611089be57735833792`.
- `proof-v3/replay.py`: unchanged `333ccadb4943532d97512521c06a0424fc99d30c4d8b21eaaee5d61e4ba80b5a`.

Parent reports final 22 tests PASS in 2.60s, guard events empty; not independently executed here. Earlier artifacts remain historical, not qualification candidates for the upcoming run. No runtime or private-data access, application execution or Docker action performed by reviewer. This is source/artifact custody acceptance before execution, not a successful replay.

## Single bounded COPY-only transport correction — 2026-12-06

**ACCEPT_SCOPED_COPY_ONLY_TRANSPORT_CORRECTION**, conditional on the stated exact-base/fresh-name preflight and unchanged run isolation. This changes fixture transport only; it does not reopen producer logic, add a test cohort or qualify native installation.

Read `initial-bind-transport-hold.json`: reported Docker exit125, missing daemon-visible bind source, no application execution. Reviewer has not independently inspected Docker or daemon logs. On those facts, COPY transport is not a bypass of a denied permission/safety block; if subsequent evidence instead identifies such a denial, stop rather than apply this acceptance.

Inspected the entire fresh context directory listing: only the three-line Dockerfile, proof replay/expected manifest and package/package metadata. Dockerfile is exactly a local FROM alias plus two COPY instructions, with no RUN, install or source/dependency rebuild. Independently hashed transported public fixture bytes:

- Replay `333ccadb4943532d97512521c06a0424fc99d30c4d8b21eaaee5d61e4ba80b5a`: identical frozen replay.
- `.deb` `e7c9f51100b43cff27b52470688039e66066718701fa7781046042389e9e7893`: identical accepted v3 artifact.
- Expected manifest `5c06e8239a65ee36cae6921cb6dba47e88fc271d11cc56b2d482bbfa71feb49a`: identical to `proof-v3/expected.json`.
- Package metadata `e378ab88e0a7de49496bc3fbe4a8105eb0f6f538fecec8027dd794c5c83c6696`: identical to `artifact-v3/package.json`.

Accepted operational recipe (not executed by reviewer): verify recorded qualified95 local base by full image ID; verify absence of both fresh alias/test-image tag and fresh container name; create only the new alias, build the COPY-only context with pull disabled/network none, and inspect the resulting image's base RootFS layer prefix and unchanged inherited configuration apart from expected COPY/history additions. A local alias label alone does not prove base identity. Retain actual IDs/configuration before running.

Run the new image once in the fresh named container with fixed Python/replay entry point, network none, read-only root, uid10001, cap-drop ALL/no-new-privileges, bounded resources and only fresh tmpfs work/state. No bind mounts are needed or accepted for this correction. No published ports/socket/TUN, old-container adoption, daemon sharing-permission changes, global reconfiguration, old-tag overwrite or image publication. Read-only inspection of the failed container name is compatible with this scope; cleanup/adoption of it is not authorized here.

If this correction still stops and would require more fixture/harness expansion, stop the affected family and retain the HOLD. Preserve first failure, actual launch/inspect evidence, exit status and final fresh-container termination result. Real apt/systemd qualification remains HOLD; the same scoped installed-payload acceptance predicates and final review apply. No Docker/runtime/tests/secret access performed by reviewer.

## Final source and HOLD-custody review — 2026-12-06

**ACCEPT_SCOPED_NATIVE_SOURCE_AND_HOLD_CUSTODY.** Accept the reviewed source plus transparent blocked-result custody for a coherent feature checkpoint. **Do not accept the native consumer, installed-payload replay, supported installer, release or completed one-command delivery.** No further execution, diagnostic container, retry or harness repair is requested or accepted for this stopped family.

Read the complete `docs/web-control-centre/direct-server-command-v1.md`, public result/readback/test summaries, COPY Dockerfile, initial transport failure, evidence attributes and complete public outer transport replay. Independently compared all eight current source/test hashes against public `source-test-freeze.json`: **all match** the reviewed v3 freeze. Thus prior scoped source acceptance remains applicable; source has not silently changed after review.

Independently computed public evidence hashes:

- `actual-copy-results.json`: `f6a5035e9d8b98f074276fdfc53f4b1879d07d584171d459d140b88a67a383f6`, exactly matching local `actual-copy-v1.json`.
- `held-container-readback.json`: `a987bfc5151156c2d3a514fa3452fbfb4e6416852f144e5607cddd1086a1c715`.
- Public outer `replay.py`: `a9757191d3dd4c2b17d159fe85f20e2df0a67246ced96c9a57eabaa5b4acb8d6`. This is the **outer Docker transport runner**, not the frozen inner Linux proof (`333ccadb...`). The two roles are distinguishable from their source; no claim they are identical.

### Accepted outcome interpretation

- Reported COPY transport reached preserved base layers plus exactly two COPY layers and unchanged checked inherited runtime-config fields (`User`, `Entrypoint`, `Cmd`, `Env`, `WorkingDir`, `Volumes`). This is not an independent full image/configuration audit.
- The outer runner invoked the proof container once. `application_attempts:1` is a misleading historical field name, correctly qualified by the receipt: **not one application bootstrap**.
- Inner outcome is HOLD at `package`. Package-group atoms are assigned only after that group's dpkg/script/refusal work completes; none were emitted. No completed dpkg parsing/extraction, shell syntax or preinst refusal can be credited. Exact earliest cause is **UNKNOWN**, not a demonstrated package defect or environment defect.
- Payload installation, actual installed95 comparison, bootstrap, health, protected401 and listener ownership were **NOT_REACHED**. The 22 pure tests remain parent-reported scoped tests, not execution evidence for these gates.
- Readback reports the owned container stopped/exit1 with network none, read-only root, uid10001, cap-drop ALL/no-new-privileges, no published ports and no non-tmpfs mounts. Reviewer verified the recorded bytes, not the live Docker state. The outer failure path itself skips its success-only inspect; the separate retained stopped-container readback is therefore necessary and appropriately explicit.
- Inner exception/subprocess details were suppressed. The outer generic `qualification_incomplete_details_retained_privately` field must **not** be construed as an available inner traceback; the receipt's UNKNOWN/suppressed-detail explanation governs. No diagnosis can be recovered by inference from that label.

The receipt preserves the initial failure, prior artifacts, bounded correction, final stop and distinct native-host gate. No secrets, raw private logs, credential values or private authority text were identified in the inspected public files. Local artifact paths/hashes are custody pointers, not a published/recoverable download promise. Existing local test image/container resources are acknowledged; “no host change” is interpreted as no host service/state/configuration change, not denial that authorized Docker test resources were created.

Before publication, replace the receipt's final “review pending” status with this scoped result; this is documentation closure only, not another execution increment. Exact commit/remote blob readback, file-count/index correctness and README-only main change remain parent publication responsibilities, not validated by this review. Retain separate authority/native-method, real Debian apt/systemd lifecycle, publisher/release and product/human/live qualification holds. No binary/application execution, Docker/host inspection, tests, secret reads or new agents performed by reviewer.
