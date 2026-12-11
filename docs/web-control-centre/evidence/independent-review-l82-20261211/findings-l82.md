# L82 independent review findings — commit c81249e9 (L80 dynamic-import/exec-eval oracle) (2026-12-11)

Lane L82 (VALIDATE). Independent review of the L80 BUILD landing. Reviewer: single agent
(L82), not a second independent human review. Orchestrator is the SOLE committer: no
commits, no pushes by this lane. Findings are advisory to the orchestrator.

- Commit under review: `c81249e914bfd0f02d825c423b1090e8c341cde9` (parent `fd7838eb`).
- Lane-start pin per receipt: `d115cb6de13f861c4cd3e74f54e9ded3f15b7b93`.
- Suite replay executed in detached worktree `H:\nexus-l82-wt` at the pin (created for
  this review, removed at teardown — see `worktree-teardown-l82.md`).

## Q1 — Oracle strength: SOUND

The committed test `test_module_has_no_dynamic_import_or_code_execution_vectors`
(tests/test_management_topology_preflight.py @ c81249e9) AST-scans the whole module
tree (`ast.walk` over `ast.parse(module source)`) and asserts absence of:

1. `__import__`/`exec`/`eval` as `ast.Call` with `ast.Name` func — **pinned** (probe
   classes 1, 4, 4b, 4c: each detected, including function-nested `eval`).
2. `importlib.import_module` / `importlib.__import__` as `ast.Call` with
   `ast.Attribute` func on `ast.Name` `importlib` — **pinned** (probe classes 2, 2b).
3. Any `import importlib...` statement (`ast.Import` with root name `importlib`) —
   **pinned** (probe class 3: `import importlib.util` detected).
4. Clean ipaddress-only source passes — **confirmed** (probe `clean -> CLEAN`).

Discrimination is genuine, not tautological: the test parses the real module source at
runtime and would fail on any injected vector; the independent in-memory mutation probe
(`mutation-probe-l82.py`, logic byte-identical to the committed test) detected every
claimed class and passed a clean source. Verbatim probe output in
`mutation-probe-output-l82.txt`.

The existing statement-scan test `test_module_imports_are_pinned_to_the_approved_stdlib_set`
is **unmodified**: the diff is a single hunk `@@ -435,4 +435,42 @@` whose only deletion
is the old EOF line `assert imported == {"ipaddress"}` (no trailing newline), re-added
verbatim with a newline; all pre-existing lines are diff context. Test defs 23 -> 24
(+1, unparameterized), consistent with 76 -> 77 collected (parameterized defs explain
the def-count vs collected-count difference).

## Q2 — Coverage honesty: SOUND (with one minor disclosure-completeness advisory, F2)

The receipt's residual-evasion disclosure matches actual coverage for every item it
enumerates: probe confirmed computed-name/getattr indirection (`getattr(builtins,
"__imp"+"ort__")`) and injected compiled code (`builtins.compile` + `builtins.exec`)
are NOT detected — exactly as disclosed. The receipt nowhere claims completeness
("No source-level oracle is complete"; "The module is NOT proven import-free"). No
claim of pinning is overstated for the four enumerated classes.

Exec/eval inclusion is justified as claimed: arbitrary code execution subsumes dynamic
import and I/O, and directly reinforces the module docstring claim ("This module never
inspects a host, runs a process, opens a socket...", lines 9-11 of the module blob).
The `compile` non-pinning rationale is sound: `exec(compile(...))`/`eval(compile(...))`
are caught by the exec/eval Name-call pins.

**F2 (minor, advisory — disclosure enumeration not exhaustive).** Two residual paths
are not explicitly enumerated in receipt §3 / scan-note:
- `builtins.__import__("os")` and `from importlib import import_module` evade the NEW
  oracle but are CAUGHT by the pre-existing ipaddress-only statement oracle (probe:
  imported sets `{builtins, ipaddress}` and `{importlib, ipaddress}`), so the COMBINED
  guarantee holds. Receipt §3 item 3's "also independently caught by the existing
  ipaddress-only pin" acknowledges the combined mechanism, though the from-form is not
  named.
- `__builtins__.__import__("os")` (no import statement needed; `__builtins__` is
  injected into module globals by CPython) is MISSED by BOTH oracles (probe line 18).
  This is a genuine residual, covered in spirit by the receipt's blanket
  "no source-level oracle is complete" statement, but not listed in the enumeration.
  Practical risk is low (such an edit is blatant in diff review), and the receipt's
  operative claim — the four enumerated classes are pinned — remains true. Advisory
  only; no code or receipt change required by this lane.

## Q3 — Commit discipline: SOUND

- Diff scope (`git diff --name-only c81249e9~1 c81249e9`): exactly 5 files — the test
  file, the receipt, and 3 evidence files (`scan-note-l80.md`, `test-diff-l80.txt`,
  `test-output-l80.txt`). No source/module, register, CURRENT-STATUS, ledger or other
  lane files.
- Module blob `scripts/management_topology_preflight.py` =
  `d222271499feb84f7ca225eed410a7a890816416` — **byte-identical at parent `fd7838eb`,
  at the pin `c81249e9`, and at lane-start `d115cb6d`** (verified via `git rev-parse`
  on each). Receipt §5 claim confirmed.
- Test diff numstat +39/−1, matching receipt §5; single disclosed EOF-line deletion,
  append-only edit (Q1). Evidence `test-diff-l80.txt` content matches the actual
  `git diff` verbatim (checked head and tail).
- Register (`docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json`,
  last touched by b6b18a92, predating this commit) and CURRENT-STATUS.md (last touched
  by eec97d6a) are untouched by the commit and clean in the working tree.

## Q4 — Receipt accuracy: SOUND (with one minor wording advisory, F1)

- Pin/custody: receipt §1 claims lane-start HEAD `d115cb6d`, module blob `d2222714...`,
  pre-edit test blob `ecf410df...` — all verified. The pre-edit blob is identical at
  `d115cb6d`, `fd7838eb` (commit parent) and `56c80890` (L78 record), so custody is
  unbroken across the intervening L76/L45c landings.
- Counts: 77 passed (replay, Q5) = 76 pre-existing + 1 new. The 76 baseline carries by
  blob identity: test blob `ecf410df...` at `56c80890` (where L78 recorded 76 passed)
  is unchanged through the commit parent, and the edit adds exactly one unparameterized
  test def.
- Guard lines: receipt's verbatim guard lines match my replay capture exactly (Q5).
- Module-absence observation: independently re-verified with word-boundary matching —
  `__import__`, `importlib`, `exec`, `eval`: **zero matches** at the pin; the module's
  only import statement is `import ipaddress` (line 16). Scan-note discloses the
  word-boundary method.
- Non-claims: all four required non-claims are present in receipt §8 — no H5/H14
  closure (authority-gated, docstring lines 12-14), register untouched / no acceptance
  by inference, single-agent BUILD slice (explicitly "not an independent review"), and
  "module is NOT proven import-free".

**F1 (minor, wording advisory).** Receipt §2 states "Grep of the module for
`__import__`, `importlib`, `exec`, `eval`: zero matches" without restating the
word-boundary qualifier (the scan-note does state it). A naive substring grep for
`eval` hits 5 times in this module (`evaluator`, `Evaluation`, `evaluate_topology`,
`Evaluate`, `evaluation` — all docstring/identifier text, no `eval()` calls). Under the
disclosed word-boundary method the claim is true (re-verified: 0 matches for all four
patterns), and substantively accurate either way (the oracle matches AST Call Name
nodes, so the word "evaluator" could never trigger it). Wording-only; no action
required.

## Q5 — Replay: SOUND

- Worktree: detached `H:\nexus-l82-wt` at full pin
  `c81249e914bfd0f02d825c423b1090e8c341cde9` (verified via `git -C H:\nexus-l82-wt
  rev-parse HEAD` before and after the run; worktree clean at both points).
- Harness (verbatim):
  `$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_topology_preflight.py`
- Result: **77 passed**, exit 0. Zero failures, zero errors, zero skips — zero
  regressions.
- Guard lines verbatim (from `test-output-l82.txt`):
  `Packaged imports: <repo>/src/nexus; offline guard active`
  `Offline guard blocked events: []`
- Environment note: a pytest-asyncio `PytestDeprecationWarning`
  (`asyncio_default_fixture_loop_scope` unset) appears on stderr; it is present
  identically in the L80 evidence capture and is environmental, not a regression.

## Verdict summary

| Q | Subject | Verdict |
|---|---------|---------|
| 1 | Oracle strength / discrimination | **SOUND** |
| 2 | Coverage honesty | **SOUND** (advisory F2: enumeration not exhaustive) |
| 3 | Commit discipline | **SOUND** |
| 4 | Receipt accuracy | **SOUND** (advisory F1: wording qualifier) |
| 5 | Replay at pin | **SOUND** (77 passed, exit 0) |

Advisories F1/F2 are wording/disclosure-completeness notes for the orchestrator; neither
requires a code or receipt change, and neither affects the SOUND verdicts.

## Boundary confirmation (this lane)

Written by L82, exactly:
- `docs/web-control-centre/independent-review-l82-receipt-20261211.md` (this review's receipt)
- `docs/web-control-centre/evidence/independent-review-l82-20261211/` (`findings-l82.md`
  [this file], `test-output-l82.txt`, `mutation-probe-l82.py`, `mutation-probe-output-l82.txt`,
  `worktree-teardown-l82.md`, `credential-scan-l82.txt`)
- Detached worktree `H:\nexus-l82-wt` (created at the pin for the replay, removed at teardown)

Untouched: all source/test/module files, all receipts except L82's own, CURRENT-STATUS,
ledger, register, L73/L81/L83 artifacts, `nexus-preview`/`nexus-state`, any running
container. No commits, no pushes — files left uncommitted for the orchestrator.

## Non-claims

- Single-reviewer review of ONE commit (c81249e9); not a multi-commit or multi-reviewer audit.
- Topology-suite replay only — NOT a full-suite replay (L81's lane).
- No register change; no acceptance by inference; no H5/H14 closure.
- Findings advisory to the orchestrator (sole committer); no merge, deploy or live action.
