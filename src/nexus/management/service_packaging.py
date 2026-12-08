"""Offline, version-addressed candidate artifacts; NOT a host installer.

All writes are below a freshly marked candidate workspace. No system paths are
written, no wheel is executed, no service is enabled/reloaded/started and no
persistent application/custody data is copied, migrated, removed or reset.
"""
from __future__ import annotations

import hashlib
import base64
import csv
from email.parser import BytesParser
import io
import json
import os
from pathlib import Path
import re
import secrets
import stat
import zipfile

from .bootstrap import _unlinked, instance_lock, private_write

ASSETS = Path(__file__).with_name("service_assets")
MAX_WHEEL = 64 * 1024 * 1024
ASSET_NAMES = (
    "nexus-management.service", "nexus-probe.service", "nexus-probe.socket",
    "nexus.sysusers", "probe-policy.disabled.json",
    "service-contract.json",
)
MARKER = {"version": 1, "purpose": "nexus-offline-service-candidate", "applied": False}
# Deliberately supported PEP 440 subset, not a permissive filename character set.
_N = r"(?:0|[1-9][0-9]*)"
_VERSION = (_N + r"(?:\." + _N + r"){1,3}"
            + r"(?:(?:a|b|rc)" + _N + r")?(?:\.post" + _N + r")?(?:\.dev" + _N + r")?"
            + r"(?:\+[a-z0-9]+(?:\.[a-z0-9]+)*)?")


class PackagingError(ValueError):
    pass


def _id(value, length=64):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{" + str(length) + "}", value) is not None


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _decode(raw):
    def pairs(items):
        value = {}
        for key, item in items:
            if key in value:
                raise PackagingError("candidate_json_rejected")
            value[key] = item
        return value
    def constant(value):
        raise PackagingError("candidate_json_rejected")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def render_assets(release):
    if not _id(release):
        raise PackagingError("candidate_release_rejected")
    return {name: (ASSETS / name).read_bytes().replace(b"@RELEASE@", release.encode())
            for name in ASSET_NAMES}


def install_map(release, wheel_filename):
    """Declarative qualified-installer input only; no writes to these host paths."""
    if (not _id(release) or not isinstance(wheel_filename, str)
            or len(wheel_filename) > 128
            or not re.fullmatch(r"nexus_router-" + _VERSION + r"-py3-none-any\.whl", wheel_filename)):
        raise PackagingError("candidate_release_rejected")
    mapping = {name: dict(path="/usr/lib/systemd/system/" + name, mode="0644", preserve=False)
               for name in ASSET_NAMES if name.endswith((".service", ".socket"))}
    mapping["nexus.sysusers"] = dict(path="/usr/lib/sysusers.d/nexus.conf", mode="0644", preserve=False)
    mapping["probe-policy.disabled.json"] = dict(path="/etc/nexus/probe-policy.json",
                                                mode="0600", preserve=True)
    for name in ("service-contract.json", "nexus.whl"):
        filename = wheel_filename if name == "nexus.whl" else name
        mapping[name] = dict(path="/opt/nexus/releases/" + release + "/" + filename,
                             mode="0644", preserve=False)
    return mapping


def install_directories(release):
    if not _id(release):
        raise PackagingError("candidate_release_rejected")
    return {"/etc/nexus": dict(mode="0700", user="root", group="root"),
            "/opt/nexus/releases/" + release: dict(mode="0755", user="root", group="root")}


def create_workspace(path):
    path = Path(path).absolute()
    _unlinked(path)
    path.mkdir(mode=0o700)  # Never adopt an existing directory or live install.
    private_write(path / "candidate.json", json.dumps(MARKER).encode(), create_only=True)
    (path / "releases").mkdir(mode=0o700)
    return path


def _read(path, maximum):
    _unlinked(path)
    before = path.stat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise PackagingError("candidate_file_rejected")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if not os.path.samestat(before, os.fstat(stream.fileno())):
            raise PackagingError("candidate_file_changed")
        raw = stream.read(maximum + 1)
    if len(raw) > maximum:
        raise PackagingError("candidate_file_too_large")
    return raw


def _workspace(path):
    path = Path(path).absolute()
    _unlinked(path)
    marker = _decode(_read(path / "candidate.json", 1024))
    if (marker != MARKER or type(marker["version"]) is not int or marker["applied"] is not False):
        raise PackagingError("candidate_workspace_rejected")
    return path


def _wheel(raw, *, match_current_assets=True):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_WHEEL:
        raise PackagingError("candidate_wheel_rejected")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            names = archive.namelist()
            required = ["nexus/management/" + name for name in (
                "probe_service.py", "probe_supervisor.py", "probe_custody.py")]
            if (len(names) > 4096 or len(names) != len(set(names))
                    or sum(info.file_size for info in archive.infolist()) > MAX_WHEEL
                    or not all(name in names for name in required)
                    or any("\\" in name or ":" in name or name.startswith("/")
                           or ".." in name.split("/") for name in names)
                    or any(stat.S_ISLNK(info.external_attr >> 16) for info in archive.infolist())):
                raise PackagingError("candidate_wheel_rejected")
            distributions = {name.split("/")[0] for name in names if ".dist-info/" in name}
            if len(distributions) != 1:
                raise PackagingError("candidate_wheel_metadata_rejected")
            distribution = next(iter(distributions))
            if not re.fullmatch(r"nexus_router-[A-Za-z0-9_.+-]+\.dist-info", distribution):
                raise PackagingError("candidate_wheel_metadata_rejected")
            def read_member(name, maximum):
                if archive.getinfo(name).file_size > maximum:
                    raise PackagingError("candidate_wheel_metadata_rejected")
                with archive.open(name) as stream:
                    result = stream.read(maximum + 1)
                if len(result) > maximum:
                    raise PackagingError("candidate_wheel_metadata_rejected")
                return result
            # METADATA legitimately embeds the project README/long description.
            # Keep it bounded without confusing description length with headers.
            meta = BytesParser().parsebytes(read_member(distribution + "/METADATA", 1024 * 1024),
                                           headersonly=True)
            wheel_meta = BytesParser().parsebytes(read_member(distribution + "/WHEEL", 16384))
            if (meta.get_all("Metadata-Version") not in (["2.1"], ["2.2"], ["2.3"], ["2.4"])
                    or meta.get_all("Name") != ["nexus-router"] or len(meta.get_all("Version", [])) != 1
                    or len(meta["Version"]) > 80 or not re.fullmatch(_VERSION, meta["Version"])
                    or distribution != "nexus_router-" + meta["Version"] + ".dist-info"
                    or wheel_meta.get_all("Wheel-Version") != ["1.0"]
                    or wheel_meta.get_all("Root-Is-Purelib") != ["true"]
                    or wheel_meta.get_all("Tag") != ["py3-none-any"]):
                raise PackagingError("candidate_wheel_metadata_rejected")
            record_name = distribution + "/RECORD"
            records = {}
            for row in csv.reader(io.StringIO(read_member(record_name, 256 * 1024).decode("utf-8"))):
                if len(row) != 3 or row[0] in records:
                    raise PackagingError("candidate_wheel_record_rejected")
                records[row[0]] = (row[1], row[2])
            if set(records) != set(names) or records[record_name] != ("", ""):
                raise PackagingError("candidate_wheel_record_rejected")
            for name in names:
                if (not name.startswith(("nexus/", distribution + "/"))
                        or name.endswith((".ovpn", ".key", ".log"))
                        or (name.startswith("nexus/management/service_assets/")
                            and name.removeprefix("nexus/management/service_assets/") not in ASSET_NAMES)):
                    raise PackagingError("candidate_wheel_content_rejected")
                if name == record_name:
                    continue
                digest, size = hashlib.sha256(), 0
                with archive.open(name) as stream:
                    while block := stream.read(1024 * 1024):
                        digest.update(block)
                        size += len(block)
                        if size > MAX_WHEEL:
                            raise PackagingError("candidate_wheel_rejected")
                encoded = base64.urlsafe_b64encode(digest.digest()).rstrip(b"=").decode()
                if records[name] != ("sha256=" + encoded, str(size)):
                    raise PackagingError("candidate_wheel_record_rejected")
            assets = {}
            for name in ASSET_NAMES:
                member = "nexus/management/service_assets/" + name
                if archive.getinfo(member).file_size > 16384:
                    raise PackagingError("candidate_assets_mismatch")
                with archive.open(member) as stream:
                    raw_asset = stream.read(16385)
                assets[name] = raw_asset
                if match_current_assets and raw_asset != (ASSETS / name).read_bytes():
                    raise PackagingError("candidate_assets_mismatch")
            # Rollback verifies a previous release's own hashed assets, not the
            # current builder's template text. ABI compatibility remains strict.
            for name in ("service-contract.json", "probe-policy.disabled.json"):
                if json.dumps(_decode(assets[name]), sort_keys=True) != json.dumps(
                        _decode((ASSETS / name).read_bytes()), sort_keys=True):
                    raise PackagingError("candidate_assets_mismatch")
            return "nexus_router-" + meta["Version"] + "-py3-none-any.whl", assets
    except (zipfile.BadZipFile, KeyError, RuntimeError, UnicodeError, csv.Error):
        raise PackagingError("candidate_wheel_rejected") from None


def stage_release(path, wheel, *, source_commit, platform_arch="unknown", dependency_lock=None):
    path = _workspace(path)
    if not _id(source_commit, 40):
        raise PackagingError("candidate_source_rejected")
    if platform_arch is not None and (not isinstance(platform_arch, str) or platform_arch.strip() == ""
            or platform_arch.lower() != platform_arch):
        raise PackagingError("candidate_platform_rejected")
    if (dependency_lock is not None and (type(dependency_lock) is not dict or len(dependency_lock) > 16
            or not all(isinstance(key, str) and re.fullmatch("[a-z][a-z0-9-]*", key) is not None
                       for key in dependency_lock)
            or not all(_id(value, 64) for value in dependency_lock.values()))):
        raise PackagingError("candidate_dependency_rejected")
    wheel_filename, _ = _wheel(wheel)
    release = _digest(wheel)
    with instance_lock(path):
        directory = path / "releases" / release
        _unlinked(directory)
        if directory.exists():
            existing = verify_release(path, release)
            if existing["source_commit"] != source_commit:
                raise PackagingError("candidate_provenance_changed")
            return existing
        directory.mkdir(mode=0o700)
        files = render_assets(release) | {"nexus.whl": wheel}
        manifest = dict(version=1, release=release, source_commit=source_commit,
                        protocol_version=1, custody_schema=1, applied=False,
                        platform_arch=platform_arch, dependency_lock=dependency_lock,
                        wheel_filename=wheel_filename, install_map=install_map(release, wheel_filename),
                        install_directories=install_directories(release),
                        files={name: _digest(raw) for name, raw in files.items()})
        for name, raw in files.items():
            private_write(directory / name, raw, create_only=True)
        private_write(directory / "manifest.json", json.dumps(manifest, sort_keys=True).encode(),
                      create_only=True)
        return verify_release(path, release)


def verify_release(path, release):
    path = _workspace(path)
    if not _id(release):
        raise PackagingError("candidate_release_rejected")
    directory = path / "releases" / release
    manifest = _decode(_read(directory / "manifest.json", 16384))
    names = set(ASSET_NAMES) | {"nexus.whl"}
    if (type(manifest) is not dict or set(manifest) != {
            "version", "release", "source_commit", "protocol_version", "custody_schema",
            "applied", "files", "install_map", "install_directories", "wheel_filename",
            "platform_arch", "dependency_lock"}
            or type(manifest["version"]) is not int or manifest["version"] != 1
            or manifest["release"] != release or not _id(manifest["source_commit"], 40)
            or type(manifest["protocol_version"]) is not int or manifest["protocol_version"] != 1
            or type(manifest["custody_schema"]) is not int or manifest["custody_schema"] != 1
            or manifest["applied"] is not False or type(manifest["files"]) is not dict
            or json.dumps(manifest["install_map"], sort_keys=True) != json.dumps(
                install_map(release, manifest["wheel_filename"]), sort_keys=True)
            or json.dumps(manifest["install_directories"], sort_keys=True) != json.dumps(
                install_directories(release), sort_keys=True)
            or set(manifest["files"]) != names
            or manifest["platform_arch"] is not None and (
                not isinstance(manifest["platform_arch"], str) or manifest["platform_arch"].strip() == ""
                or manifest["platform_arch"].lower() != manifest["platform_arch"])
            or manifest["dependency_lock"] is not None and (
                type(manifest["dependency_lock"]) is not dict or len(manifest["dependency_lock"]) > 16
                or not all(isinstance(key, str) and re.fullmatch("[a-z][a-z0-9-]*", key) is not None
                       for key in manifest["dependency_lock"])
                or not all(_id(value, 64) for value in manifest["dependency_lock"].values()))):
        raise PackagingError("candidate_manifest_rejected")
    if {p.name for p in directory.iterdir()} != names | {"manifest.json"}:
        raise PackagingError("candidate_unexpected_files")
    wheel_bytes = _read(directory / "nexus.whl", MAX_WHEEL)
    wheel_filename, wheel_assets = _wheel(wheel_bytes, match_current_assets=False)
    if wheel_filename != manifest["wheel_filename"]:
        raise PackagingError("candidate_wheel_metadata_rejected")
    assets = {name: raw.replace(b"@RELEASE@", release.encode()) for name, raw in wheel_assets.items()}
    for name in names:
        raw = wheel_bytes if name == "nexus.whl" else _read(directory / name, 16384)
        if _digest(raw) != manifest["files"][name] or (name in assets and raw != assets[name]):
            raise PackagingError("candidate_content_mismatch")
        if name == "nexus.whl":
            if _digest(raw) != release:
                raise PackagingError("candidate_wheel_rejected")
    return manifest


def selection(path):
    path = _workspace(path)
    pointer = path / "selection.json"
    if not pointer.exists():
        return dict(version=1, revision=0, selected=None, previous=None, applied=False)
    value = _decode(_read(pointer, 4096))
    if (type(value) is not dict or set(value) != {"version", "revision", "selected", "previous", "applied"}
            or type(value["version"]) is not int or value["version"] != 1
            or type(value["revision"]) is not int or value["revision"] < 1
            or not _id(value["selected"]) or (value["previous"] is not None and not _id(value["previous"]))
            or value["applied"] is not False):
        raise PackagingError("candidate_selection_rejected")
    return value


def select_release(path, release, *, expected_revision):
    """Select candidate artifacts only. An applied/verified host update is NOT implied."""
    path = _workspace(path)
    if type(expected_revision) is not int or expected_revision < 0:
        raise PackagingError("candidate_revision_rejected")
    with instance_lock(path):
        current = selection(path)
        if current["revision"] != expected_revision:
            raise PackagingError("candidate_selection_changed")
        verify_release(path, release)  # Reject incompatible custody/protocol BEFORE pointer change.
        if current["selected"] == release:
            return current
        result = dict(version=1, revision=current["revision"] + 1, selected=release,
                      previous=current["selected"], applied=False)
        temporary = path / (".selection-" + secrets.token_hex(16))
        try:
            private_write(temporary, json.dumps(result, sort_keys=True).encode(), create_only=True)
            _unlinked(path / "selection.json")
            os.replace(temporary, path / "selection.json")
            if os.name != "nt":
                descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
        finally:
            temporary.unlink(missing_ok=True)
        return result
