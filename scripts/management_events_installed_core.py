"""Replay only the qualified A07 backend core against its isolated wheel."""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--runtime", required=True, type=Path)
    args = parser.parse_args()
    source, installed, runtime = args.source.resolve(), args.installed.resolve(), args.runtime.resolve()
    assert not installed.is_relative_to(source) and not runtime.is_relative_to(source)
    assert not any(n == "nexus" or n.startswith("nexus.") for n in sys.modules)
    manifest = json.loads((source /
        "docs/web-control-centre/evidence/management-events-core-v1/core-validation.json").read_bytes())
    package = manifest["raw_LF_package_sha256"]
    assert len(package) == 93
    for name, expected in package.items():
        raw = (source / "src" / name).read_bytes()
        assert raw == (source / name).read_bytes() == (installed / name).read_bytes()
        assert sha256(raw).hexdigest() == expected
    spec = importlib.util.spec_from_file_location("events_safe_launcher", source / "scripts/safe_pytest.py")
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    launcher.SRC = installed  # Existing installed replay seam; guard unchanged.
    sys.argv = [str(source / "scripts/safe_pytest.py"),
        *(str(source / name) for name in manifest["core_files"]),
        "-p", "scripts.egress_diagnostic_test_cleanup",
        "-o", "cache_dir=" + str(runtime / "cache/installed-core"),
        "-o", "addopts=", "-v", "-ra", "--tb=short"]
    return launcher.main()


if __name__ == "__main__":
    raise SystemExit(main())
