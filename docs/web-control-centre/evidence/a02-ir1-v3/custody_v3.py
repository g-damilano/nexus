"""Correct archive acquisition, unchanged v2 exact-byte oracle."""
import json
import subprocess
from pathlib import Path
import custody_v2


def pinned_git(*args):
    return subprocess.check_output(["git", "-C", custody_v2.REPO, "-c",
        f"safe.directory={custody_v2.REPO}", "-c", "core.commitGraph=false",
        "-c", "core.autocrlf=false", "-c", "core.eol=lf", *args])


if __name__ == "__main__":
    import sys
    custody_v2.git = pinned_git
    dest = Path(__file__).with_name(sys.argv[1])
    assert not dest.exists()
    dest.write_text(json.dumps(custody_v2.main(), indent=2), encoding="utf-8")
    print(dest)
