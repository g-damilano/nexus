"""Read public evidence only; never execute/import the qualification driver."""
import json
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path("G:/NexusQualification/integrate-ux-docker-v1/docs/web-control-centre/evidence/docker95-artifact-v1")
OUT = Path("G:/NexusQualification/docker95-independent-v1/normalized-installed-checks.json")


def guard(event, args):
    if event.startswith("socket.") or event in ("subprocess.Popen", "os.system", "os.posix_spawn"):
        raise RuntimeError("Public-only review blocked external operation")


sys.addaudithook(guard)
hashes = {}
checks = {}


def load(name, expected=None):
    raw = (ROOT / name).read_bytes()
    hashes[name] = sha256(raw).hexdigest()
    if expected:
        assert hashes[name] == expected, name
    return json.loads(raw)


def check(name, condition):
    checks[name] = bool(condition)
    assert condition, name


prepared = load("prepared-v4-inputs.json", "9834c33916e1ed32b454f5470feea3286513dfba8c0c028a2c81f8584f629cec")
preparation = load("preparation-v4-public.json", "fcab8b710c0c23780e719f23a0925f9fa322bf8875afc15c3f7679bbb61d09e0")
result = load("installed-image-public-results.json", "afc2cdef2a0779552bfe8924693dc5019c0ec8371d7ac57dd463be7742a3f59b")
base = load("baseline-installed.json", "61a172eea6f3d62d98336befa980633054338e458bc23e9aafd7d10de053176b")
candidate = load("candidate-installed.json", "7bc13ea22f5b1c87851c5a73c0b3da85f05c765bd6a52218dd741bba671d38f5")
wall = load("execution-walltime.json")
custody = json.loads((ROOT.parent / "state-recreation-v1/installed-v2-custody.json").read_bytes())
driver_hash = sha256((ROOT / "replay.py").read_bytes()).hexdigest()
check("accepted_driver_unchanged", driver_hash == prepared["driver_sha256"] == result["driver_sha256"]
      == "b627b31ab70eeee2f168d9829ae4321eec9a346456f5c33f35715dab4d3e8fa4")
for name in ("installed_reader.py", "verify_installed.py"):
    hashes[name] = sha256((ROOT / name).read_bytes()).hexdigest()
    check(name + "_unchanged", hashes[name] == prepared["files"][name] == result["context_sha256"][name])
check("reader_binding", result["reader_sha256"] == prepared["reader_sha256"] == hashes["installed_reader.py"])
check("fresh_preparation_scope", preparation["status"] == "PASS_PREPARATION_ONLY"
      and preparation["build_attempts"] == preparation["docker_mutations"] == preparation["management_starts"] == 0
      and preparation["reader_containers"] == preparation["parent_guard_blocked"] == [])
check("actual_success_one_build_exit0", result["status"] == "PASS_SCOPED_INSTALLED_IMAGE"
      and result["phase"] == "complete" and result["build_attempts"] == 1 and wall["exit"] == 0)
check("exact_candidate_image", result["image_id"] == "sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14")
check("exact_base", result["base_image_id"] == prepared["base"])
check("baseline_93_package_and_entries", len(base["package_sha256"]) == result["baseline_package_count"] == 93
      and base["package_sha256"] == prepared["old_expected"]["package_sha256"]
      and base["entries"] == prepared["old_expected"]["entries"])
check("candidate_95_exact_custody_and_result", len(candidate["package_sha256"]) == result["package_count"] == 95
      and candidate["package_sha256"] == custody["package"] == result["exact_package_sha256"])
check("five_entries_unchanged", len(candidate["entries"]) == 5
      and candidate["entries"] == base["entries"] == result["console_entries"])
check("all_17_distribution_versions_equal", len(candidate["dependencies"]) == 17
      and candidate["dependencies"] == base["dependencies"] == result["dependencies"])
check("all_five_wrapper_hashes_equal", len(candidate["console_wrapper_sha256"]) == 5
      and candidate["console_wrapper_sha256"] == base["console_wrapper_sha256"]
      and set(candidate["console_wrapper_sha256"]) == set(candidate["entries"]))
check("python_exact", base["python"] == candidate["python"] == "3.12.10")
check("snapshot_safety_flags", base["no_package_bytecode_or_links"] is True
      and candidate["no_package_bytecode_or_links"] is True and result["no_package_bytecode_or_links"] is True)
check("five_frozen_context_files_unchanged", {
    k: v for k, v in result["context_sha256"].items() if k != "baseline.json"} == prepared["files"])
check("sixth_baseline_exact_bytes", len(result["context_sha256"]) == 6
      and result["context_sha256"]["baseline.json"] == hashes["baseline-installed.json"])
check("wheel_identity_and_retention", result["wheel_sha256"] == prepared["files"]["nexus_router-0.1.0-py3-none-any.whl"]
      == "302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33"
      and result["retained_wheel_unchanged"] is True)
check("producer_config_layers_wrapper_assertions", all(result[k] is True for k in
      ("image_config_unchanged", "base_layers_preserved", "console_wrappers_unchanged")))
readers = result["reader_containers"]
check("two_distinct_stopped_exit0_readers", len(readers) == 2
      and len({r["id"] for r in readers}) == 2
      and all(r["stopped"] is True and r["exit"] == 0 and r["network"] == "none" for r in readers)
      and [r["image"] for r in readers] == [result["base_image_id"], result["image_id"]])
check("no_management_authorization", result["management_starts"] == 0 and result["startup_authorized"] is False)
check("parent_guard_evidence", result["parent_processes"] == 18 and result["parent_guard_blocked"] == [])
OUT.write_text(json.dumps({
    "verdict": "ACCEPT_SCOPED_INSTALLED_IMAGE95_EVIDENCE",
    "kind": "Independent public source/evidence consistency review, not live execution",
    "release_commit": "75e0b6da49aeef53999abc5528f6d42a24c1cd5f",
    "success_commit": "ea3b66609ad73c9e8ce2d873647e976fecb55120",
    "checks": checks, "hashes": hashes, "driver_sha256": driver_hash,
    "reviewer_docker_operations": 0, "reviewer_private_reads": 0,
    "management_startup_authorized": False,
    "wall_seconds_producer_only": wall["wall_seconds"],
}, indent=2) + "\n", encoding="utf-8")
print(f"{len(checks)} public consistency checks passed; no driver import/replay or Docker.")
