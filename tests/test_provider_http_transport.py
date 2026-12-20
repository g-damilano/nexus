"""Explicitly injected HTTP transport seam: consent, allowlist, caps, cancellation.

Fully mocked session factory only; no sockets, no real provider bytes, no
credentials, no default wiring. The shipped metadata catalog is read strictly
through the existing reader; artifact URLs are synthetic hostnames bound to a
synthetic catalog fixture. The downstream acquisition oracle (hash/size/
public-profile) stays authoritative and is never weakened here.
"""
import asyncio
import hashlib
import json
from pathlib import Path

import pytest

from nexus.providers.acquisition import (
    PROFILE_LIMIT, AcquisitionError, SampleEnvelopeV1,
    SingleProviderReleaseV1,
)
from nexus.providers import http_transport
from nexus.providers.http_transport import (
    CHUNK, HttpProviderTransport, OperatorConsentV1,
)


REPO = Path(__file__).resolve().parents[1]
CATALOG_ROOT = REPO / "src" / "nexus" / "providers"
MIRROR_ROOT = REPO / "nexus" / "providers"
SHIPPED_HOSTS = {"www.privateinternetaccess.com", "account.protonvpn.com",
                 "my.nordaccount.com", "www.ivpn.net", "windscribe.com",
                 "airvpn.org"}
SYNTHETIC_HOST = "provider-fetch.invalid"
VERSION = "2026.12.20.1"


def consent(*providers):
    return OperatorConsentV1(True, providers or ("sample",))


def fixture(tmp_path, hosts=(SYNTHETIC_HOST,), services=None):
    """Synthetic catalog fixture plus valid envelopes; no real provider data."""
    if services is None:
        services = [{"id": "sample", "name": "Synthetic Sample",
                     "website": f"https://{SYNTHETIC_HOST}",
                     "credential_type": "username_password",
                     "ovpn": {"availability": "official_download",
                              "source_kind": "official_zip",
                              "source": f"https://{hosts[0]}/openvpn/",
                              "distribution": "not_cleared_for_redistribution"},
                     "notes": "Synthetic fixture row."}]
    root = tmp_path / "catalog-root"
    root.mkdir(exist_ok=True)
    (root / "catalog.json").write_bytes(json.dumps({
        "schema": 1, "catalog_version": VERSION, "services": services,
    }).encode())
    raw_sample = b"sample-bytes"
    raw_archive = b"archive-bytes"
    manifest_digest = hashlib.sha256(raw_sample).hexdigest()
    sample = SampleEnvelopeV1(
        "sample", VERSION, manifest_digest, "openvpn/Location/endpoint.ovpn",
        "Location", "endpoint.ovpn", hashlib.sha256(raw_sample).hexdigest(),
        len(raw_sample))
    release = SingleProviderReleaseV1(
        "sample", VERSION, manifest_digest, VERSION,
        hashlib.sha256(raw_archive).hexdigest(), len(raw_archive), 1, sample)
    return root, sample, release


class FakeResponse:
    """Mocked aiohttp response: fixed pieces, optional status, fixed release."""

    def __init__(self, pieces, status=200, oversized=False):
        self._pieces = list(pieces)
        self.status = status
        self.oversized = oversized
        self.released = False
        self.reads = []

    async def read(self, n=-1):
        self.reads.append(n)
        if not self._pieces:
            return b""
        piece = self._pieces.pop(0)
        if self.oversized:
            return piece
        return piece[:n] if n >= 0 and len(piece) > n else piece

    async def release(self):
        self.released = True


class FakeSession:
    """Mocked ClientSession: records the request, returns the fixed response."""

    def __init__(self, response):
        self.response = response
        self.calls = []
        self.closed = False

    async def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.response

    async def close(self):
        self.closed = True


def transport_for(tmp_path, *, hosts=(SYNTHETIC_HOST,), response=None,
                  providers=("sample",), catalog_root=None, sample_url=None,
                  release_url=None, confirmed=True):
    root, sample, release = fixture(tmp_path, hosts=hosts)
    session = FakeSession(response if response is not None else FakeResponse([]))
    instance = HttpProviderTransport(
        consent=OperatorConsentV1(confirmed, providers),
        catalog_root=catalog_root or root,
        sample_url=sample_url or f"https://{hosts[0]}/sample.ovpn",
        release_url=release_url or f"https://{hosts[0]}/release.zip",
        session_factory=lambda: session,
    )
    return instance, session, sample, release


def collect(stream):
    async def scenario():
        chunks = []
        try:
            async for chunk in stream:
                chunks.append(chunk)
        finally:
            await stream.aclose()
        return chunks
    return asyncio.run(scenario())


# ---------------------------------------------------------------- consent gate

def test_consent_missing_or_unconfirmed_or_empty_refuses(tmp_path):
    root, sample, _release = fixture(tmp_path)
    kwargs = dict(catalog_root=root,
                  sample_url=f"https://{SYNTHETIC_HOST}/s.ovpn",
                  release_url=f"https://{SYNTHETIC_HOST}/r.zip")
    for bad in (None, "consent", 7):
        with pytest.raises(AcquisitionError) as exc:
            HttpProviderTransport(consent=bad, **kwargs)
        assert exc.value.reason == "authority_changed"
    for bad in (OperatorConsentV1(False, ("sample",)),
                OperatorConsentV1(True, ()),
                OperatorConsentV1(True, ("",)),
                OperatorConsentV1(True, ["sample"]),
                OperatorConsentV1(1, ("sample",))):
        with pytest.raises(AcquisitionError) as exc:
            HttpProviderTransport(consent=bad, **kwargs)
        assert exc.value.reason == "authority_changed"


def test_valid_consent_constructs_without_fetching(tmp_path):
    instance, session, sample, _release = transport_for(tmp_path)
    assert session.calls == []  # construction alone never fetches
    assert instance._allowed_hosts == frozenset({SYNTHETIC_HOST})


def test_unconsented_provider_refused_before_any_io(tmp_path):
    instance, session, sample, _release = transport_for(tmp_path, providers=("other",))
    with pytest.raises(AcquisitionError) as exc:
        collect(instance.sample_chunks(sample, attempt_id="attempt-1",
                                       cancelled=asyncio.Event()))
    assert exc.value.reason == "authority_changed"
    assert session.calls == []


# ---------------------------------------------------------------- allowlist

def test_allowlist_is_exact_host_no_subdomain_or_suffix(tmp_path):
    # Shipped catalog allowlist includes www.privateinternetaccess.com;
    # a lookalike host must refuse at construction, not suffix-match.
    with pytest.raises(AcquisitionError) as exc:
        HttpProviderTransport(
            consent=consent("pia"), catalog_root=CATALOG_ROOT,
            sample_url="https://evilprivateinternetaccess.com/s.ovpn",
            release_url="https://www.privateinternetaccess.com/r.zip",
            session_factory=lambda: FakeSession(FakeResponse([])))
    assert exc.value.reason == "authority_changed"
    # The exact shipped host constructs fine (still no fetch at construction).
    HttpProviderTransport(
        consent=consent("pia"), catalog_root=CATALOG_ROOT,
        sample_url="https://www.privateinternetaccess.com/s.ovpn",
        release_url="https://www.privateinternetaccess.com/r.zip",
        session_factory=lambda: FakeSession(FakeResponse([])))


def test_shipped_catalog_allowlist_hosts(tmp_path):
    root, _sample, _release = fixture(tmp_path)
    instance = HttpProviderTransport(
        consent=consent("pia"), catalog_root=CATALOG_ROOT,
        sample_url="https://www.privateinternetaccess.com/s.ovpn",
        release_url="https://www.privateinternetaccess.com/r.zip",
        session_factory=lambda: FakeSession(FakeResponse([])))
    assert instance._allowed_hosts == frozenset(SHIPPED_HOSTS)


def test_artifact_url_violations_refuse(tmp_path):
    root, _sample, _release = fixture(tmp_path)
    valid = "https://www.privateinternetaccess.com/r.zip"
    for url in ("http://www.privateinternetaccess.com/s.ovpn",      # not https
                "https://user:pass@www.privateinternetaccess.com/s.ovpn",  # userinfo
                "https://www.privateinternetaccess.com:8443/s.ovpn",      # port
                "https://1.2.3.4/s.ovpn",                             # IP literal
                "https:///s.ovpn",                                    # no host
                "",                                                    # empty
                7):
        with pytest.raises(AcquisitionError) as exc:
            HttpProviderTransport(
                consent=consent("pia"), catalog_root=CATALOG_ROOT,
                sample_url=url,
                release_url=valid,
                session_factory=lambda: FakeSession(FakeResponse([])))
        assert exc.value.reason == "authority_changed"
        # Fixed nonsecret refusal: never echoes the URL.
        assert "privateinternetaccess" not in str(exc.value)


def test_catalog_source_violation_refuses_construction(tmp_path):
    root = tmp_path / "bad-catalog-root"
    root.mkdir()
    (root / "catalog.json").write_bytes(json.dumps({
        "schema": 1, "catalog_version": VERSION,
        "services": [{"id": "sample", "name": "Synthetic",
                      "website": "https://provider-fetch.invalid",
                      "credential_type": "username_password",
                      "ovpn": {"availability": "official_download",
                               "source_kind": "official_zip",
                               "source": "https://1.2.3.4/openvpn/",
                               "distribution": "not_cleared_for_redistribution"},
                      "notes": "Synthetic fixture row."}],
    }).encode())
    with pytest.raises(AcquisitionError) as exc:
        HttpProviderTransport(
            consent=consent("sample"), catalog_root=root,
            sample_url="https://provider-fetch.invalid/s.ovpn",
            release_url="https://provider-fetch.invalid/r.zip",
            session_factory=lambda: FakeSession(FakeResponse([])))
    assert exc.value.reason == "authority_changed"


def test_redirects_never_followed_and_3xx_is_transport_failed(tmp_path):
    response = FakeResponse([b"x"], status=302)
    instance, session, sample, _release = transport_for(tmp_path, response=response)
    with pytest.raises(AcquisitionError) as exc:
        collect(instance.sample_chunks(sample, attempt_id="attempt-1",
                                       cancelled=asyncio.Event()))
    assert exc.value.reason == "transport_failed"
    assert session.calls and session.calls[0][1].get("allow_redirects") is False
    assert response.released  # response released even on refusal


def test_fetch_time_host_recheck_refuses_before_io(tmp_path, monkeypatch):
    instance, session, sample, _release = transport_for(tmp_path)
    # Simulate a mutated artifact URL after construction: the fetch-time
    # re-check must refuse before any session I/O.
    monkeypatch.setattr(instance, "_sample_url", "https://evil.example/s.ovpn")
    with pytest.raises(AcquisitionError) as exc:
        collect(instance.sample_chunks(sample, attempt_id="attempt-1",
                                       cancelled=asyncio.Event()))
    assert exc.value.reason == "authority_changed"
    assert session.calls == []


# ---------------------------------------------------------------- caps and chunks

def test_sample_stream_yields_bounded_chunks_and_respects_cap(tmp_path):
    body = b"a" * (PROFILE_LIMIT + 4096)  # over PROFILE_LIMIT in 64 KiB pieces
    pieces = [body[i:i + CHUNK] for i in range(0, len(body), CHUNK)]
    response = FakeResponse(pieces)
    instance, session, sample, _release = transport_for(tmp_path, response=response)
    with pytest.raises(AcquisitionError) as exc:
        collect(instance.sample_chunks(sample, attempt_id="attempt-1",
                                       cancelled=asyncio.Event()))
    assert exc.value.reason == "archive_limit"
    assert all(1 <= read <= CHUNK for read in response.reads)
    assert response.released


def test_release_stream_caps_at_archive_limit(tmp_path):
    # 513 in-contract 64 KiB pieces: the total crosses the 32 MiB archive cap
    # and the transport aborts with archive_limit without buffering the body.
    response = FakeResponse([b"z" * CHUNK] * 513)
    instance, _session, _sample, release = transport_for(tmp_path, response=response)
    with pytest.raises(AcquisitionError) as exc:
        collect(instance.release_chunks(release, attempt_id="attempt-1",
                                        cancelled=asyncio.Event()))
    assert exc.value.reason == "archive_limit"
    assert len(response.reads) == 513  # aborts right at the crossing piece
    assert response.released


def test_oversized_chunk_is_transport_failed(tmp_path):
    response = FakeResponse([b"q" * (CHUNK + 1)], oversized=True)
    instance, _session, sample, _release = transport_for(tmp_path, response=response)
    with pytest.raises(AcquisitionError) as exc:
        collect(instance.sample_chunks(sample, attempt_id="attempt-1",
                                       cancelled=asyncio.Event()))
    assert exc.value.reason == "transport_failed"


def test_non_bytes_chunk_is_transport_failed(tmp_path):
    response = FakeResponse(["not-bytes"])
    instance, _session, sample, _release = transport_for(tmp_path, response=response)
    with pytest.raises(AcquisitionError) as exc:
        collect(instance.sample_chunks(sample, attempt_id="attempt-1",
                                       cancelled=asyncio.Event()))
    assert exc.value.reason == "transport_failed"


def test_error_text_never_leaks_url_or_body(tmp_path):
    response = FakeResponse([b"secret-body"], status=500)
    instance, _session, sample, _release = transport_for(tmp_path, response=response)
    with pytest.raises(AcquisitionError) as exc:
        collect(instance.sample_chunks(sample, attempt_id="attempt-1",
                                       cancelled=asyncio.Event()))
    text = str(exc.value) + repr(exc.value)
    assert SYNTHETIC_HOST not in text
    assert "secret-body" not in text
    assert "sample.ovpn" not in text


# ---------------------------------------------------------------- cancellation

def test_cancel_before_fetch_never_opens_session(tmp_path):
    instance, session, sample, _release = transport_for(tmp_path)
    cancelled = asyncio.Event()
    cancelled.set()
    with pytest.raises(AcquisitionError) as exc:
        collect(instance.sample_chunks(sample, attempt_id="attempt-1",
                                       cancelled=cancelled))
    assert exc.value.reason == "cancelled"
    assert session.calls == []


def test_cancel_mid_stream_stops_cleanly(tmp_path):
    body = b"b" * (3 * CHUNK)
    pieces = [body[i:i + CHUNK] for i in range(0, len(body), CHUNK)]
    response = FakeResponse(pieces)
    instance, _session, sample, _release = transport_for(tmp_path, response=response)
    cancelled = asyncio.Event()
    seen = []

    async def scenario():
        stream = instance.sample_chunks(sample, attempt_id="attempt-1",
                                        cancelled=cancelled)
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
    assert seen and 1 <= len(seen[0]) <= CHUNK
    assert response.released


# ---------------------------------------------------------------- protocol conformance

def test_protocol_conformance_duck_check(tmp_path):
    import inspect
    instance, _session, sample, release = transport_for(tmp_path)
    for name in ("sample_chunks", "release_chunks"):
        assert callable(getattr(instance, name))
        signature = inspect.signature(getattr(instance, name))
        params = list(signature.parameters.values())
        # First positional parameter, then keyword-only attempt_id/cancelled.
        assert params[0].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
        assert [p.kind for p in params[1:]] == [
            inspect.Parameter.KEYWORD_ONLY, inspect.Parameter.KEYWORD_ONLY]
        assert {p.name for p in params[1:]} == {"attempt_id", "cancelled"}

    async def scenario():
        # The returned objects are aclose-able async iterators (the _stream
        # contract); invoking them performs no I/O before the first anext.
        streams = [
            instance.sample_chunks(sample, attempt_id="attempt-1",
                                   cancelled=asyncio.Event()),
            instance.release_chunks(release, attempt_id="attempt-1",
                                    cancelled=asyncio.Event()),
        ]
        try:
            for stream in streams:
                assert callable(getattr(stream, "__aiter__", None))
                assert callable(getattr(stream, "aclose", None))
                assert inspect.isasyncgen(stream)
        finally:
            for stream in streams:
                await stream.aclose()
    asyncio.run(scenario())


def test_concurrent_calls_keep_per_call_state(tmp_path):
    # One transport reused concurrently with mismatched attempt identities:
    # per-call state is local to each generator; no cross-corruption.
    root, sample, _release = fixture(tmp_path)
    sessions = [FakeSession(FakeResponse([b"c" * CHUNK])),
                FakeSession(FakeResponse([b"d" * CHUNK]))]
    index = {"n": 0}

    def factory():
        session = sessions[index["n"]]
        index["n"] += 1
        return session

    instance = HttpProviderTransport(
        consent=consent("sample"), catalog_root=root,
        sample_url=f"https://{SYNTHETIC_HOST}/s.ovpn",
        release_url=f"https://{SYNTHETIC_HOST}/r.zip",
        session_factory=factory)

    async def scenario():
        one = instance.sample_chunks(sample, attempt_id="attempt-one",
                                     cancelled=asyncio.Event())
        two = instance.sample_chunks(sample, attempt_id="attempt-two",
                                     cancelled=asyncio.Event())
        chunks = await asyncio.gather(_drain(one), _drain(two))
        await one.aclose()
        await two.aclose()
        return chunks
    chunks = asyncio.run(scenario())
    assert chunks[0] == [b"c" * CHUNK] and chunks[1] == [b"d" * CHUNK]
    # Each concurrent call got its own session and its own single request.
    assert len(sessions[0].calls) == 1 and len(sessions[1].calls) == 1
    assert all(len(call[0]) == len(f"https://{SYNTHETIC_HOST}/s.ovpn")
               for session in sessions for call in session.calls)


async def _drain(stream):
    out = []
    async for chunk in stream:
        out.append(chunk)
    return out


# ---------------------------------------------------------------- purity and mirror

def test_only_fake_session_io_no_credentials_or_real_hosts(tmp_path):
    instance, session, sample, _release = transport_for(tmp_path)
    body = b"e" * CHUNK
    session.response = FakeResponse([body])
    chunks = collect(instance.sample_chunks(sample, attempt_id="attempt-1",
                                            cancelled=asyncio.Event()))
    assert chunks == [body]
    assert session.calls and session.calls[0][1].get("allow_redirects") is False
    # No credential-like literals and no real provider host fetched: the only
    # I/O is the injected fake session against the synthetic fixture host.
    source = Path(http_transport.__file__).read_bytes()
    for marker in (b"auth-user-pass", b"-----BEGIN", b"password=", b"private-key",
                   b"<ca>", b"PRIVKEY"):
        assert marker.lower() not in source.lower(), f"module carries {marker!r}"
    assert SYNTHETIC_HOST.encode() not in source  # no hardcoded fixture host
    assert all(call[0].startswith(f"https://{SYNTHETIC_HOST}/")
               for call in session.calls)


def test_http_transport_mirror_is_byte_identical():
    src = (CATALOG_ROOT / "http_transport.py").read_bytes()
    mirror = (MIRROR_ROOT / "http_transport.py").read_bytes()
    assert src == mirror, "http_transport.py mirror drifted from the packaged source"
