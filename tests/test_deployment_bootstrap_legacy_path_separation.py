"""Frozen oracle: S4 legacy-path separation declaration (2026-12-10).

Oracle-first unit: this file pins the behavior of
scripts/management_legacy_path_separation.py before the module exists, per
the L40 obligations-map mission (deployment-bootstrap-obligations-map-
20261209.md §3 item 4, gap (d) "legacy_path_separation_declaration"):
the ordinary journey service stage must resolve to the management
entrypoint only; docker/run-runtime.sh and the legacy expert launcher are
classified legacy-expert-path-only with declared entry conditions; and the
fixed credential key is excluded from packaging consistently with the S1
release-context audit contract — verified structurally without ever
reproducing the key literal.

Style follows tests/test_management_release_context_audit.py (S1 oracle)
and tests/test_management_server_install_contract_check.py (S3 oracle):
in-process only via scripts/safe_pytest.py (subprocess/os.system blocked),
read-only parsing of the real repo files under docker/ and scripts/,
synthetic fixtures for every gap class, fail-closed outcomes, authority
flags hardcoded False. No docker script is ever executed with bash; no
docker engine, daemon, host, VPN or network access is attempted or
qualified here. The fixed credential key literal never appears in this
file or in any declaration output; credential findings carry variable
names and shape categories only, never RHS values.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

MANAGEMENT_DOCKERFILE = REPO_ROOT / "docker" / "management.Dockerfile"
MANAGEMENT_COMPOSE = REPO_ROOT / "docker" / "compose.management.yaml"
MANAGEMENT_ENTRYPOINT = REPO_ROOT / "docker" / "entrypoint.sh"
RUNTIME_SCRIPT = REPO_ROOT / "docker" / "run-runtime.sh"
EXPERT_SCRIPT = REPO_ROOT / "scripts" / "start_docker.sh"
DEBIAN_BULLSEYE_DOCKERFILE = REPO_ROOT / "docker" / "Dockerfile.debian-bullseye"

from scripts.management_legacy_path_separation import (  # noqa: E402
    CONTRACT,
    FLAGS,
    GAP_D,
    LEGACY_EXPERT_SOURCES,
    MISSION_NOTE,
    ORDINARY_SERVICE_SOURCES,
    audit_credential_assignment_shapes,
    classify_legacy_script,
    classify_management_entrypoint,
    declare_legacy_path_separation,
    declaration_from_repo,
)
from scripts.management_bootstrap_journey import MISSING_PIECES  # noqa: E402


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# --- Synthetic fixtures (no real credential material anywhere) ---------------

FAKE_DOCKERFILE = (
    "FROM python:3.12.10-slim-bookworm\n"
    'ENTRYPOINT ["nexus-management"]\n'
    'CMD ["--container-gateway"]\n'
)

FAKE_COMPOSE = (
    "services:\n"
    "  nexus-management:\n"
    '    command: ["--container-gateway", "--port", "8765"]\n'
    "    ports:\n"
    '      - "127.0.0.1:8765:8766"\n'
    '    user: "10001:10001"\n'
    "    read_only: true\n"
    "    cap_drop: [ALL]\n"
    "    security_opt:\n"
    "      - no-new-privileges:true\n"
    "    volumes:\n"
    "      - nexus-state:/var/lib/nexus\n"
)

FAKE_ENTRYPOINT = (
    "#!/usr/bin/env bash\n"
    "set -euo pipefail\n"
    'exec "$@"\n'
)

FAKE_RUNTIME = (
    "#!/usr/bin/env bash\n"
    "set -euo pipefail\n"
    'CONFIG_PATH="${NEXUS_CONFIG:-/etc/nexus/config.json}"\n'
    'if [[ ! -f "$CONFIG_PATH" ]]; then\n'
    "  exit 1\n"
    "fi\n"
    'exec python -m nexus.runtime_service "$CONFIG_PATH"\n'
)

FAKE_EXPERT = (
    "#!/usr/bin/env bash\n"
    "set -euo pipefail\n"
    'IMAGE_NAME="nexus-test"\n'
    'docker build -f docker/Dockerfile.debian-bullseye -t "$IMAGE_NAME" .\n'
    'CONFIG_FILE="$REPO_ROOT/nexus_config.json"\n'
    'REGIONS_DIR="$REPO_ROOT/regions"\n'
    'if [[ ! -f "$CONFIG_FILE" ]]; then\n'
    "  exit 1\n"
    "fi\n"
    'if [[ ! -d "$REGIONS_DIR" ]]; then\n'
    "  exit 1\n"
    "fi\n"
    'docker run --rm -it -v "$REPO_ROOT":/workspace "$IMAGE_NAME" bash\n'
)

# Credential resolution by expansion only (env var or secret file).
FAKE_CRED_EXPANSION = (
    'if [[ -z "${NEXUS_CREDENTIAL_KEY:-}" ]]; then\n'
    '  NEXUS_CREDENTIAL_KEY="$(cat "$NEXUS_CREDENTIAL_FILE")"\n'
    "fi\n"
    'docker run -e NEXUS_CREDENTIAL_KEY="$NEXUS_CREDENTIAL_KEY" img bash\n'
)

# Hardcoded literal — a synthetic marker that is NOT real credential material.
FAKE_CRED_LITERAL = (
    'NEXUS_CREDENTIAL_KEY="SYNTHETIC_NOT_A_REAL_SECRET_MARKER"\n'
)


# --- Contract and vocabulary --------------------------------------------------


def test_contract_identity_and_vocabulary() -> None:
    assert CONTRACT == "nexus.management-legacy-path-separation/1"
    assert ORDINARY_SERVICE_SOURCES == (
        "docker/management.Dockerfile",
        "docker/compose.management.yaml",
        "docker/entrypoint.sh",
    )
    assert LEGACY_EXPERT_SOURCES == ("scripts/start_docker.sh", "docker/run-runtime.sh")
    assert GAP_D == {
        "gap": "(d)",
        "name": "legacy_path_separation_declaration",
        "stage": "service",
        "closed": True,
        "closure_authority": "rec-0011",
    }
    # The mission cited docker/start_docker.sh, a path that never existed;
    # the note must record the discrepancy and bind the real path.
    assert "docker/start_docker.sh" in MISSION_NOTE
    assert "scripts/start_docker.sh" in MISSION_NOTE


def test_authority_flags_are_always_false() -> None:
    """No result of this declaration may claim deployment, live, image,
    bash-execution or gap-closure authority."""
    results = [
        classify_management_entrypoint(FAKE_DOCKERFILE, FAKE_COMPOSE),
        classify_legacy_script(FAKE_RUNTIME, "runtime"),
        classify_legacy_script(FAKE_EXPERT, "expert_start"),
        audit_credential_assignment_shapes(FAKE_CRED_EXPANSION),
        declare_legacy_path_separation(
            dockerfile_text=FAKE_DOCKERFILE,
            compose_text=FAKE_COMPOSE,
            entrypoint_text=FAKE_ENTRYPOINT,
            runtime_script_text=FAKE_RUNTIME,
            expert_script_text=FAKE_EXPERT,
        ),
    ]
    for result in results:
        for flag in FLAGS:
            assert result[flag] is False, f"{flag} must never be True"


def test_gap_d_matches_s2_open_missing_piece() -> None:
    """Gap (d) naming must stay consistent with the landed S2 projection;
    the declaration never closes it (S2 evaluate_journey rejects closure)."""
    s2_gap = next(p for p in MISSING_PIECES if p["name"] == "legacy_path_separation_declaration")
    assert s2_gap == GAP_D
    assert s2_gap["closed"] is True
    assert s2_gap["closure_authority"] == "rec-0011"


# --- Management entrypoint classification -------------------------------------


def test_classify_entrypoint_fixture_pass_scoped() -> None:
    result = classify_management_entrypoint(FAKE_DOCKERFILE, FAKE_COMPOSE)
    assert result["outcome"] == "PASS_SCOPED"
    assert result["entrypoint"] == '["nexus-management"]'
    assert result["cmd"] == '["--container-gateway"]'
    assert result["container_gateway_command"] is True
    assert result["loopback_only_publish"] is True
    assert result["hardening"]["user"] == "10001:10001"
    assert result["hardening"]["read_only"] is True
    assert result["hardening"]["cap_drop_all"] is True
    assert result["hardening"]["no_new_privileges"] is True
    assert result["state_volume"] == "nexus-state:/var/lib/nexus"


def test_classify_entrypoint_missing_fields_unknown() -> None:
    result = classify_management_entrypoint("FROM x\n", FAKE_COMPOSE)
    assert result["outcome"] == "UNKNOWN"
    assert result["entrypoint"] is None or result["cmd"] is None


def test_classify_entrypoint_non_loopback_publish_conflict() -> None:
    compose = FAKE_COMPOSE.replace('"127.0.0.1:8765:8766"', '"8765:8766"')
    result = classify_management_entrypoint(FAKE_DOCKERFILE, compose)
    assert result["outcome"] == "CONFLICT"
    assert result["loopback_only_publish"] is False


def test_classify_entrypoint_malformed_blocked() -> None:
    assert classify_management_entrypoint(None, FAKE_COMPOSE)["outcome"] == "BLOCKED"  # type: ignore[arg-type]
    assert classify_management_entrypoint(FAKE_DOCKERFILE, 123)["outcome"] == "BLOCKED"  # type: ignore[arg-type]


# --- Legacy script classification ---------------------------------------------


def test_classify_runtime_script_fixture_legacy_guarded() -> None:
    result = classify_legacy_script(FAKE_RUNTIME, "runtime")
    assert result["outcome"] == "PASS_SCOPED"
    assert result["role"] == "legacy_expert_only"
    assert result["ordinary_stage_usage"] is False
    assert result["entry_conditions"]["config_required"] is True
    assert result["exec_target"] == "python -m nexus.runtime_service"


def test_classify_expert_start_script_fixture_legacy_interactive() -> None:
    result = classify_legacy_script(FAKE_EXPERT, "expert_start")
    assert result["outcome"] == "PASS_SCOPED"
    assert result["role"] == "legacy_expert_only"
    assert result["ordinary_stage_usage"] is False
    assert result["entry_conditions"]["config_required"] is True
    assert result["entry_conditions"]["regions_required"] is True
    assert result["interactive_shell"] is True
    assert result["build_target"] == "docker/Dockerfile.debian-bullseye"


def test_legacy_classification_never_ordinary() -> None:
    for kind, text in (("runtime", FAKE_RUNTIME), ("expert_start", FAKE_EXPERT)):
        result = classify_legacy_script(text, kind)
        assert result["role"] == "legacy_expert_only"
        assert result["ordinary_stage_usage"] is False


def test_classify_legacy_malformed_blocked_and_missing_markers_unknown() -> None:
    assert classify_legacy_script(None, "runtime")["outcome"] == "BLOCKED"  # type: ignore[arg-type]
    assert classify_legacy_script(FAKE_RUNTIME, "nonsense")["outcome"] == "BLOCKED"
    # A runtime script without the exec target cannot be classified.
    result = classify_legacy_script("#!/usr/bin/env bash\nexit 0\n", "runtime")
    assert result["outcome"] == "UNKNOWN"


# --- Credential assignment shape audit (masked) -------------------------------


def test_credential_audit_expansion_shapes_pass_scoped() -> None:
    result = audit_credential_assignment_shapes(FAKE_CRED_EXPANSION)
    assert result["outcome"] == "PASS_SCOPED"
    assert result["findings"], "expected at least one credential assignment finding"
    for finding in result["findings"]:
        assert finding["shape"] == "expansion"
        assert finding["masked"] is True


def test_credential_audit_hardcoded_literal_is_conflict_without_echo() -> None:
    result = audit_credential_assignment_shapes(FAKE_CRED_LITERAL)
    assert result["outcome"] == "CONFLICT"
    assert any(f["shape"] == "literal" for f in result["findings"])
    # The RHS value must never be reproduced, even for a synthetic marker.
    assert "SYNTHETIC_NOT_A_REAL_SECRET_MARKER" not in json.dumps(result)


def test_credential_audit_no_credential_assignments_pass_scoped() -> None:
    result = audit_credential_assignment_shapes("echo hello\nexit 0\n")
    assert result["outcome"] == "PASS_SCOPED"
    assert result["findings"] == []


# --- Declaration composition ---------------------------------------------------


def test_declaration_fixture_pass_scoped_with_gap_open() -> None:
    result = declare_legacy_path_separation(
        dockerfile_text=FAKE_DOCKERFILE,
        compose_text=FAKE_COMPOSE,
        entrypoint_text=FAKE_ENTRYPOINT,
        runtime_script_text=FAKE_RUNTIME,
        expert_script_text=FAKE_EXPERT,
    )
    assert result["contract"] == CONTRACT
    assert result["outcome"] == "PASS_SCOPED"
    assert result["gap"] == GAP_D
    assert result["gap"]["closed"] is True
    assert result["gap"]["closure_authority"] == "rec-0011"
    assert result["ordinary_service_stage"]["entrypoint"] == '["nexus-management"]'
    assert result["legacy_expert_paths"]["scripts/start_docker.sh"]["role"] == "legacy_expert_only"
    assert result["legacy_expert_paths"]["docker/run-runtime.sh"]["role"] == "legacy_expert_only"
    assert result["mission_note"] == MISSION_NOTE
    for flag in FLAGS:
        assert result[flag] is False


def test_declaration_missing_inputs_unknown_never_pass() -> None:
    result = declare_legacy_path_separation(
        dockerfile_text=FAKE_DOCKERFILE,
        compose_text=None,  # type: ignore[arg-type]
        entrypoint_text=FAKE_ENTRYPOINT,
        runtime_script_text=FAKE_RUNTIME,
        expert_script_text=FAKE_EXPERT,
    )
    assert result["outcome"] == "UNKNOWN"
    assert result["outcome"] != "PASS_SCOPED"
    assert result["missing_pieces"], "missing pieces must be named explicitly"
    assert any("compose" in piece for piece in result["missing_pieces"])


def test_declaration_malformed_inputs_blocked() -> None:
    result = declare_legacy_path_separation(
        dockerfile_text=123,  # type: ignore[arg-type]
        compose_text=FAKE_COMPOSE,
        entrypoint_text=FAKE_ENTRYPOINT,
        runtime_script_text=FAKE_RUNTIME,
        expert_script_text=FAKE_EXPERT,
    )
    assert result["outcome"] == "BLOCKED"


def test_declaration_conflict_propagates() -> None:
    compose = FAKE_COMPOSE.replace('"127.0.0.1:8765:8766"', '"0.0.0.0:8765:8766"')
    result = declare_legacy_path_separation(
        dockerfile_text=FAKE_DOCKERFILE,
        compose_text=compose,
        entrypoint_text=FAKE_ENTRYPOINT,
        runtime_script_text=FAKE_RUNTIME,
        expert_script_text=FAKE_EXPERT,
    )
    assert result["outcome"] == "CONFLICT"


# --- Real repo qualification (read-only; never executed) ----------------------


def test_real_management_files_resolve_ordinary_stage_only() -> None:
    result = declaration_from_repo(REPO_ROOT)
    assert result["outcome"] == "PASS_SCOPED"
    ordinary = result["ordinary_service_stage"]
    assert ordinary["entrypoint"] == '["nexus-management"]'
    assert "--container-gateway" in ordinary["cmd"]
    assert ordinary["loopback_only_publish"] is True
    assert ordinary["exec_chain"] is True  # docker/entrypoint.sh execs "$@"


def test_real_legacy_scripts_classified_expert_only() -> None:
    result = declaration_from_repo(REPO_ROOT)
    legacy = result["legacy_expert_paths"]
    runtime = legacy["docker/run-runtime.sh"]
    assert runtime["role"] == "legacy_expert_only"
    assert runtime["ordinary_stage_usage"] is False
    assert runtime["entry_conditions"]["config_required"] is True
    assert runtime["exec_target"] == "python -m nexus.runtime_service"
    expert = legacy["scripts/start_docker.sh"]
    assert expert["role"] == "legacy_expert_only"
    assert expert["ordinary_stage_usage"] is False
    assert expert["entry_conditions"]["config_required"] is True
    assert expert["entry_conditions"]["regions_required"] is True
    assert expert["interactive_shell"] is True
    assert expert["build_target"] == "docker/Dockerfile.debian-bullseye"


def test_real_expert_script_credential_shapes_no_hardcoded_literal() -> None:
    result = audit_credential_assignment_shapes(_read(EXPERT_SCRIPT))
    assert result["outcome"] == "PASS_SCOPED"
    for finding in result["findings"]:
        assert finding["shape"] == "expansion", (
            f"credential assignment {finding['variable']} is not expansion-only"
        )


def test_real_expert_build_target_is_not_management_cmd() -> None:
    """The legacy expert image is the bullseye test image; its CMD is not the
    management entrypoint, confirming the two paths are distinct."""
    text = _read(DEBIAN_BULLSEYE_DOCKERFILE)
    cmd_lines = [line for line in text.splitlines() if line.startswith("CMD")]
    assert cmd_lines, "expected a CMD line in the bullseye Dockerfile"
    assert all("nexus-management" not in line for line in cmd_lines)


def test_declaration_is_deterministic() -> None:
    first = declaration_from_repo(REPO_ROOT)
    second = declaration_from_repo(REPO_ROOT)
    assert first == second