"""Run the historical explicit installed population with the unchanged offline guard.

The source fixture's packaged files must equal the installed wheel first. Only
the launcher's import root changes; all audit/network/process protections remain.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--collect-only", action="store_true")
    args = parser.parse_args()
    installed, source = args.installed.resolve(), args.source.resolve()
    assert not installed.is_relative_to(source)
    for path in (source / "src/nexus").rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            assert (installed / path.relative_to(source / "src")).read_bytes() == path.read_bytes()
    population = json.loads((source /
        "docs/web-control-centre/evidence/round21/final-package.json").read_text(
            encoding="utf-8"))["installed_test_population"]
    spec = importlib.util.spec_from_file_location(
        "ux_safe_launcher", source / "scripts/safe_pytest.py")
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    launcher.SRC = installed
    sys.argv = [str(source / "scripts/safe_pytest.py"), *population,
                "-o", "addopts=", "-q", "-ra", "--tb=short"]
    if args.collect_only:
        sys.argv.append("--collect-only")
    return launcher.main()


if __name__ == "__main__":
    raise SystemExit(main())
