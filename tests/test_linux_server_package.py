"""Offline native-package and readiness counterexamples; no installation."""
import gzip
import hashlib
import importlib.machinery
import importlib.util
import io
import json
from pathlib import Path
from pathlib import PurePosixPath
from types import SimpleNamespace
import tarfile
import zipfile

import pytest

from scripts import package_linux_server as server
from tests.test_service_packaging import synthetic_wheel


def unpack_deb(raw):
    assert raw.startswith(b"!<arch>\n")
    members, offset = {}, 8
    while offset < len(raw):
        header = raw[offset:offset + 60]
        assert header[-2:] == b"`\n"
        name, size = header[:16].decode().strip().rstrip("/"), int(header[48:58])
        offset += 60
        members[name] = raw[offset:offset + size]
        offset += size + size % 2
    assert offset == len(raw) and members["debian-binary"] == b"2.0\n"
    result = {}
    for name in ("control.tar.gz", "data.tar.gz"):
        with tarfile.open(fileobj=io.BytesIO(gzip.decompress(members[name]))) as archive:
            entries = archive.getmembers()
            directories = {
                item.name.removeprefix("./").rstrip("/")
                for item in entries if item.isdir()
            }
            for item in entries:
                if item.isfile():
                    parents = PurePosixPath(item.name.removeprefix("./")).parents
                    assert all(str(parent) in directories for parent in parents if str(parent) != "."), (
                        "Debian payload requires explicit parent directory entries"
                    )
            result[name] = {
                item.name.removeprefix("./"): (archive.extractfile(item).read(), item.mode)
                for item in entries if item.isfile()
            }
    return result


@pytest.fixture
def package_input(tmp_path, monkeypatch):
    # Synthetic wheel only; the real retained95 inspector is not relaxed in product.
    wheel = tmp_path / "fixture.whl"
    raw = synthetic_wheel()
    wheel.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    monkeypatch.setattr(server, "NATIVE95_WHEEL_SHA256", digest)
    monkeypatch.setattr(server, "inspect_qualified_wheel", lambda *args: {
        "wheel_sha256": digest, "package_count": 95,
    })
    return wheel, tmp_path / "unused-synthetic-manifest"


def test_deb_is_deterministic_and_management_only(tmp_path, package_input):
    first = server.build(tmp_path / "one", *package_input, "a" * 40)
    second = server.build(tmp_path / "two", *package_input, "a" * 40)
    assert first["sha256"] == second["sha256"]
    members = unpack_deb((tmp_path / "one" / first["package"]).read_bytes())
    control, data = members["control.tar.gz"], members["data.tar.gz"]
    assert b"python3 (>= 3.11)" in control["control"][0]
    assert b"python3-venv" in control["control"][0]
    assert all(control[name][1] == 0o755 for name in ("preinst", "postinst", "prerm", "postrm"))
    assert len(data) == 5
    unit = data["usr/lib/systemd/system/nexus-management.service"][0]
    with zipfile.ZipFile(package_input[0]) as wheel:
        canonical = wheel.read("nexus/management/service_assets/nexus-management.service")
    canonical = canonical.replace(b"@RELEASE@", first["manifest"]["wheel_sha256"].encode())
    canonical = canonical.replace(
        b"--state-dir /var/lib/nexus-management",
        b"--state-dir /var/lib/nexus-management --port 8765",
    )
    assert unit == canonical + b"\n[Install]\nWantedBy=multi-user.target\n"
    assert "User=nexus-management" in unit.decode().splitlines()
    assert "CapabilityBoundingSet=" in unit.decode().splitlines()
    assert not any("probe" in path for path in data)
    assert b"enable --now nexus-management.service" in control["postinst"][0]
    assert b"--ignore-installed" in control["postinst"][0]
    assert b"--no-index --no-deps" in control["postinst"][0]
    assert b"@RELEASE@" not in control["postinst"][0]
    assert b"@WHEEL@" not in control["postinst"][0]
    manifest_path = next(path for path in data if path.endswith("/installation.json"))
    manifest = json.loads(data[manifest_path][0])
    assert manifest["wheel_source_commit"] == server.WHEEL_SOURCE_COMMIT
    assert manifest["builder_base_commit"] == "a" * 40
    assert manifest["publisher_authenticated"] is False
    for path, record in manifest["files"].items():
        assert hashlib.sha256(data[path][0]).hexdigest() == record["sha256"]
        assert oct(data[path][1]) == record["mode"]
    assert first["install_command"].startswith("sudo apt install ./nexus-server_")


def test_existing_output_preserved(tmp_path, package_input):
    output = tmp_path / "existing"
    output.mkdir()
    marker = output / "keep"
    marker.write_bytes(b"unchanged")
    with pytest.raises(ValueError, match="fresh_output_required"):
        server.build(output, *package_input, "a" * 40)
    assert marker.read_bytes() == b"unchanged"


def test_explicit_port_is_frozen_across_unit_helper_and_manifest(tmp_path, package_input):
    result = server.build(tmp_path / "port", *package_input, "a" * 40, port=8766)
    members = unpack_deb((tmp_path / "port" / result["package"]).read_bytes())
    data = members["data.tar.gz"]
    assert b"--port 8766" in data["usr/lib/systemd/system/nexus-management.service"][0]
    assert b"PORT = 8766\n" in data["usr/bin/nexus-server-status"][0]
    assert result["manifest"]["management_url"] == "http://127.0.0.1:8766/"
    assert result["manifest"]["management_port"] == 8766
    preinst = members["control.tar.gz"]["preinst"][0]
    assert b"debian:12:x86_64|debian:13:x86_64" in preinst


@pytest.mark.parametrize("port", [True, 0, 1023, 65536, "8766"])
def test_invalid_port_refused_before_output(tmp_path, package_input, port):
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="management_port_rejected"):
        server.build(output, *package_input, "a" * 40, port=port)
    assert not output.exists()


@pytest.mark.parametrize("commit", ["main", "a" * 39, "A" * 40, "a" * 40 + "\n"])
def test_invalid_provenance_refused_before_output(tmp_path, package_input, commit):
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="exact_source_commit_required"):
        server.build(output, *package_input, commit)
    assert not output.exists()


def test_changed_wheel_refused_before_output(tmp_path, package_input):
    wheel, proof = package_input
    wheel.write_bytes(wheel.read_bytes() + b"changed")
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="retained95_wheel_required"):
        server.build(output, wheel, proof, "a" * 40)
    assert not output.exists()


@pytest.mark.parametrize("name", ["../escape", "/absolute", "/root with spaces", "a/../../escape"])
def test_unsafe_archive_member_refused(name):
    with pytest.raises(ValueError, match="unsafe_package_member"):
        server.tar_members({name: (b"not extracted", 0o644)})


def load_status():
    loader = importlib.machinery.SourceFileLoader(
        "nexus_server_status_fixture", str(server.ASSETS / "nexus-server-status"))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def test_listener_owner_is_required(tmp_path, monkeypatch):
    status = load_status()
    root = tmp_path / "proc"
    (root / "42/fd").mkdir(parents=True)
    (root / "42/net").mkdir()
    (root / "42/fd/3").write_bytes(b"synthetic proc entry")
    (root / "42/net/tcp").write_text(
        "header\n0: 0100007F:223D 00000000:0000 0A 0 0 0 0 0 123\n")
    monkeypatch.setattr(status.os, "readlink", lambda fd: "socket:[123]")
    assert status.owned_listener(42, root)
    monkeypatch.setattr(status.os, "readlink", lambda fd: "socket:[999]")
    assert not status.owned_listener(42, root)
    assert not status.owned_listener(0, root)


@pytest.mark.parametrize("case", [
    "ready", "inactive", "invalid_pid", "foreign_listener",
    "bad_status", "wrong_payload", "oversize", "listener_changed",
])
def test_ready_checks_fail_closed(monkeypatch, case):
    status = load_status()
    def systemctl(args, **kwargs):
        if "is-active" in args:
            return SimpleNamespace(returncode=int(case == "inactive"), stdout=b"")
        return SimpleNamespace(returncode=0, stdout=b"not-a-pid" if case == "invalid_pid" else b"42")
    monkeypatch.setattr(status.subprocess, "run", systemctl)
    ownership = iter([True, case != "listener_changed"])
    monkeypatch.setattr(status, "owned_listener",
                        lambda pid: case != "foreign_listener" and next(ownership))
    closed = []
    class Connection:
        def __init__(self, *args, **kwargs):
            pass
        def request(self, method, path):
            assert (method, path) == ("GET", "/health")
        def getresponse(self):
            return SimpleNamespace(status=500 if case == "bad_status" else 200, read=lambda n: (
                b"x" * 1025 if case == "oversize" else
                b'{"management":"wrong"}' if case == "wrong_payload" else
                b'{"management":"available"}'))
        def close(self):
            closed.append(True)
    monkeypatch.setattr(status.http.client, "HTTPConnection", Connection)
    assert status.ready() is (case == "ready")
    if closed:
        assert closed == [True]


def test_maintainer_scripts_preserve_state_and_do_not_export_code():
    scripts = [(server.ASSETS / name).read_text() for name in (
        "preinst", "postinst", "prerm", "postrm")]
    assert all("rm " not in text and "bootstrap-token" not in text for text in scripts)
    assert "Existing Nexus installation or state found" in scripts[0]
    assert "upgrades are not yet qualified" in scripts[0]
    assert "--property=UnitPath" in scripts[0]
    assert "nexus-management.service.d nexus-.service.d service.d" in scripts[0]
    assert "/usr/bin/env -i" in scripts[0]
    assert all("nexus-probe" not in text for text in scripts)


def test_health_route_matches_canonical_server():
    source = (server.ROOT / "src/nexus/management/server.py").read_text()
    assert 'app.router.add_get("/health", health)' in source
    helper = (server.ASSETS / "nexus-server-status").read_text()
    assert helper.startswith("#!/usr/bin/python3 -I\n")
    assert 'connection.request("GET", "/health")' in helper
    assert '"/api/health"' not in helper
