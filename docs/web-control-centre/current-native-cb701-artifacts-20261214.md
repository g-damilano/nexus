# Current-source native wheel + first-install-only `.deb` at committed HEAD cb701560 — receipt (2026-12-14)

**Verdict: DONE — a fresh local wheel and first-install-only `.deb` candidate built
offline from byte-exact raw Git blobs of `cb7015604b92015ad428d77c6ed3958aa77a9ccf`
(Option B + provider backend), using `scripts/package_linux_server_current.py`
unmodified. 52/52 structural checks pass. This is artifact acceptance by output
inspection only: no installed-journey (H01) claim, no global release qualification,
no deploy/live/network action.**

All binaries, proof and verification JSONs live in a new private workspace outside
the repository (`<private-workspace>`, withheld here per scope). The repository
receives only this receipt plus sanitized evidence under
`docs/web-control-centre/evidence/native-cb701-current-artifacts-20261214/`.

## 1. Identity

- Source commit: `cb7015604b92015ad428d77c6ed3958aa77a9ccf`, branch
  `feature/web-control-centre-v01`; HEAD verified identical before and after the run.
- Supersedes nothing: the frozen a97 artifacts remain untouched
  (wheel `26261d78…e65e`, 108 members; deb `…4276708745ce_all.deb`, sha `1e81c4b6…1437c`).

## 2. Source custody (extraction)

- Method: read-only `git cat-file --batch` raw-blob extraction — no checkout, no
  smudge filters, no line-ending normalization anywhere.
- Population: `pyproject.toml`, `README.md` and all **111** tracked `src/nexus`
  files at cb701560 (113 extracted files total).
- Every extracted blob contains **zero CRLF bytes** in Git storage; wheel payload
  bytes therefore match raw blobs exactly, with no normalization handwave.
- Untracked parked files in the working tree (integrated-provider replay evidence,
  native-replace docs/scripts/tests, modified `CURRENT-STATUS.md`) were not
  collected and not touched.

## 3. Wheel build (offline)

- Toolchain, same lineage as the canonical a97 wheel: local Python 3.14.6,
  setuptools 83.0.0, wheel 0.47.0.
- Build via `setuptools.build_meta.build_wheel` directly against the raw LF tree:
  no pip, no package index, no build isolation, no network. A process audit hook
  blocked-class list (`socket.connect`, `socket.getaddrinfo`, `socket.sendto`,
  `urllib.Request`, `http.client.send`, `subprocess.Popen`) recorded **zero**
  network events during the build.
- Result: `nexus_router-0.1.0-py3-none-any.whl`, **388,109 bytes**,
  sha256 `a0afeaa85c35dd09cbb3bc2d6627b9992a8318e6d4a81817fdbf7da3798eac9b`.

### Population accounting (111 vs 110, resolved)

- Tracked `src/nexus` files at cb701560: **111**; at a97f0b5f: 109.
  Delta: `src/nexus/management/provider_sample_verifier.py` and
  `src/nexus/providers/local_transport.py` (added at cb701560).
- Wheel `nexus/` package members: **110** (+5 dist-info members, 0 directory
  entries, 115 total). The single tracked file not packaged is
  `src/nexus/providers/.gitattributes` (not package data) — the same exclusion
  a97 applied. "111" is the tracked-file count; 110 is the packaged count; the
  builder's own strict inspection reports `package_count: 110` consistently.
- All 110 package members are **byte-identical** to their raw Git blobs
  (0 mismatches); no extra members; RECORD sha256/size integrity clean;
  metadata `nexus-router 0.1.0`, Wheel-Version 1.0, tag `py3-none-any`,
  Root-Is-Purelib true.
- The wheel is **not** a retained 93/95 pin.

### Proof and entries

- `proof.json` sha256 `08b4b3b6429f16bdd3e134722b1b525b3b4f89ec70be1dca6c2c699365e624b8`,
  derived from the actual wheel bytes: `wheel_sha256`, `source_commit`
  (cb701560…), a 110-entry `package_sha256` map, and `entries`.
- The 5 console-script entries equal the committed `pyproject.toml`
  `[project.scripts]` exactly (verified against the raw committed blob):
  `nexus-config`, `nexus-diagnostics`, `nexus-management`
  (`nexus.management.bootstrap:main`), `nexus-runtime`, `nexus-secrets`.
- **Proof scope: self-reported build custody only — not a cryptographic
  attestation, signature or publisher guarantee.**

## 4. `.deb` candidate build

- Builder: `scripts/package_linux_server_current.py`, **unmodified**; committed
  frozen v1 assets (`preinst`/`postinst`/`prerm`/`postrm`/helper) verified
  byte-identical to their cb701560 blobs before use.
- Strict v2 `inspect_current_wheel` PASS on wheel + proof; builder CLI run with
  `--source-commit cb701560… --port 8766` into a fresh output directory; exit 0.
- Result: `nexus-server_0.1.0+candidate.c1780ec9b47d_all.deb`, **385,458 bytes**,
  sha256 `e9b12d5685ea8a7cd9cf5ffc9e2245475ccc5789bd318325d0ea6d33c0edc3d6`.
- Version suffix `c1780ec9b47d` is bound by the builder to wheel SHA + source
  commit + builder/helper bytes + port 8766; re-derived independently and
  differs from the frozen a97 suffix `4276708745ce` (no collision).
- Manifest flags all false as required: `vpn_started`, `upgrades_qualified`,
  `publisher_authenticated`; `management_url` `http://127.0.0.1:8766/`.

## 5. Independent structural verification of the `.deb`

52 checks, **0 failures** (full list in private verification JSON; summary in
`evidence/native-cb701-current-artifacts-20261214/candidate-deb.json`):

- ar members exactly `debian-binary`/`control.tar.gz`/`data.tar.gz`; debian-binary `2.0`.
- All four maintainer scripts mode `0755`, byte-equal to the frozen v1 sources
  with only the declared `@RELEASE@`/`@WHEEL@` substitutions; first-install-only
  guards unchanged ("upgrades are not yet qualified", no adoption/reset/upgrade).
- Embedded wheel byte-identical to the built wheel, mode `0644`;
  `installation.json` equals the builder manifest; `builder_files` hashes match
  worktree bytes and committed cb701 blobs.
- Unit binds `--port 8766` with the state-dir boundary exactly once (mode `0644`);
  helper renders `PORT = 8766`, contains no bootstrap-token print, and carries
  the password-first first-use guidance exactly once (mode `0755`); sysusers
  fragment present; `md5sums` match every data member.

## 6. Isolation and holds (unchanged)

- No apt/dpkg/systemd execution, no app-server bind, no container/SSH/deploy,
  no network use, no publish; all writes stayed inside the new private workspace
  plus this receipt and its evidence directory.
- No staged commits; working tree carries only the new receipt + evidence files
  from this run (pre-existing parked/modified files untouched).
- The 68-test unchanged population was **not** rerun: the build raised no new
  risk (offline, byte-exact inputs, builder inspection strict-pass), and the
  fresh exact-HEAD full replay at cb701560 is already receipted in
  `integrated-provider-cb701560-replay-20261214.md` (campaign remains RED).
- H01 installed-journey acceptance: **not claimed** — artifact acceptance here is
  output inspection only. H12 hold and source pins unchanged. No global release
  qualification. Frozen a97 artifacts unchanged.

## 7. Evidence

- `evidence/native-cb701-current-artifacts-20261214/wheel-build.json` — extraction,
  toolchain, no-network audit, wheel hashes, population accounting, proof scope.
- `evidence/native-cb701-current-artifacts-20261214/candidate-deb.json` — builder
  invocation, manifest, version derivation, verification summary, isolation.
- Private workspace (withheld): extraction manifest, build audit, wheel
  verification, builder command/output, candidate verification, wheel, proof, `.deb`.