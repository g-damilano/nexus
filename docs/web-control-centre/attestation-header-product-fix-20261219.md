# ND-05 attestation header product fix — receipt (2026-12-19)

Bounded slice: the shipped browser UI now sends the ND-05 routing-scope
attestation header on exactly the four fenced operations, so real-browser
fenced mutations are no longer refused with 403
`routing_scope_attestation_missing`. No commit, no push, no git-state changes;
working tree only.

## What changed

1. `src/nexus/management/static/app.js` — `api()` header construction, lines
   322–330 (header block inside `fetch()` options). Added one conditional
   header-spread entry, in the existing style of the adjacent
   `X-Nexus-Configuration-Protocol` spread:

   ```js
   ...([["POST", "/api/services"], ["PUT", "/api/services"],
       ["POST", "/api/service-control/plan"], ["POST", "/api/service-control/action"]]
     .some(([m, p]) => m === method && p === path)
     ? {"X-Nexus-Routing-Scope-Attestation": "nexus.routing-scope/1"} : {})
   ```

   A short comment cites `qualification_fence.FENCED_OPERATIONS` as the source
   of truth for the pair list. The header is a single entry of the one headers
   object passed to `fetch` — exactly once per request, no duplicates. The
   condition tests the live request `method` and `path`, so only the four
   fenced pairs carry it; every other operation (including GET
   `/api/services`) is unaffected. Diff per copy: 8 insertions, 1 deletion
   (the old line 323 gained a trailing comma).

2. `nexus/management/static/app.js` — identical edit applied to the root
   mirror (required byte-equality; see proof below).

3. `tests/test_management_routing_scope_attestation.py` (new) — deterministic
   product-side pin without a browser. Extracts the `api()` section the same
   way `tests/test_management_composition.py` extracts function sections
   (declaration line to next top-level function declaration) and the
   `headers:`…`body:` region. Asserts, importing the constants from
   `nexus.management.qualification_fence` (never hardcoded where avoidable):
   - the header region references `ATTESTATION_HEADER` and `FENCE_CONTRACT`;
   - the header name and contract value each appear exactly once in the region
     and exactly once in the whole `api()` section (no duplicate injection);
   - the pair-literal table extracted from the region equals
     `FENCED_OPERATIONS` exactly (no fenced op dropped, no non-fenced op
     attested), and the condition references the live `method`/`path`
     variables. Pair-literal regex tolerates quote style and spacing.
   Mirror equality is not duplicated here; it remains pinned by
   `test_management_composition.py::test_stage02_keeps_root_mirror_exact`.

4. This receipt.

No other file was touched. `scripts/management_workspace_browser.py`,
`qualification_fence.py`, `server.py`, CSS and all pre-existing dirty/untracked
files are untouched.

## Fence untouched (proof)

`git status --porcelain -- src/nexus/management/qualification_fence.py
src/nexus/management/server.py` → empty (no modification entries).
`git hash-object` before and after the slice, identical:

- `src/nexus/management/qualification_fence.py` →
  `1e4e50e90fb2945cd67e35d8cd490a18174243de`
- `src/nexus/management/server.py` →
  `a13c5b93c9abca1fa22d6c47697b8196538509f5`

The fence (`ATTESTATION_HEADER`, `FENCE_CONTRACT`, `FENCED_OPERATIONS`,
`evaluate_attestation`) and the server's `headers.getall` application were not
weakened or modified in any way.

## Frozen trio untouched (proof)

`servicePresentations`, `controlBlocker`, `requestControl` are outside `api()`
(lines 1859/2220/2321 vs. api() at 315–355); the edit added no function
declaration line, so their extracted byte sections are unchanged. Proven by
`tests/test_management_composition.py::test_stage02_preserves_baseline_authority_function`
(SHA256 pins) passing in the replay below — all three parameterizations green.

## Mirror equality (proof)

`git hash-object` of both copies after the edit — equal:

- `src/nexus/management/static/app.js` → `c2aca83a46093f23999641c231d9839ff19244fc`
- `nexus/management/static/app.js` → `c2aca83a46093f23999641c231d9839ff19244fc`

(Pre-edit both were `e080593e15ab1689a624e88306e05e0f134e48e0`.) Additionally
`test_management_composition.py::test_stage02_keeps_root_mirror_exact[app.js]`
and `test_management_a02_projection.py::test_changed_workspace_mirrors_are_byte_equal[app.js]`
pass. Both files remain CRLF in the working tree; the edit preserved line
endings (git diff shows only the intended lines).

## Test evidence (exact commands, counts, exit codes)

Interpreter: `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`,
all runs via `scripts/safe_pytest.py` (packaged `src/nexus` imports, offline
guard active, guard blocked events `[]` in every run).

1. Slice population (the two required files plus the new one):

   ```
   $env:PYTHONPATH="H:\nexus-wcc-v01"; & "C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe" -B -P scripts\safe_pytest.py -o addopts= -q tests\test_management_workspace.py tests\test_management_composition.py tests\test_management_routing_scope_attestation.py
   ```

   Result: **87 passed**, exit **0**.

2. Full standard population (`safe_pytest` default target `tests`; pyproject
   `addopts="-q"`, no testpaths; 4 network tests deselected by the harness):

   ```
   $env:PYTHONPATH="H:\nexus-wcc-v01"; & "C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe" -B -P scripts\safe_pytest.py -o addopts= -q tests
   ```

   Result: interrupted during collection — **8 collection errors, 4 deselected,
   0 tests ran**, exit **2**. The 8 errors are `ModuleNotFoundError:
   No module named 'loguru._datetime'; 'loguru' is not a package` in
   `test_account_change_review.py`, `test_independent_preformat.py`,
   `test_runtime_log_api.py`, `test_runtime_log_export.py`,
   `test_runtime_log_owner.py`, `test_runtime_log_prefilter.py`,
   `test_runtime_log_query.py`, `test_runtime_log_source.py`.

   Re-run with `--continue-on-collection-errors` to enumerate the rest:

   ```
   ... scripts\safe_pytest.py -o addopts= -q tests --continue-on-collection-errors
   ```

   Result: **10 failed, 5126 passed, 9 skipped, 4 deselected, 8 errors**,
   exit **1** (242.75s).

### All full-population reds are pre-existing at HEAD (proof, not inference)

- The 8 loguru collection errors: caused by `tests/__init__.py` (lines 29–33,
  last touched by the initial commit `4e43b487`, 2025-10-01) injecting a dummy
  non-package `loguru` module via `sys.modules.setdefault`, which then breaks
  `src/nexus/observability/runtime_logs.py` (HEAD, committed 2025-12-04,
  untouched in this working tree) doing private `from loguru._datetime
  import ...` under safe_pytest's importlib mode. All involved files are
  unmodified versus HEAD (`git status --porcelain` empty for each), so the
  errors exist at HEAD identically. This slice touches no Python import path.
- The 10 failures: 7 in `test_management_batch_composition.py`
  (`test_exact_both_parent_projections` × 6, `test_all_94_composed_package_members_and_mirrors_are_closed`)
  and 3 in `test_management_a02_projection.py`
  (`test_only_reviewed_workspace_delta_is_projected` × 3). These pin the exact
  bytes of `src/nexus/management/static/{app.js,index.html,style.css}` against
  `docs/web-control-centre/evidence/{ui-i-composition-v1,a02-integration-v1}/projection.json`.
  Verified directly: HEAD's bytes for all three files (via
  `git show HEAD:src/nexus/management/static/<name>`, CRLF-normalized) already
  mismatch both `merged_sha256` (UI-I) and `projected_sha256` (A02) — so all
  6 projection variants and all 3 A02 variants were red before this slice
  (later UI commits such as `131cbd65` "Requalify E01/E04 disclosure
  counterexamples against HEAD UI bytes" moved the static bytes without
  updating the projection records; `index.html`/`style.css`/batch files are
  untouched in this tree, proving the family red independent of any app.js
  change). This slice's app.js edit therefore changes nothing about their
  status; the new test file is part of the 5126 passed.
- No failure or error in the full-population run involves any file this slice
  changed; the slice's own population (command 1) is fully green.

## Honest limitations

- Browser-level end-to-end was NOT re-run in this slice. The real-browser
  replay belongs to a follow-up; the deterministic pin above covers the
  product-side header construction only (source-level, no network, no browser).
- The harness `scripts/management_workspace_browser.py` injects the header
  client-side behind `if(!h.has('X-Nexus-Routing-Scope-Attestation'))` (lines
  170–171). That guard was deliberately left untouched; now that the product
  sends the header, the injection becomes a no-op for the product-sent
  requests, so a follow-up replay exercises the real product path rather than
  the harness shim.
- The projection-pin reds (`test_management_a02_projection.py`,
  `test_management_batch_composition.py`) and the dummy-loguru collection
  errors are pre-existing HEAD conditions outside this slice's authority;
  they are reported here, not fixed. Refreshing those evidence records or the
  `tests/__init__.py` seam requires separate authorization.
- The full-population run deselects the harness's 4 network tests by design
  (`scripts/safe_pytest.py` NETWORK_TESTS); "full approved population" here
  means the harness-default `tests` target with those deselections.
