# LOG-R v1 — local source qualification

2026-12-04. **PASS_SCOPED / LOCAL_ONLY, pending independent review/publication.**
Exact input `6bc96d67a04c45357b69531ff2c3a9d8807d2ea4`; isolated owner
`work/runtime-log-source-v1`. This preserves all intervening parent work, not the
historical handoff checkpoint. [Frozen pre-code contract](runtime-log-source-contract-v1.md).
No parent/canonical/main edits, push, release, live operation or authorization
handoff. Parent owns integration/index/remote readback.

## Delivered boundary / actual effect

New `src/nexus/observability/runtime_logs.py` and byte-identical root mirror;
no init exports or existing production edits. Constructor does not configure
logging, attach, create directories or emit records. Module imports the declared
Loguru dependency (including its ordinary package initialization); the adapter
itself never calls logger configuration or attachment at import. Owner explicitly
passes its already configured canonical Loguru backend to `attach`; idempotent
close removes only that handle. No default activation or product/API wiring.
Loguru private message/level/datetime classes are a deliberate dependency seam:
qualified against0.8.0 here, not all future Loguru versions.

Actual inherited `ConnectionExecutor.attempt_with_retry`, actual Logger facade
and real Loguru delivery qualified using controlled callables only. No
perform_connection/start/tunnel/network invocation in new tests. General and
structured failures followed by known success preserved call order, result
identity and attempts; terminal original exceptions and cancellation preserved.
Dry-run true is test context; false explicitly is NOT live proof. Observed retry
failure is not outage/recovery/current health. No service identity guessed.

Fixed schema/allowlist only; module-label match is not cryptographic attribution.
Raw source error/extra/exception/transaction/endpoint/account/key/body/URI/path/
credential fields never enter snapshots. Synthetic private canaries exercised
through actual facade and synthetic structured records; hostile objects do not
get str/repr/eq callbacks. This is closed primitive projection, not universal
content recognition. Existing raw logger sinks remain unchanged and may still
contain legacy fields; their process-private test outputs are NOT public evidence.
Observer failures increment nonreflecting counters without retry/result changes
or new stderr/raw Loguru catch fallback. No BaseException swallowing.

256 volatile rows, max64 copied snapshot rows, instance-local sequences/window
generations, eviction/truncation/discard/failure/rejection metadata and explicit
detached state. Threaded synthetic ring and actual facade delivery qualified.
Reattach discards prior retained rows honestly; no continuous/durable audit claim.
No runtime records added to ManagementEvents; its contract/old viewer untouched.

## Source custody and single directly affected inventory seam

New module canonical LF SHA256 (both mirrors):
`b2082aef54a5d324997da97f30f6095c60bd96039c593c953a7a23f11c9682f8`.
[Exact inventory extension](evidence/runtime-log-source-v1/inventory-extension.json),
SHA256 `b39957c53edb6f7d9082b7efdd55da720fd71739f9de0345478a32314458051d`,
pins parent, immutable old UI-I proof SHA, and ONLY that one addition. No duplicated
93-map, permissive extra-path allowance, old proof/hash rewrite or skip.
Only existing `test_all_93_package_members_and_mirrors_are_closed` was versioned
to94: all old93 hashes unchanged, exact source AND mirror inventories, exact new
hash. Other composition tests/UI bytes untouched. Final tightening of root-set
equality received one extra0.13s closure replay, not another population.
Test canonical LF SHA256: `tests/test_runtime_log_source.py`
`0286514908575787223cdeac0f2a1e9b5a49d56d102a900550a4c89199678cb9`;
`tests/test_management_batch_composition.py`
`fea17f252f26569be125d7706bb72a2f76d19acd024152105993cfd1635cfc46`.

Unchanged original producer/writer canonical LF SHA256, additionally constrained
by immutable old93 proof and raw parent Git used for packaging:

| Path under src/nexus | SHA256 |
|---|---|
| utilities/logger.py | 8a3af066633f5dc94b8fdcd2f48376a2e86884ad7bb7ef9ae528c7b6f974e623 |
| logger.py | f136d24f9eb93ed19aa77fd3ebae574f29d948da394ca35bcca3b5db255b4c46 |
| executors/base_executor.py | 158baf9c8e1b2c1db0ddccf0654d9c229b8a5dfb0df61c03a16a2ea7dc743bf5 |
| executors/connection_executor.py | ee85d3b11421b46176532ba47d1555b6028ab48466bb46d7b9c9632416e20019 |

Additional legacy capture confirmed unchanged raw error/endpoint delivery and
survived source close; only its own handle removed. No old log read/unlock/delete.

## Exact scoped replay

Interpreter `F:/GitHub/nexus/.venv/Scripts/python.exe`3.12.10; Loguru0.8.0,
pytest9.2.0, pytest-asyncio1.5.0. Existing guard/cleanup unchanged. Fresh G:-owned
LOCALAPPDATA/TEMP/TMP/cache, bytecode disabled; synthetic library/state/log cwd
established by launcher BEFORE imports. No dependencies or global settings changed.
Raw outputs remain outside Git under the owned qualification directory.

Common invocation from owner checkout:

```powershell
$R = 'G:/NexusQualification/runtime-log-source-private-v1'
$W = 'G:/NexusQualification/runtime-log-source-v1'
$env:LOCALAPPDATA="$R/local"
$env:TEMP="$R/temp"; $env:TMP=$env:TEMP
$env:PYTHONDONTWRITEBYTECODE='1'
# append each population below to this common command:
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P scripts/safe_pytest.py <population> -q -o addopts= -o cache_dir="$R/cache" -p loguru -p scripts.egress_diagnostic_test_cleanup
```

Absolute node paths below mean `$W/tests/<file>::<node>`:

1. Existing baseline: `test_connection_executor.py::test_connection_executor_dry_run_returns_structure`
   and `::test_connection_executor_non_dry_run_uses_credentials`.
2. Corrected real-Loguru preflight: those two existing nodes plus
   `test_runtime_log_source.py::test_real_retry_projection_and_legacy_noninterference`
   (true/false, two cases), `::test_untrusted_container_and_unknown_context`, and
   `test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`.
   **6 passed/9.07s, exit0, guard[]**.
3. Remainder: `tests/test_runtime_log_source.py -k 'not real_retry_projection_and_legacy_noninterference and not untrusted_container_and_unknown_context'`.
   **41 passed/7.64s, 3 already-executed cases deselected, exit0, guard[]**.
4. Final root-inventory strengthening: closure node alone,
   **1 passed/0.13s, exit0, guard[]**.

Unique source population: **44 new +2 existing +1 closure =47**, not48 after
closure repetition. No skip/xfail/new guard exclusions. Existing asyncio fixture
scope deprecation warning retained.

Negative/tool evidence retained, not hidden: initial relative node-id baseline
was not resolved after launcher's cwd change (0 tests/0.01s, guard[]); corrected
absolute-node baseline passed2/7.60s but used tests/__init__.py's dummy Loguru.
Initial new preflight failed collection0.17s because that dummy is not a package,
no product execution. Authorized import-order fixture correction was installed
package preload `-p loguru`; no tests/__init__, source, guard or oracle weakening.
Actual real-Loguru baseline is the2 nodes in step2. A nonconfigured Git inspection
was refused for ownership, no writes; subsequent operations use command-local
owner trust only, no global trust change. An optional F: setuptools metadata query
failed (not installed there); actual build used existing G: backend as planned.
No critical product/safety failure observed; no blocked scope retry/probe.

## Minimal installed shipping seam

Selected one wheel/target install to close packaging uncertainty, not another
environment rebuild. Materialized only94 package members plus pyproject/README:
old93 from exact parent binary Git blobs via trusted parent `git cat-file blob`,
new module from qualified LF bytes. All expected hashes verified before build.
Existing read-only backend `G:/NexusQualification/ux-runtime/venv/Lib/site-packages`
(setuptools84.2.1/wheel0.48.0), `setuptools.build_meta.build_wheel` in fresh owned
build-source. F: Python pip install into fresh owned target:
`--no-index --no-deps --no-compile --no-cache-dir --target <owned-installed> <wheel>`.
No source-checkout imports in installed replay. Wheel hash
`e49afa6361b3f9ae0d43711c876454caf5786c8143c0f0ab4b42b7ff13f72e97`.
Wheel/target exact94-member package inventories and hashes match: old93 unchanged,
one new member, all5 console entry points unchanged, no bytecode/package extras.

Reused existing installed-harness technique from
`tests/docker_installed_safe_pytest.py`: in memory replace only safe_pytest's
single `SRC = ROOT / "src"` with the exact owned installed target and its display
label. Guard, collection import-owner assertion and cleanup remain intact.
Execute common flags/node
`$W/tests/test_runtime_log_source.py::test_real_retry_projection_and_legacy_noninterference[True]`.
**1 passed/7.06s, exit0, guard[]** against target-installed actual source, actual
facade and ConnectionExecutor. This repeats one source case for the shipping seam,
not another unique product obligation. No image/browser/API/platform rebuild.

## Frontier / gates / cost

Newly qualified R1–R4 source obligations and R5 exact inventory seam; one installed
delivery seam. Runtime snapshot is callable by an explicit owner, not wired to
management/provider/API/viewer. D02/A07 full logs, held independent viewer review,
NEW private browser handoff authorization, UX/human/live VPN/ordinary deployment/
security/full integrated acceptance remain separate and unexecuted. No authority
inferred for those scopes.

Private directive exact handoff SHA recovered/read, CALR_ROUTE and RVR original
hashes separately verified. Latest/standalone native authority/applicability still
HOLD; single-agent requirements/architecture/counterexample review substitute,
not independent or native execution. G00/G17 native/full continuity HOLD; G16
remote/index NOT_RUN by owner contract. Parent independent review required.
G06/G08/G09/G10 only scoped evidence above, not whole-product acceptance.

APPROACH-VALIDATION: selected inert source work versus NO_CHANGE/held viewer;
preflight found earliest cause in fixture import order, corrected there, preserved
oracle. No new framework or repeated full cohort. One inventory dependency closed
with its single affected case (plus explicit final strengthening replay). Product
delta is one real producer adapter; custody delta exact94; two collection/locator
interruptions resolved without product changes. Wall test durations above are
not active execution time or total cost. Active/wait/compute/tokens/provider cost
UNKNOWN; G12 comparative efficiency HOLD. Next: parent independent readback/review,
integration/publication once coherent; provider/API/viewer only under separate
contract and authority. Reopen for changed source/producer/Loguru/interface,
inventory or demonstrated defect, not speculative broad redesign.
