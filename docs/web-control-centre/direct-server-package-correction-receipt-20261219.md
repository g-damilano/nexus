# DIRECT-SERVER bounded package-phase correction receipt (2026-12-19)

Bounded slice: one-flag transport correction for the failed isolated-container
package-phase replay of candidate
`nexus-server_0.1.0+candidate.0a57c6885660_all.deb` (288064 bytes, SHA256
`e7c9f51100b43cff27b52470688039e66066718701fa7781046042389e9e7893`).
**Container-level package-phase qualification only. No live deployment, no
ND-06 live-host qualification, no G06–G15 closure. All holds restated below.**

Base: `68cc3f266a6d9f5507b0931dfe214c5214c6bf52`
(feature/web-control-centre-v01). Docs/evidence-only slice: no production
source, no frozen test file, no harness source changed.

## Original failure and preserved evidence

The original isolated container run exited 1 at the proof's **package** phase
with failure string
`native_package_replay_unverified_private_details_suppressed`
([actual result](evidence/direct-server-command-v1/actual-copy-results.json)).
The observer suppressed exception details, so earliest cause was recorded as
UNKNOWN within the package sub-atoms.

All original evidence is preserved **byte-identical and untouched** in
`docs/web-control-centre/evidence/direct-server-command-v1/`:

- `actual-copy-results.json`
- `held-container-readback.json`
- `initial-transport-hold.json`
- `package.json`
- `REVIEW.md`
- `source-test-freeze.json`
- `test-results.json`
- `copy-only-Dockerfile`
- `replay.py`

`tests/linux_server_package_replay.py` and
`tests/linux_server_package_current_replay.py` remain byte-frozen and were not
edited. No production source (`scripts/package_linux_server.py`,
`scripts/server-install-v1/*`, `src/nexus/*`, `nexus/*`) was touched.

## Captured exception

A diagnostic driver run (same image, same isolation plus the one corrected
flag) captured the suppressed exception:

- failing step: `dpkg_deb_info` — `dpkg-deb --info` on the actual candidate
  `.deb` inside the container;
- exception: `subprocess.CalledProcessError`, return code **2**;
- stderr: `dpkg-deb: error: unable to create temporary directory: Read-only
  file system`.

[Captured exception](evidence/direct-server-package-correction-20261219/captured-exception.json).

## Earliest cause

**Harness/environment defect, NOT a production defect.** The original transport
provided tmpfs only for `/work` and `/var/lib/nexus`; the read-only root left
no writable temp directory, and `dpkg-deb --info` (TMPDIR defaults to `/tmp`)
failed at the first package-phase dpkg-deb call. The `.deb`, its maintainer
scripts and the installed wheel are sound: the corrected run completes the
full package-phase proof against the exact same artifact bytes.

## The ONE bounded correction

Add `--tmpfs /tmp:rw,nosuid,nodev,mode=1777` to the transport's docker run
flags. **All other isolation unchanged**: network none, read-only root,
uid 10001:10001, cap-drop ALL, no-new-privileges, pids 128, cpus 1, memory
512m, tmpfs `/work` and `/var/lib/nexus`. No oracle was weakened, no check
skipped, no isolation relaxed. No replay source or harness source changed.

## Corrected re-run result

The frozen replay (`tests/linux_server_package_replay.py`, unmodified) under
the corrected transport reached
**`PASS_NATIVE_DEB_PAYLOAD_AND_INSTALLED_MANAGEMENT`**, exit 0:

- `installed_package_exact_files`: 95 (95/95 exact installed files);
- `actual_health`: 200; `protected_configuration`: 401;
- `wheel_sha256`:
  `302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33`;
- `package_sha256`:
  `e7c9f51100b43cff27b52470688039e66066718701fa7781046042389e9e7893`;
- `real_systemd_install`: false; `host_changes`: false; `vpn_actions`: 0;
- `owned_management_child_stopped`: true.

[Corrected re-run summary](evidence/direct-server-package-correction-20261219/corrected-rerun-summary.json),
[frozen re-run output](evidence/direct-server-package-correction-20261219/frozen-rerun-output.json),
[diagnostic re-run output](evidence/direct-server-package-correction-20261219/diagnostic-rerun-output.json).

### Note on the wrapper `HOLD` string

The temp diagnostic driver's summary
(`corrected-rerun-summary.json`) carries `"outcome": "HOLD"` at its top level.
That is a **hardcoded initial value in the temp diagnostic driver, never
updated** by that driver. The authoritative oracle is the frozen replay report
embedded in the same summary (`frozen_report`) and the frozen re-run output,
both of which are `PASS_NATIVE_DEB_PAYLOAD_AND_INSTALLED_MANAGEMENT` with
`frozen_exit_code: 0`. The top-level HOLD string must not be read as a real
hold.

## SCOPE LIMIT (critical)

This closes **ONLY** the package-phase sub-gate at container level. It does
**NOT**:

- qualify the ND-06 live-host gates (real APT/systemd installation on
  Debian 12 amd64 with a running systemd manager);
- authorize live deployment;
- close G06–G15.

Deployment to 192.168.1.16 remains gated on SSH access details, OS
confirmation, and separately authorized ND-06 live-host qualification. No
release, publication, or support advertisement is inferred from this result.

## Environment note (not a code change)

The transport hardcodes the lab-root path `G:/NexusQualification/...`, which is
unmapped on this host. The lab root now lives at
`H:\NexusQualification\direct-server-native-v1\` with identical relative
layout. Recorded as an environment note only; no code or transport source was
changed for this.