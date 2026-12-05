"""Public review packet only: no recipe imports/native/Docker/private resource I/O."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).parent
digest = lambda data:sha256(data).hexdigest()
custody = json.loads((ROOT/"custody.json").read_text())
static = json.loads((ROOT/"static-verification.json").read_text())
assert static["status"] == "PASS_STATIC_PUBLIC_EVIDENCE_CONSISTENCY_ONLY"
for path,pin in custody["files"].items():
    assert digest((ROOT/"input"/path).read_bytes()) == pin["sha256"]
prior = Path("G:/NexusQualification/docker-image-binding-independent-v2/docker-image-binding-independent-v2-source-native-pass.zip")
assert digest(prior.read_bytes()) == custody["prior_source_native_packet_unchanged_sha256"]
files = ["REVIEW.md","recover.py","verify-public.py","seal.py","custody.json","static-verification.json"]
files += ["input/"+path for path in custody["files"] if "/evidence/" in path]
manifest = {name:{"sha256":digest((ROOT/name).read_bytes()),"bytes":(ROOT/name).stat().st_size} for name in files}
(ROOT/"SHA256-MANIFEST.json").write_text(json.dumps(manifest,indent=2))
files.append("SHA256-MANIFEST.json")
archive = ROOT/"docker-image-binding-independent-live-v1-accept-scoped-evidence.zip"
with ZipFile(archive,"w",compression=ZIP_DEFLATED) as output:
    for name in sorted(files):
        info = ZipInfo(name,date_time=(1980,1,1,0,0,0))
        info.compress_type = ZIP_DEFLATED
        output.writestr(info,(ROOT/name).read_bytes())
with ZipFile(archive) as readback:
    sealed = json.loads(readback.read("SHA256-MANIFEST.json"))
    assert set(readback.namelist()) == set(sealed)|{"SHA256-MANIFEST.json"}
    for name,pin in sealed.items():
        raw = readback.read(name)
        assert digest(raw) == pin["sha256"] and len(raw) == pin["bytes"]
value = digest(archive.read_bytes())
(ROOT/(archive.name+".sha256")).write_text(value+"  "+archive.name+"\n")
print(json.dumps({
    "verdict":"ACCEPT_SCOPED_LIVE_EVIDENCE; producer actual journey independently driver/evidence-reviewed",
    "zip":str(archive),"sha256":value,"pinned_files_readback_verified":len(sealed),
    "independent_native_docker_http_host_execution":"NONE",
    "private_state_or_log_inspection":"NONE","prior_source_native_packet_unchanged":True,
},indent=2))
