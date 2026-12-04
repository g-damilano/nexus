"""Exact artifact custody and closed declared-delta source normalization."""
import configparser
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tomllib
from zipfile import ZipFile

OWN = Path(__file__).resolve().parent
ROOT = OWN.parent
RUNTIME = Path("G:/NexusQualification/workspace-economy-runtime-v2")
SOURCE = RUNTIME / "candidate6-source"
INSTALLED = RUNTIME / "candidate6-installed"
COMMIT = "ba01a78bfc882ec6282d08186dbf515dddfc49e7"
REPO = "G:/NexusQualification/workspace-economy-v2"
SPANS = [
    (b'if (event.key === "Enter" && !["BUTTON", "SUMMARY"].includes(event.target.tagName)) event.preventDefault();',
     b'if (event.key === "Enter" && event.target.tagName !== "BUTTON") event.preventDefault();'),
    (b"function restoreEndpointFocus(key, reveal = false) {", b"function restoreEndpointFocus(key) {"),
    (b'  if (node && !node.disabled && node.getClientRects().length) node.focus({preventScroll: !reveal});\n'
     b'  else $("endpoint-search").focus({preventScroll: !reveal});',
     b'  if (node && !node.disabled && node.getClientRects().length) node.focus({preventScroll: true});\n'
     b'  else $("endpoint-search").focus({preventScroll: true});'),
    (b"restoreEndpointFocus(libraryReturnFocus.selectionKey, true);",
     b"restoreEndpointFocus(libraryReturnFocus.selectionKey);"),
]
CSS = b".nx :is(#editor,#library) :is(button,input,select,textarea,summary,[tabindex]) {scroll-margin-block:var(--nx-space-2)}\n"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def tree(commit):
    raw = subprocess.check_output(["git", "-C", REPO, "-c", f"safe.directory={REPO}",
        "-c", "core.commitGraph=false", "-c", "core.autocrlf=false", "-c", "core.eol=lf",
        "archive", "--format=tar", commit, "src/nexus", "nexus", "pyproject.toml"])
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        return {m.name: archive.extractfile(m).read() for m in archive if m.isfile()}


def normalize(app, css, old):
    for new, prior in SPANS:
        assert app.count(new) == 1
        app = app.replace(new, prior, 1)
    assert css.count(CSS) == 1
    css = css.replace(CSS, b"", 1)
    assert app == old["src/nexus/management/static/app.js"]
    assert css == old["src/nexus/management/static/style.css"]
    return True


def verify(controls=False):
    assert sha((ROOT / "replay_v2.py").read_bytes()) == "d159d3a0914ee425fd9f6f731f436a3079ab9ea2a96fa647a9182642097a7bb3"
    assert sha((ROOT / "candidate3-review-v1/t6.py").read_bytes()) == "ac942d7dd131d3abfe06b3a58b7b75ae8ecbacc1ecc495a3ca8b514e1fca5036"
    assert sha((ROOT / "freeze-manifest.json").read_bytes()) == "757201b805b90a37956a45f1fd9f8fef3b8b43fa30ce261654667b48811616d5"
    # Old evidence remains immutable; controls are only hash-verified, not rerun.
    for directory in [ROOT / "public-packet-v3", ROOT / "candidate3-review-v1/public-packet"]:
        for name, expected in json.loads((directory / "packet-manifest.json").read_bytes()).items():
            assert sha((directory / name).read_bytes()) == expected
    proof_path = RUNTIME / "candidate6-source-proof.json"
    assert sha(proof_path.read_bytes()) == "19f5a9b9d209f50f3a4cb08c775bb3a305a617d2a111560c0b4e08bb280a24b5"
    proof = json.loads(proof_path.read_bytes())
    assert proof["source_commit"] == COMMIT
    assert proof["archive_configs"] == {"core.autocrlf": "false", "core.eol": "lf"}
    files = {p.relative_to(SOURCE).as_posix() for p in SOURCE.rglob("*") if p.is_file()}
    assert files == set(proof["files"]) and len(files) == 2992
    for n, row in proof["files"].items():
        raw = (SOURCE / n).read_bytes()
        assert sha(raw) == row["sha256"], n
        assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"], n
    manifest = json.loads((SOURCE / "docs/web-control-centre/evidence/workspace-economy-v1/package-candidate6.json").read_bytes())
    package = manifest["package_sha256"]
    assert len(package) == 93
    compact = sha(json.dumps(package, sort_keys=True, separators=(",", ":")).encode())
    assert compact == "6b6407bbaf9011339003b9586d1a94f8119d85f1a200cc1409f3e271449b8dfc"
    current, old = tree(COMMIT), tree("a71bfa457f143054fa29b1ed4b7731f9fa48637f")
    changed = sorted(n for n in package if current["src/" + n] != old["src/" + n])
    assert changed == ["nexus/management/static/app.js", "nexus/management/static/style.css"]
    app, css = current["src/" + changed[0]], current["src/" + changed[1]]
    normalize(app, css, old)
    if controls:
        mutations = [
            ("app", b'"BUTTON", "SUMMARY"', b'"BUTTON", "SUMMARY", "INPUT"'),
            ("app", b"reveal = false", b"reveal = true"),
            ("app", b"restoreEndpointFocus(focusKey);", b"restoreEndpointFocus(focusKey, true);"),
            ("app", b"restoreEndpointFocus(key);", b"restoreEndpointFocus(key, true);"),
            ("app", b"!key || busy || !draft", b"!key || !draft"),
            ("app", b"item.dataset.selectionKey === key", b"true"),
            ("app", b'$("endpoint-search").focus({preventScroll: !reveal})',
             b'$("endpoint-search").focus({preventScroll: false})'),
            ("css", CSS, b""),
            ("css", CSS, CSS.replace(b":is(#editor,#library)", b"body")),
            ("css", CSS, CSS.replace(b"var(--nx-space-2)", b"0")),
        ]
        result = {}
        for i, (kind, before, after) in enumerate(mutations, 1):
            raw = app if kind == "app" else css
            assert raw.count(before) == 1
            mutated = raw.replace(before, after, 1)
            try:
                normalize(mutated if kind == "app" else app, mutated if kind == "css" else css, old)
            except AssertionError:
                result[f"new-normalizer-negative-{i}"] = True
            else:
                raise AssertionError("Normalizer accepted undeclared delta")
        dest = OWN / "normalizer-controls.json"
        assert not dest.exists()
        dest.write_text(json.dumps(dict(positive=True, negatives=result,
            scope="new closed-span artifact normalizer only; old12+17 NOT_RERUN"), indent=2), encoding="utf-8")
    assert {p.relative_to(INSTALLED).as_posix() for p in (INSTALLED / "nexus").rglob("*") if p.is_file()} == set(package)
    wheel = RUNTIME / "candidate6-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    wheel_hash = sha(wheel.read_bytes())
    assert wheel_hash == "8edb4eba141d9b2ceba26c86c959a47612e7da820256d036e635541b8402a8d1"
    with ZipFile(wheel) as archive:
        assert {n for n in archive.namelist() if n.startswith("nexus/")} == set(package)
        for n, expected in package.items():
            raw = current["src/" + n]
            assert raw == current[n] == (SOURCE / "src" / n).read_bytes() == (SOURCE / n).read_bytes()
            assert raw == archive.read(n) == (INSTALLED / n).read_bytes() and sha(raw) == expected, n
        p = configparser.ConfigParser()
        p.read_string(archive.read(next(n for n in archive.namelist() if n.endswith(".dist-info/entry_points.txt"))).decode())
        entries = dict(p["console_scripts"])
    p = configparser.ConfigParser()
    p.read(next(INSTALLED.glob("*.dist-info/entry_points.txt")))
    assert dict(p["console_scripts"]) == entries == manifest["all5_console_entries"]
    assert entries == tomllib.loads(current["pyproject.toml"].decode())["project"]["scripts"] and len(entries) == 5
    return dict(product=COMMIT, raw_files=2992, source_proof_sha256=sha(proof_path.read_bytes()),
        wheel_sha256=wheel_hash, compact93map_sha256=compact, package93=package, entries5=entries,
        source_root_git_wheel_install_equal=True, changed_from_candidate3=changed,
        unchanged_from_candidate3=91, normalized_app_sha256=sha(old["src/" + changed[0]]),
        normalized_css_sha256=sha(old["src/" + changed[1]]),
        statement="Only declared literal deltas normalize; changed functions are NOT byte-equal",
        old_controls="historical NOT_RERUN", viewer="HOLD")


if __name__ == "__main__":
    import sys
    dest = OWN / sys.argv[1]
    assert not dest.exists()
    dest.write_text(json.dumps(verify("--controls" in sys.argv), indent=2), encoding="utf-8")
    print(dest)
