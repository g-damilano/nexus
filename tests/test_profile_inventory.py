"""Offline inventory checks: only synthetic profiles in pytest temporary folders."""
from dataclasses import asdict
from hashlib import sha256
import os
from pathlib import Path

import pytest

from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry


PROFILE = """client
dev tun
proto udp
remote vpn.example.invalid 1194
nobind
persist-key
persist-tun
remote-cert-tls server
<ca>
SYNTHETIC CERTIFICATE, NOT CRYPTOGRAPHIC EVIDENCE
</ca>
"""


def inventory(tmp_path, text=PROFILE, **kwargs):
    region = tmp_path / "Unclassified"
    region.mkdir(exist_ok=True)
    path = region / "endpoint.ovpn"
    path.write_text(text, encoding="utf-8")
    registry = VPNRegistry(regions_dir=tmp_path, dry_run=True)
    return ProfileInventory(registry, **kwargs), path


def test_static_only_registry_identity_and_no_writes(tmp_path):
    service, path = inventory(tmp_path)
    before = path.read_bytes()
    result, = service.snapshot()
    assert result.endpoint_id == "Unclassified:endpoint"
    assert result.region == "Unclassified"
    assert result.status == "static_valid"
    assert result.connectivity == "unverified"
    assert result.profile_sha256 == sha256(before).hexdigest()
    assert result.checked_at.tzinfo is not None
    assert result.reasons == ()
    assert service.is_current(result)
    assert path.read_bytes() == before
    assert "SYNTHETIC CERTIFICATE" not in repr(result)
    assert "ready" not in asdict(result).values()
    assert service.registry.get_endpoints("*")[0].current_score == 0


@pytest.mark.parametrize("directive", [
    "up malicious-command", "--down malicious-command", "route-up malicious-command",
    "route-pre-down malicious-command", "ipchange malicious-command",
    "plugin malicious.dll", "script-security 2", "auth-user-pass-verify cmd via-file",
    "tls-verify malicious-command", "client-connect malicious-command",
    "client-disconnect malicious-command", "learn-address malicious-command",
    "management 127.0.0.1 7777", "management-client", "config other.ovpn",
    "include other.ovpn", "cd ..", "chroot /", "log stolen.log",
    "log-append stolen.log", "status stolen.log", "writepid stolen.pid",
    "setenv opt up malicious-command", "setenv-safe PATH /malicious",
    "daemon",
])
def test_dangerous_directives_blocked_without_echo(tmp_path, directive):
    service, _ = inventory(tmp_path, PROFILE + directive + "\n")
    result, = service.snapshot()
    assert result.status == "blocked"
    assert result.reasons == ("unsafe_directive",)
    assert "malicious" not in repr(result)
    assert result.connectivity == "unverified"


@pytest.mark.parametrize("directive", [
    "unknown-option true", "remote-random extra", 'remote "unterminated',
    "remote other.invalid \\",
    "<connection>\nremote example.invalid\n</connection>",
    "<auth-user-pass>\nSECRET\n</auth-user-pass>",
    "<ca>\n</ca>", "<ca>\nSECRET", "</key>",
    "ca cert.pem extra", "tls-auth key.pem 2",
    "remote invalid;command 1194", "remote example.invalid 99999",
    "remote example.invalid 1194 unsupported", "proto unsupported",
    "dev unsafe", "remote-cert-tls client", "verb -1", "port 0",
    "key-direction 2", "cipher AES-256-GCM extra",
    "ca [inline]", "pull-filter ignore route",
    "verb 999", "mute 99999999999999999999", "tls-version-min unknown",
    "client\u00a0", "cipher AES\u0085auth SHA256",
])
def test_unsupported_syntax_is_not_guessed(tmp_path, directive):
    service, _ = inventory(tmp_path, PROFILE + directive + "\n")
    result, = service.snapshot()
    assert result.status == "blocked"
    assert result.connectivity == "unverified"
    assert "SECRET" not in repr(result)


@pytest.mark.parametrize("directive", [
    "auth-user-pass", "auth-user-pass passwords.txt", "askpass passwords.txt",
])
def test_credentials_not_opened_or_exposed(tmp_path, monkeypatch, directive):
    service, path = inventory(tmp_path, PROFILE + directive + "\n")
    (path.parent / "passwords.txt").write_text("PRIVATE SYNTHETIC CREDENTIAL\n")
    original = service._read
    reads = []

    def tracked_read(filename):
        reads.append(Path(filename).name)
        return original(filename)

    monkeypatch.setattr(service, "_read", tracked_read)
    result, = service.snapshot()
    assert result.status == "blocked"
    assert result.reasons == ("credential_prerequisite_unverified",)
    assert reads == ["endpoint.ovpn"]
    assert result.dependencies == ()
    assert "PRIVATE" not in repr(result)


def test_common_inline_blocks_are_opaque_and_redacted(tmp_path):
    profile = PROFILE + """<cert>
SYNTHETIC CERT
</cert>
<key>
PRIVATE SYNTHETIC KEY
</key>
<tls-auth>
PRIVATE SYNTHETIC TLS
</tls-auth>
key-direction 1
cipher AES-256-GCM
auth SHA256
data-ciphers AES-256-GCM:AES-128-GCM
resolv-retry infinite
"""
    service, _ = inventory(tmp_path, profile)
    result, = service.snapshot()
    assert result.status == "static_valid"
    assert result.dependencies == ()
    assert "PRIVATE" not in repr(result)
    assert result.connectivity == "unverified"


def test_hash_invalidation_with_unchanged_length_and_mtime(tmp_path):
    service, path = inventory(tmp_path, PROFILE.replace(
        "<ca>\nSYNTHETIC CERTIFICATE, NOT CRYPTOGRAPHIC EVIDENCE\n</ca>", 'ca "ca file.pem"',
    ))
    dependency = path.parent / "ca file.pem"
    dependency.write_bytes(b"synthetic-ca-A")
    result, = service.snapshot()
    assert result.status == "static_valid"
    assert result.dependencies[0].relative_path == "Unclassified/ca file.pem"
    assert result.dependencies[0].sha256 == sha256(dependency.read_bytes()).hexdigest()
    before = dependency.stat()
    dependency.write_bytes(b"synthetic-ca-B")
    os.utime(dependency, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert not service.is_current(result)
    changed, = service.snapshot()
    assert changed.profile_sha256 == result.profile_sha256
    assert changed.evidence_sha256 != result.evidence_sha256
    assert service.is_current(changed)
    path.write_text(path.read_text() + "# changed profile\n")
    assert not service.is_current(changed)


def test_missing_dependency_and_repair(tmp_path):
    service, path = inventory(tmp_path, PROFILE + "tls-crypt shared.key\n")
    result, = service.snapshot()
    assert result.status == "blocked"
    assert result.reasons == ("dependency_missing",)
    assert not service.is_current(result)
    dependency = path.parent / "shared.key"
    dependency.write_bytes(b"synthetic-key")
    repaired, = service.snapshot()
    assert repaired.status == "static_valid"
    assert repaired.evidence_sha256 != result.evidence_sha256
    dependency.unlink()
    assert not service.is_current(repaired)


@pytest.mark.parametrize("name", [
    "../outside.pem", "../../outside.pem", "/outside.pem",
    "C:/outside.pem", "//server/share/key.pem", "key.pem:stream",
    r"..\outside.pem", "$HOME/key.pem", "[inline]",
])
def test_unsafe_dependency_paths_blocked(tmp_path, name):
    service, _ = inventory(tmp_path, PROFILE + f"tls-crypt {name}\n")
    result, = service.snapshot()
    assert result.status == "blocked"
    assert result.dependencies == ()


@pytest.mark.parametrize("target_kind", ["profile", "dependency", "directory"])
def test_symlinks_never_followed(tmp_path, target_kind):
    root = tmp_path / "library"
    root.mkdir()
    service, path = inventory(root)
    outside = tmp_path / "outside.pem"
    outside.write_text(PROFILE)
    try:
        if target_kind == "profile":
            path.unlink()
            path.symlink_to(outside)
        elif target_kind == "dependency":
            (path.parent / "linked.pem").symlink_to(outside)
            path.write_text(PROFILE + "tls-crypt linked.pem\n")
        else:
            (path.parent / "linked").symlink_to(tmp_path, target_is_directory=True)
            path.write_text(PROFILE + "tls-crypt linked/outside.pem\n")
    except OSError:
        pytest.skip("Host does not permit creating synthetic symlinks")
    result, = service.snapshot()
    assert result.status == "blocked"
    assert result.reasons == ("linked_path",)
    assert result.dependencies == ()


def test_profile_removed_before_and_after_registry_refresh(tmp_path):
    service, path = inventory(tmp_path)
    old, = service.snapshot()
    path.unlink()
    missing, = service.snapshot()
    assert missing.status == "missing"
    assert missing.profile_sha256 is None
    assert not service.is_current(old)
    assert missing.evidence_sha256 != old.evidence_sha256
    service.registry.refresh_from_disk()
    assert service.snapshot() == ()
    retained, = service.snapshot(previous=[old])
    assert retained.endpoint_id == old.endpoint_id
    assert retained.region == old.region
    assert retained.status == "missing"
    assert retained.reasons == ("endpoint_missing",)


def test_profile_and_dependency_read_limits(tmp_path):
    service, path = inventory(tmp_path, max_file_bytes=len(PROFILE.encode()) - 1)
    result, = service.snapshot()
    assert result.status == "blocked"
    assert result.profile_sha256 is None
    assert result.reasons == ("file_too_large",)
    service.max_file_bytes = 1024
    path.write_text(PROFILE + "tls-crypt huge.key\n")
    (path.parent / "huge.key").write_bytes(b"x" * 1025)
    result, = service.snapshot()
    assert result.status == "blocked"
    assert result.reasons == ("file_too_large",)


@pytest.mark.parametrize("data", [
    b"", b"# comments only\n", b"client\n", b"\xff", b"client\x00\n",
])
def test_empty_incomplete_binary_profiles_blocked(tmp_path, data):
    service, path = inventory(tmp_path)
    path.write_bytes(data)
    result, = service.snapshot()
    assert result.status == "blocked"


def test_incomplete_certificate_pair_and_empty_dependency(tmp_path):
    service, path = inventory(tmp_path, PROFILE + "<cert>\nSYNTHETIC\n</cert>\n")
    result, = service.snapshot()
    assert result.reasons == ("certificate_key_pair_incomplete",)
    path.write_text(PROFILE + "tls-crypt empty.key\n")
    (path.parent / "empty.key").touch()
    result, = service.snapshot()
    assert result.reasons == ("dependency_empty",)


def test_policy_limit_changes_invalidate_static_evidence(tmp_path):
    service, _ = inventory(tmp_path)
    result, = service.snapshot()
    other = ProfileInventory(service.registry, max_file_bytes=2048)
    assert not other.is_current(result)


def test_size_limit_validation(tmp_path):
    service, _ = inventory(tmp_path)
    with pytest.raises(ValueError):
        ProfileInventory(service.registry, max_file_bytes=0)
    with pytest.raises(TypeError):
        ProfileInventory(service.registry, max_file_bytes=True)


def test_snapshot_order_and_stable_region_labels(tmp_path):
    service, path = inventory(tmp_path)
    other = tmp_path / "Actual Region Label"
    other.mkdir()
    (other / "zzz.ovpn").write_text(PROFILE)
    service.registry.refresh_from_disk()
    records = service.snapshot()
    assert [r.endpoint_id for r in records] == [
        "Actual Region Label:zzz", "Unclassified:endpoint",
    ]
    assert records[0].region == "Actual Region Label"
    assert path.exists()


def test_live_mode_registry_still_cannot_claim_live_qualification(tmp_path):
    service, _ = inventory(tmp_path)
    service.registry.dry_run = False
    result, = service.snapshot()
    assert result.status == "static_valid"
    assert result.connectivity == "unverified"


def test_non_regular_dependency_blocked(tmp_path):
    service, path = inventory(tmp_path, PROFILE + "tls-crypt directory\n")
    (path.parent / "directory").mkdir()
    result, = service.snapshot()
    assert result.status == "blocked"
    assert result.reasons == ("not_regular_file",)


def test_registry_profile_outside_library_blocked_without_read(tmp_path):
    root = tmp_path / "library"
    root.mkdir()
    service, _ = inventory(root)
    outside = tmp_path / "outside.ovpn"
    outside.write_text(PROFILE)
    endpoint, = service.registry.get_endpoints("*")
    endpoint.ovpn_path = outside
    result, = service.snapshot()
    assert result.status == "blocked"
    assert result.profile_sha256 is None
    assert result.reasons == ("path_outside_library",)
