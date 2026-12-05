"""Explicit public-safe allowlist only; never include private test state/logs."""
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parent
names = [
    "REVIEW.md", "custody.json", "custody.py", "source.diff",
    "run_review.py", "test_independent_headers.py",
    "test_independent_headers-initial.txt", "results.txt",
    "results-initial-fixture.txt", "review_installed_evidence.py",
    "installed-evidence-review.json", "parent-installed-replay.py",
    "parent-installed-custody.json", "parent-installed-results.json",
    "package_packet.py",
]
manifest = {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
            for name in names}
(root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                     encoding="utf-8")
archive = root / "security-header-ambiguity-independent-v1.zip"
with ZipFile(archive, "w", ZIP_DEFLATED) as output:
    for name in names + ["manifest.json"]:
        output.write(root / name, name)
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
(root / "security-header-ambiguity-independent-v1.zip.sha256").write_text(
    digest + "  " + archive.name + "\n", encoding="ascii")
print(digest, archive.name)
