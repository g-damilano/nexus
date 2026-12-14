# Independent review: installed expert command `nexus-topology-preflight` (source + actual wheel)

Date: 2026-12-14
Reviewer: independent focused review (whole-installed-command source + actual wheel), single agent.
Subject: producer receipt [topology-installed-command-receipt-20261214.md](topology-installed-command-receipt-20261214.md) incl. its correction section; HEAD `27876285cfef7de558645d148fa3aa5d81a9826d` (verified); all changes uncommitted in the working tree.

## Verdict

**PASS_SCOPED_INSTALLED_COMMAND_ONLY — no required repair.**

Scope of the pass: the read-only topology preflight collector is a real installed
expert command whose payload is content-faithful to Git HEAD plus the two new
modules, with the frozen evaluator carried byte-exactly. This is NOT a deployment,
host-inspection or Linux qualification (see Holds).

## What was independently verified

### 1. Source review (actual git diff, not the receipt's description)

- `pyproject.toml`: single added line, sixth console script
  `nexus-topology-preflight = nexus.management.topology_collector:main`; other five unchanged. Current SHA-256 `6060A2096A6599FD6DCDB28A8EA69324F76BC244B407B40EDF4344B05F85A35D` matches the producer record.
- `src/nexus/management/topology_preflight.py` (new) and `nexus/management/` mirror: byte-equal to each other and to the frozen HEAD blob `scripts/management_topology_preflight.py` (verified via `git cat-file` byte comparison, LF). SHA-256 `4B63F53513CFD207FA33C108686BE3FE13AF159016B3A111686500ACD2E04435` — the frozen pin, carried byte-for-byte. The frozen evaluator has no `__main__` block; the packaged module preserves that.
- `src/nexus/management/topology_collector.py` (new) + mirror: byte-equal mirrors; SHA-256 `36D94C88669C68E16A40AA8DBA1DA77F8529347E6BBF6968C7D1F419C59596FA` (authoritative record value; the chat transcription error does not affect records). Diff vs the frozen HEAD collector is exactly the three documented changes: docstring path, `__package__` path block removed in favour of the relative in-package import, and the usage line naming the installed command. No logic duplication, no behavioural delta; `__main__` dispatch preserved.
- Packaged purity: evaluator imports only `ipaddress`; collector imports only `__future__`, `json`, `re`, `sys`, `pathlib` and the relative evaluator. No `sys.path` mutation, no server/runtime import, no log writes; the collector's sole `open(` is the read-only procfs read inside `ProcReader`. No `socket`/`subprocess` usage in either module.
- Wrappers (`scripts/management_topology_preflight.py`, `scripts/management_topology_collector.py`): guarded repo SRC path setup + explicit named reexports only; AST check confirms no `FunctionDef`/`ClassDef` (no copied logic). Reexport coverage is exact: every frozen collector name (public and private, incl. `_reject`) is reexported, nothing extra; every frozen evaluator public name is reexported. The collector wrapper carries the restored two-line `__main__` dispatch (post-fix SHA `BD04A41174E8A47B3F9F222A886B6FEA39C1836B3EE6F301F3AD7C4328C66349`); the preflight wrapper correctly has none (frozen evaluator had none).
- Entry boundary (`tests/test_management_entry_boundary.py`): exact-set oracle extended 5→6 with an admitted-extension comment; the other five bindings are still asserted unchanged — authorized extension, not a relaxation.
- Builder (`scripts/package_linux_server_current.py`): `ENTRY_TARGETS` 5→6; wheel-proof entry gate now additionally requires the topology binding exactly; `ENTRY_POINTS` fixture retargeted; new refusal cases for tampered and missing topology entry; inspection-binding test asserts 6 scripts and the topology target. Legacy `scripts/package_linux_server.py`, v1/v2 builders, frozen 93/95 and the H12 memo are untouched (`git diff --name-only` contains only the eight slice files).
- Retargeted tests: the 142-case oracle population (65 collector + 77 evaluator) is preserved; diffs are import retargets to the packaged modules plus removal of the ROOT sys.path block — no assertion weakened.
- New `tests/test_topology_installed_command.py` (post-fix SHA `8DE1E37ED3106AB4898811282291922B9454A274E4D452766603BCDE57603A7F`): 16 offline in-process cases, including the two correction regressions that exercise the wrapper's own entry via `runpy.run_path(..., run_name="__main__")` with a throwing `ProcReader` stub proving the BLOCKED path constructs no reader.
- Custody drift: all 16 file hashes recorded by the producer (file-hashes + correction-file-hashes) match the current working tree byte-for-byte. No drift.
- Unaccounted consumers: repo-wide grep finds no live code importing the old `scripts.management_topology_*` modules except the new identity tests; remaining references are historical evidence documents/scripts (out of scope) and replay-driver test-name lists (names unchanged).

### 2. Independent focused campaign (canonical 3.12 safe_pytest)

Command: `python scripts/safe_pytest.py` over the five files (system Python 3.12.10).
Result: **211 passed**, per-file 65 + 77 + 13 + 40 + 16; deselections 0;
`Offline guard blocked events: []`; exit 0. Logs:
`topology-installed-command-independent-20261214/independent-focused-campaign-20261214.log`,
`independent-collect-only-20261214.log`.

### 3. Actual wheel (independent ZIP parse, not the producer's verification)

`nexus_router-0.1.0-py3-none-any.whl`: 404,427 bytes, SHA-256
`A2910898A2B026E91662F6173DBFD383B13EB122D02089D1589FDD4161A44AB1` (matches record).
117 members = 112 package + 5 dist-info, 0 stray; every RECORD hash verifies;
`entry_points.txt` carries exactly the six console scripts with the topology
binding exact. Payload against Git parent `27876285…` plus the two new modules:

- 111 tracked `src/nexus` files at HEAD + 2 untracked new modules = 113 prospective; tracked-not-in-wheel is exactly `src/nexus/providers/.gitattributes` → 112 packaged. Arithmetic confirmed.
- Both new modules: wheel members byte-equal the working-tree files (LF); evaluator member SHA equals the frozen pin; collector member SHA equals the authoritative record.
- 110 tracked members: 1 byte-equal to the HEAD blob, 109 equal after LF normalization, **0 real content divergences** (full-population comparison, not a sample).
- Build interpreters recorded separately: build 3.14.6 (Anaconda, setuptools 83.0.0/wheel 0.47.0, 0 blocked audit events); runtime/test 3.12.10. No rebuild was performed in this review.

### 4. Installed replay (producer-owned venv-312, reused after verification)

venv Python 3.12.10. Installed byte map: 112 files (excluding `__pycache__`) byte-equal the 112 wheel members; no extras, no gaps. Imports resolve under `site-packages`, not the repo. From a neutral cwd with `PYTHONPATH` cleared, on the **actual Windows process**:

- `nexus-topology-preflight` (no args) → exit 0, installed usage, nothing read, empty stderr.
- `--help` → exit 0, installed usage.
- `python -Im nexus.management.topology_collector --help` → exit 0.
- `--collect --profile DIRECT-SERVER --invocation direct` → exit 2, `BLOCKED` / `non_linux_platform_unsupported`, `collected:false`, all six authority flags false, empty stderr.

No Linux collect, no fake-platform process, no server/socket/netns/Docker/SSH/browser was exercised; the 142 source cases use in-process fakes only. Full results: `topology-installed-command-independent-20261214/independent-installed-replay-20261214.json`, `independent-wheel-verification-20261214.json`.

## Review notes (accuracy; not required repairs)

1. **Custody wording overstates byte-level provenance.** The receipt states the source of truth is "git archive … (LF blobs …) … each LF-normalized". The producer build script LF-normalizes only the 13 overlays; the base tree it built from is a checkout-style export whose tracked members are CRLF in the wheel (109 of 110). Payload *content* fidelity is complete (zero divergence after LF normalization; slice modules byte-exact), and the producer's own wheel verification compared wheel↔src-tree (true) but never wheel↔LF-blob, which is why this went unrecorded. Correct custody statement: **wheel content == HEAD content (LF-normalized) for all 110 tracked members + byte-equal for the 2 overlays; wheel bytes for tracked members are CRLF-style**. No action required for the installed-command qualification; the next custody record should state this precisely.
2. **Receipt artifact-table misattribution confirmed.** The table credits the preflight wrapper with reexporting `_reject`; `_reject` belongs to the collector wrapper (the frozen evaluator defines no `_reject`). Code is correct; only the table row is inaccurate — matching the coordinator's note.
3. **Pre-existing worktree line-ending drift (informational).** Four tracked files (`management/accounts.py`, `configuration.py`, `provider_setup.py`, `providers/library.py`) carry mixed line endings in the working tree that `git status` does not surface (clean after normalization); the wheel carries the fully-CRLF form. Untouched by this slice and semantically irrelevant for a `py3-none-any` wheel.

## Holds preserved

- H9/H12/G00/G17/H01 remain HOLD; no method certification or human acceptance by inference.
- No ND-08 closure; no live deployment, no server provisioning, no actual Linux host qualification, no clean-host acceptance.
- The evaluator remains fixture-only; ND-02 source+fixture qualification unchanged. DNS/firewall/Docker/VPN domains remain unobserved.
- No merge, commit, push, stage or status/register update was performed by this review; all producer changes remain uncommitted in the working tree. Other untracked work (native-replace-*, probe-debug.js) was left untouched.
- New writes from this review are confined to this receipt and `docs/web-control-centre/topology-installed-command-independent-20261214/` (two JSON evidence files, two campaign logs).

## Verbatim SHA-256 values (filesystem-computed during this review)

- Packaged/installed evaluator: `4B63F53513CFD207FA33C108686BE3FE13AF159016B3A111686500ACD2E04435`
- Packaged/installed collector: `36D94C88669C68E16A40AA8DBA1DA77F8529347E6BBF6968C7D1F419C59596FA`
- Candidate wheel: `A2910898A2B026E91662F6173DBFD383B13EB122D02089D1589FDD4161A44AB1` (404,427 bytes)
- `pyproject.toml` (current): `6060A2096A6599FD6DCDB28A8EA69324F76BC244B407B40EDF4344B05F85A35D`
- Collector wrapper (post-fix): `BD04A41174E8A47B3F9F222A886B6FEA39C1836B3EE6F301F3AD7C4328C66349`
- Installed-command test (post-fix): `8DE1E37ED3106AB4898811282291922B9454A274E4D452766603BCDE57603A7F`

---

## ADDENDUM — bounded raw-Git provenance diagnosis (coordinator-directed, 2026-12-14)

This addendum supersedes the disposition of review note #1 above. Coordinator
directive: raw-Git custody is a named artifact provenance defect, not optional
wording; diagnose before any artifact repair; no tests/build/install/source
edits in this task. All comparisons below used binary reads only
(`zipfile.ZipFile.read`, `tarfile.extractfile().read()`,
`subprocess.run(..., capture_output=True)` on `git cat-file`/`git archive`) —
no text mode, no PowerShell line joining. `git status` was not used as byte
evidence.

### 1. Exact counts — wheel (112 members) vs actual Git parent `27876285cfef7de558645d148fa3aa5d81a9826d`

- **RAW byte match: 1** — `nexus/providers/index.json` (74 B; wheel SHA == Git blob SHA; Git blob has 5 LF, 0 CRLF; wheel == Git raw).
- **CRLF-only mismatches: 109** — wheel bytes != Git blob bytes, but `wheel.replace(CRLF, LF) == Git blob` for all 109 (full population, not a sample).
- **Other (non-line-ending) mismatches: 0.**
- **New-module direct LF bindings: 2** — `nexus/management/topology_collector.py` and `nexus/management/topology_preflight.py` byte-equal the working-tree LF files (SHA-256 `36D94C88…596FA` / `4B63F535…4435`).
- Total: 1 + 109 + 0 + 2 = 112. Full per-member map with both hashes and sizes: `topology-installed-command-independent-20261214/independent-raw-git-provenance-map-20261214.json`.

Representative CRLF-only members (Git raw vs wheel):

| member | Git size / SHA-256 | wheel size / SHA-256 | wheel LF-normalized SHA == Git SHA | wheel == archive member |
|---|---|---|---|---|
| `nexus/__init__.py` | 1007 B / `B545263251DEEFFD3B6E7B2A21379BD110010825C54632DDE8D30578A0101E81` | 1035 B / `9E7517A0A9CD7CBF5BEBF4BADF8CC0E3A692F754F4EB2BE27F9BA7B614E8D9AC` | yes | yes |
| `nexus/cli.py` | 17854 B / `41EB81BD4BEB0CB36B8EB8628D3237A7EDED400988ED0A85D7B8AB693B8B1FA2` | 18368 B / `BE0197366BAACBC3D2E32BDACA8386CE44D55F907ED3AEDF6F432B7B2E25F7E5` | yes | yes |

All 110 existing package members are also byte-equal to their `base.tar`
archive members (110/110), and the installed venv byte map is 112/112 == wheel
(unchanged from the main review).

### 2. Producer extraction method (read-only inspection of the approved Temp slice)

`overlay_and_build.py` (2,453 B) contains **no extraction
step**: it only writes the 13 explicit overlays (each LF-normalized via
`.replace(b"\r\n", b"\n")`) into the pre-existing `src-tree`, then builds with
setuptools under an audit guard. The base tree came from `base.tar`
(216,596,480 bytes; 6,146 files + 841 dirs — file count exactly
matches the receipt's "LF blobs, 6146 files" archive claim).

`base.tar` is **byte-identical to a fresh binary `git archive --format=tar
HEAD`** executed during this diagnosis (whole-tar SHA-256 prefix `17D590E3…`,
identical bytes; uniform member mtime = HEAD commit time 1797250646,
uid 0/root, mode 0664 — the `git archive` signature). Therefore the producer's
extraction was a **binary git-archive tar, NOT PowerShell text stdout** (a text
pipeline would re-encode and could not reproduce the archive bytes exactly).

### 3. Earliest cause — EVIDENCED (not UNKNOWN)

`git archive` on this host (git 2.56.0.windows.4, repo `.gitattributes`
`* text=auto`, `core.autocrlf=true`) **applies eol conversion during export**:
isolation probes on `src/nexus` — default config: 110/111 CRLF members;
`-c core.autocrlf=false`: 110/111 CRLF; `-c core.autocrlf=input`: **0 CRLF**
(LF). The single raw match is explained by `src/nexus/providers/.gitattributes`
(`*.json text eol=lf`) forcing `index.json` to stay LF through the archive.

Causal chain, earliest first: (1) Git blobs at `27876285` are LF (0 CRLF,
verified by binary `git cat-file`); (2) the `git archive` export step on this
Windows host converts `text=auto` members to CRLF — **this is where the
non-raw bytes enter**; (3) `base.tar`/`src-tree` carry those CRLF bytes
faithfully; (4) the 13 overlays are LF-normalized by the build script;
(5) setuptools/wheel and the venv install preserve bytes (wheel == archive
members 110/110; installed == wheel 112/112). No later step introduced or
removed the divergence. The receipt's custody statement "git archive … (LF
blobs …) … each LF-normalized" is therefore **false as written** for 109 of
110 tracked members: the archive bytes are CRLF, and only the overlays were
LF-normalized. The producer's own `verify_wheel.py` compared wheel↔`src-tree`
(true) and never wheel↔Git-blob, which is why this went unrecorded.

### 4. Verdict impact

- The 211-pass campaign stands with **no semantic code gap** (content fidelity
  is complete: 0 real divergences; frozen evaluator byte-exact; 2 new modules
  byte-exact). No new test campaign was run or is required by this finding.
- The prior `PASS_SCOPED_INSTALLED_COMMAND_ONLY` is **not withdrawn for command
  behavior**, but its artifact-custody claim is now explicitly **capped**: the
  candidate wheel does **not** freeze actual Git parent bytes for 109 of 110
  tracked members. Per coordinator direction this is a named provenance defect
  requiring qualified repair (rebuild from raw LF bytes — e.g. `core.autocrlf=input`
  archive or per-file `git cat-file`/`git show` extraction — then re-verify raw
  equality and re-run the installed replay). **No repair was performed here**
  (no build/install/test/source edits authorized in this task); whitespace
  conversion/restores were not attempted, and the byte difference was not
  dismissed as "irrelevant for a py3-none-any wheel".
- Holds unchanged: H9/H12/G00/G17/H01, no ND-08 closure, no Linux host
  qualification, evaluator fixture-only, no deployment/live operations, no
  merge/commit/push. Writes from this addendum: this section (appended to the
  existing review) and
  `topology-installed-command-independent-20261214/independent-raw-git-provenance-map-20261214.json`.

---

## DELTA — artifact-only review of the raw-Git corrected wheel (coordinator-directed, 2026-12-14)

Coordinator directive: review the NEW producer artifact only; no 211 retest, no
build/install/source repeats; preserve the old reports and this diagnosis. All
comparisons binary-only (`zipfile.read`, `git cat-file blob` via
`subprocess.run(capture_output=True)`); no text mode, no PowerShell line
joining; `git status` not used as byte evidence. Machine record:
`topology-installed-command-independent-20261214/independent-rawgit-delta-verification-20261214.json`.

### 1. New wheel identity and structure (independently read)

`...\topology-installed-rawgit-20261214\dist\nexus_router-0.1.0-py3-none-any.whl`:
SHA-256 `FBBCDF0D9C0DC2D03B8E167E9BB588BDDF8BFA7EEC708ED677881F2F79D525B7`,
402,209 bytes — matches the producer record and the filesystem pin. 117 members
(112 package + 5 dist-info), 0 stray; RECORD sha256/size verified for every
member (0 problems, 0 missing); entry_points.txt exactly 6 entries including
`nexus-topology-preflight = nexus.management.topology_collector:main`; METADATA
`Name: nexus-router` / `Version: 0.1.0` / `Requires-Python: >=3.11`; WHEEL
`Tag: py3-none-any`, `Root-Is-Purelib: true`.

### 2. RAW Git-byte custody — CLOSED (110/110 + 2/2)

Per-file binary comparison against `git cat-file blob` at
`27876285cfef7de558645d148fa3aa5d81a9826d`, **no normalization permitted or
performed**:

- **110/110 existing package members: wheel bytes == raw Git blob bytes** (byte-equal, full population).
- **0 CR bytes in any of the 112 package members** (all raw blobs CR-free, overlays LF).
- **2/2 new modules**: `nexus/management/topology_collector.py`
  (`36D94C88…596FA`) and `nexus/management/topology_preflight.py`
  (`4B63F535…4435`) — wheel bytes == frozen pins == working-tree LF files ==
  `nexus/` mirrors.
- Producer input map re-verified independently: 115 rows = 112 git-blob + 3
  admitted overlays; **0 rows failing my own cat-file re-verification**; 0 git-blob
  rows with CR > 0. The 3 overlays: `pyproject.toml` (`6060A209…A35D`, CRLF in
  the worktree — 76 CR — admitted RAW as declared; **not a package member**), and
  the two LF topology modules.
- `README.md`: raw blob CR-free, 55,296 bytes, SHA `9E2C30F6…`; first line present
  in METADATA; producer-tree README byte-equal to the git blob.
- Sole tracked file not packaged: `src/nexus/providers/.gitattributes` (unchanged
  accounting; 111 tracked − 1 not packaged = 110 existing members).

**METADATA CR is separate, not a package-blob defect:** METADATA contains CRLF
(old wheel too); the per-member dist-info CR pattern old == new (email serializer /
RFC 5322 behavior). Recorded explicitly — no "zero CR in the whole zip" claim is
made or implied.

### 3. Producer records + receipt correction reviewed

`rawgit-build-report`, `rawgit-wheel-verification`, `rawgit-install-verification`
(evidence dir) and `rawgit-artifact-hashes-20261214.txt` (all 5 pins match the
filesystem) are corroborated field-for-field by my independent verification. The
receipt's Supersession section **withdraws the false prior raw-Git-LF custody
claim** for the OLD wheel (`A2910898…4AB1`): old artifact preserved
historical/behavior-only, the 211 campaign remains valid, no
"py3-none-any makes it irrelevant" hand-wave. The old 13-overlay build context is
NOT current (wrapper/test drift acknowledged in the receipt); **no all-source
custody claims from that context are reused here.**

### 4. Source-drift confirmation (no retest)

`git diff` shows the **same 8 modified files** as the 211-pass source snapshot;
all **16/16 recorded hash pins show zero drift** (source, tests, mirrors,
pyproject, wrappers). No source/test/packaged-module bytes changed → per
directive, the 211-pass campaign was **not** replayed and none is required by
this delta.

### 5. Installed-runtime replay on the producer's reinstalled venv-312

venv-312 (Python 3.12.10) reinstalled by the producer with the NEW wheel; no
install/build performed by this review. Neutral cwd
(`C:\Users\giaco\AppData\Local\Temp\opencode`), PYTHONPATH cleared:

- **112/112 installed members byte-equal the NEW wheel** (excluding `__pycache__`);
  0 mismatches, 0 extra, 0 missing; 6 installed entry points.
- Import resolves under `venv-312\Lib\site-packages`, not the repo.
- Console exe: no-args → exit 0 + installed usage (stderr empty); `--help` → exit 0;
  `python -Im nexus.management.topology_collector --help` → exit 0.
- `--collect --profile DIRECT-SERVER --invocation direct` on this real Win32
  host → **exit 2, `BLOCKED` / `non_linux_platform_unsupported`,
  `collected:false`, all six authority flags false, stderr empty.**
- Not performed: ProcReader construction, proc/host reads, network/socket/netns,
  SSH, Docker, real server interaction.

### 6. Qualification limits

Data/direct-copy metadata evidence only — not a normal-host installation
qualification; no ND-08 / H01 / H12 / G00 / G17 closure; no publisher
attestation or deb-install claim; parent + overlays are not committed-source
proof; Linux-host qualification remains separately authorized.

### 7. Verdict

**PASS_SCOPED_INSTALLED_COMMAND_ONLY** — the raw-Git byte provenance defect
diagnosed in the addendum above is **closed for the candidate artifact**: 110/110
existing members raw-equal their Git blobs at the parent, 2/2 new modules
pin-exact, installed runtime byte-identical to the wheel, entry behavior
unchanged. **No artifact repair is required.** Holds unchanged (H9/H12/G00/G17/
H01, no ND-08, no Linux-host or clean-host qualification, no deploy/live
actions, no commit/stage). Writes from this delta: this section and the machine
JSON named in its header; the old reports and diagnosis above are preserved
untouched.
