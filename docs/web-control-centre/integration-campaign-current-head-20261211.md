# Current-head integration validation — 2026-12-11

Dispatch: `23c6a619515e21b0a4b6d84ef89ea1d08899b41d`, clean at recovery.
Comparator: L99 `d27acafb0140dbdea6d2d90715acbe872ec34c70`.

## Frozen execution boundary

One coherent canonical offline integration replay is justified now by accumulated
account, advanced-settings, durable-completion, inactive-acquisition and public
observation changes, for Q01/G17 evidence. Alternative: carry scoped passes only;
rejected here because that leaves cross-family full integration unobserved.
No production/test/register/status edits, installs, worktrees, commit or push.
Only this new receipt and its evidence directory may be written in the repository.
Raw captures stay private in the approved temporary directory; only scanned safe
summaries, identities and node names are published. No live/network/operator
state/real credentials/UI/Docker/worker/occupancy operation is authorized.

Read AGENTS, current goal/units, handoff, approach-validation instructions,
canonical harness, L99 receipt/plugin custody/provisioner and changed tests before
execution. Same agent in delegated validation role after prior reviewer work;
not model diversity or new independent-agent review. Native-method/G00 authority
recovery is not newly certified; this independent safely scoped replay cannot
close native, installed, human, live or terminal gates.

Prerequisites: exact L99 real-loguru plugin hash and placement resolved read-only;
supported interpreter/dependencies, synthetic added tests, canonical collection,
source/mirror/hash custody, one guard preflight. Stop on a missing prerequisite;
do not replace the plugin, relax tests or choose an alternate harness.
L99's seven failures are only a comparator, not an assumed current result.

## Outcome: RED — existing seven-node H12 set retained

Fresh result: **7 failed / 4281 passed / 8 skipped / 4 deselected**,
7 warnings, pytest102.02s; native exit **1**, wrapper wall106.6557291s.
**Not PASS. Q01/G17 full-green acceptance remains HOLD.**
Failed-node set, after exact checkout-prefix/slash normalization, is identical
to L99. New failed nodes0; disappeared failed nodes0. This carries the existing
**AMBIGUOUS7/H12**, not a new acceptance or re-freeze of their oracles.

### Exact execution and preflight

Read-only original plugin:
`H:\nexus-fullsuite-wt\zt_real_loguru.py`, observed SHA256
`c56915f7e8765fe99f28c3dafcc5607464f39e7070696e6806aed7c45a279934`.
No copy/replacement or alternate harness. Its seven reviewed lines preload real
loguru before the test package's dummy fallback. Owner resolution under the
recorded environment confirms this exact file.

Environment: Python3.12.10; pytest9.2.0; pytest-asyncio1.5.0;
loguru0.8.0; aiohttp3.14.5; cryptography51.0.0.
`PYTHONIOENCODING=utf-8`; PYTHONPATH prepends the original plugin directory,
then the repository for provisioning imports. TEMP/TMP use the approved
OpenCode temp directory. Fresh LOGR_FACTS provisioned by canonical
`scripts.management_replay_preformat_provision.py::provision_logr_facts()`.
The harness itself inserts packaged source ahead of the repository and isolates
working directory, profiles, DNS state and test temporary data.

Executed exactly one guard preflight:

```text
J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py --check-guard
```

Native exit0: stdlib asyncio socketpair allowed; application bind/connect/DNS/
process attempts rejected before execution. This deliberate guard self-test
is distinct from a permitted application network/process action.

Then canonical collection only, same command as below plus `--collect-only`,
explicit `tests` boundary. Native exit0,4296/4300 collected with4 deselected
in4.42s; guard events `[]`. Evidence-local reviewer scripts are not added to the
canonical full-suite population. Reviewed added tests use generated state/keys,
mocked in-process requests and synthetic transports/verifiers only. No new live
test was enabled. Harness NETWORK_TESTS exclusions remain exactly the same four
node IDs as L99; test configuration/harness/test-package initialization unchanged.

Executed exactly one full replay from `H:\nexus-wcc-v01`:

```text
J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin -p zt_real_loguru tests
```

Actual import/guard lines:

```text
Packaged imports: <repo>/src/nexus; offline guard active
Offline guard blocked events: []
```

Packaged owner separately resolved to `H:\nexus-wcc-v01\src\nexus\__init__.py`.
Harness checks every imported Nexus module at collection against packaged src.
This is an audit guard, not an OS sandbox or proof of every possible side effect.
Best-effort isolated-temp cleanup reported PermissionError, as in L99; the native
exit remains the actual pytest failure signal. No retry or test correction.
Raw merged PowerShell captures are UTF-16LE in approved private temp storage;
only safe structured summaries/hashes/node identities are published here.
No raw logs, generated keys, credential state or LOGR_FACTS contents are copied.

### Population reconciliation from immutable L99 pin

| Metric | L99 d27acafb | Current dispatch | Delta |
| --- | ---: | ---: | ---: |
| Collected before exclusions | 4028 | 4300 | +272 |
| Selected | 4024 | 4296 | +272 |
| Passed | 4009 | 4281 | +272 |
| Failed | 7 | 7 | 0 |
| Skipped | 8 | 8 | 0 |
| Deselected | 4 | 4 | 0 |

The L99 population is derived from its immutable recorded outcomes, not a fresh
baseline execution. Current population is freshly collected and replayed.
Counts alone do not prove equality of skipped-node sets; this invocation does
not publish individually named skipped outcomes.

Only six test files changed since L99: existing accounts gains27 nodes;
new advanced-pool-settings43, durable-completion44, inactive-acquisition78,
public-observation80; existing literal status-route delta adds0.
Total27+43+44+78+80=272; residual0. Accounts current file population97; baseline
functions were recovered by AST from d27acafb and current nodes attributed only
to added function names. New-file populations come from actual collection,
not estimated parameter expansion. Other source/test/config deltas are listed
by path, mode and immutable before/after blob in `preflight-custody.json`.
No current failure belongs to these added populations; their synthetic tests
contain no skip/xfail waiver. No account/acquisition cases were run separately.

### Exact failures and earliest observed layer

All node names below are relative to the checkout and reproduced in
`failed-nodeids.txt`/`safe-result.json`:

1. `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]`
2. `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]`
3. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]`
4. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]`
5. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]`
6. `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]`
7. `tests/test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`

Fresh failure frames: A02 line58×2; batch line45×4; batch line117×1.
Earliest observations respectively: current workspace does not satisfy original
projection spans/hash; merged bytes fail frozen expected hash before inverse;
actual inventory differs from frozen94-member inventory. Current tracked package
population is107, not94. No new product/runtime exception was observed in the
failed set. **Classification remains existing testpin/intent ambiguity H12**;
set equality is not authority to deem current bytes intended, repair sealed
proofs, weaken an oracle or label failures harmless.

### Custody, assets and concurrent documentation

At dispatch HEAD was exact23c6a619 and clean. Snapshot covers **5525 tracked
files plus the external plugin**, each with SHA256; tracked entries retain Git
mode/blob identity. First postrun comparison:5526 unchanged. A subsequent
orchestrator commit advanced HEAD to
`06821d9f6b6eab3e9827f94b56db147562938072`, changing only CURRENT-STATUS.md
and adding `evidence/terminal-reconciliation-20261211/post-feature-frontier.md`.
No source/test/harness/plugin change; replay remains bound to exact dispatch
source. Final closure comparison records only that externally committed status
document changed among dispatch-tracked hashes. This validator did not edit it.

**All107 tracked root `nexus/` entries have matching packaged `src/nexus/`
relative path/mode/blob entries, and vice versa; zero missing/extra/mismatched
entries.** New acquisition/public-data modules are included, not omitted by an
old inventory list. All107 workspace mirror pairs also match raw bytes.
Projection packaged/root/script copies share raw SHA256
`5655e53600a1ca537de66927b32641f9910649129775765e2a5ed02247480f38`.
Canonical static assets have no delta since L99 and remain covered by full
tracked mirror comparison. Changed curator script uses canonical public-data
validation; its synthetic acquisition tests check that imported function
identity. No alternate production module or new control plane was introduced
by validation.

### Observation stops, privacy and residuals

- Private method recovery attempt at `H:\kairos-recovery` exited128: directory
  is not a Git repository. No new private-method recovery/certification claim;
  independent safe replay continued under explicit dispatch.
- Initial failure-set extraction retained absolute checkout prefixes, producing
  an apparent7-added/7-removed observer mismatch. Corrected only exact prefix/
  slash normalization, verified node names, and retained the diagnosis in
  `safe-result.json`. No test rerun or changed oracle.
- A separate postrun import-owner metadata probe initially omitted PYTHONPATH
  in its fresh shell and found no plugin spec (exit1). Replay had explicitly
  set canonical PYTHONPATH and successfully loaded the plugin. Corrected this
  metadata probe's environment only; no application rerun/framework change.
- Raw collection node IDs were temporarily summarized in the new evidence
  boundary, then removed before publication to avoid publishing parameter
  literals. Private capture/hash and public per-file counts retain population
  custody without a raw parameter dump.

Credential-assignment/PEM/key-pattern scan results are recorded separately.
Raw private captures are retained, not claimed credential-free; publication
contains only scanned summaries and identity metadata.

**No gate closes by aggregate passing count.** Q01 integration result is now
freshly observed RED; G17 full-green, H12, native methods, installed application,
human/accessibility/security and live/deployment acceptance remain separate HOLD
or unexecuted obligations. No terminal-condition, release or current public
health acceptance. No commits/push/remote readback performed by this role.

Useful next frontier: owner-authorized H12 intent/source-custody disposition
against exact current artifacts and original A02/UI-I contract, preserving all
seven failures and original proof records. Do not repeat this unchanged full
suite merely to recount the seven; a later changed candidate or qualified H12
disposition defines the smallest necessary revalidation scope.

Approach: one collection readiness check, one guard preflight, one coherent
full-suite run after accumulated functional families; no second full run,
dependency installation or evaluator framework. Actual run cost above;
provider/token/active-time/savings telemetry UNKNOWN. Scoped functional results
are not undone by H12, but cannot compensate for its unresolved critical gate.

Evidence directory: `evidence/integration-campaign-current-head-20261211/`.
Primary artifacts: `preflight-custody.json`, `population-reconciliation.json`,
`preflight-result.json`, `replay-exit.json`, `safe-result.json`,
`failure-classification.json`, `final-custody.json`, `closure-preservation.json`,
`tracked-hashes-before.json`, `tracked-hashes-after.json`,
`credential-scan.json`, `hash-manifest.json`. Private capture paths are in
`invocation-paths.json`; no private capture bytes are published.
