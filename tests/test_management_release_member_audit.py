"""Frozen oracle: release packaging-member audit (bootstrap-journey gap (a),
2026-12-22).

Oracle-first unit: this file pins the behavior of
scripts/management_release_member_audit.py before/while the module exists: a
pure checker cross-checking the DECLARED release packaging context
(pyproject.toml [tool.setuptools.package-data]) against the ACTUAL packaged
member set on disk, detecting the defect class that caused the live 503 on
2026-12-22 (src/nexus/providers/catalog.json existed on disk but was
undeclared in package-data, so the wheel shipped without it).

Like tests/test_management_release_context_audit.py, these tests run
in-process only: the repo's scripts/safe_pytest.py harness blocks
subprocess.Popen, os.system and os.posix_spawn, so no build, no docker and no
subprocesses are attempted here. The audit is pure TOML text parsing plus
filesystem reads of the package tree; it never inspects a host, never runs a
builder, and grants no build/image/release/wheel authority. Fixture-only
conflict/unknown output: unknown never becomes OK, malformed input fails
closed.
"""
from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

PYPROJECT = REPO_ROOT / "pyproject.toml"
SRC_TREE = REPO_ROOT / "src"

from scripts.management_release_member_audit import (  # noqa: E402
    CONTRACT,
    audit_release_members,
    parse_package_data,
    scan_package_tree,
)

AUTHORITY_FLAGS = ("build_authorized", "image_qualified",
                   "release_authorized", "wheel_qualified")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _assert_no_authority(result) -> None:
    for flag in AUTHORITY_FLAGS:
        assert result[flag] is False, f"{flag} must never be True"


def _make_package(tmp_path: Path, name: str, files: dict[str, str]) -> Path:
    """Create a synthetic package under tmp_path/src/<dotted name>."""
    pkg_dir = tmp_path / "src"
    for part in name.split("."):
        pkg_dir = pkg_dir / part
    pkg_dir.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        target = pkg_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return pkg_dir


# --- Contract identity and authority vocabulary --------------------------------


def test_contract_identity() -> None:
    assert CONTRACT == "nexus.management-release-member-audit/1"


def test_authority_flags_are_always_false_on_every_outcome(tmp_path) -> None:
    """No audit result may claim build, image, release or wheel authority,
    whatever the outcome. Each outcome uses an isolated package root so one
    scenario's findings cannot leak into another's audit."""
    # PASS_SCOPED: fully declared package with all members present.
    pass_root = tmp_path / "pass" / "src"
    pass_root.mkdir(parents=True)
    _make_package(tmp_path / "pass", "cleanpkg",
                  {"__init__.py": "", "data.json": "{}"})
    passed = audit_release_members(
        '[tool.setuptools.package-data]\ncleanpkg = ["data.json"]\n',
        str(pass_root),
    )
    assert passed["outcome"] == "PASS_SCOPED", passed
    _assert_no_authority(passed)

    # CONFLICT: the catalog.json defect class (undeclared on-disk member).
    conflict_root = tmp_path / "conflict" / "src"
    conflict_root.mkdir(parents=True)
    _make_package(tmp_path / "conflict", "conflicpkg",
                  {"__init__.py": "", "catalog.json": "{}"})
    conflict = audit_release_members(
        '[tool.setuptools.package-data]\nconflicpkg = []\n',
        str(conflict_root),
    )
    assert conflict["outcome"] == "CONFLICT", conflict
    _assert_no_authority(conflict)

    # UNKNOWN: declared glob that matches nothing yet, with no undeclared
    # members to muddy the outcome.
    unknown_root = tmp_path / "unknown" / "src"
    unknown_root.mkdir(parents=True)
    _make_package(tmp_path / "unknown", "unknownpkg", {"__init__.py": ""})
    unknown = audit_release_members(
        '[tool.setuptools.package-data]\nunknownpkg = ["*.nonexistent"]\n',
        str(unknown_root),
    )
    assert unknown["outcome"] == "UNKNOWN", unknown
    _assert_no_authority(unknown)

    # BLOCKED: malformed input.
    blocked = audit_release_members(None, str(pass_root))  # type: ignore[arg-type]
    assert blocked["outcome"] == "BLOCKED"
    _assert_no_authority(blocked)


# --- Synthetic defect reproduction: the 2026-12-22 catalog.json class ----------


def test_undeclared_catalog_json_member_is_conflict(tmp_path) -> None:
    """Reproduces the live 503 defect class: README.md + catalog.json on disk,
    package-data declaring only README.md. catalog.json is a non-.py member
    covered by no pattern -> member_undeclared CONFLICT."""
    _make_package(tmp_path, "nexus.providers", {
        "__init__.py": "",
        "README.md": "providers\n",
        "catalog.json": '{"providers": []}',
    })
    result = audit_release_members(
        '[tool.setuptools.package-data]\n"nexus.providers" = ["README.md"]\n',
        str(tmp_path / "src"),
    )
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "release_member_conflicts_found"
    undeclared = [f for f in result["findings"]
                  if f["code"] == "member_undeclared"]
    assert len(undeclared) == 1
    assert undeclared[0]["package"] == "nexus.providers"
    assert undeclared[0]["path"].endswith("catalog.json")
    # README.md is declared, so it must not appear as a finding.
    assert not any(f["path"].endswith("README.md") for f in result["findings"])
    _assert_no_authority(result)


def test_declared_member_missing_is_conflict(tmp_path) -> None:
    """A non-glob package-data pattern naming a file absent on disk is a
    concrete conflict (the wheel would ship a hole the declaration promises)."""
    _make_package(tmp_path, "misspkg", {
        "__init__.py": "",
        "present.json": "{}",
    })
    result = audit_release_members(
        '[tool.setuptools.package-data]\nmisspkg = ["present.json", "missing.json"]\n',
        str(tmp_path / "src"),
    )
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "release_member_conflicts_found"
    missing = [f for f in result["findings"]
               if f["code"] == "declared_member_missing"]
    assert len(missing) == 1
    assert missing[0]["package"] == "misspkg"
    assert missing[0]["path"].endswith("missing.json")
    _assert_no_authority(result)


def test_declared_glob_unmatched_is_unknown_not_conflict(tmp_path) -> None:
    """A glob pattern matching zero files is UNKNOWN: a glob may legitimately
    match nothing yet (future regions, future provider dirs)."""
    _make_package(tmp_path, "globpkg", {
        "__init__.py": "",
        "a.json": "{}",
    })
    result = audit_release_members(
        '[tool.setuptools.package-data]\nglobpkg = ["a.json", "*.nonexistent"]\n',
        str(tmp_path / "src"),
    )
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "insufficient_context_input"
    assert result["findings"] == [
        {"code": "declared_glob_unmatched", "package": "globpkg",
         "path": "*.nonexistent"},
    ]
    _assert_no_authority(result)


def test_glob_crosses_separators_setuptools_style(tmp_path) -> None:
    """'*' crosses path separators: 'sub/manifest.json' is covered by
    '*/manifest.json', and '?' matches exactly one non-separator character."""
    _make_package(tmp_path, "glob2pkg", {
        "__init__.py": "",
        "eu/manifest.json": "{}",
        "x.json": "{}",
    })
    result = audit_release_members(
        '[tool.setuptools.package-data]\nglob2pkg = ["*/manifest.json", "?.json"]\n',
        str(tmp_path / "src"),
    )
    # Both globs match ('*' crosses the separator; '?' matches exactly one
    # non-separator char); no undeclared members remain.
    assert result["outcome"] == "PASS_SCOPED", result
    assert result["findings"] == []


# --- Fail-closed input handling -------------------------------------------------


def test_non_str_pyproject_text_fails_closed(tmp_path) -> None:
    for bad in (None, 123, b"[tool.setuptools]\n", ["x"]):  # type: ignore[list-item]
        result = audit_release_members(bad, str(tmp_path / "src"))
        assert result["outcome"] == "BLOCKED"
        assert result["code"] == "invalid_audit_input"
        assert result["findings"] == []
        _assert_no_authority(result)


def test_malformed_toml_fails_closed(tmp_path) -> None:
    result = audit_release_members(
        "[tool.setuptools.package-data\nbroken = =\n", str(tmp_path / "src"),
    )
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_audit_input"


def test_missing_package_root_fails_closed() -> None:
    text = '[tool.setuptools.package-data]\ndemo = ["a.json"]\n'
    result = audit_release_members(text, "H:/definitely/not/a/real/dir/nexus")
    assert result["outcome"] == "BLOCKED"
    assert result["code"] == "invalid_audit_input"
    _assert_no_authority(result)


def test_parse_package_data_returns_none_on_malformed_toml() -> None:
    assert parse_package_data("[tool.setuptools\nbroken") is None
    assert parse_package_data(None) is None  # type: ignore[arg-type]
    assert parse_package_data(42) is None  # type: ignore[arg-type]


def test_parse_package_data_reads_declared_context() -> None:
    parsed = parse_package_data(
        '[tool.setuptools]\npackage-dir = {"" = "src"}\n'
        '[tool.setuptools.package-data]\n'
        'demo = ["a.json", "sub/*.ovpn"]\n'
    )
    assert parsed is not None
    assert parsed["package_dir"] == "src"
    assert parsed["packages"] == {"demo": ["a.json", "sub/*.ovpn"]}


def test_scan_package_tree_skips_pycache_and_egg_info(tmp_path) -> None:
    _make_package(tmp_path, "skippkg", {"__init__.py": "", "real.json": "{}"})
    pycache = tmp_path / "src" / "skippkg" / "__pycache__"
    pycache.mkdir()
    (pycache / "stale.cpython-312.pyc").write_bytes(b"\x00")
    egg = tmp_path / "src" / "skippkg-1.0.egg-info"
    egg.mkdir()
    (egg / "SOURCES.txt").write_text("x", encoding="utf-8")
    tree = scan_package_tree(str(tmp_path / "src"))
    assert tree == {"skippkg": ["src/skippkg/__init__.py", "src/skippkg/real.json"]}


def test_vcs_metadata_exclusion_is_narrow_dotenv_still_flagged(tmp_path) -> None:
    """The .gitattributes/.gitignore exclusion is name-exact and applies only
    to the member_undeclared check: a package dir holding both .gitattributes
    and .env on disk with no declarations yields exactly ONE finding, the
    member_undeclared for .env. Other dotfiles are never hidden."""
    _make_package(tmp_path, "narrowpkg", {
        "__init__.py": "",
        ".gitattributes": "*.txt -text\n",
        ".env": "SECRET=not-a-value\n",
    })
    result = audit_release_members("[project]\nname = \"x\"\n", str(tmp_path / "src"))
    assert result["outcome"] == "CONFLICT"
    assert result["code"] == "release_member_conflicts_found"
    assert result["findings"] == [
        {"code": "member_undeclared", "package": "narrowpkg",
         "path": "src/narrowpkg/.env"},
    ]
    _assert_no_authority(result)


# --- Real repo context at HEAD ---------------------------------------------------


def test_real_head_packaging_context_no_undeclared_members() -> None:
    """Pin the honest current state of the real packaging context.

    After the name-exact VCS metadata exclusion, no conflicts remain: the
    only findings are the two forward-looking nexus.providers globs that
    legitimately match nothing yet (no .ovpn bytes ship under the license
    hold), which the taxonomy keeps as UNKNOWN findings. If the real context
    instead yields any other shape, this oracle stays as-is and the shape is
    reported — never weakened.
    """
    result = audit_release_members(_read(PYPROJECT), str(SRC_TREE))
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "insufficient_context_input"
    codes = [finding["code"] for finding in result["findings"]]
    assert "member_undeclared" not in codes
    assert "declared_member_missing" not in codes
    assert result["findings"] == [
        {"code": "declared_glob_unmatched", "package": "nexus.providers",
         "path": "*/manifest.json"},
        {"code": "declared_glob_unmatched", "package": "nexus.providers",
         "path": "*/openvpn/*/*.ovpn"},
    ]
    _assert_no_authority(result)


def test_real_head_declares_the_catalog_json_member() -> None:
    """The specific 2026-12-22 defect must stay fixed: catalog.json is
    declared in package-data AND present on disk under the packaged package."""
    parsed = parse_package_data(_read(PYPROJECT))
    assert parsed is not None
    assert "catalog.json" in parsed["packages"].get("nexus.providers", [])
    assert (SRC_TREE / "nexus" / "providers" / "catalog.json").is_file()
    tree = scan_package_tree(str(SRC_TREE))
    assert "src/nexus/providers/catalog.json" in tree.get("nexus.providers", [])
