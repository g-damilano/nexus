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
    parser.add_argument("--cache-dir", required=True, type=Path)
    parser.add_argument("--repair-config-availability", action="store_true")
    parser.add_argument("--counterexample", type=Path)
    args = parser.parse_args()
    source, installed, runtime = args.source.resolve(), args.installed.resolve(), args.runtime.resolve()
    assert not installed.is_relative_to(source) and not runtime.is_relative_to(source)
    assert not any(n == "nexus" or n.startswith("nexus.") for n in sys.modules)
    manifest_name = ("repair-candidate2-source.json" if args.repair_config_availability
                     else "core-validation.json")
    manifest = json.loads((source /
        "docs/web-control-centre/evidence/management-events-core-v1" / manifest_name).read_bytes())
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
    population = [str(source / name) for name in manifest["core_files"]]
    if args.counterexample is not None:
        assert sha256(args.counterexample.read_bytes()).hexdigest() == (
            "3648c06ebc9f1b0951a082093a38a9c629f0a054b3fd26c8a0d2c797cb1e7525")
        population = [str(args.counterexample.resolve())]
    cache = args.cache_dir.resolve()
    assert not cache.is_relative_to(source) and not cache.is_relative_to(installed)
    sys.argv = [str(source / "scripts/safe_pytest.py"),
        *population,
        "-p", "scripts.egress_diagnostic_test_cleanup",
        "-o", "cache_dir=" + str(cache),
        "-o", "addopts=", "-v", "-ra", "--tb=short"]
    return launcher.main()


if __name__ == "__main__":
    raise SystemExit(main())
