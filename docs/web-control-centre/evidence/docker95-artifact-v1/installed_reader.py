"""Fixed installed-code reader; never imports Nexus or reads application state."""
from hashlib import sha256
import importlib.metadata as metadata
import json
from pathlib import Path
import sys

SCRIPTS = ("nexus-config", "nexus-diagnostics", "nexus-management", "nexus-runtime", "nexus-secrets")


def snapshot(site, bindir, distributions):
    package = site / "nexus"
    if package.is_symlink() or not package.is_dir():
        raise ValueError("Regular installed package required")
    hashes = {}
    for path in package.rglob("*"):
        if path.is_symlink():
            raise ValueError("Package links forbidden")
        if path.is_dir():
            if path.name == "__pycache__":
                raise ValueError("Package bytecode/cache forbidden")
            continue
        if not path.is_file() or path.suffix == ".pyc":
            raise ValueError("Package nonregular/bytecode forbidden")
        hashes["nexus/" + path.relative_to(package).as_posix()] = sha256(path.read_bytes()).hexdigest()
    dependencies = {}
    entries = None
    for dist in distributions:
        name = dist.metadata["Name"].lower().replace("_", "-").replace(".", "-")
        if name in dependencies:
            raise ValueError("Duplicate installed distribution")
        dependencies[name] = dist.version
        if name == "nexus-router":
            selected = [p for p in dist.entry_points if p.group == "console_scripts"]
            entries = {p.name: p.value for p in selected}
            if len(entries) != len(selected):
                raise ValueError("Duplicate console entry")
    if entries is None or set(entries) != set(SCRIPTS):
        raise ValueError("Canonical five entries required")
    wrappers = {}
    for name in SCRIPTS:
        path = bindir / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Regular console wrapper required")
        wrappers[name] = sha256(path.read_bytes()).hexdigest()
    return {
        "package_sha256": hashes, "entries": entries, "dependencies": dependencies,
        "console_wrapper_sha256": wrappers, "python": sys.version.split()[0],
        "no_package_bytecode_or_links": True,
    }


if __name__ == "__main__":
    if not sys.dont_write_bytecode:
        raise ValueError("Bytecode must be disabled")
    print(json.dumps(snapshot(Path("/usr/local/lib/python3.12/site-packages"),
                              Path("/usr/local/bin"), metadata.distributions()), sort_keys=True))
