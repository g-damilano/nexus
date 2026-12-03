"""Append-only recipe clarification; no application, canary or test execution."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
OLD = ROOT / "replay-freeze-v1"
DEST = ROOT / "replay-freeze-v2"
sha = lambda raw: hashlib.sha256(raw).hexdigest()
old_manifest_raw = (OLD / "PACKET-FILES.json").read_bytes()
assert sha(old_manifest_raw) == "6a250c434d7d49e851bc89483afbc5959e47aea63cbb75ee5dabcafa525590d2"
assert sha((ROOT / "stage07-independent-canonical2-replay-v1.zip").read_bytes()) == "3ef87aff2bbd0429a78278ef0b46df619b8a260bf5119e485ff060aec70f65c0"
manifest = json.loads(old_manifest_raw)
assert not DEST.exists()
DEST.mkdir()
files = {}
for name, entry in manifest["files"].items():
    raw = (OLD / name).read_bytes()
    assert sha(raw) == entry["sha256"]
    if name == "REPLAY.md":
        text = raw.decode()
        text = text.replace("# Stage07 canonical2 independent replay freeze v1",
                            "# Stage07 canonical2 independent replay freeze v2", 1)
        needle = "No global settings/dependency/permission changes."
        assert text.count(needle) == 1
        text = text.replace(needle, needle + r"""

Before the first command, explicitly create the fresh child temp directory
`<fresh-run>\candidate2\temp` (it must not already contain prior runtime data).
For example, after copying `sources/` into the new `$run`:

```powershell
New-Item -ItemType Directory -Path "$run\candidate2\temp" -ErrorAction Stop
$env:TEMP="$run\candidate2\temp"
$env:TMP=$env:TEMP
$env:LOCALAPPDATA="$run\candidate2"
$env:PYTHONDONTWRITEBYTECODE='1'
```

This is a directory/environment setup precondition for the exact unmodified
driver and custody commands, not an extra task or a changed safety guard.
Do not use global environment/policy changes. No setup command was executed by
this freeze. Version1 is preserved byte-for-byte; version2 changes this recipe
clarification only, not the sampler, tests, evidence, oracles or dependencies.
""")
        raw = text.encode()
        entry = dict(entry, role="final v2 recipe; explicit fresh child TEMP precondition",
                     origin="v1 REPLAY.md with documentation-only clarification")
    target = DEST / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    files[name] = dict(entry, sha256=sha(raw), bytes=len(raw))
assert files["sources/candidate2/sampler.py"]["sha256"] == "3b31c4493694e9d4d33cd606de068a0fce4843542a6dbc269e19b18d164250f5"
assert files["sources/candidate2/test_capacity.py"]["sha256"] == "79801fcef5eb7f98146e5ca29b65560261c731ebd7361dbfdfc32689becca3c4"
assert files["evidence/review.json"]["sha256"] == "62b5f5e0e580c91446a7e945728accbf0b14d348b59803d0e0f527a290d8a734"
provenance = dict(
    purpose="append-only recipe clarification, not new test execution",
    prior_v1_zip_sha256="3ef87aff2bbd0429a78278ef0b46df619b8a260bf5119e485ff060aec70f65c0",
    prior_v1_file_manifest_sha256=sha(old_manifest_raw),
    prior_v1_preserved=True, approved_review_unchanged=True,
    exact_sampler_checker_test_and_oracle_sources_unchanged=True,
    change="REPLAY.md explicitly creates the fresh G child TEMP expected by the unchanged driver.",
    new_browser_backend_test_or_product_execution=False,
)
for name, raw, role in (
    ("FREEZE-PROVENANCE.json", (json.dumps(provenance, indent=2) + "\n").encode(), "v1/v2 preservation/currentness map"),
    ("tools/freeze_replay_v2.py", Path(__file__).read_bytes(), "this non-executing append-only source-custody freezer"),
):
    target = DEST / name
    assert not target.exists()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    files[name] = dict(sha256=sha(raw), bytes=len(raw), role=role, origin="local source-custody handoff")
manifest = dict(manifest, purpose="stage07-independent-canonical2-permitted-replay-source-freeze-v2",
                files=files, file_count=len(files), prior_freeze_manifest_sha256=sha(old_manifest_raw))
manifest_raw = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
(DEST / "PACKET-FILES.json").write_bytes(manifest_raw)
archive = ROOT / "stage07-independent-canonical2-replay-v2.zip"
assert not archive.exists()
with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
    for name in sorted([*files, "PACKET-FILES.json"]):
        info = zipfile.ZipInfo(name, (2026, 12, 3, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, (DEST / name).read_bytes())
with zipfile.ZipFile(archive) as z:
    for name, entry in files.items():
        assert sha(z.read(name)) == entry["sha256"]
    assert z.read("PACKET-FILES.json") == manifest_raw
summary = dict(
    outcome="FINAL_HASH_BOUND_LOCAL_FREEZE; NO_NEW_TEST_EXECUTION; NO_COMMIT_OR_PUSH",
    archive=str(archive), zip_sha256=sha(archive.read_bytes()),
    file_manifest_sha256=sha(manifest_raw), manifest_file_count=len(files),
    approved_review_sha256=files["evidence/review.json"]["sha256"],
    final_sampler_sha256=files["sources/candidate2/sampler.py"]["sha256"],
    unchanged_test_source_sha256=files["sources/candidate2/test_capacity.py"]["sha256"],
    previous_freeze_preserved=True,
)
target = ROOT / "replay-freeze-v2-summary.json"
assert not target.exists()
target.write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
