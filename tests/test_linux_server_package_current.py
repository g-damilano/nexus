"""Offline current-source native-package counterexamples; synthetic proof only.

Every wheel/proof pair here is a clearly SYNTHETIC fixture. No real current-source
wheel is qualified, installed or attested by this file; the retained95-v1 builder,
pins and tests are imported read-only and never modified.
"""
import base64
import configparser
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

import pytest

from nexus.management.service_packaging import PackagingError
from scripts import package_linux_server_current as current
from scripts.management_compose_bundle import WHEEL_SHA256, NATIVE95_WHEEL_SHA256
from tests.test_linux_server_package import unpack_deb
from tests.test_service_packaging import synthetic_wheel

ENTRY_POINTS = (
    "[console_scripts]\n"
    "nexus-config = nexus.utilities.config_tools:main\n"
    "nexus-diagnostics = nexus.testing_cli:main\n"
    "nexus-management = nexus.management.bootstrap:main\n"
    "nexus-runtime = nexus.runtime_service:main\n"
    "nexus-secrets = nexus.utilities.secret_tools:main\n"
    "nexus-topology-preflight = nexus.management.topology_collector:main\n"
)
DISTRIBUTION = "nexus_router-0.1.0.dist-info/"
SOURCE_COMMIT = "c" * 40


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _rezip(files):
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w") as archive:
        for name, raw in files.items():
            archive.writestr(zipfile.ZipInfo(name, date_time=(2026, 12, 13, 0, 0, 0)), raw)
    return result.getvalue()


def _read_zip(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def _with_record(files):
    record = io.StringIO()
    writer = csv.writer(record, lineterminator="\n")
    for name, raw in files.items():
        if name == DISTRIBUTION + "RECORD":
            continue  # Never carry a stale RECORD row into a rebuilt fixture.
        encoded = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).rstrip(b"=").decode()
        writer.writerow([name, "sha256=" + encoded, str(len(raw))])
    writer.writerow([DISTRIBUTION + "RECORD", "", ""])
    files[DISTRIBUTION + "RECORD"] = record.getvalue().encode()
    return files


def current_qualified_wheel(tag="current"):
    """Synthetic canonical wheel: retained fixture plus the six console entries."""
    files = _read_zip(synthetic_wheel(tag))
    files[DISTRIBUTION + "entry_points.txt"] = ENTRY_POINTS.encode()
    return _rezip(_with_record(files))


def wheel_with_entry_override(replace):
    """Synthetic wheel whose console_scripts section is replaced verbatim."""
    files = _read_zip(current_qualified_wheel())
    files[DISTRIBUTION + "entry_points.txt"] = replace.encode()
    return _rezip(_with_record(files))


def wheel_without_member(member):
    files = _read_zip(current_qualified_wheel())
    del files[member]
    return _rezip(_with_record(files))


def wheel_with_extra_member(member, raw=b"synthetic extra nexus member\n"):
    files = _read_zip(current_qualified_wheel())
    files[member] = raw
    return _rezip(_with_record(files))


def wheel_with_duplicate_member(member):
    files = _read_zip(current_qualified_wheel())
    duplicate = io.BytesIO()
    with zipfile.ZipFile(duplicate, "w") as archive:
        for name, raw in files.items():
            archive.writestr(zipfile.ZipInfo(name, date_time=(2026, 12, 13, 0, 0, 0)), raw)
        archive.writestr(zipfile.ZipInfo(member, date_time=(2026, 12, 13, 0, 0, 0)), files[member])
    return duplicate.getvalue()


def synthetic_proof(wheel_bytes, source_commit=SOURCE_COMMIT, drop=(), overrides=None):
    """Clearly synthetic v2 proof bound to the given fixture wheel bytes."""
    files = _read_zip(wheel_bytes)
    members = {name: digest(raw) for name, raw in files.items()
               if name.startswith("nexus/") and not name.endswith("/")}
    entry_raw = files.get(DISTRIBUTION + "entry_points.txt")
    parsed = configparser.ConfigParser()
    if entry_raw is not None:
        parsed.read_string(entry_raw.decode())
    entries = dict(parsed["console_scripts"]) if parsed.has_section("console_scripts") else {}
    for name in drop:
        members.pop(name, None)
    proof = {
        "synthetic_fixture": True,
        "scope": "SYNTHETIC TEST PROOF; not a real wheel attestation",
        "wheel_sha256": digest(wheel_bytes),
        "source_commit": source_commit,
        "package_sha256": members,
        "entries": entries,
    }
    proof.update(overrides or {})
    return (json.dumps(proof, indent=2) + "\n").encode()


@pytest.fixture
def qualified_inputs(tmp_path):
    wheel = tmp_path / "current-fixture.whl"
    raw = current_qualified_wheel()
    wheel.write_bytes(raw)
    artifact = tmp_path / "synthetic-proof.json"
    artifact.write_bytes(synthetic_proof(raw))
    return wheel, artifact


def write_pair(tmp_path, wheel_bytes, proof_bytes, name):
    wheel = tmp_path / (name + ".whl")
    wheel.write_bytes(wheel_bytes)
    artifact = tmp_path / (name + "-proof.json")
    artifact.write_bytes(proof_bytes)
    return wheel, artifact


def test_retained_pins_are_refused_as_an_alternate_path():
    assert current.RETAINED_PIN_WHEEL_SHA256 == frozenset({WHEEL_SHA256, NATIVE95_WHEEL_SHA256})


def test_positive_build_is_deterministic_and_truthfully_current_source(tmp_path, qualified_inputs):
    wheel, artifact = qualified_inputs
    raw = wheel.read_bytes()
    proof_raw = artifact.read_bytes()
    first = current.build_current(tmp_path / "one", wheel, artifact, SOURCE_COMMIT, 8766)
    second = current.build_current(tmp_path / "two", wheel, artifact, SOURCE_COMMIT, 8766)
    assert first["sha256"] == second["sha256"]
    assert first["package"] == second["package"]
    members = unpack_deb((tmp_path / "one" / first["package"]).read_bytes())
    control, data = members["control.tar.gz"], members["data.tar.gz"]
    assert len(data) == 5
    manifest = first["manifest"]
    assert manifest["purpose"] == "nexus-current-source-first-install-candidate-v2"
    assert manifest["wheel_source_commit"] == SOURCE_COMMIT
    assert manifest["builder_base_commit"] == SOURCE_COMMIT
    assert manifest["wheel_sha256"] == digest(raw)
    assert manifest["proof_sha256"] == digest(proof_raw)
    assert manifest["package_count"] == len(
        json.loads(proof_raw)["package_sha256"]) == 9
    assert "self-reported" in manifest["proof_scope"]
    assert manifest["publisher_authenticated"] is False
    assert manifest["vpn_started"] is False
    assert manifest["upgrades_qualified"] is False
    assert manifest["management_port"] == 8766
    assert manifest["management_url"] == "http://127.0.0.1:8766/"
    release = digest(raw)
    installed_wheel = data[f"opt/nexus/releases/{release}/" + manifest["wheel_filename"]]
    assert installed_wheel[0] == raw
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        canonical = archive.read("nexus/management/service_assets/nexus-management.service")
    canonical = canonical.replace(b"@RELEASE@", release.encode())
    canonical = canonical.replace(b"--state-dir /var/lib/nexus-management",
                                  b"--state-dir /var/lib/nexus-management --port 8766")
    unit = data["usr/lib/systemd/system/nexus-management.service"][0]
    assert unit == canonical + b"\n[Install]\nWantedBy=multi-user.target\n"
    assert b"PORT = 8766\n" in data["usr/bin/nexus-server-status"][0]
    for path, record in manifest["files"].items():
        assert digest(data[path][0]) == record["sha256"]
    assert b"@RELEASE@" not in control["postinst"][0]
    assert b"@WHEEL@" not in control["postinst"][0]
    assert b"enable --now nexus-management.service" in control["postinst"][0]
    assert first["install_command"].startswith("sudo apt install ./nexus-server_")
    assert "no host installation" in first["scope"]


def test_existing_output_is_preserved(tmp_path, qualified_inputs):
    output = tmp_path / "existing"
    output.mkdir()
    marker = output / "keep"
    marker.write_bytes(b"unchanged")
    with pytest.raises(ValueError, match="fresh_output_required"):
        current.build_current(output, *qualified_inputs, SOURCE_COMMIT, 8766)
    assert marker.read_bytes() == b"unchanged"


@pytest.mark.parametrize("port", [True, 0, 1023, 65536, "8766"])
def test_invalid_port_refused_before_output(tmp_path, qualified_inputs, port):
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="management_port_rejected"):
        current.build_current(output, *qualified_inputs, SOURCE_COMMIT, port)
    assert not output.exists()


@pytest.mark.parametrize("commit", ["main", "a" * 39, "A" * 40, "a" * 40 + "\n", None])
def test_invalid_cli_source_refused_before_output(tmp_path, qualified_inputs, commit):
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="exact_source_commit_required"):
        current.build_current(output, *qualified_inputs, commit, 8766)
    assert not output.exists()


def test_cli_source_must_equal_the_proof_pin_not_just_be_valid(tmp_path, qualified_inputs):
    wheel, artifact = qualified_inputs
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="source_commit_proof_mismatch"):
        current.build_current(output, wheel, artifact, "d" * 40, 8766)
    assert not output.exists()


@pytest.mark.parametrize("commit", [None, "main", "a" * 39, "A" * 40])
def test_invalid_proof_source_pin_refused(tmp_path, qualified_inputs, commit):
    wheel, artifact = qualified_inputs
    proof = json.loads(artifact.read_bytes())
    if commit is None:
        proof.pop("source_commit")
    else:
        proof["source_commit"] = commit
    artifact.write_bytes(json.dumps(proof).encode())
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="proof_source_commit_required"):
        current.build_current(output, wheel, artifact, SOURCE_COMMIT, 8766)
    assert not output.exists()


def test_wheel_bytes_must_match_the_proof_pin(tmp_path, qualified_inputs):
    wheel, artifact = qualified_inputs
    wheel.write_bytes(wheel.read_bytes() + b"changed")
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="proof_wheel_sha256_mismatch"):
        current.build_current(output, wheel, artifact, SOURCE_COMMIT, 8766)
    assert not output.exists()


@pytest.mark.parametrize("field", ["wheel_sha256", "source_commit", "package_sha256", "entries"])
def test_missing_proof_fields_have_fixed_errors(tmp_path, qualified_inputs, field):
    wheel, artifact = qualified_inputs
    proof = json.loads(artifact.read_bytes())
    del proof[field]
    artifact.write_bytes(json.dumps(proof).encode())
    output = tmp_path / "absent"
    message = {
        "wheel_sha256": "proof_wheel_sha256_required",
        "source_commit": "proof_source_commit_required",
        "package_sha256": "proof_package_map_required",
        "entries": "proof_entries_required",
    }[field]
    with pytest.raises(ValueError, match=message):
        current.build_current(output, wheel, artifact, SOURCE_COMMIT, 8766)
    assert not output.exists()


def test_proof_member_map_must_cover_every_nexus_member(tmp_path, qualified_inputs):
    wheel, artifact = qualified_inputs
    member = "nexus/management/probe_custody.py"
    pair = write_pair(tmp_path, wheel.read_bytes(),
                      synthetic_proof(wheel.read_bytes(), drop=(member,)), "missing-member")
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="wheel_proof_member_map_mismatch"):
        current.build_current(output, *pair, SOURCE_COMMIT, 8766)
    assert not output.exists()


def test_missing_zip_member_is_refused(tmp_path, qualified_inputs):
    wheel, _ = qualified_inputs
    member = "nexus/management/probe_custody.py"
    stripped = wheel_without_member(member)
    full_map = {name: digest(raw) for name, raw in _read_zip(wheel.read_bytes()).items()
                if name.startswith("nexus/") and not name.endswith("/")}
    pair = write_pair(tmp_path, stripped, synthetic_proof(
        stripped, overrides={"package_sha256": full_map}), "missing-zip-member")
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="wheel_proof_member_map_mismatch"):
        current.build_current(output, *pair, SOURCE_COMMIT, 8766)
    assert not output.exists()


def test_extra_zip_member_is_refused(tmp_path, qualified_inputs):
    extra = wheel_with_extra_member("nexus/management/synthetic_extra.py")
    pair = write_pair(tmp_path, extra, synthetic_proof(
        extra, drop=("nexus/management/synthetic_extra.py",)), "extra-member")
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="wheel_proof_member_map_mismatch"):
        current.build_current(output, *pair, SOURCE_COMMIT, 8766)
    assert not output.exists()


def test_duplicate_zip_member_name_is_refused(tmp_path, qualified_inputs):
    duplicated = wheel_with_duplicate_member("nexus/management/probe_service.py")
    pair = write_pair(tmp_path, duplicated, synthetic_proof(duplicated), "duplicate")
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="duplicate_wheel_member_name"):
        current.build_current(output, *pair, SOURCE_COMMIT, 8766)
    assert not output.exists()


def test_missing_entry_metadata_is_refused(tmp_path, qualified_inputs):
    files = _read_zip(current_qualified_wheel())
    del files[DISTRIBUTION + "entry_points.txt"]
    stripped = _rezip(_with_record(files))
    parsed = configparser.ConfigParser()
    parsed.read_string(ENTRY_POINTS)
    pair = write_pair(tmp_path, stripped, synthetic_proof(
        stripped, overrides={"entries": dict(parsed["console_scripts"])}), "no-entry-points")
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="wheel_entry_metadata_required"):
        current.build_current(output, *pair, SOURCE_COMMIT, 8766)
    assert not output.exists()


def test_entry_targets_must_be_exactly_six_and_bound(tmp_path, qualified_inputs):
    # Admitted exact-set extension 2026-12-14: five entries (any one removed)
    # is now a count mismatch, and the sixth topology target is bound exactly.
    five = ENTRY_POINTS.replace("nexus-runtime = nexus.runtime_service:main\n", "")
    replaced = wheel_with_entry_override(five)
    pair = write_pair(tmp_path, replaced, synthetic_proof(replaced), "five-entries")
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="wheel_proof_entry_mismatch"):
        current.build_current(output, *pair, SOURCE_COMMIT, 8766)
    assert not output.exists()
    tampered = wheel_with_entry_override(
        ENTRY_POINTS.replace("nexus-management = nexus.management.bootstrap:main",
                             "nexus-management = nexus.management.bootstrap:other"))
    pair = write_pair(tmp_path, tampered, synthetic_proof(tampered), "tampered-entry")
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="wheel_proof_entry_mismatch"):
        current.build_current(output, *pair, SOURCE_COMMIT, 8766)
    assert not output.exists()
    topology_tampered = wheel_with_entry_override(
        ENTRY_POINTS.replace("nexus-topology-preflight = nexus.management.topology_collector:main",
                             "nexus-topology-preflight = nexus.management.topology_collector:other"))
    pair = write_pair(tmp_path, topology_tampered,
                      synthetic_proof(topology_tampered), "tampered-topology-entry")
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="wheel_proof_entry_mismatch"):
        current.build_current(output, *pair, SOURCE_COMMIT, 8766)
    assert not output.exists()
    topology_missing = ENTRY_POINTS.replace(
        "nexus-topology-preflight = nexus.management.topology_collector:main\n", "")
    pair = write_pair(tmp_path, wheel_with_entry_override(topology_missing),
                      synthetic_proof(wheel_with_entry_override(topology_missing)),
                      "missing-topology-entry")
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="wheel_proof_entry_mismatch"):
        current.build_current(output, *pair, SOURCE_COMMIT, 8766)
    assert not output.exists()


def test_retained_pin_wheel_is_refused_even_with_a_valid_v2_proof(tmp_path, monkeypatch):
    raw = current_qualified_wheel()
    pair = write_pair(tmp_path, raw, synthetic_proof(raw), "pin-fixture")
    monkeypatch.setattr(current, "RETAINED_PIN_WHEEL_SHA256", frozenset({digest(raw)}))
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="retained_pin_wheel_not_current_source"):
        current.build_current(output, *pair, SOURCE_COMMIT, 8766)
    assert not output.exists()


def test_record_tamper_is_refused_by_canonical_validator(tmp_path):
    files = _read_zip(current_qualified_wheel())
    broken = dict(files)
    broken[DISTRIBUTION + "RECORD"] = files[DISTRIBUTION + "RECORD"].replace(
        b"nexus/management/probe_service.py,sha256=", b"nexus/management/probe_service.py,sha256=x")
    raw = _rezip(broken)
    pair = write_pair(tmp_path, raw, synthetic_proof(raw), "broken-record")
    output = tmp_path / "absent"
    with pytest.raises(PackagingError, match="candidate_wheel_record_rejected"):
        current.build_current(output, *pair, SOURCE_COMMIT, 8766)
    assert not output.exists()


def test_asset_deviation_is_refused_by_canonical_validator(tmp_path):
    files = _read_zip(current_qualified_wheel())
    contract = json.loads(files["nexus/management/service_assets/service-contract.json"])
    contract["synthetic_deviation"] = True
    files["nexus/management/service_assets/service-contract.json"] = json.dumps(contract).encode()
    raw = _rezip(_with_record(files))
    pair = write_pair(tmp_path, raw, synthetic_proof(raw), "deviated-assets")
    output = tmp_path / "absent"
    with pytest.raises(PackagingError, match="candidate_assets_mismatch"):
        current.build_current(output, *pair, SOURCE_COMMIT, 8766)
    assert not output.exists()


def test_changed_wheel_produces_a_different_deb_version(tmp_path, qualified_inputs):
    wheel, artifact = qualified_inputs
    other = current_qualified_wheel(tag="other")
    second_pair = write_pair(tmp_path, other, synthetic_proof(other), "other-wheel")
    first = current.build_current(tmp_path / "first", wheel, artifact, SOURCE_COMMIT, 8766)
    second = current.build_current(tmp_path / "second", *second_pair, SOURCE_COMMIT, 8766)
    assert first["manifest"]["version"] != second["manifest"]["version"]
    assert first["sha256"] != second["sha256"]
    assert first["package"] != second["package"]


def test_port_is_frozen_into_unit_helper_manifest_and_version(tmp_path, qualified_inputs):
    wheel, artifact = qualified_inputs
    low = current.build_current(tmp_path / "low", wheel, artifact, SOURCE_COMMIT, 8766)
    high = current.build_current(tmp_path / "high", wheel, artifact, SOURCE_COMMIT, 8767)
    assert low["manifest"]["version"] != high["manifest"]["version"]
    members = unpack_deb((tmp_path / "high" / high["package"]).read_bytes())
    data = members["data.tar.gz"]
    assert b"--port 8767" in data["usr/lib/systemd/system/nexus-management.service"][0]
    assert b"PORT = 8767\n" in data["usr/bin/nexus-server-status"][0]
    assert high["manifest"]["management_url"] == "http://127.0.0.1:8767/"
    preinst = members["control.tar.gz"]["preinst"][0]
    assert b"debian:12:x86_64|debian:13:x86_64" in preinst
    assert b"Existing Nexus installation or state found" in preinst


def test_inspect_current_wheel_binds_all_proof_fields(tmp_path, qualified_inputs):
    wheel, artifact = qualified_inputs
    raw, proof_raw = wheel.read_bytes(), artifact.read_bytes()
    inspected = current.inspect_current_wheel(wheel, artifact)
    assert inspected["wheel_sha256"] == digest(raw)
    assert inspected["proof_sha256"] == digest(proof_raw)
    assert inspected["source_commit"] == SOURCE_COMMIT
    assert inspected["package_count"] == 9
    assert inspected["console_scripts"]["nexus-management"] == "nexus.management.bootstrap:main"
    assert inspected["console_scripts"]["nexus-topology-preflight"] == \
        "nexus.management.topology_collector:main"
    assert len(inspected["console_scripts"]) == 6
    assert set(inspected["package_sha256"]) == {
        name for name in _read_zip(raw) if name.startswith("nexus/")}


FROZEN_HELPER_SHA256 = "482dbcbefee619a8638993af90a5f437a7b3df1070f8f051ce317f43ff0eabf9"
PASSWORD_FIRST_PRINT = ('print("Open the management URL to create your administrator password '
                        'on first use; later sign in with that password.")').encode()


def test_packaged_helper_renders_password_first_guidance(tmp_path, qualified_inputs):
    wheel, artifact = qualified_inputs
    result = current.build_current(tmp_path / "helper-out", wheel, artifact, SOURCE_COMMIT, 8766)
    members = unpack_deb((tmp_path / "helper-out" / result["package"]).read_bytes())
    helper = members["data.tar.gz"]["usr/bin/nexus-server-status"][0]
    # Positive first-password guidance, exactly once; no human token concepts.
    assert helper.count(PASSWORD_FIRST_PRINT) == 1
    assert b"bootstrap-token" not in helper
    assert b"One-time sign-in token" not in helper
    assert b"expires in 15 minutes" not in helper
    # Ready/systemd/loopback/listener machinery and PORT rendering unchanged.
    assert b"PORT = 8766\n" in helper
    for fragment in (b"/usr/bin/systemctl", b"is-active", b"owned_listener",
                     b"127.0.0.1", b"loopback interface",
                     b'{"management": "available"}'):
        assert fragment in helper
    # The packaged helper differs from the frozen v1 helper only by the two
    # exact rendered substitutions; rendered bytes are manifest-bound.
    frozen = (current.ASSETS / "nexus-server-status").read_bytes()
    assert helper == frozen.replace(current.PORT_MARKER, b"PORT = 8766") \
        .replace(current.HELPER_TOKEN_PRINT, PASSWORD_FIRST_PRINT)
    assert result["manifest"]["files"]["usr/bin/nexus-server-status"]["sha256"] == digest(helper)


@pytest.mark.parametrize("mutation", ["removed", "duplicated"])
def test_helper_token_print_marker_must_match_exactly_once(
        tmp_path, qualified_inputs, monkeypatch, mutation):
    wheel, artifact = qualified_inputs
    assets = tmp_path / "assets"
    assets.mkdir()
    for name in ("preinst", "postinst", "prerm", "postrm", "nexus-server-status"):
        (assets / name).write_bytes((current.ASSETS / name).read_bytes())
    helper_path = assets / "nexus-server-status"
    raw = helper_path.read_bytes()
    assert raw.count(current.HELPER_TOKEN_PRINT) == 1
    if mutation == "removed":
        raw = raw.replace(current.HELPER_TOKEN_PRINT + b"\n", b"")
    else:
        raw = raw.replace(current.HELPER_TOKEN_PRINT,
                          current.HELPER_TOKEN_PRINT + b"\n            " + current.HELPER_TOKEN_PRINT)
    helper_path.write_bytes(raw)
    monkeypatch.setattr(current, "ASSETS", assets)
    output = tmp_path / "absent"
    with pytest.raises(ValueError, match="management_helper_token_print_boundary_rejected"):
        current.build_current(output, wheel, artifact, SOURCE_COMMIT, 8766)
    assert not output.exists()


def test_frozen_v1_helper_and_maintainers_stay_byte_identical(tmp_path, qualified_inputs):
    wheel, artifact = qualified_inputs
    names = ("preinst", "postinst", "prerm", "postrm", "nexus-server-status")
    before = {name: digest((current.ASSETS / name).read_bytes()) for name in names}
    current.build_current(tmp_path / "frozen-out", wheel, artifact, SOURCE_COMMIT, 8766)
    after = {name: digest((current.ASSETS / name).read_bytes()) for name in names}
    assert before == after
    assert before["nexus-server-status"] == FROZEN_HELPER_SHA256


def test_manifest_documents_password_first_target_without_ready_claim(tmp_path, qualified_inputs):
    wheel, artifact = qualified_inputs
    result = current.build_current(tmp_path / "target-out", wheel, artifact, SOURCE_COMMIT, 8766)
    target = result["manifest"]["runtime_target"]
    assert "password-first" in target.lower()
    assert "being qualified" in target
    assert "not ready for user deployment" in target
    assert result["manifest"]["upgrades_qualified"] is False