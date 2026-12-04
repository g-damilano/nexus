"""Routine native-fixture namespace locator correction over frozen v3."""
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import sys


SCRIPT = Path(__file__).resolve()
V3_SHA = "22aa98c2b56a7cb50d9dcee9c27b61f9b70d36c0ca52a8821a6043d60622066f"
INITIALIZE = '''    source, _ = ns["adapted_source"]()
    helper_namespace = dict(ns, __name__="reused_restart_helpers", __file__=str(SCRIPT))
    exec(compile(source, str(SCRIPT), "exec"), helper_namespace)
    helper_namespace.update(
        SCRIPT=SCRIPT, TARGET=ns["target"]("A"),
        SERVER_SHA=ns["artifact"]("A")["server"], ROLE="A")
    assert callable(helper_namespace["environment"])
    assert helper_namespace["SCRIPT"] == SCRIPT
    assert helper_namespace["ROOT"] == ROOT
    assert helper_namespace["TARGET"] == ns["target"]("A")
    assert helper_namespace["SERVER_SHA"] == ns["artifact"]("A")["server"]
    assert helper_namespace["ROLE"] == "A"
    assert callable(ns["protected"])
'''


def load():
    path = SCRIPT.with_name("replay-v3.py")
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == V3_SHA
    original = raw.decode()
    changes = [
        ('NATIVE = Path("G:/NexusQualification/windows-update-rollback-native-prerequisite-v3")',
         'NATIVE = Path("G:/NexusQualification/windows-update-rollback-native-prerequisite-v4")'),
        ('    ns, proof = load()\n    NATIVE.mkdir(exist_ok=False)\n',
         '    ns, proof = load()\n' + INITIALIZE + '    NATIVE.mkdir(exist_ok=False)\n'),
        ('        ns["environment"](NATIVE)\n',
         '        helper_namespace["environment"](NATIVE)\n'),
    ]
    source = original
    for old, new in changes:
        assert source.count(old) == 1
        source = source.replace(old, new)
    before, after = ast.parse(original), ast.parse(source)
    restored = copy.deepcopy(after)
    index = next(i for i, n in enumerate(before.body) if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == "NATIVE" for t in n.targets))
    restored.body[index] = copy.deepcopy(before.body[index])
    old_function = next(n for n in before.body if isinstance(n, ast.FunctionDef) and n.name == "native_prerequisite")
    new_function = next(n for n in restored.body if isinstance(n, ast.FunctionDef) and n.name == "native_prerequisite")
    inserted = ast.parse("def fixture():\n" + INITIALIZE).body[0].body
    assert [ast.dump(n, include_attributes=False) for n in new_function.body[1:1 + len(inserted)]] == [
        ast.dump(n, include_attributes=False) for n in inserted]
    del new_function.body[1:1 + len(inserted)]
    old_try = next(n for n in old_function.body if isinstance(n, ast.Try))
    new_try = next(n for n in new_function.body if isinstance(n, ast.Try))
    expected_call = ast.parse('helper_namespace["environment"](NATIVE)').body[0]
    assert ast.dump(new_try.body[0], include_attributes=False) == ast.dump(expected_call, include_attributes=False)
    new_try.body[0] = copy.deepcopy(old_try.body[0])
    assert ast.dump(before, include_attributes=False) == ast.dump(restored, include_attributes=False)
    namespace = {"__name__": "frozen_v3_with_native_locator", "__file__": str(SCRIPT)}
    exec(compile(source, str(SCRIPT), "exec"), namespace)
    assert namespace["SCRIPT"] == SCRIPT
    return namespace, {
        "v3_source_sha256": V3_SHA, "literal_replacements": 3,
        "only_changed_regions": [
            "native_fixture_directory_binding",
            "native_prerequisite_pre_mkdir_helper_namespace_initialization",
            "one_environment_helper_namespace_locator"
        ],
        "whole_other_AST_equal_after_exact_node_restore": True,
        "metadata_role_guard_native_reader_projection_and_journey_oracles_unchanged": True,
        "adapted_v3_sha256": sha256(source.encode()).hexdigest(),
        "initialization_before_native_mkdir_and_installed_import": True,
        "wrapper_child_command_binding_preserved": True,
    }


def main():
    namespace, proof = load()
    if sys.argv[1:] == ["--binding-proof"]:
        print(json.dumps(proof, indent=2))
        return 0
    return namespace["main"]()


if __name__ == "__main__":
    raise SystemExit(main())
