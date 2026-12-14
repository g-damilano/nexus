# Independent binary verification of the cb701560 native wheel + first-install-only `.deb` — receipt (2026-12-14)

**Verdict: PASS_SCOPED_ARTIFACT.** Scoped artifact acceptance only: the built
wheel, `proof.json` and first-install-only `.deb` candidate were re-verified
here as raw bytes against the committed source at
`cb7015604b92015ad428d77c6ed3958aa77a9ccf`. **118 independent checks, 0
failures.** No installed-journey (H01) claim, no runtime qualification, no
global release qualification, no G16 remote lift, no source promotion, no
deploy/network action, no artifact regeneration, no test rerun.

This verification supersedes nothing and modifies nothing: the producer receipt
`current-native-cb701-artifacts-20261214.md` and its two sanitized evidence
JSONs remain as written. Frozen a97 artifacts were not touched.

## 1. Role custody (what "independent" means here)

- Producer receipt §5 ("Independent structural verification") was a secondary
  parser pass executed by the **same producer session** — not an independent
  actor. That label is a tooling distinction, not custody separation.
- This receipt is a **separate session with its own parsers**: every check
  below re-reads the actual artifact bytes and the raw Git blobs directly
  (stdlib `zipfile`/`tarfile`/manual `ar`/`csv`/`tomllib`/`email` parsing),
  trusting no producer JSON. It is still an AI general read, **not human
  acceptance**, and claims **no installed-test result**.

## 2. Input identity (all approved values matched exactly)

| Artifact | Bytes | SHA-256 | Match |
|---|---|---|---|
| `nexus_router-0.1.0-py3-none-any.whl` | 388,109 | `a0afeaa85c35dd09cbb3bc2d6627b9992a8318e6d4a81817fdbf7da3798eac9b` | ✓ |
| `proof.json` | 12,464 | `08b4b3b6429f16bdd3e134722b1b525b3b4f89ec70be1dca6c2c699365e624b8` | ✓ |
| `nexus-server_0.1.0+candidate.c1780ec9b47d_all.deb` | 385,458 | `e9b12d5685ea8a7cd9cf5ffc9e2245475ccc5789bd318325d0ea6d33c0edc3d6` | ✓ |
| `candidate/package.json` (producer output, not trusted) | — | `dfaa46a73f7…` (full value in evidence JSON) | recorded |

HEAD verified `cb7015604b92015ad428d77c6ed3958aa77a9ccf` before and after;
builder script and all five frozen v1 assets are byte-identical between
worktree and committed blobs (unmodified). Private workspace paths are
withheld per scope; artifacts are identified by filename + hash only.

## 3. Wheel (29 checks, all pass)

- ZIP structure: 115 members = **110 `nexus/` package files** + 5 dist-info
  members; 0 directory entries; no duplicate names; no unsafe names.
- **Byte custody:** all 110 package members are byte-identical to the raw
  Git blobs at cb701560 (`git cat-file`, read-only). 0 mismatches.
- **Population accounting fully resolved (111 → 110):** the tracked
  `src/nexus` set is 111 files; the wheel carries exactly the 110-file set
  `tracked − {src/nexus/providers/.gitattributes}`. The single unpackaged
  file is the declared metadata exclusion — **not a source gap**; no extra
  members, no missing members.
- **No normalization fiction:** every one of the 113 relevant raw blobs
  (111 `src/nexus` + `pyproject.toml` + `README.md`) contains **zero CR
  bytes**; wheel payload equals raw blob bytes exactly.
- RECORD: every member's `sha256=` (urlsafe, unpadded) and size match the
  actual member bytes; RECORD's own row empty; row set equals member set.
- Metadata: `Name: nexus-router`, `Version: 0.1.0` (≤80 chars, builder
  version regex), `Wheel-Version: 1.0`, `Root-Is-Purelib: true`, tag
  `py3-none-any` (filename consistent), `Requires-Python: >=3.11` equal to
  committed pyproject, `Generator: setuptools (83.0.0)`.
- **No native/compiled artifacts:** zero `.pyc/.pyo/.so/.pyd/.dll/.exe`
  members; also zero `.ovpn/.key/.log`.
- **5 console-script entries** in `entry_points.txt` equal the committed
  `pyproject.toml` `[project.scripts]` exactly (parsed independently via
  `tomllib`): `nexus-config`, `nexus-diagnostics`,
  `nexus-management` (`nexus.management.bootstrap:main`), `nexus-runtime`,
  `nexus-secrets`.

## 4. `proof.json` (8 checks, all pass) — and its caps

- SHA-256 matches the approved value; strict JSON parse (duplicate keys and
  non-finite constants rejected).
- Exactly four binding fields: `wheel_sha256`, `source_commit`,
  `package_sha256` (110 entries), `entries` (5).
- `wheel_sha256` equals the **actual** wheel hash; `source_commit` equals
  cb701560…; all 110 `package_sha256` values equal the SHA-256 of the
  **actual** wheel member bytes recomputed here; `entries` equal the wheel
  entry points and the committed pyproject scripts.
- **Caps:** the proof is **self-reported build custody only** — it contains
  no signature, no attestation field, and no producer-external guarantee.
  It binds the actual wheel bytes, the source commit and the entry targets;
  it does not attest the build process (toolchain, offline-ness) beyond what
  the producer's own audit recorded.

## 5. `.deb` (66 checks, all pass)

- **ar structure:** magic `!<arch>\n`; members exactly
  `debian-binary` / `control.tar.gz` / `data.tar.gz` in that order; 60-byte
  headers with valid `` ` ``+LF footers; sizes consistent; no trailing
  bytes; `debian-binary` content `2.0\n`.
- **control.tar.gz:** exactly 6 members. `preinst`/`postinst`/`prerm`/`postrm`
  mode **0755**; `control`/`md5sums` mode 0644. Each maintainer script is
  byte-equal to the frozen cb701560 blob with **only the declared
  substitutions** (`@RELEASE@` → wheel SHA, `@WHEEL@` → wheel filename); no
  residual markers remain.
- **First-install-only guards intact, not bypassed:** preinst refuses with
  "Nexus server upgrades are not yet qualified; existing installation
  preserved." and "No adoption, reset or upgrade is allowed."; postinst/postrm
  handle upgrade-abort paths as no-ops only. Control fields: Package
  `nexus-server`, Version `0.1.0+candidate.c1780ec9b47d`, Architecture `all`,
  Depends begins `python3 (>= 3.11), …`, protected first-install description.
- **data.tar.gz:** exactly the 5 expected files plus 0755 directory entries
  (uid/gid/mtime 0 throughout). Modes: embedded wheel 0644, installation.json
  0644, unit 0644, sysusers 0644, helper 0755.
- **Embedded wheel byte-identical to the built wheel** (exact byte compare).
- **Unit:** equals the wheel's `nexus-management.service` asset with
  `@RELEASE@` substituted; the state-dir boundary `--state-dir
  /var/lib/nexus-management` occurs exactly once and is extended with
  `--port 8766` (bound exactly once); `[Install] WantedBy=multi-user.target`
  footer appended.
- **sysusers fragment:** equals the wheel's `nexus.sysusers` asset with
  `@RELEASE@` substituted; installed at `usr/lib/sysusers.d/nexus.conf`.
- **Helper:** equals the frozen v1 `nexus-server-status` with exactly the two
  declared renderings — `PORT = 8765  # @MANAGEMENT_PORT@` (once) →
  `PORT = 8766`, and the one-time bootstrap-token print (once) →
  password-first guidance. Rendered helper contains `PORT = 8766`, the
  password guidance **exactly once**, **no** token print, and no
  credential-shaped literals.
- **md5sums:** covers all 5 data files, every md5 matches the actual member
  bytes, entries sorted.
- **installation.json manifest:** purpose
  `nexus-current-source-first-install-candidate-v2`; `builder_base_commit`
  and `wheel_source_commit` both cb701560…; `wheel_sha256`/`proof_sha256`
  bind the actual bytes; `package_count` 110; `management_port` 8766;
  `management_url` `http://127.0.0.1:8766/`; **`vpn_started`,
  `upgrades_qualified`, `publisher_authenticated` all false**; runtime target
  states password-first setup "not ready for user deployment"; the `files`
  map covers the 4 payload files (installation.json cannot hash itself) with
  exact sha256 + mode per file; all six `builder_files` hashes equal the
  SHA-256 of the committed cb701560 builder-script and five frozen asset
  blobs.

## 6. Version re-derivation (unmodified formula, outputs not executed)

The builder's version formula was reproduced exactly from the committed
`scripts/package_linux_server_current.py` source (read-only):
`sha256(json.dumps({purpose, wheel_sha256, wheel_source_commit,
builder_files, management_port}, sort_keys=True))[:12]` over the actual
bytes above yields suffix **`c1780ec9b47d`**, matching the deb filename and
manifest. It differs from the frozen a97 suffix `4276708745ce` (no collision).
No builder output was executed; nothing was installed.

## 7. Toolchain distinction (build vs runtime)

- The wheel's own metadata reports only `Generator: setuptools (83.0.0)`.
  The **build interpreter 3.14.6** (producer-reported) and the **repository
  test interpreter 3.12.10** are different facts: the former is build
  toolchain custody, the latter is where the 68-test population ran. This
  verification ran on 3.12.10.
- Because the payload is pure Python and byte-identical to the committed
  Git blobs with zero compiled artifacts, the build interpreter version
  cannot affect payload content; **no runtime qualification is implied** by
  either. Deb `Depends: python3 (>= 3.11)` and wheel `Requires-Python:
  >=3.11` remain the declared floor; actual runtime qualification stays a
  separate held matter.

## 8. Holds and non-claims (unchanged)

- No apt/dpkg/systemd execution, no app-server bind, no container/netns/SSH,
  no network use, no publish; nothing from the wheel or deb was imported,
  executed or installed.
- No source/test/old-record/CURRENT-STATUS/acceptance-register changes; no
  stage, commit, stash; pre-existing parked files untouched. This run adds
  only this receipt and its evidence directory.
- The 68-test population was **not** rerun (no new risk surface: read-only
  inspection of already-built artifacts). Campaign status unchanged
  (10F/4899P guard-[] per the prior replay receipt; RED stands).
- H01 installed-journey acceptance: **not claimed**. G16 remote: **held**.
  No source promotion to main. Frozen a97 artifacts unchanged.

## 9. Privacy

Repository receives only this receipt plus sanitized metadata (hashes,
counts, check results) under
`docs/web-control-centre/evidence/native-cb701-independent-20261214/`.
No private workspace paths, no raw source extracts, no credentials or
profiles, no private capture content are published here.

## 10. Evidence

- `evidence/native-cb701-independent-20261214/independent-verification.json`
  — all 118 checks with results, group summary (source 9, wheel 29, proof 8,
  deb 66, pkgjson 6), actual/approved hashes, method, role-custody,
  toolchain and proof-cap notes.
