"""Independent synthetic recipe controls: no Docker, private artifacts or state."""
import importlib.util
from pathlib import Path

import pytest

SOURCE = Path("G:/NexusQualification/integrate-ux-docker-v1/docs/web-control-centre/evidence/docker95-artifact-v1/replay.py")
spec = importlib.util.spec_from_file_location("recipe_review_only", SOURCE)
recipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)


@pytest.mark.parametrize("kind", ["image", "container"])
def test_exact_missing_response_is_required(kind):
    name = "nexus-independent:synthetic"
    journey = recipe.Journey.__new__(recipe.Journey)
    captured = []
    def call(command, label, accept):
        captured.append(command)
        return 1, b"", f"Error response from daemon: No such {kind}: {name}\n".encode()
    journey.call = call
    journey.absent(kind, name)
    assert captured == [recipe.PREFIX + [kind, "inspect", name, "--format", "{{json .}}"]]


@pytest.mark.parametrize("response", [
    (0, b'{"Id":"existing"}', b""),
    (1, b"[]\n", b"Error response from daemon: No such image: synthetic"),
    (1, b"", b"Cannot connect to the Docker daemon"),
    (1, b"", b"Error response from daemon: No such image: other"),
    (1, b"", b"Error response from daemon: No such image: synthetic\nadditional error"),
])
def test_ambiguous_or_existing_resource_never_means_absence(response):
    journey = recipe.Journey.__new__(recipe.Journey)
    journey.call = lambda *args, **kwargs: response
    with pytest.raises(ValueError, match="freshness_unknown"):
        journey.absent("image", "synthetic")


def test_timeout_is_recorded_and_reraised_without_kill_or_retry():
    import ast
    tree = ast.parse(SOURCE.read_bytes())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Journey")
    method = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "call")
    calls = [n for n in ast.walk(method) if isinstance(n, ast.Call)]
    assert sum(isinstance(n.func, ast.Attribute) and n.func.attr == "Popen" for n in calls) == 1
    assert not any(isinstance(n.func, ast.Attribute) and n.func.attr in ("kill", "terminate") for n in calls)
    assert any(isinstance(n, ast.Raise) and n.exc is None for n in ast.walk(method))


def test_corrected_archive_flags_are_command_local_and_v3_root_is_fresh_family():
    import ast
    tree = ast.parse(SOURCE.read_bytes())
    assignments = [n for n in ast.walk(tree) if isinstance(n, ast.Assign)]
    assignment = next(n for n in assignments if any(isinstance(t, ast.Name) and t.id == "archive" for t in n.targets))
    values = [n.value for n in ast.walk(assignment) if isinstance(n, ast.Constant)]
    assert "core.autocrlf=false" in values and "core.eol=lf" in values
    assert "archive" in values and "src/nexus" in values
    assert str(recipe.LAB).replace("\\", "/").endswith("/docker95-artifact-private-v3")


def test_prepared_public_bindings_match_current_source_and_reconstructed_context():
    import ast
    import json
    from hashlib import sha256
    here = SOURCE.parent
    prepared = json.loads((here / "prepared-inputs.json").read_bytes())
    digest = lambda data: sha256(data).hexdigest()
    assert digest(SOURCE.read_bytes()) == prepared["driver_sha256"]
    for name in ("installed_reader.py", "verify_installed.py"):
        assert digest((here / name).read_bytes()) == prepared["files"][name]
    assert prepared["source"] == recipe.BASE and prepared["base"] == recipe.IMAGE
    assert set(prepared["files"]) == {
        "Dockerfile", "expected.json", "installed_reader.py", "verify_installed.py", recipe.WHEEL.name}
    tree = ast.parse(SOURCE.read_bytes())
    assignment = next(n for n in ast.walk(tree) if isinstance(n, ast.Assign)
                      and any(isinstance(t, ast.Name) and t.id == "recipe" for t in n.targets))
    expression = ast.Expression(assignment.value)
    raw = eval(compile(expression, "<public-recipe-expression>", "eval"),
               {"alias": prepared["alias"], "WHEEL": recipe.WHEEL})
    assert digest(raw) == prepared["files"]["Dockerfile"]
    custody = json.loads((here.parent / "state-recreation-v1/installed-v2-custody.json").read_bytes())
    expected = {"package_sha256": custody["package"], "entries": prepared["old_expected"]["entries"]}
    assert len(expected["package_sha256"]) == 95 and len(expected["entries"]) == 5
    assert digest((json.dumps(expected, sort_keys=True) + "\r\n").encode()) == prepared["files"]["expected.json"]
    report = json.loads((here / "preparation-v3-public.json").read_bytes())
    assert report["status"] == "PASS_PREPARATION_ONLY"
    assert report["build_attempts"] == report["docker_mutations"] == report["management_starts"] == 0
    assert report["reader_containers"] == report["parent_guard_blocked"] == []
