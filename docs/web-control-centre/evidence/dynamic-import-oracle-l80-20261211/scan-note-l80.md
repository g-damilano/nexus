# L80 scan note — module dynamic-vector observation (2026-12-11)

Converts L78 Q2 advisory A (docs/web-control-centre/independent-review-l78-receipt-20261211.md):
the L75 import-set oracle pins import STATEMENTS only; a dynamic `__import__(...)` or
`importlib.import_module(...)` call would evade it.

## Module-absence observation at pin d115cb6de13f861c4cd3e74f54e9ded3f15b7b93

- Module blob `scripts/management_topology_preflight.py` =
  `d222271499feb84f7ca225eed410a7a890816416` (matches L78 record; working tree clean
  for this file at lane start).
- Grep of the module for `__import__`, `importlib`, `exec`, `eval` (word boundaries):
  **zero matches**. The module's only import is `import ipaddress` (line 16).
- No dynamic import or code-execution vectors exist at this pin; the new oracle test
  therefore passes at the pin and will flag any future addition as a deliberate change.

## Discrimination check (in-memory, approved temp dir)

Script `l80-discrimination.py` applied the identical detection logic to synthetic
sources; results verbatim:

```
clean -> CLEAN
dunder_import -> ['call to __import__ (line 2)']
importlib_stmt -> ['import importlib (line 2)']
importlib_call -> ['import importlib (line 2)', 'importlib.import_module call (line 3)']
nested_def -> ['call to eval (line 3)']
exec -> ['call to exec (line 2)']
```

Each vector class is detected; a clean ipaddress-only source passes. The oracle is not
tautological.

## Residual evasion (no oracle is complete)

The scan pins four vector classes: `__import__`/`exec`/`eval` as Name calls,
`importlib.import_module`/`importlib.__import__` attribute calls, and any `importlib`
import statement. It does NOT catch: computed attribute names (`getattr(builtins, ...)`),
string-built identifiers, injected compiled code through other builtins, or a
dynamically constructed module object. Source-level AST oracles cannot prove
import-freedom in general; they pin the vector classes so any change is test-visible.