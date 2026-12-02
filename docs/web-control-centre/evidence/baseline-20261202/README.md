# Offline environment and regression receipt — 2026-12-02

Scope: delegated environment/baseline qualification only. No runtime or existing test
edits, commits, live VPN, application network traffic, credential changes, or deployment.
Read AGENTS, handoff, v0.2/v0.3 specifications and round 01/02 receipts.
Private methodology custody/native execution remains with the coordinating session;
this receipt claims neither native-method certification nor product acceptance.

## Source and environment

- Feature branch `feature/web-control-centre-v01`; initial clean HEAD
  `9bd23a3b4f4193addc0e338b766bab8eac82d426`, the handoff-only child of
  `82b429cf8e5f6e7122e9309170499543b99c739c`. No intervening implementation
  change existed at initial recovery. Parent-session implementation subsequently
  continued; it was preserved.
- Created local `.venv` with `py -3.12 -m venv .venv`, then
  `.venv\Scripts\python.exe -m pip install -e ".[test]"`: succeeded, no global install.
  Python 3.12.10, Windows 11 AMD64. Exact distributions and baseline test Git blobs:
  [environment.json](environment.json). Main versions: pytest 9.2.0,
  pytest-asyncio 1.5.0, aiohttp 3.14.5, loguru 0.8.0, httptools 0.9.0,
  cryptography 51.0.0.
- Baseline mirror: **55/55 files, identical Git blobs**. Latest working-tree
  readback: **56/56 files, byte-identical**, including concurrent parent work:
  [mirror-readback.json](mirror-readback.json). Mirror retirement not qualified.
- Baseline replay used a `git archive` materialization of the exact initial SHA,
  outside the active checkout, to avoid racing parent source edits. Current replay
  used a separate frozen snapshot of the uncommitted implementation; exact source
  and test SHA-256 values: [current-source-sha256.json](current-source-sha256.json).
  Inventory tests were excluded from that snapshot as requested.

## Safety and reusable launcher

Reviewed every baseline test module and the four new service test modules before
execution. The launcher `scripts/safe_pytest.py` pins absolute `src` before root,
checks every loaded `nexus` module after collection, sets absolute `PYTHONPATH`,
disables plugin autoload (explicit pytest-asyncio only), clears inherited Nexus
configuration variables, uses an empty temporary inventory, and runs in a temporary
working directory. Generated databases/configurations/logs stay outside the checkout.
The existing suite supplies logger stubs; this is not real-logger qualification.

The Python audit guard denies actual application bind/connect/DNS/sendto and process
launch. On Windows it permits only stdlib socketpair calls directly from asyncio's
internal self-pipe constructor, checking code-object identity, socket identity and
exact loopback address locals. It is defensive test tooling, **not an OS sandbox**.
New tests still require inspection.

Explicitly deselected (not passed or silently skipped):

1. `test_observability.py::test_metrics_server_serves_collector_output` — real loopback.
2. `test_runtime.py::test_runtime_proxies_upstream_response` — real loopback.
3. `test_connection_executor.py::test_spawn_openvpn_filters_redirect_gateway_by_default`.
4. `test_connection_executor.py::test_spawn_openvpn_honours_redirect_gateway_flag`.

The latter two mock asynchronous process spawning but leave a synchronous OpenVPN
`--help` capability subprocess unmocked. Discovery attempts were blocked before
network/process execution. All final regression runs recorded **zero blocked events**.

Reproduce from repository root (PowerShell):

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
.\.venv\Scripts\python.exe -P scripts/safe_pytest.py --check-guard
.\.venv\Scripts\python.exe -P scripts/safe_pytest.py tests/test_endpoint_selection.py tests/test_endpoint_selection_registry.py -o addopts= -q -ra --tb=short
.\.venv\Scripts\python.exe -P scripts/safe_pytest.py tests -o addopts= -q -ra --tb=short --ignore tests/test_profile_inventory.py
.\.venv\Scripts\python.exe -P scripts/safe_pytest.py tests -o addopts= --collect-only -q --ignore tests/test_profile_inventory.py
```

For exact baseline, materialize the SHA above with `git archive`, copy only the
current launcher into its `scripts/` directory, and invoke that launcher's absolute
path using the isolated environment's interpreter. Full commands use
`--import-mode=importlib -p pytest_asyncio.plugin -c <snapshot>/pyproject.toml
--rootdir <snapshot> --basetemp <isolated-temp>/pytest` internally.

## Actual results

| Replay | Population/result | Exit | Log |
|---|---|---|---|
| Resolver + registry | 15 passed, 0.77s | 0 | [resolver-registry.log](resolver-registry.log) |
| Exact baseline | 154 collected; 4 deselected; **146 passed, 1 failed, 3 skipped**, 5 warnings, 5.72s | 1 | [baseline-final.log](baseline-final.log), [population](baseline-population.log) |
| Current implementation, inventory excluded | 233 collected; 4 deselected; **225 passed, 1 failed, 3 skipped**, 5 warnings, 6.67s | 1 | [current-safe-regression.log](current-safe-regression.log), [population](current-population.log) |
| Independent review counterexamples | **9 passed**, 4.27s | 0 | [reviewer-cases.log](reviewer-cases.log) |
| Guard self-check | Internal asyncio loop creation succeeds; application bind/connect/DNS/process rejected before execution | 0 | [guard-self-check.log](guard-self-check.log) |

Both final suite failures are the same pre-existing Windows mismatch:
`test_connection_executor.py::test_probe_egress_identity_binds_interface`
expects an interface-bound connector, but Windows lacks `socket.SO_BINDTODEVICE`;
the implementation deliberately declines to construct that connector. Not hidden,
not fixed by changing tests, and not counted as a new service regression.
Three failure-simulation scenarios retain their pre-existing module skip.
Warnings: unset pytest-asyncio fixture loop scope and five aiohttp BasicAuth
deprecations. No Linux or live-path qualification claimed.

Snapshot boundary: the current-regression result above predates the parent's later
runtime-start propagation, empty-draft and explicit CONNECT socket-bypass additions.
It qualifies only the SHA-256 manifest retained here, not subsequent edits.
The parent's pending routing/review/listener background run is separate and was
neither duplicated nor awaited by this environment/baseline task. No result from
that pending run is claimed in this receipt.

## Failed tooling attempts and cleanup

- First resolver attempt passed its 15 tests but launcher cleanup exited 1:
  Windows cannot remove the current working directory. Fixed by restoring cwd before
  temporary cleanup; the successful replay is retained above.
- First broad attempt blocked Windows asyncio's internal socketpair and stalled
  after `FFFFF......F`; its two owned Python processes were terminated.
  [safe-baseline.log](safe-baseline.log) retains the partial output and exit -1;
  it is not a completed baseline.
- After narrowly permitting asyncio socketpair, discovery exposed absolute-node-id
  deselection not matching collection paths and the two synchronous capability
  probes. [guard-discovery-attempt.log](guard-discovery-attempt.log):
  5 failed, 146 passed, 3 skipped; blocked events prevented all attempted operations.
  Fixed deselection by resolved item path/name, without modifying existing tests.
- Only explicitly authorized generated tracked files `nexus_debug.log`,
  `nexus_info.log`, and `src/nexus_router.egg-info/` were restored to the baseline.
  Scoped Git diff is empty for those paths. No real application logs retained here.
  Logs in this directory are synthetic pytest transcripts; repository/user paths
  are replaced with `<repo>`, `<snapshot>`/`<baseline-snapshot>`, and `<user>`.
  Initial PowerShell stderr rendering is preserved, including its
  `System.Management.Automation.RemoteException` formatting line.
- `.venv` remains local and must not be committed. Parent source/test/documentation
  changes were not reverted. No commit made.
