# L82 receipt — independent review of c81249e9 (L80 dynamic-import/exec-eval oracle) (2026-12-11)

Lane L82 (VALIDATE). Independent review of the L80 BUILD landing
`c81249e914bfd0f02d825c423b1090e8c341cde9` (parent `fd7838eb`), converting L78 Q2
advisory A into a permanent oracle in tests/test_management_topology_preflight.py.

Orchestrator is the SOLE committer: **no commits, no pushes** by this lane. No docker,
no nexus-preview/nexus-state access, no container touched. Concurrent lanes L73/L81/L83
left alone; suite replay ran in a dedicated detached worktree at the pin, removed at
teardown. Findings are advisory to the orchestrator.

## 1. Verdicts

| Q | Subject | Verdict |
|---|---------|---------|
| 1 | Oracle strength / discrimination | **SOUND** |
| 2 | Coverage honesty | **SOUND** (advisory F2) |
| 3 | Commit discipline | **SOUND** |
| 4 | Receipt accuracy | **SOUND** (advisory F1) |
| 5 | Replay at pin | **SOUND** — 77 passed, exit 0 |

Full reasoning in
`docs/web-control-centre/evidence/independent-review-l82-20261211/findings-l82.md`.

## 2. Q1 — Oracle strength (SOUND)

All four claimed vector classes are genuinely pinned by
`test_module_has_no_dynamic_import_or_code_execution_vectors` (whole-tree `ast.walk`):
(1) `__import__`/`exec`/`eval` Name calls; (2) `importlib.import_module` /
`importlib.__import__` Attribute calls on Name `importlib`; (3) `import importlib...`
statements (root-name match, so `import importlib.util` too); (4) clean ipaddress-only
source passes. An independent in-memory mutation probe with logic byte-identical to the
committed test detected every class (including a function-nested `eval`) and passed the
clean source — discrimination is real, not tautological
(`mutation-probe-l82.py` / `mutation-probe-output-l82.txt`). The existing
statement-scan test `test_module_imports_are_pinned_to_the_approved_stdlib_set` is
unmodified: single diff hunk `@@ -435,4 +435,42 @@`, only the EOF line deleted and
re-added with a newline; test defs 23 -> 24 (+1 unparameterized), consistent with
76 -> 77 collected.

## 3. Q2 — Coverage honesty (SOUND, advisory F2)

The residual-evasion disclosure matches actual coverage for every enumerated item: the
probe confirmed getattr/computed-name indirection and injected compiled code are NOT
detected, exactly as disclosed. No completeness is claimed anywhere ("No source-level
oracle is complete"; "module is NOT proven import-free"). Exec/eval inclusion is
justified as claimed — arbitrary code execution subsumes dynamic import/I/O and
reinforces the module docstring's never-inspects-host/never-runs-process claim
(module blob lines 9-11); the `compile` non-pinning rationale is sound because
`exec(compile(...))`/`eval(compile(...))` trip the exec/eval pins.

**F2 (minor, advisory):** the enumeration is not exhaustive. `builtins.__import__(...)`
and `from importlib import import_module` evade the new oracle but are caught by the
pre-existing ipaddress-only statement oracle (combined guarantee holds — probe-verified).
`__builtins__.__import__(...)` is missed by BOTH oracles (no import statement needed);
it is covered in spirit by the blanket non-completeness statement but not listed. Low
practical risk (blatant in diff review); no change required.

## 4. Q3 — Commit discipline (SOUND)

- Diff scope exactly 5 files: test file +39/−1, receipt +132, three evidence files
  (`scan-note-l80.md` +41, `test-diff-l80.txt`, `test-output-l80.txt`). No source,
  register, CURRENT-STATUS, ledger or other-lane files.
- **Module blob verification:** `scripts/management_topology_preflight.py` =
  `d222271499feb84f7ca225eed410a7a890816416` — byte-identical at parent `fd7838eb`, at
  the pin `c81249e9`, and at lane-start `d115cb6d` (`git rev-parse` on each; size
  17766). Module NOT modified by the commit.
- Append-only test edit with the single disclosed EOF-line deletion (Q1). Evidence
  `test-diff-l80.txt` matches the actual `git diff` verbatim.
- Register (last touched b6b18a92) and CURRENT-STATUS.md (last touched eec97d6a) are
  untouched by the commit and clean in the working tree.

## 5. Q4 — Receipt accuracy (SOUND, advisory F1)

Pin/custody claims verified: lane-start `d115cb6d`, module blob `d2222714...`, pre-edit
test blob `ecf410df...` — the pre-edit blob is identical at `56c80890`, `d115cb6d` and
`fd7838eb`, so custody is unbroken across intervening landings. Counts: 77 = 76+1 —
replay collected 77 at the pin; the 76 baseline carries by blob identity (test blob
unchanged from `56c80890`, where L78 recorded 76 passed) plus exactly one new
unparameterized def. Guard lines match my capture verbatim. Module-absence observation
re-verified independently: word-boundary grep for `__import__`/`importlib`/`exec`/`eval`
= zero matches; only import statement is `import ipaddress` (line 16). All four required
non-claims present in receipt §8 (no H5/H14 closure; register untouched / no acceptance
by inference; single-agent BUILD, "not an independent review"; module NOT proven
import-free).

**F1 (minor, wording advisory):** receipt §2's "zero matches" omits the word-boundary
qualifier stated in the scan note; a naive substring grep for `eval` hits 5 times in
docstring/identifier text (`evaluator`, `Evaluation`, `evaluate_topology`, `Evaluate`,
`evaluation` — no `eval()` calls). True under the disclosed method and substantively
accurate (the oracle matches AST Call Name nodes, never prose). Wording-only.

## 6. Q5 — Replay at the pin (SOUND)

Worktree: detached `H:\nexus-l82-wt` at `c81249e914bfd0f02d825c423b1090e8c341cde9`
(HEAD verified before and after; `git status --porcelain` empty at teardown).

Harness (verbatim):

```
$env:PYTHONIOENCODING='utf-8'; & J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_management_topology_preflight.py
```

Result: **77 passed**, exit 0. Zero failures/errors/skips — zero regressions.
Guard lines verbatim (captured in `test-output-l82.txt`):

```
Packaged imports: <repo>/src/nexus; offline guard active
Offline guard blocked events: []
```

Environment note: a pytest-asyncio `PytestDeprecationWarning`
(`asyncio_default_fixture_loop_scope` unset) appears on stderr; it is present
identically in L80's evidence capture — environmental, not a regression.

## 7. Boundary confirmation (this lane)

Written, exactly:
- `docs/web-control-centre/independent-review-l82-receipt-20261211.md` (this receipt)
- `docs/web-control-centre/evidence/independent-review-l82-20261211/`:
  `findings-l82.md`, `test-output-l82.txt`, `mutation-probe-l82.py`,
  `mutation-probe-output-l82.txt`, `worktree-teardown-l82.md`, `credential-scan-l82.txt`
- Detached worktree `H:\nexus-l82-wt` (created at the pin, removed at teardown — record
  in `worktree-teardown-l82.md`)

Untouched: all source/test/module files, receipts other than this one, CURRENT-STATUS,
ledger, register, L73/L81/L83 artifacts, nexus-preview/nexus-state, any running
container. No commits, no pushes — all files left uncommitted for the orchestrator.

## 8. Credential scan

All files written by this lane (this receipt + the six evidence files, including the
scan record itself) scanned for credential-shaped literals (assignment-form
password/secret/token/api-key patterns, Bearer tokens, private-key headers,
AWS/GitHub/OpenAI/JWT value shapes): zero hits — see `credential-scan-l82.txt`. Two
earlier scan passes reported hits that were report-format artifacts (this record's own
label text — a pattern name adjacent to a colon — containing no credential value);
labels were renamed and the final pass is self-consistent against on-disk contents.
The only literals in this lane's files are vector names (`__import__`, `importlib`,
`exec`, `eval`) and assertion text. No credential literals were read, written or echoed
during this lane.

## 9. Non-claims

- Single-reviewer review of ONE commit (c81249e9); not a multi-commit audit and not a
  second human review.
- Topology-suite replay only — NOT a full-suite replay (L81's lane).
- No register change; no acceptance by inference; no H5/H14 closure; no documentation-index
  change.
- Findings advisory to the orchestrator (sole committer); no merge, deploy or live action.
- The module remains NOT proven import-free; residual evasion (including the F2
  `__builtins__` path) remains open by design.

## 10. Evidence directory

`docs/web-control-centre/evidence/independent-review-l82-20261211/`:
- `findings-l82.md` — per-question analysis, evidence references, verdict summary
- `test-output-l82.txt` — exact-harness replay capture at the pin (77 passed, exit 0, guard lines)
- `mutation-probe-l82.py` — independent mutation probe (logic byte-identical to the committed test)
- `mutation-probe-output-l82.txt` — probe output verbatim (4 classes detected; clean passes; residual paths mapped)
- `worktree-teardown-l82.md` — worktree create/use/removal record
- `credential-scan-l82.txt` — credential scan of this lane's files
