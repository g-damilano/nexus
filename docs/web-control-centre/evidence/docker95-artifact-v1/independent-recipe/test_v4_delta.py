"""Pure v4 custody/pull-policy controls; no Journey constructor or child calls."""
import ast
from pathlib import Path
from types import SimpleNamespace

import pytest

SOURCE = Path("G:/NexusQualification/integrate-ux-docker-v1/docs/web-control-centre/evidence/docker95-artifact-v1/replay.py")


def method(name):
    tree = ast.parse(SOURCE.read_bytes())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Journey")
    return next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == name)


def test_log_sinks_are_distinct_fresh_and_refuse_reuse(tmp_path):
    init = method("__init__")
    assignment = next(n for n in init.body if isinstance(n, ast.Assign)
                      and any(isinstance(t, ast.Attribute) and t.attr == "logs" for t in n.targets))
    create = next(n for n in init.body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
                  and isinstance(n.value.func, ast.Attribute) and n.value.func.attr == "mkdir")
    block = ast.Module(body=[assignment, create], type_ignores=[])
    code = compile(block, "<reviewed-log-initialization>", "exec")
    sinks = []
    for mode in ("--prepare", "--run-reviewed-build"):
        obj = SimpleNamespace()
        scope = {"self": obj, "LAB": tmp_path, "sys": SimpleNamespace(argv=["replay.py", mode])}
        exec(code, scope)
        sinks.append(obj.logs)
        evidence = obj.logs / "001-endpoint.stdout-private"
        evidence.write_bytes(b"retained")
        with pytest.raises(FileExistsError):
            exec(code, scope)
        assert evidence.read_bytes() == b"retained"
    assert sinks == [tmp_path / "preparation-logs", tmp_path / "actual-logs"]


def test_every_call_prefix_uses_mode_log_sink_and_child_cwd_remains_lab():
    node = method("call")
    prefix = next(n for n in node.body if isinstance(n, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == "prefix" for t in n.targets))
    assert ast.unparse(prefix.value).startswith("self.logs /")
    popen = next(n for n in ast.walk(node) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and n.func.attr == "Popen")
    assert ast.unparse(next(k.value for k in popen.keywords if k.arg == "cwd")) == "str(LAB)"


def test_reader_explicitly_disables_pull_and_attempt_remains_single_use():
    node = method("reader")
    create = next(n for n in ast.walk(node) if isinstance(n, ast.List)
                  and len(n.elts) > 1 and isinstance(n.elts[0], ast.Constant)
                  and n.elts[0].value == "container"
                  and isinstance(n.elts[1], ast.Constant) and n.elts[1].value == "create")
    assert [n.value for n in create.elts[:4]] == ["container", "create", "--pull", "never"]
    run = method("run")
    assert "attempt_consumed" in ast.unparse(run.body[0])
    assert "driver_changed" in ast.unparse(run)
    assert ast.unparse(run).count("'offline-build'") == 1


def test_actual_second_allowance_refuses_before_any_child_or_private_read(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("v4_review_no_main", SOURCE)
    recipe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(recipe)
    recipe.LAB = tmp_path
    (tmp_path / "attempt.json").write_text('{"synthetic":"consumed"}')
    obj = recipe.Journey.__new__(recipe.Journey)
    obj.host = lambda: pytest.fail("must not call host")
    obj.docker = lambda *args: pytest.fail("must not call Docker")
    with pytest.raises(ValueError, match="attempt_consumed"):
        obj.run()


def test_frozen_v4_public_hash_bindings():
    import json
    from hashlib import sha256
    digest = lambda raw: sha256(raw).hexdigest()
    here = SOURCE.parent
    prepared_raw = (here / "prepared-v4-inputs.json").read_bytes()
    assert digest(prepared_raw) == "9834c33916e1ed32b454f5470feea3286513dfba8c0c028a2c81f8584f629cec"
    prepared = json.loads(prepared_raw)
    assert digest(SOURCE.read_bytes()) == prepared["driver_sha256"] == "b627b31ab70eeee2f168d9829ae4321eec9a346456f5c33f35715dab4d3e8fa4"
    for name in ("installed_reader.py", "verify_installed.py"):
        assert digest((here / name).read_bytes()) == prepared["files"][name]
    assert digest((here / "replay-preparation-v3.py").read_bytes()) == "3e5b177ded5cfeefd74cb07c8d2d4b1b48b98eb3999ddb274286d4ed986bb33b"
    prior = json.loads((here / "prepared-inputs.json").read_bytes())
    assert prepared["old_expected"] == prior["old_expected"]
    assert prepared["source"] == prior["source"] and prepared["base"] == prior["base"]
    assert {k: v for k, v in prepared["files"].items() if k != "Dockerfile"} == {
        k: v for k, v in prior["files"].items() if k != "Dockerfile"}
    assignment = next(n for n in ast.walk(ast.parse(SOURCE.read_bytes())) if isinstance(n, ast.Assign)
                      and any(isinstance(t, ast.Name) and t.id == "recipe" for t in n.targets))
    raw = eval(compile(ast.Expression(assignment.value), "<reviewed-recipe>", "eval"),
               {"alias": prepared["alias"], "WHEEL": Path("nexus_router-0.1.0-py3-none-any.whl")})
    assert digest(raw) == prepared["files"]["Dockerfile"]
    report = json.loads((here / "preparation-v4-public.json").read_bytes())
    assert report["status"] == "PASS_PREPARATION_ONLY" and report["package_count"] == 95
    assert report["build_attempts"] == report["docker_mutations"] == report["management_starts"] == 0
    assert report["reader_containers"] == report["parent_guard_blocked"] == []
