"""Consumed synthetic sample/full streaming; real reader, no network/live state."""
import asyncio
from dataclasses import replace
import hashlib
import io
import json
from pathlib import Path
import stat
import zipfile

import pytest

from nexus.management.bootstrap import prepare_state
from nexus.management.provider_setup import ProviderSetup, SampleResult
from nexus.management.server import Management
from nexus.providers import acquisition as module
from nexus.providers.acquisition import (
    AcquisitionError, CandidatePlanV1, InactiveAcquisition, SampleEnvelopeV1,
    SingleProviderReleaseV1, OWNERSHIP, READY, FAILURE, read_candidate,
)
from nexus.providers.library import ProviderLibrary
from nexus.providers.public_data import public_profile
from scripts.curate_provider_library import build_data_archive, public_profile as curator_gate
from tests.test_provider_library import collection, PROFILE
from tests.test_management_service_control_http import Requests


USER, PASSWORD = "inactive-synthetic-user", "inactive-synthetic-password"
ROUTE = "/api/provider-setup"


class Transport:
    def __init__(self, sample, archive):
        self.sample_data, self.archive_data = sample, archive
        self.calls, self.closed = [], []
        self.hook = None

    async def chunks(self, kind, envelope, attempt_id, cancelled):
        self.calls.append((kind, attempt_id))
        data = self.sample_data if kind == "sample" else self.archive_data
        try:
            if self.hook:
                await self.hook(kind)
            for offset in range(0, len(data), 512):
                yield data[offset:offset + 512]
        finally:
            self.closed.append(kind)

    def sample_chunks(self, envelope, *, attempt_id, cancelled):
        assert type(envelope) is SampleEnvelopeV1
        return self.chunks("sample", envelope, attempt_id, cancelled)

    def release_chunks(self, envelope, *, attempt_id, cancelled):
        assert type(envelope) is SingleProviderReleaseV1
        return self.chunks("full", envelope, attempt_id, cancelled)


def fixture(tmp_path, *, intent="synthetic_initial", outcome="success"):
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
    parent = tmp_path / "candidates"
    parent.mkdir(mode=0o700)
    transport = Transport(raw_sample, raw_archive)
    acq = InactiveAcquisition(release, transport, CandidatePlanV1(parent), intent)
    acq.protect_roots(source)
    state = prepare_state(tmp_path / "state")
    now, captured = [100.], []
    async def verifier(context):
        assert context.profile == raw_sample
        assert USER not in repr(context) and PASSWORD not in repr(context)
        assert [call[0] for call in transport.calls] == ["sample"]
        return SampleResult(context.attempt_id, outcome, True)
    def factory(accounts):
        setup = ProviderSetup(ProviderLibrary(), accounts, verifier=verifier,
                              scope="synthetic", acquisition=acq, clock=lambda: now[0])
        captured.append(setup)
        return setup
    browser = Requests(state, provider_setup_factory=factory)
    return state, source, acq, transport, now, captured[0], browser


def row(value):
    return value["providers"][0]


async def operation(browser, name, revision, **extra):
    return await browser.request("POST", ROUTE, {
        "operation": name, "provider_id": "sample", "expected_revision": revision, **extra})


async def stage(browser, state):
    if not browser.session:
        await browser.login(state)
    response = await operation(browser, "credentials", "none", username=USER, password=PASSWORD)
    assert response.status == 200, response.text
    return row(json.loads(response.text))["revision"]


async def verify(browser, state):
    revision = await stage(browser, state)
    response = await operation(browser, "sample", revision, consent=True)
    assert response.status == 200, response.text
    assert row(json.loads(response.text))["phase"] == "sample_verified", response.text
    return row(json.loads(response.text))["revision"]


def files(root):
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in root.rglob("*") if path.is_file()}


def safe(value, state):
    text = json.dumps(value)
    for secret in (USER, PASSWORD, str(state.directory), "username_encrypted", "password_encrypted"):
        assert secret not in text
    assert value["runtime_applied"] is False
    assert value["accounts_changed"] is False and value["profiles_imported"] is False


def test_real_protected_sample_proof_full_reader_and_no_activation(tmp_path, monkeypatch):
    state, source, acq, transport, _, setup, browser = fixture(tmp_path)
    assert curator_gate is public_profile
    before_state, before_source = [], files(source)
    critical = state.config_path.read_bytes(), state.key_path.read_bytes()
    old_reader = setup.library
    monkeypatch.setattr(old_reader, "catalogue", lambda: pytest.fail("full reader before acquisition"))
    monkeypatch.setattr(old_reader, "manifest", lambda *_: pytest.fail("full manifest before acquisition"))
    monkeypatch.setattr(old_reader, "profile", lambda *_args, **_kw: pytest.fail("old sample lookup"))
    monkeypatch.setattr(setup.accounts, "save", lambda **_kw: pytest.fail("account mutation"))
    async def scenario():
        assert transport.calls == [] and not acq.plan.destination.exists()
        await browser.login(state)
        before_state.append(files(state.directory))
        revision = await stage(browser, state)
        assert transport.calls == [] and not acq.plan.destination.exists()
        response = await operation(browser, "sample", revision, consent=True)
        value = json.loads(response.text)
        assert row(value)["phase"] == "sample_verified", response.text
        assert [call[0] for call in transport.calls] == ["sample"]
        assert not acq.plan.destination.exists()
        revision = row(value)["revision"]
        response = await operation(browser, "complete", revision)
        assert response.status == 200, response.text
        value = json.loads(response.text)
        assert row(value)["phase"] == "candidate_ready", response.text
        assert value["candidate"]["state"] == "ready"
        assert [call[0] for call in transport.calls] == ["sample", "full"]
        assert transport.calls[0][1] == transport.calls[1][1]
        assert transport.closed == ["sample", "full"]
        safe(value, state)
        assert setup.library is old_reader
        assert all(not d.username and not d.password and d.verified_until == 0
                   for d in setup._drafts.values())
        assert (await operation(browser, "complete", revision)).status == 409
        fresh = row(value)["revision"]
        assert (await operation(browser, "cancel", fresh)).status == 200
        setup._drafts.clear()
        assert json.loads((await browser.request("GET", ROUTE)).text)["candidate"]["state"] == "ready"
        assert (await browser.request("GET", "/")).status == 503
        assert (await browser.request("GET", "/app.js")).status == 503
        browser.control.act.assert_not_called()
        await browser.app.cleanup()
    asyncio.run(scenario())
    assert files(state.directory) == before_state[0] and files(source) == before_source
    assert (state.config_path.read_bytes(), state.key_path.read_bytes()) == critical
    descriptor = read_candidate(acq.plan.destination, acq.release)
    assert descriptor["manifest_sha256"] == acq.release.manifest_sha256
    marker = json.loads((acq.plan.destination / READY).read_bytes())
    assert marker["applied"] is False and marker["live_verification"] == "not_run"


@pytest.mark.parametrize("outcome", ["credentials_rejected", "network_error", "tunnel_error", "unsupported_profile"])
def test_sample_failure_never_fetches_full(tmp_path, outcome):
    state, _, acq, transport, _, _, browser = fixture(tmp_path, outcome=outcome)
    async def scenario():
        revision = await stage(browser, state)
        result = json.loads((await operation(browser, "sample", revision, consent=True)).text)
        assert not row(result)["can_complete"]
        assert (await operation(browser, "complete", row(result)["revision"])).status == 409
        assert [call[0] for call in transport.calls] == ["sample"]
        assert not acq.plan.destination.exists()
    asyncio.run(scenario())


@pytest.mark.parametrize("kind", ["sample", "full"])
@pytest.mark.parametrize("fault", ["expiry", "cancel", "configuration", "cleanup", "provider_hold", "phase", "attempt", "release", "plan"])
def test_authority_during_await_prevents_proof_or_readiness(tmp_path, kind, fault):
    state, _, acq, transport, now, setup, browser = fixture(tmp_path)
    async def hook(current):
        if current != kind:
            return
        # Actual shared lock remains available while a transport is awaiting.
        async with browser.control.lock:
            pass
        key, draft = next(iter(setup._drafts.items()))
        if fault == "expiry":
            now[0] += 601
        elif fault == "cancel":
            setup.cancel_owner(key[0])
        elif fault == "configuration":
            state.config_path.write_bytes(state.config_path.read_bytes() + b"\n")
        elif fault == "cleanup":
            setup._cleanup_hold = True
        elif fault == "provider_hold":
            setup._setup_holds.add("sample")
        elif fault == "phase":
            draft.phase = "sample_required"
        elif fault == "attempt":
            setup._inflight[key] = object()
        elif fault == "release":
            acq.release = replace(acq.release, archive_sha256="d" * 64)
        else:
            acq.plan = CandidatePlanV1(state.directory)
    transport.hook = hook
    async def scenario():
        revision = await verify(browser, state) if kind == "full" else await stage(browser, state)
        response = await operation(browser, "complete" if kind == "full" else "sample", revision,
                                   **({} if kind == "full" else {"consent": True}))
        assert response.status in {200, 409, 503}, response.text
        assert not (acq.plan.destination / READY).exists()
        assert all(not d.username and not d.password for d in setup._drafts.values())
        if kind == "sample":
            assert [call[0] for call in transport.calls] == ["sample"]
    asyncio.run(scenario())


@pytest.mark.parametrize("fault", ["empty", "nonbytes", "zero_chunk", "big_chunk", "short", "overflow", "hash", "unsafe"])
def test_stream_or_sample_safety_refusal(tmp_path, fault):
    state, _, acq, transport, _, setup, browser = fixture(tmp_path)
    original = transport.sample_data
    async def chunks(*_args, **_kwargs):
        try:
            if fault == "empty":
                return
            if fault == "nonbytes":
                yield "bad"
            elif fault == "zero_chunk":
                yield b""
            elif fault == "big_chunk":
                yield b"x" * 65537
            elif fault == "short":
                yield original[:-1]
            elif fault == "overflow":
                yield original + b"x"
            elif fault == "hash":
                yield b"x" * len(original)
            else:
                yield original
        finally:
            transport.closed.append("sample")
    if fault == "unsafe":
        original += b"up /synthetic/forbidden\n"
        sample = replace(acq.release.sample, profile_sha256=hashlib.sha256(original).hexdigest(),
                         profile_bytes=len(original))
        acq.release = replace(acq.release, sample=sample)
    transport.sample_chunks = chunks
    called = []
    async def verifier(_context):
        called.append(True)
        raise AssertionError
    setup.verifier = verifier
    async def scenario():
        revision = await stage(browser, state)
        response = await operation(browser, "sample", revision, consent=True)
        assert response.status == 200
        assert not row(json.loads(response.text))["can_complete"]
        assert called == [] and transport.closed == ["sample"]
        assert not acq.plan.destination.exists()
    asyncio.run(scenario())


def zip_bytes(entries, compression=zipfile.ZIP_STORED):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, raw, kind in entries:
            info = zipfile.ZipInfo()
            info.filename = name  # Preserve deliberately unsafe original Windows spelling.
            info.external_attr = kind << 16
            info.compress_type = compression
            archive.writestr(info, raw)
    return output.getvalue()


@pytest.mark.parametrize("fault", [
    "backslash", "traversal", "absolute", "drive", "reserved", "alias", "duplicate",
    "symlink", "special", "directory", "extra", "missing", "foreign", "unsafe_profile",
    "bad_json", "bad_manifest", "big_readme", "bad_text",
])
def test_hash_valid_archive_refused_whole(tmp_path, fault):
    state, source, acq, transport, _, _, browser = fixture(tmp_path)
    entries = [(p.relative_to(source).as_posix(), p.read_bytes(), stat.S_IFREG)
               for p in source.rglob("*") if p.is_file()]
    if fault in {"backslash", "traversal", "absolute", "drive", "reserved"}:
        name = {"backslash": "sample\\evil.ovpn", "traversal": "../outside",
                "absolute": "/absolute", "drive": "C:escape", "reserved": "NUL.txt"}[fault]
        entries.append((name, b"bad", stat.S_IFREG))
    elif fault in {"alias", "duplicate"}:
        name, raw, kind = entries[0]
        entries.append((name.upper() if fault == "alias" else name, raw, kind))
    elif fault in {"symlink", "special", "directory"}:
        name, raw, _ = entries[0]
        entries[0] = (name, raw, {"symlink": stat.S_IFLNK, "special": stat.S_IFIFO,
                                 "directory": stat.S_IFDIR}[fault])
    elif fault in {"extra", "foreign"}:
        entries.append(("other/manifest.json" if fault == "foreign" else "extra.txt", b"{}", stat.S_IFREG))
    elif fault == "missing":
        entries = [e for e in entries if e[0] != "README.md"]
    elif fault in {"bad_json", "big_readme", "bad_text"}:
        target = "index.json" if fault == "bad_json" else "README.md"
        raw = b'{"schema":1,"schema":1}' if fault == "bad_json" else (
            b"x" * 65537 if fault == "big_readme" else b"\xff")
        entries = [(name, raw if name == target else data, kind) for name, data, kind in entries]
    elif fault == "bad_manifest":
        entries = [(name, data + b"\n" if name.endswith("manifest.json") else data, kind)
                   for name, data, kind in entries]
    else:
        # Extra non-sample public-data violation, hashes and manifest/index all valid.
        manifest = json.loads((source / "sample/manifest.json").read_bytes())
        raw = PROFILE + b"up /forbidden\n"
        manifest["profiles"].append({"path": "openvpn/Location/unsafe.ovpn", "region": "Location",
                                     "filename": "unsafe.ovpn", "sha256": hashlib.sha256(raw).hexdigest()})
        manifest["profile_count"] = 2
        manifest_raw = json.dumps(manifest).encode()
        digest = hashlib.sha256(manifest_raw).hexdigest()
        index = json.loads((source / "index.json").read_bytes())
        index["providers"][0]["manifest_sha256"] = digest
        entries = [(name, manifest_raw if name == "sample/manifest.json" else
                    json.dumps(index).encode() if name == "index.json" else data, kind)
                   for name, data, kind in entries]
        entries.append(("sample/openvpn/Location/unsafe.ovpn", raw, stat.S_IFREG))
        acq.release = replace(acq.release, manifest_sha256=digest, profile_count=2,
                              sample=replace(acq.release.sample, manifest_sha256=digest))
    archive = zip_bytes(entries)
    transport.archive_data = archive
    acq.release = replace(acq.release, archive_bytes=len(archive), archive_sha256=hashlib.sha256(archive).hexdigest())
    before = []
    critical = state.config_path.read_bytes(), state.key_path.read_bytes()
    async def scenario():
        await browser.login(state)
        before.append(files(state.directory))
        revision = await verify(browser, state)
        response = await operation(browser, "complete", revision)
        assert response.status == 200, response.text
        value = json.loads(response.text)
        assert row(value)["phase"] == "candidate_rejected", response.text
        assert not (acq.plan.destination / READY).exists()
        assert (acq.plan.destination / OWNERSHIP).exists()
        assert (acq.plan.destination / FAILURE).exists()
        safe(value, state)
    asyncio.run(scenario())
    assert files(state.directory) == before[0]
    assert (state.config_path.read_bytes(), state.key_path.read_bytes()) == critical


@pytest.mark.parametrize("fault", ["overlap", "existing", "late_cleanup", "write", "reader", "postpublish"])
def test_disjoint_readiness_failures_and_uncertainty(tmp_path, monkeypatch, fault):
    state, source, acq, _, _, setup, browser = fixture(tmp_path)
    if fault == "overlap":
        acq.plan = CandidatePlanV1(state.directory)
    elif fault == "existing":
        acq.plan.destination.mkdir()
        (acq.plan.destination / "user.txt").write_text("preserve")
    async def scenario():
        await browser.login(state)
        before.append((files(state.directory), files(source)))
        if fault in {"overlap", "existing"}:
            revision = await stage(browser, state)
            response = await operation(browser, "sample", revision, consent=True)
            assert not row(json.loads(response.text))["can_complete"]
            return
        revision = await verify(browser, state)
        if fault == "late_cleanup":
            check = module._reader_check
            reads = []
            def changed(*args):
                value = check(*args)
                reads.append(True)
                if len(reads) == 2:
                    setup._cleanup_hold = True
                return value
            monkeypatch.setattr(module, "_reader_check", changed)
        elif fault == "write":
            def fail(*args):
                raise OSError("private-canary")
            monkeypatch.setattr(module, "_json_write", fail)
        elif fault == "reader":
            def fail(*args):
                raise ValueError("private-canary")
            monkeypatch.setattr(module, "_reader_check", fail)
        else:
            publish = acq.publish
            def fail(guard):
                publish(guard)
                raise OSError("private-canary")
            monkeypatch.setattr(acq, "publish", fail)
        response = await operation(browser, "complete", revision)
        assert response.status == 200, response.text
        value = json.loads(response.text)
        assert "private-canary" not in response.text
        if fault == "postpublish":
            assert row(value)["phase"] == "candidate_unconfirmed"
            assert value["candidate"]["state"] == "ready"
            read_candidate(acq.plan.destination, acq.release)
        else:
            assert row(value)["phase"] in {"candidate_rejected", "candidate_unconfirmed"}
            assert not (acq.plan.destination / READY).exists()
    before = []
    critical = state.config_path.read_bytes(), state.key_path.read_bytes()
    asyncio.run(scenario())
    assert (files(state.directory), files(source)) == before[0]
    assert (state.config_path.read_bytes(), state.key_path.read_bytes()) == critical


@pytest.mark.parametrize("configured", [False, True])
def test_configured_eligibility_canonical_only(tmp_path, configured):
    state, _, acq, transport, _, setup, browser = fixture(tmp_path, intent="configured_update")
    if configured:
        setup.accounts.save(
            expected_revision=setup.accounts.snapshot()["configuration_revision"],
            endpoint_ids=["Location:old"], username="old-synthetic", password="old-synthetic",
            provider_binding={"provider_id": "sample", "library_version": "2026.12.06.1",
                              "manifest_sha256": "c" * 64})
    async def scenario():
        await browser.login(state)
        response = await operation(browser, "credentials", "none", username=USER, password=PASSWORD)
        if not configured:
            assert response.status in {400, 409, 503}
            assert transport.calls == [] and not acq.plan.destination.exists()
        else:
            assert response.status == 200, response.text
            response = await operation(browser, "sample", row(json.loads(response.text))["revision"], consent=True)
            assert row(json.loads(response.text))["can_complete"]
    asyncio.run(scenario())


def test_envelope_types_defaults_and_limits(tmp_path):
    state, _, acq, _, _, setup, _ = fixture(tmp_path)
    for size in (0, True, 131073):
        with pytest.raises(AcquisitionError):
            replace(acq.release.sample, profile_bytes=size)
    for field, value in (("archive_bytes", 33554433), ("archive_bytes", True),
                         ("profile_count", 10001), ("archive_sha256", "A" * 64)):
        with pytest.raises(AcquisitionError):
            replace(acq.release, **{field: value})
    default = ProviderSetup(ProviderLibrary(), setup.accounts)
    assert default.acquisition is None and default.snapshot("owner")["providers"] == []
    assert not acq.plan.destination.exists()


@pytest.mark.parametrize("kind", ["sample", "full"])
def test_stalled_stream_uses_original_remaining_lifetime(tmp_path, kind):
    state, _, acq, transport, now, setup, browser = fixture(tmp_path)
    async def hook(current):
        if current == kind:
            await asyncio.Event().wait()
    transport.hook = hook
    async def scenario():
        revision = await verify(browser, state) if kind == "full" else await stage(browser, state)
        draft = next(iter(setup._drafts.values()))
        cutoff = draft.verified_until if kind == "full" else draft.created + setup.DRAFT_SECONDS
        now[0] = cutoff - 0.01
        response = await operation(browser, "complete" if kind == "full" else "sample", revision,
                                   **({} if kind == "full" else {"consent": True}))
        assert response.status == 200
        assert kind in transport.closed
        assert not (acq.plan.destination / READY).exists()
        assert all(not d.username and not d.password for d in setup._drafts.values())
    asyncio.run(scenario())


@pytest.mark.parametrize("fault", ["boolean", "dictionary", "wrong_attempt", "unclean", "close"])
def test_untyped_or_unclean_result_cannot_authorize_full(tmp_path, fault):
    state, _, acq, transport, _, setup, browser = fixture(tmp_path)
    async def verifier(context):
        if fault == "boolean":
            return True
        if fault == "dictionary":
            return {"verified": True}
        return SampleResult("wrong" if fault == "wrong_attempt" else context.attempt_id, "success", False)
    setup.verifier = verifier
    if fault == "close":
        raw = transport.sample_data
        async def broken(*_args, **_kwargs):
            try:
                yield raw
            finally:
                raise RuntimeError("private-close-canary")
        transport.sample_chunks = broken
    async def scenario():
        revision = await stage(browser, state)
        response = await operation(browser, "sample", revision, consent=True)
        assert response.status == 200 and "private-close-canary" not in response.text
        value = json.loads(response.text)
        assert not row(value)["can_complete"] and setup._cleanup_hold
        assert (await operation(browser, "complete", row(value)["revision"])).status == 409
        assert not any(kind == "full" for kind, _ in transport.calls)
        assert not acq.plan.destination.exists()
    asyncio.run(scenario())


@pytest.mark.parametrize("field", ["envelope", "path", "intent", "eligibility", "proof", "transport"])
def test_protected_route_refuses_acquisition_authority_fields(tmp_path, field):
    state, _, acq, transport, _, _, browser = fixture(tmp_path)
    async def scenario():
        revision = await stage(browser, state)
        response = await operation(browser, "sample", revision, consent=True, **{field: True})
        assert response.status == 400
        assert transport.calls == [] and not acq.plan.destination.exists()
    asyncio.run(scenario())


@pytest.mark.parametrize("boundary", ["sample", "readme"])
def test_actual_positive_file_size_boundary(tmp_path, boundary):
    state, source, acq, transport, _, setup, browser = fixture(tmp_path)
    if boundary == "sample":
        raw = PROFILE + b"#" + b"x" * (131072 - len(PROFILE) - 1)
        transport.sample_data = raw
        acq.release = replace(acq.release, sample=replace(
            acq.release.sample, profile_bytes=len(raw), profile_sha256=hashlib.sha256(raw).hexdigest()))
        async def verifier(context):
            assert context.profile == raw
            assert USER not in repr(context) and PASSWORD not in repr(context)
            assert [call[0] for call in transport.calls] == ["sample"]
            return SampleResult(context.attempt_id, "success", True)
        setup.verifier = verifier
    else:
        entries = [(path.relative_to(source).as_posix(),
                    b"x" * 65536 if path.name == "README.md" else path.read_bytes(), stat.S_IFREG)
                   for path in source.rglob("*") if path.is_file()]
        archive = zip_bytes(entries)
        transport.archive_data = archive
        acq.release = replace(acq.release, archive_bytes=len(archive), archive_sha256=hashlib.sha256(archive).hexdigest())
    async def scenario():
        revision = await verify(browser, state)
        if boundary == "readme":
            value = json.loads((await operation(browser, "complete", revision)).text)
            assert row(value)["phase"] == "candidate_ready"
    asyncio.run(scenario())


def test_actual_expansion_budget_refuses_before_excess_profile_write(tmp_path):
    state, source, acq, transport, _, _, browser = fixture(tmp_path)
    manifest = json.loads((source / "sample/manifest.json").read_bytes())
    large = PROFILE + b"#" + b"x" * (131072 - len(PROFILE) - 1)
    extras = []
    for number in range(512):
        filename = f"large-{number}.ovpn"
        path = f"openvpn/Location/{filename}"
        manifest["profiles"].append({"path": path, "region": "Location", "filename": filename,
                                     "sha256": hashlib.sha256(large).hexdigest()})
        extras.append(("sample/" + path, large, stat.S_IFREG))
    manifest["profile_count"] = len(manifest["profiles"])
    raw = json.dumps(manifest).encode()
    digest = hashlib.sha256(raw).hexdigest()
    index = json.loads((source / "index.json").read_bytes())
    index["providers"][0]["manifest_sha256"] = digest
    entries = [(p.relative_to(source).as_posix(), raw if p.name == "manifest.json" else
                json.dumps(index).encode() if p.name == "index.json" else p.read_bytes(), stat.S_IFREG)
               for p in source.rglob("*") if p.is_file()] + extras
    archive = zip_bytes(entries, zipfile.ZIP_DEFLATED)
    transport.archive_data = archive
    acq.release = replace(acq.release, manifest_sha256=digest, profile_count=len(manifest["profiles"]),
                          sample=replace(acq.release.sample, manifest_sha256=digest),
                          archive_bytes=len(archive), archive_sha256=hashlib.sha256(archive).hexdigest())
    async def scenario():
        revision = await verify(browser, state)
        value = json.loads((await operation(browser, "complete", revision)).text)
        assert row(value)["phase"] == "candidate_rejected"
        assert not (acq.plan.destination / READY).exists()
        paths = list((acq.plan.destination / "library/sample/openvpn").rglob("*.ovpn"))
        assert sum(path.stat().st_size for path in paths) <= 64 * 1024 * 1024
        assert (acq.plan.destination / FAILURE).exists()
    asyncio.run(scenario())


@pytest.mark.parametrize("kind", ["sample", "full"])
@pytest.mark.parametrize("expired", [False, True])
def test_close_budget_uses_original_remaining_lifetime(tmp_path, monkeypatch, kind, expired):
    state, _, acq, transport, now, setup, browser = fixture(tmp_path)
    cutoff, close_calls, supplied = [], [], []
    close_entered = asyncio.Event()
    real_wait_for = asyncio.wait_for
    stream_factory = transport.sample_chunks if kind == "sample" else transport.release_chunks

    async def blocked_close():
        close_entered.set()
        await asyncio.Event().wait()

    class ClosingIterator:
        def __init__(self, stream):
            self.stream = stream

        def __aiter__(self):
            return self

        async def __anext__(self):
            try:
                return await anext(self.stream)
            except StopAsyncIteration:
                now[0] = cutoff[0] if expired else cutoff[0] - 0.25
                raise

        def aclose(self):
            close_calls.append(cutoff[0] - now[0])
            return blocked_close()

    def wrapped(*args, **kwargs):
        return ClosingIterator(stream_factory(*args, **kwargs))

    async def observed_wait_for(awaitable, timeout):
        if getattr(awaitable, "cr_code", None) is blocked_close.__code__:
            supplied.append((cutoff[0] - now[0], timeout))
            # Deterministic cooperative deadline event, not a wall-clock benchmark.
            task = asyncio.create_task(awaitable)
            await asyncio.sleep(0)
            assert close_entered.is_set()
            now[0] = cutoff[0]
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            raise TimeoutError
        return await real_wait_for(awaitable, timeout=timeout)

    async def scenario():
        revision = await verify(browser, state) if kind == "full" else await stage(browser, state)
        draft = next(iter(setup._drafts.values()))
        cutoff.append(draft.verified_until if kind == "full" else draft.created + setup.DRAFT_SECONDS)
        before = files(state.directory)
        monkeypatch.setattr(transport, "sample_chunks" if kind == "sample" else "release_chunks", wrapped)
        monkeypatch.setattr(module.asyncio, "wait_for", observed_wait_for)
        response = await operation(browser, "complete" if kind == "full" else "sample", revision,
                                   **({} if kind == "full" else {"consent": True}))
        assert response.status == 200, response.text
        assert supplied == ([] if expired else [(0.25, 0.25)])
        assert close_calls == ([] if expired else [0.25])
        assert not (acq.plan.destination / READY).exists()
        assert setup._acquisition_proofs == {}
        assert all(not d.username and not d.password for d in setup._drafts.values())
        assert files(state.directory) == before
        if kind == "sample":
            assert setup._cleanup_hold and not row(json.loads(response.text))["can_complete"]
            assert [call[0] for call in transport.calls] == ["sample"]
        else:
            assert json.loads((acq.plan.destination / FAILURE).read_bytes())["reason"] == "transport_failed"
            assert row(json.loads(response.text))["phase"] == "candidate_rejected"
        await browser.app.cleanup()

    asyncio.run(scenario())
