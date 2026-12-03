"""Offline package/upgrade/rollback artifacts only; never installs or starts services."""
import configparser
import hashlib
import base64
import csv
import io
import json
from pathlib import Path
import zipfile

import pytest

from nexus.management import service_packaging as package
from tests.test_probe_supervisor import supervised  # noqa: F401
from tests.test_probe_broker import boundary  # noqa: F401
from tests.test_qualification_acquisition import setup  # noqa: F401
from tests.test_namespace_probe import transport  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]


def synthetic_wheel(tag="first", overrides=None):
    files = {}
    for name in ("probe_service.py", "probe_supervisor.py", "probe_custody.py"):
        files["nexus/management/" + name] = (ROOT / "src/nexus/management" / name).read_bytes()
    for name in package.ASSET_NAMES:
        files["nexus/management/service_assets/" + name] = (package.ASSETS / name).read_bytes()
    distribution = "nexus_router-0.1.0.dist-info/"
    files[distribution + "METADATA"] = b"Metadata-Version: 2.4\nName: nexus-router\nVersion: 0.1.0\n"
    files[distribution + "WHEEL"] = b"Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
    files[distribution + "synthetic-build-tag"] = tag.encode()
    files.update(overrides or {})
    record = io.StringIO()
    writer = csv.writer(record, lineterminator="\n")
    for name, raw in files.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).rstrip(b"=").decode()
        writer.writerow([name, "sha256=" + digest, str(len(raw))])
    writer.writerow([distribution + "RECORD", "", ""])
    files[distribution + "RECORD"] = record.getvalue().encode()
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w") as archive:
        for name, raw in files.items():
            archive.writestr(zipfile.ZipInfo(name, date_time=(2026, 12, 3, 0, 0, 0)), raw)
    return result.getvalue()


@pytest.fixture
def workspace(tmp_path):
    return package.create_workspace(tmp_path / "candidate")


def unit(raw):
    parsed = configparser.ConfigParser(interpolation=None, strict=True)
    parsed.optionxform = str
    parsed.read_string(raw.decode())
    return parsed


def test_unit_hardening_and_management_only_default_are_concrete_assets():
    assets = package.render_assets("a" * 64)
    helper = unit(assets["nexus-probe.service"])
    management = unit(assets["nexus-management.service"])
    channel = unit(assets["nexus-probe.socket"])
    assert helper["Service"]["User"] == "root"
    assert helper["Service"]["CapabilityBoundingSet"].split() == [
        "CAP_NET_ADMIN", "CAP_NET_RAW", "CAP_SYS_ADMIN", "CAP_DAC_READ_SEARCH"]
    assert helper["Service"]["NoNewPrivileges"] == "yes"
    assert helper["Service"]["ProtectSystem"] == "strict"
    assert helper["Service"]["DevicePolicy"] == "closed"
    assert helper["Service"]["DeviceAllow"] == "/dev/net/tun rw"
    assert helper["Service"]["KillMode"] == "control-group"
    assert helper["Service"]["Restart"] == "no"
    assert helper["Service"]["StateDirectory"] == "nexus-probe"
    assert helper["Service"]["StateDirectoryMode"] == "0700"
    assert helper["Service"]["ReadOnlyPaths"] == "/run/netns /var/lib/nexus-management /etc/nexus"
    assert management["Service"]["User"] == "nexus-management"
    assert management["Service"]["CapabilityBoundingSet"] == ""
    assert management["Service"]["AmbientCapabilities"] == ""
    assert management["Service"]["PrivateDevices"] == "yes"
    assert "probe" not in management["Service"]["ExecStart"]
    assert management["Service"]["StateDirectory"] == "nexus-management"
    assert channel["Socket"]["ListenStream"] == "/run/nexus-probe/probe.sock"
    assert channel["Socket"]["Accept"] == "no"
    assert channel["Socket"]["SocketUser"] == "root"
    assert channel["Socket"]["SocketGroup"] == "nexus-management"
    assert channel["Socket"]["SocketMode"] == "0660"
    assert channel["Socket"]["DirectoryMode"] == "0755"  # Group traversal without parent write.
    assert channel["Socket"]["FileDescriptorName"] == "nexus-probe"
    for parsed in (helper, management, channel):
        assert "Install" not in parsed
        assert not any(parsed.has_option("Service", key) for key in ("ExecStartPre", "ExecStopPost"))
    assert json.loads(assets["probe-policy.disabled.json"]) == {"version": 1, "enabled": False}
    assert "/opt/nexus/releases/" + "a" * 64 in helper["Service"]["ExecStart"]


def test_versioned_stage_and_upgrade_rollback_preserve_all_persistent_bytes(workspace):
    persistent = workspace / "persistent"
    persistent.mkdir()
    for name, raw in {"instance-id": b"synthetic-identity", "credential.key": b"synthetic-key",
                      "configuration.json": b'{"desired":"synthetic"}',
                      "probe-custody.json": b'{"version":1,"clean":false}'}.items():
        (persistent / name).write_bytes(raw)
    before = {p.name: p.read_bytes() for p in persistent.iterdir()}
    first = package.stage_release(workspace, synthetic_wheel(), source_commit="a" * 40)
    second = package.stage_release(workspace, synthetic_wheel("upgrade"), source_commit="b" * 40)
    selected = package.select_release(workspace, first["release"], expected_revision=0)
    selected = package.select_release(workspace, second["release"], expected_revision=selected["revision"])
    assert selected["previous"] == first["release"] and selected["applied"] is False
    selected = package.select_release(workspace, first["release"], expected_revision=selected["revision"])
    assert selected["selected"] == first["release"] and selected["previous"] == second["release"]
    assert {p.name: p.read_bytes() for p in persistent.iterdir()} == before
    assert package.verify_release(workspace, second["release"]) == second
    assert package.stage_release(workspace, synthetic_wheel(), source_commit="a" * 40) == first


@pytest.mark.parametrize("release", ["../host", "/etc", "a" * 63, "A" * 64, "x\n[Service]", None])
def test_unit_paths_cannot_be_injected(release):
    with pytest.raises(package.PackagingError):
        package.render_assets(release)


def test_never_adopts_existing_directory_as_candidate(tmp_path):
    path = tmp_path / "existing"
    path.mkdir()
    (path / "user-work").write_bytes(b"preserve")
    with pytest.raises(FileExistsError):
        package.create_workspace(path)
    assert (path / "user-work").read_bytes() == b"preserve"


@pytest.mark.parametrize("field,value", [("protocol_version", 2), ("custody_schema", 2),
                                        ("applied", True), ("version", True)])
def test_upgrade_rejects_incompatible_or_forged_manifest_before_selection(workspace, field, value):
    manifest = package.stage_release(workspace, synthetic_wheel(), source_commit="a" * 40)
    path = workspace / "releases" / manifest["release"] / "manifest.json"
    changed = manifest | {field: value}
    path.write_text(json.dumps(changed))
    with pytest.raises(package.PackagingError):
        package.select_release(workspace, manifest["release"], expected_revision=0)
    assert not (workspace / "selection.json").exists()


@pytest.mark.parametrize("name", ["nexus-probe.service", "nexus.whl", "credential.key"])
def test_tampering_or_secret_files_prevents_candidate_selection(workspace, name):
    manifest = package.stage_release(workspace, synthetic_wheel(), source_commit="a" * 40)
    directory = workspace / "releases" / manifest["release"]
    (directory / name).write_bytes(b"synthetic unexpected")
    with pytest.raises(package.PackagingError):
        package.select_release(workspace, manifest["release"], expected_revision=0)


def test_stale_selection_revision_rejected_even_after_rollback_to_same_release(workspace):
    a = package.stage_release(workspace, synthetic_wheel(), source_commit="a" * 40)["release"]
    b = package.stage_release(workspace, synthetic_wheel("b"), source_commit="b" * 40)["release"]
    package.select_release(workspace, a, expected_revision=0)
    package.select_release(workspace, b, expected_revision=1)
    package.select_release(workspace, a, expected_revision=2)
    with pytest.raises(package.PackagingError, match="selection_changed"):
        package.select_release(workspace, b, expected_revision=1)
    assert package.selection(workspace)["selected"] == a


def test_failed_pointer_write_does_not_change_prior_selection(workspace, monkeypatch):
    a = package.stage_release(workspace, synthetic_wheel(), source_commit="a" * 40)["release"]
    b = package.stage_release(workspace, synthetic_wheel("b"), source_commit="b" * 40)["release"]
    previous = package.select_release(workspace, a, expected_revision=0)
    def fail(*args):
        raise OSError("synthetic pointer failure")
    monkeypatch.setattr(package.os, "replace", fail)
    with pytest.raises(OSError):
        package.select_release(workspace, b, expected_revision=1)
    assert package.selection(workspace) == previous


@pytest.mark.parametrize("raw", [b"not a wheel", b"", bytearray(b"not bytes")])
def test_invalid_wheels_never_create_release_directory(workspace, raw):
    with pytest.raises(ValueError):
        package.stage_release(workspace, raw, source_commit="a" * 40)
    assert not list((workspace / "releases").iterdir())


def test_conflicting_source_identity_does_not_overwrite_release(workspace):
    first = package.stage_release(workspace, synthetic_wheel(), source_commit="a" * 40)
    with pytest.raises(package.PackagingError):
        package.stage_release(workspace, synthetic_wheel(), source_commit="b" * 40)
    assert package.verify_release(workspace, first["release"]) == first


def test_artifact_contract_rejects_unknown_future_custody_schema_before_staging(workspace):
    wheel = synthetic_wheel(overrides={
        "nexus/management/service_assets/service-contract.json": b'{"version":1,"custody_schema":2}'})
    with pytest.raises(package.PackagingError):
        package.stage_release(workspace, wheel, source_commit="a" * 40)
    assert not list((workspace / "releases").iterdir())


@pytest.mark.parametrize("version", ["1..0", "1.0..1", "1.0.0+"])
def test_malformed_python_versions_do_not_become_installable_wheel_names(workspace, version):
    wheel = synthetic_wheel(overrides={
        "nexus_router-0.1.0.dist-info/METADATA": f"Metadata-Version: 2.4\nName: nexus-router\nVersion: {version}\n".encode()})
    with pytest.raises(package.PackagingError):
        package.stage_release(workspace, wheel, source_commit="a" * 40)
    assert not list((workspace / "releases").iterdir())


def test_readme_sized_metadata_is_supported_without_dropping_integrity_checks(workspace):
    metadata = b"Metadata-Version: 2.4\nName: nexus-router\nVersion: 0.1.0\n\n" + b"synthetic long description\n" * 3000
    wheel = synthetic_wheel(overrides={"nexus_router-0.1.0.dist-info/METADATA": metadata})
    manifest = package.stage_release(workspace, wheel, source_commit="a" * 40)
    assert package.verify_release(workspace, manifest["release"]) == manifest


def test_install_mapping_never_overwrites_approved_policy_or_embeds_state_under_release(workspace):
    value = package.stage_release(workspace, synthetic_wheel(), source_commit="a" * 40)
    mapping = value["install_map"]
    assert mapping["probe-policy.disabled.json"] == {
        "path": "/etc/nexus/probe-policy.json", "mode": "0600", "preserve": True}
    assert mapping["nexus.sysusers"]["path"] == "/usr/lib/sysusers.d/nexus.conf"
    assert mapping["nexus.whl"]["path"].endswith("/nexus_router-0.1.0-py3-none-any.whl")
    assert value["install_directories"]["/etc/nexus"]["mode"] == "0700"
    assert all("/var/lib/" not in item["path"] for item in mapping.values())
    assert "/var/lib/nexus-probe" in package.render_assets(value["release"])["nexus-probe.service"].decode()


def test_rollback_retains_previous_versions_own_assets_not_current_builder_text(workspace, tmp_path, monkeypatch):
    import shutil
    original = package.ASSETS
    previous_assets = tmp_path / "previous-assets"
    previous_assets.mkdir()
    for name in package.ASSET_NAMES:
        shutil.copyfile(original / name, previous_assets / name)
    path = previous_assets / "nexus-management.service"
    path.write_bytes(path.read_bytes().replace(b"Nexus protected local management", b"Nexus earlier local management"))
    monkeypatch.setattr(package, "ASSETS", previous_assets)
    first = package.stage_release(workspace, synthetic_wheel("previous"), source_commit="a" * 40)
    monkeypatch.setattr(package, "ASSETS", original)
    second = package.stage_release(workspace, synthetic_wheel("current"), source_commit="b" * 40)
    package.select_release(workspace, second["release"], expected_revision=0)
    selected = package.select_release(workspace, first["release"], expected_revision=1)
    assert selected["selected"] == first["release"] and selected["applied"] is False
    assert b"Nexus earlier" in (workspace / "releases" / first["release"] / "nexus-management.service").read_bytes()


@pytest.mark.asyncio
async def test_upgrade_rollback_never_clears_actual_supervisor_restart_hold(workspace, supervised):
    from tests.test_probe_supervisor import crash_lease
    s, b = supervised.supervisor, supervised.boundary
    await s.prepare()
    await b.client.open(b.target, ("unused", "unused"))
    before = s.journal.path.read_bytes()
    # Model external process cleanup without acknowledging custody. The journal
    # must remain dirty across both artifact selections.
    await s.driver._session.close()
    crash_lease(s)
    main_before = b.state.path.read_bytes()
    key_before = b.state.accounts.key_path.read_bytes()
    a = package.stage_release(workspace, synthetic_wheel(), source_commit="a" * 40)["release"]
    b_release = package.stage_release(workspace, synthetic_wheel("next"), source_commit="b" * 40)["release"]
    package.select_release(workspace, a, expected_revision=0)
    package.select_release(workspace, b_release, expected_revision=1)
    upgraded = supervised.make()
    assert (await upgraded.prepare())["state"] == "recovery_required"
    crash_lease(upgraded)
    package.select_release(workspace, a, expected_revision=2)
    rolled_back = supervised.make()
    assert (await rolled_back.prepare())["state"] == "recovery_required"
    assert rolled_back.journal.path.read_bytes() == before
    assert b.state.path.read_bytes() == main_before
    assert b.state.accounts.key_path.read_bytes() == key_before
    assert not b.state.registry._proofs
