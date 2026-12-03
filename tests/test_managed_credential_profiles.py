"""Managed bare-auth syntax only; synthetic bytes, no accounts or live I/O."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from nexus.management.profile_library import ProfileLibrary
from nexus.management.runtime_adapter import RuntimeServiceAdapter
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry


PROFILE = b"""client
dev tun
remote synthetic.invalid 1194
<ca>
SYNTHETIC CA
</ca>
"""
BARE = PROFILE + b"auth-user-pass\n"


def inventory(tmp_path, content=BARE, **kwargs):
    folder = tmp_path / "North"
    folder.mkdir(exist_ok=True)
    path = folder / "a.ovpn"
    path.write_bytes(content)
    registry = VPNRegistry(regions_dir=tmp_path, dry_run=True)
    return ProfileInventory(registry, **kwargs), path


def test_default_hold_and_optin_syntax_only(tmp_path):
    old, path = inventory(tmp_path)
    held, = old.snapshot()
    assert held.status == "blocked"
    assert held.reasons == ("credential_prerequisite_unverified",)
    assert held.credential_requirement == "none"
    managed = ProfileInventory(old.registry, allow_managed_auth=True)
    record, = managed.snapshot()
    assert record.status == "static_valid"
    assert record.credential_requirement == "managed_account"
    assert record.connectivity == "unverified"
    assert record.profile_sha256 == held.profile_sha256 == sha256(BARE).hexdigest()
    assert path.read_bytes() == BARE
    expected = json.dumps(
        ["nexus-static-profile-managed-auth-v1", managed.max_file_bytes,
         record.endpoint_id, record.region, "static_valid", record.profile_sha256, [], []],
        separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")
    assert record.evidence_sha256 == sha256(expected).hexdigest()
    assert not old.is_current(record)
    assert managed.is_current(record)


@pytest.mark.parametrize("content", [
    PROFILE,
    PROFILE + b"<cert>\nSYNTHETIC CERT\n</cert>\n<key>\nSYNTHETIC KEY\n</key>\n",
])
def test_nonauth_legacy_hash_exactly_preserved(tmp_path, content):
    old, _ = inventory(tmp_path, content)
    before, = old.snapshot()
    after, = ProfileInventory(old.registry, allow_managed_auth=True).snapshot()
    assert before.status == after.status == "static_valid"
    assert before.credential_requirement == after.credential_requirement == "none"
    expected = json.dumps(
        ["nexus-static-profile-v1", old.max_file_bytes, before.endpoint_id,
         before.region, "static_valid", sha256(content).hexdigest(), [], []],
        separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")
    assert before.evidence_sha256 == after.evidence_sha256 == sha256(expected).hexdigest()


@pytest.mark.parametrize("value", [None, 0, 1, "true", [], {}])
@pytest.mark.parametrize("component", ["inventory", "library", "adapter"])
def test_optin_requires_actual_boolean(tmp_path, value, component):
    with pytest.raises(TypeError, match="allow_managed_auth must be a boolean"):
        if component == "inventory":
            ProfileInventory(SimpleNamespace(), allow_managed_auth=value)
        elif component == "library":
            ProfileLibrary(tmp_path, allow_managed_auth=value)
        else:
            RuntimeServiceAdapter(SimpleNamespace(), "revision", allow_managed_auth=value)


@pytest.mark.parametrize("suffix,reason", [
    (b"auth-user-pass\n", "duplicate_credential_directive"),
    (b"--auth-user-pass\n", "duplicate_credential_directive"),
    (b"auth-user-pass credentials.txt\n", "credential_prerequisite_unverified"),
    (b"auth-user-pass user password\n", "credential_prerequisite_unverified"),
    (b'auth-user-pass ""\n', "credential_prerequisite_unverified"),
    (b"auth-user-pass /private/account\n", "credential_prerequisite_unverified"),
    (b"auth-user-pass ../account\n", "credential_prerequisite_unverified"),
    (b"askpass\n", "credential_prerequisite_unverified"),
    (b"askpass credentials.txt\n", "credential_prerequisite_unverified"),
    (b"<auth-user-pass>\nPRIVATE\n</auth-user-pass>\n", "unsupported_inline_syntax"),
    (b"up private-command\n", "unsafe_directive"),
    (b"plugin private-plugin\n", "unsafe_directive"),
    (b"script-security 2\n", "unsafe_directive"),
    (b"cert ../escape\n", "unsafe_dependency_path"),
    (b"key /private/key\n", "unsafe_dependency_path"),
])
def test_later_unsafe_directives_never_bypassed(tmp_path, suffix, reason):
    service, _ = inventory(tmp_path, BARE + suffix, allow_managed_auth=True)
    record, = service.snapshot()
    assert record.status == "blocked"
    assert record.reasons == (reason,)
    assert record.credential_requirement == "none"
    assert "PRIVATE" not in repr(record)
    # Managed policy is used only for accepted bare-auth profiles.
    expected = json.dumps(
        ["nexus-static-profile-v1", service.max_file_bytes, record.endpoint_id,
         record.region, "blocked", record.profile_sha256,
         [(dep.relative_path, dep.sha256) for dep in record.dependencies], record.reasons],
        separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")
    assert record.evidence_sha256 == sha256(expected).hexdigest()


@pytest.mark.parametrize("directive", [
    b"auth-user-pass credentials.txt\n", b"auth-user-pass ../credentials.txt\n",
    b"auth-user-pass /private/credentials.txt\n", b"askpass credentials.txt\n",
])
def test_external_credential_file_not_even_read(tmp_path, monkeypatch, directive):
    service, path = inventory(tmp_path, PROFILE + directive, allow_managed_auth=True)
    (path.parent / "credentials.txt").write_bytes(b"PRIVATE SYNTHETIC ACCOUNT")
    original = service._read
    reads = []

    def guarded_read(filename):
        reads.append(Path(filename))
        assert Path(filename) == path
        return original(filename)

    monkeypatch.setattr(service, "_read", guarded_read)
    record, = service.snapshot()
    assert record.status == "blocked"
    assert record.reasons == ("credential_prerequisite_unverified",)
    assert reads == [path]


def test_import_without_account_preserves_raw_bytes_and_no_clobber(tmp_path):
    root = tmp_path / "regions"
    default = ProfileLibrary(root)
    held = default.import_profile("North", "a.ovpn", BARE)
    assert held["outcome"] == "validation_hold"
    assert not list(root.rglob("*.ovpn"))
    assert not list(root.rglob("*.tmp"))
    library = ProfileLibrary(root, allow_managed_auth=True)
    accepted = library.import_profile("North", "a.ovpn", BARE)
    assert accepted["outcome"] == "imported"
    assert accepted["profile"]["credential_requirement"] == "managed_account"
    assert accepted["profile"]["connectivity"] == "unverified"
    path = root / "North" / "a.ovpn"
    assert path.read_bytes() == BARE
    assert library.import_profile("North", "a.ovpn", BARE)["outcome"] == "conflict"
    assert library.import_profile("North", "a.ovpn", PROFILE)["outcome"] == "conflict"
    assert path.read_bytes() == BARE
    assert list(root.rglob("*.ovpn")) == [path]
    assert not list(root.rglob("*.tmp"))
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert default.snapshot()[0]["status"] == "blocked"


def test_failed_replacement_rolls_back_stage_and_original(tmp_path):
    root = tmp_path / "regions"
    library = ProfileLibrary(root, allow_managed_auth=True)
    library.import_profile("North", "a.ovpn", BARE)
    result = library.import_profile(
        "North", "a.ovpn", BARE + b"up private-command\n", sha256(BARE).hexdigest(),
    )
    assert result["outcome"] == "validation_hold"
    assert result["reasons"] == ["unsafe_directive"]
    assert (root / "North" / "a.ovpn").read_bytes() == BARE
    assert not list(root.rglob("*.tmp"))


def test_changed_stage_evidence_aborts_import(tmp_path, monkeypatch):
    library = ProfileLibrary(tmp_path / "regions", allow_managed_auth=True)
    original = ProfileInventory.inspect
    staged_reads = 0

    def changing(self, endpoint):
        nonlocal staged_reads
        record = original(self, endpoint)
        if endpoint.ovpn_path.name.endswith(".tmp"):
            staged_reads += 1
            if staged_reads == 2:
                return replace(record, evidence_sha256="0" * 64)
        return record

    monkeypatch.setattr(ProfileInventory, "inspect", changing)
    result = library.import_profile("North", "a.ovpn", BARE)
    assert result["outcome"] == "validation_hold"
    assert result["reasons"] == ["inputs_changed_during_import"]
    assert not list(library.root.rglob("*.ovpn"))
    assert not list(library.root.rglob("*.tmp"))


def test_profile_and_dependency_changes_invalidate_current_evidence(tmp_path):
    service, path = inventory(tmp_path, BARE + b"cert cert.pem\nkey key.pem\n",
                              allow_managed_auth=True)
    cert = path.parent / "cert.pem"
    cert.write_bytes(b"SYNTHETIC CERT")
    (path.parent / "key.pem").write_bytes(b"SYNTHETIC KEY")
    record, = service.snapshot()
    assert service.is_current(record)
    cert.write_bytes(b"CHANGED SYNTHETIC CERT")
    assert not service.is_current(record)
    record, = service.snapshot()
    path.write_bytes(path.read_bytes() + b"# changed exact bytes\n")
    assert not service.is_current(record)


@pytest.mark.parametrize("managed", [False, True])
@pytest.mark.parametrize("content", [PROFILE, BARE])
def test_runtime_adapter_uses_explicit_inventory_policy(tmp_path, managed, content):
    service, _ = inventory(tmp_path, content)
    intent = SimpleNamespace(
        port=18080, service_id="s", desired_revision=1,
        configuration_revision="revision", endpoint_ids=("North:a",), region="North",
    )
    runtime = SimpleNamespace(
        bind_service_control=Mock(), vpn_registry=service.registry,
        services={18080: SimpleNamespace(
            service_id="s", desired_revision=1, endpoint_ids=("North:a",),
        )}, port_map={18080: "North"},
    )
    adapter = RuntimeServiceAdapter(runtime, "revision", allow_managed_auth=managed)
    fingerprints = adapter.profile_fingerprints(intent)
    expected, = ProfileInventory(service.registry, allow_managed_auth=managed).snapshot()
    if content == BARE and not managed:
        assert fingerprints is None
    else:
        assert fingerprints == ((expected.endpoint_id, expected.evidence_sha256),)
    runtime.bind_service_control.assert_called_once()
