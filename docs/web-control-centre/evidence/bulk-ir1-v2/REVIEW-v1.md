# Independent bulk-import backend review v1

**Disposition: HOLD — tooling blocked; no application acceptance.** Date2026-12-04.
Owner checkpoint: `g-damilano/nexus@a14c621edae943ea5305a385434abf9e2618ccf7`.
Original requirements parent: `db33fc4a7ee9cde7c9d01593481124f323d6471f`.

## Independence, freezes and custody

Requirements were frozen before bulk implementation/rationale/results inspection:
- FREEZE-v1.md SHA256 `87f5df9c05c52235deaf1c9e666b1f7db8f5478e8fee11d0c01a467eec989f66` (reverified unchanged).
- ADAPTER-FREEZE-v1.md SHA256 `deb4d0508f613566d572dd73dd7a8b1d559db0be3231b9975d26596a89f19aea`, before application execution/collection.
- evaluator.py SHA256 `8c15b0dbde0908f8b426da64ed7ad71fde6de73160169bce4e95e48859853be9`.
- test_independent_contract.py SHA256 `42abfa3a59be1e90a1e0f8b0ee8d45b60220003db4afae1d324520715a76fe95`.

Raw-Git complete3227-file archive, not producer selected192 materialization. Every extracted file's raw Git blob matched exact checkpoint ls-tree; no omitted files. All93 src/root mirrors matched. Source-manifest.json SHA256 `5033d219423d2390deee75cdf46a6aae86999fb2ecf11a413242271c9985e536`; archive SHA256 `05c6d26bff1293e252539b4b6347356837599b13c268200aa421aa3b0636a365`. Post-collection recheck:3227 unchanged files,0 extra files,0 pyc. No archive/test/source modification.

Public key source locators:
- https://github.com/g-damilano/nexus/blob/a14c621edae943ea5305a385434abf9e2618ccf7/src/nexus/management/profile_library.py — blob41871dccde313523f492e65dd1c64aa2dbf0cc9b; SHA256265e5ad9c35beb22eb463d68bda50c96a5895d3c84c9857bb6a6d2f6dcfcebf2.
- https://github.com/g-damilano/nexus/blob/a14c621edae943ea5305a385434abf9e2618ccf7/src/nexus/management/server.py — blob63a2ff3224ea52d985bc14442996c9e53a7684c5; SHA256ffaa509750be3fc417d55f6d53442072b264a7566b400d494c6eb40643585016.

Locators resolved from local Git objects; fresh independent remote readback NOT_RUN. Producer's217/1 then141 and3 results were inspected as historical claims only, not adopted as this review's results.

## Actual result population

| Scope | Actual outcome |
| --- | --- |
| Pure independent evaluator positive | PASS, no application import |
| Negative controls C01–C09 |9/9 contradictory observations rejected; evaluator capacity only |
| Existing offline launcher self-check | PASS; prohibited application bind/connect/DNS/process calls blocked before operation; stdlib asyncio self-pipe allowed |
| Independent contract collection |37 cases collected in4.61s,0 guard events; launcher final exit1 |
| Application semantic replay |0 cases executed; all37 NOT_RUN |

Collection reached the expected37-node population, then existing launcher TemporaryDirectory cleanup raised Windows `PermissionError: [WinError32]` for its own `nexus_debug.log`, described by Windows as being used by another process. This is an observed launcher cleanup failure, not a demonstrated batch-import defect. Actual lock holder/lifetime not investigated; no inference that another application owns it. No candidate request/import/state-fixture body ran. No retry, cleanup suppression, logging patch, guard bypass, permission change or alternative launcher was attempted.

Stopped in accordance with the task's tooling stop rule. There is no JUnit application-run result because execution never began. The exact collected node list is in `results/post-custody-and-population.json`; private raw command records remain `results/evaluator.log`, `results/guard.log`, `results/collection.log`. Do not publish raw machine traceback/debug logs; this report and the sanitized population/custody metadata are the permitted summary.

One subsequent metadata-only report-generation command initially decoded PowerShell UTF16 output as UTF8 and failed. It was corrected to read UTF16; this did not rerun collection or touch the candidate/launcher. Post-custody verification succeeded.

## Inspection, not execution evidence

Read-only inspection of importer adapter lines304–405 and server lines399–419/663–683 finds full bounded preparation before canonical sequential create-only calls, fixed safe row projection, uncertainty fencing with retained prefix, and new-route-only strict JSON/cap. Existing canonical writer stages and publishes through the original importer; failure can occur after publication, which explains why write failure must be unconfirmed. Candidate documentation explicitly disclaims retry/reconciliation/rollback/whole-batch atomicity/exactly-once/interprocess and network-cancellation-stop guarantees.

These are scoped source observations, NOT executed B01–B09 proof. In particular, normal/mixed/duplicate imports, preflight budgets, canonical parser parity, actual safe projections, retained-success/uncertain suffix, unrelated state preservation and single-file compatibility remain NOT_RUN in this independent replay. No critical application counterexample was observed, but none of those obligations can pass from source inspection or producer evidence alone.

## Replay command custody

All operations owned under `G:/NexusQualification/bulk-import-independent-v1`; no writes in producer workspace.

Materialization used:
```powershell
git -c safe.directory=G:/NexusQualification/bulk-profile-import-v1 -c core.autocrlf=false -c core.eol=lf archive --format=tar --output=G:/NexusQualification/bulk-import-independent-v1/candidate-a14.tar a14c621edae943ea5305a385434abf9e2618ccf7
```
Python metadata-only extraction rejected nonregular/nondirectory/traversing members and verified raw blobs against exact `git ls-tree -rz --full-tree` before any application imports. Git printed an existing commit-graph warning; command succeeded and exact object verification passed. No Git config/write operation.

Process-local environment for guarded commands:
```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:LOCALAPPDATA='G:/NexusQualification/bulk-import-independent-v1/appdata'
$env:TEMP='G:/NexusQualification/bulk-import-independent-v1/temp'
$env:TMP=$env:TEMP
```
Existing interpreter `F:/GitHub/nexus/.venv/Scripts/python.exe`; no dependency installation/global environment change.

Actual invocation sequence (each redirected separately to its named private log):
```powershell
& 'F:/GitHub/nexus/.venv/Scripts/python.exe' -B 'G:/NexusQualification/bulk-import-independent-v1/evaluator.py'
& 'F:/GitHub/nexus/.venv/Scripts/python.exe' -B 'G:/NexusQualification/bulk-import-independent-v1/source-a14/scripts/safe_pytest.py' --check-guard
& 'F:/GitHub/nexus/.venv/Scripts/python.exe' -B 'G:/NexusQualification/bulk-import-independent-v1/source-a14/scripts/safe_pytest.py' 'G:/NexusQualification/bulk-import-independent-v1/test_independent_contract.py' --collect-only -q -o addopts= -o cache_dir=G:/NexusQualification/bulk-import-independent-v1/cache
```

Collection printed the existing unset asyncio_default_fixture_loop_scope deprecation warning. No warning suppression or oracle weakening. It confirmed src/nexus packaged imports and empty audit-event list. Launcher creates state/temp outside immutable archive and blocks application network/process operations; it is not an OS sandbox.

## Handoff and holds

Parent must resolve the collection-cleanup tooling blocker separately, with explicit authority, before this reviewer can resume using any proposed adapter change. Preserve this failure and frozen files. Do not quietly retry or present37 collected cases as passed. No request to expand into listener/browser/auth/security tasks.

Viewer/session HOLD unchanged; no viewer or session-transition/auth probes ran. No login fixture body executed. No real profile, credential or raw private state inspection/export, exploit tool, external endpoint, permission repair, Docker/native desktop/VPN/live/release/clipboard operation. No production/source edits, Git write/push, main/index/feature/UI mutation.

L03 backend independent execution remains HOLD; UI, installed transport, clean-host installation, refresh/expiry/draft flows, actual network cancellation/delivery, accessibility, native methods, human/full-product/live and integrated regression remain separate holds. Nine evaluator controls do not close any product gate. This report is bounded independent source/contract review plus evaluator/guard qualification, not native-method certification, human acceptance or whole-product approval.
