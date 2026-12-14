"""Explicitly injected inert local-filesystem transport for inactive acquisition.

This module adds no default wiring, no acquisition enablement, no production
origin, signature, distribution, UI mode or live verification. Paths are
supplied by the caller and bound at construction; ``sample_chunks``/
``release_chunks`` enforce an exact envelope identity comparison on every
call. The frozen dataclasses are NOT immutable objects: a caller retaining
an envelope can still alter it (e.g. via ``object.__setattr__``), and the
comparison then uses the altered values. The caller is responsible for file
rights, approved source provenance, and for the filesystem backing each
explicit path: "local" means explicitly injected local paths only, not proof
of an offline filesystem; mapped or network-backed mounts are the caller's
responsibility and are never inspected online here. No trust is asserted,
and nothing here performs arbitrary file lookup from provider ids,
environment variables, URLs or network sources.

Reads are bounded SYNCHRONOUS ``os.read`` calls of at most ``CHUNK`` bytes —
no threads, processes or hidden workers, and no async file I/O. There is no
responsiveness or latency guarantee: a slow disk can block the event loop
during a single read. The ``await asyncio.sleep(0)`` between chunks only
yields to the loop and checks the shared ``cancelled`` event (also checked
before opening); it is not asynchronous I/O.

Ancestor link checks run at construction time. At open time a fresh lstat
plus an ``fstat`` ``samestat`` identity check limits obvious replacement
(TOCTOU), but on Windows ``O_NOFOLLOW`` is unavailable (flag value 0), so
the open-time identity guarantee is limited to that descriptor check. This
does not claim general root-filesystem security. Windows minimum capability:
junction detection requires ``Path.is_junction`` (Python 3.12+); when that
detector is unavailable on Windows this module fails closed instead of
falling back permissively. On POSIX the symlink check is the link concept
and the absent junction detector is not a gap.

Downstream ``InactiveAcquisition`` remains authoritative for hash, size,
public-profile, ZIP and readback validation; this transport only streams
bytes and never mutates, copies or publishes source files.
"""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
import stat
from typing import AsyncIterator

from .acquisition import AcquisitionError, SampleEnvelopeV1, SingleProviderReleaseV1


CHUNK = 65536

# Windows minimum capability, captured as a source fact at import (not a fake
# OS patch): Path.is_junction exists on Python 3.12+. On Windows a missing
# detector fails closed; on POSIX the junction detector is not the link
# concept and its absence is not a gap.
_JUNCTION_CHECK = getattr(Path, "is_junction", None)


class LocalTransportError(ValueError):
    """Fixed nonsecret refusal; never carries paths, filenames or content."""


def _check_sample(sample):
    if type(sample) is not SampleEnvelopeV1:
        raise LocalTransportError


def _check_release(release, bound=None):
    if type(release) is not SingleProviderReleaseV1:
        raise LocalTransportError
    if bound is not None and release != bound:
        raise LocalTransportError


def _link_free(node):
    if os.name == "nt" and _JUNCTION_CHECK is None:
        raise LocalTransportError  # fail closed: Windows junction detection unavailable
    try:
        if node.is_symlink():
            return False
        if _JUNCTION_CHECK is not None and _JUNCTION_CHECK(node):
            return False
    except OSError:
        raise LocalTransportError from None  # vanished/unreadable node: fixed refusal
    return True


def _ancestors_clear(parsed):
    for node in (parsed, *parsed.parents):
        if not _link_free(node):
            raise LocalTransportError


def _absolute_local(path):
    """Reject relative, UNC/device, traversal and empty component paths."""
    if isinstance(path, bytes) or not isinstance(path, (str, Path)):
        raise LocalTransportError
    text = os.fspath(path)
    if not isinstance(text, str) or not text:
        raise LocalTransportError
    parsed = Path(text)
    if not parsed.is_absolute() or ".." in parsed.parts:
        raise LocalTransportError
    if text.startswith("\\\\") or text.startswith("//"):
        raise LocalTransportError
    drive, _rest = os.path.splitdrive(text)
    if os.name == "nt" and len(drive) != 2:
        raise LocalTransportError  # requires a plain drive letter, not a device share
    if os.name != "nt" and not text.startswith("/"):
        raise LocalTransportError
    _ancestors_clear(parsed)
    return parsed


def _regular(path):
    """Binding-time regular-file gate; rechecked at open against replacement."""
    try:
        before = path.lstat()
    except OSError:
        raise LocalTransportError from None
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise LocalTransportError
    return before


class LocalFileTransport:
    """Inert bounded reader over two explicitly supplied local regular files.

    ``sample_chunks``/``release_chunks`` only stream when the passed envelope
    matches the exact envelope identity bound at construction (frozen
    dataclasses are compared field-by-field; they are not immutable objects);
    any mismatch refuses before the file is opened. Errors are fixed
    nonsecret constants. Ancestor link checks are construction-time; the
    open-time lstat/fstat identity check is limited (Windows ``O_NOFOLLOW``
    is unavailable), as disclosed in the module docstring.
    """

    def __init__(self, sample_path, release_path, *, sample: SampleEnvelopeV1,
                 release: SingleProviderReleaseV1):
        _check_sample(sample)
        _check_release(release)
        if release.sample != sample:
            raise LocalTransportError
        self._sample = sample
        self._release = release
        self._sample_path = _absolute_local(sample_path)
        self._release_path = _absolute_local(release_path)
        _regular(self._sample_path)
        _regular(self._release_path)

    def sample_chunks(self, sample: SampleEnvelopeV1, *, attempt_id: str,
                      cancelled: asyncio.Event) -> AsyncIterator[bytes]:
        _check_sample(sample)
        if sample != self._sample:
            raise LocalTransportError
        return self._stream(self._sample_path, sample.profile_bytes, cancelled)

    def release_chunks(self, release: SingleProviderReleaseV1, *, attempt_id: str,
                       cancelled: asyncio.Event) -> AsyncIterator[bytes]:
        _check_release(release, self._release)
        return self._stream(self._release_path, release.archive_bytes, cancelled)

    async def _stream(self, path: Path, declared: int, cancelled: asyncio.Event):
        """Bounded read of at most ``declared + 1`` bytes; extra bytes refuse.

        The declared+1 cap keeps a grown/truncated source bounded so the
        downstream size/hash oracle fails closed instead of this reader
        streaming an unbounded file.
        """
        fd = None
        try:
            if cancelled.is_set():
                raise AcquisitionError("cancelled")
            if type(declared) is not int or declared < 1:
                raise LocalTransportError
            before = _regular(path)
            # Windows: O_NOFOLLOW is unavailable (0); the lstat/fstat
            # samestat identity check below is the limited open-time guard.
            flags = (os.O_RDONLY | getattr(os, "O_BINARY", 0)
                     | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
            try:
                fd = os.open(path, flags)
            except OSError:
                raise LocalTransportError from None
            try:
                opened = os.fstat(fd)
            except OSError:
                raise LocalTransportError from None
            if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(before, opened):
                raise LocalTransportError
            budget = declared + 1
            while budget > 0:
                if cancelled.is_set():
                    raise AcquisitionError("cancelled")
                try:
                    raw = os.read(fd, min(CHUNK, budget))
                except OSError:
                    raise LocalTransportError from None
                if not raw:
                    break
                yield raw
                budget -= len(raw)
                await asyncio.sleep(0)  # fair cancellation/loop response between chunks
        finally:
            if fd is not None:
                try:
                    os.close(fd)
                except OSError:
                    pass  # deterministic closure; already closed is not a refusal
