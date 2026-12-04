# Selected-source replay and custody clarification (documentation only)

Candidate source checkpoint:
`a14c621edae943ea5305a385434abf9e2618ccf7`, Git tree
`958bbee38c2180531e5cbbc0d2bff043fc7c0eca`.
No tests, builds, HTTP/browser/native/Docker/live operations were performed for
this clarification. Production and test sources remain unchanged during review.

**192 means a selected file-content materialization, not a whole Git archive,
installed package, wheel, environment snapshot or retained fixture-state image.**
The original qualification's `final_raw_source_files` and manifest digest refer
to the final extra-three snapshot below, not to all three source variants.

## 1. Exact file selection and source variants

[replay-manifest.json](replay-manifest.json) indexes every selected path/Git blob,
the variant additions/overrides, source-identity manifest digests, selectors,
literal original command vectors, working directory, explicit environment and
private artifact locators. It contains public source identities, not private
log contents/output fingerprints. Original qualifications/populations are intact.

The common final selection is:

- All tracked `src/nexus/**` and corresponding `nexus/**` files at the candidate
  checkpoint: **186 files /93 content-equal pairs**, including package data.
- Exactly six additional files: `pyproject.toml`, `scripts/safe_pytest.py`,
  `tests/__init__.py`, `tests/test_management_profile_upload.py`,
  `tests/test_management_profile_batch.py`, and
  `docs/web-control-centre/bulk-profile-import-v1-backend-contract.md`.
- No `.git`, other repository tests/docs, virtualenv, wheel, installed metadata,
  generated state or logs in this selected source count. No tracked or
  materialized `conftest.py`.

| Actual historical run | Raw file count / source variant | Retained artifact root |
|---|---|---|
| First218:217 pass/1 failure |**195**. Common selection plus `test_profile_library.py`, `test_management_credential_onboarding_http.py`, `test_bulk_profile_import_baseline.py`; server/root mirror and batch-test file are the first-run variants. |`G:\NexusQualification\bulk-profile-import-backend-v1-private`|
| Affected141:141 pass |**192**. Final production bytes, but batch-test file before the extra three encoded-edge cases. |`G:\NexusQualification\bulk-profile-import-backend-v2-private`|
| Extra3:3 pass |**192**. Every selected file matches published candidate `a14c621e`. |`G:\NexusQualification\bulk-profile-import-backend-v3-private`|

For each root `P`, source is **`P\raw`**, not `P` itself; packaged imports are
`P\raw\src\nexus`. Exact original input identities are `P\source-freeze.json`;
pre-execution node IDs are `P\node-freeze.json`. Logs are `P\run-private.log`
and `P\collection-private.log`; host/collection results are
`P\host-result.json`, `P\collection-result.json`. JUnit names respectively are
`result-v1.xml`, `result-v2.xml`, `result-v3.xml`. First-failure record:
first root's `first-failure.json`; repair record: second root's
`repair-custody.json`. These retained records/source files are sealed read-only;
**never execute against or overwrite those roots**.

Original materializations used contract commit
`88fc1de4828b31806daa87cb09cac0d0b6e06cbd` plus five staged overlays
(two mirrored library files, two mirrored server files, batch-test file).
They did not execute a whole archive of `a14c621e`, which was published later.
The manifest ties each actual variant to byte-identical reconstructible inputs.
An empty method list in `selected_functions` means **the entire file at that
variant**. Substituting final batch tests would collect223 instead of first218,
or144 instead of affected141; do not silently substitute those populations.

## 2. Reconstruct bytes without guessing or requiring orphan Git blobs

This is a procedure for a **separately authorized future executor**, not a new
replay authorization. Use a fresh owned G: directory; do not alter this checkout
or the sealed artifacts.

1. Obtain published `a14c621e` and this documentation checkpoint. Choose
   `backend_cases.first218`, `.affected141` or `.extra3` from the manifest.
2. Under fresh `P\raw`, write **only** `common_final_files` plus that case's
   `added_to_common` paths from:
   `git -c core.autocrlf=false -c core.eol=lf show a14c621edae943ea5305a385434abf9e2618ccf7:<relative-path>`.
   Capture stdout as bytes (`Path.write_bytes`, not PowerShell text redirection
   or checkout EOL conversion). Validate each blob as
   SHA1(`b"blob "+ASCII(length)+b"\0"+bytes`) against the common/addition map.
3. For first218, reverse the existing
   [first-run-to-final.diff](first-run-to-final.diff).
   For affected141, reverse
   [affected-to-final.diff](affected-to-final.diff).
   Extra3 requires no patch. Verify the source-patch SHA256 in the manifest
   first. Both patches use **zero context**; from fresh `P\raw`:

   ```powershell
   git -c core.autocrlf=false -c core.eol=lf apply --reverse --unidiff-zero "<absolute path to selected source patch>"
   ```

   These patches alter only the named source files. Do not assume first-run
   staged blob IDs are remotely fetchable: they were not standalone published
   commits. The reverse patches plus published files are the reconstruction.
4. Expected file→blob map is common + additions + `override_common_blobs`.
   Check **all** files against it. Recompute each file's SHA256; construct
   `{relative_path: {"blob": blob, "sha256": sha256}}` and hash UTF-8
   `json.dumps(map,sort_keys=True,separators=(",",":"))`. Require the chosen
   case's `expected_source_identity_manifest_sha256`.
   The final extra3 digest equals the original qualification's
   `c7de1f7e2da8c8e0eaf334594164f966a887393896675d4a58826eb10b7b7476`.
5. Preserve93 pair equality and the original node population before any
   separately authorized execution. Source custody here covers file contents,
   not Git modes/timestamps or a whole-repository archive.

## 3. Complete commands and environment

Literal original vectors are each case's `actual_collection_argv` and
`actual_execution_argv`; these include the executable, every absolute function
selector, option, XML path and source path. `stdout_stderr_redirection` gives
the original PowerShell `*>` destinations (combined stdout/stderr).
`actual_outer_working_directory` is
`G:\NexusQualification\bulk-profile-import-v1`. The source launcher itself
derives its root from its absolute script path.

Original explicit environment, for the case's artifact root `P`:

```powershell
$env:LOCALAPPDATA = "$P\local"
$env:TEMP = "$P\temp"
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
```

Executable: **`F:/GitHub/nexus/.venv/Scripts/python.exe`**, recorded Python
**3.12.10**. No pip/global dependency changes, wheel build or install occurred.
Third-party distribution versions and the complete inherited environment were
**not** snapshotted; do not claim an immutable Python/dependency environment.

For each original phase, the exact vector has this shape, with the full selector
expansion supplied in the manifest, not guessed from test-file names:

```text
F:/GitHub/nexus/.venv/Scripts/python.exe -P P\raw\scripts\safe_pytest.py
  <case's exact absolute selectors>
  --collect-only -q -o addopts= -o cache_dir=P\cache

F:/GitHub/nexus/.venv/Scripts/python.exe -P P\raw\scripts\safe_pytest.py
  <same exact selectors>
  -v -ra --tb=short -o addopts= -o cache_dir=P\cache
  --junitxml P\<result-v1.xml | result-v2.xml | result-v3.xml>
```

Collection/guard command shell bounds were120000ms. Execution shell bounds:
first218/affected141=300000ms; extra3=120000ms. The first root alone has the
recorded guard self-check vector/log/result; later phases reused its unchanged
guard source, not another recorded self-check.

For future execution, substitute a **fresh** artifact-root prefix in argv,
environment, cache/XML/redirection paths (including `cache_dir=...`); preserve
all function names, parameter identities and options. Never invoke the literal
historical vectors against the sealed paths. Freeze the new collection against
the linked exact public populations before execution.

The existing `safe_pytest.py` then adds packaged `src` first, disables plugin
autoload, clears ambient `NEXUS_*`/`VPN_LIBRARY_PATH`, sets own empty regions/DNS
state, and uses a generated isolated directory under
`P\local\Temp\opencode\nexus-offline-*`. It appends `--import-mode=importlib`,
`-p pytest_asyncio.plugin`, explicit `-c P\raw\pyproject.toml`,
`--rootdir P\raw`, and generated `--basetemp <isolated>\pytest`.
Those random temporary fixture directories are cleaned, not retained snapshots.
Pytest built-in `tmp_path`/`monkeypatch`, the explicit asyncio plugin, and
`tests.test_management_profile_upload`'s `Requests`/`PROFILE`/upload helpers
provide the fixtures. No conftest or new test framework is required.
The guard's Windows stdlib asyncio self-wakeup exception is not an HTTP listener.

## 4. Actual five-entry declaration proof, not installed registrations

`pyproject.toml` input blob
`14c4a8fa7e41127987fccd59d0a3f1c5b593173e`, SHA256
`803807f79dc32a1f5ac8e359620511cce977daff51c74f0025d124a2edac31ec`,
and all target module bytes were identical in the three raw snapshots and
published candidate. Exact module blob/SHA256 values are in the manifest.

| Declared console entry | Actual source target |
|---|---|
|`nexus-runtime`|`nexus.runtime_service:main`|
|`nexus-config`|`nexus.utilities.config_tools:main`|
|`nexus-secrets`|`nexus.utilities.secret_tools:main`|
|`nexus-diagnostics`|`nexus.testing_cli:main`|
|`nexus-management`|`nexus.management.bootstrap:main`|

This is **declaration and selected-source byte parity**, not invocation,
generated installed console scripts or `.dist-info/entry_points.txt` proof.
**No wheel/install artifacts exist for this backend candidate.**

## 5. Baseline131 and composite223 remain separate

The original NO_CHANGE131 baseline is
[`6ff40629`'s baseline record](../bulk-profile-import-v1/baseline.json).
Its retained root is
`G:\NexusQualification\bulk-profile-import-v1-private`; the manifest names
`baseline-source-freeze.json`, `baseline-node-freeze.json`,
`baseline-v1.xml`, `baseline-private.log` and other exact records/commands.
At execution, source was the owner worktree at requirements commit
`6bca0804` plus the staged baseline test (published byte identities at
`6ff406294df50ab6fcce7d68545dbddbe4223bf2`).

**No immutable raw baseline source tree was retained.** That worktree later
changed; do not run its old argv against today's checkout. Only the15 recorded
input files have explicit working-byte/EOL hashes. A fresh6ff40629 checkout can
reconstruct those records (recorded EOL-only differences are LF→CRLF), but this
is not a claim of whole original worktree/venv custody. Baseline commands used
relative `scripts/safe_pytest.py` from that worktree, not a backend `P\raw`.
The manifest preserves their complete original argument/env expansion separately.

Backend223 is the **composite named union** of first218, affected141 and extra3,
with79 unaffected first-run passes retained. There was **no223-case run**;
the131 baseline is not added to or substituted for that union. Original NaN
failure, all actual populations, socket-free scope and private coverage remain
unchanged. L03/UI/independent-review/native/human/product holds remain.
