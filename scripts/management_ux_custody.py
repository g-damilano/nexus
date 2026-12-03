"""Record local UX wheel/source/mirror custody, without reading operator state."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import zipfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inspect(root, installed, wheel):
    sources = {}
    with zipfile.ZipFile(wheel) as archive:
        for path in sorted((root / "src/nexus").rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            relative = path.relative_to(root / "src")
            data = path.read_bytes()
            mirror = root / relative
            assert mirror.read_bytes() == data, str(relative)
            assert (installed / relative).read_bytes() == data, str(relative)
            assert archive.read(relative.as_posix()) == data, str(relative)
            sources[relative.as_posix()] = digest(data)
    canonical = root / "docs/web-control-centre/design-system"
    for name in ("tokens.css", "components.css", "icons.svg", "nexus-mark.svg"):
        assert (canonical / name).read_bytes() == (
            root / "src/nexus/management/static" / name).read_bytes()
    return {
        "base_checkpoint": "1becb49c2b5b1259266e09a5772b172968476526",
        "materialization": "Exact source bytes below; overlays are not a committed-head claim",
        "custody": "LOCAL_ONLY; coordinator owns remote readback",
        "python": sys.version,
        "executable": sys.executable,
        "platform": platform.platform(),
        "dependencies": {d.metadata["Name"]: d.version for d in
                         importlib.metadata.distributions()},
        "wheel_sha256": digest(wheel.read_bytes()),
        "mirror_wheel_installed_pairs": len(sources),
        "source_sha256": sources,
        "canonical_assets": "exact bytes PASS",
        "scope": "developer wheel, not clean host installation or live operation",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", type=Path, required=True)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source", type=Path,
                        default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    result = inspect(args.source, args.installed, args.wheel)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Verified {result['mirror_wheel_installed_pairs']} exact source/mirror/wheel/installed pairs")
