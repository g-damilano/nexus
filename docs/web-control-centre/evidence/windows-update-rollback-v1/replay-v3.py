"""Version-header oracle amendment and prerequisites over immutable paired driver."""
import ast
import copy
from email import policy
from email.errors import MessageError
from email.parser import BytesParser
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace


SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[4]
V2_SHA = "51e3dec049e27871ae35bac8b7966969dfe60db19833f51256a945c5d67e363b"
NATIVE = Path("G:/NexusQualification/windows-update-rollback-native-prerequisite-v3")


def metadata_version_exact(raw):
    """RFC822 headers only, exactly one Version with exact semantic value."""
    if type(raw) is not bytes:
        return False
    try:
        message = BytesParser(policy=policy.default.clone(raise_on_defect=True)).parsebytes(raw)
        versions = message.get_all("Version", [])
        return (
            not message.defects
            and all(not getattr(value, "defects", ()) for _, value in message.items())
            and len(versions) == 1 and str(versions[0]) == "0.1.0"
        )
    except (MessageError, ValueError, UnicodeError):
        return False


def load():
    path = SCRIPT.with_name("replay-v2.py")
    assert sha256(path.read_bytes()).hexdigest() == V2_SHA
    spec = importlib.util.spec_from_file_location("frozen_custody_v2", path)
    v2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v2)
    _, prior = v2.load()  # Read/verify existing raw3 cache ONLY, never materialize.
    original = (v2.CACHE / "original-driver.py").read_bytes().decode()
    changes = [
        ('HELPERS = ROOT / "docs/web-control-centre/evidence/state-restart-windows-v1"',
         "HELPERS = Path(" + repr(v2.CACHE.as_posix()) + ")"),
        ('assert b"\\nVersion: 0.1.0\\n" in metadata',
         "assert metadata_version_exact(metadata)"),
    ]
    source = original
    for old, new in changes:
        assert source.count(old) == 1
        source = source.replace(old, new)
    before, after = ast.parse(original), ast.parse(source)
    restored = copy.deepcopy(after)
    assignments = [i for i, n in enumerate(before.body) if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "HELPERS" for t in n.targets)]
    assert len(assignments) == 1
    restored.body[assignments[0]] = copy.deepcopy(before.body[assignments[0]])
    old_function = next(n for n in before.body if isinstance(n, ast.FunctionDef) and n.name == "verify_artifact")
    new_function = next(n for n in restored.body if isinstance(n, ast.FunctionDef) and n.name == "verify_artifact")
    version_indices = [i for i, n in enumerate(new_function.body) if isinstance(n, ast.Assert)
                       and isinstance(n.test, ast.Call) and isinstance(n.test.func, ast.Name)
                       and n.test.func.id == "metadata_version_exact"]
    assert len(version_indices) == 1
    index = version_indices[0]
    assert isinstance(old_function.body[index], ast.Assert)
    new_function.body[index] = copy.deepcopy(old_function.body[index])
    assert ast.dump(before, include_attributes=False) == ast.dump(restored, include_attributes=False)
    namespace = {"__name__": "immutable_paired_driver_v3", "__file__": str(SCRIPT),
                 "metadata_version_exact": metadata_version_exact}
    exec(compile(source, str(SCRIPT), "exec"), namespace)
    assert namespace["ROOT"] == ROOT and namespace["SCRIPT"] == SCRIPT
    assert namespace["HELPERS"] == v2.CACHE
    # The actual native reader and every unchanged function retain exact AST.
    original_reader = next(n for n in before.body if isinstance(n, ast.FunctionDef) and n.name == "protected")
    reader = next(n for n in after.body if isinstance(n, ast.FunctionDef) and n.name == "protected")
    assert ast.dump(original_reader, include_attributes=False) == ast.dump(reader, include_attributes=False)
    return namespace, {
        "original_driver_sha256": v2.INPUTS["original-driver.py"][2],
        "v2_wrapper_sha256": V2_SHA, "v2_binding_proof": prior,
        "literal_replacements": 2,
        "only_changed_ast_regions": ["HELPERS_assignment", "verify_artifact_one_version_assert"],
        "whole_other_AST_equal_after_two_node_restore": True,
        "protected_reader_AST_unchanged": True,
        "original13_role_controls_and_all_journey_oracles_unchanged": True,
        "adapted_driver_sha256": sha256(source.encode()).hexdigest(),
        "wrapper_child_commands_and_repository_ROOT_preserved": True,
    }


def no_execution():
    events = []

    def guard(event, args):
        if event in {"subprocess.Popen", "os.system", "os.posix_spawn", "socket.bind",
                     "socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            events.append(event)
            raise RuntimeError("prerequisite forbids processes and transport")

    sys.addaudithook(guard)
    return events


def metadata_controls():
    events = no_execution()
    _, proof = load()
    cases = [
        ("LF_header", b"Name: nexus-router\nVersion: 0.1.0\n\nbody", True),
        ("CRLF_header", b"Name: nexus-router\r\nVersion: 0.1.0\r\n\r\nbody", True),
        ("wrong_version", b"Version: 0.2.0\n\n", False),
        ("duplicate_same_version", b"Version: 0.1.0\nVersion: 0.1.0\n\n", False),
        ("duplicate_other_version", b"Version: 0.1.0\nVersion: 9.0.0\n\n", False),
        ("missing_version", b"Name: nexus-router\n\nbody", False),
        ("body_only_version", b"Name: nexus-router\n\nVersion: 0.1.0\n", False),
        ("folded_garbage", b"Version: 0.1.0\r\n garbage\r\n\r\n", False),
        ("trailing_injected_header", b"Name: nexus\nVersion: 0.1.0\nX: a\nVersion: 0.1.0\n\n", False),
        ("trailing_body_cannot_override_wrong_header", b"Version: 9.0.0\n\nVersion: 0.1.0\n", False),
        ("trailing_value_whitespace", b"Version: 0.1.0 \n\n", False),
        ("malformed_header_defect", b"Version: 0.1.0\nnot-a-header\n\n", False),
        ("folded_split_version", b"Version: 0.1.\n 0\n\n", False),
        ("body_is_not_an_extra_header", b"Version: 0.1.0\n\nVersion: 9.0.0\n", True),
    ]
    rows = []
    for name, raw, expected in cases:
        actual = metadata_version_exact(raw)
        rows.append({"name": name, "expected": expected, "actual": actual})
        assert actual is expected
    assert not events
    return {"status": "PASS_SCOPED", "count": len(rows), "controls": rows,
            "process_network_events": events, "proof": proof,
            "unchanged_role13": "CARRIED_controls-v2.json_not_rerun"}


def projection_controls():
    """Test the exact SDDL assertion slice without changing any real ACE."""
    # load() has already verified the immutable raw source in each entry.
    raw = Path("G:/NexusQualification/windows-update-rollback-inputs-v2/original-driver.py").read_bytes()
    tree = ast.parse(raw)
    reader = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "protected")
    block = next(n for n in reader.body if isinstance(n, ast.Try))
    index = next(i for i, n in enumerate(block.body) if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == "sddl" for t in n.targets))
    body = copy.deepcopy(block.body[index:])
    arguments = ast.arguments(posonlyargs=[], args=[
        ast.arg(arg="descriptor_text"), ast.arg(arg="sid_text"), ast.arg(arg="directory")
    ], kwonlyargs=[], kw_defaults=[], defaults=[])
    function = ast.FunctionDef(name="projection", args=arguments, body=body, decorator_list=[],
                               returns=None, type_comment=None, type_params=[])
    module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))
    namespace = {"re": re}
    exec(compile(module, "<immutable protected SDDL assertion slice>", "exec"), namespace)
    sid = "S-1-5-21-1-2-3-4"  # Synthetic, not an observed owner.
    file_acl = f"O:{sid}D:P(A;;FA;;;SY)(A;;FA;;;{sid})"
    directory_acl = f"O:{sid}D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;{sid})"
    cases = [
        ("exact_file", file_acl, False, True),
        ("exact_directory", directory_acl, True, True),
        ("wider_extra_ACE", file_acl + "(A;;FA;;;WD)", False, False),
        ("unprotected", file_acl.replace("D:P(", "D:("), False, False),
        ("wrong_owner", file_acl.replace(f"O:{sid}", "O:SY"), False, False),
        ("wrong_rights", file_acl.replace("FA", "FR"), False, False),
        ("wrong_inheritance", directory_acl, False, False),
        ("duplicate_ACE", file_acl + "(A;;FA;;;SY)", False, False),
    ]
    rows = []
    for name, text, directory, expected in cases:
        try:
            actual = namespace["projection"](SimpleNamespace(value=text), SimpleNamespace(value=sid), directory)
        except AssertionError:
            actual = False
        rows.append({"name": name, "expected": expected, "actual": actual})
        assert actual is expected
    return {"count": len(rows), "controls": rows,
            "exact_original_AST_statement_slice": True,
            "actual_files_or_ACEs_changed_by_negative_controls": False}


def native_prerequisite():
    ns, proof = load()
    NATIVE.mkdir(exist_ok=False)
    protocol = sys.stdout
    private = (NATIVE / "stdout-private.txt").open("w", encoding="utf-8")
    sys.stdout = private  # Before any installed Nexus/Loguru import.
    facts = {"status": "FAIL", "phase": "fresh_environment", "proof": proof,
             "server_children": 0, "state_preparations": 0, "keys_tokens_or_backups": 0}
    events = no_execution()
    try:
        ns["environment"](NATIVE)
        facts["phase"] = "installed_bootstrap_import"
        import nexus
        from nexus.management import bootstrap
        expected = ns["target"]("A").resolve()
        assert Path(nexus.__file__).resolve() == expected / "nexus/__init__.py"
        assert Path(bootstrap.__file__).resolve() == expected / "nexus/management/bootstrap.py"
        assert sha256(Path(bootstrap.__file__).read_bytes()).hexdigest() == (
            "c35e94b753088ae8dff989980322b14738361c477ac767c13c0d1617bfc26465")
        assert all(Path(m.__file__).resolve().is_relative_to(expected)
                   for name, m in tuple(sys.modules.items())
                   if (name == "nexus" or name.startswith("nexus.")) and getattr(m, "__file__", None))
        facts["installed_A_bootstrap_ownership_and_hash"] = True
        facts["phase"] = "projection_controls"
        facts["projection"] = projection_controls()
        facts["phase"] = "protect_nonsecret_fixture_directory"
        directory = NATIVE / "nonsecret-fixture"
        directory.mkdir(exist_ok=False)
        bootstrap._private_permissions(directory, directory=True)
        facts["phase"] = "read_directory_owner_and_DACL"
        facts["directory_protection"] = ns["protected"](directory, True)
        facts["phase"] = "write_nonsecret_fixture_file"
        path = directory / "fixture.txt"
        content = b"NONSECRET native permission-reader prerequisite\n"
        bootstrap.private_write(path, content, create_only=True)
        facts["phase"] = "read_file_owner_and_DACL"
        facts["file_protection"] = ns["protected"](path)
        facts["file_exact_nonsecret_readback"] = path.read_bytes() == content
        assert facts["file_exact_nonsecret_readback"] and not events
        facts["status"] = "PASS_SCOPED"
        facts["phase"] = "complete"
    except Exception as error:
        facts["exception_class"] = type(error).__name__
        facts["NOT_RUN_suffix"] = True
    finally:
        facts["process_network_events"] = events
        facts["actual_owner_SID_or_SDDL_published"] = False
        private.flush()
        (NATIVE / "public-results.json").write_text(json.dumps(facts, indent=2) + "\n")
        protocol.write(json.dumps(facts, indent=2) + "\n")
        protocol.flush()
    return 0 if facts["status"] == "PASS_SCOPED" else 1


def main():
    if sys.argv[1:] == ["--metadata-controls"]:
        print(json.dumps(metadata_controls(), indent=2))
        return 0
    if sys.argv[1:] == ["--native-prerequisite"]:
        return native_prerequisite()
    ns, _ = load()
    return ns["main"]()


if __name__ == "__main__":
    raise SystemExit(main())
