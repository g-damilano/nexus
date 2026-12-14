# Independent raw-byte validation of the first-install-only `.deb` candidate at b5d39897 (2026-12-14)

**Verdict: PASS_SCOPED_ARTIFACT_ONLY — 92/92 independent checks pass, 0 failures.**
Outcome-independent re-verification of the committed installed-topology first-install
candidate produced by the artifacts session. Artifact inspection only: **not** an
installed-Linux journey (H01), not ND08, not H9/H12, not G00–G17, not READY, not live
qualification, and no deployment, release or publisher authority.

## 1. Scope and method

- Target: the private-workspace `.deb` named by its own machine record
  (`out/nexus-server_0.1.0+candidate.af4fad28e95b_all.deb`, 399,736 bytes) and its
  `proof.json` / `out/package.json`, against committed HEAD
  `b5d398971590239ef8235853237830151c1cb3bb` (verified identical before and after).
- Wheel input: the existing corrected qualified wheel
  (`…\Temp\opencode\topology-installed-rawgit-20261214\dist\nexus_router-0.1.0-py3-none-any.whl`,
  402,209 bytes), reused read-only, not rebuilt.
- **Independent tooling only**: my own stdlib parsers (`ar` header walk, gz `tarfile`,
  `zipfile`, `csv`, `configparser`, `tomllib`, `json`, `email`, `hashlib`, `base64`) and
  binary `git cat-file --batch` / `git ls-tree -r -z` raw blob reads at b5. No
  `git archive`, no checkout, no smudge filters, no line-ending normalization anywhere.
- Producer JSONs were read but **not trusted as evidence**; every asserted value was
  re-derived from actual bytes. Builder constants (purpose, proof scope, state/port and
  helper markers) were re-derived from the **committed** builder blob via AST, never by
  importing or executing it. All identities and hashes live only in the machine evidence
  JSON below (no hand-transcribed hashes in this receipt).
- Transparency note: two intermediate runs failed on parser-side issues in my own script
  (ar name-field padding, tar dir-record trailing slashes, expected-list ordering). Both
  were script bugs, fixed without weakening any oracle; the final run is 92/92.

## 2. What was validated (all in the machine evidence JSON)

- **Identity**: `.deb` size/SHA matches the claimed candidate; wheel size/SHA matches the
  qualified wheel; `proof.json` size-bound SHA matches the manifest's `proof_sha256`.
- **ar structure**: exactly `debian-binary` (`2.0\n`) / `control.tar.gz` / `data.tar.gz`,
  standard 60-byte headers (zeroed mtime/uid/gid, mode 100644, `` ` ``\n magic), no
  duplicates, no trailing bytes.
- **Wheel ↔ committed source**: 117 wheel members (112 `nexus/` + 5 dist-info, no
  duplicates, no directory entries, no strays); **all 112 members byte-identical to the
  actual raw b5 Git blobs** (0 mismatches, 0 CR bytes); packaged-member blob OIDs equal
  the `nexus/` mirror OIDs; tracked `src/nexus` = 113, mirror = 113, mirror equality
  preserved; `providers/.gitattributes` is the only tracked-not-packaged path.
- **Metadata**: committed `pyproject.toml` at b5 is LF; its `[project.scripts]` map is
  dict-equal to the wheel's `entry_points.txt` (six entries, including the installed
  topology-preflight and management entries); project name/version equal wheel METADATA.
- **RECORD**: record set equals member set, self entry empty, sha256+size re-derived and
  correct for every member.
- **proof.json**: exactly four fields; `wheel_sha256` equals the actual wheel SHA;
  `source_commit` is the full b5; `package_sha256` equals my independently computed
  112-entry map from the actual wheel bytes; `entries` equals the actual entry-point map.
  Self-reported custody only — not attestation, signature, publisher or release trust.
- **Control tar**: exactly six members; `preinst`/`postinst`/`prerm`/`postrm` mode 0755,
  `control`/`md5sums` 0644; each maintainer script is byte-equal to the frozen v1 b5 blob
  with **only** the declared `@RELEASE@`/`@WHEEL@` substitutions (marker counts recorded:
  postinst 1+1; preinst/prerm/postrm contain no markers, substitution is a no-op there).
- **First-install-only guards intact**: preinst refuses every non-`install` transition
  ("upgrades are not yet qualified"), refuses existing unit/state/account paths
  ("No adoption, reset or upgrade is allowed"); postinst is configure-only; prerm
  refuses unqualified transitions and never removes state/account/keys; postrm contains
  no deletion or key/account action.
- **md5sums**: five lines, each matching the actual data-member bytes.
- **Data tar**: exactly 10 explicit parent-directory records (mode 0755) + 5 files, no
  duplicates, no unexpected paths; modes 0644/0755 as claimed.
- **Embedded wheel**: byte-identical to the qualified wheel, under the release-addressed
  path keyed by the wheel SHA.
- **systemd unit**: independently re-rendered from the wheel asset (release substitution,
  state-dir boundary exactly once, `--port 8766` appended once, `[Install]
  WantedBy=multi-user.target` appended once) and byte-matched; `8766` occurs exactly once;
  mode 0644.
- **sysusers fragment**: byte-identical to the wheel asset; mode 0644.
- **Status helper**: frozen b5 blob has the port marker and human-token print exactly
  once each; rendered copy re-derived byte-identically — `PORT = 8766` exactly once,
  password-first first-use guidance exactly once, no `bootstrap-token` text, no 8765
  residue; mode 0755. No token is printed.
- **installation.json**: every field re-derived and matched — purpose, both commits = b5,
  wheel SHA/filename, `package_count` 112, proof SHA/scope (exact builder string),
  version, target, port 8766, URL, `vpn_started`/`upgrades_qualified`/
  `publisher_authenticated` all `false`, `runtime_target`, four-entry `files` map with
  sha256/mode equal to the actual data bytes.
- **Builder custody and version re-derivation**: all six `builder_files` hashes equal both
  the worktree bytes and the committed b5 blobs (builder and frozen v1 assets unmodified);
  the candidate version suffix was **independently re-derived** from
  purpose + wheel SHA + wheel source commit + builder-file hashes + port using the
  committed builder's formula, matching the artifact filename and manifest version, and
  recorded as distinct from the historical cb701-era candidate suffix.
- **Producer `package.json` cross-check** (informational only): its manifest equals the
  manifest inside the `.deb`, and its package name/size/SHA equal the actual file.

## 3. Isolation

- Nothing packaged was executed: no maintainer scripts, no dpkg/apt/systemctl/systemd,
  no application, no collector/worker, no VPN, no network, no SSH, no Docker, no produced
  binaries.
- No source, test, STATUS or register edits; no stage, commit, push, build, new
  environment or replay. HEAD, index, stash and all parked/untracked files (including the
  active full-replay records that appeared during this run) are untouched; producer
  artifacts and records preserved unmodified.
- Writes limited to this receipt plus the machine evidence directory; the validation
  script lives only in a private temp location and is not committed.

## 4. Evidence

- `evidence/native-topology-b5d39897-independent-20261214/independent-deb-validation.json`
  — machine-generated: all SHA64/blob40 values, per-check results (92 checks), derived
  version, population counts, and scope statement. Identity references in this receipt
  point to that record rather than restating hashes.

Open gates remain separate: H01 installed journey, ND08, H9/H12, G00–G17, Linux host
qualification, deployment and release authority are untouched by this validation.
