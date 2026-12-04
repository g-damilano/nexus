"""Post-stop metadata-only diagnosis. Never imports candidate or loads cached code."""
from pathlib import Path
import configparser
import hashlib
import json
import zipfile
ROOT=Path(__file__).resolve().parent
FIXED=Path("G:/NexusQualification/bu08/fixed")
def sha(b):return hashlib.sha256(b).hexdigest()
def file_manifest(root):
    return {p.relative_to(root).as_posix():sha(p.read_bytes())
            for p in root.rglob("*") if p.is_file()}
supplied=json.loads((ROOT/"artifact-custody-original.json").read_bytes())
source=json.loads((ROOT/"source-manifest.json").read_bytes())
raw=file_manifest(ROOT/"raw")
assert raw=={i["path"]:i["sha256"] for i in source}
installed=file_manifest(ROOT/"installed")
old_installed=file_manifest(FIXED/"installed")
assert installed==old_installed
wheel=next((ROOT/"wheels").glob("*.whl"))
pairs={}
with zipfile.ZipFile(wheel) as z:
    for path,h in supplied["package_sha256"].items():
        b=(ROOT/"raw/src"/path).read_bytes()
        pairs[path]=(sha(b)==h and b==(ROOT/"raw"/path).read_bytes()
            ==z.read(path)==(ROOT/"installed"/path).read_bytes())
    ep=next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
    assert (ROOT/"installed"/ep).read_bytes()==z.read(ep)
assert len(pairs)==93 and all(pairs.values())
parser=configparser.ConfigParser()
parser.read_string((ROOT/"installed"/ep).read_text())
assert dict(parser["console_scripts"])==supplied["entries"]
expected=set(supplied["package_sha256"])
actual={p for p in installed if p.startswith("nexus/")}
extra=sorted(actual-expected)
assert len(extra)==79 and all(p.endswith(".pyc") for p in extra)
original_hashes={"evaluator.py":"72a513d042e77466098a5afe4a082368a240b4da738d44a5ff72557b1267acfa",
 "review_driver.py":"78d9be4d659bc8e5434913b62afd9aa3d1056241877a1c3163bd3a20d5022216"}
assert all(sha((ROOT/n).read_bytes())==h for n,h in original_hashes.items())
private={"source_files":len(raw),"raw":raw,"installed":installed,"pairs":pairs,
 "extra_package_files":extra,"entries":dict(parser["console_scripts"]),
 "original_adapters":original_hashes,"all_copied_install_bytes_equal_supplied_current_artifact":True}
(ROOT/"metadata-audit-private.json").write_text(json.dumps(private,indent=2)+"\n")
safe={"status":"HOLD_PREAPPLICATION_CUSTODY_STOP",
 "first_failure":{"stage":"preflight","type":"AssertionError",
  "check":"Exact installed nexus file set equals93-member source/wheel manifest",
  "expected_package_files":93,"actual_package_files":172,"missing_files":0,
  "extra_files":79,"extra_kind":"CPython3.12 cached bytecode; not present in supplied package_sha256 manifest",
  "inference":"Potential runtime code provenance not established; -B disables writes, not bytecode loading",
  "not_observed":"No bytecode was imported and no UI/product behavior was tested"},
 "metadata_only_poststop":{"raw_git_files_exact":3403,
  "source_root_wheel_installed_declared_members_equal":93,
  "actual_installed_console_entries_equal":5,
  "all_copied_install_bytes_equal_supplied_artifact":True,
  "extra_bytecode_already_in_supplied_install":79,
  "bytecode_created_by_reviewer":0,"original_driver_evaluator_byte_unchanged":True},
 "owner_commit":"22b549de69e31c870108f22c62e946a730ec4d13",
 "product_commit":"2b459af9a309fe81a3bff222778d40fcfce460c1",
 "wheel_sha256":sha(wheel.read_bytes()),"archive_sha256":sha((ROOT/"source.zip").read_bytes()),
 "source_manifest_sha256":sha((ROOT/"source-manifest.json").read_bytes()),
 "custody":"LOCAL_ONLY, independently checked exact local Git objects; no fresh remote readback",
 "new_execution":{"evaluator_controls":"NOT_RUN","application_runs":0,"U01-U08":"NOT_RUN",
  "capacity_runtime13":"NOT_RUN","cross_route_fence":"NOT_RUN",
  "served7_before":"NOT_OBTAINED","served7_after":"NOT_OBTAINED",
  "HTTP_trace":"NOT_STARTED","actual_frame":"NOT_OBTAINED",
  "guard_final":"NOT_STARTED","result_atoms":"NONE; no application run"},
 "served7_expected_artifact_hashes":{Path(p).name:h for p,h in supplied["package_sha256"].items() if "/static/" in p},
 "installed_console_entries":dict(parser["console_scripts"]),
 "failure_history_preserved":{"original_packet_manifest_sha256":"f52ff76c3b3f32b89742c7a43df0030f96aecb415b38bf52c610bf60d3422f69",
  "original_independent_U07":"19 true/one false; failure unchanged; suffix NOT_RUN and served7 AFTER missing",
  "producer_capacity_v1":"six true/one false; original wrong empty-caption predicate retained; no retrofill",
  "old_capacity_v2":"Historical13 facts are not current-candidate runtime proof",
  "this_review":"One preflight failure; no controls/app retry, cache removal, oracle change or alternate install"},
 "overlap_cohorts":{"backend37_141_482_131":0,"full_source":0,
  "producer_UI_runs":0,"original_U07_application_replays":0},
 "method":"Exact pinned orchestration recovered/hash-verified; original RVR source recovered separately; latest native applicability unresolved. Bounded independent contract/custody review, not native certification.",
 "holds":["Independent L03/UI","native/G00/G17","human/full product","native OS picker","genuine200 zoom",
  "wire loss","ordinary host installation","Docker/native desktop/VPN/live/release","viewer/session/security"],
 "next_prerequisite":"Parent adjudication of supplied cached bytecode provenance or separately authorized exact fresh bytecode-free materialization; retain this first failure. No automatic repair/retry authorized."}
(ROOT/"qualification.json").write_text(json.dumps(safe,indent=2)+"\n")
print(json.dumps({k:safe[k] for k in ("status","first_failure","metadata_only_poststop","new_execution")},indent=2))
