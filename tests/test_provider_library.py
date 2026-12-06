"""Generic public OpenVPN data-library curation and readback, offline only."""
import hashlib
import io
import json
from pathlib import Path
import zipfile
from datetime import datetime, timezone
import stat
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives.serialization import Encoding
from cryptography.x509.oid import NameOID

from scripts.curate_provider_library import build_data_archive, curate, public_profile
from nexus.providers.library import ProviderLibrary, ProviderLibraryError


_KEY = ed25519.Ed25519PrivateKey.generate()
_NAME = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Synthetic test CA")])
_BEFORE = datetime(2026, 1, 1, tzinfo=timezone.utc)
_AFTER = datetime(2030, 1, 1, tzinfo=timezone.utc)
_CERT = (x509.CertificateBuilder().subject_name(_NAME).issuer_name(_NAME)
         .public_key(_KEY.public_key()).serial_number(1)
         .not_valid_before(_BEFORE).not_valid_after(_AFTER)
         .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
         .sign(_KEY, algorithm=None).public_bytes(Encoding.PEM))
_CRL = (x509.CertificateRevocationListBuilder().issuer_name(_NAME)
        .last_update(_BEFORE).next_update(_AFTER).sign(_KEY, algorithm=None)
        .public_bytes(Encoding.PEM))
PROFILE = (b"client\ndev tun\nremote synthetic.invalid 1198\nauth-user-pass\n<ca>\n"
           + _CERT + b"</ca>\n")
COMMIT = "a" * 40


def archive(entries):
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w") as stream:
        for name, raw in entries:
            # ZipInfo's constructor normalizes Windows backslashes. Preserve the
            # deliberately unsafe raw member spelling for the rejection oracle.
            info = zipfile.ZipInfo()
            info.filename = name
            stream.writestr(info, raw)
    return result.getvalue()


def collection(root, raw=PROFILE):
    value = curate(
        archive([("snapshot/regions/Location/endpoint.ovpn", raw)]), root / "sample",
        provider="sample", name="Synthetic provider", version="2026.12.06.1",
        repository="synthetic/profiles", commit=COMMIT,
    )
    digest = hashlib.sha256((root / "sample/manifest.json").read_bytes()).hexdigest()
    (root / "index.json").write_text(json.dumps({
        "schema": 1, "library_version": "2026.12.06.1",
        "providers": [{"id": "sample", "manifest_sha256": digest}],
    }))
    return value


def test_generic_collection_exact_bytes_version_and_provenance(tmp_path):
    manifest = collection(tmp_path)
    library = ProviderLibrary(tmp_path)
    assert library.manifest("sample") == manifest
    assert manifest["source"]["commit"] == COMMIT
    assert manifest["live_verification"] == "not_run"
    assert manifest["compatibility"] == "qualification_required"
    assert library.profile("sample", "openvpn/Location/endpoint.ovpn",
                           expected_version="2026.12.06.1") == PROFILE
    with pytest.raises(ProviderLibraryError, match="collection_version_changed"):
        library.profile("sample", "openvpn/Location/endpoint.ovpn", expected_version="other")


def test_catalogue_returns_detached_metadata_only_and_detects_changed_manifest(tmp_path):
    collection(tmp_path)
    library = ProviderLibrary(tmp_path)
    expected = [{"id": "sample", "name": "Synthetic provider",
                 "version": "2026.12.06.1", "profile_count": 1}]
    assert library.catalogue() == expected
    projection = library.catalogue()
    projection[0]["name"] = "client edit"
    assert library.catalogue() == expected
    with (tmp_path / "sample/manifest.json").open("ab") as stream:
        stream.write(b"\n")
    with pytest.raises(ProviderLibraryError, match="collection_unavailable_or_changed"):
        library.catalogue()


def test_shipped_catalogue_is_explicitly_empty():
    assert ProviderLibrary().catalogue() == []


@pytest.mark.parametrize("providers", [[None], [{"id": "../sample"}],
                                     [{"id": "sample", "manifest_sha256": "wrong"}]])
def test_catalogue_rejects_malformed_or_untrusted_rows(tmp_path, providers):
    collection(tmp_path)
    path = tmp_path / "index.json"
    value = json.loads(path.read_text())
    value["providers"] = providers
    path.write_text(json.dumps(value))
    with pytest.raises(ProviderLibraryError, match="collection_unavailable_or_changed"):
        ProviderLibrary(tmp_path).catalogue()


@pytest.mark.parametrize("addition", [
    b"auth-user-pass /private/passwords\n", b"<key>\nPRIVATE KEY\n</key>\n",
    b"up /private/command\n", b"plugin /private/library\n",
    b"setenv SECRET private-value\n", b"config /private/file\n",
    b"management 127.0.0.1 9000\n", b"ca /private/ca.crt\n",
    b"iproute /private/command\n", b"tls-crypt-v2-verify /private/command\n",
    b"tls-auth /private/shared.key\n", b"tls-crypt /private/shared.key\n",
    b"http-proxy synthetic.invalid 8080 /private/account\n",
    b"unknown-option private-value\n",
])
def test_private_or_executable_profiles_rejected_before_output(tmp_path, addition):
    with pytest.raises(ValueError):
        collection(tmp_path, PROFILE + addition)
    assert not (tmp_path / "sample").exists()


@pytest.mark.parametrize("name", [
    "snapshot/regions/../escape.ovpn", "/regions/Location/escape.ovpn",
    "snapshot/regions/Location/nested/escape.ovpn",
    "snapshot\\regions\\Location\\escape.ovpn",
])
def test_archive_paths_never_extract_or_escape(tmp_path, name):
    with pytest.raises(ValueError):
        curate(archive([(name, PROFILE)]), tmp_path / "sample", provider="sample",
               name="Synthetic", version="2026.12.06.1",
               repository="synthetic/profiles", commit=COMMIT)
    assert not (tmp_path / "sample").exists()


def test_late_bad_profile_prevents_entire_collection_publication(tmp_path):
    with pytest.raises(ValueError):
        curate(archive([
            ("snapshot/regions/Location/good.ovpn", PROFILE),
            ("snapshot/regions/Location/bad.ovpn", PROFILE + b"askpass secret\n"),
        ]), tmp_path / "sample", provider="sample", name="Synthetic",
            version="2026.12.06.1", repository="synthetic/profiles", commit=COMMIT)
    assert not (tmp_path / "sample").exists()


def test_existing_collection_never_overwritten(tmp_path):
    collection(tmp_path)
    before = (tmp_path / "sample/manifest.json").read_bytes()
    with pytest.raises(ValueError, match="fresh_output_required"):
        collection(tmp_path)
    assert (tmp_path / "sample/manifest.json").read_bytes() == before


def test_public_certificate_revocation_list_is_data_not_a_private_client_key(tmp_path):
    raw = PROFILE + b"<crl-verify>\n" + _CRL + b"</crl-verify>\n"
    manifest = collection(tmp_path, raw)
    assert manifest["profile_count"] == 1
    assert (tmp_path / "sample/openvpn/Location/endpoint.ovpn").read_bytes() == raw
    with pytest.raises(ValueError):
        public_profile(raw + b"<key>\nPRIVATE KEY\n</key>\n")


def test_changed_profile_and_manifest_fail_closed(tmp_path):
    collection(tmp_path)
    library = ProviderLibrary(tmp_path)
    (tmp_path / "sample/openvpn/Location/endpoint.ovpn").write_bytes(b"changed")
    with pytest.raises(ProviderLibraryError, match="profile_unavailable_or_changed"):
        library.profile("sample", "openvpn/Location/endpoint.ovpn", expected_version="2026.12.06.1")
    (tmp_path / "sample/manifest.json").write_text("{}")
    with pytest.raises(ProviderLibraryError, match="collection_unavailable_or_changed"):
        library.manifest("sample")


def test_data_release_candidate_is_exact_and_independent_of_application_wheel(tmp_path):
    collection(tmp_path)
    (tmp_path / "README.md").write_text("Synthetic provenance; no credentials.")
    output = tmp_path / "library.zip"
    result = build_data_archive(tmp_path, output)
    assert result["release_published"] is False and result["files"] == 4
    with zipfile.ZipFile(output) as archive:
        assert set(archive.namelist()) == {
            "index.json", "README.md", "sample/manifest.json",
            "sample/openvpn/Location/endpoint.ovpn",
        }
        assert archive.read("sample/openvpn/Location/endpoint.ovpn") == PROFILE
    with pytest.raises(ValueError, match="fresh_output_required"):
        build_data_archive(tmp_path, output)


def test_bad_library_never_produces_a_release_archive(tmp_path):
    collection(tmp_path)
    (tmp_path / "README.md").write_text("Synthetic")
    (tmp_path / "sample/openvpn/Location/endpoint.ovpn").write_bytes(b"tampered")
    output = tmp_path / "library.zip"
    with pytest.raises(ProviderLibraryError):
        build_data_archive(tmp_path, output)
    assert not output.exists()


@pytest.mark.parametrize("provider", ["../sample", "/sample", "UNKNOWN", None])
def test_unknown_provider_never_becomes_a_path(provider, tmp_path):
    collection(tmp_path)
    with pytest.raises(ProviderLibraryError):
        ProviderLibrary(tmp_path).manifest(provider)


def test_publication_hold_contains_no_copied_provider_data():
    root = Path(__file__).resolve().parents[1]
    canonical = root / "src/nexus/providers"
    index = json.loads((canonical / "index.json").read_bytes())
    assert index["providers"] == []
    assert not list(canonical.rglob("*.ovpn"))
    assert not list((root / "nexus/providers").rglob("*.ovpn"))
    assert (canonical / "index.json").read_bytes() == (root / "nexus/providers/index.json").read_bytes()
    with pytest.raises(ProviderLibraryError):
        ProviderLibrary(canonical).manifest("pia")


@pytest.mark.parametrize("replacement", [
    b"not a public certificate", b"-----BEGIN OpenVPN Static key V1-----\nstatic secret\n-----END OpenVPN Static key V1-----",
    _CERT + b"\nSTATIC_SECRET_OUTSIDE_CERTIFICATE",
])
def test_mislabeled_public_blocks_cannot_smuggle_private_or_unknown_material(replacement):
    with pytest.raises(ValueError):
        public_profile(PROFILE.replace(_CERT, replacement))


def test_invalid_revocation_list_reports_only_a_fixed_reason():
    raw = PROFILE + b"<crl-verify>\n-----BEGIN X509 CRL-----\nAAAA\n-----END X509 CRL-----\n</crl-verify>\n"
    with pytest.raises(ValueError, match="^invalid_public_certificate_or_crl$"):
        public_profile(raw)


@pytest.mark.parametrize("region,filename", [("NUL", "file.ovpn"), ("Location", "COM1.ovpn"),
                                            ("AUX", "file.ovpn"), ("Location", "LPT9.extra.ovpn"),
                                            ("Location", "COM1 .ovpn"), ("Location", "NUL .ovpn")])
def test_reserved_windows_names_refused_before_output(tmp_path, region, filename):
    with pytest.raises(ValueError):
        curate(archive([(f"snapshot/regions/{region}/{filename}", PROFILE)]),
               tmp_path / "sample", provider="sample", name="Synthetic",
               version="2026.12.06.1", repository="synthetic/profiles", commit=COMMIT)
    assert not (tmp_path / "sample").exists()


def rebind(tmp_path, mutation):
    path = tmp_path / "sample/manifest.json"
    manifest = json.loads(path.read_bytes())
    mutation(manifest)
    raw = json.dumps(manifest).encode()
    path.write_bytes(raw)
    index = json.loads((tmp_path / "index.json").read_bytes())
    index["providers"][0]["manifest_sha256"] = hashlib.sha256(raw).hexdigest()
    (tmp_path / "index.json").write_text(json.dumps(index))


@pytest.mark.parametrize("mutation", [
    lambda m: m.pop("version"), lambda m: m.update(schema=True),
    lambda m: m.update(version=1),
    lambda m: m["profiles"][0].update(filename="code.py", path="openvpn/Location/code.py"),
    lambda m: m["profiles"][0].update(path="openvpn/../escape.ovpn"),
    lambda m: m["profiles"][0].update(filename="COM1 .ovpn", path="openvpn/Location/COM1 .ovpn"),
])
def test_hash_bound_malformed_schema_has_only_fixed_errors(tmp_path, mutation):
    collection(tmp_path)
    rebind(tmp_path, mutation)
    with pytest.raises(ProviderLibraryError, match="collection_unavailable_or_changed"):
        ProviderLibrary(tmp_path).manifest("sample")


def test_exporter_revalidates_rehashed_unsafe_profiles_before_output(tmp_path):
    collection(tmp_path)
    (tmp_path / "README.md").write_text("Synthetic")
    unsafe = PROFILE + b"iproute /private/command\n"
    (tmp_path / "sample/openvpn/Location/endpoint.ovpn").write_bytes(unsafe)
    rebind(tmp_path, lambda m: m["profiles"][0].update(sha256=hashlib.sha256(unsafe).hexdigest()))
    output = tmp_path / "unsafe.zip"
    with pytest.raises(ValueError, match="unreviewed_directive_or_arguments"):
        build_data_archive(tmp_path, output)
    assert not output.exists()


def test_linked_parent_refused_before_open(tmp_path, monkeypatch):
    collection(tmp_path)
    parent = tmp_path / "sample/openvpn/Location"
    original = Path.is_symlink
    monkeypatch.setattr(Path, "is_symlink", lambda p: p == parent or original(p))
    library = ProviderLibrary(tmp_path)
    library.manifest("sample")
    with pytest.raises(ProviderLibraryError, match="profile_unavailable_or_changed"):
        library.profile("sample", "openvpn/Location/endpoint.ovpn", expected_version="2026.12.06.1")


def test_special_metadata_file_is_rejected_before_open(tmp_path, monkeypatch):
    collection(tmp_path)
    index = tmp_path / "index.json"
    original = Path.lstat
    monkeypatch.setattr(Path, "lstat",
                        lambda p: SimpleNamespace(st_mode=stat.S_IFIFO) if p == index else original(p))
    with patch("nexus.providers.library.os.open") as opened:
        with pytest.raises(ProviderLibraryError):
            ProviderLibrary(tmp_path).manifest("sample")
        opened.assert_not_called()


def test_oversized_index_and_mutated_return_value_cannot_change_trusted_manifest(tmp_path):
    collection(tmp_path)
    library = ProviderLibrary(tmp_path)
    value = library.manifest("sample")
    value["profiles"][0]["path"] = "openvpn/Location/code.py"
    assert library.profile("sample", "openvpn/Location/endpoint.ovpn", expected_version="2026.12.06.1") == PROFILE
    (tmp_path / "index.json").write_bytes(b"PRIVATE_CANARY" * 6000)
    with pytest.raises(ProviderLibraryError) as error:
        library.manifest("sample")
    assert str(error.value) == "collection_unavailable_or_changed"
