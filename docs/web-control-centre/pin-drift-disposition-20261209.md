# Pin-drift disposition — eight stale content-pin failures (L17 explore, 2026-12-09)

Date: 2026-12-09. Role: L17 PIN-DRIFT DISPOSITION EXPLORE subunit. This memo is
the only file written by this subunit; no tracked file was modified; nothing was
committed or pushed. Per standing constraints, no credential literal is
reproduced here; the single-admin-password work is referenced only by commit
hashes and receipt paths.

Scope and pin: HEAD `eb9e7fdadfe19708498da53fe7c2ea782ba6d0ec` of
`feature/web-control-centre-v01`. All eight failures were reproduced verbatim at
HEAD with:

    $env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <test file>

Every run exited 1 and the offline guard reported `Offline guard blocked events: []`.
The failures are pre-existing at the receipts' own base `69b1cec1`
(`regression-verification-20261209-v1.md`). The ninth failure
(`tests/test_independent_preformat.py::test_foreign_exception_no_additional_format_callbacks`,
harness-gated on `LOGR_FACTS`) is excluded by instruction.

[Erratum 2026-12-10 (F3 per L23b): the exclusion reason stated in the sentence above
("harness-gated on `LOGR_FACTS`") is corrected — the gating is two-layered (real-loguru
`-p zt_real_loguru` import dependency plus the `LOGR_FACTS` environment variable);
neither layer is pin drift. See the Erratum at the end of this memo. The original
wording above is preserved unchanged for custody.]

Ruling legend: (a) PIN-REFRESH-SAFE, (b) REAL-DEFECT-SIGNAL (HOLD), (c) AMBIGUOUS.

Timeline anchor: stage07 integration-final (commit `190cea15`, 2026-12-03) ran the
full population green except the one known `test_probe_egress_identity_binds_interface`
failure, with the container test PASSED — so all eight failures arise strictly after
stage07, from the 2026-12-05/06 commits below. At `f6bf7577` (2026-12-04) every pin
matched (verified by per-commit inverse-span replay); drift begins at `a7737eb5`
(inventory) and `83d78e8a`/`d1f6719f` (container/static) and never returns to a
pinned state.

## Group 1 — A02 projection hash tests (2)

`tests/test_management_a02_projection.py`, line 58 (`matches_projection`).
Pinned artifact: `docs/web-control-centre/evidence/a02-integration-v1/projection.json`
(PROOF_SHA256 `2371d15438c2c473e28cdc1b8fd9bf108d288a9b743872202935061adffc1573` —
currently VALID - recomputed normalized sha256 of the proof file matches the test pin;
only the two artifact-content comparisons fail; the other tests in the file pass).

| Test id | Pinned expected | Actual (current normalized sha256) | Drift-cause commits | Documented intent | Ruling | Refresh blast radius |
|---|---|---|---|---|---|---|
| `test_only_reviewed_workspace_delta_is_projected[app.js]` | `projected_sha256` `035498153ef8e4794baf99c96cab890e59d1aec4814c8d88eb79972747275d22` (A02) / merged `a08039bb2f620a065562329410d7061a14fa30e1993c0c9fe0b17ce8de24b3d7` (UI-I inverse path) | `07264d24b1060b9d5122a889bb9bef0d9a817f94d3ca41b10ed436b935dcfd45` | `d1f6719f`, `185cb96c`, `d7825bd4` (drift begins at `d1f6719f`) | `admin-password-v1.md` (d1f6719f, 185cb96c); `provider-setup-state-v1.md` (d7825bd4) | (c) AMBIGUOUS | Not a plain pin edit: refreshing requires re-freezing the sealed A02 proof as a new versioned artifact, updating the test's PROOF_SHA256, and re-recording acceptance-register populations. `style.css` still matches both proofs, proving the oracle still discriminates. |
| `test_only_reviewed_workspace_delta_is_projected[index.html]` | `projected_sha256` `524d1b6edbdf582c86f3a17bd1ac6d574e17572e6b1a4205a6e9e9c00d82f138` / merged `a3450cb9185503b60f83d5c86dfdcbe619899542564ef9be374b38666923a48d` | `2a68f72e3a8381998cffdcc27052f669420fc16a0ea457b137cd4ba5a8f6d3dc` | same | same | (c) AMBIGUOUS | same |

## Group 2 — batch composition parent/merged projections (4)

`tests/test_management_batch_composition.py`, line 45 (`test_exact_both_parent_projections`).
Pinned artifact: `docs/web-control-centre/evidence/ui-i-composition-v1/projection.json`
(PROOF_SHA256 `4af142400038583119fe951431078a40594758b38068bade3d03b5e82d68442e` —
currently VALID; failures are `merged_sha256`/parent comparisons vs current files).

| Test id | Expected (pinned) | Actual | Drift cause | Intent | Ruling | Blast radius |
|---|---|---|---|---|---|---|
| `[parent-app.js]` | parent pin `03549815...` / merged `a08039bb...` | `07264d24...` | `d1f6719f`, `185cb96c`, `d7825bd4` | as above | (c) AMBIGUOUS | Same re-freeze requirement as Group 1 (shared proof file); both groups must be refreshed together or the split state is worse than either. |
| `[parent-index.html]` | `524d1b6e...` / `a3450cb9...` | `2a68f72e...` | same | same | (c) AMBIGUOUS | same |
| `[batch-app.js]` | merged `a08039bb...` | `07264d24...` | same | same | (c) AMBIGUOUS | same |
| `[batch-index.html]` | merged `a3450cb9...` | `2a68f72e...` | same | same | (c) AMBIGUOUS | same |

## Group 3 — 94-file composed-package inventory (1)

`tests/test_management_batch_composition.py::test_all_94_composed_package_members_and_are_closed`
fails at line 117 (`assert actual == set(expected)`).

Pinned artifact: a four-artifact sha256-chained evidence chain —
`runtime-log-source-v1/inventory-extension-v2.json` (`ebf0999a...91`, parent `6bc96d67...`,
last touched `162e6857`) → `runtime-log-api-v1/inventory-delta.json` (`ece0f185...b2`) →
`runtime-log-owner-v1/inventory-delta.json` (`1160a6f4...53`) →
`runtime-log-export-v1/inventory-delta.json` (`2097c34d...99`); expected count 94,
all hashes frozen.

Actual at HEAD: 102 tracked files in `src/nexus`; exactly 8 extras, nothing missing;
the `nexus/` mirror tree is byte-equal to `src/nexus` including the same 8 additions
(mirror equality holds; both sides drifted consistently).

| Extra file | Adding commit | Documented intent |
|---|---|---|
| `src/nexus/management/admin_auth.py` | `d1f6719f` | `admin-password-v1.md` |
| `src/nexus/management/provider_setup.py` | `d7825bd4` | `provider-setup-state-v1.md` |
| `src/nexus/management/state_recreation.py` | `a7737eb5` | `state-recreation-v1.md` |
| `src/nexus/providers/.gitattributes`, `README.md`, `__init__.py`, `index.json`, `library.py` | `69b1cec1` | `provider-libraries-v1.md`, `DEPLOYMENT-SPECIFICATION.md` |

Clarification closing the earlier open question: `src/nexus/observability/runtime_logs.py`
is NOT drift — it is inside the expected 94 (added by `9cc6cf4d`, pinned by the
extension chain of `162e6857`).

Ruling: (c) AMBIGUOUS. All 8 additions are reviewed, receipted commits, but the refresh
is not a pin edit: it requires regenerating the sealed four-artifact chain (new extension
version plus three deltas), updating the four inline sha256 pins in the test, and
re-recording register populations — a bounded re-freeze BUILD with explicit intent
citations, not an incidental refresh.

## Group 4 — container host-binding literal (1)

`tests/test_management_container.py::test_gateway_never_selected_by_normal_management_startup`
fails at line 128: pinned source literal `'web.run_app(app, host="127.0.0.1"'` no longer
exists; `src/nexus/management/bootstrap.py` binds
`host=(["127.0.0.1", lan_address] if lan_address else "127.0.0.1")`.

- Test file last touched `25a44319`; `bootstrap.py` host line changed by `83d78e8a`
  ("Activate explicit authenticated LAN HTTP mode and scope deferred HTTPS", 2026-12-06,
  receipts `lan-access-v1.md` + `evidence/lan-access-v1/`) and `d1f6719f`.
- Documented intent: `lan-access-v1.md` and `DEPLOYMENT-SPECIFICATION.md` §"Local Docker
  and direct server deployment ... (author refinement 2026-12-06)" (ND-01–09), which
  mandate loopback-preserving, explicitly authenticated LAN binding.
- The test's invariant ("gateway never selected by normal management startup", loopback
  always bound) is preserved by the current code; the other 9 tests in the file pass,
  including gateway-selection and container-profile checks. The stale item is the literal
  spelling only.

Ruling: (a) PIN-REFRESH-SAFE. Refresh blast radius: one literal in the test source,
updated to assert the loopback-preserving LAN-aware form while retaining full assertion
strength. The test-file hash recorded in historical stage population manifests becomes
stale; those manifests are sealed historical records and must NOT be edited — the next
qualification simply records the updated population.

## Summary rulings

| # | Test | Ruling |
|---|---|---|
| 1 | a02_projection `[app.js]` | (c) AMBIGUOUS |
| 2 | a02_projection `[index.html]` | (c) AMBIGUOUS |
| 3 | batch_composition `[parent-app.js]` | (c) AMBIGUOUS |
| 4 | batch_composition `[parent-index.html]` | (c) AMBIGUOUS |
| 5 | batch_composition `[batch-app.js]` | (c) AMBIGUOUS |
| 6 | batch_composition `[batch-index.html]` | (c) AMBIGUOUS |
| 7 | batch_composition 94-file inventory | (c) AMBIGUOUS |
| 8 | container gateway-startup literal | (a) PIN-REFRESH-SAFE |

No test is ruled (b): none signals a real defect. Supporting facts: all PROOF_SHA256 and
chain pins are currently valid (only artifact-content comparisons fail); `style.css` still
matches every static pin; mirror equality holds; every drift-causing commit is reviewed
and receipted.

## Overall recommendation

1. Refresh only the container test literal (Group 4) as a bounded BUILD, citing
   `83d78e8a`, `lan-access-v1.md`, and the deployment-specification refinement; keep
   assertion strength; re-run the file (expect 10 passed).
2. Hold Groups 1–3 as AMBIGUOUS: do NOT refresh now. A follow-up re-freeze BUILD may
   regenerate versioned successors of `a02-integration-v1/projection.json`,
   `ui-i-composition-v1/projection.json`, and the four-artifact runtime-log inventory
   chain — all seven tests refreshed together in one increment, each new artifact's
   receipt citing `admin-password-v1.md`, `provider-setup-state-v1.md`,
   `state-recreation-v1.md`, `provider-libraries-v1.md` and the corresponding commits —
   only under explicit authorization to supersede sealed evidence. Until then the eight
   failures remain booked as pre-existing drift, not defects.

## What a follow-up BUILD may and may not touch

MAY:
- Edit the one stale literal in `tests/test_management_container.py` (line 128 area),
  preserving the gateway-non-selection and loopback assertions.
- Re-run the three affected test files and record exact results with the standard
  safe_pytest invocation.
- Under separate explicit re-freeze authorization: create NEW versioned evidence
  artifacts (e.g. `a02-integration-v2`, `ui-i-composition-v2`, `inventory-extension-v3`
  + fresh deltas) and update the tests' pins to the new artifacts.

MAY NOT:
- Modify, regenerate in place, or "refresh" any existing sealed evidence artifact
  (`a02-integration-v1/projection.json`, `ui-i-composition-v1/projection.json`,
  `runtime-log-source-v1/inventory-extension-v2.json`, and the three runtime-log deltas)
  or any historical stage population manifest — these are custody records.
- Weaken or delete any assertion, skip, or xfail any of the eight tests.
- Change `src/nexus/management/static/*` or `bootstrap.py` behavior to force a match.
- Silently change defaults, credential persistence, or routing scope.
- Reproduce any credential literal, including anything from the single-admin-password
  implementation, in this or any receipt.

## Undetermined / disclosed limits

- Which stage population manifests remain authoritative for re-qualification of these
  tests was not conclusively established (the register is population-path based and
  stage07's `population-comparison.json` predates all drift); the next BUILD must resolve
  this from `UX-ACCEPTANCE-REGISTER-v1.json` rather than assume.
- No live-runtime, deployment, or Docker qualification was performed; all evidence here
  is static-file/test-level.
- HEAD `eb9e7fda` already carries untracked evidence directories from other work; this
  subunit created only this memo.

## Erratum (2026-12-10, F3 per L23b)

Authorship: lane L32 (BUILD, docs-only follow-up), single agent; **no independent-agent
review is claimed**. No tests were run in this pass; nothing was committed or pushed by
it. The original memo body above is preserved for custody: this erratum only adds a
bracketed pointer line after the exclusion passage (lines 17–19 of the original) and
appends this section. No credential literal is reproduced here.

**Corrected exclusion reason (supersedes the "harness-gated on `LOGR_FACTS`" wording in
the original body).** The exclusion of
`tests/test_independent_preformat.py::test_foreign_exception_no_additional_format_callbacks`
from the drift set was given as "harness-gated on `LOGR_FACTS`". Per the L23b
full-suite replay receipt, that single-cause characterization is wrong: the gating is
**two-layered** —

1. **Import layer (campaign plugin).** `src/nexus/observability/runtime_logs.py` imports
   `loguru._datetime`, which requires **real** loguru; under the dummy loguru shim
   installed by `tests/__init__.py` the import fails with
   `ModuleNotFoundError: No module named 'loguru._datetime'; 'loguru' is not a package`.
   The captured replay preloaded real loguru via the untracked campaign plugin
   `-p zt_real_loguru` (preserved in replay worktree `H:\nexus-fullsuite-wt`); the
   call-phase failure signature is only reproducible with real loguru preloaded.
   **Without the plugin the node fails at collection** with the error above → pytest
   exit code **4** (control re-run `rerun-preformat-node-20261210.txt`, L23b §5.2).
2. **Environment layer (`LOGR_FACTS`).** The test body unconditionally writes
   `Path(os.environ["LOGR_FACTS"]).write_text(...)`; with the variable absent the node
   fails at the **call phase** with `KeyError: 'LOGR_FACTS'` — the captured replay
   signature, exactly reproduced by the faithful re-run with `-p zt_real_loguru`
   (`rerun-preformat-node-realloguru-20261210.txt`, exit 1).

Neither layer is pin drift, and neither is a harness regression. The exclusion itself
remains (it was excluded by instruction); only its stated reason is corrected.

Replay facts as recorded by L23b: replay pin `896b1c0caf6274579dd36fa5c8373139234cc0de`
(`896b1c0c`), capture HEAD `f9be1c870ec2a2e2fcbca15f4a832aa06ffaf0ff` (`f9be1c87`),
verify HEAD `f7310564c6417dd7202d895c4750f085f0a07fff` (`f7310564`); interpreter
python 3.12.10, pytest 9.2.0, loguru 0.8.0, aiohttp 3.14.5.

**Citation.** `docs/web-control-centre/full-suite-replay-post-l22-20261209.md` —
paragraph "Correction to the L17 memo" (lines 138–140) and §10 follow-up item 3, with
the full two-layer diagnosis in §5.2 and the exit-4 control evidence in §5.2/§7.

**What this erratum does NOT change.** All eight drift failures and their rulings
(Groups 1–4 and the Summary rulings table) stand exactly as originally written. The
L23b receipt §4 additionally records that the Group 4 container node was refreshed by
commit `87c2f2e0` within `eb9e7fda..896b1c0c` and no longer fails, so the predicted
drift-set drop 8→7 held for the seven AMBIGUOUS nodes; the total failure count stayed
at 9 because of two out-of-set nodes (the docker CMD spec-gap test and this
preformat node). Those observations live in the L23b receipt, not in this memo.
