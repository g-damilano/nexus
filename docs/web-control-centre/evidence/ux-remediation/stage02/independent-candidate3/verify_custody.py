"""Immutable candidate3 custody and bounded HTML review; no Nexus import."""
import difflib
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import zipfile
import zlib

ROOT = Path("G:/NexusQualification/ux-stage02-v1")
RUNTIME = Path("G:/NexusQualification/ux-stage02-runtime")
SOURCE = RUNTIME / "candidate3-source"
INSTALLED = RUNTIME / "candidate3-installed"
WHEEL = RUNTIME / "candidate3-artifacts/nexus_router-0.1.0-py3-none-any.whl"
COMMIT = "16ffc0a1d13ccde1c93ee2de3e51f6b787bd0a78"
PARENT = "96d46e83d53169b6dd3ce602a66800034837be66"
OUT = Path(__file__).resolve().parent
PARAGRAPH = '<p class="nx-muted">Saved intent, runtime lifecycle and service availability are separate evidence.</p>'


def digest(data):
    return hashlib.sha256(data).hexdigest()


OBJECTS = Path("F:/GitHub/nexus/.git/objects")
OBJECT_CACHE = {}


def object_bytes(oid, expected_type):
    """Read immutable loose objects directly: no Git command or repository write."""
    if oid not in OBJECT_CACHE:
        raw = zlib.decompress((OBJECTS / oid[:2] / oid[2:]).read_bytes())
        assert hashlib.sha1(raw).hexdigest() == oid
        header, data = raw.split(b"\0", 1)
        kind, length = header.split(b" ")
        assert len(data) == int(length)
        OBJECT_CACHE[oid] = kind.decode(), data
    kind, data = OBJECT_CACHE[oid]
    assert kind == expected_type
    return data


def committed(path, commit=COMMIT):
    commit_data = object_bytes(commit, "commit")
    tree_id = commit_data.splitlines()[0].removeprefix(b"tree ").decode()
    parts = path.split("/")
    for index, part in enumerate(parts):
        tree = object_bytes(tree_id, "tree")
        position = 0
        entries = {}
        while position < len(tree):
            boundary = tree.index(b"\0", position)
            mode_name = tree[position:boundary]
            name = mode_name.split(b" ", 1)[1].decode()
            entries[name] = tree[boundary + 1:boundary + 21].hex()
            position = boundary + 21
        tree_id = entries[part]
        if index == len(parts) - 1:
            if (OBJECTS / tree_id[:2] / tree_id[2:]).exists():
                return object_bytes(tree_id, "blob")
            # A blob may be packed. Prove candidate materializations against
            # the immutable tree's blob ID instead of reading/decompressing packs.
            roots = [SOURCE, ROOT] if commit == COMMIT else [RUNTIME / "candidate2-source"]
            for root in roots:
                materialized = root / path
                if not materialized.is_file():
                    continue
                raw = materialized.read_bytes()
                for candidate in (raw, raw.replace(b"\r\n", b"\n")):
                    header = f"blob {len(candidate)}\0".encode()
                    if hashlib.sha1(header + candidate).hexdigest() == tree_id:
                        return candidate
            raise AssertionError(("No matching materialization for committed blob", path, tree_id))


class Structure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.nodes = {}
        self.paragraph_contexts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        node = {"tag": tag, "attrs": attrs, "ancestors": [
            n["attrs"].get("id") for n in self.stack if n["attrs"].get("id")]}
        if attrs.get("id"):
            assert attrs["id"] not in self.nodes, "Duplicate ID"
            self.nodes[attrs["id"]] = node
        if tag not in {"area", "base", "br", "col", "embed", "hr", "img",
                       "input", "link", "meta", "param", "source", "track", "wbr"}:
            self.stack.append(node)

    def handle_endtag(self, tag):
        assert self.stack[-1]["tag"] == tag, ("Unexpected HTML nesting", tag)
        self.stack.pop()

    def handle_data(self, data):
        if "Saved intent, runtime lifecycle and service availability are separate evidence." in data:
            self.paragraph_contexts.append([
                n["attrs"].get("id") for n in self.stack if n["attrs"].get("id")])


def cache_package_trees(root, names):
    """Reconstruct exact regular-file package trees, verifying IDs on lookup."""
    nested = {}
    for name in names:
        parts = name.split("/")[1:]
        branch = nested
        for part in parts[:-1]:
            branch = branch.setdefault(part, {})
        data = (root / "src" / name).read_bytes()
        branch[parts[-1]] = hashlib.sha1(f"blob {len(data)}\0".encode() + data).digest()

    def tree(branch):
        entries = []
        for name, child in branch.items():
            is_tree = isinstance(child, dict)
            oid = tree(child) if is_tree else child
            entries.append((name + ("/" if is_tree else ""),
                            (b"40000 " if is_tree else b"100644 ") + name.encode() + b"\0" + oid))
        data = b"".join(value for _, value in sorted(entries))
        oid = hashlib.sha1(f"tree {len(data)}\0".encode() + data).digest()
        OBJECT_CACHE[oid.hex()] = ("tree", data)
        return oid
    tree(nested)


def verify():
    assert b"parent " + PARENT.encode() in object_bytes(COMMIT, "commit").splitlines()
    prefix = "docs/web-control-centre/evidence/ux-remediation/stage02/"
    custody_bytes = committed(prefix + "candidate3-custody.json")
    receipt = committed(prefix + "candidate3-receipt.md")
    custody = json.loads(custody_bytes)
    cache_package_trees(SOURCE, custody["package_sha256"])
    cache_package_trees(RUNTIME / "candidate2-source", custody["package_sha256"])
    assert b"candidate3" in receipt
    assert digest(WHEEL.read_bytes()) == "24809ada002b61c7c064ce682ac778c38cb4a52562eeb26d31ffc72d3d637fd4"
    manifest = {}
    parent_deltas = []
    with zipfile.ZipFile(WHEEL) as archive, zipfile.ZipFile(
        RUNTIME / "candidate2-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    ) as old:
        assert archive.testzip() is None and old.testzip() is None
        assert archive.namelist() == old.namelist()
        wheel_deltas = [n for n in archive.namelist() if archive.read(n) != old.read(n)]
        assert sorted(wheel_deltas) == [
            "nexus/management/static/index.html", "nexus_router-0.1.0.dist-info/RECORD"]
        names = [n for n in archive.namelist() if n.startswith("nexus/") and not n.endswith("/")]
        assert len(names) == 92 and set(names) == set(custody["package_sha256"])
        for name in sorted(names):
            data = committed("src/" + name)
            assert committed(name) == data, ("committed mirror", name)
            if committed("src/" + name, PARENT) != data:
                parent_deltas.append(name)
            assert (SOURCE / "src" / name).read_bytes() == data, ("artifact source", name)
            assert (SOURCE / name).read_bytes() == data, ("artifact mirror", name)
            assert archive.read(name) == data, ("wheel", name)
            assert (INSTALLED / name).read_bytes() == data, ("installed", name)
            manifest[name] = digest(data)
            assert manifest[name] == custody["package_sha256"][name]
        assert parent_deltas == ["nexus/management/static/index.html"]
        entry_name = next(n for n in archive.namelist() if n.endswith(".dist-info/entry_points.txt"))
        entries = archive.read(entry_name)
        assert b"nexus-management = nexus.management.server:main" in entries
        assert entries == (INSTALLED / entry_name).read_bytes()
    canonical = {}
    for name in ("tokens.css", "components.css", "nexus-mark.svg", "icons.svg"):
        data = committed("docs/web-control-centre/design-system/" + name)
        assert data == (INSTALLED / "nexus/management/static" / name).read_bytes()
        assert data == (SOURCE / "docs/web-control-centre/design-system" / name).read_bytes()
        canonical[name] = digest(data)
    manifest_sha = digest(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode())
    assert manifest_sha == "a00d485472a5b81590a5911b21432decaa96a3a4de5f946bad0bc066de915f69"
    harnesses = {}
    for name in (
        "scripts/management_ux_stage02_review_browser.py",
        "scripts/management_diagnostics_browser.py",
        "scripts/management_control_browser.py",
        "scripts/management_browser_smoke.py",
        "tests/test_management_ux_stage02_review.py",
        "tests/test_management_ux_stage02_capacity_counterexamples.py",
    ):
        data = (ROOT / name).read_bytes()
        harnesses[name] = digest(data)
        if name in ("scripts/management_diagnostics_browser.py",
                    "scripts/management_control_browser.py", "scripts/management_browser_smoke.py"):
            assert data.replace(b"\r\n", b"\n") == committed(name)
    assert harnesses["scripts/management_ux_stage02_review_browser.py"] == "92ed27c719e4db9cd2e10ececbb9e09744e28d543a72f4b3cc04520fd208eaa4"
    assert harnesses["tests/test_management_ux_stage02_review.py"] == "36e95d5da2ba430a91c1b4885c2a5c9acd608344c245732c991740eee023efc9"
    assert harnesses["tests/test_management_ux_stage02_capacity_counterexamples.py"] == "4465c7127fa0691513d7ac34b6d456185ed9132eced96f3a228a9f535af0b0ac"
    old_html = committed("src/nexus/management/static/index.html", PARENT).decode()
    html = committed("src/nexus/management/static/index.html").decode()
    assert old_html.count(PARAGRAPH) == html.count(PARAGRAPH) == 1
    diff = list(difflib.ndiff(old_html.splitlines(), html.splitlines()))
    assert [s[2:].strip() for s in diff if s.startswith("- ")] == [PARAGRAPH]
    assert [s[2:].strip() for s in diff if s.startswith("+ ")] == [PARAGRAPH]
    tree = Structure()
    tree.feed(html)
    assert not tree.stack
    assert len(tree.paragraph_contexts) == 1
    assert "advanced-panel" in tree.paragraph_contexts[0]
    assert "hidden" in tree.nodes["advanced-panel"]["attrs"]
    message = tree.nodes["message"]
    assert "workspace" not in message["ancestors"]
    assert message["attrs"]["role"] == "status" and message["attrs"]["aria-live"] == "polite"
    for name in ("refresh", "logout"):
        ancestors = tree.nodes[name]["ancestors"]
        assert "workspace" in ancestors
        assert not any(n in ancestors for n in ("control", "status", "advanced-panel"))
    return {
        "result": "PASS", "commit": COMMIT, "parent": PARENT,
        "snapshot_scope": "Historical product snapshot with replacement HTML, not complete later producer/reviewer tests",
        "committed_src_root_artifact_src_root_wheel_installed_pairs": 92,
        "canonical_assets": canonical,
        "wheel_sha256": digest(WHEEL.read_bytes()),
        "manifest_sorted_compact_sha256": manifest_sha,
        "package_sha256": manifest,
        "wheel_member_deltas_from_candidate2": wheel_deltas,
        "package_deltas_from_parent": parent_deltas,
        "working_harness_and_dependency_sha256": harnesses,
        "committed_producer_custody_sha256": digest(custody_bytes),
        "committed_producer_receipt_sha256": digest(receipt),
        "entrypoint": entries.decode(),
        "html_review": {
            "exact_paragraph_only_relocated": True,
            "single_occurrence_under_initially_hidden_advanced": True,
            "message_outside_workspace_role_status_live_polite": True,
            "refresh_logout_shared_outside_control_status_advanced": True,
            "other_HTML_lines_unchanged": True,
            "source_not_accessibility_execution": True,
            "unified_delta": "".join(difflib.unified_diff(
                old_html.splitlines(True), html.splitlines(True),
                fromfile="candidate2/index.html", tofile="candidate3/index.html")),
        },
        "git_access": "No Git command/operation. Direct read-only zlib/SHA-1 verification of immutable commit/tree/blob objects; packed blob identity proved by hashing materialized bytes against immutable tree blob ID; no repository mutation.",
    }


if __name__ == "__main__":
    import sys
    destination = OUT / sys.argv[1]
    assert not destination.exists()
    destination.write_text(json.dumps(verify(), indent=2), encoding="utf-8")
    print(destination)
