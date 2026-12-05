"""Explicit public-safe independent final review packet."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
names = ["REVIEW.md", "results-custody.json", "verify_evidence.py", "package_packet.py"]
manifest = {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in names}
(root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
archive = root / "security-header-http-independent-final-v1.zip"
with ZipFile(archive, "w", ZIP_DEFLATED) as output:
    for name in names + ["manifest.json"]:
        output.write(root / name, name)
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
(root / (archive.name + ".sha256")).write_text(digest + "  " + archive.name + "\n", encoding="ascii")
print(digest, archive.name)
