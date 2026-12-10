"""Frozen oracle: S1 release build-context audit (ND-03 support, 2026-12-10).

Oracle-first unit: this file pins the behavior of
scripts/management_release_context_audit.py before/while the module exists, per
the L27 obligations map §3 item S1: a pure read-only checker comparing
docker/management.Dockerfile COPY inputs and docker/management.Dockerfile.dockerignore
against a fixture inventory of user config/secrets/regions/logs, emitting
fixture-only conflict/unknown output; unknown never becomes OK; malformed input
fails closed.

Like tests/test_docker_source_gaps.py, these tests run in-process only: the repo's
scripts/safe_pytest.py harness blocks subprocess.Popen, os.system and os.posix_spawn,
so no docker build/run, no docker daemon and no subprocesses are attempted here.
The audit is pure text parsing of Dockerfile/.dockerignore plus fixture inventory
evaluation; the checker never inspects a host, never echoes secret values, and
grants no build/image/release authority. Fixture evidence here does not qualify
the image-level docker build/run gate (§4 HOLD) or any live gate.

The historical L20-class CMD pytest gap is exercised on synthetic fixtures only:
at HEAD (5f074578) docker/Dockerfile.debian already carries the landed L31 fix
(CMD ["nexus-management"], commit 1ac15390), so real-file assertions check the
fixed state, and the gap class itself is proven on synthetic content.
"""
from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

MANAGEMENT_DOCKERFILE = REPO_ROOT / "docker" / "management.Dockerfile"
MANAGEMENT_DOCKERIGNORE = REPO_ROOT / "docker" / "management.Dockerfile.dockerignore"
DEBIAN_DOCKERFILE = REPO_ROOT / "docker" / "Dockerfile.debian"
ROOT_DOCKERIGNORE = REPO_ROOT / ".dockerignore"

from scripts.management_release_context_audit import (  # noqa: E402
    CONTRACT,
    FIXTURE_DOMAINS,
    audit_release_context,
    parse_dockerfile,
    parse_dockerignore,
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# --- Contract and vocabulary --------------------------------------------------


def test_contract_identity_and_fixture_domains() -> None:
    assert CONTRACT == "nexus.management-release-context-audit/1"
    assert FIXTURE_DOMAINS == ("user_config", "secrets", "regions", "logs")


def test_authority_flags_are_always_false() -> None:
    """No audit result may claim build, image or release authority."""
    result = audit_release_context(
        'FROM x\nCOPY pyproject.toml README.md ./\nCMD ["nexus-management"]',
        "**\n!pyproject.toml\n!README.md\n",
        [],
    )
    for flag in ("build_authorized", "image_qualified", "release_authorized",
                 "daemon_inspection_authorized"):
        assert result[flag] is False, f"{flag} must never be True"


# --- Dockerfile parsing --------------------------------------------------------


def test_parse_dockerfile_extracts_copy_sources() -> None:
    parsed = parse_dockerfile(
        "FROM python:3.12.10-slim-bookworm\n"
        "COPY pyproject.toml README.md ./\n"
        "COPY src/nexus ./src/nexus\n"
        'ENTRYPOINT ["nexus-management"]\n'
        'CMD ["--container-gateway"]\n'
    )
    assert parsed is not None
    assert parsed["copy_sources"] == ["pyproject.toml", "README.md", "src/nexus"]
    assert parsed["cmd"] == '["--container-gateway"]'
    assert parsed["entrypoint"] == '["nexus-management"]'


def test_parse_dockerfile_handles_continuation_and_flags() -> None:
    parsed = parse_dockerfile(
        "COPY --chown=10001:10001 \\\n    pyproject.toml \\\n    README.md ./\n"
    )
    assert parsed is not None
    assert parsed["copy_sources"] == ["pyproject.toml", "README.md"]


def test_parse_dockerfile_malformed_fails_closed() -> None:
    assert parse_dockerfile(None) is None  # type: ignore[arg-type]
    assert parse_dockerfile(123) is None  # type: ignore[arg-type]


# --- dockerignore parsing and semantics ----------------------------------------


def test_parse_dockerignore_detects_allowlist_style() -> None:
    parsed = parse_dockerignore("**\n!pyproject.toml\n!src/nexus/**/*.py\n")
    assert parsed is not None
    assert parsed["allowlist"] is True
    assert parsed["exclude_all"] is True


def test_parse_dockerignore_detects_blocklist_style() -> None:
    parsed = parse_dockerignore(".git\n*.log\nnexus.log\n")
    assert parsed is not None
    assert parsed["allowlist"] is False


def test_parse_dockerignore_malformed_fails_closed() -> None:
    assert parse_dockerignore(None) is None  # type: ignore[arg-type]


# --- Fixture inventory screening: conflict/unknown, never OK on unknown --------


def test_fixture_secrets_included_by_allowlist_is_conflict() -> None:
    """An allowlist that re-includes a secret fixture is a concrete conflict."""
    result = audit_release_context(
        "COPY pyproject.toml ./\nCMD [\"nexus-management\"]",
        "**\n!pyproject.toml\n!secrets/master.key\n",
        [{"path": "secrets/master.key", "domain": "secrets"}],
    )
    assert result["outcome"] == "CONFLICT"
    assert "fixture_secrets_in_build_context" in result["conflicts"]
    assert result["code"] == "release_context_conflicts_found"


def test_fixture_domains_excluded_by_allowlist_pass_scoped() -> None:
    result = audit_release_context(
        "COPY pyproject.toml README.md ./\nCMD [\"nexus-management\"]",
        "**\n!pyproject.toml\n!README.md\n",
        [
            {"path": "nexus_config.json", "domain": "user_config"},
            {"path": "secrets/master.key", "domain": "secrets"},
            {"path": "regions/eu/client.ovpn", "domain": "regions"},
            {"path": "nexus_debug.log", "domain": "logs"},
        ],
    )
    assert result["outcome"] == "PASS_SCOPED"
    assert result["code"] == "build_context_audit_passed_scoped"
    assert result["conflicts"] == []
    assert result["domains"]["fixture_inventory_screened"] == "OK"


def test_fixture_domains_in_blocklist_context_default_to_unknown_when_unproven() -> None:
    """Blocklist style cannot prove exclusion of arbitrary fixture domains from
    text alone: unproven coverage is UNKNOWN, never OK (fail closed)."""
    result = audit_release_context(
        "COPY . /workspace\nCMD [\"nexus-management\"]",
        ".git\n*.log\n",
        [{"path": "regions/eu/client.ovpn", "domain": "regions"}],
    )
    assert result["outcome"] in ("UNKNOWN", "CONFLICT")
    if result["outcome"] == "UNKNOWN":
        assert "fixture_inventory_screened" in result["unknowns"]
    else:
        assert result["conflicts"], "blocklist leakage must surface as a conflict"


def test_malformed_inventory_entry_fails_closed_to_unknown() -> None:
    result = audit_release_context(
        "COPY pyproject.toml ./\nCMD [\"nexus-management\"]",
        "**\n!pyproject.toml\n",
        [{"path": "nexus_config.json", "domain": "not_a_real_domain"}],
    )
    assert result["outcome"] == "UNKNOWN"
    assert result["code"] == "insufficient_context_input"


def test_missing_dockerfile_or_dockerignore_fails_closed() -> None:
    result = audit_release_context(None, "**\n!pyproject.toml\n", [])  # type: ignore[arg-type]
    assert result["outcome"] == "BLOCKED"
    result = audit_release_context("COPY pyproject.toml ./\nCMD [\"x\"]", None, [])  # type: ignore[arg-type]
    assert result["outcome"] == "BLOCKED"


def test_missing_cmd_fails_closed_to_unknown() -> None:
    result = audit_release_context("COPY pyproject.toml ./\n", "**\n!pyproject.toml\n", [])
    assert result["outcome"] == "UNKNOWN"
    assert result["domains"]["cmd_exec_form"] == "UNKNOWN"


# --- CMD pytest gap class (synthetic fixtures; L20 history) --------------------


def test_synthetic_pytest_cmd_is_conflict() -> None:
    result = audit_release_context(
        'FROM x\nCOPY . /workspace\nCMD ["pytest", "-q"]',
        ".git\n",
        [],
    )
    assert result["outcome"] == "CONFLICT"
    assert "cmd_runs_pytest" in result["conflicts"]


# --- Real repo files at pinned HEAD 5f074578 ------------------------------------


def test_real_management_context_and_fixture_inventory_pass_scoped() -> None:
    """The landed management.Dockerfile + allowlist dockerignore, screened against
    the fixture inventory of user config/secrets/regions/logs present at repo
    root, must pass scoped. Fixture-only: no image build/run qualification."""
    inventory = [
        {"path": "nexus_config.json", "domain": "user_config"},
        {"path": "nexus_debug.log", "domain": "logs"},
        {"path": "nexus_info.log", "domain": "logs"},
        {"path": "nexus.log", "domain": "logs"},
        {"path": "nexus_debug.2025-09-11_11-36-28_000000.log", "domain": "logs"},
        {"path": "nexus_debug.2025-10-01_18-09-27_000000.log", "domain": "logs"},
    ]
    result = audit_release_context(
        _read(MANAGEMENT_DOCKERFILE),
        _read(MANAGEMENT_DOCKERIGNORE),
        inventory,
    )
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "PASS_SCOPED", result
    assert result["code"] == "build_context_audit_passed_scoped"
    assert result["conflicts"] == []
    assert result["unknowns"] == []


def test_real_debian_dockerfile_cmd_is_management_not_pytest() -> None:
    """At HEAD the L31 fix is landed: CMD must start nexus-management, and the
    audit must confirm no pytest default. Synthetic gap-class tests above prove
    the checker still detects the historical L20 gap shape."""
    result = audit_release_context(
        _read(DEBIAN_DOCKERFILE),
        _read(ROOT_DOCKERIGNORE),
        [],
    )
    assert result["domains"]["cmd_exec_form"] == "OK"
    parsed = parse_dockerfile(_read(DEBIAN_DOCKERFILE))
    assert parsed is not None
    assert parsed["cmd"] == '["nexus-management"]'
    assert "pytest" not in (parsed["cmd"] or "")


def test_sample_config_is_intentionally_allowlisted_source_artifact() -> None:
    """src/nexus/nexus_config.sample.json is a bundled repo sample template,
    explicitly re-included by dockerignore line 9 (`!src/nexus/nexus_config.sample.json`).
    It is packaged source, not a user fixture, so the S1 fixture inventory
    (user config/secrets/regions/logs) does not carry it; this test documents
    that decision rather than silently dropping the file from view."""
    ignore = parse_dockerignore(_read(MANAGEMENT_DOCKERIGNORE))
    assert ignore is not None
    assert "!src/nexus/nexus_config.sample.json" in ignore["patterns"]


def test_allowlist_covers_declared_copy_sources_of_management_dockerfile() -> None:
    """Every COPY source of the management Dockerfile must be includable by the
    release allowlist; otherwise the build would copy nothing useful."""
    parsed = parse_dockerfile(_read(MANAGEMENT_DOCKERFILE))
    ignore = parse_dockerignore(_read(MANAGEMENT_DOCKERIGNORE))
    assert parsed is not None and ignore is not None
    assert ignore["allowlist"] is True and ignore["exclude_all"] is True
    for source in parsed["copy_sources"]:
        normalized = source.rstrip("/") + "/"
        assert ignore["patterns"] and any(
            p.startswith("!") for p in ignore["patterns"]
        ), "allowlist must contain re-includes"
        # A source is covered when any re-include pattern covers it or its tree.
        covered = any(
            p.lstrip("!") == source or p.lstrip("!").rstrip("/") == source.rstrip("/")
            or p.startswith("!" + source + "/") or source.startswith(p.lstrip("!").rstrip("/"))
            for p in ignore["patterns"] if p.startswith("!")
        )
        assert covered, f"COPY source {source!r} not covered by allowlist"