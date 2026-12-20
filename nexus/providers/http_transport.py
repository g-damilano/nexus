"""Explicitly injected HTTP provider-fetch transport seam for inactive acquisition.

This module adds no default wiring, no acquisition enablement, no production
origin, no signature or distribution change, no UI mode and no live
verification. It is a runtime-fetch seam only: nothing here fetches
automatically, no environment variable can enable or configure it, and actual
fetches from provider servers require separate authority that is NOT granted
by this module. No PIA .ovpn bytes are referenced or shipped here; the
catalog's distribution fields (``not_cleared_for_redistribution`` /
``account_scoped_not_redistributable``) stay exactly as shipped: no
redistribution is cleared for any listed provider.

Construction requires an explicit frozen ``OperatorConsentV1`` with
``operator_confirmed is True`` and a non-empty ``allowed_provider_ids`` tuple;
a missing, unconfirmed or empty consent refuses with the fixed
``AcquisitionError("authority_changed")``. The domain allowlist is derived at
construction from the bundled catalog via the strict reader
``nexus.providers.catalog.catalog(root)``: for every service with a non-empty
``ovpn.source`` the source URL must be https with a host, no userinfo, no
non-default port and no IP literal; only the lowercased hostname is allowed.
At fetch time the request URL's host must EXACTLY match an allowed host — no
subdomain-suffix matching, no wildcards, no IP literals.

The artifact URLs (``sample_url``/``release_url``) are supplied explicitly by
the caller, validated against the allowlist at construction and re-validated
on every fetch. Redirects are never followed (``allow_redirects=False``);
any 3xx response is treated as ``transport_failed`` rather than re-checked
hop-by-hop, which is the simplest safe choice.

Streaming is bounded: each yielded chunk is ``bytes`` of length 1..CHUNK;
the sample total is capped at ``PROFILE_LIMIT`` and the release/archive total
at ``ARCHIVE_LIMIT``; exceeding a cap aborts with ``AcquisitionError(
"archive_limit")``. Per-call state is local to the generator, so concurrent
reuse of one transport instance with mismatched attempt identities cannot
corrupt state; ``attempt_id`` is validated as a non-empty string and kept in
per-call custody only — it is never logged together with secrets, URLs or
response bodies.

Every refusal is a fixed nonsecret ``AcquisitionError`` reason from the
existing REASONS set (``transport_failed``, ``archive_limit``,
``authority_changed``, ``cancelled``). Error text never includes URLs,
credentials or response bodies. The shared ``cancelled`` event is checked
before the request and between chunks; cancellation raises
``AcquisitionError("cancelled")`` matching the local-transport lifecycle.
Downstream ``_stream``/``InactiveAcquisition`` remain authoritative for
hash, size and public-profile validation; this transport only streams bytes
and never mutates, copies, stores or publishes them.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
import ipaddress
from typing import AsyncIterator, Callable, Optional
from urllib.parse import urlsplit

from .acquisition import (
    ARCHIVE_LIMIT,
    PROFILE_LIMIT,
    AcquisitionError,
    SampleEnvelopeV1,
    SingleProviderReleaseV1,
)
from .catalog import CatalogError, catalog


CHUNK = 65536
_DEFAULT_HTTPS_PORT = 443


@dataclass(frozen=True)
class OperatorConsentV1:
    """Explicit operator consent; constructing it never enables a fetch.

    ``operator_confirmed`` must be True and ``allowed_provider_ids`` a
    non-empty tuple of provider ids for a transport built from it to accept
    calls. The dataclass itself performs no validation; the transport
    constructor refuses malformed consent with a fixed error.
    """

    operator_confirmed: bool
    allowed_provider_ids: tuple[str, ...]


def _require_consent(consent):
    """Fixed nonsecret refusal; never carries ids, URLs or content."""
    if (type(consent) is not OperatorConsentV1
            or consent.operator_confirmed is not True
            or type(consent.allowed_provider_ids) is not tuple
            or not consent.allowed_provider_ids
            or any(type(pid) is not str or not pid
                   for pid in consent.allowed_provider_ids)):
        raise AcquisitionError("authority_changed")


def _allowed_hosts_from_catalog(catalog_root):
    """Lowercased hostnames of every non-empty catalog source URL.

    Sources already passed the strict catalog reader (https-only, no
    whitespace); the checks below are a defensive second gate for this
    module's narrower contract (host present, no userinfo, no non-default
    port, no IP literal). Any violation refuses the whole construction.
    """
    try:
        value = catalog(catalog_root)
    except (CatalogError, OSError):
        raise AcquisitionError("authority_changed") from None
    hosts = set()
    for row in value["services"]:
        source = row["ovpn"]["source"]
        if not source:
            continue
        try:
            parsed = urlsplit(source)
        except ValueError:
            raise AcquisitionError("authority_changed") from None
        if parsed.scheme != "https" or "@" in parsed.netloc:
            raise AcquisitionError("authority_changed")
        host = parsed.hostname
        if not host:
            raise AcquisitionError("authority_changed")
        try:
            port = parsed.port
        except ValueError:
            raise AcquisitionError("authority_changed") from None
        if port is not None and port != _DEFAULT_HTTPS_PORT:
            raise AcquisitionError("authority_changed")
        try:
            ipaddress.ip_address(host)
        except ValueError:
            pass
        else:
            raise AcquisitionError("authority_changed")
        hosts.add(host.lower())
    return frozenset(hosts)


def _check_artifact_url(value, allowed_hosts):
    """Strict https artifact URL bound to the exact-host allowlist.

    Used at construction (fail fast) and again at fetch time (defensive
    re-check). Refusals are the fixed ``authority_changed`` reason; the URL
    is never echoed in error text.
    """
    if type(value) is not str or not value:
        raise AcquisitionError("authority_changed")
    try:
        parsed = urlsplit(value)
    except ValueError:
        raise AcquisitionError("authority_changed") from None
    if parsed.scheme != "https" or "@" in parsed.netloc:
        raise AcquisitionError("authority_changed")
    host = parsed.hostname
    if not host:
        raise AcquisitionError("authority_changed")
    try:
        port = parsed.port
    except ValueError:
        raise AcquisitionError("authority_changed") from None
    if port is not None and port != _DEFAULT_HTTPS_PORT:
        raise AcquisitionError("authority_changed")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise AcquisitionError("authority_changed")
    if host not in allowed_hosts:
        raise AcquisitionError("authority_changed")
    return value


def _default_session_factory():
    """Real client factory; imported lazily so tests never touch sockets."""
    import aiohttp
    return aiohttp.ClientSession()


class HttpProviderTransport:
    """Bounded HTTP fetch seam conforming to ``AcquisitionTransport``.

    ``sample_chunks``/``release_chunks`` are async generators yielding
    1..CHUNK-byte ``bytes`` pieces, compatible with the downstream ``_stream``
    consumer (bounded total, sha256/size oracle, ``aclose()``). All per-call
    state is local to the generator; the transport itself holds only consent,
    the allowlist, the two artifact URLs and the session factory. Errors are
    fixed nonsecret reasons; nothing is fetched automatically and no fetch is
    authorised by this module alone.
    """

    def __init__(self, *, consent: OperatorConsentV1, catalog_root,
                 sample_url: str, release_url: str,
                 session_factory: Optional[Callable[[], object]] = None):
        _require_consent(consent)
        self._consent = consent
        self._allowed_hosts = _allowed_hosts_from_catalog(catalog_root)
        self._sample_url = _check_artifact_url(sample_url, self._allowed_hosts)
        self._release_url = _check_artifact_url(release_url, self._allowed_hosts)
        self._session_factory = session_factory or _default_session_factory
        self._owns_session = session_factory is None

    def sample_chunks(self, sample: SampleEnvelopeV1, *, attempt_id: str,
                      cancelled: asyncio.Event) -> AsyncIterator[bytes]:
        if type(sample) is not SampleEnvelopeV1:
            raise AcquisitionError("authority_changed")
        self._check_attempt_id(attempt_id)
        return self._fetch(self._sample_url, PROFILE_LIMIT, sample.provider_id,
                           attempt_id, cancelled)

    def release_chunks(self, release: SingleProviderReleaseV1, *, attempt_id: str,
                       cancelled: asyncio.Event) -> AsyncIterator[bytes]:
        if type(release) is not SingleProviderReleaseV1:
            raise AcquisitionError("authority_changed")
        self._check_attempt_id(attempt_id)
        return self._fetch(self._release_url, ARCHIVE_LIMIT, release.provider_id,
                           attempt_id, cancelled)

    @staticmethod
    def _check_attempt_id(attempt_id):
        if type(attempt_id) is not str or not attempt_id:
            raise AcquisitionError("authority_changed")

    async def _fetch(self, url, cap, provider_id, attempt_id, cancelled):
        # Per-call custody: attempt_id stays local; no shared mutable state.
        del attempt_id  # validated above; never logged with secrets or URLs
        if provider_id not in self._consent.allowed_provider_ids:
            raise AcquisitionError("authority_changed")
        _check_artifact_url(url, self._allowed_hosts)
        if cancelled.is_set():
            raise AcquisitionError("cancelled")
        session = self._session_factory()
        own_session = self._owns_session
        response = None
        total = 0
        try:
            response = await session.get(url, allow_redirects=False)
            status = getattr(response, "status", None)
            if type(status) is not int or status != 200:
                # Includes every 3xx: redirects are never followed.
                raise AcquisitionError("transport_failed")
            while True:
                if cancelled.is_set():
                    raise AcquisitionError("cancelled")
                raw = await response.read(CHUNK)
                if type(raw) is not bytes:
                    raise AcquisitionError("transport_failed")
                if not raw:
                    break
                if len(raw) > CHUNK:
                    raise AcquisitionError("transport_failed")
                total += len(raw)
                if total > cap:
                    # Bounded abort: at most cap + CHUNK bytes are ever read.
                    raise AcquisitionError("archive_limit")
                yield raw
                await asyncio.sleep(0)  # fair cancellation/loop response
        except AcquisitionError:
            raise
        except Exception:
            raise AcquisitionError("transport_failed") from None
        finally:
            if response is not None:
                try:
                    await response.release()
                except Exception:
                    pass  # best-effort closure; the stream oracle is authoritative
            if own_session:
                try:
                    await session.close()
                except Exception:
                    pass
