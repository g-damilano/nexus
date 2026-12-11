"""L82 independent mutation probe — verification of the L80 dynamic-import/exec-eval
oracle at pin c81249e9 (2026-12-11). Independent-review lane L82 (VALIDATE).

Method: apply detection logic byte-identical to the committed test
`test_module_has_no_dynamic_import_or_code_execution_vectors`
(tests/test_management_topology_preflight.py @ c81249e9) to synthetic in-memory
sources, and verify:
  (a) each of the four claimed vector classes is detected (discrimination, not
      tautology);
  (b) a clean ipaddress-only source passes;
  (c) the receipt's residual-evasion disclosure matches actual coverage, including
      two paths the disclosure does not explicitly enumerate
      (builtins/`__builtins__` attribute calls; `from importlib import ...`).
For (c) the pre-existing statement oracle (unmodified at this pin) is also applied,
to check the COMBINED guarantee (new oracle + existing ipaddress-only pin).

In-memory only: no repo module is imported, no repo file is read or written, no
network, no subprocess. Synthetic sources below contain vector-name literals only;
no credential-shaped content.
"""
import ast


def detect(source):
    """Detection logic byte-identical to the committed L80 test (c81249e9)."""
    tree = ast.parse(source)
    offenders = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] == "importlib":
                    offenders.append(f"import {alias.name} (line {node.lineno})")
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name) and func.id in {"__import__", "exec", "eval"}:
                offenders.append(f"call to {func.id} (line {node.lineno})")
            elif (isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name)
                    and func.value.id == "importlib"
                    and func.attr in {"import_module", "__import__"}):
                offenders.append(f"importlib.{func.attr} call (line {node.lineno})")
    return offenders


def existing_oracle_imported_set(source):
    """The pre-existing statement-scan oracle (test_module_imports_are_pinned_to_the_
    approved_stdlib_set, unmodified at this pin): collects top-level module names;
    the test asserts this set == {"ipaddress"}."""
    imported = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module, "unexpected relative import"
            imported.add(node.module.split(".")[0])
    return imported


CASES = {
    # --- claimed vector classes: each MUST be detected by the new oracle ---
    "clean": 'import ipaddress\n',
    "class1_dunder_import_name_call": 'import ipaddress\n__import__("os")\n',
    "class2_importlib_import_module_attr_call": 'import ipaddress\nimport importlib\nimportlib.import_module("os")\n',
    "class2b_importlib_dunder_attr_call": 'import ipaddress\nimport importlib\nimportlib.__import__("os")\n',
    "class3_import_importlib_stmt": 'import ipaddress\nimport importlib.util\n',
    "class4_exec_name_call": 'import ipaddress\nexec("x = 1")\n',
    "class4b_eval_name_call": 'import ipaddress\nx = eval("1 + 1")\n',
    "class4c_nested_function_eval": 'import ipaddress\ndef f():\n    return eval("1 + 1")\n',
    # --- disclosed residual paths: expected NOT detected by the new oracle ---
    "disclosed_getattr_indirection": 'import ipaddress\nimport builtins\nf = getattr(builtins, "__imp" + "ort__")\nf("os")\n',
    "disclosed_injected_compiled_code": 'import ipaddress\nimport builtins\nc = builtins.compile("import os", "<s>", "exec")\nbuiltins.exec(c)\n',
    # --- NOT explicitly enumerated in the disclosure (L82 finding F2) ---
    "unenumerated_builtins_attr_call": 'import ipaddress\nimport builtins\nbuiltins.__import__("os")\n',
    "unenumerated_dunder_builtins_attr_call": 'import ipaddress\n__builtins__.__import__("os")\n',
    "unenumerated_from_importlib": 'import ipaddress\nfrom importlib import import_module\nimport_module("os")\n',
}

print("== new-oracle detection (logic identical to committed test) ==")
for name, src in CASES.items():
    off = detect(src)
    print(f"{name} -> {'CLEAN' if not off else str(off)}")

print()
print("== combined-coverage check: existing statement oracle (unmodified) ==")
for name in ("unenumerated_builtins_attr_call",
             "unenumerated_dunder_builtins_attr_call",
             "unenumerated_from_importlib"):
    imp = existing_oracle_imported_set(CASES[name])
    caught = imp != {"ipaddress"}
    print(f"{name}: imported set {sorted(imp)} -> "
          f"{'CAUGHT by existing oracle' if caught else 'MISSED by both oracles'}")
