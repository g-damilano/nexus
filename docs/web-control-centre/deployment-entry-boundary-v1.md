# Installed management entry boundary — bounded functional repair

Date: 2026-12-03. Branch `work/docker-deployment-failures-v1`.
Parent `cc26d170ad045b92fe0c01715e351edd2f48e96b` remains immutable.
Coordinator reports exact ten-path remote readback and README-only main
`d78a1fbf91f4f7ca82356b258d5401957e5f0660`; publication records are private under
`G:/NexusQualification/docker-failures-publication/`. That publication preserved
the held findings; it did not close F01/F02. This new increment is local-only,
pending parent review/publication. No main/index/register/integration edit.

## Decision and protected boundary

Recovered current clean owner head, original failure receipt, deployment
specification and pinned directive again. Private directive SHA-256 remains
`8e0522f9b5df3687e38c91e98cf664eae46203f2e3ab8d42b6d6277495628dd7`.
The separate native-source custody/applicability limits in
[method recovery](method-authority-recovery.md) remain. Actual substitute:
bounded source-grounded repair, counterexample tests and frozen installed
artifact replay; no native-method certification or convergence claim.

Author-authorized production delta: **one entry-point value in pyproject.toml**:

```text
nexus-management = "nexus.management.bootstrap:main"
```

The command name and four other registrations are unchanged. All **92 packaged
module/asset files** remain byte-identical to the previous qualified raw-LF
artifact. No `src/nexus` or root-mirror change; no bootstrap/container/server/
logger/engine/auth/default/permission/state/token-policy change.
`server.main(argv)` remains its compatibility delegate. No broad logging
refactor, `/tmp` logging workaround, failure suppression or permission change.

Previously console resolution imported server/logger outside bootstrap's
exception boundary. Direct bootstrap registration puts container startup inside
the existing handlers. The guard rejects root before importing server; nonroot
read-only logger OSError still occurs, but now reaches the existing bounded
storage/port guidance and exits. It does **not** make state writable or change
the underlying logger, native startup ordering or canonical control plane.
Rejected alternatives: launcher workdir override or broader lazy logging.

[Independent static decision review](evidence/deployment-failures-v1/independent-entry-boundary-review.json)
is included unchanged, SHA-256
`c99b32714b91efc043ffb1cd8100039f569fb6e4e39e52535a4f4177beba8e4e`.
It conditionally supports this source decision, **not** the repaired artifact's
execution. Docker/native executions and repaired-artifact review here are
single-agent work. No independent Docker or UX execution is claimed.

## Frozen artifacts and build-path evidence

Raw-LF source was materialized with **both**
`-c core.autocrlf=false -c core.eol=lf archive --format=tar cc26d170...`,
then four exact Git-index overlays: pyproject, qualification harness, its tests,
and new entry-boundary tests. Their raw Git blobs/SHA-256 values and the complete
92-file installed proof are in
[qualification.json](evidence/deployment-entry-boundary-v1/qualification.json).
An independent second raw materialization served the final full regression;
all four raw overlays were verified equal to index/build inputs. No working-CRLF
full result is promoted to a raw-Git result.

| Artifact | Identity |
|---|---|
| Source pyproject SHA-256 | `803807f79dc32a1f5ac8e359620511cce977daff51c74f0025d124a2edac31ec` |
| New wheel SHA-256 | `3acf2d264394f452262c2011c2b51aacf26385174a568d495225c82dd0c1499e` |
| New image | `sha256:0ffe213f7b337edc40c490acece455d5efe87f70fc93db2a74c52510dfbdebfa` |
| Existing local base | `sha256:12197b8ac37758472e5fd283077aa534f451c1d302a5ff3f86263e9076110aaa` |
| Generated Linux launcher SHA-256 | `c32f6cf70a955467e296ca84b6e7674b07b6ccd7684cb93278bf5ca9c90989f3` |

Exactly **one new Docker build, zero pulls, one candidate failure lab**.
The canonical Dockerfile's Python base tag was absent locally. Read-only image
inspection failed **before any Docker build**; no pull was attempted. Instead,
the already-qualified immutable local management image is the candidate's base.
A private, recorded recipe installs the exact new wheel with
`pip --no-index --no-deps --force-reinstall`, build `--network=none`,
`--pull=false`, then restores `USER 10001:10001`. It inherits the same application
entrypoint, command, workdir and state contract. Recipe and hash are published
in qualification.json; no production Dockerfile was changed. This qualifies the
bounded derivative build, **not** a fresh canonical-Dockerfile/release rebuild.

Initial host offline wheel build could not import `setuptools.build_meta` in
the supported test venv. No global dependency was installed. Reused existing
G: backend read-only via child PYTHONPATH: setuptools **84.2.1**, wheel **0.48.0**,
packaging **26.4**. The supported F: Python **3.12.10** built one wheel with
`--no-index --no-deps --no-build-isolation`. Build source egg-info was regenerated
by the backend; stale tracked egg-info is neither installed-entry authority nor
hand-edited/committed. The raw regression source is separately pristine.

Both the wheel and installed Linux/Windows copies match all 92 old package
bytes. **Separately**, freshly generated distribution metadata contains exactly
the five expected console entries; only management's target changes. Actual
Linux script and embedded Windows executable `__main__.py` import bootstrap,
not server. Before/after installed metadata/script hashes are recorded. The old
image was never executed: one never-started labelled inspector extracted only
its old metadata/script, without accessing old lab resources. A second
never-started inspector checked the new image; both override its volume with
tmpfs and create no anonymous volume.

## Actual installed behavior

Candidate lab private run `failures-079b792ffddc`, unused host-loopback **18769**.
Existing actual G: storage preflight ran before build/lab and custody inspection.
Docker client/server **29.10.1**, Linux/amd64; container Python **3.12.10**.
All 17 installed distribution versions are recorded in qualification.json.
No Docker storage/context change, new VM/WSL/Podman, prune, release or VPN action.
All temp/build/wheel/image/cache/state/native-CLI data remain on selected G:.

| Actual case, same new artifact | Result |
|---|---|
| Fresh nonroot management; authenticated synthetic import/save | PASS; same canonical HTTP, desired-only `runtime_applied=false` |
| New distinct-state secondary on occupied 18769 | PASS; actual daemon bind rejection, no false ready |
| Primary auth/config/container identity/key/profile during collision | PASS unchanged |
| Preserved primary state mounted read-only, UID 10001, default workdir | PASS; exit 1, exact bounded message below, no traceback/errno/path/ready |
| Read-only rejection protected bytes including unconsumed token/auth | PASS unchanged through trusted nonroot read-only inspection |
| Restore correct RW mount on same primary container | PASS; new protected login, same config/revision/identity/key/profile; no VPN |
| Root `--container-gateway`, **default workdir**, no network/publication | PASS; exact existing guard, exit 1, no state changes; no `/tmp` workaround |
| Nonroot/read-only-root/cap-drop/no-new-privileges; no TUN/OpenVPN/socket | PASS |

Read-only output is exactly the pre-existing bootstrap message:

```text
Cannot start local management. Check private storage permissions and whether the port is occupied; retry with --port <unused-port>.
```

Root output is exactly:

```text
Container transport requires a non-root Docker Linux container.
```

No remaining F01/F02 findings **in this installed candidate's named cases**.
The old failures, logs, harness hashes and seven-attempt cost history are intact.
Generic storage/port guidance is not a mount-specific diagnostic or ordinary
installer recovery workflow. Direct legacy server imports still initialize
logging; no side-effect-free legacy-import promise is made.

Windows installed CLI qualification used the **same new wheel**, `pip --target`
in a fresh G: directory, generated `bin/nexus-management.exe`, empty G: cwd and
installed-target-only PYTHONPATH (no source). Verified import/distribution
authority, all 92 bytes, console metadata and embedded script. Actual fresh
processes: `--help` **0**, unknown option **2**, invalid port **2**, Windows
`--container-gateway --state-dir <synthetic>` **1** with exact guard. No ready
claim, traceback, state or log creation. No native local server was started.
The first validation expected `Scripts/`, but pip's actual target scheme used
`bin/`; retained that harness failure and corrected only path discovery without
reinstalling or changing the launcher.

## Tests and evidence contract

Added 12 entry-boundary cases: exact registration map, root validation before
server import/state, fixed OSError guidance with secret counterexamples, exact
container argument forwarding, parser-first help/invalid args, and unchanged
server delegate forwarding including `None`/list object identity. Legacy wrapper
tests execute only its source AST, not an unsafe module import; installed
generated-command behavior is established separately above.

Added 14 diagnostic-oracle cases. Only the exact bounded canonical message may
pass. Wrong/missing text, root mismatch, added traceback/errno/path, ready claim
or success exit must fail. The exact known old logger trace pattern remains
**HOLD**, never PASS; unknown failures fail closed. Removed unconditional F01
classification and the `/tmp` root workaround from the candidate harness.
All old resource identity/mount, protected-byte, primary isolation and recovery
assertions remain. No offline audit guard or production failure behavior was
changed to fit an old traceback-specific oracle.

| Actual test execution | Result |
|---|---|
| Scoped pre-workload, nine modules, supported source launcher | **135 passed, 1 skipped**, 6.26s |
| Final full regression, exact raw-LF freeze, executed **once** | **2034 passed, 1 failed, 5 skipped, 4 deselected**, 99.25s |

Final population **2044 collected / 2040 selected**; scoped **136 selected**.
Zero offline-guard events. Retained failure:
`tests/test_connection_executor.py::test_probe_egress_identity_binds_interface`.
All previous logical cases and outcomes remain; exactly **26 additions**.
Two unchanged freshness tests embed collection-time timestamps in node IDs:
their exact old/new IDs and narrow aliases are explicitly retained in
[population continuity](evidence/deployment-entry-boundary-v1/population-continuity.json).
No assertion or evidence comparison uses those aliases. Raw selected node IDs/
outcomes and log hashes are in the adjacent `*-population.json` files.
No old-image baseline rerun or repeated unchanged full regression.

## Resource lifecycle, custody and next frontier

New lab: **13 stopped retained containers, three retained labelled volumes,
one retained labelled bridge**. Two additional never-started stopped labelled
artifact-inspection containers, no anonymous volumes. Exact ownership/image/
nonrunning and volume/network label readback passed. Unique local base/candidate
tags and the one new image are retained; no broad cleanup. Port 18769 is no
longer served by this lab. Existing previews 18765–18768 were not touched.

Old seven attempts/**53 containers/21 volumes/seven bridges** remain untouched;
their historical failures are not relabelled PASS. A Windows-directory
extraction for dependency metadata timed out at 45s; partial files/log remain
private. Complete read-only tar capture then yielded all 17 metadata records
without another container run/build; only allowlisted versions/hashes published.

Private exact scripts, source manifests, commands, prerequisite/extraction
failures, raw logs, image/wheel/launcher metadata and state fingerprints:
`G:/NexusQualification/docker-entry-repair-private-v1`. Public derivatives
contain no raw keys/tokens/config/profiles/private-state hashes/host inventory.
Do not claim this guard is an OS sandbox.

Replay: inspect source/tests, recover this commit's raw-LF tree with both archive
options, use supported Python `-P scripts/safe_pytest.py tests -o addopts= -v -ra
--tb=short` with child-only G: LOCALAPPDATA/TEMP/TMP and
`PYTHONDONTWRITEBYTECODE=1`. Build the one wheel from raw source, install it
offline over the verified local base using the recorded recipe, then invoke
`scripts/management_container_failure_qualify.py` with immutable candidate ID,
`desktop-linux`, explicit Docker executable, new private G: workspace and checked
unused authorized loopback port. Do not satisfy a failed prerequisite by pulling
a new base or altering storage. Actual Docker/native launchers run separately
from guarded pytest. Preserve existing labelled resources.

Scoped functional/diagnostic cases now pass; full Windows suite retains its
known failure. G16 for this repair awaits parent review, push, exact remote
readback and documentation index. G00 native authority, ordinary installation/
clean-host Linux-native, updates/rollback/uninstall, full user/UX acceptance,
release/live routing and whole-product G13/G15/G17 remain held. No clean
convergence or normal-installer completion is inferred.

Next frontier: independent repaired-artifact/evidence review and integration
with the separately owned UX candidate; then bounded wrong/missing mount and
installer preflight qualification, with native/ordinary-install and live scopes
separate. No further production expansion is authorized here.
