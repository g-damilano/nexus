# Native server replacement — explicitly authorized Debian13 target

Base `ce4f3aed33c461112d6290c8ff9dfe23d9f618c5`. User explicitly authorized
retiring the prior Nexus setup and installing the replacement on the supplied
server, without breaking other installations. This supersedes the prior
no-target-deployment hold **for that host and this bounded operation only**.
No host provisioning, reboot, shared infrastructure cleanup, live VPN test,
public release or runtime main merge is authorized.

## Recovered host scope and protected choices

Authenticated SSH with strict existing host-key checking succeeded; no password
or keychain secret was retrieved or exposed. Raw host inventory, old configs,
credential files, VPN profiles, workload identities and private logs stay outside
this public repository.

The target is Debian13 amd64/Python3.13.5/systemd257, not the earlier Debian12
candidate environment. Its port8765 is owned by an unrelated application.
Preserve that installation and explicitly select **loopback8766** for Nexus.
The four old Nexus units are disabled/inactive, MainPID0; no old Nexus process
references or foreign unit/container dependencies were initially observed.

User-authorized cleanup is reversible retirement, not deletion. Preserve the
old program/venv, configuration/encryption material, VPN profiles, unit files,
drop-in and discovered inactive Nexus unit backup. Old account remains.
No old runtime or tunnel is started/stopped.

## Source changes

- `scripts/package_linux_server.py`: explicit validated management port, default
  still8765. Freeze port into version input, unit command, status helper and
  manifest. Target whitelist adds Debian13 while preserving Debian12 candidate
  scope; no application/wheel/schema change.
- `scripts/server-install-v1/preinst`: declared Debian12/13 amd64 acceptance;
  existing-state/identity/unit/drop-in guards unchanged.
- `scripts/server-install-v1/nexus-server-status`: port-derived owned-listener
  address, health check and correct same-port SSH guidance.
- `tests/creation_firstaccess_browser_trial.py`: optional explicit operator
  handoff keeps the visible authenticated application open, with its profile
  under the OS user's private temporary directory. Default headless test cleanup
  remains unchanged. No token/session in URL, argv, report or Git.
- Existing native package tests add frozen explicit-port and invalid-port cases.

Actual target candidate:
`nexus-server_0.1.0+candidate.7ba4d5952e76_all.deb`,
SHA256 `84dde1bfe647678951034235e7ecf6752027e1539134b2049479284519bf828c`.
Same retained95 wheel
`302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33`;
no engine/image/dependency build or default-port retarget.
This initial candidate is retained as a failed unpack, not the installed final
artifact. The repaired/installed package is
`nexus-server_0.1.0+candidate.2f22a00b87c2_all.deb`,
SHA256 `6ad8a6bd715f9e1930ab30d3ce721ec2962ee4de0d341e986de8044d475686fd`.

## Replayed source and real native prerequisites

Fresh supported local interpreter, `safe_pytest`, packaged `src/nexus` imports:

- Original native package population:22 pass/3.11s/guard[].
- Port/platform candidate:28 pass/2.41s/guard[].
- Combined native package + existing browser oracle population:
  **38 pass/1.67s/guard[]**. These are pure/source tests, not host deployment.
  Existing pytest-asyncio fixture-scope warning retained.

On the authorized host, before touching the old installation:

- Exact transferred artifact SHA verified.
- Real `dpkg-deb --info`, control extraction and all four `sh -n` checks pass.
- `preinst install` deliberately refuses the still-existing old setup.
- APT simulation requires zero upgrades/removals, only new dependencies/package.
- Download-only first fails with404 from stale package indexes; installed
  package records remain unchanged. Signed index refresh succeeds without any
  software upgrade. Download-only then succeeds; installed records still unchanged.
  Acquire payloads **before** retirement; do not disable signature checks or
  modify another application's repositories/dependencies to make installation pass.

## Retirement transaction and preserved stops

One independent reviewer challenged the exact private transaction code.
Retain initial HOLDs and corrections, including exact APT count parsing
(10 must not pass as0), complete pre-APT path validation, no timed killing of
dpkg, stopped-new-service proof before state movement, honest rollback markers,
fresh foreign-reference checks and complete backup verification.
Reviewer resource503 was an availability failure, not acceptance.

Before each move, require root-private nonsymlink staging, all old units
inactive/disabled, no process reference, no foreign dependency, same-filesystem
atomic moves and the complete old population unchanged. Create a0600 archive
inside root0700 storage; verify every member's type, uid/gid, mode, file bytes
or link target. Persist the complete recovery map atomically with fsync **before**
moving anything; fsync both rename parents. On failure, restore only absent
original destinations; detect collisions/incomplete restoration instead of
reporting success.

Two pre-move observations remain failures, not erased:

1. Foreign-reference guard surfaced an additional inactive Nexus unit-backup
   file. Old data untouched. Recover it as an exact ninth Nexus-owned input,
   verify identity/ownership, retain other foreign-reference protection.
2. Docker snapshot assumed optional `State.Health` always existed. It stopped
   before archive/moves; diagnostic confirms missing optional field. One bounded
   observer correction uses a safe map lookup, not a weaker workload oracle.
   Changed-family read-only preflight then passes:38 running services,
   61 containers,29 without a health check and32 with one; all mandatory fields
   present. Preserve failed sources and empty scaffolding before the accepted
   corrected execution. No new container, root mount or service state was needed
   to qualify this observer.

Accepted exact corrected actor transferred/hash-checked. Actual retirement:
**LEGACY_NEXUS_BACKED_UP_AND_RETIRED**,4,350 verified archive members,
nine reversibly retired paths; zero live-VPN or unrelated stop requests.
Sensitive administrative scripts/full backup manifests remain in authorized
private custody, not public source or logs.

## Installation and operator handoff

The native consumer uses the normal one-command shape:

```sh
sudo apt install ./nexus-server_0.1.0+candidate.2f22a00b87c2_all.deb
```

For this existing multi-application host, the agent additionally enforces the
additions-only APT plan and retains terminal APT/dpkg custody. Installation
failures require exact new-package identity and released dpkg ownership before
moving failed new state/release aside and restoring old paths. Never overwrite
restoration collisions or silently delete either old or new encryption keys.

### Real unpack defect and originating-layer repair

Initial APT returns100: dpkg cannot create a release file because the producer
omitted parent-directory entries. No new Nexus unit or management process
started. General tar parsing/source tests had missed a **real native package
format requirement**. Correct `tar_members` to emit explicit root-owned0755
DIRTYPE parents in depth order before files; do not patch the host around the
bad package or weaken dpkg.

Strengthen the existing archive oracle to require every file parent explicitly.
Original producer then fails the named positive case (1 fail/27 deselected);
one earlier unsupported launcher node-id invocation ran zero tests and earns no
credit. Corrected combined38 cases pass/0.63s/guard[]. The replay also exposes
an administrative rollback classification issue: dpkg retains a versionless
`install ok not-installed` stub after pre-unpack failure. It is not a foreign
installed release. Original failure/rollback HOLD retained; no restoration or
claimed rollback success inferred.

Fresh native continuation preflight verifies ten directory records, five
regular payload files, directory order/mode/owner, all five candidate-specific
files absent and unowned, nine old backups intact, preinst0, zero planned
upgrades/removals and one new package. Retain initial artifact/log/result/source;
reuse the already verified retirement rather than repeat cleanup or delete data.

### Actual installed outcome

**PASS_NATIVE_SERVER_INSTALL_AND_WORKLOAD_PRESERVATION**:

- Real APT exit0; new systemd service active, enabled and nonroot.
- Owned-loopback readiness passes on explicit8766; unauthenticated
  configuration returns401.
- All38 previously running service PIDs unchanged.61 existing containers
  observed; stable IDs/start times/healthy states unchanged.11 already stopped/
  restarting/unhealthy records remain separately classified, not asserted healthy.
- Zero unrelated stop requests or live-VPN actions. The unrelated8765
  installation remains untouched.
- Exact installed95 application files equal the retained wheel. Private
  StateDirectory/profiles0700 and three critical state files0600 with service
  ownership; legacy backup outer0700/archive0600. These permission observations
  do not read or publish encryption-key contents.

The actual installation command for the repaired artifact is:

```sh
sudo apt install ./nexus-server_0.1.0+candidate.2f22a00b87c2_all.deb
```

No public download/release is implied. This is actual first installation on the
authorized Debian13 target, not Debian12 clean-host, updater, rollback,
reboot/power-loss, live-routing or whole-product acceptance.
Final combined source replay after the handoff-only activation change:
**38 pass/0.69s/guard[]**, with the existing fixture-scope warning.
See [whitelisted actual results](evidence/native-server-install-v1/results.json)
and [exact scoped test command](evidence/native-server-install-v1/scoped-tests.json).

### Protected browser access: retained tunnel; authentication HOLD

The agent establishes an owned loopback-only, same-port SSH forward to the
server. Strict known-host checking, existing credentials, no agent forwarding
and no server firewall/LAN-exposure change. Local listener ownership and forwarded
health verified. Root HTML, script, stylesheet and health all200; public HTML
contains the real login controls.

The initial visible-browser handoff stops at login-form readiness before any
input/submission. One credential-free probe verifies actual application-frame
navigation, interactive DOM/token/form presence and zero foreign request blocks.
Animation-frame/occlusion is only an **inference**, not established cause.
One reviewed activation correction brings the owned tab forward and requires
visibility without relaxing the complete/font/frame/authentication oracles.
The fresh second attempt still HOLDs before submission. **Stop the browser family**:
no further harness expansion, restart/reissue, token consumption, authenticated
workspace or usable authenticated-window claim. The native service remains
healthy and the SSH tunnel is retained. Browser-oracle regressions on the final
helper:10 pass/0.23s/guard[], not actual-login acceptance.

Private process pipes were used for the authorized bootstrap reads; no code,
session, keychain password or private browser profile was exported to reports,
URLs, argv or Git. Failed browser attempts closed only their owned test browser.
The protected first-access/user handoff remains an open obligation, not a request
for the operator to run the qualification test.

The prior [Docker package proof HOLD](direct-server-command-v1.md) remains a
separate historical outcome, not retroactively converted to PASS.

## Method, authority and frontier

Use the recovered exact pinned orchestration and original method locators from
[method custody](method-authority-recovery.md), with existing native applicability
holds. Scoped substitutes: structured-English state/obligation mapping,
non-compensatory safety gates and earliest-layer correction, not native
certification. Parent performs coordinator/developer roles sequentially; one
independent static reviewer covers scope, transaction source and final evidence.
No independent runtime replay or human acceptance by inference.

VALIDATE_EXECUTION_APPROACH: choose the newly authorized actual native target
over more Docker-harness expansion. Reuse95 wheel, native package/source tests,
existing SSH authentication and browser CDP oracle. Critical recovery safeguards
stay non-compensatory. Preserve the ownership-discovery and observer stops;
qualify the corrected snapshot cheaply before another retirement invocation.
Actual tokens/provider/compute and total active time UNKNOWN; no efficiency claim.
Native readiness and observed workload preservation now pass in the narrow
scope above; protected browser authentication remains HOLD after two attempts.
Select source/tests/redacted-receipt publication over another unchanged-family
retry. Reopen browser work only after coordinator review of a concrete earliest-
cause diagnosis and a bounded discriminating preflight; no expiry restart or
reissue is implied. Actual APT rollback was not performed or qualified.
Update/rollback product lifecycle, signed acquisition, live service, full
accessibility/native-method and whole-product acceptance remain separate.
