"""Frozen oracle: scripts/start_docker.sh credential-key remediation (2026-12-09).

Structural/text-only assertions on the shell script. These tests run in-process
only: the repo's scripts/safe_pytest.py harness blocks subprocess.Popen, so no
bash/docker execution and no subprocesses are attempted here. The literal
hardcoded credential value is intentionally never reproduced in this file; it
is referenced only as "the hardcoded value at line 39" of the pre-fix script.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "start_docker.sh"


def _text() -> str:
    return SCRIPT.read_text(encoding="utf-8")


def test_shebang_and_strict_mode_retained() -> None:
    text = _text()
    first_line = text.splitlines()[0]
    assert first_line.startswith("#!"), "script must keep a shebang line"
    assert "bash" in first_line
    assert "set -euo pipefail" in text, "strict mode must be retained"


def test_no_inline_literal_credential_key_value() -> None:
    text = _text()
    # No quoted literal assigned/inline for NEXUS_CREDENTIAL_KEY whose value
    # does not begin with a shell variable expansion ($ or ${...).
    assert not re.search(r'NEXUS_CREDENTIAL_KEY\s*=\s*"(?!\$)[^"]*"', text), (
        "NEXUS_CREDENTIAL_KEY must not be set to an inline quoted literal"
    )
    # No unquoted long literal (base64-like) bound to NEXUS_CREDENTIAL_KEY.
    assert not re.search(r"NEXUS_CREDENTIAL_KEY\s*=\s*[A-Za-z0-9+/]{16,}={0,2}", text), (
        "NEXUS_CREDENTIAL_KEY must not be set to an unquoted literal"
    )
    # Defence in depth: no long base64-like literal anywhere in the script.
    assert not re.search(r"[A-Za-z0-9+/]{32,}={0,2}", text), (
        "script must not contain long base64-like literals"
    )


def test_credential_resolved_at_runtime_with_secret_file_option() -> None:
    text = _text()
    assert "NEXUS_CREDENTIAL_KEY" in text
    assert "NEXUS_CREDENTIAL_FILE" in text, (
        "operator-supplied secret file option (NEXUS_CREDENTIAL_FILE) must exist"
    )
    # Both resolution sources are referenced in a conditional/test form.
    assert re.search(r"NEXUS_CREDENTIAL_KEY:-", text) or re.search(
        r"\$\{NEXUS_CREDENTIAL_KEY\}", text
    ), "environment variable must be read with a safe unset-default guard"
    assert re.search(r"\$\{?NEXUS_CREDENTIAL_FILE\}?", text), (
        "secret-file path must be read from the environment"
    )


def test_fail_fast_before_any_docker_action() -> None:
    text = _text()
    # A non-zero exit path with an operator instruction on stderr exists.
    assert re.search(r"exit\s+[1-9]", text), "fail-fast non-zero exit must be present"
    assert ">&2" in text, "operator instruction must go to stderr"
    # The instruction names the credential inputs for the operator.
    instruction_lines = [
        line for line in text.splitlines() if ">&2" in line
    ]
    joined = "\n".join(instruction_lines)
    assert "NEXUS_CREDENTIAL_KEY" in joined or "NEXUS_CREDENTIAL_FILE" in joined, (
        "stderr instruction must name the credential resolution inputs"
    )
    # Resolution precedes every docker action (build and run).
    resolution_index = text.index("NEXUS_CREDENTIAL_FILE")
    for action in ("docker build", "docker run"):
        assert action in text, f"expected preserved docker action: {action}"
        assert resolution_index < text.index(action), (
            f"credential resolution must occur before '{action}'"
        )


def test_docker_invocation_passes_key_via_env_var() -> None:
    text = _text()
    assert re.search(r'-e\s+NEXUS_CREDENTIAL_KEY="\$\{?[A-Za-z_]', text), (
        "docker run must pass the resolved key via -e NEXUS_CREDENTIAL_KEY "
        "with a shell variable expansion, never a new literal"
    )


def test_other_script_behavior_preserved() -> None:
    text = _text()
    preserved = [
        'IMAGE_NAME="nexus-tests-bullseye"',
        'DOCKERFILE="$REPO_ROOT/docker/Dockerfile.debian-bullseye"',
        'docker build -f "$DOCKERFILE" -t "$IMAGE_NAME" "$REPO_ROOT"',
        'CONFIG_FILE="$REPO_ROOT/nexus_config.json"',
        'REGIONS_DIR="$REPO_ROOT/regions"',
        "--cap-add=NET_ADMIN",
        "--device /dev/net/tun",
        '-v "$REPO_ROOT":/workspace',
        '-v "$CONFIG_FILE":/etc/nexus/config.json:ro',
        '-v "$REGIONS_DIR":/data/regions:ro',
        "-e NEXUS_CONFIG=/etc/nexus/config.json",
        "-e NEXUS_REGIONS_DIR=/data/regions",
        "-e NEXUS_LOG_DIR=/var/log/nexus",
        "-p 8080:8080",
        "-p 8081:8081",
        "-p 8082:8082",
        "-p 8083:8083",
        "-p 8084:8084",
        "-p 8085:8085",
        "-p 9102:9102",
        'docker run --rm -it',
        '"$IMAGE_NAME"',
        "bash",
    ]
    for fragment in preserved:
        assert fragment in text, f"preserved behavior fragment missing: {fragment}"


def test_quotes_balanced() -> None:
    for number, line in enumerate(_text().splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        assert line.count('"') % 2 == 0, f"unbalanced double quotes on line {number}"
