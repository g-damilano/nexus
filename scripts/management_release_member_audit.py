"""Pure release packaging-member audit: declared package-data vs on-disk members.

Closes bootstrap-journey gap (a) "release_build_context_allowlist_audit": the
2026-12-22 live 503 defect class was src/nexus/providers/catalog.json existing
on disk while being undeclared in pyproject.toml [tool.setuptools.package-data],
so the wheel shipped without it and the management status route failed at
runtime. This module cross-checks the DECLARED release packaging context
([tool.setuptools] package-dir + [tool.setuptools.package-data]) against the
ACTUAL packaged member set on disk under the package root.

Pure functions only: no CLI/main, no subprocess, no sockets, no docker, no
build. Authority flags are always False; a passing scoped audit never
qualifies a wheel, an image or a release. Malformed input fails closed to
BLOCKED; an unmatched declared glob is UNKNOWN, never OK.

Package membership follows setuptools packages.find semantics: a directory
under the package root is a package iff it contains __init__.py; files belong
to the nearest ancestor package (a directory without __init__.py is a data
subtree, not a package). Glob translation is setuptools-style: '*' crosses
path separators (maps to '.*'), '?' matches exactly one non-separator
character (maps to '[^/]'), and every other regex metacharacter (including
'[') is escaped. Patterns are anchored to the whole package-relative path.

VCS metadata exclusion: a file whose basename is exactly ".gitattributes" or
".gitignore" is version-control metadata, not a release payload, and must
never ship in a wheel; such names are skipped in the member_undeclared check
ONLY. The exclusion is name-exact so it cannot hide other dotfiles: an
undeclared ".env" or any other non-git dotfile on disk is still flagged as
member_undeclared. The excluded names are NOT excluded from the declared-side
checks: if someone declares ".gitattributes"/".gitignore" in package-data,
they are checked normally (and a declaration of a name absent on disk is a
declared_member_missing conflict).
"""
from __future__ import annotations

import os
import re
import tomllib

CONTRACT = "nexus.management-release-member-audit/1"

# Directory names/suffixes and file suffixes that never participate in packaging.
_SKIP_DIR_NAMES = ("__pycache__",)
_SKIP_DIR_SUFFIX = ".egg-info"
_SKIP_FILE_SUFFIXES = (".pyc",)

# Characters that make a package-data pattern a glob rather than a plain name.
_GLOB_METACHARS = frozenset("*?[]")

# Basename-exact VCS metadata files: never a release member, skipped in the
# member_undeclared check only (see module docstring). Not a dotfile wildcard.
_VCS_METADATA_BASENAMES = frozenset({".gitattributes", ".gitignore"})

_RESULT_DOMAINS = (
    "declared_members_present",
    "declared_globs_resolved",
    "on_disk_members_declared",
)


def _blocked_result():
    return {
        "contract": CONTRACT,
        "outcome": "BLOCKED",
        "code": "invalid_audit_input",
        "build_authorized": False,
        "image_qualified": False,
        "release_authorized": False,
        "wheel_qualified": False,
        "findings": [],
        "domains": {domain: "UNKNOWN" for domain in _RESULT_DOMAINS},
    }


def parse_package_data(pyproject_text):
    """Extract the declared packaging context from pyproject.toml text.

    Returns {"package_dir": str|None, "packages": {package_name: [pattern, ...]}}
    from [tool.setuptools] package-dir and [tool.setuptools.package-data].
    package_dir is the root mapping value (the "" key of the package-dir table),
    or None when absent. Returns None when the input is not str, the TOML is
    malformed, or the setuptools tables are structurally unusable (fail closed).
    """
    if not isinstance(pyproject_text, str):
        return None
    try:
        data = tomllib.loads(pyproject_text)
    except (tomllib.TOMLDecodeError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    tool = data.get("tool")
    if tool is None:
        tool = {}  # no [tool.*] tables: the project declares no packaging
    if not isinstance(tool, dict):
        return None
    setuptools = tool.get("setuptools")
    if setuptools is None:
        setuptools = {}
    if not isinstance(setuptools, dict):
        return None

    package_dir = setuptools.get("package-dir")
    if package_dir is not None:
        if not isinstance(package_dir, dict):
            return None
        root = package_dir.get("")
        if root is not None and not isinstance(root, str):
            return None
        package_dir = root

    raw_packages = setuptools.get("package-data")
    if raw_packages is None:
        raw_packages = {}
    if not isinstance(raw_packages, dict):
        return None
    packages: dict[str, list[str]] = {}
    for name, patterns in raw_packages.items():
        if not isinstance(name, str):
            return None
        if not isinstance(patterns, list) or not all(
            isinstance(pattern, str) for pattern in patterns
        ):
            return None
        packages[name] = list(patterns)
    return {"package_dir": package_dir, "packages": packages}


def _is_skipped_dir_name(name: str) -> bool:
    return name in _SKIP_DIR_NAMES or name.endswith(_SKIP_DIR_SUFFIX)


def scan_package_tree(package_root):
    """Map every package under package_root to its context-relative members.

    Returns {package_name: [context-relative file paths]} where package_name is
    the dotted package path relative to package_root (a directory under
    package_root is a package iff it contains __init__.py, matching setuptools
    packages.find; "nexus.providers" for <package_root>/nexus/providers with
    __init__.py) and each file path is relative to the parent of package_root
    (the project context root, e.g. "src/nexus/providers/catalog.json"). A
    file belongs to the nearest ancestor package; a directory without
    __init__.py is a data subtree, not a package. Files directly under
    package_root belong to no package and are not listed.

    Skipped entirely: __pycache__ directories, *.pyc files, *.egg-info
    directories, and any path containing those segments. Pure filesystem reads;
    a missing or non-directory package_root yields an empty mapping (the audit
    entry point fails closed on that input instead).
    """
    root = os.fspath(package_root)
    if not isinstance(root, str):
        return {}
    base = os.path.abspath(root)
    if not os.path.isdir(base):
        return {}
    context_root = os.path.dirname(base)

    # Pass 1: identify package directories (those directly containing
    # __init__.py), skipping excluded segments everywhere in the walk.
    package_prefixes: list[tuple[str, str]] = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(
            name for name in dirnames if not _is_skipped_dir_name(name)
        )
        if "__init__.py" not in filenames:
            continue
        relative = os.path.relpath(dirpath, base)
        if relative == ".":
            continue  # package_root itself: not a package under package_root
        package_name = relative.replace(os.sep, ".")
        package_prefixes.append((os.path.join(dirpath, ""), package_name))

    tree: dict[str, list[str]] = {name: [] for _, name in package_prefixes}
    if not package_prefixes:
        return tree

    # Pass 2: attribute every non-skipped file to its nearest ancestor package.
    # Sorted prefixes: an ancestor sorts before its descendants, so the last
    # matching prefix is the nearest owner.
    package_prefixes.sort()
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(
            name for name in dirnames if not _is_skipped_dir_name(name)
        )
        directory_prefix = os.path.join(dirpath, "")
        owner = None
        for prefix, name in package_prefixes:
            if directory_prefix.startswith(prefix):
                owner = name
        if owner is None:
            continue  # outside every package (e.g. directly under package_root)
        for filename in sorted(filenames):
            if filename.endswith(_SKIP_FILE_SUFFIXES):
                continue
            full = os.path.join(dirpath, filename)
            rel = os.path.relpath(full, context_root).replace(os.sep, "/")
            tree[owner].append(rel)
    for members in tree.values():
        members.sort()
    return tree


def _glob_to_regex(pattern: str) -> str:
    """Translate a setuptools-style package-data pattern to an anchored regex.

    '*' crosses path separators (setuptools semantics; maps to '.*'), '?' maps
    to '[^/]' (one non-separator character), and every other regex
    metacharacter (including '[') is escaped. The result is anchored to the
    whole package-relative path.
    """
    out: list[str] = []
    for ch in pattern:
        if ch == "*":
            out.append(".*")
        elif ch == "?":
            out.append("[^/]")
        elif ch in r"\.+^$(){}|[":
            out.append("\\" + ch)
        else:
            out.append(ch)
    return "^" + "".join(out) + "$"


def _pattern_has_glob(pattern: str) -> bool:
    return any(ch in _GLOB_METACHARS for ch in pattern)


def _pattern_matches(pattern: str, path: str) -> bool:
    return re.compile(_glob_to_regex(pattern)).match(path) is not None


def audit_release_members(pyproject_text, package_root="src"):
    """Audit the declared packaging context against the on-disk package tree.

    pyproject_text: raw pyproject.toml text (non-str / malformed TOML ->
    BLOCKED). package_root: directory holding the package tree (missing or not
    a directory -> BLOCKED).

    Finding classes (each {"code", "package", "path"}):
    - declared_member_missing: a package-data pattern with NO glob
      metacharacters names a file absent on disk under that package's
      directory -> CONFLICT.
    - declared_glob_unmatched: a glob pattern matches zero files on disk ->
      UNKNOWN finding (a glob may legitimately match nothing yet).
    - member_undeclared: a non-.py file on disk under a packaged package is
      not covered by any package-data pattern for that package -> CONFLICT
      (the catalog.json 503 class). Exclusions: .py files, __pycache__,
      *.pyc, *.egg-info, name-exact VCS metadata (.gitattributes/.gitignore),
      and files under a directory a pattern covers.

    Outcome: any CONFLICT finding -> CONFLICT/release_member_conflicts_found;
    else any UNKNOWN finding -> UNKNOWN/insufficient_context_input; else
    PASS_SCOPED/release_member_audit_passed_scoped. No result ever grants
    build, image, release or wheel authority.
    """
    result = _blocked_result()
    if not isinstance(pyproject_text, str):
        return result
    if isinstance(package_root, (str, os.PathLike)):
        root_str = os.fspath(package_root)
    else:
        root_str = None
    if not isinstance(root_str, str) or not os.path.isdir(os.path.abspath(root_str)):
        return result

    parsed = parse_package_data(pyproject_text)
    if parsed is None:
        return result

    tree = scan_package_tree(root_str)
    packages = parsed["packages"]
    root_base = os.path.basename(os.path.abspath(root_str))

    findings: list[dict] = []
    declared_members_present = True
    declared_globs_resolved = True
    on_disk_members_declared = True

    def _package_dir_prefix(package_name: str) -> str:
        # Context-relative directory prefix of a package, e.g. "src/nexus/".
        return root_base + "/" + package_name.replace(".", "/") + "/"

    # Declared side: every declared pattern must resolve against on-disk members.
    for package_name in sorted(packages):
        patterns = packages[package_name]
        if not patterns:
            continue
        prefix = _package_dir_prefix(package_name)
        member_paths = tree.get(package_name, [])
        relative = [
            member[len(prefix):] for member in member_paths
            if member.startswith(prefix)
        ]
        for pattern in patterns:
            matched = [rel for rel in relative if _pattern_matches(pattern, rel)]
            if _pattern_has_glob(pattern):
                if not matched:
                    findings.append({
                        "code": "declared_glob_unmatched",
                        "package": package_name,
                        "path": pattern,
                    })
                    declared_globs_resolved = False
            elif not matched:
                findings.append({
                    "code": "declared_member_missing",
                    "package": package_name,
                    "path": prefix + pattern,
                })
                declared_members_present = False

    # On-disk side: every non-.py member of a packaged package must be covered
    # by some declared pattern for that package (the catalog.json class).
    # Name-exact VCS metadata (.gitattributes/.gitignore) is excluded here
    # only; everything else, including other dotfiles, is flagged.
    for package_name in sorted(tree):
        patterns = packages.get(package_name, [])
        prefix = _package_dir_prefix(package_name)
        for member in tree[package_name]:
            if member.endswith(".py"):
                continue
            if member.rsplit("/", 1)[-1] in _VCS_METADATA_BASENAMES:
                continue
            relative = member[len(prefix):] if member.startswith(prefix) else member
            if not any(_pattern_matches(pattern, relative) for pattern in patterns):
                findings.append({
                    "code": "member_undeclared",
                    "package": package_name,
                    "path": member,
                })
                on_disk_members_declared = False

    domains = {
        "declared_members_present": (
            "OK" if declared_members_present else "CONFLICT"
        ),
        "declared_globs_resolved": (
            "OK" if declared_globs_resolved else "UNKNOWN"
        ),
        "on_disk_members_declared": (
            "OK" if on_disk_members_declared else "CONFLICT"
        ),
    }

    has_conflict = not declared_members_present or not on_disk_members_declared
    has_unknown = not declared_globs_resolved
    findings.sort(key=lambda finding: (finding["code"], finding["package"],
                                        finding["path"]))
    if has_conflict:
        return dict(
            result, outcome="CONFLICT", code="release_member_conflicts_found",
            findings=findings, domains=domains,
        )
    if has_unknown:
        return dict(
            result, outcome="UNKNOWN", code="insufficient_context_input",
            findings=findings, domains=domains,
        )
    return dict(
        result, outcome="PASS_SCOPED", code="release_member_audit_passed_scoped",
        findings=findings, domains=domains,
    )
