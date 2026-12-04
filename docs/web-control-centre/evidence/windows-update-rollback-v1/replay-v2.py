"""Raw-byte custody amendment only; original paired journey remains immutable."""
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[4]
CACHE = Path("G:/NexusQualification/windows-update-rollback-inputs-v2")
BASE = "b004acba5fb64a0d5e35b3d6ad78ce8af4bdc2c3"
ORIGINAL = "8c3ae9179eeb82b90dc6f1172d4c662350dc0e85"
INPUTS = {
    "original-driver.py": (
        ORIGINAL,
        "docs/web-control-centre/evidence/windows-update-rollback-v1/replay.py",
        "649f1ea5e01530ec3012c98adfa68accf0628f5c83bc1c7d128af55adbe04df6",
    ),
    "restart-replay.py": (
        BASE,
        "docs/web-control-centre/evidence/state-restart-windows-v1/restart-replay.py",
        "f39648926296d6db77cd9c7b40bd8406ddf32fd60da0feb97b9b1cb048aa13dd",
    ),
    "restart-replay-v2.py": (
        BASE,
        "docs/web-control-centre/evidence/state-restart-windows-v1/restart-replay-v2.py",
        "49ed3922073f0800885079b880e18d66bd18f8fb078c49b2c4ee73d6e84f33d6",
    ),
}


def load():
    for name, (_, _, expected) in INPUTS.items():
        assert sha256((CACHE / name).read_bytes()).hexdigest() == expected
    original = (CACHE / "original-driver.py").read_bytes().decode()
    old = 'HELPERS = ROOT / "docs/web-control-centre/evidence/state-restart-windows-v1"'
    new = "HELPERS = Path(" + repr(CACHE.as_posix()) + ")"
    assert original.count(old) == 1
    source = original.replace(old, new)
    before, after = ast.parse(original), ast.parse(source)
    indices = [i for i, node in enumerate(before.body)
               if isinstance(node, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == "HELPERS" for t in node.targets)]
    assert len(indices) == 1
    restored = copy.deepcopy(after)
    restored.body[indices[0]] = copy.deepcopy(before.body[indices[0]])
    assert ast.dump(before, include_attributes=False) == ast.dump(restored, include_attributes=False)
    namespace = {"__name__": "immutable_paired_driver", "__file__": str(SCRIPT)}
    exec(compile(source, str(SCRIPT), "exec"), namespace)
    assert namespace["ROOT"] == ROOT and namespace["SCRIPT"] == SCRIPT
    assert namespace["HELPERS"] == CACHE
    proof = {
        "original_driver_sha256": INPUTS["original-driver.py"][2],
        "literal_replacements": 1,
        "only_changed_ast_region": "HELPERS_assignment",
        "all_other_ast_equal": True,
        "original13_controls_and_journey_oracles_unchanged": True,
        "adapted_driver_sha256": sha256(source.encode()).hexdigest(),
        "wrapper_file_child_command_binding": True,
        "repository_ROOT_preserved": True,
    }
    return namespace, proof


def materialize():
    """Explicit custody phase, never called by pure/preflight/parent/children."""
    assert sys.dont_write_bytecode and not CACHE.exists()
    CACHE.mkdir(exist_ok=False)
    records = {}
    git = ["git", "-c", "safe.directory=" + ROOT.as_posix(),
           "-c", "core.commitGraph=false", "-C", str(ROOT)]
    for name, (commit, path, expected) in INPUTS.items():
        raw = subprocess.check_output(git + ["cat-file", "blob", commit + ":" + path])
        assert sha256(raw).hexdigest() == expected
        (CACHE / name).write_bytes(raw)
        assert (CACHE / name).read_bytes() == raw
        records[name] = {"commit": commit, "path": path, "sha256": expected,
                         "bytes": len(raw), "exact_readback": True}
    _, proof = load()
    # Public evidence goes to stdout, not a fourth cache file.
    return {"status": "PASS_CUSTODY", "phase": "materialization_before_pure",
            "git_read_subprocesses": 3, "server_processes": 0,
            "cache_files": 3, "raw_inputs": records, "binding_proof": proof}


def main():
    if sys.argv[1:] == ["--materialize"]:
        print(json.dumps(materialize(), indent=2))
        return 0
    namespace, _ = load()
    return namespace["main"]()


if __name__ == "__main__":
    raise SystemExit(main())
