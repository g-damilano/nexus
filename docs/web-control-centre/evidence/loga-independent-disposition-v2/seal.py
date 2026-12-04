"""Seal/re-read only allowlisted review evidence; recovered recipe never runs."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).parent
sha = lambda data:hashlib.sha256(data).hexdigest()
custody = json.loads((ROOT/"custody.json").read_text())
prior = custody["prior_source_pass_zip"]
assert sha(Path(prior["path"]).read_bytes()) == prior["sha256"]
files = ["ADDENDUM.md","custody.json","recover.py","seal.py","test.diff","receipt.diff"]
for path,pin in custody["recovered_files"].items():
    name = "input/"+path
    assert sha((ROOT/name).read_bytes()) == pin["sha256"]
    files.append(name)
manifest = {name:{"sha256":sha((ROOT/name).read_bytes()),"bytes":(ROOT/name).stat().st_size} for name in files}
(ROOT/"SHA256-MANIFEST.json").write_text(json.dumps(manifest,indent=2))
files.append("SHA256-MANIFEST.json")
archive = ROOT/"loga-independent-final-addendum-v2.zip"
with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED) as output:
    for name in sorted(files):
        info = zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
        info.compress_type = zipfile.ZIP_DEFLATED
        output.writestr(info,(ROOT/name).read_bytes())
with zipfile.ZipFile(archive) as readback:
    sealed = json.loads(readback.read("SHA256-MANIFEST.json"))
    assert set(readback.namelist()) == set(sealed)|{"SHA256-MANIFEST.json"}
    for name,pin in sealed.items():
        data = readback.read(name)
        assert sha(data) == pin["sha256"] and len(data) == pin["bytes"]
digest = sha(archive.read_bytes())
(ROOT/(archive.name+".sha256")).write_text(digest+"  "+archive.name+"\n")
print(json.dumps({"recommendation":"ACCEPT_SCOPED; independent source plus producer installed evidence-reviewed",
    "zip":str(archive),"sha256":digest,"pinned_files_readback_verified":len(sealed),
    "test_build_install_execution":"NONE","prior_source_pass_packet_unchanged":True},indent=2))
