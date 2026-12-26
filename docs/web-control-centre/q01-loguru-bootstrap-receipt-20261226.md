# Q01 loguru-bootstrap repair receipt (2026-12-26)

Bounded test-bootstrap repair slice: the Q01 frozen-command collection blocker
(the `tests/__init__.py` dummy-loguru shim shadowing the real installed
package) is repaired oracle-first (RED captured before edit, GREEN after),
the unchanged frozen full-population command is replayed, and every failing
node is mapped to its recorded family or flagged. This receipt documents the
slice; it is not a Q01 closure. Q01 stays NOT_RUN (see section 8).

## 1. Custody and scope

- Single five-file slice on branch `feature/web-control-centre-v01` at base
  HEAD `2a079c422334f64664de8502db3092853ff0c89e` ("count-154 follow-up:
  extend stale journey gap (b) pins ..."): `tests/__init__.py` (modified),
  `tests/test_loguru_bootstrap.py` (new), this receipt (new),
  `docs/web-control-centre/CURRENT-STATUS.md` (append-only entry) and
  `docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json`
  (append-only Q01 execution_history entry + evidence pointer). All evidence
  in this receipt was captured precommit at the base HEAD with the two test
  files as an uncommitted delta; the docs targets were verified clean (or
  absent) before editing; no collision. External custody readback (remote
  branch readback, pushed-blob verification and post-push dirty-inventory
  check) is performed and reported separately after the commit step; this
  receipt claims no future commit or push outcome.
- Pre-existing dirty inventory: 28 entries fingerprinted before the slice;
  re-verified after — `removed=0`, both `nexus_debug.log` /
  `nexus_info.log` SHA-256 unchanged, and the only additions are the five
  slice files. No runtime, guard, oracle, exchange, mirror or source file
  touched.
- Private authority limitation: the pinned Adaptive Role-Gated Development
  Orchestration directive and the native-method authority were not
  recoverable in this session (no local checkout; private fetch refused).
  This slice proceeded as independent, safely scoped work. G00/G17 holds
  stand; no method certification or human acceptance by inference.

## 2. Root cause and repair

`tests/__init__.py` injected a dummy non-package `loguru` module via
`sys.modules.setdefault`. With the real loguru 0.8.0 installed,
`src/nexus/observability/runtime_logs.py` (private imports
`from loguru._datetime import ...`, also `_handler`, `_logger`, `_recattrs`)
then failed with `ModuleNotFoundError: No module named 'loguru._datetime';
'loguru' is not a package`, producing 8 collection errors under the frozen
command. The repair imports the real package first; the dummy is registered
only when loguru is genuinely absent (`exc.name == "loguru"`), a real-but-
broken install (nested name) re-raises, and `setdefault` still never clobbers
an existing entry. Diff (+15/-3, CRLF/no-BOM preserved):

```diff
@@ -28,6 +28,18 @@ class _DummyLoguruLogger:

import types
 import sys as _sys
-_dummy_module = types.ModuleType("loguru")
-_dummy_module.logger = _DummyLoguruLogger()
-_sys.modules.setdefault("loguru", _dummy_module)
+try:
+    # Prefer the real installed package. The dummy below is a non-package
+    # stand-in; registering it over a real loguru shadows the private
+    # submodules (loguru._datetime, loguru._handler, ...) that
+    # nexus.observability.runtime_logs imports.
+    import loguru  # noqa: F401
+except ModuleNotFoundError as exc:
+    if exc.name != "loguru":
+        # A real-but-broken loguru install: surface it, never mask it.
+        raise
+    # loguru is genuinely absent: keep the legacy dummy surface and never
+    # clobber an existing sys.modules entry.
+    _dummy_module = types.ModuleType("loguru")
+    _dummy_module.logger = _DummyLoguruLogger()
+    _sys.modules.setdefault("loguru", _dummy_module)
```

File custody (working tree, CRLF unless stated):

| File | State | Bytes | SHA-256 | Git blob |
|---|---|---|---|---|
| `tests/__init__.py` HEAD version | raw LF | 675 | `4388ec4acdc30cde808e37344bf99abdf6e52dada05568f5cb93320804bf4210` | `37e49d0b63fbdb524bdf4b42cb8f0a576912e075` |
| `tests/__init__.py` pre-repair working | CRLF | 708 | `e09a3d53baed2d63b2a688be1632f74c791ab073e8e69b6bdda4bfd33d39c10a` | (== HEAD blob content) |
| `tests/__init__.py` post-repair working | CRLF | 1292 | `8ad2f7a9416b4264033d9e1df6118465bc999112d31bfd88f5a0857363d61a30` | `786207cbb9ff751160b8e35b1db1d22dcd15c8ee` |
| `tests/test_loguru_bootstrap.py` (new oracle, 12 tests) | CRLF | 8589 | `07cf1cfb468f2b4c9d396f14d1153fbed3b728455a83b4be7e7acc0fb6de4ee6` | untracked |

## 3. Commands (personal paths redacted)

`<repo-root>` = repository working-copy root; `<python312>` = the supported
interpreter, CPython 3.12.10. Guard: `scripts/safe_pytest.py` unchanged
throughout (default target `tests`; audit hook blocks bind/connect/DNS/
process before execution).

- Frozen full-population command (verbatim shape, unchanged across baseline
  and post-repair runs; no plugin workaround):

  ```
  $env:PYTHONPATH="<repo-root>"; & "<python312>" -B -P scripts\safe_pytest.py -o addopts= -q tests
  ```

- Per-evidence-file runs used the same interpreter/guard with explicit test
  file arguments instead of `tests` (each listed in the evidence table below
  as "guarded <target>" runs); the guarded `--collect-only` probe used
  `-o addopts= -q --collect-only` over the eight explicit affected files
  (exactly one `-q`, with pyproject `addopts="-q"` cleared; default verbosity
  was empirically pinned to render a tree and doubled `-q` per-file counts,
  so the single-`-q` flat-node form is the oracle's fixed output contract).
- Behavioral fallback check (private, temp-only; isolated offline Python, no
  pytest runner, no network, no subprocess, no device):

  ```
  $env:NEXUS_REPO_ROOT="<repo-root>"; & "<python312>" -B -P behavioral-fallback-check.py
  ```

## 4. Evidence chain

All raw artifacts live in the approved private temp area outside the
repository (byte counts and full SHA-256 recorded here; raw logs containing
host paths are not published in this public repository). Every guarded run
printed the guard activation line
`Packaged imports: <repo>/src/nexus; offline guard active` (the `<repo>`
token is a literal placeholder printed by `scripts/safe_pytest.py` line 171)
and ended with `Offline guard blocked events: []`. The cleanup note
`Note: isolated tempdir cleanup incomplete (PermissionError); exit code
reflects the pytest result` is recorded as observed in 04-green, 05, 06, 07
and 08; it is absent from 02 (collection interrupted before any test
executed), and from the two pre-repair probes 03 and 04-red as recorded in
those files.

| File | Run | Exit | Result (verbatim counts) | pytest duration | Wall | Bytes | SHA-256 |
|---|---|---|---|---|---|---|---|
| `01-guard-selfcheck.txt` | `safe_pytest.py` guard self-check | 0 | `Guard self-check: asyncio internal socketpair allowed; application bind/connect/DNS/process blocked before execution` | <1s | <1s | 118 | `76390cbd9dc229ad77a4cf3b390cfb184c5b0124d920f37754bf1d8978e12082` |
| `02-baseline-frozen.txt` | frozen full command, pre-repair (RED baseline) | 2 | `4 deselected, 8 errors in 2.38s` — 0 tests executed, interrupted during collection | 2.38s | 3s | 6407 | `d82e31cb3b98a7de7d26a937ae973d1718f61e763056b24e5a7681d3c3c813bb` |
| `03-oracle-red.txt` | oracle file, pre-repair | 1 | `11 failed, 1 passed in 1.16s` — see RED composition below | 1.16s | 2s | 27025 | `66b099b186e90a4de7363df1941d6f2bab74e78d0ff0cd1b6df9cecbe837fdf3` |
| `04-collect-only-red.txt` | guarded `--collect-only`, 8 explicit files, pre-repair | 2 | `no tests collected, 8 errors in 0.69s` | 0.69s | 1s | 6413 | `7f5ebf319d28f6c85668338b570c111590fb7b932e98981daa1015da17d62ed8` |
| `04-collect-only-green.txt` | same, post-repair | 0 | `275 tests collected in 0.65s` — per file: account_change_review 78, independent_preformat 1, runtime_log_api 20, runtime_log_export 9, runtime_log_owner 10, runtime_log_prefilter 18, runtime_log_query 95, runtime_log_source 44; no recursion | 0.65s | 1s | 27987 | `3e0fab6ddd8e5fe4915030b9378e63dd5f2dce33be6b5c747f6fe976c2365e89` |
| `05-oracle-green.txt` | oracle file, post-repair | 0 | `12 passed in 0.77s` | 0.77s | 1s | 1005 | `8d581a404410e624f72ff13920f1b03155a2ad469a76988865739f4145072789` |
| `06-eight-modules-green.txt` | oracle + the eight affected modules, final repo state | 1 | `1 failed, 286 passed in 43.77s` — the single failure is the LOGR_FACTS node mapped below | 43.77s | 45s | 3910 | `ca8d3dafa19c4e97692fd825131eaa54d804025f1d5c53a0e8a5d8288d48f6c5` |
| `07-frozen-full-green.txt` | **unchanged frozen full command, post-repair** | 1 | `12 failed, 5833 passed, 9 skipped, 4 deselected, 8 warnings in 301.58s (0:05:01)` | 301.58s | 308s | 27454 | `b8aee8377cb65184300f30675063d22b1fbc62a7b537b3e0f3bb7abeee08908f` |
| `08-f11-targeted.txt` | `tests/test_management_container_review.py` targeted | 0 | `21 passed in 0.67s` — F11 green | 0.67s | <1s | 1005 | `975c4a9653c38fd1f53c06d739f7ed6e688d7a08c0336160b4138cd90cfaec38` |
| `09-behavioral-fallback.txt` | private behavioral check (section 7) | 0 | `RESULT: all behavioral scenarios PASS` — 21 assertions | <1s | <1s | 1165 | `21b69bb48bc7127036efd7dffacc02be0773f4251bb85ada2f2c8db8c5b01b1f` |

Behavioral-check script (private temp-only): `behavioral-fallback-check.py`,
5398 bytes, SHA-256
`7b2e2ee0e70d40b291d2aa569b0dcb4f8688ad21b3f251bc102b73c55f9b7d0f`.

Baseline determinism: `02-baseline-frozen.txt` vs the H10 record
`98-q01-regression.txt` (6407 bytes, SHA-256
`4648e8bca625d99d2010d5baacb3ad471c976713fade23ea080fffc02a9ce090`): 91
lines each, exactly one differing line (the timing line: `2.38s` vs `1.53s`).
The RED baseline is deterministic.

### RED composition

The pre-repair oracle RED (03) was **10 shadow-cause failures + 1 fallback
source-pin failure**:

- 10 shadow-cause: `test_fresh_tests_import_yields_real_loguru_package`, the
  eight `test_affected_module_imports_cleanly[...]` parameters, and
  `test_collect_only_over_eight_explicit_files_exits_zero_with_nodes` — all
  failing on the `loguru._datetime` shadow.
- 1 fallback source-pin: `test_absent_loguru_fallback_surface_preserved`
  failed because the pre-repair source lacked the guarded
  `ModuleNotFoundError` branch (`assert 'ModuleNotFoundError' in INIT_SOURCE`
  → AssertionError): an oracle-versus-source pin failure against the old
  bootstrap shape, not a runtime shadow failure. The single pre-repair pass
  was the real-loguru discovery test (PathFinder-based, independent of the
  tests package).

## 5. The eight collection-error modules (all names)

1. `tests/test_account_change_review.py` (78 nodes post-repair)
2. `tests/test_independent_preformat.py` (1 node post-repair)
3. `tests/test_runtime_log_api.py` (20 nodes post-repair)
4. `tests/test_runtime_log_export.py` (9 nodes post-repair)
5. `tests/test_runtime_log_owner.py` (10 nodes post-repair)
6. `tests/test_runtime_log_prefilter.py` (18 nodes post-repair)
7. `tests/test_runtime_log_query.py` (95 nodes post-repair)
8. `tests/test_runtime_log_source.py` (44 nodes post-repair)

All eight errored with the same shadow root cause pre-repair; all eight
collect post-repair (275 total, guarded `--collect-only` exit 0).

## 6. Frozen-run failure mapping (12 nodes, verbatim ids)

Known stale content-pin family — 10 nodes, byte-identical node ids to the
attestation receipt's 10F record and to the H10 supplement record
(`97-q01-canonical-plugin-supplement.txt` at `f9c35a35`):

- `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[app.js]`
- `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[index.html]`
- `tests/test_management_a02_projection.py::test_only_reviewed_workspace_delta_is_projected[style.css]`
- `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-app.js]`
- `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-index.html]`
- `tests/test_management_batch_composition.py::test_exact_both_parent_projections[parent-style.css]`
- `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-app.js]`
- `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-index.html]`
- `tests/test_management_batch_composition.py::test_exact_both_parent_projections[batch-style.css]`
- `tests/test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`

A02 overlap: the three A02 nodes pin the same static bytes
(`src/nexus/management/static/{app.js,index.html,style.css}`) against
`evidence/a02-integration-v1/projection.json`, while the batch nodes pin the
same assets against `evidence/ui-i-composition-v1/projection.json`; the
`style.css` variants (`a02 [style.css]`, `batch [parent-style.css]`,
`batch [batch-style.css]`) are exactly the three members that extend the
7-node readiness floor to the 10-node attestation family. Per the attestation
receipt's proof: `index.html`/`style.css` were untouched in that tree, so the
family is red independent of any `app.js` change — static bytes moved in later
UI commits without projection-record updates. Between the supplement HEAD
`f9c35a35` and the current HEAD, `app.js` moved again (four commits:
`7782a5d6`, `ffa175a7`, `06924717`, `52afdfcd`), but no commit touched either
failing test file or any projection record in that range, so the failing pin
set is unchanged (same 10 node ids).

NEW failures outside every recorded family — 2 nodes, no waiver, disposition
pending (readiness rule: any additional FAILED node requires diagnosis before
disclosure; diagnosis is delivered here, fixes are out of this slice's scope):

- `tests/test_independent_preformat.py::test_foreign_exception_no_additional_format_callbacks`
  — `KeyError: 'LOGR_FACTS'` at line 53 (`Path(os.environ["LOGR_FACTS"]).write_text(...)`).
  Environment-attributable provisioning dependency: the node needs the
  `LOGR_FACTS` temp-path variable that the canonical L44/supplement invocation
  provisions (`scripts.management_replay_preformat_provision`) but the frozen
  command does not; it passed in the H10 supplement (provisioned) and is
  absent from the supplement's 11F. The module was previously uncollectable
  under the frozen command, so the node surfaces for the first time there
  only because the bootstrap repair made it collectable. Not a product
  regression and not caused by the repair's logic; flagged for disposition.
- `tests/test_provider_custom_injection_ui.py::test_init_is_chained_after_the_catalog_load_with_the_consent_read`
  — stale exact-string content pin, same kind as the known family but in no
  recorded family (7-floor/10F/11F). The test was added by `06924717`
  ("Slice 7: custom-injection UI wiring"), which landed after supplement HEAD
  `f9c35a35` (53 commits in range), so it was absent from all prior records.
  It pins the `loadProviderCatalog().then(...)` chain ending in
  `initProviderCustomInjection(services); });`, but `52afdfcd` ("Slice 10:
  catalog update evaluation UI wiring") appended `initProviderCatalogUpdate(services);`
  to the live chain at `src/nexus/management/static/app.js:1120` without
  updating the pin. Flagged for disposition; not fixed here.

F11 (`tests/test_management_container_review.py::test_review_default_keeps_loopback_application_without_gateway`):
was red in the H10 supplement (11F), adjudicated as a test/source mock
mismatch and fixed in count-126 (`0b64ebbd` + `cd68b63d`); no longer red —
confirmed by the targeted run above (21/21, exit 0).

Count reconciliation (bounded attribution): supplement at `f9c35a35` recorded
`11 failed / 5471 passed / 9 skipped / 4 deselected` (5482 executed); the
frozen run at `2a079c42` records `12 failed / 5833 passed / 9 skipped /
4 deselected` (5845 executed). Delta = +363 executed, of which **12 are the
new oracle file** `tests/test_loguru_bootstrap.py` (uncommitted delta) and
the remaining +351 is population growth from the 53 commits in range; the
delta is not attributed commit-by-commit here (population is defined by
collection at the run HEAD per the readiness memo, and no per-commit
verification was performed). 9 skipped / 4 deselected are identical in every
record.

## 7. Behavioral fallback check (private, temp-only)

The repo oracle's fallback coverage is source-pin based; this slice adds a
private behavioral supplement (temp-only, not committed, not part of the
repo test population). Isolated offline Python (CPython 3.12.10, `-B -P`; no
pytest runner, no network, no subprocess, no device contact) using a
`sys.meta_path` import-hook finder and a stub package:

- Scenario A (loguru genuinely absent): the tests package import registers
  the legacy dummy surface — a non-package `ModuleType` named `loguru` with
  no `__path__`, exposing `.logger` as a `_DummyLoguruLogger` instance whose
  `add()` returns 0 and `remove`/`bind`/`log`/`debug`/`info`/`warning`/
  `error` behave as the legacy no-ops (`bind` returns self); the import
  succeeds.
- Scenario B (loguru absent + `sys.modules` pre-seeded): `setdefault` never
  clobbers — the pre-seeded sentinel survives the tests import.
- Scenario C (broken nested install: stub `loguru/__init__.py` importing a
  missing submodule): the nested `ModuleNotFoundError` (name
  `loguru._datetime`) propagates out of the tests import; no dummy masks it;
  neither `loguru` nor `tests` is left in `sys.modules`.

Result: 21/21 assertions PASS, exit 0 (`09-behavioral-fallback.txt`, hashes
in section 4).

## 8. NOT_RUN retention and holds

Q01 remains **NOT_RUN** in the acceptance register (status untouched; only
append-only history/evidence added):

- Two NEW regression nodes outside the disclosed families remain red under
  the frozen command (LOGR_FACTS provisioning node; provider custom-injection
  UI pin). No waiver is claimed for either; disposition requires separate
  authorization per the count-153/154 precedent.
- The installed-app, browser and negative-control portions of the Q01 scope
  were not evaluated in this lane (the pytest suite measures the checkout,
  not the live preview; no browser/negative population was executed here).
- The frozen gate now executes (8 collection errors resolved), but that is a
  bootstrap repair, not Q01 qualification; the readiness memo's rule stands:
  the FAILED set is not the 7-node floor, so the row cannot close on this
  run alone.
- G00/G17 native-method authority remains unavailable/held; L20 and all
  deployment/live/publication holds unchanged. No certification, no human
  acceptance, no register promotion by inference.

## 9. Custody

This receipt, the CURRENT-STATUS entry, the register append and the two test
files form a single five-file slice. All test evidence was captured precommit
at base HEAD `2a079c42` with the two test files as an uncommitted delta.
External custody readback (remote branch readback, pushed-blob verification,
post-push dirty-inventory check) is performed and reported separately after
the commit step; this receipt claims no future commit or push outcome. The
28 pre-existing dirty entries remain untouched; no stash, mirror, runtime,
guard, oracle-exchange, main or deployment change.

## 10. Custody addendum (docs-only correction after 7c719ae6, 2026-12-26)

Observed correction after the original commit `7c719ae69aa5875d431c4e2bfca7dbbb53dcc330` (no rewrite of any published evidence; docs-only, three paths):

- Register `docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json`: the Q01 `observed` field carried stale H10-era zero-run text ("the frozen gate itself executed nothing"); corrected to distinguish the historical H10 lane from the count-155 lane (8 collection errors resolved; frozen command 12 failed / 5833 passed / 9 skipped / 4 deselected, exit 1; 10 disclosed stale pins + 2 unwaived NEW nodes - LOGR_FACTS provisioning and provider custom-injection UI pin - disposition pending; installed-app/browser/negative-control outstanding). `status` remains NOT_RUN; every other JSON field byte-identical (verified by parse-and-compare against the committed version).
- This receipt: trailing whitespace on line 51 (the blank context line inside the section-2 embedded diff block) removed; this addendum appended.
- `docs/web-control-centre/CURRENT-STATUS.md`: brief count-155 correction entry appended.
- Post-commit guarded replay at HEAD `7c719ae6` (supported interpreter CPython 3.12.10 via `py -3.12`, `-B -P scripts\safe_pytest.py -o addopts= -q`, repo-root PYTHONPATH, guard unchanged): oracle group `tests/test_loguru_bootstrap.py` `12 passed` exit 0; eight-module group (account_change_review, independent_preformat, runtime_log_api, runtime_log_export, runtime_log_owner, runtime_log_prefilter, runtime_log_query, runtime_log_source) `1 failed, 274 passed` exit 1 - the single failure is the disclosed LOGR_FACTS provisioning node of section 6, no undisclosed failure ids. Both runs printed the guard activation line and ended `Offline guard blocked events: []` (clean guard); the cleanup note (`isolated tempdir cleanup incomplete (PermissionError); exit code reflects the pytest result`) was observed on both. No full-suite rerun; the two test blobs are unchanged (`tests/__init__.py` `786207cbb9ff751160b8e35b1db1d22dcd15c8ee`, `tests/test_loguru_bootstrap.py` `37bb3a0fe0e7596637527a6aca661d55e703a362`). Q01 stays NOT_RUN; G00/G17 and L20/deployment/live/publication holds unchanged.
