# DIRECT-SERVER — one-command native server installation candidate

Base `5dba81a7d985eea54761879da3d9136f5b2020b4`. The author requests a
well-structured command on the target server, followed by the running management
interface. No separate deployment GUI/wizard. Preserve protected persistent
state, loopback-first authentication and meaningful lifecycle control.

## Selected implementation and scope

Implement a native Debian package. Normal target command is:

```sh
sudo apt install ./nexus-server_<candidate-version>_all.deb
```

This is the command shape, not a released/downloadable or host-qualified
artifact. APT resolves signed-distribution dependencies; no normal source
checkout, Python environment setup, JSON editing or container command.
Current candidate target is **Debian 12 amd64 with a running systemd manager**.
No live host installation, repository/release publication or VPN operation is
authorized by this development unit.

NO_CHANGE leaves a developer-only wheel and service specimens. A new deployment
UI adds no necessary capability and conflicts with the author's clarification.
Select the smallest native adapter: verified retained application wheel +
existing service/sysusers assets + Debian dependency/lifecycle callbacks +
health-verified access instruction. Do not build another application/control plane.

Developer builder: `scripts/package_linux_server.py`.
Consumer implementation: `scripts/server-install-v1/`.
Existing canonical `service_packaging` wheel validation and qualified95
population/entry inspector are reused. No application source or mirror change.

## Product behavior

- Fresh-install only. Pre-install refuses upgrade, existing state/release/
  service identity, unit collisions, applicable systemd unit/drop-in overrides,
  unsupported OS or unavailable systemd. No reset/adoption.
- Query the **live manager's entire UnitPath** using a sanitized local command;
  reject exact unit, unit-specific/dash-prefix/global service drop-ins across
  runtime, generator, control, administrator and vendor paths. Do not inherit
  foreign root execution or weaker hardening.
- APT supplies Python3.11+, venv and four application dependencies. Install
  the bundled wheel offline into a version-addressed venv, with isolated Python/
  pip, no index/dependency downloads by pip and no global Nexus-package shadowing.
- Use the exact qualified wheel's nonroot management unit/sysusers bytes, not
  mutable Windows-materialized source templates. Append only the native
  `[Install] WantedBy=multi-user.target` enablement section. Canonical wheel and
  checked-in assets remain unchanged; no probe socket/helper enabled.
- Start exactly management via systemd; its private StateDirectory retains the
  canonical state/encryption/bootstrap behavior. No VPN capability, public bind,
  Docker socket or new token policy.
- Print readiness URL only after actual service-active/MainPID, owned loopback
  listener and bounded `/health` response checks. An unrelated HTTP200 cannot
  establish readiness. Provide server-loopback/SSH-forwarding guidance and the
  private bootstrap-token path, never the token or raw logs.
- Configuration retries use the same release and state, not deletion/recreation;
  enabling an already active service does not request restart. Unqualified
  upgrades refuse before unpacking. Removal stops/disables only management;
  remove/purge retains state, keys and account. Safe upgrade/rollback qualification
  is still required before those operations are enabled.

The `.deb` includes provenance, payload hashes/modes and a candidate version
derived from exact builder inputs. Retained wheel source
`518760cbba42de9afb60b826919973ebc48231a1` is distinct from builder-base revision.
Wheel SHA256
`302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33`,
95 application files. No wheel/dependency/image rebuild or mutable release URL.
Artifact hashes give custody, not publisher authentication.

Final local candidate:
`nexus-server_0.1.0+candidate.0a57c6885660_all.deb`,288064 bytes,
SHA256 `e7c9f51100b43cff27b52470688039e66066718701fa7781046042389e9e7893`.
[Manifest and command](evidence/direct-server-command-v1/package.json).
Local artifact custody:
`G:/NexusQualification/direct-server-native-v1/artifact-v3/`.
No download/release was published. Builder/proof/test source is retained for
replay; retained-wheel access is still an explicit qualification dependency.

## Baseline, counterexamples and preserved failures

Supported Python3.12 environment; packaged imports `src/nexus`, offline audit
guard active (not an OS sandbox).

```text
scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin
  tests/test_service_packaging.py tests/test_service_packaging_review.py
37 passed / 4.81s / exit0 / blocked events []
```

New `tests/test_linux_server_package.py`: deterministic real ar/tar structure,
payload/canonical unit/modes/manifest, existing-output preservation, malformed
provenance/tampered wheel/path traversal, actual-owner readiness and negative
readiness conditions. Synthetic input gates are explicitly fixture-only; real
candidate builds use the unchanged exact95 inspector.

Initial new suite: **20 pass/1 fail**, lexical newline assertion found Windows
CRLF in mutable workspace assets. Earliest layer: materialization/oracle, not
runtime. Correct builder to carry exact verified-wheel asset bytes; preserve
byte-for-byte unit comparison and parse empty capabilities semantically.
Then21 pass. Independent source review subsequently found wrong `/api/health`
route and missing runtime/drop-in checks: HOLD before any Linux execution.
Correct to canonical `/health`, add a source-contract regression, and inspect
all manager unit paths.22 pass/3.25s/exit0/guard[]. Earlier `.deb` candidates are
retained, not silently overwritten or executed. Existing deprecation warning
about pytest-asyncio fixture-loop scope retained.
Final hardening: status helper uses an isolated-Python shebang; same22 cases
pass2.60s/guard[]. Consumer template text is pinned LF for Linux. Global/system
command routing and pip environment are sanitized; no additional auth channel.

## Shared isolated Linux replay contract

`tests/linux_server_package_replay.py` requires actual Linux Docker uid10001.
External recipe enforces local retained95 image, network none, read-only root,
cap-drop ALL, no-new-privileges, bounded CPU/memory/pids, tmpfs work/state, and
read-only allowlisted artifact/proof mounts. No Docker socket, published port,
TUN, host root paths, existing instance/state or anonymous persistent volume.

One shared replay parses/extracts the actual `.deb` using dpkg-deb; checks all
maintainer shell syntax and nonroot/upgrade refusal; executes the exact packaged
override-detection block against isolated synthetic runtime directories (not a
successful mocked systemd installation); installs its actual wheel in a fresh
versioned venv offline; compares all95 installed file hashes; boots real canonical
management nonroot on container loopback; requires `/health`200, configuration401
and actual `/proc` listener ownership. Stop only its owned test child.

This does **not** execute APT dependency resolution or real systemd PID1. Those
are explicit installation gates, not PASS inferred from a container/payload test.
Independent source/recipe acceptance applies to the final v3 artifact. The first
actual attempt stops at Docker exit125: daemon cannot resolve the Windows G:
bind source. No application execution; original empty result and failure facts
retained. One reviewed bounded transport correction uses an allowlisted COPY-only
Docker build context on the exact same retained95 base. No RUN, dependency/app
rebuild, source/proof change, host-sharing permission change or safety bypass.
Fresh alias/image/container names; verify base layer prefix and Config before
running the same proof with unchanged isolation and **no host bind mounts**.
The proof files are in its immutable/read-only qualification image.

[Transport replay](evidence/direct-server-command-v1/replay.py) runs once under
that accepted correction; if another harness expansion is needed, stop this
family and retain HOLD instead of extending the exception chain. Real APT/
systemd-host installation remains unqualified regardless of payload result.

## Actual result and bounded stop

**HOLD**, not a passing native installation or installed-payload replay.
The COPY-only transport succeeded: exact base layer prefix and runtime Config
preserved, exactly two proof COPY layers, no package/proof source drift.
One constrained container then exited1 at the proof's **package** phase, before
any successful dpkg/script/install/management atom was emitted.
[Actual result](evidence/direct-server-command-v1/actual-copy-results.json).
The outer record's `application_attempts:1` counts a proof-container invocation,
not application startup; the inner phase is the authority for reached scope.

The observer suppresses exception details and emits these package sub-atoms only
after the whole group, so earliest cause is **UNKNOWN** within package read/
dpkg-deb/extract/shell/refusal prerequisites. Do not infer an application defect,
dpkg compatibility, readiness or completed management startup. The installed95/
listener/health/401 checks were NOT_REACHED.

Read-only [container custody readback](evidence/direct-server-command-v1/held-container-readback.json):
stopped/exit1; network none, readonly root, uid10001:10001, cap-drop ALL,
no-new-privileges, zero published ports and zero non-tmpfs mounts. No host change,
VPN action, existing-instance change or credential read. Test image/alias/
container and earlier failure artifacts retained; no cleanup or adoption.

Per the agreed bounded-correction rule, **no further harness expansion or retry**
in this family. The producer and22 pure checks are PASS_SCOPED; native consumer/
integration remains HOLD. The actual APT/systemd installation also remains
NOT_RUN and needs a separately authorized Debian12 amd64 systemd test target.
The agent should run that test; the operator is not asked to execute it manually.
An environment/observer hold is not permission to publish a release or advertise
the candidate command as supported.

## Authority, roles, cost and frontier

Pinned private orchestration v0.3 recovered/read, exact SHA verified in preceding
shared context; original CALR_ROUTE/RVR_CALR recovered separately. Applicable
latest/native sources remain partial as [recorded](method-authority-recovery.md).
Actual substitute: structured-English obligations, explicit baseline/alternative
comparison, non-compensatory counterexamples and earliest-layer repair. No native
certification, full-history or convergence claim.

Coordinator/product/architect/developer roles sequential in parent; one
independent reviewer for architecture, source/recipe and final evidence. No
independent runtime replay claimed. Keep actual environment holds separate.
VALIDATE_EXECUTION_APPROACH: direct native command has higher immediate user
value than more Windows-creator work; reuse wheel95, validators, unit and state
authority. One combined container setup tests native format, scripts, installed
source, real bootstrap and auth boundary. Preserve both review holds/initial
test failure; do not multiply per-case builds or closed engine replays.
Actual active time/provider/compute costs UNKNOWN; no measured savings claim.

Next: persist this source/test/HOLD receipt and exact README-only index, without
native-installation acceptance. Then use an explicitly authorized Debian12
systemd installation environment for actual one-command APT/service/health/access
and lifecycle qualification, or proceed with independent safe product work.
No production main merge, live provisioning, privileged-container workaround or
release by inference.

[Final independent review](evidence/direct-server-command-v1/REVIEW.md):
**ACCEPT_SCOPED_NATIVE_SOURCE_AND_HOLD_CUSTODY**. Eight source/test hashes,
artifact and result/readback hashes reconcile. This accepts source and accurate
blocked-evidence custody, **not** native consumer/installer operation. Static
review only, not an independent runtime replay. G16 exact source/receipt readback
and README-only index resolved at remote 892ccddb; source recovery remains scoped to available
retained-wheel/local-artifact custody, not publisher/host/G00/G17 acceptance.
