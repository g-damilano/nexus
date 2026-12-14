"""Explicitly injected local-file transport consumed by InactiveAcquisition.

Real synthetic temp files and a generated synthetic ZIP only; no network, no
real provider profiles, no credentials, no default wiring. The downstream
acquisition oracle (hash/size/public-profile/ZIP/readback) stays authoritative.
"""
import asyncio
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from nexus.providers.acquisition import (
    AcquisitionError, CandidatePlanV1, InactiveAcquisition, SampleEnvelopeV1,
    SingleProviderReleaseV1, OWNERSHIP, READY, read_candidate,
)
from nexus.providers import local_transport
from nexus.providers.local_transport import LocalFileTransport, LocalTransportError
from scripts.curate_provider_library import build_data_archive
from tests.test_provider_library import collection, PROFILE


def local_fixture(tmp_path):
    """Same synthetic collection/archive as the inactive-acquisition fixtures."""
    source = tmp_path / "source"
    source.mkdir()
    manifest = collection(source)
    (source / "README.md").write_text("Owned generated synthetic fixture.\n")
    archive_path = tmp_path / "release.zip"
    build_data_archive(source, archive_path)
    raw_archive = archive_path.read_bytes()
    manifest_raw = (source / "sample/manifest.json").read_bytes()
    raw_sample = (source / "sample/openvpn/Location/endpoint.ovpn").read_bytes()
    digest = hashlib.sha256(manifest_raw).hexdigest()
    sample = SampleEnvelopeV1(
        "sample", manifest["version"], digest, "openvpn/Location/endpoint.ovpn",
        "Location", "endpoint.ovpn", hashlib.sha256(raw_sample).hexdigest(), len(raw_sample))
    release = SingleProviderReleaseV1(
        "sample", manifest["version"], digest, manifest["version"],
        hashlib.sha256(raw_archive).hexdigest(), len(raw_archive), 1, sample)
    return source, archive_path, sample, release, raw_sample, raw_archive


def open_spy(monkeypatch):
    """Record real opens/closes without altering behavior; module-scoped os."""
    calls = {"open": [], "close": []}
    real_open, real_close = os.open, os.close

    def spy_open(path, flags, *args):
        fd = real_open(path, flags, *args)
        calls["open"].append(fd)
        return fd

    def spy_close(fd):
        calls["close"].append(fd)
        return real_close(fd)

    shim = SimpleNamespace(
        name=os.name, path=os.path, fspath=os.fspath, samestat=os.path.samestat,
        O_RDONLY=os.O_RDONLY, O_BINARY=getattr(os, "O_BINARY", 0),
        O_NOFOLLOW=getattr(os, "O_NOFOLLOW", 0), O_NONBLOCK=getattr(os, "O_NONBLOCK", 0),
        open=spy_open, fstat=os.fstat, read=os.read, close=spy_close,
    )
    monkeypatch.setattr(local_transport, "os", shim)
    return calls


def drive(acq, *, guard=None, remaining=lambda: 30.0):
    return asyncio.run(acq.sample(attempt_id="attempt-1", cancelled=asyncio.Event(),
                                  guard=guard or (lambda: None), remaining=remaining))


def files(root):
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in root.rglob("*") if path.is_file()}


def test_end_to_end_local_files_stream_sample_download_publish_readback(tmp_path, monkeypatch):
    source, archive_path, sample, release, raw_sample, raw_archive = local_fixture(tmp_path)
    calls = open_spy(monkeypatch)
    transport = LocalFileTransport(source / "sample/openvpn/Location/endpoint.ovpn",
                                   archive_path, sample=sample, release=release)
    parent = tmp_path / "candidates"
    parent.mkdir(mode=0o700)
    acq = InactiveAcquisition(release, transport, CandidatePlanV1(parent), "synthetic_initial")
    acq.protect_roots(source)
    before_source, before_archive = files(source), archive_path.read_bytes()
    assert drive(acq) == raw_sample
    descriptor = asyncio.run(acq.download(attempt_id="attempt-1", cancelled=asyncio.Event(),
                                           guard=lambda: None, remaining=lambda: 30.0))
    assert descriptor["manifest_sha256"] == release.manifest_sha256
    acq.publish(lambda: None)
    read_candidate(acq.plan.destination, release)
    marker = json.loads((acq.plan.destination / READY).read_bytes())
    assert marker["applied"] is False
    assert (acq.plan.destination / OWNERSHIP).exists()
    # Every opened descriptor was deterministically closed; sources untouched.
    assert calls["open"] and calls["open"] == calls["close"]
    assert files(source) == before_source and archive_path.read_bytes() == before_archive


def test_multi_chunk_stream_respects_sixty_four_kib_bound(tmp_path):
    source, archive_path, sample, release, raw_sample, _ = local_fixture(tmp_path)
    large = PROFILE + b"#" + b"x" * (131072 - len(PROFILE) - 1)
    large_path = tmp_path / "large-sample.ovpn"
    large_path.write_bytes(large)
    big_sample = replace(sample, profile_sha256=hashlib.sha256(large).hexdigest(),
                         profile_bytes=len(large))
    big_release = replace(release, sample=big_sample)
    transport = LocalFileTransport(large_path, archive_path, sample=big_sample, release=big_release)

    async def scenario():
        chunks = []
        stream = transport.sample_chunks(big_sample, attempt_id="attempt-1",
                                         cancelled=asyncio.Event())
        try:
            async for chunk in stream:
                chunks.append(chunk)
        finally:
            await stream.aclose()
        return chunks
    chunks = asyncio.run(scenario())
    assert b"".join(chunks) == large
    assert len(chunks) >= 2
    assert all(1 <= len(chunk) <= 65536 for chunk in chunks)


@pytest.mark.parametrize("fault", ["sample_hash", "release_hash", "constructor_binding"])
def test_binding_identity_mismatch_refuses_before_open(tmp_path, monkeypatch, fault):
    source, archive_path, sample, release, _, _ = local_fixture(tmp_path)
    calls = open_spy(monkeypatch)
    sample_file = source / "sample/openvpn/Location/endpoint.ovpn"
    if fault == "constructor_binding":
        other = replace(sample, profile_sha256="f" * 64)
        with pytest.raises(LocalTransportError):
            LocalFileTransport(sample_file, archive_path, sample=other, release=release)
        assert calls["open"] == []
        return
    transport = LocalFileTransport(sample_file, archive_path, sample=sample, release=release)
    if fault == "sample_hash":
        with pytest.raises(LocalTransportError):
            transport.sample_chunks(replace(sample, profile_sha256="f" * 64),
                                    attempt_id="attempt-1", cancelled=asyncio.Event())
    else:
        with pytest.raises(LocalTransportError):
            transport.release_chunks(replace(release, archive_sha256="e" * 64),
                                     attempt_id="attempt-1", cancelled=asyncio.Event())
    assert calls["open"] == []


@pytest.mark.parametrize("fault", [
    "relative", "traversal", "unc", "device", "directory", "bytes", "integer",
])
def test_nonlocal_or_unsafe_paths_refused(tmp_path, fault):
    source, archive_path, sample, release, _, _ = local_fixture(tmp_path)
    sample_file = source / "sample/openvpn/Location/endpoint.ovpn"
    bad = {
        "relative": Path("relative/endpoint.ovpn"),
        "traversal": tmp_path / "x" / ".." / "endpoint.ovpn",
        "unc": Path("\\\\server\\share\\endpoint.ovpn"),
        "device": Path("\\\\.\\C:\\endpoint.ovpn"),
        "directory": source,
        "bytes": os.fsencode(str(sample_file)),
        "integer": 7,
    }[fault]
    with pytest.raises(LocalTransportError):
        LocalFileTransport(bad, archive_path, sample=sample, release=release)
    with pytest.raises(LocalTransportError):
        LocalFileTransport(sample_file, bad, sample=sample, release=release)


def test_missing_file_refuses_without_leaking_path_content(tmp_path):
    source, archive_path, sample, release, _, _ = local_fixture(tmp_path)
    sample_file = source / "sample/openvpn/Location/endpoint.ovpn"
    transport = LocalFileTransport(sample_file, archive_path, sample=sample, release=release)
    sample_file.unlink()

    async def scenario():
        stream = transport.sample_chunks(sample, attempt_id="attempt-1",
                                         cancelled=asyncio.Event())
        try:
            return [chunk async for chunk in stream]
        finally:
            await stream.aclose()
    with pytest.raises(LocalTransportError) as exc:
        asyncio.run(scenario())
    # Fixed nonsecret refusal only: no filename, path or OS error content.
    assert "endpoint.ovpn" not in str(exc.value)
    assert str(tmp_path) not in str(exc.value)
    assert "endpoint.ovpn" not in repr(exc.value)


def test_windows_without_junction_detector_fails_closed(tmp_path, monkeypatch):
    # W2: module-level capability fact; without the Windows junction detector
    # the module must refuse rather than fall back permissively. Bounded to the
    # module attribute, not a fake OS/Path global patch.
    source, archive_path, sample, release, _, _ = local_fixture(tmp_path)
    sample_file = source / "sample/openvpn/Location/endpoint.ovpn"
    monkeypatch.setattr(local_transport, "_JUNCTION_CHECK", None)
    with pytest.raises(LocalTransportError) as exc:
        LocalFileTransport(sample_file, archive_path, sample=sample, release=release)
    text = str(exc.value) + repr(exc.value)
    assert "endpoint.ovpn" not in text
    assert str(tmp_path) not in text


def test_ancestor_stat_failure_is_fixed_refusal_without_details(tmp_path, monkeypatch):
    # W1: a synthetic filesystem stat failure on an ancestor check must become
    # the fixed LocalTransportError, never raw OSError details or the path.
    source, archive_path, sample, release, _, _ = local_fixture(tmp_path)
    sample_file = source / "sample/openvpn/Location/endpoint.ovpn"
    private = "private-canary-path-detail"
    real_symlink = Path.is_symlink

    def failing_symlink(self):
        if self == sample_file:
            raise OSError(private)
        return real_symlink(self)

    monkeypatch.setattr(Path, "is_symlink", failing_symlink)
    with pytest.raises(LocalTransportError) as exc:
        LocalFileTransport(sample_file, archive_path, sample=sample, release=release)
    text = str(exc.value) + repr(exc.value)
    assert private not in text
    assert "endpoint.ovpn" not in text
    assert str(tmp_path) not in text
    assert not isinstance(exc.value, OSError)


def test_symlink_and_junction_ancestors_fail_closed(tmp_path, monkeypatch):
    source, archive_path, sample, release, _, _ = local_fixture(tmp_path)
    sample_file = source / "sample/openvpn/Location/endpoint.ovpn"
    link = tmp_path / "link.ovpn"
    real_path = Path.is_symlink
    real_junction = Path.is_junction

    def fake_symlink(self):
        return True if self == link else real_path(self)

    def fake_junction(self):
        return True if self == link else real_junction(self)

    monkeypatch.setattr(Path, "is_symlink", fake_symlink)
    with pytest.raises(LocalTransportError):
        LocalFileTransport(link, archive_path, sample=sample, release=release)
    monkeypatch.setattr(Path, "is_symlink", real_path)
    monkeypatch.setattr(Path, "is_junction", fake_junction)
    with pytest.raises(LocalTransportError):
        LocalFileTransport(sample_file, link, sample=sample, release=release)
    monkeypatch.setattr(Path, "is_junction", real_junction)


def test_cancel_before_open_never_opens_descriptor(tmp_path, monkeypatch):
    source, archive_path, sample, release, _, _ = local_fixture(tmp_path)
    calls = open_spy(monkeypatch)
    transport = LocalFileTransport(source / "sample/openvpn/Location/endpoint.ovpn",
                                   archive_path, sample=sample, release=release)
    cancelled = asyncio.Event()
    cancelled.set()

    async def scenario():
        stream = transport.sample_chunks(sample, attempt_id="attempt-1", cancelled=cancelled)
        try:
            return [chunk async for chunk in stream]
        finally:
            await stream.aclose()
    with pytest.raises(AcquisitionError) as exc:
        asyncio.run(scenario())
    assert exc.value.reason == "cancelled"
    assert calls["open"] == []


def test_cancel_mid_stream_stops_and_closes_descriptor(tmp_path, monkeypatch):
    source, archive_path, sample, release, _, _ = local_fixture(tmp_path)
    large = PROFILE + b"#" + b"x" * (131072 - len(PROFILE) - 1)
    large_path = tmp_path / "large-sample.ovpn"
    large_path.write_bytes(large)
    big_sample = replace(sample, profile_sha256=hashlib.sha256(large).hexdigest(),
                         profile_bytes=len(large))
    big_release = replace(release, sample=big_sample)
    calls = open_spy(monkeypatch)
    transport = LocalFileTransport(large_path, archive_path, sample=big_sample, release=big_release)
    cancelled = asyncio.Event()

    async def scenario():
        stream = transport.sample_chunks(big_sample, attempt_id="attempt-1", cancelled=cancelled)
        seen = []
        try:
            seen.append(await anext(stream))
            cancelled.set()
            await anext(stream)
        except AcquisitionError as error:
            assert error.reason == "cancelled"
        finally:
            await stream.aclose()
        return seen
    seen = asyncio.run(scenario())
    assert seen and len(seen[0]) <= 65536
    assert calls["open"] == calls["close"] and len(calls["open"]) == 1


@pytest.mark.parametrize("fault", ["truncated", "wrong_hash", "grown", "identity_change"])
def test_downstream_oracle_stays_authoritative(tmp_path, fault):
    source, archive_path, sample, release, raw_sample, _ = local_fixture(tmp_path)
    sample_file = source / "sample/openvpn/Location/endpoint.ovpn"
    parent = tmp_path / "candidates"
    parent.mkdir(mode=0o700)
    if fault == "truncated":
        sample_file.write_bytes(raw_sample[:-1])
    elif fault == "wrong_hash":
        sample_file.write_bytes(b"y" + raw_sample[1:])
    elif fault == "grown":
        sample_file.write_bytes(raw_sample + b"z")
    transport = LocalFileTransport(sample_file, archive_path, sample=sample, release=release)
    acq = InactiveAcquisition(release, transport, CandidatePlanV1(parent), "synthetic_initial")
    acq.protect_roots(source)
    if fault == "identity_change":
        # Source replaced after binding: downstream hash oracle must refuse.
        replacement = tmp_path / "replacement.ovpn"
        replacement.write_bytes(b"y" + raw_sample[1:])
        os.replace(replacement, sample_file)
    expected = {"truncated": "release_invalid", "wrong_hash": "release_invalid",
                "grown": "archive_limit", "identity_change": "release_invalid"}[fault]
    with pytest.raises(AcquisitionError) as exc:
        drive(acq)
    assert exc.value.reason == expected


def test_downstream_guard_failure_closes_or_never_opens_descriptor(tmp_path, monkeypatch):
    source, archive_path, sample, release, _, _ = local_fixture(tmp_path)
    calls = open_spy(monkeypatch)
    transport = LocalFileTransport(source / "sample/openvpn/Location/endpoint.ovpn",
                                   archive_path, sample=sample, release=release)
    parent = tmp_path / "candidates"
    parent.mkdir(mode=0o700)
    acq = InactiveAcquisition(release, transport, CandidatePlanV1(parent), "synthetic_initial")
    acq.protect_roots(source)

    def guard():
        raise AcquisitionError("authority_changed")
    with pytest.raises(AcquisitionError) as exc:
        drive(acq, guard=guard)
    assert exc.value.reason == "authority_changed"
    # Guard refusal never leaves a descriptor open (or opens none at all).
    assert calls["open"] == calls["close"]
