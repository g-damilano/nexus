# Additive command adapter v2 — frozen before replay

2026-12-04. Explicit parent authority: reuse only existing `-p scripts.egress_diagnostic_test_cleanup` in collection/execution. No test predicate, evaluator, candidate artifact, launcher guard or fixture changes. Original FREEZE-v1, ADAPTER-FREEZE-v1 and REVIEW-v1 remain byte-exact. Original37-case collection exit1/WinError32 and all37 NOT_RUN remain historical evidence.

## Source gate passed read-only

Candidate remains `a14c621edae943ea5305a385434abf9e2618ccf7`. Original3227 raw files unchanged;93 mirrors equal; five pyproject entrypoint declarations verified. `results/adapter-v2-pre.json` pins the exact checks.

Compared raw candidate files to `docs/web-control-centre/evidence/ec-ir2-v1/frozen/` and checked against that cohort's `followup-source-freeze.json` hashes:
- scripts/egress_diagnostic_test_cleanup.py: SHA2562f55b112eeb69cedec781302eae2f9302f7448d8ac421c36aa045be5055db3b1, exact match.
- src/nexus/utilities/logger.py: SHA2568a3af066633f5dc94b8fdcd2f48376a2e86884ad7bb7ef9ae528c7b6f974e623, exact match.
- src/nexus/logger.py: SHA256f136d24f9eb93ed19aa77fd3ebae574f29d948da394ca35bcca3b5db255b4c46, exact match.

Read the13-line helper: on pytest_unconfigure it looks up this child process's already-imported Nexus logger, optionally completes pending own logging, removes its sinks, then calls logging.shutdown. No other-process handle access, privilege change, guard relaxation, logger source patch, manual deletion or exception suppression.

Existing `events-core-composite-review-20261204.md` and ec-ir2-v1/probe-qualification.json report two fresh own default Loguru sink locks released by that unchanged hook with normal temporary cleanup. Reused as qualified capacity, not rerun here; no historical lock holder identified. No event/session replacement tasks or probes are authorized or selected.

## Frozen commands and stop rules

Same existing F: interpreter, owned G: environment, external cache/temp/results, bytecode off as original adapter. Original pure evaluator positive+9 controls and guard self-check stay qualified; no rerun. Existing guard SHA2567ae07b2f53bb6a2e5c73723cc38ae8eb75a1afca2ca5e1c1c99c0c625caadae0 unchanged.

Process-local environment:
```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:LOCALAPPDATA='G:/NexusQualification/bulk-import-independent-v1/appdata'
$env:TEMP='G:/NexusQualification/bulk-import-independent-v1/temp'
$env:TMP=$env:TEMP
```

Collection ONCE:
```powershell
& 'F:/GitHub/nexus/.venv/Scripts/python.exe' -B 'G:/NexusQualification/bulk-import-independent-v1/source-a14/scripts/safe_pytest.py' 'G:/NexusQualification/bulk-import-independent-v1/test_independent_contract.py' --collect-only -q -o addopts= -o cache_dir=G:/NexusQualification/bulk-import-independent-v1/cache -p scripts.egress_diagnostic_test_cleanup
```

Gate requires exit0, original exact ordered37-node population, empty unexpected guard events and normal launcher temporary cleanup. Save results/collection-v2.log separately. Only after that gate passes, execute original37 ONCE:
```powershell
& 'F:/GitHub/nexus/.venv/Scripts/python.exe' -B 'G:/NexusQualification/bulk-import-independent-v1/source-a14/scripts/safe_pytest.py' 'G:/NexusQualification/bulk-import-independent-v1/test_independent_contract.py' -x -q -o addopts= -o cache_dir=G:/NexusQualification/bulk-import-independent-v1/cache -p scripts.egress_diagnostic_test_cleanup --junitxml=G:/NexusQualification/bulk-import-independent-v1/results/replay-v2.xml
```

Save results/replay-v2.log separately; preserve first failure and unexecuted NOT_RUN suffix. Any new cleanup/guard/tooling failure: STOP, no retry. No source/test/evaluator change or predicate weakening, logger patch, new probe/framework/dependency, auth/session/viewer work, listener/browser, wheel/installed, Docker/native/VPN/live/clipboard, Git write/push/index/main/UI. No forced unlock/manual deletion/permission repair/unsupported alternative launcher. Recheck3227 raw files,93 mirror pairs, five declarations, frozen original files and extra/bytecode files afterward. Only sanitized public packet; no raw debug/private state/host paths or state fingerprints. Backend independent scope only; L03 UI/installed/human/full-product/native/viewer holds separate.
