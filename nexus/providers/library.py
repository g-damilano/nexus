"""Bounded, read-only access to versioned public OpenVPN data collections."""
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import stat


class ProviderLibraryError(ValueError):
    """Fixed nonsecret data-library error."""


def safe_component(value, limit=128):
    reserved = {"CON", "PRN", "AUX", "NUL"} | {
        f"{prefix}{number}" for prefix in ("COM", "LPT") for number in range(1, 10)}
    return (isinstance(value, str) and 0 < len(value) <= limit
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _.()-]*", value) is not None
            and not value.endswith((" ", "."))
            and value.split(".", 1)[0].rstrip(" .").upper() not in reserved)


def _match(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


_VERSION = r"[0-9]{4}\.[0-9]{2}\.[0-9]{2}\.[1-9][0-9]*"
_PROVIDER = r"[a-z][a-z0-9-]{0,39}"
_HASH = r"[0-9a-f]{64}"


def _json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError
            result[key] = value
        return result
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))


class ProviderLibrary:
    def __init__(self, root=None):
        self.root = Path(os.path.abspath(root if root is not None else Path(__file__).parent))
        self._cache = {}

    def _read(self, relative, limit):
        path = self.root / relative
        try:
            path.relative_to(self.root)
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
            raise ProviderLibraryError("library_file_unavailable") from None

    def _manifest(self, provider, *, with_identity=False):
        if not _match(_PROVIDER, provider):
            raise ProviderLibraryError("invalid_provider")
        try:
            index = _json(self._read("index.json", 64 * 1024))
            if (not isinstance(index, dict) or set(index) != {"schema", "library_version", "providers"}
                    or type(index["schema"]) is not int or index["schema"] != 1
                    or not _match(_VERSION, index["library_version"])
                    or not isinstance(index["providers"], list) or len(index["providers"]) > 256):
                raise ValueError
            identities = set()
            for entry in index["providers"]:
                if (not isinstance(entry, dict) or not {"id", "manifest_sha256"} <= set(entry)
                        or set(entry) - {"id", "name", "manifest_sha256"}
                        or not _match(_PROVIDER, entry["id"]) or entry["id"] in identities
                        or not _match(_HASH, entry["manifest_sha256"])):
                    raise ValueError
                identities.add(entry["id"])
            entry = next(row for row in index["providers"] if row["id"] == provider)
            raw = self._read(provider + "/manifest.json", 4 * 1024 * 1024)
            if hashlib.sha256(raw).hexdigest() != entry["manifest_sha256"]:
                raise ValueError
            key = (provider, entry["manifest_sha256"])
            if key in self._cache:
                value = self._cache[key]
                return (value, key[1]) if with_identity else value
            value = _json(raw)
            fields = {"schema", "provider_id", "name", "version", "format", "profile_count",
                      "source", "redistribution_terms", "compatibility", "live_verification", "profiles"}
            if (not isinstance(value, dict) or set(value) != fields
                    or type(value["schema"]) is not int or value["schema"] != 1
                    or value["provider_id"] != provider or value["format"] != "openvpn"
                    or not _match(_VERSION, value["version"])
                    or not isinstance(value["name"], str) or not 1 <= len(value["name"]) <= 80
                    or value["compatibility"] != "qualification_required"
                    or value["live_verification"] != "not_run"
                    or not isinstance(value["redistribution_terms"], str)
                    or len(value["redistribution_terms"]) > 512
                    or not isinstance(value["profiles"], list)
                    or type(value["profile_count"]) is not int
                    or not 1 <= value["profile_count"] == len(value["profiles"]) <= 10000):
                raise ValueError
            source = value["source"]
            if (not isinstance(source, dict) or set(source) != {"repository", "commit", "archive_sha256"}
                    or not _match(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", source["repository"])
                    or not _match(r"[0-9a-f]{40}", source["commit"])
                    or not _match(_HASH, source["archive_sha256"])):
                raise ValueError
            aliases = set()
            for row in value["profiles"]:
                if (not isinstance(row, dict) or set(row) != {"path", "region", "filename", "sha256"}
                        or not safe_component(row["region"], 80)
                        or not safe_component(row["filename"])
                        or not row["filename"].endswith(".ovpn")
                        or row["path"] != f"openvpn/{row['region']}/{row['filename']}"
                        or not _match(_HASH, row["sha256"]) or row["path"].casefold() in aliases):
                    raise ValueError
                aliases.add(row["path"].casefold())
            self._cache[key] = value
            return (value, key[1]) if with_identity else value
        except (OSError, ValueError, KeyError, TypeError, StopIteration, ProviderLibraryError):
            raise ProviderLibraryError("collection_unavailable_or_changed") from None

    def manifest(self, provider):
        return copy.deepcopy(self._manifest(provider))

    def descriptor(self, provider):
        """Detached validated metadata and index-verified RAW manifest digest.

        This is content identity, not authenticated provenance or live evidence.
        """
        manifest, digest = self._manifest(provider, with_identity=True)
        return {"manifest": copy.deepcopy(manifest), "manifest_sha256": digest}

    def catalogue(self):
        """Safe provider summaries; no profile bytes or implicit availability."""
        try:
            index = _json(self._read("index.json", 64 * 1024))
            if (not isinstance(index, dict) or set(index) != {"schema", "library_version", "providers"}
                    or type(index["schema"]) is not int or index["schema"] != 1
                    or not _match(_VERSION, index["library_version"])
                    or not isinstance(index["providers"], list) or len(index["providers"]) > 256):
                raise ValueError
            result = []
            for row in index["providers"]:
                manifest = self._manifest(row["id"])
                result.append({"id": manifest["provider_id"], "name": manifest["name"],
                               "version": manifest["version"], "profile_count": manifest["profile_count"]})
            return result
        except (OSError, ValueError, KeyError, TypeError, ProviderLibraryError):
            raise ProviderLibraryError("collection_unavailable_or_changed") from None

    def profile(self, provider, relative_path, *, expected_version):
        manifest = self._manifest(provider)
        if manifest["version"] != expected_version:
            raise ProviderLibraryError("collection_version_changed")
        try:
            row = next(row for row in manifest["profiles"] if row["path"] == relative_path)
            raw = self._read(provider + "/" + row["path"], 128 * 1024)
            if hashlib.sha256(raw).hexdigest() != row["sha256"]:
                raise ValueError
            return raw
        except (ValueError, KeyError, TypeError, StopIteration, ProviderLibraryError):
            raise ProviderLibraryError("profile_unavailable_or_changed") from None
