"""Offline critical-state backup: settled contract oracles; synthetic files only.

No engine, no network, no deployment. Every oracle here matches the settled
``nexus.management-backup/1`` contract: mandatory admin-auth pair, canonical
``state_recreation._snapshot`` reuse (static-validity gated), lock never copied,
permanent recreation markers retained on success, pending backup marker
rejected, external pin checked before manifest parse, semantic validation on
both creation and verification, POSIX fsync errors raised, and NT/hardlink
capability gates tested with their actual skip reasons (reported via -rs).
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import time
import uuid

import pytest

from nexus.management import state_backup as state_backup_module
from nexus.management.accounts import AccountStore
from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import BootstrapError, instance_lock, prepare_state
from nexus.management.state_backup import (
    BACKUP_MARKER,
    CONTRACT,
    MARKER_BYTES,
    PAYLOAD_DIRECTORY,
    RECREATION_MARKER,
    BackupError,
    create_backup,
    verify_backup,
)
from nexus.utilities.secrets import encrypt_secret

PASSWORD = "synthetic administrator test password"
# Statically valid profile fixture (same bytes as tests/test_state_recreation.py):
# the reused canonical snapshot gate requires ca/cert/key static validity.
PROFILE = (
    b"client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
    b"<ca>\nSYNTHETIC CA\n</ca>\n<cert>\nSYNTHETIC CERT\n</cert>\n"
    b"<key>\nPRIVATE SYNTHETIC KEY\n</key>\nauth-user-pass\n"
)
NOT_STATIC = b"client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"


def canonical(root: Path, *, password: bool = True, profiles: bool = True,
              account: dict | None = None) -> Path:
    state_dir = root / "state"
    prepare_state(state_dir)
    with instance_lock(state_dir):
        pass
    if password:
        AdminAuthentication(state_dir).set_password(PASSWORD)
    if profiles:
        region = state_dir / "profiles" / "North"
        region.mkdir(mode=0o700)
        (region / "alpha.ovpn").write_bytes(PROFILE)
    if account is not None:
        config = json.loads((state_dir / "configuration.json").read_text(encoding="utf-8"))
        config["credentials"] = account
        (state_dir / "configuration.json").write_text(
            json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return state_dir


def managed_account(state_dir: Path) -> dict:
    key = (state_dir / "credential.key").read_bytes().strip()
    return {
        "management_version": 1,
        "fernet_key_file": str(state_dir / "credential.key"),
        "entries": [{
            "endpoint": "North:alpha",
            "username_encrypted": encrypt_secret("synthetic-user", key),
            "password_encrypted": encrypt_secret("synthetic-pass", key),
        }],
    }


def test_backup_round_trip_verifies_and_preserves_bytes(tmp_path):
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    assert result["files"] == 6 and result["profiles"] == 1
    assert verify_backup(destination, result["manifest_sha256"]) == {"files": result["files"]}
    manifest = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["contract"] == CONTRACT == "nexus.management-backup/1"
    assert manifest["profile_directories"] == ["North"]
    # Settled marker oracle: only the in-progress marker is removed; BOTH
    # permanent recreation markers stay and keep the backup startup-blocked.
    assert not (destination / BACKUP_MARKER).exists()
    assert (destination / RECREATION_MARKER).read_bytes() == MARKER_BYTES
    assert (destination / PAYLOAD_DIRECTORY / RECREATION_MARKER).read_bytes() == MARKER_BYTES
    payload = destination / PAYLOAD_DIRECTORY
    assert (payload / "instance-id").read_bytes() == (state / "instance-id").read_bytes()
    assert (payload / "credential.key").read_bytes() == (state / "credential.key").read_bytes()
    assert (payload / "configuration.json").read_bytes() == (state / "configuration.json").read_bytes()
    assert (payload / "profiles" / "North" / "alpha.ovpn").read_bytes() == PROFILE
    assert (payload / "admin-auth.json").read_bytes() == (state / "admin-auth.json").read_bytes()
    assert (payload / "admin-password-required").read_bytes() == b"password-v1\n"


def test_manifest_has_exact_keys_and_lock_is_never_copied(tmp_path):
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    manifest = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest) == {"contract", "instance_id", "source_key_binding",
                             "profile_directories", "files"}
    # The instance lock is kernel lease metadata: never in the manifest, never
    # in the payload, and the manifest's instance_id is the payload identity.
    assert ".management.lock" not in manifest["files"]
    payload_names = {entry.name for entry in (destination / PAYLOAD_DIRECTORY).iterdir()}
    assert ".management.lock" not in payload_names
    assert manifest["instance_id"] == (state / "instance-id").read_text(encoding="utf-8").strip()
    assert set(manifest["files"]) == {
        "instance-id", "credential.key", "configuration.json",
        "admin-auth.json", "admin-password-required", "profiles/North/alpha.ovpn",
    }
    for record in manifest["files"].values():
        assert set(record) == {"sha256", "bytes"}
    assert result["manifest_sha256"] == hashlib.sha256(
        (destination / "manifest.json").read_bytes()).hexdigest()


def test_verify_requires_matching_external_pin_before_parse(tmp_path):
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    with pytest.raises(BackupError, match="expected SHA-256"):
        verify_backup(destination, "0" * 64)
    with pytest.raises(BackupError, match="expected SHA-256"):
        verify_backup(destination, "not-a-sha256")
    # Corrupt the manifest: the pin mismatch is reported BEFORE any parse, so
    # the error is the pin error, never the parse/shape error.
    manifest_path = destination / "manifest.json"
    corrupted = bytearray(manifest_path.read_bytes())
    corrupted[0] = ord("{") if corrupted[0] != ord("{") else ord("[")
    manifest_path.write_bytes(bytes(corrupted))
    with pytest.raises(BackupError, match="expected SHA-256"):
        verify_backup(destination, result["manifest_sha256"])
    # With the corrupted manifest's own hash, the pin passes and the strict
    # parser then rejects the shape — proving the pin runs first.
    manifest_path.write_bytes(json.dumps({"contract": CONTRACT}, indent=2).encode())
    with pytest.raises(BackupError, match="manifest is invalid"):
        verify_backup(destination, hashlib.sha256(manifest_path.read_bytes()).hexdigest())
    # The genuine backup still verifies afterwards.
    destination2 = tmp_path / "backup2"
    result2 = create_backup(state, destination2)
    assert verify_backup(destination2, result2["manifest_sha256"]) == {"files": result2["files"]}


def test_verify_detects_payload_tampering(tmp_path):
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    (destination / PAYLOAD_DIRECTORY / "instance-id").write_bytes(b"tampered\n")
    with pytest.raises(BackupError):
        verify_backup(destination, result["manifest_sha256"])


def test_verify_runs_semantic_pipeline_not_just_hashes(tmp_path):
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    # Replace the payload key with invalid bytes and re-pin the manifest so
    # raw hashes still match; only the semantic pipeline can catch it.
    key_path = destination / PAYLOAD_DIRECTORY / "credential.key"
    key_path.write_bytes(b"not-a-fernet-key\n")
    manifest_path = destination / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"]["credential.key"] = {
        "sha256": hashlib.sha256(key_path.read_bytes()).hexdigest(),
        "bytes": len(key_path.read_bytes()),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8")
    with pytest.raises(BackupError, match="instance key is invalid"):
        verify_backup(destination, hashlib.sha256(manifest_path.read_bytes()).hexdigest())


def test_creation_runs_semantic_pipeline_not_just_hashes(tmp_path):
    state = canonical(tmp_path)
    (state / "credential.key").write_bytes(b"not-a-fernet-key\n")
    destination = tmp_path / "backup"
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()
    # Invalid identity is likewise refused at creation, before any copy.
    state2 = canonical(tmp_path / "second")
    (state2 / "instance-id").write_bytes(b"not-a-uuid\n")
    destination2 = tmp_path / "backup-second"
    with pytest.raises(BackupError):
        create_backup(state2, destination2)
    assert not destination2.exists()


def test_verify_rejects_pending_and_missing_markers(tmp_path):
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    # A pending in-progress marker means the backup never completed.
    (destination / BACKUP_MARKER).write_bytes(MARKER_BYTES)
    with pytest.raises(BackupError, match="incomplete"):
        verify_backup(destination, result["manifest_sha256"])
    (destination / BACKUP_MARKER).unlink()
    # Both permanent recreation markers must be present and canonical.
    (destination / RECREATION_MARKER).unlink()
    with pytest.raises(BackupError):
        verify_backup(destination, result["manifest_sha256"])
    (destination / RECREATION_MARKER).write_bytes(MARKER_BYTES)
    (destination / PAYLOAD_DIRECTORY / RECREATION_MARKER).write_bytes(b"wrong\n")
    with pytest.raises(BackupError, match="markers"):
        verify_backup(destination, result["manifest_sha256"])


def test_backup_never_replaces_existing_destination(tmp_path):
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    destination.mkdir()
    keeper = destination / "keep.txt"
    keeper.write_text("keep", encoding="utf-8")
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert keeper.read_text(encoding="utf-8") == "keep"
    assert list(destination.iterdir()) == [keeper]


def test_unknown_root_rejected_and_known_logs_excluded(tmp_path):
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    (state / "notes.txt").write_text("synthetic unknown root", encoding="utf-8")
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()
    (state / "notes.txt").unlink()
    (state / "nexus_info.log").write_text("synthetic log", encoding="utf-8")
    (state / "nexus_debug.log").write_text("synthetic log", encoding="utf-8")
    (state / "diagnostic-history").mkdir()
    result = create_backup(state, destination)
    assert verify_backup(destination, result["manifest_sha256"]) == {"files": result["files"]}
    names = {entry.name for entry in (destination / PAYLOAD_DIRECTORY).iterdir()}
    assert "nexus_info.log" not in names
    assert "nexus_debug.log" not in names
    assert "diagnostic-history" not in names


def test_recreation_marker_source_rejected(tmp_path):
    state = canonical(tmp_path)
    (state / RECREATION_MARKER).write_bytes(MARKER_BYTES)
    destination = tmp_path / "backup"
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()


def test_admin_state_is_required_pair(tmp_path):
    # Admin auth is mandatory: absent pair, half pair, or bad marker all refuse.
    state = canonical(tmp_path, password=False)
    destination = tmp_path / "backup"
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()
    (state / "admin-password-required").write_bytes(b"password-v1\n")
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()
    AdminAuthentication(state).set_password(PASSWORD)
    (state / "admin-password-required").write_bytes(b"wrong-marker\n")
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()
    (state / "admin-password-required").write_bytes(b"password-v1\n")
    result = create_backup(state, tmp_path / "backup-ok")
    assert verify_backup(tmp_path / "backup-ok", result["manifest_sha256"]) == {"files": result["files"]}


def test_source_lock_must_be_canonical_and_borrowable(tmp_path):
    # A state directory without a canonical lock cannot be borrowed.
    state_dir = tmp_path / "state"
    prepare_state(state_dir)
    destination = tmp_path / "backup"
    with pytest.raises(BackupError):
        create_backup(state_dir, destination)
    assert not destination.exists()


def test_empty_profiles_directory_is_materialized(tmp_path):
    state = canonical(tmp_path, profiles=False)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    assert result["profiles"] == 0
    manifest = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["profile_directories"] == []
    # payload/profiles always exists, even with zero declared regions.
    assert (destination / PAYLOAD_DIRECTORY / "profiles").is_dir()
    assert verify_backup(destination, result["manifest_sha256"]) == {"files": result["files"]}


def test_declared_empty_region_is_materialized(tmp_path):
    state = canonical(tmp_path, profiles=False)
    (state / "profiles" / "South").mkdir(mode=0o700)  # Declared but empty.
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    assert result["profiles"] == 0
    manifest = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["profile_directories"] == ["South"]
    # Every declared region is materialized even when it holds no profiles.
    assert (destination / PAYLOAD_DIRECTORY / "profiles" / "South").is_dir()
    assert verify_backup(destination, result["manifest_sha256"]) == {"files": result["files"]}


def test_non_static_profile_is_refused(tmp_path):
    state = canonical(tmp_path, profiles=False)
    region = state / "profiles" / "North"
    region.mkdir(mode=0o700)
    (region / "alpha.ovpn").write_bytes(NOT_STATIC)  # No ca/cert/key: not static.
    destination = tmp_path / "backup"
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()


def test_hardlinked_required_file_is_refused(tmp_path):
    """A hardlinked required file is refused without touching the twin.

    Tested independently of symlink availability; the actual skip reason is
    reported when hard links are genuinely unavailable (-rs shows it).
    """
    state = canonical(tmp_path)
    key = state / "credential.key"
    twin = tmp_path / "hardlink-twin"
    try:
        os.link(key, twin)
    except (OSError, AttributeError) as exc:
        pytest.skip(f"Hard links are unavailable here: {type(exc).__name__}")
    before = twin.read_bytes()
    destination = tmp_path / "backup"
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()
    assert twin.read_bytes() == before


def test_nt_junction_capability_gate_fails_closed(tmp_path):
    """Windows gate: a missing or non-callable Path.is_junction must refuse
    BEFORE any link probe, instead of inheriting a weaker probe."""
    if os.name != "nt":
        pytest.skip("NT junction-capability probe is Windows-only")
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    with pytest.MonkeyPatch.context() as mp:
        mp.delattr(Path, "is_junction")  # Simulate the Python 3.11 Windows limit.
        with pytest.raises(BackupError, match="cannot be verified"):
            create_backup(state, destination)
    assert not destination.exists()
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(Path, "is_junction", "not-callable")
        with pytest.raises(BackupError, match="cannot be verified"):
            create_backup(state, destination)
    assert not destination.exists()
    # The real callable probe still works after the patches are undone.
    result = create_backup(state, tmp_path / "backup-ok")
    assert verify_backup(tmp_path / "backup-ok", result["manifest_sha256"]) == {"files": result["files"]}


def test_symlinked_source_is_refused_without_touching_target(tmp_path):
    state = canonical(tmp_path)
    target = tmp_path / "outside"
    target.mkdir()
    keeper = target / "keep.txt"
    keeper.write_text("keep", encoding="utf-8")
    linked = tmp_path / "linked-state"
    try:
        linked.symlink_to(state, target_is_directory=True)
    except OSError:
        pytest.skip("Symlink permission is unavailable")
    destination = tmp_path / "backup"
    with pytest.raises(BackupError):
        create_backup(linked, destination)
    assert not destination.exists()
    assert keeper.read_text(encoding="utf-8") == "keep"


def test_managed_account_round_trip_preserves_raw_binding(tmp_path):
    state = canonical(tmp_path, account=None)
    account = managed_account(state)
    config = json.loads((state / "configuration.json").read_text(encoding="utf-8"))
    config["credentials"] = account
    (state / "configuration.json").write_text(
        json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    manifest = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    # The manifest records the RAW source binding; verification rebinds only
    # in memory and the payload config bytes are never rewritten.
    assert manifest["source_key_binding"] == str(state / "credential.key")
    assert (destination / PAYLOAD_DIRECTORY / "configuration.json").read_bytes() == \
        (state / "configuration.json").read_bytes()
    assert verify_backup(destination, result["manifest_sha256"]) == {"files": result["files"]}


def test_legacy_and_foreign_account_state_is_refused(tmp_path):
    # Entries without management_version: legacy state needs separate migration.
    state = canonical(tmp_path)
    legacy = {"fernet_key_file": str(state / "credential.key"),
              "entries": [{"endpoint": "North:alpha",
                           "username_encrypted": "x", "password_encrypted": "y"}]}
    config = json.loads((state / "configuration.json").read_text(encoding="utf-8"))
    config["credentials"] = legacy
    (state / "configuration.json").write_text(
        json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    destination = tmp_path / "backup-legacy"
    with pytest.raises(BackupError, match="separate migration"):
        create_backup(state, destination)
    assert not destination.exists()
    # Managed version with a foreign binding is malformed, never copied.
    state2 = canonical(tmp_path / "second")
    foreign = managed_account(state2)
    foreign["fernet_key_file"] = str(tmp_path / "somewhere-else.key")
    config2 = json.loads((state2 / "configuration.json").read_text(encoding="utf-8"))
    config2["credentials"] = foreign
    (state2 / "configuration.json").write_text(
        json.dumps(config2, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    destination2 = tmp_path / "backup-foreign"
    with pytest.raises(BackupError):
        create_backup(state2, destination2)
    assert not destination2.exists()


def test_failure_retains_private_blocked_destination(tmp_path, monkeypatch):
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    real_write = state_backup_module.private_write
    calls: list[str] = []

    def failing_write(path, content, *, create_only=False):
        calls.append(path.name)
        if path.name == "instance-id":
            raise OSError("synthetic write failure")
        return real_write(path, content, create_only=create_only)

    monkeypatch.setattr(state_backup_module, "private_write", failing_write)
    with pytest.raises(BackupError):
        create_backup(state, destination)
    # Markers precede every secret byte; the partial destination stays blocked.
    assert calls[:3] == [RECREATION_MARKER, RECREATION_MARKER, BACKUP_MARKER]
    assert destination.is_dir()
    assert (destination / RECREATION_MARKER).read_bytes() == MARKER_BYTES
    assert (destination / PAYLOAD_DIRECTORY / RECREATION_MARKER).read_bytes() == MARKER_BYTES
    assert (destination / BACKUP_MARKER).read_bytes() == MARKER_BYTES
    assert not (destination / PAYLOAD_DIRECTORY / "instance-id").exists()
    with pytest.raises(BootstrapError):
        prepare_state(destination)


def test_posix_directory_fsync_errors_are_not_swallowed(tmp_path, monkeypatch):
    """POSIX directory fsync I/O errors must propagate, never be swallowed.

    Windows performs no durability claim, so the probe is exercised through
    the module's own os bindings under a synthetic POSIX identity.
    """
    directory = tmp_path / "state"
    directory.mkdir()
    calls: list[tuple] = []

    def fake_open(path, flags):
        calls.append(("open", str(path), flags))
        return 4242

    def fake_fsync(fd):
        calls.append(("fsync", fd))
        raise OSError("synthetic fsync failure")

    def fake_close(fd):
        calls.append(("close", fd))

    monkeypatch.setattr(os, "name", "posix")
    monkeypatch.setattr(os, "open", fake_open)
    monkeypatch.setattr(os, "fsync", fake_fsync)
    monkeypatch.setattr(os, "close", fake_close)
    with pytest.raises(OSError, match="synthetic fsync failure"):
        state_backup_module._sync_directory(directory)
    assert calls == [("open", str(directory), os.O_RDONLY), ("fsync", 4242), ("close", 4242)]


def test_strict_manifest_rejects_contract_and_layout_violations(tmp_path):
    """Direct parser oracles for manifest shape violations."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    good = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))

    def repin(mutate) -> bytes:
        candidate = json.loads(json.dumps(good))
        mutate(candidate)
        return json.dumps(candidate, indent=2, sort_keys=True).encode("utf-8")

    # Wrong contract string: the PREVIOUS literal is a rejected implementation,
    # not settled authority (the exact directed string is asserted separately).
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(
            repin(lambda m: m.update(contract="nexus.management.backup/v1")))
    # Extra top-level key.
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(
            repin(lambda m: m.update(extra=True)))
    # Lock listed as a payload file.
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(
            repin(lambda m: m["files"].update({".management.lock": {"sha256": "0" * 64, "bytes": 1}})))
    # Profile path outside the declared regions.
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(
            repin(lambda m: m["files"].update({"profiles/South/x.ovpn": {"sha256": "0" * 64, "bytes": 1}})))
    # A required file is missing from the manifest.
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(
            repin(lambda m: m["files"].pop("admin-auth.json")))
    # The untouched genuine manifest still parses.
    assert state_backup_module._strict_manifest(
        (destination / "manifest.json").read_bytes())["contract"] == CONTRACT


def test_manifest_identity_must_match_payload_identity(tmp_path):
    """The manifest UUID is compared against the payload UUID, value-normalized.

    A different-but-valid payload identity with re-pinned hash records still
    fails: only the identity comparison can catch it.
    """
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    identity = destination / PAYLOAD_DIRECTORY / "instance-id"
    identity.write_bytes((str(uuid.uuid4()) + "\n").encode("utf-8"))
    manifest_path = destination / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    # Keep the manifest instance_id; re-pin only the file record so raw hashes
    # still match and the semantic UUID check passes.
    manifest["files"]["instance-id"] = {
        "sha256": hashlib.sha256(identity.read_bytes()).hexdigest(),
        "bytes": len(identity.read_bytes()),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8")
    with pytest.raises(BackupError, match="identity"):
        verify_backup(destination, hashlib.sha256(manifest_path.read_bytes()).hexdigest())


def test_casefold_region_aliasing_is_refused(tmp_path):
    """Region matching is exact: casefold aliases fail for empty regions and
    for manifest profile keys, while exact names are preserved at creation."""
    state = canonical(tmp_path, profiles=False)
    (state / "profiles" / "North").mkdir(mode=0o700)  # Declared but empty.
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    manifest = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    # The exact directory name is preserved in the manifest.
    assert manifest["profile_directories"] == ["North"]
    # Rename the materialized region to its casefold alias: exact matching must
    # refuse even though the region is empty and the casefold matches.
    profiles = destination / PAYLOAD_DIRECTORY / "profiles"
    (profiles / "North").rename(profiles / "north")
    with pytest.raises(BackupError, match="layout is invalid"):
        verify_backup(destination, result["manifest_sha256"])
    # Manifest-level oracle: a profile key under a casefolded region name is
    # invalid even though a casefold-equivalent region is declared.
    candidate = {
        "contract": CONTRACT,
        "instance_id": manifest["instance_id"],
        "source_key_binding": None,
        "profile_directories": ["North"],
        "files": {
            "instance-id": {"sha256": "0" * 64, "bytes": 37},
            "credential.key": {"sha256": "0" * 64, "bytes": 1},
            "configuration.json": {"sha256": "0" * 64, "bytes": 1},
            "admin-auth.json": {"sha256": "0" * 64, "bytes": 1},
            "admin-password-required": {"sha256": "0" * 64, "bytes": 1},
            "profiles/north/alpha.ovpn": {"sha256": "0" * 64, "bytes": 1},
        },
    }
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(
            json.dumps(candidate, sort_keys=True).encode("utf-8"))


def test_traversal_and_backslash_names_are_refused(tmp_path):
    """Manifest file keys and region names reject traversal, backslashes,
    nested paths and reserved/invalid components."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    create_backup(state, destination)
    good = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))

    def repin(mutate) -> bytes:
        candidate = json.loads(json.dumps(good))
        mutate(candidate)
        return json.dumps(candidate, indent=2, sort_keys=True).encode("utf-8")

    record = {"sha256": "0" * 64, "bytes": 1}
    for bad in ("../escape.ovpn", "profiles/../../escape.ovpn",
                "profiles\\North\\alpha.ovpn", "profiles/North/..ovpn",
                "profiles/North/sub/alpha.ovpn"):
        with pytest.raises(BackupError, match="manifest is invalid"):
            state_backup_module._strict_manifest(
                repin(lambda m, bad=bad: m["files"].update({bad: record})))
    for bad in ("..", "a\\b", "NORTH.", "CON"):
        with pytest.raises(BackupError, match="manifest is invalid"):
            state_backup_module._strict_manifest(
                repin(lambda m, bad=bad: m.update(profile_directories=[bad])))


def test_strict_manifest_enforces_aggregate_and_per_field_bounds(tmp_path):
    """Declared byte bounds: per-file caps by kind, 16 MiB profile aggregate,
    5+128 file count, and bool/NaN/unknown-key rejection."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    create_backup(state, destination)
    good = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))

    def repin(mutate) -> bytes:
        candidate = json.loads(json.dumps(good))
        mutate(candidate)
        return json.dumps(candidate, indent=2, sort_keys=True).encode("utf-8")

    # Per-field cap: the 128-byte identity may not declare 1 MiB.
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(
            repin(lambda m: m["files"]["instance-id"].update(bytes=1024 * 1024)))
    # Per-file cap: a profile may not exceed 1 MiB.
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(
            repin(lambda m: m["files"]["profiles/North/alpha.ovpn"].update(bytes=1024 * 1024 + 1)))
    # Aggregate cap: 17 profiles at exactly 1 MiB each exceed 16 MiB total.
    aggregate = {
        "contract": CONTRACT,
        "instance_id": good["instance_id"],
        "source_key_binding": None,
        "profile_directories": [f"R{i}" for i in range(17)],
        "files": {
            "instance-id": {"sha256": "0" * 64, "bytes": 37},
            "credential.key": {"sha256": "0" * 64, "bytes": 1},
            "configuration.json": {"sha256": "0" * 64, "bytes": 1},
            "admin-auth.json": {"sha256": "0" * 64, "bytes": 1},
            "admin-password-required": {"sha256": "0" * 64, "bytes": 1},
            **{f"profiles/R{i}/p.ovpn": {"sha256": "0" * 64, "bytes": 1024 * 1024}
               for i in range(17)},
        },
    }
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(
            json.dumps(aggregate, sort_keys=True).encode("utf-8"))
    # File count cap: 5 required + 129 profiles exceed 5 + MAX_PROFILES.
    too_many = {
        "contract": CONTRACT,
        "instance_id": good["instance_id"],
        "source_key_binding": None,
        "profile_directories": [f"R{i}" for i in range(129)],
        "files": {
            "instance-id": {"sha256": "0" * 64, "bytes": 37},
            "credential.key": {"sha256": "0" * 64, "bytes": 1},
            "configuration.json": {"sha256": "0" * 64, "bytes": 1},
            "admin-auth.json": {"sha256": "0" * 64, "bytes": 1},
            "admin-password-required": {"sha256": "0" * 64, "bytes": 1},
            **{f"profiles/R{i}/p.ovpn": {"sha256": "0" * 64, "bytes": 1}
               for i in range(129)},
        },
    }
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(
            json.dumps(too_many, sort_keys=True).encode("utf-8"))
    # Bool is not an int for the declared byte count.
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(
            repin(lambda m: m["files"]["instance-id"].update(bytes=True)))
    # NaN/Infinity constants are rejected before shape checks.
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(
            repin(lambda m: m["files"]["instance-id"].update(bytes=float("nan"))))
    # Unknown keys in a file record are rejected.
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(
            repin(lambda m: m["files"]["credential.key"].update(extra=1)))


def test_verify_never_touches_the_source_directory(tmp_path):
    """Verification is offline over the backup only: the source may be gone."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    source_snapshot = {p.name: (p.read_bytes() if p.is_file() else None)
                       for p in sorted(state.iterdir())}
    state.rename(tmp_path / "state-gone")
    assert verify_backup(destination, result["manifest_sha256"]) == {"files": result["files"]}
    after = {p.name: (p.read_bytes() if p.is_file() else None)
             for p in sorted((tmp_path / "state-gone").iterdir())}
    assert after == source_snapshot


def test_stray_backup_entries_are_refused(tmp_path):
    """Root and payload enumerations stay bounded and whitelist-exact."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    (destination / "extra.txt").write_text("stray", encoding="utf-8")
    with pytest.raises(BackupError, match="unrecognized"):
        verify_backup(destination, result["manifest_sha256"])
    (destination / "extra.txt").unlink()
    (destination / PAYLOAD_DIRECTORY / "extra.txt").write_text("stray", encoding="utf-8")
    with pytest.raises(BackupError, match="layout is invalid"):
        verify_backup(destination, result["manifest_sha256"])
    (destination / PAYLOAD_DIRECTORY / "extra.txt").unlink()
    assert verify_backup(destination, result["manifest_sha256"]) == {"files": result["files"]}


def test_missing_payload_profiles_root_is_refused(tmp_path):
    """payload/profiles must exist even when no region is declared."""
    state = canonical(tmp_path, profiles=False)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    (destination / PAYLOAD_DIRECTORY / "profiles").rmdir()
    with pytest.raises(BackupError, match="layout is invalid"):
        verify_backup(destination, result["manifest_sha256"])


def test_completed_backup_stays_startup_blocked(tmp_path):
    """The permanent recreation markers keep prepare_state refusing the backup."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    assert verify_backup(destination, result["manifest_sha256"]) == {"files": result["files"]}
    with pytest.raises(BootstrapError):
        prepare_state(destination)


def test_contract_literal_is_exact_and_previous_literal_rejected(tmp_path):
    """The contract literal is the exact directed string. The previous literal
    (nexus.management.backup/v1) is a rejected implementation, not authority."""
    assert CONTRACT == "nexus.management-backup/1"
    assert state_backup_module.CONTRACT == "nexus.management-backup/1"
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    create_backup(state, destination)
    good = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    good["contract"] = "nexus.management.backup/v1"  # previous literal, rejected
    raw = json.dumps(good, indent=2, sort_keys=True).encode("utf-8")
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(raw)


def test_repinned_malformed_profile_rejected_by_canonical_gate(tmp_path):
    """A re-pinned malformed .ovpn (shape-valid filename, not statically valid)
    is refused by the canonical state_recreation snapshot gate in verification,
    not by the raw hash check."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    leaf = destination / PAYLOAD_DIRECTORY / "profiles" / "North" / "alpha.ovpn"
    leaf.write_bytes(NOT_STATIC)  # valid shape, statically invalid contents
    manifest_path = destination / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"]["profiles/North/alpha.ovpn"] = {
        "sha256": hashlib.sha256(leaf.read_bytes()).hexdigest(),
        "bytes": len(leaf.read_bytes()),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8")
    with pytest.raises(BackupError, match="critical-state snapshot"):
        verify_backup(destination, hashlib.sha256(manifest_path.read_bytes()).hexdigest())


def test_casefold_duplicate_leaf_rejected_before_filesystem_read(tmp_path):
    """Two manifest file keys differing only by case are refused by the strict
    parser at the manifest oracle, before any payload read."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    create_backup(state, destination)
    good = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    # "ALPHA.ovpn" casefolds to the genuine "alpha.ovpn"; both shapes are valid,
    # so only the casefold-uniqueness oracle can catch the ambiguity.
    good["files"]["profiles/North/ALPHA.ovpn"] = {"sha256": "0" * 64, "bytes": 1}
    raw = json.dumps(good, indent=2, sort_keys=True).encode("utf-8")
    with pytest.raises(BackupError, match="manifest is invalid"):
        state_backup_module._strict_manifest(raw)


def test_binding_mismatch_rejected_before_account_validator(tmp_path, monkeypatch):
    """The raw recorded binding is compared BEFORE the account validator runs;
    a spy proves AccountStore._snapshot is never invoked on a binding mismatch."""
    state = canonical(tmp_path)
    account = managed_account(state)
    config = json.loads((state / "configuration.json").read_text(encoding="utf-8"))
    config["credentials"] = account
    (state / "configuration.json").write_text(
        json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    destination = tmp_path / "backup"
    create_backup(state, destination)
    # Tamper the payload binding to a foreign path; re-pin the hash record so the
    # raw hash gate passes and the binding comparison is the only oracle left.
    payload_config = destination / PAYLOAD_DIRECTORY / "configuration.json"
    tampered = json.loads(payload_config.read_text(encoding="utf-8"))
    tampered["credentials"]["fernet_key_file"] = str(tmp_path / "foreign.key")
    payload_config.write_text(
        json.dumps(tampered, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    manifest_path = destination / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"]["configuration.json"] = {
        "sha256": hashlib.sha256(payload_config.read_bytes()).hexdigest(),
        "bytes": len(payload_config.read_bytes()),
    }
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    calls = []
    real_snapshot = AccountStore._snapshot

    def spy(self, content, document):
        calls.append(str(content))
        return real_snapshot(self, content, document)

    monkeypatch.setattr(AccountStore, "_snapshot", spy)
    with pytest.raises(BackupError, match="binding does not match"):
        verify_backup(destination, hashlib.sha256(manifest_path.read_bytes()).hexdigest())
    assert calls == []  # the account validator was never invoked


def test_pending_marker_private_only_and_strict_public(tmp_path):
    """The in-progress marker is refused by the public strict verifier; only the
    private allow_pending keyword accepts it, and only as an exact ordinary file
    with MARKER_BYTES. A wrong or missing marker is refused even in pending mode.
    Both permanent recreation markers are required in every mode."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    pin = result["manifest_sha256"]
    # Public verifier never exposes the option: a present marker is refused.
    (destination / BACKUP_MARKER).write_bytes(MARKER_BYTES)
    with pytest.raises(BackupError, match="incomplete"):
        verify_backup(destination, pin)
    # Private pending mode accepts the exact ordinary marker; the full pipeline
    # is identical to a completed backup.
    assert state_backup_module._verify_backup(destination, pin, allow_pending=True) == {
        "files": result["files"]}
    # A wrong marker is refused even in pending mode.
    (destination / BACKUP_MARKER).write_bytes(b"wrong\n")
    with pytest.raises(BackupError, match="incomplete marker is invalid"):
        state_backup_module._verify_backup(destination, pin, allow_pending=True)
    # A missing marker is refused in pending mode (pending requires it present).
    (destination / BACKUP_MARKER).unlink()
    with pytest.raises(BackupError, match="incomplete"):
        state_backup_module._verify_backup(destination, pin, allow_pending=True)
    # Both permanent recreation markers remain required in pending mode too.
    (destination / BACKUP_MARKER).write_bytes(MARKER_BYTES)
    (destination / RECREATION_MARKER).unlink()
    with pytest.raises(BackupError):
        state_backup_module._verify_backup(destination, pin, allow_pending=True)


def test_uuid_comparison_is_value_normalized(tmp_path):
    """The manifest identity is compared to the payload identity as uuid.UUID
    values, not raw strings: an equivalent representation is accepted and a
    genuinely different identity is refused."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    identity = destination / PAYLOAD_DIRECTORY / "instance-id"
    manifest_path = destination / "manifest.json"
    original = uuid.UUID((state / "instance-id").read_text(encoding="utf-8").strip())
    # Equivalent representation (uppercase canonical form): same uuid.UUID value.
    identity.write_bytes((str(original).upper() + "\n").encode("utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"]["instance-id"] = {
        "sha256": hashlib.sha256(identity.read_bytes()).hexdigest(),
        "bytes": len(identity.read_bytes()),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8")
    assert verify_backup(destination, hashlib.sha256(manifest_path.read_bytes()).hexdigest()) \
        == {"files": result["files"]}
    # A genuinely different identity is refused despite re-pinned hashes.
    identity.write_bytes((str(uuid.uuid4()) + "\n").encode("utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"]["instance-id"] = {
        "sha256": hashlib.sha256(identity.read_bytes()).hexdigest(),
        "bytes": len(identity.read_bytes()),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8")
    with pytest.raises(BackupError, match="identity"):
        verify_backup(destination, hashlib.sha256(manifest_path.read_bytes()).hexdigest())


def test_creation_runs_shared_verifier_pending_then_strict(tmp_path, monkeypatch):
    """Creation declares completion only through the SAME shared verifier the
    public verify uses: private pending mode first, then strict public mode.
    No weaker validation path exists at creation."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    calls: list[bool] = []
    real = state_backup_module._verify_backup

    def spy(backup, digest, *, allow_pending=False):
        calls.append(allow_pending)
        return real(backup, digest, allow_pending=allow_pending)

    monkeypatch.setattr(state_backup_module, "_verify_backup", spy)
    result = create_backup(state, destination)
    assert calls == [True, False]  # pending, then strict
    assert verify_backup(destination, result["manifest_sha256"]) == {"files": result["files"]}


def test_invalid_written_payload_fails_pending_validation_and_retains_markers(tmp_path, monkeypatch):
    """An invalid written payload is caught by the pending shared validation;
    the incomplete backup is retained private and blocked (no marker removed)."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    real_write = state_backup_module.private_write

    def corrupting_write(path, content, *, create_only=False):
        real_write(path, content, create_only=create_only)
        if path.name == "instance-id" and path.parent.name == PAYLOAD_DIRECTORY:
            path.write_bytes(b"not-a-uuid\n")

    monkeypatch.setattr(state_backup_module, "private_write", corrupting_write)
    with pytest.raises(BackupError):
        create_backup(state, destination)
    # Pending validation caught it before completion: every marker remains.
    assert destination.is_dir()
    assert (destination / RECREATION_MARKER).read_bytes() == MARKER_BYTES
    assert (destination / PAYLOAD_DIRECTORY / RECREATION_MARKER).read_bytes() == MARKER_BYTES
    assert (destination / BACKUP_MARKER).read_bytes() == MARKER_BYTES
    pin = hashlib.sha256((destination / "manifest.json").read_bytes()).hexdigest()
    with pytest.raises(BackupError, match="incomplete"):
        verify_backup(destination, pin)  # public strict mode refuses the marker
    with pytest.raises(BackupError, match="does not match the manifest"):
        state_backup_module._verify_backup(destination, pin, allow_pending=True)


def test_source_change_during_copy_is_caught_and_backup_stays_pending(tmp_path, monkeypatch):
    """A source change during the copy (new region appearing mid-validation)
    is caught by the final source snapshot comparison; the backup is retained
    pending and never declared complete."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    real = state_backup_module._verify_backup

    def spy(backup, digest, *, allow_pending=False):
        result = real(backup, digest, allow_pending=allow_pending)
        if allow_pending:
            (state / "profiles" / "Late").mkdir()  # new region during the copy
        return result

    monkeypatch.setattr(state_backup_module, "_verify_backup", spy)
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert (destination / BACKUP_MARKER).exists()  # still pending/incomplete
    assert (destination / RECREATION_MARKER).exists()
    assert not (destination / PAYLOAD_DIRECTORY / "profiles" / "Late").exists()


def test_excluded_root_wrong_type_and_links_are_refused(tmp_path):
    """Excluded diagnostic roots are type-checked without ever reading their
    contents: wrong-type exclusions and hardlinked logs are refused before any
    copy, and a valid excluded set still backs up afterwards."""
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    # Excluded log present as a directory: wrong type, refused.
    (state / "nexus_info.log").mkdir()
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()
    (state / "nexus_info.log").rmdir()
    # Excluded diagnostic-history present as an ordinary file: wrong type.
    (state / "diagnostic-history").write_text("not a dir", encoding="utf-8")
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()
    (state / "diagnostic-history").unlink()
    # Hardlinked excluded log (nlink != 1): refused without touching the twin.
    (state / "nexus_debug.log").write_text("synthetic log", encoding="utf-8")
    twin = tmp_path / "log-twin"
    try:
        os.link(state / "nexus_debug.log", twin)
    except OSError as exc:
        pytest.skip(f"Hard links are unavailable here: {type(exc).__name__}")
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()
    assert twin.read_text(encoding="utf-8") == "synthetic log"
    twin.unlink()
    # After cleanup, the valid excluded set still backs up normally.
    (state / "diagnostic-history").mkdir()
    result = create_backup(state, tmp_path / "backup-ok")
    assert verify_backup(tmp_path / "backup-ok", result["manifest_sha256"]) == {"files": result["files"]}


def test_oversized_source_tree_refused_before_canonical_snapshot(tmp_path, monkeypatch):
    """The bounded source gate refuses oversized trees (per-file cap, region
    count cap) BEFORE the canonical snapshot is invoked, and no destination
    is created."""
    state = canonical(tmp_path)
    (state / "profiles" / "North" / "big.ovpn").write_bytes(b"x" * (1024 * 1024 + 1))
    calls: list[str] = []
    real = state_backup_module._critical_snapshot

    def spy(snapshot_state):
        calls.append("critical-snapshot")
        return real(snapshot_state)

    monkeypatch.setattr(state_backup_module, "_critical_snapshot", spy)
    destination = tmp_path / "backup"
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert calls == []  # the gate refused before the canonical snapshot ran
    assert not destination.exists()
    # Region count cap: 129 regions exceed the bounded enumeration.
    state2 = canonical(tmp_path / "second", profiles=False)
    for index in range(129):
        (state2 / "profiles" / f"R{index}").mkdir()
    destination2 = tmp_path / "backup-second"
    with pytest.raises(BackupError):
        create_backup(state2, destination2)
    assert calls == []
    assert not destination2.exists()


def test_full_success_preserves_raw_managed_account_and_auth_sessions(tmp_path):
    """End-to-end success parity: raw managed-account binding, administrator
    auth document with a live session, profile bytes, offline verification,
    and both startup blockers after completion."""
    state = canonical(tmp_path)
    account = managed_account(state)
    config = json.loads((state / "configuration.json").read_text(encoding="utf-8"))
    config["credentials"] = account
    (state / "configuration.json").write_text(
        json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    sessions = AdminAuthentication(state)
    sessions.issue(remember=True)  # live session; parity checked from payload bytes
    auth_bytes = (state / "admin-auth.json").read_bytes()
    destination = tmp_path / "backup"
    result = create_backup(state, destination)
    manifest = json.loads((destination / "manifest.json").read_text(encoding="utf-8"))
    # Raw managed-account binding preserved byte-for-byte in the payload.
    assert manifest["source_key_binding"] == account["fernet_key_file"]
    payload_config = json.loads(
        (destination / PAYLOAD_DIRECTORY / "configuration.json").read_text(encoding="utf-8"))
    assert payload_config["credentials"] == account
    # Admin auth document with the live session is byte-identical.
    assert (destination / PAYLOAD_DIRECTORY / "admin-auth.json").read_bytes() == auth_bytes
    loaded = json.loads(auth_bytes)
    assert len(loaded["sessions"]) == 1
    # Offline verification: the source may be gone; result is consistency only.
    state.rename(tmp_path / "state-gone")
    assert verify_backup(destination, result["manifest_sha256"]) == {"files": result["files"]}
    # Both startup blockers: recreation markers keep startup refused.
    with pytest.raises(BootstrapError):
        prepare_state(destination)
    # Session parity: the payload's auth document retains the live session.
    expires = next(iter(loaded["sessions"].values()))["expires"]
    assert expires > time.time()


def test_posix_private_source_gates_refuse_world_readable_state(tmp_path, monkeypatch):
    """POSIX-only canonical owner/mode gates: source state that is not
    current-user-owned 0700/0600 is refused. The source is never chmod'ed,
    chown'ed or DACL'd by the backup. Windows skips with an explicit reason."""
    if os.name == "nt":
        pytest.skip("POSIX private owner/mode gates do not apply on Windows")
    state = canonical(tmp_path)
    destination = tmp_path / "backup"
    os.chmod(state / "configuration.json", 0o644)
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()
    os.chmod(state / "configuration.json", 0o600)
    os.chmod(state, 0o755)
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()
    os.chmod(state, 0o700)
    # Owner mismatch (simulated): refused before any copy.
    real_uid = os.getuid()
    monkeypatch.setattr(os, "getuid", lambda: real_uid + 1)
    with pytest.raises(BackupError):
        create_backup(state, destination)
    assert not destination.exists()
    # Restored canonical state backs up normally; modes were never altered.
    result = create_backup(state, tmp_path / "backup-ok")
    assert verify_backup(tmp_path / "backup-ok", result["manifest_sha256"]) == {"files": result["files"]}
    assert stat.S_IMODE((state / "configuration.json").stat().st_mode) == 0o600
    assert stat.S_IMODE(state.stat().st_mode) == 0o700