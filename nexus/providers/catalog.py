"""Bounded, read-only access to the bundled metadata-only VPN provider catalog.

Metadata only: official-source pointers and honest distribution status. The
catalog never carries .ovpn bytes, never fetches over the network, never logs
and never carries secrets. Every rejection is a fixed nonsecret CatalogError.
"""
import json
import os
import re
import stat
from pathlib import Path


class CatalogError(ValueError):
    """Fixed nonsecret catalog error."""


_CATALOG = "catalog.json"
_MAX_BYTES = 64 * 1024
_MAX_SERVICES = 64
_ID = r"[a-z][a-z0-9-]{0,39}"
_VERSION = r"[0-9]{4}\.[0-9]{2}\.[0-9]{2}\.[1-9][0-9]*"
_URL_MAX = 512
_NAME_MAX = 120
_NOTES_MAX = 1024
_AVAILABILITY = frozenset({"official_download", "official_generator", "account_portal",
                           "account_generator", "retired"})
_SOURCE_KIND = frozenset({"official_zip", "official_generator", "account_generator", "none"})
_DISTRIBUTION = frozenset({"not_cleared_for_redistribution",
                           "account_scoped_not_redistributable", "not_applicable"})
_CREDENTIAL = frozenset({"username_password", "service_credentials", "account_id",
                         "account_number"})
_SERVICE_FIELDS = frozenset({"id", "name", "website", "credential_type", "ovpn", "notes"})
_OVPN_FIELDS = frozenset({"availability", "source_kind", "source", "distribution"})


def _match(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def _url(value):
    """Strict https-only absolute URL with no whitespace; empty is not valid."""
    return (isinstance(value, str) and 0 < len(value) <= _URL_MAX
            and value.startswith("https://") and len(value) > len("https://")
            and not re.search(r"\s", value))


def _json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError
            result[key] = value
        return result
    # raw.decode rejects non-UTF8; json.loads rejects a leading BOM and
    # duplicate keys/NaN/Infinity constants through the hooks below.
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))


def _read(root, limit):
    """Library-discipline bounded read: regular file, no symlink, size cap."""
    path = root / _CATALOG
    try:
        path.relative_to(root)
        for node in (path, *path.parents):
            if node.is_symlink() or getattr(node, "is_junction", lambda: False)():
                raise ValueError
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size > limit:
            raise ValueError
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            opened = os.fstat(stream.fileno())
            if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(before, opened):
                raise ValueError
            raw = stream.read(limit + 1)
            after = os.fstat(stream.fileno())
        final = path.lstat()
        if (len(raw) > limit or len(raw) != before.st_size
                or not os.path.samestat(before, final)
                or (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns)
                or (before.st_size, before.st_mtime_ns) != (final.st_size, final.st_mtime_ns)):
            raise ValueError
        return raw
    except (OSError, ValueError):
        raise CatalogError("catalog_file_unavailable") from None


def catalog(root):
    """Detached validated catalog: services rows plus catalog_version.

    Strict schema 1: exact top-level field set, schema == 1, version grammar,
    at most _MAX_SERVICES rows with unique grammar-valid ids, every required
    field present and typed, enum-validated ovpn block, https-only website and
    source (source may be empty only when availability is retired). Any
    violation raises a fixed nonsecret CatalogError.
    """
    try:
        base = Path(os.path.abspath(root))
        value = _json(_read(base, _MAX_BYTES))
        if (not isinstance(value, dict) or set(value) != {"schema", "catalog_version", "services"}
                or type(value["schema"]) is not int or value["schema"] != 1
                or not _match(_VERSION, value["catalog_version"])
                or not isinstance(value["services"], list) or len(value["services"]) > _MAX_SERVICES):
            raise ValueError
        identities = set()
        for entry in value["services"]:
            if (not isinstance(entry, dict) or set(entry) != _SERVICE_FIELDS
                    or not _match(_ID, entry["id"]) or entry["id"] in identities
                    or not isinstance(entry["name"], str) or not 1 <= len(entry["name"]) <= _NAME_MAX
                    or not _url(entry["website"])
                    or not isinstance(entry["credential_type"], str) or entry["credential_type"] not in _CREDENTIAL
                    or not isinstance(entry["notes"], str) or len(entry["notes"]) > _NOTES_MAX):
                raise ValueError
            ovpn = entry["ovpn"]
            if (not isinstance(ovpn, dict) or set(ovpn) != _OVPN_FIELDS
                    or not isinstance(ovpn["availability"], str) or ovpn["availability"] not in _AVAILABILITY
                    or not isinstance(ovpn["source_kind"], str) or ovpn["source_kind"] not in _SOURCE_KIND
                    or not isinstance(ovpn["distribution"], str) or ovpn["distribution"] not in _DISTRIBUTION):
                raise ValueError
            source = ovpn["source"]
            if source == "":
                # An empty source is honest only for retired availability.
                if ovpn["availability"] != "retired":
                    raise ValueError
            elif not _url(source):
                raise ValueError
            identities.add(entry["id"])
        return {"services": value["services"], "catalog_version": value["catalog_version"]}
    except (OSError, ValueError, KeyError, TypeError, CatalogError):
        raise CatalogError("catalog_unavailable_or_changed") from None
