"""Candidate5 affected-artifact custody and exact candidate4 package delta."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib
import zipfile

ROOT = Path("G:/NexusQualification/ux-stage05-v1")
RUN = Path("G:/NexusQualification/ux-stage05-runtime")
PRIVATE = Path("G:/NexusQualification/ux-independent-stage05-v1/candidate5")
OUT = Path(__file__).parent
COMMIT = "b2a927ddad58a9f7c4451d5f1e6dbb21a80d2b82"
sha = lambda b: hashlib.sha256(b).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-c", "safe.directory=" + ROOT.as_posix(), *args], cwd=ROOT)


def main():
    phase = sys.argv[1]
    assert phase in ("before", "after")
    PRIVATE.mkdir(exist_ok=True)
    prior = json.loads((OUT.parent / "independent-candidate4/custody-before.json").read_text())
    wheel = RUN / "candidate5-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert sha(wheel.read_bytes()) == "4cbb57d4323fc25132ac5fdcf60507eec37ef7be8fcd1702ba3bf4ff38416a64"
    assert git("show", "-s", "--format=%P", COMMIT).decode().strip() == prior["commit"]
    pairs = {}
    with zipfile.ZipFile(wheel) as z:
        names = sorted(n for n in z.namelist() if n.startswith("nexus/") and not n.endswith("/"))
        assert len(names) == 92 and set(names) == set(prior["package_sha256"])
        for name in names:
            raw = git("show", COMMIT + ":src/" + name)
            assert raw == git("show", COMMIT + ":" + name) == z.read(name)
            assert raw == (RUN / "candidate5-source/src" / name).read_bytes()
            assert raw == (RUN / "candidate5-source" / name).read_bytes()
            assert raw == (RUN / "candidate5-installed" / name).read_bytes()
            pairs[name] = sha(raw)
            if phase == "before" and name == "nexus/management/configuration.py":
                p = PRIVATE / "configuration.py"
                assert not p.exists()
                p.write_bytes(raw)
        ep = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
        entry = z.read(ep)
        assert entry == (RUN / "candidate5-installed" / ep).read_bytes()
        entries = dict(line.split(" = ", 1) for line in entry.decode().splitlines() if " = " in line)
        assert entries == prior["entrypoints"] == tomllib.loads(git("show", COMMIT + ":pyproject.toml").decode())["project"]["scripts"]
        assert len(entries) == 5
    changed = [n for n in pairs if pairs[n] != prior["package_sha256"][n]]
    assert changed == ["nexus/management/configuration.py"]
    declared = json.loads(git("show", COMMIT + ":docs/web-control-centre/evidence/ux-remediation/stage05/candidate5-custody.json"))
    assert declared["package_sha256"] == pairs
    assert declared["package_manifest_sha256"] == "1fd21357e0b608c8a6d6906362e367977ae60c7e00f0c4cecce8971252c8ec69"
    seams = {}
    for name, digest in prior["seams"].items():
        seams[name] = sha((ROOT / "scripts" / name).read_bytes().replace(b"\r\n", b"\n"))
        assert seams[name] == digest
    result = dict(commit=COMMIT, wheel_sha256=sha(wheel.read_bytes()), package_sha256=pairs,
                  entrypoints=entries, declared_manifest_sha256=declared["package_manifest_sha256"],
                  changed_package_paths_from_candidate4=changed, seams=seams)
    if phase == "after":
        assert result == json.loads((OUT / "custody-before.json").read_text())
    dest = OUT / ("custody-" + phase + ".json")
    assert not dest.exists()
    dest.write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print(str(dest), sha(dest.read_bytes()))


if __name__ == "__main__":
    main()
