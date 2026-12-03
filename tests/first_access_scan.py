"""Post-process scanner: run AFTER native/pytest processes close their files."""
import json
from pathlib import Path
import sys


def scan(root):
    count = findings = 0
    needles = [("S" * 43).encode(encoding)
               for encoding in ("utf-8", "utf-16-le", "utf-16-be")]
    for item in sorted(Path(root).rglob("*")):
        if item.is_file():
            # Fail, do not skip, unreadable files. No payload/path exception dump.
            try:
                data = item.read_bytes()
            except OSError:
                return {"outcome": "UNREADABLE", "files_scanned": count, "findings": findings}
            count += 1
            findings += int(any(needle in data for needle in needles))
    return {"outcome": "FAIL" if findings else "PASS", "files_scanned": count, "findings": findings}


if __name__ == "__main__":
    result = scan(Path(sys.argv[1]))
    print(json.dumps(result))
    raise SystemExit(0 if result["outcome"] == "PASS" else 1)
