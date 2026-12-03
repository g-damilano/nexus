"""Immutable candidate binding and path-only replay adaptation; no runtime/tests."""
import difflib
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent
RUNTIME = Path("G:/NexusQualification/a01-runtime")
APP = "f182380e8bbc2a5b67b06ae48e0d2207a0ed6be9"
REPO = "G:/NexusQualification/ux-stage07-v1"
sha = lambda b: hashlib.sha256(b).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-C", REPO, "-c", "safe.directory=" + REPO, *args],
                                   stderr=subprocess.PIPE)


def put(name, raw):
    path = ROOT / name
    assert not path.exists(), name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


def json_put(name, value):
    put(name, (json.dumps(value, indent=2) + "\n").encode())


def function(raw, name):
    lines = raw.splitlines(keepends=True)
    start = next(i for i, line in enumerate(lines)
                 if re.match(rb"^(?:async )?function " + name.encode() + rb"\(", line))
    end = next((i for i in range(start + 1, len(lines))
                if re.match(rb"^(?:async )?function \w+\(", lines[i])), len(lines))
    return b"".join(lines[start:end])


def custody():
    proof_raw = (RUNTIME / "source-blob-proof.json").read_bytes()
    assert sha(proof_raw) == "3940b163f6a6fbf6c53b2349794cfeae396a6248deaaad5b9f20c8befb34b0c3"
    proof = json.loads(proof_raw)
    tree = {}
    for item in git("ls-tree", "-rz", APP).split(b"\0"):
        if not item:
            continue
        head, path = item.split(b"\t", 1)
        mode, kind, blob = head.decode().split()
        assert kind == "blob"
        tree[path.decode()] = blob
    assert len(proof) == len(tree) == 2819
    assert {r["path"]: r["blob"] for r in proof} == tree
    for row in proof:
        raw = (RUNTIME / "candidate1-source" / row["path"]).read_bytes()
        assert sha(raw) == row["sha256"]
        assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["blob"]
    wheel = RUNTIME / "candidate1-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert sha(wheel.read_bytes()) == "7e84af630c8e7846d683e91b2c9ee0225424daabe36865123465f6c295331519"
    parent = json.loads((RUNTIME / "candidate1-custody.json").read_bytes())
    hashes = {}
    with zipfile.ZipFile(wheel) as z:
        names = sorted(n for n in z.namelist() if n.startswith("nexus/") and not n.endswith("/"))
        assert len(names) == 92
        for name in names:
            raw = z.read(name)
            assert raw == (RUNTIME / "candidate1-source/src" / name).read_bytes()
            assert raw == (RUNTIME / "candidate1-source" / name).read_bytes()
            assert raw == (RUNTIME / "candidate1-installed" / name).read_bytes()
            assert raw == (RUNTIME / "candidate1-build/src" / name).read_bytes()
            assert raw == (RUNTIME / "candidate1-build" / name).read_bytes()
            assert sha(raw) == parent["package_sha256"][name]
            hashes[name] = sha(raw)
        ep = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
        ep_raw = z.read(ep)
        assert ep_raw == (RUNTIME / "candidate1-installed" / ep).read_bytes()
        entries = dict(l.split(" = ", 1) for l in ep_raw.decode().splitlines() if " = " in l)
        assert len(entries) == 5
    baseline = json.loads((BASE / "custody-before.json").read_bytes())["package_sha256"]
    changed = [n for n in names if hashes[n] != baseline[n]]
    assert set(changed) == {"nexus/management/static/app.js", "nexus/runtime.py",
                            "nexus/executors/connection_executor.py"}
    return dict(application=APP, wheel_sha256=sha(wheel.read_bytes()),
                raw_source_files=2819, raw_source_all_Git_blobs_verified=True,
                source_blob_proof_sha256=sha(proof_raw), all92_all5=True,
                build_scope="all92 package bytes verified, NOT a historical pre-build assertion or immutable egg-info claim",
                package_sha256=hashes, entrypoints=entries, changed_from_c340=changed)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        assert sys.argv[1] == "after"
        record = custody()
        assert record == json.loads((ROOT / "custody-before.json").read_bytes())
        json_put("custody-after.json", record)
        print(sha((ROOT / "custody-after.json").read_bytes()))
        raise SystemExit
    assert sha((BASE / "review.json").read_bytes()) == "8efc6699abff3d819a6ed83ec6462e21f1030d1c3ed382daab51e1aa2a903d74"
    assert sha((BASE / "oracle-freeze.md").read_bytes()) == "cd61ab6be09a6569ec5edc285d3ba4cdd14c7017902824a76f47bf9d221e3c43"
    record = custody()
    json_put("custody-before.json", record)
    oracle_files = ("oracle-freeze.md", "REPLAY-PLAN.md", "review.json", "source-boundaries.json")
    for name in oracle_files:
        put("baseline/" + name, (BASE / name).read_bytes())
    for name in ("sampler.py", "sampler-first.py", "evaluate.py", "test_oracles.py", "run-case.ps1"):
        put("baseline/" + name, (BASE / name).read_bytes())
    qualified = json.loads((BASE / "custody-before.json").read_bytes())["qualified_scripts_sha256"]
    qualified.update(json.loads((BASE / "dependency-manifest.json").read_bytes()))
    for name, digest in qualified.items():
        raw = (BASE / "qualified/scripts" / name).read_bytes()
        assert sha(raw) == digest
        put("qualified/scripts/" + name, raw)
    for name in ("evaluate.py", "test_oracles.py"):
        put(name, (BASE / name).read_bytes())
    old = (BASE / "sampler.py").read_text()
    assert sha((BASE / "sampler.py").read_bytes()) == "5c67b445483aedd72a59808e6f7bb1047c897693bc729cd45b17ae1c0586d2b6"
    replacements = {
        "G:/NexusQualification/ux-stage07-runtime/candidate2-installed":
            "G:/NexusQualification/a01-runtime/candidate1-installed",
        "A01 NO_CHANGE composition; canonical installed HTTP/UI": "A01 candidate1 composition; canonical installed HTTP/UI",
        "NO_CHANGE installed canonical2;": "Paired candidate1 installed f182380e;",
        "NO_CHANGE_BASELINE_NOT_CANDIDATE_ACCEPTANCE": "PAIRED_CANDIDATE_OBSERVATIONS_NOT_ACCEPTANCE",
    }
    adapted = old
    for a, b in replacements.items():
        assert adapted.count(a) == 1
        adapted = adapted.replace(a, b)
    put("sampler.py", adapted.encode())
    driver = (BASE / "run-case.ps1").read_text()
    old_install = r"G:\NexusQualification\ux-stage07-runtime\candidate2-installed"
    assert driver.count(old_install) == 1
    adapted_driver = driver.replace(old_install, r"G:\NexusQualification\a01-runtime\candidate1-installed")
    put("run-case.ps1", adapted_driver.encode())
    diff = "".join(difflib.unified_diff(old.splitlines(True), adapted.splitlines(True),
                                      fromfile="baseline/sampler.py", tofile="candidate1/sampler.py"))
    diff += "".join(difflib.unified_diff(driver.splitlines(True), adapted_driver.splitlines(True),
                                       fromfile="baseline/run-case.ps1", tofile="candidate1/run-case.ps1"))
    put("adapter.diff", diff.encode())
    app = (RUNTIME / "candidate1-source/src/nexus/management/static/app.js").read_bytes()
    assert sha(app) == "0710ba6ea91eda4e219d7e7e6f18a045b4500b7d28c11e3b691121e75d0beb5c"
    prior_app = (BASE / "frozen/src/nexus/management/static/app.js").read_bytes()
    pins = {}
    # Exact original boundaries, not author's new expected result.
    for name in ("servicePresentations", "controlBlocker", "requestControl", "healthBadge",
                 "scheduleDiagnosticsExpiry"):
        before, current = function(prior_app, name), function(app, name)
        assert before == current, "policy function drift: " + name
        pins[name] = dict(unchanged=True, sha256=sha(current))
    for name in ("nexus/management/server.py", "nexus/management/service_control.py",
                 "nexus/management/runtime_adapter.py", "nexus/management/diagnostics.py",
                 "nexus/proxy/proxy_controller.py", "nexus/proxy/proxy_executor.py"):
        pins[name] = dict(unchanged=True, sha256=record["package_sha256"][name])
        assert record["package_sha256"][name] == json.loads((BASE / "custody-before.json").read_bytes())["package_sha256"][name]
    json_put("unchanged-boundaries.json", pins)
    put("frozen/app.js", app)
    put("frozen/renderServices.diff", "".join(difflib.unified_diff(
        function(prior_app, "renderServices").decode().splitlines(True),
        function(app, "renderServices").decode().splitlines(True),
        fromfile="c340/renderServices", tofile="f182/renderServices")).encode())
    for name in ("nexus/runtime.py", "nexus/executors/connection_executor.py"):
        old_raw = (Path("G:/NexusQualification/ux-stage07-runtime/candidate2-installed") / name).read_bytes()
        raw = (RUNTIME / "candidate1-installed" / name).read_bytes()
        put("frozen/" + name + ".diff", "".join(difflib.unified_diff(
            old_raw.decode().splitlines(True), raw.decode().splitlines(True),
            fromfile="c340/" + name, tofile="f182/" + name)).encode())
    print("Prepared immutable identity adapter and source custody; no runtime/tests executed")
