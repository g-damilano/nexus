"""Core inventory-report checks: synthetic tmp libraries only, no HTTP wiring.

Covers contract v3.1 core obligations: bounded walk caps, fail-closed scan
evidence, absence-only diff, shared-ID precedence, scanner-constant policy
gate, timestamp neutrality, zero side effects and walk/registry identity
parity (VPNRegistry used in tests only, never in production code paths).
"""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import os
from pathlib import Path

import pytest

from nexus.management import inventory_report as ir
from nexus.management.inventory_report import (
    InventoryRootAdapter,
    ScanResult,
    bounded_scan,
    capture_baseline,
    diff_baselines,
    report_changes,
)
from nexus.management.service_control import ControlError
from nexus.utilities.profile_inventory import ProfileInventory, ProfileQualification
from nexus.utilities.vpn_registry import VPNRegistry


PROFILE = """client
dev tun
proto udp
remote vpn.example.invalid 1194
<ca>
SYNTHETIC CERTIFICATE, NOT CRYPTOGRAPHIC EVIDENCE
</ca>
"""

PROFILE_WITH_CA_FILE = """client
dev tun
proto udp
remote vpn.example.invalid 1194
ca ca.crt
"""

PROFILE_MANAGED = """client
dev tun
proto udp
remote vpn.example.invalid 1194
auth-user-pass
<ca>
SYNTHETIC CERTIFICATE, NOT CRYPTOGRAPHIC EVIDENCE
</ca>
"""

CA_TEXT = "SYNTHETIC CA, NOT CRYPTOGRAPHIC EVIDENCE\n"


def write_profile(root: Path, region: str, stem: str, text: str = PROFILE) -> Path:
    region_dir = root / region
    region_dir.mkdir(parents=True, exist_ok=True)
    path = region_dir / f"{stem}.ovpn"
    path.write_text(text, encoding="utf-8")
    return path


# ----------------------------------------------------------------------
# Capture and unchanged diff


def test_capture_static_valid_and_unchanged_diff(tmp_path):
    path = write_profile(tmp_path, "Alpha", "one")
    baseline = capture_baseline("b1", tmp_path)
    assert baseline.baseline_id == "b1"
    assert len(baseline.rows) == 1
    row = baseline.rows[0]
    assert row.endpoint_id == "Alpha:one"
    assert row.status == "static_valid"
    assert row.profile_sha256 == sha256(path.read_bytes()).hexdigest()
    assert row.reasons == ()
    assert row.credential_requirement == "none"
    report = report_changes(baseline, tmp_path)
    assert report.changes == ()
    assert (report.added, report.missing, report.unchanged) == (0, 0, 1)
    assert report.consistency == "per_file_only"
    assert report.baseline_id == "b1"


def test_report_never_advances_baseline(tmp_path):
    write_profile(tmp_path, "Alpha", "one")
    baseline = capture_baseline("b1", tmp_path)
    first = report_changes(baseline, tmp_path)
    write_profile(tmp_path, "Alpha", "two")
    second = report_changes(baseline, tmp_path)
    # Same stored baseline compared twice: second report sees the addition.
    assert [c.endpoint_id for c in first.changes] == []
    assert [c.classification for c in second.changes] == ["added"]
    assert baseline.baseline_id == "b1"
    assert len(baseline.rows) == 1  # unchanged by any report


def test_baseline_id_validation(tmp_path):
    write_profile(tmp_path, "Alpha", "one")
    for bad in ("", "x" * 65, "ünïcödé"):
        with pytest.raises(ControlError) as exc:
            capture_baseline(bad, tmp_path)
        assert exc.value.status == 400
        assert exc.value.reason == "inventory_baseline_id_invalid"
    capture_baseline("x" * 64, tmp_path)  # inclusive bound accepted


# ----------------------------------------------------------------------
# Caps: inclusive limits, overflow fails closed (no partial rows)


def test_entries_cap_exact_and_overflow(tmp_path, monkeypatch):
    monkeypatch.setattr(ir, "MAX_ENTRIES", 4)
    write_profile(tmp_path, "Alpha", "one")
    write_profile(tmp_path, "Beta", "two")
    # 2 region dirs + 2 files = 4 entries exactly at the cap -> complete.
    scan = bounded_scan(tmp_path)
    assert scan.complete
    assert scan.counts == ir.ScanCounts(entries=4, regions=2, endpoints=2)
    write_profile(tmp_path, "Beta", "three")  # first entry beyond the cap
    scan = bounded_scan(tmp_path)
    assert not scan.complete
    assert scan.reasons == ("scan_incomplete_cap_reached",)
    assert scan.rows == ()


def test_regions_cap_exact_and_overflow(tmp_path, monkeypatch):
    monkeypatch.setattr(ir, "MAX_REGIONS", 2)
    write_profile(tmp_path, "Alpha", "one")
    write_profile(tmp_path, "Beta", "two")
    assert bounded_scan(tmp_path).complete
    write_profile(tmp_path, "Gamma", "three")
    scan = bounded_scan(tmp_path)
    assert not scan.complete
    assert scan.reasons == ("scan_incomplete_cap_reached",)


def test_endpoints_cap_exact_and_overflow(tmp_path, monkeypatch):
    monkeypatch.setattr(ir, "MAX_ENDPOINTS", 2)
    write_profile(tmp_path, "Alpha", "one")
    write_profile(tmp_path, "Alpha", "two")
    assert bounded_scan(tmp_path).complete
    write_profile(tmp_path, "Alpha", "three")
    scan = bounded_scan(tmp_path)
    assert not scan.complete
    assert scan.reasons == ("scan_incomplete_cap_reached",)


def test_non_ovpn_and_ignored_entries_count_toward_entries(tmp_path, monkeypatch):
    monkeypatch.setattr(ir, "MAX_ENTRIES", 3)
    write_profile(tmp_path, "Alpha", "one")
    (tmp_path / "Alpha" / "notes.txt").write_text("ignored", encoding="utf-8")
    (tmp_path / "stray.txt").write_text("ignored", encoding="utf-8")
    # 1 region + 1 file + 1 ignored in region + 1 stray = 4 > 3 -> incomplete.
    scan = bounded_scan(tmp_path)
    assert not scan.complete
    assert scan.reasons == ("scan_incomplete_cap_reached",)


def test_empty_region_directory_is_counted_and_not_an_endpoint(tmp_path):
    (tmp_path / "Empty").mkdir()
    scan = bounded_scan(tmp_path)
    assert scan.complete
    assert scan.counts == ir.ScanCounts(entries=1, regions=1, endpoints=0)
    assert scan.rows == ()


# ----------------------------------------------------------------------
# Empty vs absent root; complete-empty scan classifies losses


def test_absent_root_fails_closed(tmp_path):
    missing = tmp_path / "absent"
    scan = bounded_scan(missing)
    assert not scan.complete
    assert scan.reasons == ("regions_dir_missing",)
    with pytest.raises(ControlError) as exc:
        capture_baseline("b1", missing)
    assert exc.value.status == 409
    assert exc.value.reason == "inventory_scan_incomplete"
    assert exc.value.details["reasons"] == ("regions_dir_missing",)


def test_root_must_be_real_directory(tmp_path):
    stray = tmp_path / "stray.txt"
    stray.write_text("x", encoding="utf-8")
    scan = bounded_scan(stray)
    assert not scan.complete
    assert scan.reasons == ("regions_dir_not_directory",)


def test_empty_root_capture_then_addition_is_added(tmp_path):
    baseline = capture_baseline("b1", tmp_path)
    assert baseline.rows == ()
    report = report_changes(baseline, tmp_path)
    assert report.changes == ()
    write_profile(tmp_path, "Alpha", "one")
    report = report_changes(baseline, tmp_path)
    assert [c.classification for c in report.changes] == ["added"]
    assert report.added == 1


def test_complete_empty_scan_against_nonempty_baseline_is_all_missing(tmp_path):
    write_profile(tmp_path, "Alpha", "one")
    write_profile(tmp_path, "Alpha", "two")
    baseline = capture_baseline("b1", tmp_path)
    (tmp_path / "Alpha" / "one.ovpn").unlink()
    (tmp_path / "Alpha" / "two.ovpn").unlink()
    report = report_changes(baseline, tmp_path)
    assert (report.added, report.missing, report.unchanged) == (0, 2, 0)
    assert all(c.classification == "missing" and c.current_status is None
               for c in report.changes)


# ----------------------------------------------------------------------
# Set equality, not counts: same-count swap is loss + addition


def test_same_count_swap_is_missing_plus_added(tmp_path):
    write_profile(tmp_path, "Alpha", "one")
    baseline = capture_baseline("b1", tmp_path)
    (tmp_path / "Alpha" / "one.ovpn").unlink()
    write_profile(tmp_path, "Beta", "two")
    scan = bounded_scan(tmp_path)
    assert scan.counts.endpoints == 1  # same count as baseline
    report = diff_baselines(baseline, scan)
    assert (report.added, report.missing) == (1, 1)
    assert [(c.endpoint_id, c.classification) for c in report.changes] == [
        ("Alpha:one", "missing"), ("Beta:two", "added"),
    ]


# ----------------------------------------------------------------------
# Shared-ID precedence (§3.4)


def test_changed_profile_hash_precedence(tmp_path):
    path = write_profile(tmp_path, "Alpha", "one")
    baseline = capture_baseline("b1", tmp_path)
    path.write_text(PROFILE.replace("1194", "1195"), encoding="utf-8")
    report = report_changes(baseline, tmp_path)
    change, = report.changes
    assert change.classification == "changed_profile"
    assert change.changed_fields == ("profile_sha256",)


def test_dependency_only_change(tmp_path):
    write_profile(tmp_path, "Alpha", "dep", PROFILE_WITH_CA_FILE)
    ca_path = tmp_path / "Alpha" / "ca.crt"
    ca_path.write_bytes(CA_TEXT.encode("utf-8"))  # binary: no newline translation
    baseline = capture_baseline("b1", tmp_path)
    row = baseline.rows[0]
    assert row.dependencies == (("Alpha/ca.crt", sha256(CA_TEXT.encode()).hexdigest()),)
    ca_path.write_bytes(CA_TEXT.encode("utf-8") + b"rotated\n")
    report = report_changes(baseline, tmp_path)
    change, = report.changes
    assert change.classification == "changed_dependencies"
    assert change.changed_fields == ("dependencies",)
    assert change.changed_dependency_count == 1


def test_status_change_with_content_change_lists_both_fields(tmp_path):
    path = write_profile(tmp_path, "Alpha", "one", PROFILE + "up malicious-command\n")
    baseline = capture_baseline("b1", tmp_path)
    assert baseline.rows[0].status == "blocked"
    path.write_text(PROFILE, encoding="utf-8")
    report = report_changes(baseline, tmp_path)
    change, = report.changes
    # Content changed, so the profile hash differs too: precedence rule 1
    # wins, and every differing field is still listed (§3.4).
    assert change.classification == "changed_profile"
    # Blocked reasons differ from the valid row's empty reasons, and the
    # profile hash differs: precedence rule 1 wins, all fields listed.
    assert change.changed_fields == ("profile_sha256", "reasons", "status")
    assert change.current_status == "static_valid"


def test_reason_and_credential_change(tmp_path):
    path = write_profile(tmp_path, "Alpha", "cred", PROFILE_MANAGED)
    baseline = capture_baseline("b1", tmp_path)
    assert baseline.rows[0].credential_requirement == "managed_account"
    path.write_text(PROFILE, encoding="utf-8")
    report = report_changes(baseline, tmp_path)
    change, = report.changes
    # auth-user-pass removed: managed syntax gone -> profile hash also differs,
    # so precedence rule 1 wins; both fields are listed.
    assert change.classification == "changed_profile"
    assert change.changed_fields == ("credential_requirement", "profile_sha256")


def test_same_hash_status_plus_dependency_combined_case(tmp_path):
    # dependency_missing blocked row with the SAME profile hash becoming
    # static_valid once the dependency file appears: status + dependencies
    # change with an identical profile hash.
    write_profile(tmp_path, "Alpha", "dep", PROFILE_WITH_CA_FILE)
    baseline = capture_baseline("b1", tmp_path)
    row = baseline.rows[0]
    assert row.status == "blocked"
    assert row.reasons == ("dependency_missing",)
    assert row.credential_requirement == "none"
    (tmp_path / "Alpha" / "ca.crt").write_text(CA_TEXT, encoding="utf-8")
    report = report_changes(baseline, tmp_path)
    change, = report.changes
    assert change.classification == "changed_status"  # precedence: status first
    assert change.changed_fields == ("dependencies", "reasons", "status")  # all fields listed
    assert change.changed_dependency_count == 1
    assert change.current_status == "static_valid"


def test_blocked_static_row_is_valid_not_a_loss(tmp_path):
    write_profile(tmp_path, "Alpha", "bad", PROFILE + "up malicious-command\n")
    baseline = capture_baseline("b1", tmp_path)
    assert baseline.rows[0].status == "blocked"
    assert baseline.rows[0].reasons == ("unsafe_directive",)
    report = report_changes(baseline, tmp_path)
    assert report.changes == ()  # determinate blocked row persists unchanged


# ----------------------------------------------------------------------
# Scan-evidence rejection: indeterminate reasons reject the ENTIRE scan


def test_row_reject_reason_set_is_exact():
    for reason in ir.SCAN_REJECT_ROW_REASONS:
        row = ir.EndpointRow("A:x", "A", "blocked", None, (), (reason,), "none")
        assert ir._row_rejects_scan(row) == reason
    row = ir.EndpointRow("A:x", "A", "blocked", None, (), ("brand_new_reason",), "none")
    assert ir._row_rejects_scan(row) == ir.REASON_UNKNOWN_ROW
    # dependency_missing is determinate: present blocked row, never a reject.
    row = ir.EndpointRow("A:x", "A", "blocked", None, (), ("dependency_missing",), "none")
    assert ir._row_rejects_scan(row) is None


def test_vanished_enumerated_file_rejects_whole_scan(tmp_path, monkeypatch):
    write_profile(tmp_path, "Alpha", "one")
    write_profile(tmp_path, "Alpha", "two")
    real_scandir = os.scandir
    victim = tmp_path / "Alpha" / "one.ovpn"
    triggered = {"done": False}

    class _ScandirProxy:
        def __init__(self, items):
            self._items = items

        def __iter__(self):
            return iter(self._items)

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def flaky_scandir(path, *args, **kwargs):
        items = list(real_scandir(path, *args, **kwargs))
        if not triggered["done"] and Path(path) == tmp_path / "Alpha":
            victim.unlink()  # enumerated entry vanishes before inspect
            triggered["done"] = True
        return _ScandirProxy(items)

    monkeypatch.setattr(ir.os, "scandir", flaky_scandir)
    with pytest.raises(ControlError) as exc:
        capture_baseline("b1", tmp_path)
    assert exc.value.status == 409
    assert exc.value.reason == "inventory_scan_incomplete"
    assert exc.value.details["reasons"] == ("profile_missing",)
    assert triggered["done"]


def test_unreadable_region_directory_fails_closed(tmp_path, monkeypatch):
    write_profile(tmp_path, "Alpha", "one")
    real_scandir = os.scandir
    region = tmp_path / "Alpha"

    def flaky_scandir(path, *args, **kwargs):
        if Path(path) == region:
            raise PermissionError("synthetic unreadable region")
        return real_scandir(path, *args, **kwargs)

    monkeypatch.setattr(ir.os, "scandir", flaky_scandir)
    scan = bounded_scan(tmp_path)
    assert not scan.complete
    assert scan.reasons == ("region_unreadable",)
    assert scan.rows == ()


def test_linked_region_entry_is_rejected_not_traversed(tmp_path):
    real_region = tmp_path / "real"
    write_profile(tmp_path, "real", "one")
    link = tmp_path / "alias"
    try:
        link.symlink_to(real_region, target_is_directory=True)
    except OSError:
        pytest.skip("directory symlinks unavailable on this host")
    scan = bounded_scan(tmp_path)
    assert not scan.complete
    assert scan.reasons == ("linked_region_entry",)
    assert scan.rows == ()


def test_symlinked_profile_file_is_rejected(tmp_path):
    real = write_profile(tmp_path, "Alpha", "real-profile")
    link_dir = tmp_path / "Alpha"
    link = link_dir / "linked.ovpn"
    try:
        link.symlink_to(real)
    except OSError:
        pytest.skip("file symlinks unavailable on this host")
    scan = bounded_scan(tmp_path)
    assert not scan.complete
    assert "linked_path" in scan.reasons
    assert scan.rows == ()


# ----------------------------------------------------------------------
# Policy gate (§3.5): scanner constants, mode and byte limit


def test_policy_gate_rejects_mode_mismatch(tmp_path):
    write_profile(tmp_path, "Alpha", "one")
    baseline = capture_baseline("b1", tmp_path, allow_managed_auth=True)
    with pytest.raises(ControlError) as exc:
        report_changes(baseline, tmp_path, allow_managed_auth=False)
    assert exc.value.status == 409
    assert exc.value.reason == "inventory_scan_policy_changed"
    assert exc.value.details == {}


def test_policy_gate_rejects_byte_limit_mismatch(tmp_path):
    write_profile(tmp_path, "Alpha", "one")
    baseline = capture_baseline("b1", tmp_path, max_file_bytes=4096)
    with pytest.raises(ControlError) as exc:
        report_changes(baseline, tmp_path, max_file_bytes=8192)
    assert exc.value.reason == "inventory_scan_policy_changed"


def test_policy_gate_ignores_per_row_derived_policy(tmp_path):
    # A content toggle gains auth-user-pass: the per-row derived policy string
    # changes by design (profile_inventory _result) but the scanner-constant
    # gate must NOT fire; the toggle is an ordinary credential_requirement diff.
    path = write_profile(tmp_path, "Alpha", "cred", PROFILE)
    baseline = capture_baseline("b1", tmp_path)
    path.write_text(PROFILE_MANAGED, encoding="utf-8")
    report = report_changes(baseline, tmp_path)  # must not raise policy error
    change, = report.changes
    assert "credential_requirement" in change.changed_fields


def test_policy_gate_reads_module_constants(tmp_path):
    write_profile(tmp_path, "Alpha", "one")
    baseline = capture_baseline("b1", tmp_path)
    assert baseline.policy.policy == "nexus-static-profile-v1"
    assert baseline.policy.managed_auth_policy == "nexus-static-profile-managed-auth-v1"
    assert baseline.policy.allow_managed_auth is True
    assert baseline.policy.max_file_bytes == 1024 * 1024
    from nexus.utilities import profile_inventory as module
    tampered = replace(baseline, policy=replace(baseline.policy, policy="tampered"))
    with pytest.raises(ControlError) as exc:
        report_changes(tampered, tmp_path)
    assert exc.value.reason == "inventory_scan_policy_changed"


# ----------------------------------------------------------------------
# Timestamp neutrality and immutability


def test_diff_ignores_capture_and_check_times(tmp_path):
    write_profile(tmp_path, "Alpha", "one")
    baseline = capture_baseline("b1", tmp_path)
    scan = bounded_scan(tmp_path)
    later = replace(
        baseline,
        captured_at=baseline.captured_at + timedelta(days=30),
        rows=tuple(
            replace(row) for row in baseline.rows
        ),
    )
    first = diff_baselines(baseline, scan)
    second = diff_baselines(later, scan)
    assert first.changes == second.changes
    assert (first.added, first.missing, first.unchanged) == (0, 0, 1)


def test_identical_content_rewrite_is_unchanged(tmp_path):
    path = write_profile(tmp_path, "Alpha", "one")
    baseline = capture_baseline("b1", tmp_path)
    path.write_text(PROFILE, encoding="utf-8")  # same bytes, new mtime
    report = report_changes(baseline, tmp_path)
    assert report.unchanged == 1
    assert report.changes == ()


def test_baseline_is_frozen_and_detached(tmp_path):
    write_profile(tmp_path, "Alpha", "one")
    baseline = capture_baseline("b1", tmp_path)
    with pytest.raises(AttributeError):
        baseline.baseline_id = "other"
    with pytest.raises(AttributeError):
        baseline.rows[0].status = "static_valid"


# ----------------------------------------------------------------------
# Zero side effects: scan/capture/report never mutate the library


def test_no_side_effects_on_files(tmp_path):
    write_profile(tmp_path, "Alpha", "one")
    (tmp_path / "Alpha" / "notes.txt").write_text("keep", encoding="utf-8")
    def snapshot():
        return {
            path: (path.read_bytes(), path.stat().st_mtime_ns)
            for path in sorted(tmp_path.rglob("*")) if path.is_file()
        }

    before = snapshot()
    baseline = capture_baseline("b1", tmp_path)
    report_changes(baseline, tmp_path)
    bounded_scan(tmp_path)
    assert snapshot() == before


def test_adapter_exposes_only_regions_dir(tmp_path):
    adapter = InventoryRootAdapter(tmp_path)
    assert adapter.regions_dir == tmp_path
    public = {name for name in dir(adapter) if not name.startswith("_")}
    assert public == {"regions_dir"}


def test_inspect_works_through_adapter_without_registry(tmp_path):
    # Adapter coupling obligation (§8.2): the committed ProfileInventory
    # works against the nonenumerating adapter with no registry methods.
    path = write_profile(tmp_path, "Alpha", "one")
    inventory = ProfileInventory(
        InventoryRootAdapter(tmp_path), allow_managed_auth=True,
    )
    endpoint_info = ir.EndpointInfo(
        endpoint_id="Alpha:one", region="Alpha", ovpn_path=path,
        hostname="one",
    )
    qual = inventory.inspect(endpoint_info)
    assert qual.status == "static_valid"
    assert qual.endpoint_id == "Alpha:one"


# ----------------------------------------------------------------------
# Walk/registry identity parity (§4.3, §8.1 item 3): registry in tests only


def test_walk_matches_registry_identity_on_synthetic_library(tmp_path):
    write_profile(tmp_path, "Alpha", "one")
    write_profile(tmp_path, "Alpha", "two")
    write_profile(tmp_path, "Beta", "three")
    (tmp_path / "Alpha" / "ignored.txt").write_text("x", encoding="utf-8")
    (tmp_path / "Empty").mkdir()
    registry = VPNRegistry(regions_dir=tmp_path, dry_run=True)
    registry_ids = {e.endpoint_id for e in registry.get_endpoints("*", ordered=False)}
    scan = bounded_scan(tmp_path)
    walk_ids = {row.endpoint_id for row in scan.rows}
    assert walk_ids == registry_ids == {"Alpha:one", "Alpha:two", "Beta:three"}


def test_walk_parity_case_and_alias_regions(tmp_path):
    # IDs come from the literal directory name; canonicalisation never merges
    # IDs (§3.4 identity rules). On case-insensitive hosts the two names
    # collapse into one directory — parity must still hold.
    write_profile(tmp_path, "eu-west", "one")
    write_profile(tmp_path, "EU-WEST", "two")
    registry = VPNRegistry(regions_dir=tmp_path, dry_run=True)
    registry_ids = {e.endpoint_id for e in registry.get_endpoints("*", ordered=False)}
    scan = bounded_scan(tmp_path)
    walk_ids = {row.endpoint_id for row in scan.rows}
    assert walk_ids == registry_ids
    assert walk_ids, "parity library must not be empty"
    region_names = {p.name for p in tmp_path.iterdir() if p.is_dir()}
    assert all(eid.split(":")[0] in region_names for eid in walk_ids)


def test_walk_parity_empty_library(tmp_path):
    registry = VPNRegistry(regions_dir=tmp_path, dry_run=True)
    scan = bounded_scan(tmp_path)
    assert scan.complete
    assert {row.endpoint_id for row in scan.rows} == set()
    assert registry.get_endpoints("*", ordered=False) == []


def test_scan_result_type_is_frozen():
    result = ScanResult(True, (), ir.ScanCounts(0, 0, 0), ())
    with pytest.raises(AttributeError):
        result.complete = False


# ----------------------------------------------------------------------
# Integrator review remediation (2026-12-12): defects 1, 2, 4


def test_unsupported_directive_keeps_determinate_blocked_row(tmp_path):
    # profile_inventory.py:333 raises the canonical determinate reason
    # `unsupported_directive` for options unknown to the committed parser.
    # The row must be RETAINED as blocked; the whole scan must NOT be
    # invalidated (contract §3.3: only indeterminate evidence rejects).
    write_profile(tmp_path, "Alpha", "odd", PROFILE + "x-nexus-unknown 1\n")
    baseline = capture_baseline("b1", tmp_path)
    row = baseline.rows[0]
    assert row.status == "blocked"
    assert row.reasons == ("unsupported_directive",)
    report = report_changes(baseline, tmp_path)
    assert report.changes == ()  # determinate blocked row persists unchanged


# Every reason the committed parser fixes, minus the five indeterminate
# reject reasons. Pinned here so any parser-side drift fails this pin rather
# than silently reclassifying determinate rows as unknown.
KNOWN_DETERMINATE_PARSER_REASONS = frozenset({
    # committed _read (determinate subset)
    "path_outside_library",
    "path_escape",
    "not_regular_file",
    "file_too_large",
    # committed _dependency
    "unsafe_dependency_path",
    "dependency_missing",
    "dependency_empty",
    # committed _parse
    "unsupported_encoding",
    "unsupported_control_character",
    "empty_inline_block",
    "unsupported_inline_syntax",
    "unsupported_directive_encoding",
    "unsupported_escape_syntax",
    "unsupported_quoting",
    "unsafe_directive",
    "credential_prerequisite_unverified",
    "duplicate_credential_directive",
    "unsupported_dependency_syntax",
    "unsupported_arguments",
    "unsupported_device",
    "unsupported_protocol",
    "unsupported_remote",
    "unsupported_directive",
    "required_client_directive_missing",
    "certificate_key_pair_incomplete",
    "unterminated_inline_block",
})


def test_known_parser_reasons_are_determinate_and_reject_set_unweakened():
    for reason in sorted(KNOWN_DETERMINATE_PARSER_REASONS):
        row = ir.EndpointRow("A:x", "A", "blocked", None, (), (reason,), "none")
        assert ir._row_rejects_scan(row) is None, reason
    # The indeterminate reject set is unchanged by the allowlist fix.
    assert ir.SCAN_REJECT_ROW_REASONS == frozenset({
        "profile_missing", "linked_path", "profile_unreadable",
        "file_changed_during_read", "dependency_unreadable",
    })
    # Unknown reasons still reject.
    row = ir.EndpointRow("A:x", "A", "blocked", None, (), ("future_reason",), "none")
    assert ir._row_rejects_scan(row) == ir.REASON_UNKNOWN_ROW


def test_walk_parity_native_glob_case_suffixes(tmp_path):
    # Canonical enumeration is region_dir.glob("*.ovpn") (vpn_registry.py:174).
    # Native glob case semantics differ from a literal suffix check on
    # Windows; derive them from the committed glob itself and require the
    # bounded walk to match the registry exactly. Registry in TEST only.
    write_profile(tmp_path, "Alpha", "one")
    (tmp_path / "Alpha" / "UPPER.OVPN").write_text(PROFILE, encoding="utf-8")
    (tmp_path / "Alpha" / "Mixed.OvpN").write_text(PROFILE, encoding="utf-8")
    native_glob_ids = {
        f"Alpha:{path.stem}" for path in (tmp_path / "Alpha").glob("*.ovpn")
    }
    registry = VPNRegistry(regions_dir=tmp_path, dry_run=True)
    registry_ids = {e.endpoint_id for e in registry.get_endpoints("*", ordered=False)}
    scan = bounded_scan(tmp_path)
    walk_ids = {row.endpoint_id for row in scan.rows}
    assert walk_ids == registry_ids == native_glob_ids
    if os.path.normcase("A") == "a":  # case-insensitive native host (nt)
        assert walk_ids == {"Alpha:one", "Alpha:UPPER", "Alpha:Mixed"}
    else:  # case-sensitive native host: glob matches only the literal suffix
        assert walk_ids == {"Alpha:one"}


def test_root_race_between_lstat_and_link_check_is_fixed_code(tmp_path, monkeypatch):
    # Deterministic native race: the root's real first lstat succeeds on the
    # real path, then the root vanishes before enumeration. The scan must
    # return an incomplete result with the fixed reason code, never a raw
    # exception. (Empirical probe: on this Windows host the link check itself
    # swallows the vanish via Path.is_junction, so the race manifests at the
    # enumeration seam immediately after the first lstat; the trailing lstat
    # hardening covers the POSIX-shaped exposure.)
    write_profile(tmp_path, "Alpha", "one")
    real_scandir = os.scandir

    def vanishing_scandir(path, *args, **kwargs):
        if Path(path) == tmp_path:
            raise FileNotFoundError("synthetic race: root vanished after first lstat")
        return real_scandir(path, *args, **kwargs)

    monkeypatch.setattr(ir.os, "scandir", vanishing_scandir)
    scan = bounded_scan(tmp_path)  # must not raise
    assert not scan.complete
    assert scan.reasons == ("entry_vanished",)
    assert scan.rows == ()
    with pytest.raises(ControlError) as exc:
        capture_baseline("b1", tmp_path)
    assert exc.value.status == 409
    assert exc.value.reason == "inventory_scan_incomplete"
    assert exc.value.details["reasons"] == ("entry_vanished",)