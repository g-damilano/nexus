"""Only the A05 core30 against an exact isolated wheel; original offline guard."""
import argparse
from hashlib import sha256
import importlib.util
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--counterexample", required=True, type=Path)
    args = parser.parse_args()
    source, installed = args.source.resolve(), args.installed.resolve()
    assert not installed.is_relative_to(source)
    assert not any(n == "nexus" or n.startswith("nexus.") for n in sys.modules)
    assert sha256(args.counterexample.read_bytes()).hexdigest() == (
        "65e39c2cbc822cacc1d62f7de81066f4ae21c5402f26cf63abc9b08a44c39efe")
    for path in (source / "src/nexus").rglob("*"):
        if path.is_file():
            assert (installed / path.relative_to(source / "src")).read_bytes() == path.read_bytes()
    spec = importlib.util.spec_from_file_location("egress_safe_launcher", source / "scripts/safe_pytest.py")
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    launcher.SRC = installed  # Same qualified seam as the historical installed runner.
    sys.argv = [str(source / "scripts/safe_pytest.py"),
                str(source / "tests/test_egress_binding_truth.py"),
                str(source / "tests/test_connection_executor.py") + "::test_probe_egress_identity_binds_interface",
                str(args.counterexample.resolve()), "-p", "scripts.egress_diagnostic_test_cleanup",
                "-o", "cache_dir=" + str(installed.parent / "test-cache/installed-core"),
                "-o", "addopts=", "-v", "-ra", "--tb=short"]
    return launcher.main()


if __name__ == "__main__":
    raise SystemExit(main())
