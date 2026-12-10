# Server-install contract check receipt — S3 (2026-12-10)

Lane: BUILD lane L33. Not the committer; orchestrator is sole committer.
All deliverables below are untracked in the working tree; nothing was
staged, committed, pushed, stashed or checked out by this lane.

## Scope

Slice S3 "server-install contract check": a pure static checker that
cross-checks the `scripts/server-install-v1/` maintainer scripts against
`src/nexus/management/service_assets/service-contract.json` and the
packaging layout in `scripts/package_linux_server.py`. Static/text
analysis only. No live host, Docker engine, VPN, deployment, bash
execution of installer scripts, or network operations. No credentials,
keys or secrets reproduced anywhere in this lane's files.

## HEAD

- At dispatch start: `a494b45a095311da43a0ceb10cfe382619660db2`
- Current HEAD (moved twice by orchestrator during the lane; no conflicts
  with this lane's untracked files): `aa88638a65f88c79385805b81e95ee7a7b7986fa`

## Deliverables and `git hash-object` values

| File | Git blob hash |
|---|---|
| `scripts/management_server_install_contract_check.py` | `1eded156519008a59104cccbccd0611698e6704d` |
| `tests/test_management_server_install_contract_check.py` | `ac8198a6576ddc787c02f73049a6755eae443ef5` |
| `docs/web-control-centre/evidence/server-install-contract-20261210/red-module-missing.txt` | `74091c7b0da87c00d5de0f43014a2db7975a03ef` |
| `docs/web-control-centre/evidence/server-install-contract-20261210/green-oracle.txt` | `ecb4ba4701c7d6bc524fe851127b761eab515386` |
| `docs/web-control-centre/evidence/server-install-contract-20261210/green-siblings.txt` | `6f0ac6636ecf40a9423745c352a1924a1ab54677` |
| `docs/web-control-centre/evidence/server-install-contract-20261210/findings.json` | `c24e9379a76871af849137bf410f2d07e2281d61` |
| `docs/web-control-centre/server-install-contract-receipt-20261210.md` | (this file; hash computable after write) |

## Oracle discipline

- Frozen oracle written first; honest RED captured with the checker module
  absent (`ModuleNotFoundError`, exit code 2, guard line present):
  `docs/web-control-centre/evidence/server-install-contract-20261210/red-module-missing.txt`.
  RED was reproduced by temporarily moving the untracked checker aside and
  restoring it byte-identical afterwards (verified: no backup residue, file
  intact at 31516 bytes pre-capture, hash above post-capture).
- Implemented to GREEN; oracle never weakened afterwards.
- First post-implementation run (pre-fix) was honestly RED: 2 failed,
  6 passed, exit 1 — two checker bugs (full-path vs bare unit name in
  `helper-default-off`; leading-slash mismatch between builder dict keys
  and packaging-layout needles). Both fixed in the checker only; the oracle
  was untouched.

## Replay commands and results

Template (exact; no bare pytest at repo root):

```
$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <ABSOLUTE path>
```

| Command target | Result | Exit |
|---|---|---|
| `tests/test_management_server_install_contract_check.py` (frozen oracle) | 8 passed in 0.07s | 0 |
| `tests/test_linux_server_package.py` | 28 passed | 0 |
| `tests/test_management_packaging.py` | 3 passed | 0 |
| `tests/test_service_packaging_review.py` | 7 passed | 0 |
| `tests/test_service_packaging.py` | 30 passed | 0 |

Total sibling population: 68 tests, all pass, all exit 0.

Guard line confirmed present in every run:
`Packaged imports: <repo>/src/nexus; offline guard active`
(`Offline guard blocked events: []` in each).

Direct checker run against the repository
(`check_repo('.')`, static only): exit 0; all 11 named checks **satisfied**;
findings dumped to `findings.json` with cited evidence needles per check.

## Findings summary

Empty violation set is a valid landed S3 result, and this is that result:
0 violations, 0 unknowns, 11 satisfied. No genuine install-script gaps were
found in `scripts/server-install-v1/` against the contract and packaging
layout. Two checker-side spelling bugs found and fixed during the lane are
recorded above; they were not install-script gaps.

Checker determinism: imports limited to `json`, `re`, `pathlib.Path`;
banned-substring grep (`subprocess|os.system|os.posix_spawn|socket|requests|urllib`,
case-sensitive lowercase) returns zero matches in the checker.

## Gates and limits

- ND-06 live gate stays HOLD. Fixture evidence in this lane is NOT equivalent
  to any HOLD gate and is not offered as substitute evidence.
- `tests/linux_server_package_replay.py` was NOT run: it is a
  `__main__`-guarded container proof script (subprocess/http.client,
  requires externally enforced network=none container), outside this static
  lane's no-Docker/no-network constraint. Recorded here as not-run with
  reason, not as a pass.
- Mirror equality re-verified during the lane: 6/6 service assets
  byte-identical between `src/nexus/management/service_assets/` and
  `nexus/management/service_assets/`.

## Deviations

1. RED capture performed via temporary move-aside of the untracked checker
   (restored byte-identical) because the module had never been committed;
   this is the honest way to replay ModuleNotFoundError for an untracked file.
2. First RED-capture attempt failed under PowerShell `$ErrorActionPreference=
   'Stop'` (native stderr treated as terminating error); checker verified
   intact, capture re-run under `Continue`. No artifact damage.
3. `linux_server_package_replay.py` excluded from replay (see gates).
4. HEAD moved twice by the orchestrator mid-lane (`d354dfe7...` →
   `aa88638a...`); lane files unaffected, hashes above are at final state.

## Boundary confirmation

Write boundary respected: only `scripts/management_server_install_contract_check.py`,
`tests/test_management_server_install_contract_check.py`,
`docs/web-control-centre/evidence/server-install-contract-20261210/` and
this receipt were created. Other-lane untracked state untouched.
No commit/push performed.