"""Frozen oracle: S3 server-install contract check (ND-06 support, 2026-12-10).

Oracle-first unit: this file pins the behavior of
scripts/management_server_install_contract_check.py before/while the module
exists, per the L33 obligations map §3 item S3: a pure static/idempotence
checker cross-checking scripts/server-install-v1/ maintainer scripts against
src/nexus/management/service_assets/service-contract.json and the packaging
layout in scripts/package_linux_server.py, using fixture host state only.

This oracle never executes maintainer scripts, never touches a live host,
never uses the Docker engine, VPN, network or subprocesses. It is deterministic
text/JSON analysis of repository files plus synthetic fixture roots. Fixture
evidence here does NOT qualify the ND-06 live native-install gate (HOLD), the
Docker gate, or any deployment/release authority; a green result here only says
the declared contract, maintainer scripts and packaging layout are mutually
consistent as static text at this HEAD.

Findings vocabulary: satisfied | violation | unknown. Unknown never becomes
satisfied; malformed or missing input yields unknown (or violation only on a
concrete contradiction). An empty violation set on the real repository is a
valid landed S3 result and is asserted honestly below at the frozen HEAD.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

from scripts.management_server_install_contract_check import (  # noqa: E402
    CHECK_NAMES,
    CONTRACT,
    STATUSES,
    check_repo,
)


def _by_check(findings: list[dict]) -> dict[str, dict]:
    assert len({f["check"] for f in findings}) == len(findings)
    return {f["check"]: f for f in findings}


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# --- Contract and vocabulary --------------------------------------------------


def test_contract_identity_and_frozen_vocabulary() -> None:
    assert CONTRACT == "nexus.management-server-install-contract-check/1"
    assert STATUSES == ("satisfied", "violation", "unknown")
    assert CHECK_NAMES == (
        "identity-and-home",
        "unit-permissions",
        "probe-cross-reference",
        "helper-default-off",
        "packaging-layout",
        "first-install-only",
        "preservation-on-removal",
        "idempotence-safe-commands",
        "status-helper-consistency",
        "mirror-equality",
        "contract-declaration",
    )


def test_check_repo_covers_every_named_check_exactly_once() -> None:
    findings = check_repo(REPO_ROOT)
    assert isinstance(findings, list)
    assert [f["check"] for f in findings] == list(CHECK_NAMES)
    for finding in findings:
        assert set(finding) == {"check", "status", "evidence"}
        assert finding["status"] in STATUSES
        assert isinstance(finding["evidence"], str) and finding["evidence"]


# --- Real repository: honest current state -------------------------------------


def test_real_repository_has_no_violations_at_frozen_head() -> None:
    """At HEAD 6d2a6c58 the declared contract is statically fully satisfied.

    This is the honest S3 result: checker + oracle green, no findings. If a
    future edit breaks consistency this test fails closed as a violation, and
    the receipt for that change must explain it.
    """
    findings = check_repo(REPO_ROOT)
    violations = [f for f in findings if f["status"] == "violation"]
    unknowns = [f for f in findings if f["status"] == "unknown"]
    assert violations == [], violations
    assert unknowns == [], unknowns
    assert all(f["status"] == "satisfied" for f in findings)


def test_each_check_anchors_real_repository_evidence() -> None:
    """Each satisfied finding must cite concrete repository text, not booleans."""
    by_check = _by_check(check_repo(REPO_ROOT))
    anchors = {
        "identity-and-home": ("getent passwd nexus-management",
                              "/var/lib/nexus-management",
                              "User=nexus-management"),
        "unit-permissions": ("UMask=0077", "StateDirectoryMode=0700",
                             "SocketMode=0660"),
        "probe-cross-reference": ("Service=nexus-probe.service",
                                  "Sockets=nexus-probe.socket",
                                  "SocketGroup=nexus-management"),
        "helper-default-off": ("default_helper_enabled",
                               "enable --now nexus-management.service"),
        "packaging-layout": ("usr/lib/sysusers.d/nexus.conf",
                             "usr/lib/systemd/system/nexus-management.service"),
        "first-install-only": ("/opt/nexus", "installation refused",
                               "getent group nexus-management"),
        "preservation-on-removal": ("systemctl stop nexus-management.service",
                                    "daemon-reload"),
        "idempotence-safe-commands": ("--ignore-installed", "enable --now",
                                      "systemd-sysusers"),
        "status-helper-consistency": ('UNIT = "nexus-management.service"',
                                      "bootstrap-token",
                                      "@MANAGEMENT_PORT@"),
        "mirror-equality": ("nexus-management.service", "nexus-probe.socket",
                            "probe-policy.disabled.json"),
        "contract-declaration": ("activation_name", "nexus-probe",
                                 "custody_schema"),
    }
    for name, needles in anchors.items():
        finding = by_check[name]
        assert finding["status"] == "satisfied", (name, finding)
        for needle in needles:
            assert needle in finding["evidence"], (name, needle)


def test_checker_is_deterministic_and_never_executes() -> None:
    first = check_repo(REPO_ROOT)
    second = check_repo(REPO_ROOT)
    assert first == second  # Pure static analysis: same inputs, same findings.
    source = _read(REPO_ROOT / "scripts" / "management_server_install_contract_check.py")
    for forbidden in ("subprocess", "os.system", "os.posix_spawn", "socket",
                      "requests", "urllib"):
        assert forbidden not in source, forbidden


# --- Fixture roots: fail-closed behavior ----------------------------------------


def _minimal_fixture_root(root: Path) -> None:
    """Copy only the identity-relevant real files, unmodified."""
    assets = REPO_ROOT / "src" / "nexus" / "management" / "service_assets"
    target = root / "src" / "nexus" / "management" / "service_assets"
    target.mkdir(parents=True)
    for name in ("nexus.sysusers", "nexus-management.service"):
        (target / name).write_text(_read(assets / name), encoding="utf-8")


def test_missing_inputs_yield_unknown_never_satisfied(tmp_path: Path) -> None:
    findings = check_repo(tmp_path)
    assert [f["check"] for f in findings] == list(CHECK_NAMES)
    assert all(f["status"] == "unknown" for f in findings)


def test_contradictory_identity_yields_violation(tmp_path: Path) -> None:
    """A sysusers identity that disagrees with the unit must be a violation."""
    _minimal_fixture_root(tmp_path)
    sysusers = tmp_path / "src" / "nexus" / "management" / "service_assets" / "nexus.sysusers"
    sysusers.write_text('u wrong-name - "Wrong" /var/lib/wrong-name\n',
                        encoding="utf-8")
    findings = _by_check(check_repo(tmp_path))
    assert findings["identity-and-home"]["status"] == "violation"
    assert "wrong-name" in findings["identity-and-home"]["evidence"]
    # Nothing else may be claimed satisfied from partial fixture state.
    assert all(f["status"] in {"violation", "unknown"} for f in findings.values())


def test_json_findings_are_serializable_and_report_format_stable() -> None:
    findings = check_repo(REPO_ROOT)
    payload = json.dumps({"contract": CONTRACT, "findings": findings},
                         sort_keys=True)
    restored = json.loads(payload)
    assert restored["contract"] == CONTRACT
    assert restored["findings"] == findings
