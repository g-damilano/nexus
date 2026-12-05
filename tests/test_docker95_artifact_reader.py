"""Pure qualifier controls; no Docker, installed-state reads or subprocesses."""
import copy
from hashlib import sha256
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).parents[1] / "docs/web-control-centre/evidence/docker95-artifact-v1"


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


reader = load("installed_reader")
verifier = load("verify_installed")


def fixture(tmp_path):
    site, bindir = tmp_path / "site", tmp_path / "bin"
    (site / "nexus").mkdir(parents=True)
    bindir.mkdir()
    (site / "nexus/__init__.py").write_bytes(b"# synthetic\n")
    for name in reader.SCRIPTS:
        (bindir / name).write_bytes(b"# wrapper\n")
    entries = [SimpleNamespace(name=name, value="fixture:main", group="console_scripts")
               for name in reader.SCRIPTS]
    dist = SimpleNamespace(metadata={"Name": "nexus-router"}, version="0.1.0", entry_points=entries)
    return site, bindir, [dist]


def test_reader_and_verifier_positive_do_not_write(tmp_path):
    site, bindir, distributions = fixture(tmp_path)
    before = {p.relative_to(tmp_path).as_posix(): sha256(p.read_bytes()).hexdigest()
              for p in tmp_path.rglob("*") if p.is_file()}
    observed = reader.snapshot(site, bindir, distributions)
    verifier.verify(observed, observed, observed, 1)
    assert observed["package_sha256"] == {"nexus/__init__.py": sha256(b"# synthetic\n").hexdigest()}
    assert observed["dependencies"] == {"nexus-router": "0.1.0"}
    assert {p.relative_to(tmp_path).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in tmp_path.rglob("*") if p.is_file()} == before


@pytest.mark.parametrize("field", [
    "package_sha256", "entries", "dependencies", "console_wrapper_sha256", "python",
    "no_package_bytecode_or_links",
])
def test_verifier_retains_every_critical_oracle(field, tmp_path):
    site, bindir, distributions = fixture(tmp_path)
    original = reader.snapshot(site, bindir, distributions)
    changed = copy.deepcopy(original)
    changed[field] = False if field == "no_package_bytecode_or_links" else "wrong"
    with pytest.raises(ValueError):
        verifier.verify(changed, original, original, 1)


def test_wrong_population_refuses(tmp_path):
    site, bindir, distributions = fixture(tmp_path)
    observed = reader.snapshot(site, bindir, distributions)
    with pytest.raises(ValueError, match="count/hash"):
        verifier.verify(observed, observed, observed, 95)


@pytest.mark.parametrize("mutation", ["cache", "pyc", "missing-wrapper", "duplicate-dist", "duplicate-entry", "missing-entry"])
def test_reader_rejects_ambiguous_or_unsafe_installs(mutation, tmp_path):
    site, bindir, distributions = fixture(tmp_path)
    if mutation == "cache":
        (site / "nexus/__pycache__").mkdir()
    elif mutation == "pyc":
        (site / "nexus/stale.pyc").write_bytes(b"bad")
    elif mutation == "missing-wrapper":
        (bindir / "nexus-management").unlink()
    elif mutation == "duplicate-dist":
        distributions.append(distributions[0])
    elif mutation == "duplicate-entry":
        distributions[0].entry_points.append(distributions[0].entry_points[0])
    else:
        distributions[0].entry_points.pop()
    with pytest.raises(ValueError):
        reader.snapshot(site, bindir, distributions)
