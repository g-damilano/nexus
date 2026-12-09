"""Frozen oracle: deployment-specification source gaps (BUILD L15, 2026-12-09).

Structural/text-only assertions on docker/Dockerfile.debian and docker/run-runtime.sh.
Like tests/test_start_docker_credential.py, these tests run in-process only: the repo's
scripts/safe_pytest.py harness blocks subprocess.Popen, os.system and os.posix_spawn, so
no bash/docker execution and no subprocesses are attempted here. The shell script is
therefore verified by structural parsing of its text, not by running it; this limitation
is disclosed in the unit receipt (docs/web-control-centre/docker-source-gaps-20261209.md).

Gap (1) — Dockerfile.debian defaulted to pytest. Spec implication: separate the
development/test image from a release image whose default entry point starts the
management application. Frozen oracle: the image CMD must start the nexus-management
console script; pytest stays reachable only via an explicit command override.
Gap (2) — run-runtime.sh exits when the configured JSON or requested regions directory
is absent. Spec implication: clean-volume initialization cannot use this path unchanged;
keep its legacy behavior where required. Frozen oracle: the fail-closed exits, the exact
diagnostics, the environment exports and the runtime-service exec are preserved verbatim.
"""
from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCKERFILE = REPO_ROOT / "docker" / "Dockerfile.debian"
RUN_SCRIPT = REPO_ROOT / "docker" / "run-runtime.sh"


def _dockerfile_text() -> str:
    return DOCKERFILE.read_text(encoding="utf-8")


def _run_script_text() -> str:
    return RUN_SCRIPT.read_text(encoding="utf-8")


def _exec_form(lines: list[str], keyword: str) -> str:
    """Return the argument body of the last exec-form ENTRYPOINT/CMD instruction."""
    matches = [ln.strip() for ln in lines if ln.strip().startswith(keyword + " [")]
    assert matches, f"no exec-form {keyword} instruction found"
    body = matches[-1][len(keyword):].strip()
    assert body.startswith("[") and body.endswith("]"), f"{keyword} must be exec-form: {body}"
    return body[1:-1].strip()


# --- Gap (1): Dockerfile.debian default entry point ------------------------------


def test_dockerfile_default_cmd_starts_management_application() -> None:
    """The image default must start the management application, not pytest.

    docker/entrypoint.sh execs "$@" inside the venv, so the CMD argument list must be
    a console script from pyproject [project.scripts]. nexus-management binds loopback
    8765 and works in this root image; the --container-gateway relay is rejected here
    because container_transport.require_container() requires a non-root Linux container,
    so that variant stays with the dedicated non-root management.Dockerfile.
    """
    lines = _dockerfile_text().splitlines()
    cmd_args = _exec_form(lines, "CMD")
    assert cmd_args != '"pytest", "-q"', "image default must not be pytest (spec gap 1)"
    assert "pytest" not in cmd_args, "pytest must not remain the image default"
    first_token = cmd_args.split(",")[0].strip()
    assert first_token == '"nexus-management"', (
        f"CMD must start the management application via the nexus-management console "
        f"script (got: {cmd_args})"
    )


def test_dockerfile_entrypoint_preserved() -> None:
    """The container entrypoint instruction must survive the gap-1 fix verbatim."""
    lines = _dockerfile_text().splitlines()
    entrypoint = _exec_form(lines, "ENTRYPOINT")
    assert entrypoint == '"/usr/local/bin/nexus-container-entrypoint"', (
        "container entrypoint must be preserved verbatim"
    )


def test_dockerfile_build_knowledge_preserved() -> None:
    """Every other instruction survives the gap-1 fix (spec: reuse build knowledge)."""
    text = _dockerfile_text()
    required = [
        "FROM debian:bookworm-slim",
        "openvpn",
        "RUN python3 -m venv /opt/nexus-venv",
        'ENV PATH="/opt/nexus-venv/bin:${PATH}"',
        "COPY requirements.txt pyproject.toml /workspace/",
        "RUN pip install --no-cache-dir -r requirements.txt",
        "COPY . /workspace",
        "RUN pip install --no-cache-dir '.[test]'",
        'RUN python -c "import nexus"',
        "tr -d '\\r' < docker/entrypoint.sh > /usr/local/bin/nexus-container-entrypoint",
        "install -m 755 docker/run-runtime.sh /usr/local/bin/nexus-run-runtime",
    ]
    for fragment in required:
        assert fragment in text, f"required instruction lost: {fragment}"


def test_dockerfile_keeps_pytest_reachable_via_test_extra() -> None:
    """pytest stays reachable by explicit command override: the test extra is installed."""
    text = _dockerfile_text()
    assert "RUN pip install --no-cache-dir '.[test]'" in text, (
        "test extra installation must be preserved so 'docker run <image> pytest' works"
    )


# --- Gap (2): run-runtime.sh fail-closed legacy behavior -------------------------


def test_run_script_shebang_and_strict_mode() -> None:
    text = _run_script_text()
    first_line = text.splitlines()[0]
    assert first_line == "#!/usr/bin/env bash", "shebang must be retained verbatim"
    assert "set -euo pipefail" in text, "strict mode must be retained"


def test_run_script_resolves_config_path_contract() -> None:
    text = _run_script_text()
    assert 'CONFIG_PATH="${NEXUS_CONFIG:-/etc/nexus/config.json}"' in text, (
        "config path resolution contract must be preserved"
    )


def test_run_script_fails_closed_when_config_absent() -> None:
    """Spec gap 2: the configured-JSON absence exit is legacy behavior to keep."""
    text = _run_script_text()
    assert 'if [[ ! -f "$CONFIG_PATH" ]]; then' in text, (
        "config-absent guard must be preserved"
    )
    assert "printf '[nexus-run-runtime] Configuration file not found: %s\\n' \"$CONFIG_PATH\" >&2" in text, (
        "diagnostic for absent config must be preserved verbatim"
    )
    assert "exit 1" in text, "absent-config path must exit nonzero"


def test_run_script_fails_closed_when_regions_dir_absent() -> None:
    """Spec gap 2: the requested-regions absence exit is legacy behavior to keep."""
    text = _run_script_text()
    assert 'REGIONS_PATH="${NEXUS_REGIONS_DIR:-}"' in text, (
        "regions path resolution contract must be preserved"
    )
    assert 'if [[ -n "$REGIONS_PATH" ]]; then' in text, (
        "regions check applies only when a regions directory is requested"
    )
    assert 'if [[ ! -d "$REGIONS_PATH" ]]; then' in text, (
        "regions-dir guard must be preserved"
    )
    assert "printf '[nexus-run-runtime] Regions directory not found: %s\\n' \"$REGIONS_PATH\" >&2" in text, (
        "diagnostic for absent regions directory must be preserved verbatim"
    )


def test_run_script_exports_and_runtime_exec_preserved() -> None:
    """Legacy runtime boot path must be unchanged (spec: keep legacy behavior)."""
    text = _run_script_text()
    assert 'LOG_DIR="${NEXUS_LOG_DIR:-/var/log/nexus}"' in text, (
        "log directory resolution contract must be preserved"
    )
    assert 'mkdir -p "$LOG_DIR"' in text, "writable log directory creation must be preserved"
    assert 'export NEXUS_CONFIG_PATH="$CONFIG_PATH"' in text, (
        "config export must be preserved"
    )
    assert 'export NEXUS_LOG_DIR="$LOG_DIR"' in text, "log export must be preserved"
    assert 'exec python -m nexus.runtime_service "$CONFIG_PATH"' in text, (
        "runtime service exec must be preserved verbatim"
    )


def test_run_script_bytes_are_lf_for_image_install() -> None:
    """The image installs this script via 'install -m 755' without tr -d '\\r',
    so the file must stay LF or the installed script would not execute."""
    raw = RUN_SCRIPT.read_bytes()
    assert b"\r" not in raw, "run-runtime.sh must stay LF so the image copy executes"
    text = _dockerfile_text()
    assert "install -m 755 docker/run-runtime.sh /usr/local/bin/nexus-run-runtime" in text
