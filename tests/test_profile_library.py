"""Single-profile import with synthetic bytes only; no live VPN or network."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

import pytest

from nexus.management.profile_library import (
    MAX_PROFILE_BYTES, ProfileLibrary, ProfileLibraryError,
)
from nexus.utilities.profile_inventory import ProfileInventory


PROFILE = b"""client
dev tun
proto udp
remote synthetic.invalid 1194
<ca>
SYNTHETIC CA
</ca>
<cert>
SYNTHETIC CERT
</cert>
<key>
PRIVATE SYNTHETIC INLINE KEY
</key>
"""


def test_import_persistent_serializable_and_static_only(tmp_path):
    root = tmp_path / "persistent" / "regions"
    library = ProfileLibrary(root)
    result = library.import_profile("Test Region", "endpoint.ovpn", PROFILE)
    assert result["outcome"] == "imported"
    assert result["reasons"] == []
    record = result["profile"]
    assert record["endpoint_id"] == "Test Region:endpoint"
    assert record["region"] == "Test Region"
    assert record["status"] == "static_valid"
    assert record["connectivity"] == "unverified"
    assert record["profile_sha256"] == sha256(PROFILE).hexdigest()
    assert (root / "Test Region" / "endpoint.ovpn").read_bytes() == PROFILE
    encoded = json.dumps(result)
    assert "PRIVATE" not in encoded
    assert "SYNTHETIC" not in encoded
    records = ProfileLibrary(root).snapshot()
    assert len(records) == 1
    assert records[0]["evidence_sha256"] == record["evidence_sha256"]
    assert records[0]["connectivity"] == "unverified"
    json.dumps(records)
    assert not list(root.rglob("*.tmp"))


def test_snapshot_missing_library_is_read_only(tmp_path):
    root = tmp_path / "missing"
    assert ProfileLibrary(root).snapshot() == []
    assert not root.exists()


@pytest.mark.parametrize("component", [
    "", ".", "..", "../escape", "/absolute", r"C:\drive", "C:drive",
    r"one\two", "one/two", "region:stream", "trailing.", "trailing ",
    " leading", "CON", "nul", "LPT1", "com9", "PRN.more",
    "with\nnewline", "with\rnewline", "with\ttab", "with\x00nul",
    "nonascii-\u00e9", "eight~1", "x" * 129,
])
@pytest.mark.parametrize("field", ["region", "filename"])
def test_bad_components_never_create_library(tmp_path, component, field):
    root = tmp_path / "regions"
    library = ProfileLibrary(root)
    args = {"region": "UK", "filename": "good.ovpn", "content": PROFILE}
    args[field] = component if field == "region" else component + ".ovpn"
    result = library.import_profile(**args)
    assert result["outcome"] == "rejected"
    assert result["profile"] is None
    assert not root.exists()


@pytest.mark.parametrize("filename", [
    "archive.zip", "archive.tar", "profile", ".ovpn", "PROFILE.OVPN",
    "profile.ovpn.exe", "profile.ovpn:stream",
])
def test_only_single_registry_compatible_ovpn_suffix(tmp_path, filename):
    library = ProfileLibrary(tmp_path / "regions")
    result = library.import_profile("UK", filename, PROFILE)
    assert result["outcome"] == "rejected"
    assert result["reasons"] == ["invalid_filename"]


@pytest.mark.parametrize("content, reason", [
    ("not bytes", "content_must_be_bytes"),
    (bytearray(PROFILE), "content_must_be_bytes"),
    (b"x" * (MAX_PROFILE_BYTES + 1), "profile_too_large"),
])
def test_input_bounds_before_directory_creation(tmp_path, content, reason):
    root = tmp_path / "regions"
    result = ProfileLibrary(root).import_profile("UK", "a.ovpn", content)
    assert result["outcome"] == "rejected"
    assert result["reasons"] == [reason]
    assert not root.exists()


@pytest.mark.parametrize("directive, reason", [
    (b"up shell-command", "unsafe_directive"),
    (b"--down shell-command", "unsafe_directive"),
    (b"plugin evil.dll", "unsafe_directive"),
    (b"management localhost 7777", "unsafe_directive"),
    (b"config ../another.ovpn", "unsafe_directive"),
    (b"include another.ovpn", "unsafe_directive"),
    (b"route-up shell-command", "unsafe_directive"),
    (b"script-security 2", "unsafe_directive"),
    (b"auth-user-pass", "credential_prerequisite_unverified"),
    (b"auth-user-pass credentials.txt", "credential_prerequisite_unverified"),
    (b"unimplemented-option yes", "unsupported_directive"),
    (b"tls-crypt missing.key", "dependency_missing"),
    (b"tls-crypt ../escape.key", "unsafe_dependency_path"),
])
def test_validation_hold_does_not_store_profiles(tmp_path, directive, reason):
    root = tmp_path / "regions"
    result = ProfileLibrary(root).import_profile("UK", "a.ovpn", PROFILE + directive + b"\n")
    assert result["outcome"] == "validation_hold"
    assert result["reasons"] == [reason]
    assert result["profile"]["status"] == "blocked"
    assert result["profile"]["connectivity"] == "unverified"
    assert not (root / "UK" / "a.ovpn").exists()
    assert not list(root.rglob("*.tmp"))
    assert "PRIVATE" not in json.dumps(result)


def test_collision_even_identical_bytes_requires_explicit_hash(tmp_path):
    library = ProfileLibrary(tmp_path / "regions")
    first = library.import_profile("UK", "a.ovpn", PROFILE)
    target = library.root / "UK" / "a.ovpn"
    before = target.stat()
    collision = library.import_profile("UK", "a.ovpn", PROFILE)
    assert collision["outcome"] == "conflict"
    assert collision["reasons"] == ["profile_exists"]
    assert target.read_bytes() == PROFILE
    unchanged = library.import_profile(
        "UK", "a.ovpn", PROFILE, expected_sha256=first["profile"]["profile_sha256"].upper(),
    )
    assert unchanged["outcome"] == "unchanged"
    assert target.stat().st_mtime_ns == before.st_mtime_ns
    assert target.stat().st_ino == before.st_ino
    assert not list(library.root.rglob("*.tmp"))


def test_explicit_replacement_and_old_hash_becomes_stale(tmp_path):
    library = ProfileLibrary(tmp_path / "regions")
    first = library.import_profile("UK", "a.ovpn", PROFILE)
    old_hash = first["profile"]["profile_sha256"]
    changed_bytes = PROFILE + b"# approved replacement\n"
    changed = library.import_profile("UK", "a.ovpn", changed_bytes, expected_sha256=old_hash)
    assert changed["outcome"] == "replaced"
    assert changed["profile"]["profile_sha256"] == sha256(changed_bytes).hexdigest()
    assert changed["profile"]["evidence_sha256"] != first["profile"]["evidence_sha256"]
    stale = library.import_profile("UK", "a.ovpn", PROFILE, expected_sha256=old_hash)
    assert stale["outcome"] == "conflict"
    assert stale["reasons"] == ["profile_revision_conflict"]
    assert (library.root / "UK" / "a.ovpn").read_bytes() == changed_bytes


def test_bad_replacement_preserves_original_and_cleans_stage(tmp_path):
    library = ProfileLibrary(tmp_path / "regions")
    first = library.import_profile("UK", "a.ovpn", PROFILE)
    result = library.import_profile(
        "UK", "a.ovpn", PROFILE + b"up evil\n",
        expected_sha256=first["profile"]["profile_sha256"],
    )
    assert result["outcome"] == "validation_hold"
    assert (library.root / "UK" / "a.ovpn").read_bytes() == PROFILE
    assert not list(library.root.rglob("*.tmp"))


@pytest.mark.parametrize("expected", ["", "a" * 63, "g" * 64, 123, True])
def test_invalid_expected_hash(tmp_path, expected):
    root = tmp_path / "regions"
    result = ProfileLibrary(root).import_profile("UK", "a.ovpn", PROFILE, expected)
    assert result["reasons"] == ["invalid_expected_sha256"]
    assert not root.exists()


def test_missing_explicit_replacement_target_is_conflict(tmp_path):
    library = ProfileLibrary(tmp_path / "regions")
    result = library.import_profile("UK", "a.ovpn", PROFILE, "0" * 64)
    assert result["outcome"] == "conflict"
    assert result["reasons"] == ["replacement_target_missing"]
    assert not list(library.root.rglob("*.ovpn"))


@pytest.mark.parametrize("where", ["root", "ancestor", "region", "profile"])
def test_destination_symlinks_rejected_without_touching_target(tmp_path, where):
    outside = tmp_path / "outside"
    outside.mkdir(mode=0o700)
    marker = outside / "a.ovpn"
    marker.write_bytes(b"EXISTING SYNTHETIC CONTENT")
    root = tmp_path / "regions"
    root.mkdir(mode=0o700)
    region = root / "UK"
    region.mkdir(mode=0o700)
    try:
        if where == "root":
            root = tmp_path / "root-link"
            root.symlink_to(outside, target_is_directory=True)
        elif where == "ancestor":
            alias = tmp_path / "alias"
            alias.symlink_to(tmp_path, target_is_directory=True)
            root = alias / "regions"
        elif where == "region":
            (root / "Linked").symlink_to(outside, target_is_directory=True)
            region = root / "Linked"
        else:
            (region / "a.ovpn").symlink_to(marker)
    except OSError:
        pytest.skip("Host does not permit synthetic symlink creation")
    result = ProfileLibrary(root).import_profile(region.name, "a.ovpn", PROFILE)
    assert result["outcome"] == "rejected"
    assert result["reasons"][0] in {"linked_library_path", "unsafe_destination"}
    assert marker.read_bytes() == b"EXISTING SYNTHETIC CONTENT"
    assert not list(outside.glob("*.tmp"))


def test_case_alias_collision_is_not_silent_identity_change(tmp_path):
    library = ProfileLibrary(tmp_path / "regions")
    assert library.import_profile("UK", "Endpoint.ovpn", PROFILE)["outcome"] == "imported"
    region_alias = library.import_profile("uk", "different.ovpn", PROFILE)
    filename_alias = library.import_profile("UK", "endpoint.ovpn", PROFILE)
    assert region_alias["reasons"] == ["case_alias_collision"]
    assert filename_alias["reasons"] == ["case_alias_collision"]
    assert len(library.snapshot()) == 1


def test_changed_file_during_validation_is_not_overwritten(tmp_path, monkeypatch):
    library = ProfileLibrary(tmp_path / "regions")
    first = library.import_profile("UK", "a.ovpn", PROFILE)
    original_inspect = ProfileInventory.inspect
    target = library.root / "UK" / "a.ovpn"
    changed = PROFILE + b"# concurrent edit\n"

    def inspect(inventory, endpoint):
        result = original_inspect(inventory, endpoint)
        if endpoint.ovpn_path.suffix == ".tmp":
            target.write_bytes(changed)
        return result

    monkeypatch.setattr(ProfileInventory, "inspect", inspect)
    result = library.import_profile("UK", "a.ovpn", PROFILE, first["profile"]["profile_sha256"])
    assert result["outcome"] == "conflict"
    assert target.read_bytes() == changed
    assert not list(library.root.rglob("*.tmp"))


def test_late_new_file_collision_does_not_clobber(tmp_path, monkeypatch):
    library = ProfileLibrary(tmp_path / "regions")
    original_inspect = ProfileInventory.inspect
    target = library.root / "UK" / "a.ovpn"

    def inspect(inventory, endpoint):
        result = original_inspect(inventory, endpoint)
        if endpoint.ovpn_path.suffix == ".tmp":
            target.write_bytes(b"CONCURRENT SYNTHETIC FILE")
        return result

    monkeypatch.setattr(ProfileInventory, "inspect", inspect)
    result = library.import_profile("UK", "a.ovpn", PROFILE)
    assert result["outcome"] == "conflict"
    assert target.read_bytes() == b"CONCURRENT SYNTHETIC FILE"


def test_atomic_replace_failure_preserves_original(tmp_path, monkeypatch):
    library = ProfileLibrary(tmp_path / "regions")
    first = library.import_profile("UK", "a.ovpn", PROFILE)

    def fail(*_args, **_kwargs):
        raise PermissionError("PRIVATE EXCEPTION MUST NOT LEAK")

    monkeypatch.setattr(os, "replace", fail)
    result = library.import_profile(
        "UK", "a.ovpn", PROFILE + b"# replacement\n", first["profile"]["profile_sha256"],
    )
    assert result["outcome"] == "rejected"
    assert result["reasons"] == ["profile_write_failed"]
    assert (library.root / "UK" / "a.ovpn").read_bytes() == PROFILE
    assert "PRIVATE" not in json.dumps(result)
    assert not list(library.root.rglob("*.tmp"))


def test_final_atomic_publication_does_not_clobber_late_file(tmp_path, monkeypatch):
    library = ProfileLibrary(tmp_path / "regions")
    target = library.root / "UK" / "a.ovpn"
    operation = "rename" if os.name == "nt" else "link"
    original_publish = getattr(os, operation)

    def collide(source, destination):
        target.write_bytes(b"LATE SYNTHETIC FILE")
        return original_publish(source, destination)

    monkeypatch.setattr(os, operation, collide)
    result = library.import_profile("UK", "a.ovpn", PROFILE)
    assert result["outcome"] == "conflict"
    assert target.read_bytes() == b"LATE SYNTHETIC FILE"
    assert not list(library.root.rglob("*.tmp"))


def test_new_existing_dependency_reuse_and_freshness(tmp_path):
    library = ProfileLibrary(tmp_path / "regions")
    library.import_profile("UK", "first.ovpn", PROFILE)
    dependency = library.root / "UK" / "existing.key"
    dependency.write_bytes(b"SYNTHETIC EXISTING KEY")
    data = PROFILE + b"tls-crypt existing.key\n"
    result = library.import_profile("UK", "second.ovpn", data)
    assert result["outcome"] == "imported"
    old = next(r for r in library.snapshot() if r["endpoint_id"] == "UK:second")
    dependency.write_bytes(b"SYNTHETIC CHANGED KEY")
    new = next(r for r in library.snapshot() if r["endpoint_id"] == "UK:second")
    assert old["profile_sha256"] == new["profile_sha256"]
    assert old["evidence_sha256"] != new["evidence_sha256"]
    assert "SYNTHETIC" not in json.dumps(new)


def test_dependency_changes_between_checks_hold_import(tmp_path, monkeypatch):
    library = ProfileLibrary(tmp_path / "regions")
    library.import_profile("UK", "first.ovpn", PROFILE)
    dependency = library.root / "UK" / "existing.key"
    dependency.write_bytes(b"SYNTHETIC KEY ONE")
    original_inspect = ProfileInventory.inspect
    count = 0

    def inspect(inventory, endpoint):
        nonlocal count
        result = original_inspect(inventory, endpoint)
        if endpoint.ovpn_path.suffix == ".tmp":
            count += 1
            if count == 1:
                dependency.write_bytes(b"SYNTHETIC KEY TWO")
        return result

    monkeypatch.setattr(ProfileInventory, "inspect", inspect)
    result = library.import_profile("UK", "second.ovpn", PROFILE + b"tls-crypt existing.key\n")
    assert result["outcome"] == "validation_hold"
    assert result["reasons"] == ["inputs_changed_during_import"]
    assert not (library.root / "UK" / "second.ovpn").exists()


def test_concurrent_instances_do_not_overwrite_each_other(tmp_path):
    root = tmp_path / "regions"
    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(
            lambda suffix: ProfileLibrary(root).import_profile("UK", "a.ovpn", PROFILE + suffix),
            [b"# one\n", b"# two\n"],
        ))
    assert sorted(result["outcome"] for result in results) == ["conflict", "imported"]
    accepted = next(result for result in results if result["outcome"] == "imported")
    assert sha256((root / "UK" / "a.ovpn").read_bytes()).hexdigest() == accepted["profile"]["profile_sha256"]


@pytest.mark.skipif(os.name != "posix", reason="POSIX permission semantics only")
def test_new_directories_and_profiles_private_existing_permissions_untouched(tmp_path):
    library = ProfileLibrary(tmp_path / "new" / "nested" / "regions")
    result = library.import_profile("UK", "a.ovpn", PROFILE)
    assert result["outcome"] == "imported"
    for path in [library.root.parent, library.root, library.root / "UK"]:
        assert stat.S_IMODE(path.stat().st_mode) == 0o700
    assert stat.S_IMODE((library.root / "UK" / "a.ovpn").stat().st_mode) == 0o600
    library.root.chmod(0o755)
    result = library.import_profile("UK", "b.ovpn", PROFILE)
    assert result["outcome"] == "rejected"
    assert result["reasons"] == ["library_directory_must_be_private"]
    assert stat.S_IMODE(library.root.stat().st_mode) == 0o755
    assert len(library.snapshot()) == 1  # existing inventory remains read-only


def test_snapshot_linked_library_is_safe_error(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    linked = tmp_path / "linked"
    try:
        linked.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("Host does not permit synthetic symlink creation")
    with pytest.raises(ProfileLibraryError, match="linked_library_path"):
        ProfileLibrary(linked).snapshot()
