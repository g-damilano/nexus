"""Full bundle Git/blob/SHA custody and unchanged core/auth/application identity."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = Path("G:/NexusQualification/deployment-mount-preflight-v1")
COMMIT = "eabd6602fae55438873309178ef85b2d1416a747"
PACKAGE = Path("G:/NexusQualification/creation-candidate-private-v1/frozen-package-v2")
sha = lambda b: hashlib.sha256(b).hexdigest()


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), "-c", "safe.directory=" + REPO.as_posix(),
                                   *args], stderr=subprocess.PIPE)


def main():
    phase = sys.argv[1]
    assert phase in ("before", "after")
    recovered = json.loads((ROOT / "source-manifest.json").read_text())
    bundle = ROOT / "frozen/bundle/Create Nexus"
    raw_manifest = (bundle / "source-manifest.json").read_bytes()
    declared = json.loads(raw_manifest)
    expected = {"CreateNexus.ps1", "CreationLibrary.ps1", "CreationNative.cs", "CreationChecks.ps1", "LaunchCreate.vbs",
                "FirstAccess.ps1", "NativeFirstAccess.cs", "New-FirstAccessCandidate.ps1", "LaunchFirstAccess.vbs",
                "Manage-NexusManagementCandidate.ps1", "Start-NexusManagementCandidate.ps1", "tokens.css", "nexus-mark.svg"}
    assert set(declared["files"]) == expected
    assert declared["purpose"] == "nexus-local-creation-candidate-v1"
    assert declared["base"] == recovered["parent"]
    identities = {}
    with zipfile.ZipFile(PACKAGE / "Create Nexus source.zip") as z:
        assert sha((PACKAGE / "Create Nexus source.zip").read_bytes()) == recovered["zip_sha256"]
        assert len([n for n in z.namelist() if not n.endswith("/")]) == 14
        for name, entry in declared["files"].items():
            raw = (bundle / name).read_bytes()
            assert raw == z.read("Create Nexus/" + name) == (PACKAGE / "Create Nexus" / name).read_bytes()
            assert raw == git("show", COMMIT + ":" + entry["path"])
            assert sha(raw) == entry["sha256"]
            blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            assert blob == entry["blob"] == git("rev-parse", COMMIT + ":" + entry["path"]).decode().strip()
            if not entry["path"].startswith("scripts/creation-v1/"):
                assert raw == git("show", declared["base"] + ":" + entry["path"])
            identities[name] = dict(path=entry["path"], sha256=sha(raw), blob=blob)
        assert raw_manifest == z.read("Create Nexus/source-manifest.json") == (PACKAGE / "Create Nexus/source-manifest.json").read_bytes()
    protected = ["src/nexus", "nexus", "scripts/first-access-v1",
                 "scripts/Manage-NexusManagementCandidate.ps1", "scripts/Start-NexusManagementCandidate.ps1"]
    assert git("diff", "--name-only", declared["base"], COMMIT, "--", *protected) == b""
    auth = {}
    for path in ("src/nexus/management/server.py", "src/nexus/management/bootstrap.py",
                 "src/nexus/management/accounts.py", "src/nexus/management/static/app.js",
                 "src/nexus/management/static/index.html"):
        raw = git("show", COMMIT + ":" + path)
        assert raw == git("show", declared["base"] + ":" + path)
        auth[path] = sha(raw)
    assert identities["FirstAccess.ps1"]["sha256"] == "1d86c49ea85bf3bd246cf4b0cf8fca30ba8d367fa9737c33e2549cd76abd8a2f"
    assert identities["NativeFirstAccess.cs"]["sha256"] == "190320706dd13fcb90d493a694ddf292f188ce7d3a57cc040651553b7982146e"
    for name, entry in recovered["git_files"].items():
        assert sha((ROOT / "frozen" / name).read_bytes()) == entry["sha256"]
    data = dict(commit=COMMIT, parent=declared["base"], zip_sha256=recovered["zip_sha256"],
                manifest_sha256=sha(raw_manifest), fixed_bundle=identities,
                unchanged_auth_application=auth, protected_diff_empty=True)
    if phase == "after":
        assert data == json.loads((ROOT / "custody-before.json").read_text())
    path = ROOT / ("custody-" + phase + ".json")
    assert not path.exists()
    path.write_text(json.dumps(data, indent=2) + "\n")
    print(sha(path.read_bytes()))


if __name__ == "__main__":
    main()
