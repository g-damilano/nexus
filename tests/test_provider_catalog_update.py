"""Provider catalog slice 8: increment-update evaluation seam (mocked only).

Source/evaluator controls only: no browser, no render, no keyboard, no human
acceptance is claimed or implied; installed-app replay remains pending. The
candidate catalogs are synthetic tmp_path fixtures built by loading the
bundled catalog.json and mutating it (the _variant precedent from
tests/test_provider_catalog.py); the bundled catalog is never modified and no
network, VPN or live state is involved.
"""
import hashlib
import json
from pathlib import Path

import pytest

from nexus.providers.catalog import catalog
from nexus.providers.catalog_update import (
    CatalogUpdateReport, ChangedService, DistributionChange,
    evaluate_catalog_update,
)


REPO = Path(__file__).resolve().parents[1]
CATALOG_ROOT = REPO / "src" / "nexus" / "providers"
MIRROR_ROOT = REPO / "nexus" / "providers"
SHIPPED_VERSION = "2026.12.20.1"
SHIPPED_IDS = ["pia", "protonvpn", "nordvpn", "ivpn", "windscribe", "airvpn", "mullvad"]
REFUSAL_ENUM = {"candidate_unreadable", "candidate_invalid", "version_not_newer"}
NEW_SERVICE = {
    "id": "example-vpn",
    "name": "Example VPN",
    "website": "https://example-vpn.invalid",
    "credential_type": "username_password",
    "ovpn": {
        "availability": "official_download",
        "source_kind": "official_zip",
        "source": "https://example-vpn.invalid/openvpn/",
        "distribution": "not_cleared_for_redistribution",
    },
    "notes": "Synthetic evaluation fixture; the .invalid domain is never contacted.",
}


def _shipped():
    return json.loads((CATALOG_ROOT / "catalog.json").read_text(encoding="utf-8"))


def _candidate(tmp_path, version=None, mutate=None):
    """Shipped ledger with an optional version override and mutation hook."""
    value = _shipped()
    if version is not None:
        value["catalog_version"] = version
    if mutate is not None:
        mutate(value)
    root = tmp_path / "candidate"
    root.mkdir(exist_ok=True)
    (root / "catalog.json").write_bytes(json.dumps(value).encode())
    return root


# ---------------------------------------------------------------- version gate

def test_bundled_vs_itself_refused_version_not_newer():
    report = evaluate_catalog_update(CATALOG_ROOT)
    assert report.accepted is False
    assert report.refusal_reason == "version_not_newer"
    assert report.current_version == SHIPPED_VERSION
    assert report.candidate_version == SHIPPED_VERSION
    assert (report.added, report.removed, report.changed) == ((), (), ())
    assert report.distribution_changes == ()


def test_newer_version_identical_services_accepted(tmp_path):
    report = evaluate_catalog_update(_candidate(tmp_path, version="2026.12.20.2"))
    assert report.accepted is True
    assert report.refusal_reason is None
    assert report.current_version == SHIPPED_VERSION
    assert report.candidate_version == "2026.12.20.2"
    assert (report.added, report.removed, report.changed) == ((), (), ())
    assert report.distribution_changes == ()


def test_older_version_refused(tmp_path):
    report = evaluate_catalog_update(_candidate(tmp_path, version="2026.12.19.5"))
    assert report.accepted is False
    assert report.refusal_reason == "version_not_newer"
    assert report.candidate_version == "2026.12.19.5"
    assert (report.added, report.removed, report.changed) == ((), (), ())


def test_same_version_refused(tmp_path):
    report = evaluate_catalog_update(_candidate(tmp_path))
    assert report.accepted is False
    assert report.refusal_reason == "version_not_newer"
    assert report.candidate_version == SHIPPED_VERSION


@pytest.mark.parametrize(("candidate_version", "accepted"), [
    ("2026.12.20.9", True),    # .9 > .1 numerically
    ("2026.12.20.10", True),   # numeric, not lexicographic (.10 > .9 would fail lexically)
])
def test_version_boundary_numeric_not_lexicographic(tmp_path, candidate_version, accepted):
    report = evaluate_catalog_update(_candidate(tmp_path, version=candidate_version))
    assert report.accepted is accepted
    assert (report.refusal_reason is None) is accepted


def test_numeric_version_comparison_semantics():
    # The current catalog is always the bundled ledger, so the strict-greater
    # semantics across a .9/.10 boundary are exercised on the comparison
    # function directly: numeric tuples, never lexicographic strings.
    from nexus.providers.catalog_update import _version_tuple
    assert _version_tuple("2026.12.20.10") > _version_tuple("2026.12.20.9")
    assert _version_tuple("2026.12.20.9") < _version_tuple("2026.12.20.10")
    # Lexicographic order would say "2" < "1"; numeric order says 2 > 10 is
    # false and 10 > 2 true - the tuple compare must follow the numbers.
    assert _version_tuple("2026.12.20.10") > _version_tuple("2026.12.20.2")
    assert not _version_tuple("2026.12.20.2") > _version_tuple("2026.12.20.10")


# ---------------------------------------------------------------- diff

def test_add_service_accepted(tmp_path):
    def mutate(value):
        value["catalog_version"] = "2026.12.20.2"
        value["services"].append(dict(NEW_SERVICE))

    report = evaluate_catalog_update(_candidate(tmp_path, mutate=mutate))
    assert report.accepted is True
    assert report.added == ("example-vpn",)
    assert report.removed == ()
    assert report.changed == ()
    assert report.distribution_changes == ()


def test_remove_service_accepted(tmp_path):
    def mutate(value):
        value["catalog_version"] = "2026.12.20.2"
        value["services"] = [row for row in value["services"] if row["id"] != "mullvad"]

    report = evaluate_catalog_update(_candidate(tmp_path, mutate=mutate))
    assert report.accepted is True
    assert report.removed == ("mullvad",)
    assert report.added == ()
    assert report.changed == ()


def test_change_name_fields_correct(tmp_path):
    def mutate(value):
        value["catalog_version"] = "2026.12.20.2"
        value["services"][0]["name"] = "Renamed Service"

    report = evaluate_catalog_update(_candidate(tmp_path, mutate=mutate))
    assert report.accepted is True
    assert report.changed == (ChangedService(service_id="pia", fields=("name",)),)
    assert report.distribution_changes == ()


def test_change_ovpn_source_fields_correct(tmp_path):
    def mutate(value):
        value["catalog_version"] = "2026.12.20.2"
        value["services"][0]["ovpn"]["source"] = "https://example.com/new-source"

    report = evaluate_catalog_update(_candidate(tmp_path, mutate=mutate))
    assert report.changed == (ChangedService(service_id="pia", fields=("ovpn.source",)),)


def test_change_notes_fields_correct(tmp_path):
    def mutate(value):
        value["catalog_version"] = "2026.12.20.2"
        value["services"][0]["notes"] = "Rewritten notes for evaluation only."

    report = evaluate_catalog_update(_candidate(tmp_path, mutate=mutate))
    assert report.changed == (ChangedService(service_id="pia", fields=("notes",)),)


def test_change_website_and_credential_type_and_availability(tmp_path):
    def mutate(value):
        value["catalog_version"] = "2026.12.20.2"
        row = value["services"][0]
        row["website"] = "https://example.com/portal"
        row["credential_type"] = "account_id"
        row["ovpn"]["availability"] = "account_portal"

    report = evaluate_catalog_update(_candidate(tmp_path, mutate=mutate))
    assert report.changed == (ChangedService(
        service_id="pia",
        fields=("credential_type", "ovpn.availability", "website"),
    ),)


def test_change_distribution_reported_correctly(tmp_path):
    def mutate(value):
        value["catalog_version"] = "2026.12.20.2"
        value["services"][1]["ovpn"]["distribution"] = "not_cleared_for_redistribution"

    report = evaluate_catalog_update(_candidate(tmp_path, mutate=mutate))
    assert report.accepted is True
    assert report.distribution_changes == (DistributionChange(
        service_id="protonvpn",
        old="account_scoped_not_redistributable",
        new="not_cleared_for_redistribution",
    ),)
    assert report.changed == (ChangedService(
        service_id="protonvpn", fields=("ovpn.distribution",),
    ),)


def test_distribution_changes_are_subset_of_changed(tmp_path):
    def mutate(value):
        value["catalog_version"] = "2026.12.20.2"
        value["services"][0]["ovpn"]["distribution"] = "not_applicable"
        value["services"][0]["name"] = "Renamed Service"
        value["services"][2]["ovpn"]["distribution"] = "not_cleared_for_redistribution"

    report = evaluate_catalog_update(_candidate(tmp_path, mutate=mutate))
    changed_ids = {item.service_id for item in report.changed}
    assert {item.service_id for item in report.distribution_changes} <= changed_ids
    assert changed_ids == {"pia", "nordvpn"}


def test_combined_multi_service_change_all_lists_correct(tmp_path):
    def mutate(value):
        value["catalog_version"] = "2026.12.20.2"
        value["services"].append(dict(NEW_SERVICE))
        value["services"] = [row for row in value["services"] if row["id"] != "mullvad"]
        value["services"][0]["name"] = "Renamed Service"
        value["services"][0]["ovpn"]["source"] = "https://example.com/new-source"
        value["services"][1]["ovpn"]["distribution"] = "not_cleared_for_redistribution"

    report = evaluate_catalog_update(_candidate(tmp_path, mutate=mutate))
    assert report.accepted is True
    assert report.added == ("example-vpn",)
    assert report.removed == ("mullvad",)
    assert report.changed == (
        ChangedService(service_id="pia", fields=("name", "ovpn.source")),
        ChangedService(service_id="protonvpn", fields=("ovpn.distribution",)),
    )
    assert report.distribution_changes == (DistributionChange(
        service_id="protonvpn",
        old="account_scoped_not_redistributable",
        new="not_cleared_for_redistribution",
    ),)


# ---------------------------------------------------------------- refusal classification

def test_invalid_schema_refused_candidate_invalid(tmp_path):
    def mutate(value):
        value["catalog_version"] = "2026.12.20.2"
        value["schema"] = 2

    report = evaluate_catalog_update(_candidate(tmp_path, mutate=mutate))
    assert report.accepted is False
    assert report.refusal_reason == "candidate_invalid"
    assert report.candidate_version is None


def test_bad_version_grammar_refused_candidate_invalid(tmp_path):
    report = evaluate_catalog_update(_candidate(tmp_path, version="2026.12.20"))
    assert report.accepted is False
    assert report.refusal_reason == "candidate_invalid"
    assert report.candidate_version is None


def test_missing_candidate_dir_unreadable(tmp_path):
    report = evaluate_catalog_update(tmp_path / "nowhere")
    assert report.accepted is False
    assert report.refusal_reason == "candidate_unreadable"
    assert report.candidate_version is None
    assert report.current_version == SHIPPED_VERSION


def test_dir_without_catalog_json_unreadable(tmp_path):
    root = tmp_path / "empty-dir"
    root.mkdir()
    report = evaluate_catalog_update(root)
    assert report.accepted is False
    assert report.refusal_reason == "candidate_unreadable"
    assert report.candidate_version is None


def test_candidate_root_is_a_file_unreadable(tmp_path):
    stray = tmp_path / "stray"
    stray.write_bytes(b"not a directory")
    report = evaluate_catalog_update(stray)
    assert report.accepted is False
    assert report.refusal_reason == "candidate_unreadable"


@pytest.mark.parametrize("reason", sorted(REFUSAL_ENUM))
def test_refusal_reason_within_fixed_enum(tmp_path, reason):
    if reason == "version_not_newer":
        report = evaluate_catalog_update(CATALOG_ROOT)
    elif reason == "candidate_unreadable":
        report = evaluate_catalog_update(tmp_path / "nowhere")
    else:
        report = evaluate_catalog_update(_candidate(tmp_path, version="2026.12.20"))
    assert report.refusal_reason == reason
    assert report.refusal_reason in REFUSAL_ENUM
    assert report.accepted is False


# ---------------------------------------------------------------- opacity and custody

def test_report_never_echoes_candidate_content(tmp_path):
    secret_marker = "SYNTHETIC-NO-ECHO-CANDIDATE"

    def mutate(value):
        value["catalog_version"] = "2026.12.20.2"
        value["services"][0]["website"] = f"https://{secret_marker}.invalid"
        value["services"][0]["notes"] = f"{secret_marker} notes"
        value["services"][0]["name"] = f"{secret_marker} name"

    report = evaluate_catalog_update(_candidate(tmp_path, mutate=mutate))
    assert report.accepted is True
    rendered = repr(report) + json.dumps([
        report.current_version, report.candidate_version, *report.added,
        *report.removed,
        *(repr(item) for item in report.changed),
        *(repr(item) for item in report.distribution_changes),
        report.refusal_reason,
    ])
    assert secret_marker not in rendered
    # The report may carry ids, dotted field names, versions and distribution
    # enum values only: pin the changed-entry field vocabulary exactly.
    assert report.changed == (ChangedService(
        service_id="pia", fields=("name", "notes", "website"),
    ),)
    field_vocabulary = {"name", "notes", "website", "credential_type"} | {
        "ovpn." + key for key in
        ("availability", "source_kind", "source", "distribution")}
    for item in report.changed:
        assert item.service_id in SHIPPED_IDS
        assert set(item.fields) <= field_vocabulary


def test_report_dataclasses_are_frozen(tmp_path):
    from dataclasses import FrozenInstanceError
    report = evaluate_catalog_update(_candidate(tmp_path, version="2026.12.20.2"))
    for instance, field in (
        (report, "current_version"),
        (ChangedService(service_id="pia", fields=("name",)), "service_id"),
        (DistributionChange(service_id="pia", old="a", new="b"), "old"),
    ):
        with pytest.raises(FrozenInstanceError):
            setattr(instance, field, "drift")


# ---------------------------------------------------------------- module custody

def test_catalog_module_unmodified_and_shipped_ledger_intact():
    # No git-blob comparison: assert the reader still imports cleanly and the
    # shipped ledger is exactly the seven services at the shipped version.
    value = catalog(CATALOG_ROOT)
    assert value["catalog_version"] == SHIPPED_VERSION
    assert [row["id"] for row in value["services"]] == SHIPPED_IDS


def test_mirror_is_byte_identical():
    src = (CATALOG_ROOT / "catalog_update.py").read_bytes()
    mirror = (MIRROR_ROOT / "catalog_update.py").read_bytes()
    assert hashlib.sha256(src).hexdigest() == hashlib.sha256(mirror).hexdigest()
