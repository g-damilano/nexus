"""No application imports. Verify full source and all installed package custody."""
from pathlib import Path
import configparser
import hashlib
import json
import sys
import zipfile
ROOT=Path(__file__).resolve().parent
def sha(b): return hashlib.sha256(b).hexdigest()
manifest=json.loads((ROOT/"source-manifest.json").read_bytes())
expected={i["path"]:i["sha256"] for i in manifest}
actual={p.relative_to(ROOT/"raw").as_posix():sha(p.read_bytes())
        for p in (ROOT/"raw").rglob("*") if p.is_file()}
assert actual==expected
custody=json.loads((ROOT/"artifact-custody-original.json").read_bytes())
wheel=next((ROOT/"wheels").glob("*.whl"))
assert sha(wheel.read_bytes())==custody["wheel_sha256"]
package=custody["package_sha256"]
assert len(package)==93
assert {p.relative_to(ROOT/"installed").as_posix() for p in (ROOT/"installed/nexus").rglob("*") if p.is_file()}==set(package)
with zipfile.ZipFile(wheel) as z:
    for path,h in package.items():
        b=(ROOT/"raw/src"/path).read_bytes()
        assert sha(b)==h
        assert b==(ROOT/"raw"/path).read_bytes()==z.read(path)==(ROOT/"installed"/path).read_bytes()
    entry_name=next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
    wheel_entries=z.read(entry_name)
entry=ROOT/"installed"/entry_name
assert entry.read_bytes()==wheel_entries
parser=configparser.ConfigParser()
parser.read_string(entry.read_text())
assert dict(parser["console_scripts"])==custody["entries"]
assert len(parser["console_scripts"])==5
assert not list((ROOT/"raw").rglob("*.pyc"))
assert not list((ROOT/"installed").rglob("*.pyc"))
for name,h in {"evaluator.py":"72a513d042e77466098a5afe4a082368a240b4da738d44a5ff72557b1267acfa",
 "review_driver.py":"78d9be4d659bc8e5434913b62afd9aa3d1056241877a1c3163bd3a20d5022216"}.items():
    assert sha((ROOT/name).read_bytes())==h
result={"source_files":len(actual),"package_source_root_wheel_installed_pairs":93,
 "installed_metadata_console_entries":dict(parser["console_scripts"]),
 "wheel_sha256":sha(wheel.read_bytes()),"raw_manifest_sha256":sha((ROOT/"source-manifest.json").read_bytes()),
 "served_asset_expected_sha256":{Path(p).name:h for p,h in package.items() if "/static/" in p},
 "extra_source_files":0,"extra_package_files":0,"bytecode_files":0,"original_adapters_unchanged":True}
(ROOT/("custody-"+sys.argv[1]+".json")).write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
