# Local replay/custody entry — no publication or integration acceptance

See [qualification.json](qualification.json),
[custody.json](custody.json), [exact command/environment manifest](replay-manifest.json),
[source populations](source-populations.json), [installed tasks](installed-tasks.json)
and [first failures](first-failures.json). No private logs, keys/identity
fingerprints, profile contents, first-access tokens or private methods exported.
Captures contain synthetic labels in the actual installed app.

## Exact source boundaries

- Parent/NO_CHANGE package: `3915b3f66fd714b344688093386cf8bb2d0864f4`;
  **3354-file whole tracked Git-content archive**, not an installed environment.
- Candidate package/source/tests and initial runner:
  `720b7b887856b7512b58873cf869a460336894c1`;
  **3359-file whole tracked Git-content archive**. Only three package files
  differ from parent: `management/static/{app.js,index.html,style.css}`, mirrored.
- Diagnostic/short-path/fallback driver:
  `0709ddfe180e252f040c078b436c1b0ea10a54da:scripts/management_batch_import_browser.py`.
- Stronger exact-byte/entered-credential proof driver:
  `780bda4e:scripts/management_batch_import_browser.py`; full SHA/blob/SHA256 in
  custody.json. **All93 package files and test definitions remain identical to
  720b7b88**, no second wheel/build or production repair.

This is not the earlier backend's selected192-file materialization. Archive
counts above were verified against every `ls-tree` blob; no extra/raw bytecode
files existed after replay. Driver overlays are explicitly separate from the
retained raw archive and do not mutate it. Later handoff documentation does not
become retrospectively executed source.

## Retained private artifacts and reconstruction

Root `P = G:/NexusQualification/bulk-profile-import-ui-private-v1`.

| Scope | Exact retained paths relative to P |
|---|---|
| Baseline package | `baseline-v2/{source.zip,raw,build,wheels,installed,custody.json,source-manifest.json,install-manifest.json}` |
| Candidate package | `candidate1/{source.zip,raw,build,wheels,installed,custody.json,source-manifest.json,install-manifest.json}` |
| Baseline source | `baseline-{nodes.json,commands.json,source.log}`, `baseline.xml`, `baseline-collection.log`, `guard.log` |
| Candidate source | `candidate1/source-{nodes.json,collection.log,execution.log}`, `candidate1/source.xml` |
| Commands/outcomes | `baseline-commands.json`, `candidate1/run-commands.json`, individual `browser-<case>.log`/`browser-<case>-summary.json` |
| Driver overlays | `baseline-driver.py` from b06c4fb3, `candidate1/driver-0709ddfe.py`, `candidate1/driver-780bda4e.py` |
| Browser state/report | Each actual path in installed-tasks.json: `{task,report}.json`, captures/layout JSON; owned state and private logs alongside |
| First failures | Exact paths and original partial facts in first-failures.json; neither failed layout has a passing final report |

Wheel/install manifests are immutable local custody, not a published release.
All93 package source/root/wheel/target bytes and five installed
`.dist-info/entry_points.txt` registrations were checked again after replay.
Seven served asset responses equal installed bytes pre/post in each completed
task. No F: virtualenv/transitive dependency contents were sealed; versions
and existing offline build backend location are recorded, not invented locks.

**Do not execute against or overwrite these sealed historical roots.**
For separately authorized replay, select a fresh owned G: prefix, then:

1. Recover exact commits through the local owner branch (LOCAL_ONLY; not yet
   remotely published). Use manifest `raw_archive_command` with explicit Git
   autocrlf=false/eol=lf and the chosen full source commit. Capture stdout as
   **bytes**, not PowerShell text redirection. Extract into fresh `raw`.
2. Verify every path/blob against that commit's `git ls-tree -r -z`; compute
   SHA1(`b"blob "+ASCII(length)+b"\0"+bytes`). Compare all93 mirrored pairs.
   Private full source manifests and their SHA256 locators are in custody.json.
3. Copy only README.md, pyproject.toml and src/nexus to fresh build input.
   Use the exact pip wheel/install command vectors and existing offline build
   backend environment from replay-manifest.json, changing only owned root
   prefixes. `--no-index --no-deps --no-build-isolation`; no dependency install
   into F:/global environment. Verify all93 package members and actual five
   installed entries, not just the wheel archive digest. A wheel rebuild may
   differ in ZIP metadata; original wheel hashes are retained as artifact IDs.
4. Reconstruct the required driver with binary `git show <driver-commit>:scripts/management_batch_import_browser.py`
   into a separate fresh file. Verify its exact blob/SHA256. Use the original
   raw snapshot's unchanged `scripts` dependencies and installed package, as the
   literal `-B -c`/runpy command vectors do. Never replace the raw snapshot's
   driver silently. The short-layout flag changes only fresh synthetic state
   directory prefix under G:/NexusQualification, not labels/oracles.
5. Freeze the exact59/70 source populations before any separately authorized
   execution. Existing safe_pytest guard and unchanged
   `scripts.egress_diagnostic_test_cleanup` plugin apply. The latter closes
   only this test child's own Nexus logger sinks at unconfigure. No auth/session
   transition tests or old broad populations are in these selections.
6. Browser case selectors and all launch argv/env/cwd/log destinations are
   literal in replay-manifest.json; replace every old artifact prefix, including
   `cache_dir=`, installed/raw paths, XML/log locations and driver path.
   The unchanged management_diagnostics_browser runner supplies exact guarded
   Chrome launch, real authenticated synthetic listener, CDP request allowlist
   and ordinary shutdown. Do not invent another transport harness.

Explicit env is bytecode-off/own G: TEMP/TMP/LOCALAPPDATA/cache; test imports use
packaged src and browser imports use installed target. Executable is existing
`F:/GitHub/nexus/.venv/Scripts/python.exe`3.12.10. Chrome158.0.8127.89.
Inherited environment is not claimed fully snapshotted. Full commands include
all selectors/options; wrapper script names are not substitutes for those
vectors. Original archive preparation/EOL failure is retained separately.

## Populations and holds

Baseline59 and candidate70 are two actual source executions; candidate70 includes
all prior59 plus11 source/evaluator controls. They are not added to the old131,
backend223 composite or independent37, none of which was repeated.
Installed task selection combines named passes from several immutable driver
versions: **nine task cases /128 assertion facts**, not one128-case execution.
All13 successful executions and two failed layout attempts remain separately
indexed. The final entered-credential/byte-preservation supplemental runs are
not retroactive assertions about old runs.

Native keyboard/focus/44px/names/no-overflow320+1440 and long labels are scoped
actual application checks. File selection is programmatic DataTransfer: native
OS picker NOT_RUN. Controlled loss/malformed response/refresh/afterwrite faults
are synthetic, not real wire loss/cancellation. New baseline viewport captures,
genuine zoom, full assistive/pointer/human UX, ordinary install, whole-product,
native/full-method/live, independent UI review and integration remain unqualified.
Legacy task heading wording and long mobile task length remain review items;
no optimum cognitive-efficiency claim. Parent owns publication/index/integration.

The prewrite cohort deliberately changes the final Base64 field *inside the
synthetic fetch fixture* before sending to the real route, obtaining its actual
400/invalid_base64 empty rejection and no publication. It does not claim the
ordinary UI generated invalid Base64. The fixture then removes that fault for
the explicitly chosen/fixed fresh intent. Other response faults occur only after
the actual handler completed; their underlying canonical ledgers are recorded
when using the additive driver. No mutation of server policy is used.
