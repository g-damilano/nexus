"""One offline wheel/caller seam, reusing the canonical guarded launcher."""
from pathlib import Path
from hashlib import sha256
import argparse
import configparser
import importlib.util
import json
import os
import subprocess
import sys
import tomllib
from zipfile import ZipFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root, out = args.source.resolve(), args.output.resolve()
    candidate = "53fcfea39a4953cbf98b43292bbf8376eb63a45a"
    parent = "0353059a00f8988bafe689def971bca686988673"
    assert not out.is_relative_to(root)
    out.mkdir(exist_ok=False)
    git = ["git", "-c", "safe.directory=" + root.as_posix(),
           "-c", "core.commitGraph=false", "-C", str(root)]

    def read(commit, name):
        return subprocess.check_output(git + ["show", commit + ":" + name])

    def names(commit):
        return subprocess.check_output(
            git + ["ls-tree", "-r", "--name-only", commit, "--", "src/nexus/"]
        ).decode().splitlines()

    paths = names(candidate)
    assert len(paths) == 94 and paths == names(parent)
    changed = [p for p in paths if read(candidate, p) != read(parent, p)]
    assert changed == ["src/nexus/management/server.py"]
    source, artifacts, target = (out / name for name in ("source", "artifacts", "target"))
    for directory in (source, artifacts, target):
        directory.mkdir()
    expected = {}
    for name in paths + ["pyproject.toml", "README.md"]:
        raw = read(candidate, name)
        destination = source / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)
        if name.startswith("src/nexus/"):
            expected[name.removeprefix("src/")] = sha256(raw).hexdigest()
    assert expected["nexus/management/server.py"] == (
        "a57acde5d997a4b3bc4fbc7e25d9b68176c54266f6d5cdc1f0e28cb11627abee")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
               PYTHONPATH="G:/NexusQualification/ux-runtime/venv/Lib/site-packages")
    build = [sys.executable, "-B", "-P", "-c",
             "import setuptools.build_meta as b; b.build_wheel(" + repr(str(artifacts)) + ")"]
    with (out / "build.txt").open("wb") as log:
        subprocess.run(build, cwd=source, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    wheels = list(artifacts.glob("*.whl"))
    assert len(wheels) == 1
    wheel = wheels[0]
    install = [sys.executable, "-B", "-P", "-m", "pip", "install",
               "--no-index", "--no-deps", "--no-compile", "--no-cache-dir",
               "--target", str(target), str(wheel)]
    with (out / "install.txt").open("wb") as log:
        subprocess.run(install, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    with ZipFile(wheel) as archive:
        assert {n for n in archive.namelist() if n.startswith("nexus/")} == set(expected)
        assert {p.relative_to(target).as_posix()
                for p in (target / "nexus").rglob("*") if p.is_file()} == set(expected)
        for name, digest in expected.items():
            assert sha256(archive.read(name)).hexdigest() == digest
            assert archive.read(name) == (target / name).read_bytes()
        config = configparser.ConfigParser()
        config.read_string(archive.read(next(
            n for n in archive.namelist() if n.endswith(".dist-info/entry_points.txt"))).decode())
        entries = tomllib.loads(read(parent, "pyproject.toml").decode())["project"]["scripts"]
        assert dict(config["console_scripts"]) == entries and len(entries) == 5
    # Existing installed replay seam: only change SRC, never guard or test code.
    launcher = root / "scripts/safe_pytest.py"
    spec = importlib.util.spec_from_file_location("loga_safe_launcher", launcher)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.SRC = target
    node = str(root / "tests/test_runtime_log_api.py") + (
        "::test_real_retry_to_authenticated_snapshot_no_control_or_secret_flow")
    argv = [str(launcher), node, "-q", "-x", "-o", "addopts=", "-o",
            "cache_dir=" + str(out / "cache"), "-p", "loguru",
            "-p", "scripts.egress_diagnostic_test_cleanup"]
    # Record custody before calling the unchanged guard (which prevents subprocess).
    facts = dict(candidate=candidate, parent=parent, package_count=94,
                 unchanged_parent_members=93, changed=changed,
                 wheel_sha256=sha256(wheel.read_bytes()).hexdigest(),
                 entry_points_unchanged=5, package=expected, argv=argv)
    (out / "custody.json").write_text(json.dumps(facts, indent=2) + "\n")
    sys.argv = argv
    print("Installed caller replay: exact94-member owned target; canonical guard unchanged", flush=True)
    return module.main()


if __name__ == "__main__":
    raise SystemExit(main())
