# First-install-only native `.deb` at committed HEAD b5d39897 — receipt (2026-12-14)

**Verdict: DONE — a fresh first-install-only `.deb` candidate containing the
committed installed topology-preflight command, built unmodified-builder from the
qualified RAW-Git wheel re-bound byte-exactly to `b5d398971590239ef8235853237830151c1cb3bb`.
112/112 packaged members byte-equal committed Git blobs; 60/60 independent `.deb`
structural checks pass. Artifact acceptance by output inspection only: no H01
installed journey, no G17/H12/H9/ND08/READY or Linux host qualification, no
deploy/live/network action. Independent artifact delta review follows.**

All binaries, the proof and the verification JSONs live in a new owned private
workspace (`%TEMP%\opencode\native-topology-b5d39897-20261214\`, withheld here per
scope). The repository receives only this receipt plus sanitized evidence under
`docs/web-control-centre/evidence/native-topology-b5d39897-artifacts-20261214/`.

## 1. Identity

- Source commit: `b5d398971590239ef8235853237830151c1cb3bb`, branch
  `feature/web-control-centre-v01`; HEAD verified identical before and after the run.
- Wheel (reused, **not** rebuilt): `nexus_router-0.1.0-py3-none-any.whl`,
  **402,209 bytes**, sha256
  `fbbcdf0d9c0dc2d03b8e167e9bb588bddf8bfa7eec708ed677881f2f79d525b7` — the qualified
  RAW-Git wheel from `topology-installed-rawgit-20261214`, hash/bytes re-verified here.
- Historical `cb701560` candidate (`…c1780ec9b47d`, 5 entries, no installed
  command) and the frozen a97 artifacts are unchanged; nothing is superseded in place.

## 2. Wheel ↔ committed-source binding (raw Git, binary)

- Method: read-only binary `git cat-file` raw-blob reads of `b5d39897` — no
  `git archive`, no checkout, no smudge filters, no line-ending normalization
  anywhere (the prior Windows `git archive` CRLF hazard is avoided by construction).
- Population accounting: tracked `src/nexus` at b5 = **113**; tracked `nexus/`
  mirror = **113** with identical blob OIDs (mirror equality preserved until
  separate retirement); packaged = 113 − `providers/.gitattributes` = **112**;
  wheel carries exactly those **112** `nexus/` members (+5 dist-info, 0 directory
  entries, 0 strays, 117 total).
- **All 112 members are byte-identical to the actual b5 Git blobs** (0 mismatches);
  no packaged member contains any CR byte.
- Committed `pyproject.toml` at b5 is **LF** and declares the same metadata object
  and the same six-entry `[project.scripts]` map as the wheel's
  `entry_points.txt` (exact dict equality), including
  `nexus-topology-preflight = nexus.management.topology_collector:main` and
  `nexus-management = nexus.management.bootstrap:main`.
- Honest provenance distinction: the wheel's original build context was parent
  `27876285` raw blobs plus three admitted overlays; the build-time pyproject
  overlay was raw CRLF. **No whole-original-build-context byte equality and no
  signature claim is made**; the committed-source binding above is the operative
  proof, and the new self-reported proof distinguishes it from old overlay evidence.

## 3. Fresh self-reported v2 proof

- `proof.json` (private workspace), sha256
  `473dfff34e79f1b15b75f11ec3a8f35e0bc6d01e31a285e4f5e4e70783ad5c64`, four fields
  per the current v2 contract: `wheel_sha256` (actual wheel), `source_commit`
  (full `b5d398971590239ef8235853237830151c1cb3bb`), `package_sha256` (112 entries,
  from the actual wheel bytes verified byte-equal to the committed Git blobs),
  `entries` (actual six-entry map from the wheel).
- Exact `PROOF_SCOPE` string as committed in the builder: *"self-reported current-source
  wheel build custody; not a cryptographic attestation, signature or installation
  qualification"*. No publisher/origin trust or release qualification is implied.

## 4. Builder run (unmodified, exact inputs)

- Builder: `scripts/package_linux_server_current.py`, **unmodified**; worktree bytes
  byte-equal to the committed b5 blob for the builder and all five frozen v1 assets
  (the six `builder_files` hashes). `scripts/management_compose_bundle.py` (imported
  for the 93/95 pin constants only, not manifest-hashed) is CRLF-smudged in the
  worktree under the repo's `core.autocrlf=true`, Git-clean and CRLF-normalized
  equal to the committed blob — recorded, no Gitconfig changed.
- Interpreter: Python 3.12.10; pure stdlib helpers only; no dependency fetch, build
  or normalization.
- CLI: `--output <fresh private out dir> --wheel <qualified wheel> --artifact
  <fresh proof.json> --source-commit b5d398971590239ef8235853237830151c1cb3bb
  --port 8766` → **exit 0**; strict v2 inspection passed inside the single-read
  validate-and-package path.
- Result: `nexus-server_0.1.0+candidate.af4fad28e95b_all.deb`, **399,736 bytes**,
  sha256 `140fd1bc1da88649cd329bb87059e84614b7a482b2c6d014bdc69928bbb06c41`.
  Version suffix independently re-derived from the builder's binding digest and
  distinct from the historical cb701 suffix `c1780ec9b47d`.
- Manifest: `vpn_started`, `upgrades_qualified`, `publisher_authenticated` all
  **false**; `management_port` 8766; `management_url` `http://127.0.0.1:8766/`;
  `package_count` 112; `proof_scope` the exact string above.

## 5. Independent `.deb` inspection (60 checks, 0 failures)

Full list in the private verification JSON; summary in
`evidence/native-topology-b5d39897-artifacts-20261214/candidate-deb.json`:

- ar: exactly `debian-binary` (`2.0\n`) / `control.tar.gz` / `data.tar.gz`,
  standard 60-byte headers with `` ` ``\n magic; gzip members parse cleanly.
- control: six members; `preinst`/`postinst`/`prerm`/`postrm` mode 0755 and
  **byte-equal to the frozen v1 b5 blobs with only the declared `@RELEASE@`/`@WHEEL@`
  substitutions**; `md5sums` matches all five data members.
- First-install-only guards intact: preinst refuses any non-`install` transition
  ("upgrades are not yet qualified"), refuses existing state/unit/account
  ("No adoption, reset or upgrade is allowed"); postinst configure-only; prerm
  refuses unqualified transitions; postrm deletes no data/keys/accounts.
- data: embedded wheel **byte-identical** to the built wheel (mode 0644) under
  `opt/nexus/releases/<wheel-sha>/`; RECORD sha256/size integrity clean for every
  member; explicit parent-directory records present (dpkg unpack requirement).
- systemd unit: `--state-dir /var/lib/nexus-management --port 8766` boundary exactly
  once (single `--port`), `[Install] WantedBy=multi-user.target` appended,
  independently re-rendered from the wheel asset and byte-matched (mode 0644);
  sysusers fragment byte-matched (mode 0644).
- status helper: renders `PORT = 8766` exactly once, the frozen human-token print
  replaced by the **password-first first-use guidance exactly once**, no
  `bootstrap-token` text remains (mode 0755); no token is printed anywhere.
- `installation.json`: every field verified, including `builder_base_commit` and
  `wheel_source_commit` = b5, `proof_sha256` = actual proof, six `builder_files`
  hashes == worktree == committed b5 blobs, `files` map (4 entries) sha256/mode ==
  actual data bytes.

## 6. Isolation and scope

- **Nothing from the package was executed**: no dpkg/apt/systemctl, no app server,
  no Linux collect/worker, no VPN, no network, no SSH, no Docker, no host writes.
  All writes stayed inside the new private workspace plus this receipt and its
  evidence directory. Old artifacts unchanged; no deployment or release publication.
- The 211 source tests and the packaging-68 population were **not** rerun here per
  the bounded slice (no new risk: offline, byte-exact inputs, strict inspection
  pass, builder unmodified); parked untracked population remains exactly the 22
  pre-existing files from other sessions, untouched. No staged commits, no push,
  no stash; no source/test/STATUS/register changes.
- This is artifact acceptance by output inspection only. H01 installed journey,
  G17/H12/H9 and Linux host qualification remain open; the independent artifact
  delta review follows separately.

## 7. Evidence

- `evidence/native-topology-b5d39897-artifacts-20261214/wheel-bind-verification.json`
  — binding method, population accounting, 112/112 byte equality, entries proof,
  custody, proof sha/scope.
- `evidence/native-topology-b5d39897-artifacts-20261214/candidate-deb.json` —
  builder CLI/exit, candidate identity, manifest, 60-check summary, isolation.
- Private workspace (withheld): binding script + verification JSON, fresh
  `proof.json`, builder run record, inspection script + 60-check JSON, `out/`
  deb + `package.json`.