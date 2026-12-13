# Current-source native candidate artifact + installed replay (2026-12-13)

Bounded documentation/evidence fold. No new tests were run, no source edits,
no commits, no pushes, no deployments, no container operations and no network
probes were performed while producing this record. Everything below is a
sanitized transcription of the private receipt workspace
(`C:\Users\giaco\AppData\Local\Temp\opencode\nexus-a97-native-20261213`), which
is preserved unchanged. Raw logs, keys and any credential material are NOT
copied here.

## Scope (read first)

- This is a **Docker Debian 12 bookworm payload-install replay only**. It is
  NOT a native Debian 13 systemd install, NOT an upgrade qualification, NOT a
  server deployment, and NOT an installer acceptance for any H01/H02-class
  gate. No apt, no systemd PID 1, no dpkg host installation, no host paths.
- "Committed installed replay" means the replay **script is committed** at
  source commit `a97f0b5f`; the **receipt and evidence are not committed** —
  they live in the private workspace. Do not read this as a receipt commit.
- The proof (`proof.json`) is **self-reported custody, not attestation**. The
  publisher is not authenticated; upgrades are not qualified.
- Live target `192.168.1.16` is **unchanged and was not probed** during this
  work. Its previously observed down state is an earlier read-only fact, not a
  fresh observation from this replay.
- Manual audit item: whether the password-first setup was completed by the
  first running user on port 18766 is **UNKNOWN**; no claim is made either way.
- The exact source authors remain unknown. No native-method conformance is
  claimed or inferred.

## Source identity

- Commit `a97f0b5f553b26d0ce49383c5e82cdf2397e7cfb`
  ("feat(management): replace installation codes with password-first setup"),
  parent `945d80bc0ffd80de34d186d5368508f900b0f433` (verified).
- Raw-blob extraction via `git cat-file --batch` (no checkout filters, all LF):
  **114 files** = `pyproject.toml` + `README.md` + 109 `src/nexus` files +
  3 test files. Per-file OID + SHA-256 recorded in the private extraction
  manifest.
- Current repository HEAD is this same commit; the repo working tree shows no
  source modification from it.

## Artifact manifest (minimal, sanitized)

| Artifact | Identity | Size | SHA-256 |
|---|---|---|---|
| Wheel `nexus_router-0.1.0-py3-none-any.whl` | 113 members = 108 package + 5 dist-info; METADATA nexus-router 0.1.0; WHEEL 1.0 / py3-none-any / Root-Is-Purelib true; 5 console scripts (`nexus-management` = `nexus.management.bootstrap:main`); built offline (Python 3.14.6, setuptools 83.0.0, wheel 0.47.0) | 366,155 B | `26261d782f1891b870c86f9f22b8f9defdd166103b7c6849ea7986d08c50e65e` |
| Candidate `.deb` `nexus-server_0.1.0+candidate.4276708745ce_all.deb` | Version binds wheel SHA + source commit + builder/helper bytes + **port 8766**; built by the committed `scripts/package_linux_server_current.py` CLI into a fresh output dir | 363,816 B | `1e81c4b60ed697ab54144af43875df18e9bbffeb2bf45087c8c4221c97f1437c` |
| Proof `proof.json` | `wheel_sha256`, `wheel_source_commit` (`a97f0b5f…`), 108 `package_sha256` entries, 5 console-script `entries`; bound into the candidate manifest | — | `e19964bd6e6a940849c0c60cab5a44f539292af5799ddafa5b1fac4060442561` |

Wheel verification highlights:

- All **108 package members byte-exact** against the `a97f0b5f` raw blobs —
  zero mismatches. Only tracked source file not packaged:
  `src/nexus/providers/.gitattributes` (package-data rule).
- RECORD integrity fully verified, self-entry clean; zero record problems.
- Not a retained 93/95 pin (checked against `scripts/management_compose_bundle`
  pins). Committed strict-v2 `inspect_current_wheel`: PASS, `package_count` 108.

Candidate structural verification: **37 checks, all PASS** — maintainer script
modes/token substitutions, md5sums, embedded wheel byte-identical to the built
wheel (mode 0644), `installation.json` == builder manifest, unit `--port 8766`
+ state-dir boundary, helper `PORT=8766` with **no bootstrap-token print** and
password-first guidance present, sysusers, purpose v2, safety flags
(`vpn_started`/`upgrades_qualified`/`publisher_authenticated` all false),
proof SHA binding and package-count binding. Full list in the sanitized
evidence file.

## Installed replay result

Executed in container `58c9d72d4935` (Debian 12 bookworm image, uid 10001)
running the committed replay script
`tests/linux_server_package_current_replay.py`:

- **Outcome: `PASS_NATIVE_DEB_PAYLOAD_AND_INSTALLED_CURRENT_MANAGEMENT`**,
  phase complete, native exit 0.
- Installed package files **108 == proof population** (exact).
- Actual installed management app on port **8766**: health **200**;
  `/api/configuration` **401** (protected); owned listener verified; owned
  child process stopped afterwards.
- `dpkg-deb` parse/extract OK; maintainer shell syntax OK (`sh -n` ×4);
  preinst refused `install` and `upgrade`; override-block baseline 0 with 4
  applicable refusals and unrelated entries accepted.
- **No bootstrap file** was present/created; password-first flow only.
- `real_systemd_install` false, `host_changes` false, `vpn_actions` 0.

### Runtime correction (first attempt held, second passed)

The first attempt (`nexus-a97-native-replay-20261213`) **held** at package
stage with exit 1: `dpkg-deb --info` under a read-only rootfs failed with
"unable to create temporary directory" because no writable `TMPDIR` existed.
The fix was **runtime-only**: `TMPDIR=/work` pointed at the designated writable
tmpfs scratch. **No source edit, no test edit, no guard change** was made. The
second attempt (`nexus-a97-native-replay-2r-20261213`) passed with native exit 0.
The 37 structural checks above belong to the candidate, unchanged between
attempts. This is recorded so the held first attempt is not mistaken for a
package defect.

## Container security/isolation report (sanitized inspect)

- Network: `none`; no published ports.
- Rootfs: read-only; writable scratch only via tmpfs `/work`
  (uid 10001, gid 10001, mode 0755).
- User: `10001:10001` (non-root); `no-new-privileges`; `cap-drop ALL`;
  `Privileged=false`.
- Limits: memory 1 GiB, 2 CPUs, pids-limit 512.
- Bind mounts all read-only (candidate artifact, proof file, replay script).
- State dir `/var/lib/nexus` on an anonymous volume; `NEXUS_STATE_DIR` set.
- ExitCode 0, OOMKilled false. Full sanitized inspect summary in the evidence
  directory; the raw inspect (including host paths) stays private.

## Limitations and holds (unchanged)

- Bookworm payload scope only; no Debian 13/systemd host behavior, no upgrade
  path, no deployment. H01/H02-class installer and deployment gates remain
  **held/not run** — nothing here advances them.
- Proof is self-reported; publisher unauthenticated; no attestation.
- Register unchanged (34 scoped / 2 HOLD / 5 NOT_RUN). H9/H12/Q01/G17 and the
  viewer STOP remain held. The last full-suite result (7 failed / 4466 passed)
  predates these commits; no fresh full-suite claim exists.
- No push, merge, live operation, or terminal declaration. This fold is
  documentation/evidence only, not a product increment.

## Evidence

Sanitized evidence files (raw originals preserved privately):

- `evidence/current-native-installed-replay-20261213/README.md` — index and
  sanitization note
- `evidence/current-native-installed-replay-20261213/replay-output.json` —
  verbatim replay outcome metrics
- `evidence/current-native-installed-replay-20261213/wheel-verification.json` —
  wheel verification summary (paths redacted)
- `evidence/current-native-installed-replay-20261213/candidate-verification.json` —
  37 structural checks (paths redacted)
- `evidence/current-native-installed-replay-20261213/container-security.json` —
  sanitized container inspect security summary