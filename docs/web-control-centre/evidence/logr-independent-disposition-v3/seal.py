"""Seal/read back a review-only allowlisted packet; never execute evidence."""
import hashlib
import json
from pathlib import Path
import zipfile

root = Path(__file__).parent
sha = lambda data: hashlib.sha256(data).hexdigest()
custody = json.loads((root/"custody.json").read_text())
for path,digest in custody["prior_packets_readback_unchanged"].items():
    assert sha(Path(path).read_bytes()) == digest
files = ["ADDENDUM.md", "custody.json", "recover.py", "seal.py"]
for path,pin in custody["recovered_evidence"].items():
    name = "input/"+path
    assert sha((root/name).read_bytes()) == pin["sha256"]
    files.append(name)
manifest = {name:{"sha256":sha((root/name).read_bytes()), "bytes":(root/name).stat().st_size} for name in files}
(root/"SHA256-MANIFEST.json").write_text(json.dumps(manifest, indent=2))
files.append("SHA256-MANIFEST.json")
archive = root/"logr-independent-final-addendum-v3.zip"
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as out:
    for name in sorted(files):
        info = zipfile.ZipInfo(name, date_time=(1980,1,1,0,0,0))
        info.compress_type = zipfile.ZIP_DEFLATED
        out.writestr(info, (root/name).read_bytes())
with zipfile.ZipFile(archive) as readback:
    sealed = json.loads(readback.read("SHA256-MANIFEST.json"))
    assert set(readback.namelist()) == set(sealed)|{"SHA256-MANIFEST.json"}
    for name,pin in sealed.items():
        assert sha(readback.read(name)) == pin["sha256"]
        assert len(readback.read(name)) == pin["bytes"]
digest = sha(archive.read_bytes())
(root/(archive.name+".sha256")).write_text(digest+"  "+archive.name+"\n")
print(json.dumps({"zip":str(archive), "sha256":digest, "pinned_files_readback_verified":len(sealed),
                  "application_test_shipping_execution":"NONE",
                  "prior_packets_unchanged":True}, indent=2))
