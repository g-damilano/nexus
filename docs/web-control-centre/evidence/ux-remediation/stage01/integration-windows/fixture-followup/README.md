# Test-fixture follow-up on the unchanged combined runtime

Runtime artifact source: `5250a5c53fec7f2e333ac658fac0ff61c6a4ef67`.
New test-fixture source: `c74c543ee9200582b2ff2d1b6a5c1245f13f3a55`.
This is a **test-input qualification delta**, not a runtime rebuild, new
convergence round, stage closure or G16/publication.

## Preconditions and reviewed delta

Before execution, all **92** packaged source Git blobs and their **92** root
mirrors at the two commits were proven identical. The reused source/root/
installed files and four canonical assets were then verified byte-for-byte.
No unexpected runtime drift occurred; `package-equality.json` retains identities.

The exact two-test-file diff was read before replay and is retained in
`reviewed-test-diff.patch`:

- `tests/test_history_recovery.py`: the positive interrupted-pending-file fixture
  now uses canonical `private_write` with identical bytes. The added platform
  contract case retains a POSIX 0644 rejection and a Windows canonical
  private-writer/DACL positive branch, while checking original/pending bytes.
- `tests/test_testing_cli.py`: metadata unit tests use an explicit provider
  fixture; expert Docker CLI tests use an explicit developer asset and check
  exact commands/failures. This file is **outside** the historical 38-file
  installed population and was not executed by this follow-up.

Exactly one of the unchanged 38 selected file paths changed:
`tests/test_history_recovery.py`. Its new
`test_pending_history_permissions_follow_platform_contract` case increases
the population from **1193 to 1194**. No old case, assertion, guard, exclusion
or file selection was removed.

## Immutable inputs and reused artifact

New fixture root:
`G:/NexusQualification/ux-runtime/combined-stage01-c74c543e-fixture/source`.
It came from a separate explicit Git archive with both
`core.autocrlf=false` and `core.eol=lf`. The original 5250 archive/evidence remain
untouched.

Reused installed target:
`G:/NexusQualification/ux-runtime/combined-stage01-5250a5c5/installed`.
Reused wheel:
`G:/NexusQualification/ux-runtime/combined-stage01-5250a5c5/artifacts/nexus_router-0.1.0-py3-none-any.whl`,
SHA-256 **5daacf4a22f1862fcd4d71af681fc14738f459756e97240cf934a9810f18d155**.
app.js remains
`699ef646b8ad47be510b8a004a81b26d31b4d94aa5b403365ba72de00df12126`.
No wheel was rebuilt, no dependency was installed, and no browser was rerun.

## Execution

The unchanged installed safe helper and unchanged audit guard were hash-checked.
They import Nexus from the reused installed target and tests from the new fixture.
Collection executed once: **1194 tests collected**, zero guard events;
all collected IDs are retained in `collection.log`.

The full unchanged 38-file replay completed: **1194 passed in 155.49 seconds**,
zero guard events, no failures, skips or deselections. The new Windows
platform-permission case passed within that population. See `results.json`
and `installed-tests.log`; no in-progress or earlier 1193 count is substituted.

Commands use the existing isolated G: Python with `-P`:

```text
<new-source>/scripts/management_ux_installed_tests.py --collect-only --source <new-source> --installed <reused-installed>
<new-source>/scripts/management_ux_installed_tests.py --source <new-source> --installed <reused-installed>
```

Child-only LOCALAPPDATA/TEMP/TMP point beneath the new G: fixture directory;
PYTHONPATH points to the new source and PYTHONDONTWRITEBYTECODE is set.
No source, runtime, register, index, other prior report or Git writes were made.

Windows execution qualifies only the Windows branch of the new permission case;
it makes no POSIX acceptance claim. Previously passing 17/29/3/9 browser cases,
diagnostics/history/archive and 320px checks are reused, not rerun or re-counted.
Coordinator owns Linux/full-source/Docker proof, case closure and publication.
Stages 02-09 remain unauthorized.
