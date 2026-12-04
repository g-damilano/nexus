"""Read-only Git acquisition and artifact binding; never edits either worktree."""
from hashlib import sha1, sha256
import json
from pathlib import Path
import shutil
import subprocess
import tomllib
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
PRODUCT = "a64f9226a2b260432a74c8158fe86d31c8fdd4bd"
BATCH = "a14c621edae943ea5305a385434abf9e2618ccf7"
OWNER = "ba01a78bfc882ec6282d08186dbf515dddfc49e7"
REPO = "G:/NexusQualification/integrate-ux-docker-v1"
GIT = ["git", "-c", "safe.directory=" + REPO, "-c", "core.commitGraph=false",
       "-c", "core.autocrlf=false", "-c", "core.eol=lf", "-C", REPO]


def git(*args):
    return subprocess.check_output(GIT + list(args))


def put(path, raw):
    assert not path.exists(), path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


def main():
    source, build = ROOT / "source", ROOT / "build-source"
    archive = ROOT / "source-a64-raw-lf.zip"
    assert not source.exists() and not build.exists() and not archive.exists()
    assert git("rev-parse", PRODUCT).decode().strip() == PRODUCT
    packet = Path("G:/NexusQualification/workspace-independent-v1/candidate6-review-v1/a02-independent-candidate6-v1.zip")
    assert sha256(packet.read_bytes()).hexdigest() == "eb5fc841d79ee3e484fa39edd3f62281e3ef8d1d2f4bb389565620054831587a"
    recovered = ROOT / "original"
    assert not recovered.exists()
    with ZipFile(packet) as z:
        for name in z.namelist():
            assert not Path(name).is_absolute() and ".." not in Path(name).parts
        z.extractall(recovered)
    members = json.loads((recovered / "packet-manifest.json").read_bytes())
    assert len(members) == 31
    for name, expected in members.items():
        assert sha256((recovered / name).read_bytes()).hexdigest() == expected, name

    subprocess.run(GIT + ["archive", "--format=zip", "--output=" + str(archive), PRODUCT], check=True)
    entries = {}
    for row in git("ls-tree", "-rz", "--full-tree", PRODUCT).split(b"\0"):
        if row:
            meta, name = row.split(b"\t", 1)
            mode, kind, blob = meta.decode().split()
            assert kind == "blob" and mode in {"100644", "100755"}
            entries[name.decode()] = {"git_blob": blob, "mode": mode}
    with ZipFile(archive) as z:
        assert {n for n in z.namelist() if not n.endswith("/")} == set(entries)
        z.extractall(source)
    for name, row in entries.items():
        raw = (source / name).read_bytes()
        assert sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"], name
        row.update(sha256=sha256(raw).hexdigest(), bytes=len(raw))
    assert len(entries) == 3441
    proof = dict(source_commit=PRODUCT, archive_configs={"core.autocrlf":"false","core.eol":"lf"},
        archive_sha256=sha256(archive.read_bytes()).hexdigest(), full_raw_files=len(entries), files=entries)
    put(ROOT / "raw-source-proof.json", (json.dumps(proof, indent=2) + "\n").encode())

    projection_path = "docs/web-control-centre/evidence/a02-integration-v1/projection.json"
    raw = (source / projection_path).read_bytes()
    assert sha256(raw).hexdigest() == "2371d15438c2c473e28cdc1b8fd9bf108d288a9b743872202935061adffc1573"
    projection = json.loads(raw)
    ui_paths = {"nexus/management/static/" + n for n in projection["files"]}
    closure = {}
    for name, row in projection["files"].items():
        path = "src/nexus/management/static/" + name
        current = (source / path).read_bytes()
        assert sha256(current).hexdigest() == row["projected_sha256"]
        inverse, owner_inverse = current.decode(), git("show", OWNER + ":" + path).decode()
        for delta in reversed(row["deltas"]):
            assert inverse.count(delta["after"]) == 1
            assert owner_inverse.count(delta["after"]) == 1
            inverse = inverse.replace(delta["after"], delta["before"], 1)
            owner_inverse = owner_inverse.replace(delta["after"], delta["before"], 1)
        assert inverse.encode() == git("show", projection["parent"] + ":" + path)
        assert owner_inverse.encode() == git("show", projection["owner_base"] + ":" + path)
        assert sha256(inverse.encode()).hexdigest() == row["baseline_sha256"]
        closure[name] = dict(projected_sha256=row["projected_sha256"], inverse_sha256=row["baseline_sha256"],
                             exact_delta_count=len(row["deltas"]), owner_inverse_exact=True)
    assert [closure[n]["exact_delta_count"] for n in ("app.js","index.html","style.css")] == [8,5,1]

    package = {}
    for p in sorted((source / "src/nexus").rglob("*")):
        if p.is_file():
            path = p.relative_to(source / "src").as_posix()
            raw = p.read_bytes()
            assert raw == (source / path).read_bytes()
            if path not in ui_paths:
                assert raw == git("show", BATCH + ":src/" + path) == git("show", BATCH + ":" + path), path
            package[path] = sha256(raw).hexdigest()
    assert len(package) == 93 and len(set(package) - ui_paths) == 90
    assert b'"/api/events"' not in (source / "src/nexus/management/static/app.js").read_bytes()
    entries5 = tomllib.loads((source / "pyproject.toml").read_text(encoding="utf-8"))["project"]["scripts"]
    assert len(entries5) == 5
    put(ROOT / "package-manifest.json", (json.dumps(dict(product_source=PRODUCT, package_sha256=package,
        actual5_console_declarations=entries5, qualified_batch_baseline=BATCH,
        unchanged_other90_exact_to_batch=True, projection=closure,
        viewer_and_startup_not_transplanted="Exact inverse parent A01 plus declared A02-only delta",
        scope="New selective combined artifact, not owner wheel"), indent=2) + "\n").encode())

    # Exact existing modules, not product code or a new framework.
    bridge = ROOT / "bridge/scripts"
    put(bridge / "__init__.py", b"")
    helper_rows = {}
    for name in ("management_browser_smoke.py", "management_control_browser.py",
                 "management_diagnostics_browser.py", "management_ux_oracles.py"):
        path = "scripts/" + name
        raw = (source / path).read_bytes()
        assert raw == git("show", OWNER + ":" + path)
        put(bridge / name, raw)
        helper_rows[path] = dict(commit=PRODUCT, sha256=sha256(raw).hexdigest(), qualified_owner_bytes_equal=True)
    name = "scripts/workspace_economy_browser.py"
    raw = git("show", OWNER + ":" + name)
    put(bridge / "workspace_economy_browser.py", raw)
    helper_rows[name] = dict(commit=OWNER, sha256=sha256(raw).hexdigest(),
        usage="Only unchanged key helper; no producer exercise/fixture/viewer/denial probe")
    put(ROOT / "helper-bindings.json", (json.dumps(helper_rows, indent=2) + "\n").encode())
    shutil.copytree(source, build)
    print("Verified immutable", PRODUCT, "raw", len(entries), "package93/mirror93/other90/entry5; projection exact")


if __name__ == "__main__":
    main()
