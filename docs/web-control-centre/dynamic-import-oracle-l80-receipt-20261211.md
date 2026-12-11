# L80 receipt — dynamic-import oracle extension (tests-only) (2026-12-11)

Lane L80 (BUILD). Bounded tests-only slice converting independent-review L78 Q2
advisory A into a permanent oracle. Source:
`docs/web-control-centre/independent-review-l78-receipt-20261211.md` (advisory A: the
L75 import-set oracle pins import STATEMENTS only; a dynamic `__import__(...)` or
`importlib.import_module(...)` call would evade it, so the L75 receipt's "any added
import fails this test" is strictly true for import statements only).

Orchestrator is the SOLE committer: **no commits, no pushes** by this lane. Tests-only;
no module edits, no docker, no app runs, no live deployment.

## 1. Pin and custody

- **HEAD pinned at lane start** (`git rev-parse HEAD`):
  `d115cb6de13f861c4cd3e74f54e9ded3f15b7b93`, branch `feature/web-control-centre-v01`.
- **Module blob** `scripts/management_topology_preflight.py` =
  `d222271499feb84f7ca225eed410a7a890816416` — matches the L78 record; working tree
  clean for this file at lane start.
- **Test blob before edit** `tests/test_management_topology_preflight.py` =
  `ecf410df29675612e71eecbeacfa3a8bae5b6ee6` — matches the L78 record.
- Concurrent-lane uncommitted work observed in `git status` (L79's
  `scripts/management_deployment_transaction.py` + its test, `CURRENT-STATUS.md`,
  L69/L73/L45c untracked evidence dirs) — **not read, not touched, not acted on**.

## 2. Module-absence observation (precondition check)

Grep of the module for `__import__`, `importlib`, `exec`, `eval`: **zero matches**.
The module's only import statement is `import ipaddress` (line 16). No dynamic import
or code-execution vectors exist at this pin, so the STOP condition did not trigger and
the extension proceeded. Detail in
`evidence/dynamic-import-oracle-l80-20261211/scan-note-l80.md`.

## 3. What the extended oracle now covers

One appended test, `test_module_has_no_dynamic_import_or_code_execution_vectors`
(appended after the L75 section; the existing statement-scan test
`test_module_imports_are_pinned_to_the_approved_stdlib_set` is **unmodified**), AST-scans
the whole module tree and asserts the ABSENCE of:

1. `__import__` as a call (Name node) — closes advisory A's primary evasion.
2. `importlib.import_module` / `importlib.__import__` calls (Attribute on Name
   `importlib`) — closes advisory A's secondary evasion.
3. Any `import importlib...` statement — pins the entry point for any importlib usage
   (defense-in-depth; also independently caught by the existing ipaddress-only pin).
4. `exec` and `eval` calls (Name nodes) — included because arbitrary code execution is
   the strongest route to I/O or imports that bypass BOTH static review and the
   import-set oracle; the module docstring explicitly claims it never inspects a host
   or runs a process, so pinning exec/eval absence directly reinforces that claim.
   `compile` was NOT pinned: it cannot execute by itself and `exec(compile(...))` is
   covered by the `exec` pin.

**Residual evasion (precise):** the scan does NOT catch computed attribute names
(e.g. `getattr(builtins, "__imp" + "ort__")`), string-built references, injected
compiled code via other builtins, or attribute access to importlib through a non-Name
value. No source-level oracle is complete; the claim is only that these vector classes
are pinned, so any future use is a deliberate, test-visible change.

**Discrimination check:** identical detection logic applied to synthetic sources in an
in-memory replay (approved temp dir) detected every vector class and passed a clean
ipaddress-only source — the test is discriminating, not tautological. Verbatim output
in `scan-note-l80.md`.

## 4. Test results (exact harness, never bare pytest)

Command (verbatim):

```
$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_topology_preflight.py
```

Result: **77 passed** in 0.11s, exit 0 = 76 pre-existing + 1 new. Guard lines verbatim:

```
Packaged imports: <repo>/src/nexus; offline guard active
Offline guard blocked events: []
```

Zero regressions. Captured verbatim in `evidence/dynamic-import-oracle-l80-20261211/test-output-l80.txt`.

## 5. Module-unmodified confirmation

- Module blob hash before edit: `d222271499feb84f7ca225eed410a7a890816416`.
- Module blob hash after edit: `d222271499feb84f7ca225eed410a7a890816416` — identical.
- Test diff: `git diff --stat -- tests/test_management_topology_preflight.py` =
  +39/−1; the single deletion is the old EOF line `assert imported == {"ipaddress"}`
  (no trailing newline), re-added verbatim with the appended section (same pattern as
  the L75 commit). No pre-existing test content changed.
- **Mirror parity: N/A** — this slice touches `tests/` only; no `src/nexus` or `nexus/`
  mirror files were modified, so no parity obligation arises.

## 6. Boundary confirmation

Written/modified by this lane, exactly:
- `tests/test_management_topology_preflight.py` (modified — appended section only)
- `docs/web-control-centre/dynamic-import-oracle-l80-receipt-20261211.md` (this receipt)
- `docs/web-control-centre/evidence/dynamic-import-oracle-l80-20261211/`
  (`test-diff-l80.txt`, `test-output-l80.txt`, `scan-note-l80.md`)

Untouched: L79's two files, CURRENT-STATUS, ledger, register, other lanes' receipts and
evidence dirs, the module itself, all other files. No commits, no pushes — files are
left uncommitted for the orchestrator (sole committer). No docker, no app runs, no
live deployment. Discrimination replay ran on in-memory synthetic sources from a script
in the approved temp dir only.

## 7. Credential scan

- Test-file diff scanned for credential-shaped literals (password/secret/token/api
  key/Bearer/private-key headers): zero hits. The appended code contains no literals
  beyond vector names (`__import__`, `importlib`, `exec`, `eval`) and assertion text.
- Files written by this lane scanned with the same patterns: zero hits.
- No credential literals were read, written or echoed during this lane.

## 8. Non-claims

- No H5/H14 closure: real DNS/traffic qualification and live interoperability remain
  authority-gated (module docstring lines 12–14 unchanged).
- Fixtures-only stance unchanged: the module remains a pure declaration/evaluator;
  this slice adds no host inspection.
- Register untouched; no acceptance by inference; no documentation-index change.
- The module is NOT proven import-free — only that the four vector classes above are
  pinned at this pin; residual evasion (computed names, getattr indirection) remains.
- Single-agent BUILD slice; not an independent review. Independent verification of the
  oracle's discriminating power was done via in-memory replay, not a second reviewer.

## 9. Evidence directory

`docs/web-control-centre/evidence/dynamic-import-oracle-l80-20261211/`:
- `test-diff-l80.txt` — verbatim `git diff` of the test file (+39/−1)
- `test-output-l80.txt` — exact-harness run captured verbatim (77 passed, guard lines)
- `scan-note-l80.md` — module-absence scan citing L78 advisory A, discrimination
  replay output, residual-evasion statement