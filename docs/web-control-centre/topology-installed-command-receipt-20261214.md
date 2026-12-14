# Receipt: installed expert command `nexus-topology-preflight` (packaged topology slice)

Date: 2026-12-14
Branch: `feature/web-control-centre-v01`
Head at slice start: `27876285cfef7de558645d148fa3aa5d81a9826d`
Interpreters: build 3.14.6 (Anaconda `C:\ProgramData\anaconda3\python.exe`, setuptools 83.0.0 / wheel 0.47.0); runtime/test/install 3.12.10 (system Python, canonical `scripts/safe_pytest.py` offline guard).

This slice delivers ONE bounded increment: the read-only topology/interoperability
preflight collector becomes a real installed expert command through the canonical
packaged management package, with the old `scripts/` modules reduced to explicit
compatibility reexport wrappers and the evaluator carried byte-for-byte. Nothing is
wired into the status endpoint, installer defaults, engine or routing. No live host
was inspected. Per the slice directive: **no stage, commit, merge or push happened**;
all changes remain in the working tree, uncommitted.

## Deliverables

| Artifact | State |
| --- | --- |
| `src/nexus/management/topology_preflight.py` | New; **byte-equal** to frozen evaluator (pin `4B63F535…4435`, verified) |
| `src/nexus/management/topology_collector.py` | New; collector semantics unchanged except: relative evaluator import, `__package__` path block removed, usage line names the installed command |
| `nexus/management/topology_preflight.py`, `nexus/management/topology_collector.py` | New; byte-equal mirrors of the two `src/` modules |
| `scripts/management_topology_preflight.py` | Rewritten as compatibility reexport wrapper (guarded SRC path setup + explicit named reexports incl. `_reject`; no copied logic) |
| `scripts/management_topology_collector.py` | Rewritten as compatibility reexport wrapper (same shape; public + private surface) |
| `pyproject.toml` | 6th console script: `nexus-topology-preflight = nexus.management.topology_collector:main` |
| `scripts/package_linux_server_current.py` | `ENTRY_TARGETS` 5→6; `TOPOLOGY_ENTRY` bound exactly in the wheel entry proof |
| `tests/test_management_entry_boundary.py` | Exact-set oracle extended to 6 with admitted-extension comment |
| `tests/test_linux_server_package_current.py` | Fixture/renames/lengths 5→6; topology-target tamper + missing-target refusals added |
| `tests/test_management_topology_collector.py`, `tests/test_management_topology_preflight.py` | Retargeted imports to packaged modules (ROOT sys.path block removed; AST purity scans now import `nexus.management.topology_preflight`) |
| `tests/test_topology_installed_command.py` | New, 14 cases: pyproject map, target resolution, AST purity + frozen pin, mirror equality, CLI exit contract in-process, wrapper reexport **identity**, no-sys-path-mutation |
| `docs/web-control-centre/evidence/topology-installed-command-20261214/` | Sanitized evidence (campaign logs, collect-only, build/verify/installed-check JSON) |
| This receipt | New, untracked |

**Never touched (verified `git diff --stat` empty):** `scripts/package_linux_server.py`,
`scripts/management_compose_bundle.py` (legacy 5-entry pins), v1 builder, frozen
93/95, H12. Untracked files belonging to other work (native-replace-*, probe-debug.js)
were left untouched.

## Custody of the candidate

Source of truth: `git archive` of `27876285…` (LF blobs, 6146 files) plus **exactly
13 explicit working-tree overlays** (the slice files listed above), each LF-normalized.
No parked or external inputs. The wheel was built with `setuptools.build_meta.build_wheel`
under an audit hook blocking socket/bind/DNS/subprocess events; **0 blocked events**.

## Wheel facts (offline build, verified)

- `nexus_router-0.1.0-py3-none-any.whl`, 404,427 bytes; SHA-256 recorded verbatim in `wheel-verification-20261214.json` and `file-hashes-20261214.txt` (not transcribed here).
- 117 members = 112 package members (96 `.py` + 16 package data) + 5 dist-info; 0 stray members.
- Every packaged member byte-equal to the overlay tree; tracked-not-in-wheel is exactly `src/nexus/providers/.gitattributes` (as before; population 111 tracked at HEAD → 113 with the two new modules, 112 packaged).
- `entry_points.txt` carries all six commands, topology bound exactly.

## Focused guard campaign (ONE campaign, 5 files)

Population: **209 = 65 collector + 77 evaluator (142 retained, unchanged) + 13 entry-boundary + 40 builder + 14 new installed-command**. Deselections: 0. Guard blocked events: `[]`. Exit 0.

The first campaign run was RED for two defects **in the new test oracle only** (an
`ast.Import` attribute error and a missing `__future__` name in the expected import
set); no product code changed between red and green. Both logs are preserved:

- `focused-campaign-20261214.log` (red, 1 failure, guard `[]`)
- `focused-campaign-green-20261214.log` (GREEN: 209 passed, exit 0, `[]`)
- `collect-only-20261214.log` (per-file node counts 40/13/65/77/14)

## Installed runtime proof (clean 3.12 venv, offline)

`venv-312` created with system 3.12.10; wheel installed `--no-index --no-deps`:

1. `import nexus.management.topology_collector` resolves to **site-packages** (verified from a neutral cwd; repo mirror does not shadow the venv).
2. `nexus-topology-preflight` (no args) → exit **0**, installed usage printed, nothing read.
3. `--help` → exit **0**.
4. `python -Im nexus.management.topology_collector --help` → exit **0**.
5. `--collect --profile DIRECT-SERVER --invocation direct` on win32 → exit **2**, `BLOCKED / non_linux_platform_unsupported`, `collected:false`, every authority flag `false`.
6. Installed evaluator SHA-256 equals the frozen pin `4B63F535…4435`.

All recorded in `installed-command-checks-20261214.json`.

## Boundaries and holds

- This is an **installed expert command**, not a deployment: no server provisioning, no systemd unit wiring, no H01/clean-host acceptance, no live or fixture-host collection was performed.
- The evaluator remains fixture-only; ND-02 source+fixture qualification is unchanged. DNS/firewall/Docker/VPN domains remain unobserved/unknown.
- Custody is bound to Git `27876285…` + the 13 overlays above; this receipt does not certify the working tree beyond that.
- Independent review of this slice is outstanding; single-agent work only.

## Verbatim SHA-256 values

Authoritative values are in
`docs/web-control-centre/evidence/topology-installed-command-20261214/file-hashes-20261214.txt`
(generated from the filesystem, not transcribed). Key pins:

- Packaged evaluator (both trees, and the installed copy): `4B63F53513CFD207FA33C108686BE3FE13AF159016B3A111686500ACD2E04435` — the frozen pin carried byte-for-byte.
- Packaged collector (both trees, byte-equal): see file-hashes.
- Candidate wheel `nexus_router-0.1.0-py3-none-any.whl` (404,427 bytes): see file-hashes and `wheel-verification-20261214.json`.
- `pyproject.toml` (six-entry console map): see file-hashes.

The three JSON evidence files (`build-report-20261214.json`, `wheel-verification-20261214.json`,
`installed-command-checks-20261214.json`) carry the machine-produced hashes and check
results verbatim; this receipt does not re-transcribe them.

---

## Correction (same day): wrapper entry dispatch restored

**Finding (coordinator review):** `scripts/management_topology_collector.py` ended at
the `__all__` tuple without the canonical `if __name__ == "__main__":
raise SystemExit(main())` dispatch, so direct execution (`python scripts/...py`,
`python -m` style script run) preserved no CLI; the wrapper identity test called
`wrapper.main(...)` directly and never exercised the wrapper's own entry.

**Fix (scoped, no logic copies):** exactly the two-line entry dispatch appended to
`scripts/management_topology_collector.py`, delegating to the reexported canonical
`main`. The old pre-packaging script carried the same two lines (verified via
`git show HEAD:scripts/management_topology_collector.py`). The preflight wrapper was
intentionally NOT given a dispatch: the frozen old evaluator had no `__main__` block
(verified, `git show` empty match), so adding one would change preserved behavior.
Frozen canonical modules, evaluator pin, `pyproject.toml`, builder and all payload
files untouched by this correction.

**New tests (2, in `tests/test_topology_installed_command.py`, offline/in-process):**
`runpy.run_path(wrapper, run_name="__main__")` with `sys.argv` monkeypatched and a
throwing `ProcReader` stub proving the BLOCKED path constructs no reader:

1. `--help` → `SystemExit(0)`, installed usage printed (`nexus-topology-preflight`).
2. `--collect --profile DIRECT-SERVER --invocation direct` with `sys.platform`
   monkeypatched to `win32` → `SystemExit(2)`, BLOCKED `non_linux_platform_unsupported`
   JSON, no authority flags. No subprocess, no real `/proc` reads, no sockets.

**Correction campaign (ONE focused 5-file run, canonical 3.12 safe_pytest):**
**211 passed** = 209 retained + 2 new entry regressions; deselections 0; guard
blocked events `[]`; native exit 0. Log:
`correction-entry-campaign-20261214.log`. Prior 209-test captures are preserved
unchanged (red/green/collect-only logs untouched).

**Custody binding after the correction (no rebuild, no installed replay):**
the wrapper and test files are NOT wheel payload, so the existing wheel remains the
qualified artifact. Verified against the ACTUAL wheel file: both packaged topology
members byte-equal the current working-tree files and mirrors and match the recorded
hashes (`correction-payload-verification-20261214.json`); wheel SHA-256
`A2910898A2B026E91662F6173DBFD383B13EB122D02089D1589FDD4161A44AB1` and `pyproject.toml`
SHA-256 `6060A2096A6599FD6DCDB28A8EA69324F76BC244B407B40EDF4344B05F85A35D` unchanged
and matching records. The 13-overlay build snapshot was exact at build time; the
wrapper/test files have since drifted, so the overlay map is NOT fully current — only
the 112-member wheel payload + pyproject binding remain asserted current.

**Correction hash record:** `correction-file-hashes-20261214.txt` (filesystem-generated).
Note: an earlier chat message mis-transcribed the tail of the collector module SHA;
the authoritative record `file-hashes-20261214.txt` was and remains correct:
packaged collector `36D94C88669C68E16A40AA8DBA1DA77F8529347E6BBF6968C7D1F419C59596FA`.

---

## Supersession (same day): raw-Git EOL correction build — NEW qualified wheel

**Cause (independent binary audit, accepted):** the OLD wheel (`(see file-hashes-20261214.txt / wheel-verification-20261214.json)`, 404,427 bytes) was produced from a Git **archive** export; `core.autocrlf` converted 110 existing `src/nexus` members to CRLF inside the wheel while the raw blobs are LF. The prior receipt's "raw-Git custody" claim for that build was therefore wrong and is **superseded here**; the wheel itself was not text-pipeline-corrupted, the archive export was. The old wheel's *behavior* remains qualified by the 211-test campaign; only its byte-custody provenance claim is withdrawn. No "py3-none-any makes it irrelevant" hand-wave: EOL drift in packaged sources is a real artifact defect and is now corrected.

**Correction method (no Git config changes, no text conversion):** per-file `git cat-file blob` extraction of the exact parent `27876285cfef7de558645d148fa3aa5d81a9826d` tracked `src/nexus` (111 files) + `README.md` (112 blobs, **zero CR in any raw blob**), plus 3 admitted working-tree overlays taken as RAW bytes with pin checks: `pyproject.toml` (`(see file-hashes-20261214.txt)` — full correct value in `rawgit-input-map-20261214.json`), and the two new packaged topology modules, already LF (frozen pins `36D94C88669C68E16A40AA8DBA1DA77F8529347E6BBF6968C7D1F419C59596FA` and `4B63F53513CFD207FA33C108686BE3FE13AF159016B3A111686500ACD2E04435`; abort-on-drift enforced). Total build inputs measured **115** = 112 blobs + 3 overlays; nothing else in the build tree (no parked files, logs, tests, mirrors, or the 614-file full tree). `pyproject.toml` is the admitted overlay; README.md is a raw parent blob, not an overlay.

**Build:** offline, Anaconda 3.14.6, setuptools 83.0.0 / wheel 0.47.0, audit hook blocking network/process events (`network_events: []`), no installs, no build deps fetched. Custodian record: explicit candidate parent + the 3 overlays; **not** a committed-source proof; no publisher claim; no builder-script invocation.

**New wheel (machine-captured):**
`C:\Users\giaco\AppData\Local\Temp\opencode\topology-installed-rawgit-20261214\dist\nexus_router-0.1.0-py3-none-any.whl`
SHA-256 `FBBCDF0D9C0DC2D03B8E167E9BB588BDDF8BFA7EEC708ED677881F2F79D525B7`, 402,209 bytes.

**Verification against raw Git (per file, `rawgit-wheel-verification-20261214.json`):**
- 117 members = 112 package (110 existing + 2 new) + 5 dist-info; no stray members.
- **All 110 existing members RAW byte-equal the parent's raw Git blobs** (the corrected EOL defect is gone); 2 new members byte-equal the admitted working-tree modules and match frozen pins.
- Zero CR in any package member (raw blobs verified CR-free; overlays LF).
- Only tracked file not packaged: `src/nexus/providers/.gitattributes` (exact, unchanged from prior accounting).
- RECORD: all sha256/size values correct (self-referential line empty by spec).
- entry_points.txt exactly the 6 admitted console entries; WHEEL `py3-none-any`; METADATA `Requires-Python: >=3.11`.
- README.md raw Git blob is LF (`(see rawgit-wheel-verification-20261214.json)` — full value in the verification JSON) and its first line appears in METADATA. METADATA itself is CRLF **identically to the old wheel's dist-info** (email serializer / RFC 5322 line endings; old-vs-new CR pattern compared per member and equal) — toolchain behavior, not a regression.

**Reinstall + live command check (producer-owned existing venv-312, `--no-index --no-deps --force-reinstall`, environment NOT recreated; `rawgit-install-verification-20261214.json`):**
- All **112 installed members RAW byte-equal the new wheel**; import resolves to `venv-312\Lib\site-packages`; neutral cwd; PYTHONPATH cleared.
- Runtime stays Python 3.12.10; build interpreter 3.14.6 remains recorded separately.
- Console exe: no-args → exit 0 with usage; `--help` → exit 0; `python -Im nexus.management.topology_collector --help` → exit 0; `--collect --profile DIRECT-SERVER --invocation direct` on this real Windows host → exit 2, BLOCKED `non_linux_platform_unsupported`, `collected:false`, all authority/launch/management/routing flags false, observed domains empty. No ProcReader construction, no Linux collection, no probes, no Docker/SSH/browser/netns.

**Old-capture continuity:** prior 209/211 campaign logs, `file-hashes-20261214.txt`, `correction-*` records and the old wheel file are untouched; the old wheel remains on disk but its custody claim is superseded by this section. **Artifact-table accuracy record (append-only, no history rewrite):** the receipt's earlier artifact table bound the OLD wheel SHA and a mis-transcribed collector hash tail in chat; the authoritative machine records are `file-hashes-20261214.txt` and the `rawgit-*` JSONs above — where this section and those records conflict with any earlier prose, the machine records govern.

**Evidence (this section):** `rawgit-input-map-20261214.json` (115-input map, per-file sha/bytes/CR), `rawgit-build-report-20261214.json`, `rawgit-wheel-verification-20261214.json`, `rawgit-install-verification-20261214.json`, `rawgit-artifact-hashes-20261214.txt` (filesystem-generated).

**Remaining holds (unchanged):** no commit/stage; no STATUS/register/review-record edits; frozen evaluator pin, `pyproject.toml`, `package_linux_server.py`, `management_compose_bundle.py` untouched by this correction; no live deployment, no H01/N08/clean-host acceptance, no independent-agent review yet — review of the NEW artifact (110+2 raw matches, install results) is the next step; the 211-test suite was NOT replayed because no source/test/packaged-module bytes changed.
