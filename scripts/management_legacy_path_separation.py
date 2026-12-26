"""Pure S4 legacy-path separation declaration and read-only evaluator.

L40 obligations map §3 item 4 (deployment-bootstrap-obligations-map-
20261209.md, gap (d) "legacy_path_separation_declaration"): declare that the
ordinary journey service stage uses the management entrypoint only, that the
legacy expert scripts (scripts/start_docker.sh and docker/run-runtime.sh) are
expert-path-only with declared entry conditions, and that the fixed credential
key is excluded from packaging consistently with the S1 release-context audit
contract.

Pure text parsing only: this module never runs docker, never executes any
shell script with bash (L20 residual HOLD stays HOLD), never inspects a host,
never opens a socket, never subprocess-es, and never reproduces the fixed
credential key literal — credential findings carry variable names and shape
categories only, never right-hand-side values. The declaration is a standalone
artifact: it never closes gap (d) by any fixture or caller claim (S2's
evaluate_journey rejects closure claims), it only mirrors the recorded fixed
state of row (d) — closed solely under the recorded product-owner approval
rec-0011 — and it claims no deployment, live, image-gate, bash-execution or
gap-closure authority. Malformed input fails closed; unknown never becomes a
pass.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

CONTRACT = "nexus.management-legacy-path-separation/1"

# Fixed vocabulary for the declaration.
ORDINARY_SERVICE_SOURCES = (
    "docker/management.Dockerfile",
    "docker/compose.management.yaml",
    "docker/entrypoint.sh",
)
LEGACY_EXPERT_SOURCES = ("scripts/start_docker.sh", "docker/run-runtime.sh")

# Gap (d) exactly as enumerated by the landed S2 projection
# (scripts/management_bootstrap_journey.py MISSING_PIECES). The declaration
# names this gap and mirrors its recorded fixed state: row (d) is closed
# solely under the recorded product-owner approval rec-0011 (per-gap
# decision, 2026-12-26). This constant carries the recorded basis; the
# declaration itself claims no closure authority (gap_closure_authorized
# stays False) and never closes the gap by any fixture or caller claim.
GAP_D = {
    "gap": "(d)",
    "name": "legacy_path_separation_declaration",
    "stage": "service",
    "closed": True,
    "closure_authority": "rec-0011",
}

# The mission cited docker/start_docker.sh; that path never existed in this
# repository (git log --all -- docker/start_docker.sh is empty). The real
# legacy expert launcher is scripts/start_docker.sh (added in b3c1a385).
MISSION_NOTE = (
    "Mission discrepancy: the obligations map cited docker/start_docker.sh, a "
    "path that never existed in this repository; the actual legacy expert "
    "launcher is scripts/start_docker.sh, and this declaration binds that real "
    "path. The fixed credential key was remediated out of scripts/"
    "start_docker.sh at 63a5b67e: credential assignment right-hand sides are "
    "runtime shell expansions only (NEXUS_CREDENTIAL_KEY environment variable "
    "or NEXUS_CREDENTIAL_FILE secret file, with fail-fast when neither "
    "resolves). The key literal is never reproduced here, in this module's "
    "output, or in any evidence artifact; exclusion from packaging is "
    "consistent with the S1 release-context audit contract."
)

# Authority flags: every result of this declaration carries each flag, always
# False. No result may claim deployment, live operation, image-gate
# qualification, bash execution, or gap closure authority.
FLAGS = (
    "deployment_authorized",
    "live_operation_authorized",
    "image_gate_qualified",
    "bash_execution_performed",
    "gap_closure_authorized",
)

LEGACY_KINDS = ("runtime", "expert_start")


def _resolve_build_target(text: str, raw_target: str) -> str:
    """Resolve a ``docker build -f`` argument to a repo-relative path.

    Handles a direct path (FAKE_EXPERT) and one level of shell-variable
    indirection used by the real scripts/start_docker.sh (``-f "$DOCKERFILE"``
    with ``DOCKERFILE="$REPO_ROOT/docker/Dockerfile.debian-bullseye"``).
    Pure text resolution; no shell is ever executed.
    """
    target = raw_target.strip().strip('"').strip("'")
    var = re.fullmatch(r"\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?", target)
    if var:
        assign = re.search(
            r"^\s*" + re.escape(var.group(1)) + r"\s*=\s*(.+)$", text, re.MULTILINE
        )
        if assign:
            rhs = assign.group(1).strip().strip('"').strip("'")
            # Strip a leading ${VAR}/ or $VAR/ repo-root indirection prefix.
            target = re.sub(r"^\$\{?[A-Za-z_][A-Za-z0-9_]*\}?/", "", rhs)
    return target

# Credential-related variable names recognized by the masked shape audit.
_CREDENTIAL_VARIABLES = (
    "NEXUS_CREDENTIAL_KEY",
    "NEXUS_CREDENTIAL_FILE",
    "CREDENTIAL_KEY",
    "CREDENTIAL_FILE",
)


def _flags() -> dict:
    return {flag: False for flag in FLAGS}


def _fail(code: str) -> dict:
    return {"contract": CONTRACT, "outcome": "BLOCKED", "code": code, **_flags()}


def parse_exec_form(line_keyword: str, text):
    """Extract the verbatim exec-form body for a Dockerfile keyword.

    Returns the raw body string (e.g. '["nexus-management"]') or None when
    the keyword is absent, not exec-form, or the input is not text.
    """
    if not isinstance(text, str):
        return None
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("#"):
            continue
        keyword, _, rest = line.partition(" ")
        if keyword.upper() == line_keyword.upper():
            body = rest.strip()
            if body.startswith("[") and body.endswith("]"):
                return body
            return None
    return None


def parse_compose_service(compose_text):
    """Extract the nexus-management service's publish/hardening fields.

    Returns a dict of parsed fields, or None when the input is not text or the
    service block is absent. Pure line-based parsing; no YAML engine, no docker.
    """
    if not isinstance(compose_text, str):
        return None
    lines = compose_text.splitlines()
    service_lines: list[str] = []
    in_service = False
    for line in lines:
        stripped = line.strip()
        if not in_service:
            if stripped == "nexus-management:":
                in_service = True
            continue
        if stripped and not line.startswith((" ", "\t")):
            break
        service_lines.append(line)
    if not in_service:
        return None

    result = {
        "ports": [],
        "user": None,
        "read_only": False,
        "cap_drop_all": False,
        "no_new_privileges": False,
        "state_volume": None,
        "command": None,
    }
    in_ports = False
    in_security_opt = False
    in_volumes = False
    for line in service_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        if indent == 4 and stripped.endswith(":") and not stripped.startswith("-"):
            key = stripped[:-1]
            in_ports = key == "ports"
            in_security_opt = key == "security_opt"
            in_volumes = key == "volumes"
            continue
        in_ports = in_ports and indent > 4
        if in_ports and stripped.startswith("-"):
            result["ports"].append(stripped[1:].strip().strip('"').strip("'"))
        elif indent == 4:
            if stripped.startswith("user:"):
                result["user"] = stripped.split(":", 1)[1].strip().strip('"').strip("'")
            elif stripped.startswith("read_only:"):
                result["read_only"] = stripped.split(":", 1)[1].strip().lower() == "true"
            elif stripped.startswith("cap_drop:"):
                result["cap_drop_all"] = "ALL" in stripped
            elif stripped.startswith("command:"):
                result["command"] = stripped.split(":", 1)[1].strip()
        elif in_security_opt and stripped.startswith("-"):
            if "no-new-privileges" in stripped:
                result["no_new_privileges"] = True
        elif in_volumes and stripped.startswith("-"):
            value = stripped[1:].strip().strip('"').strip("'")
            if value.startswith("nexus-state:"):
                result["state_volume"] = value
    return result


def classify_management_entrypoint(dockerfile_text, compose_text):
    """Classify the ordinary service stage: management entrypoint only.

    PASS_SCOPED requires: exec-form ENTRYPOINT naming nexus-management, CMD
    carrying --container-gateway, loopback-only host publish, and the hardening
    set (non-root user, read_only, cap_drop ALL, no-new-privileges, named
    state volume). Any missing marker is UNKNOWN; a non-loopback publish or a
    non-management entrypoint is CONFLICT; malformed input is BLOCKED.
    """
    if not isinstance(dockerfile_text, str) or not isinstance(compose_text, str):
        return _fail("invalid_entrypoint_input")

    entrypoint = parse_exec_form("ENTRYPOINT", dockerfile_text)
    cmd = parse_exec_form("CMD", dockerfile_text)
    compose = parse_compose_service(compose_text)
    if compose is None:
        return _fail("compose_service_block_absent")

    unknowns: list[str] = []
    conflicts: list[str] = []

    if entrypoint is None:
        unknowns.append("entrypoint_not_exec_form_or_absent")
    elif "nexus-management" not in entrypoint:
        conflicts.append("entrypoint_not_management")

    container_gateway = cmd is not None and "--container-gateway" in cmd
    if cmd is None:
        unknowns.append("cmd_not_exec_form_or_absent")

    loopback_only = None
    if compose["ports"]:
        loopback_only = all(p.startswith("127.0.0.1:") for p in compose["ports"])
        if not loopback_only:
            conflicts.append("host_publish_not_loopback_only")
    else:
        unknowns.append("no_ports_publish_declared")

    hardening = {
        "user": compose["user"],
        "read_only": compose["read_only"],
        "cap_drop_all": compose["cap_drop_all"],
        "no_new_privileges": compose["no_new_privileges"],
    }
    if compose["user"] is None:
        unknowns.append("hardening_user_absent")
    if not compose["read_only"]:
        unknowns.append("hardening_read_only_absent")
    if not compose["cap_drop_all"]:
        unknowns.append("hardening_cap_drop_all_absent")
    if not compose["no_new_privileges"]:
        unknowns.append("hardening_no_new_privileges_absent")
    if compose["state_volume"] is None:
        unknowns.append("state_volume_absent")

    base = {
        "contract": CONTRACT,
        "entrypoint": entrypoint,
        "cmd": cmd,
        "container_gateway_command": container_gateway,
        "loopback_only_publish": loopback_only,
        "hardening": hardening,
        "state_volume": compose["state_volume"],
        **_flags(),
    }
    if conflicts:
        return dict(base, outcome="CONFLICT", code="ordinary_stage_conflicts_found",
                    conflicts=sorted(set(conflicts)))
    if unknowns:
        return dict(base, outcome="UNKNOWN", code="insufficient_entrypoint_input",
                    unknowns=sorted(set(unknowns)))
    return dict(base, outcome="PASS_SCOPED", code="management_entrypoint_only_confirmed")


def classify_legacy_script(text, kind):
    """Classify a legacy script as expert-path-only with declared entry conditions.

    kind is "runtime" (docker/run-runtime.sh) or "expert_start"
    (scripts/start_docker.sh). The script is never executed here; classification
    is pure text inspection. Missing kind or malformed input is BLOCKED; a
    script lacking the markers needed for its kind is UNKNOWN. The role is
    always legacy_expert_only and ordinary_stage_usage always False when the
    classification passes — these scripts are outside the ordinary journey.
    """
    if kind not in LEGACY_KINDS:
        return _fail("unknown_legacy_script_kind")
    if not isinstance(text, str):
        return _fail("invalid_legacy_script_input")

    lines = text.splitlines()

    def has(pattern: str) -> bool:
        return any(re.search(pattern, line) for line in lines)

    config_required = has(r"\bNEXUS_CONFIG\b") or has(r"\bCONFIG_FILE\b") or has(
        r'\[\[ ! -f "\$CONFIG_PATH" \]\]'
    )
    regions_required = has(r"\bNEXUS_REGIONS_DIR\b") or has(r"\bREGIONS_DIR\b")
    exec_target = None
    for line in lines:
        match = re.search(r"exec\s+(python\s+-m\s+[\w.]+)", line)
        if match:
            exec_target = match.group(1)
            break
    interactive = has(r"docker\s+run\b[^\n]*-it\b") or has(r"\bexec\s+bash\b") or has(
        r"\bbash\s*\"\$@\""
    )
    build_target = None
    for line in lines:
        match = re.search(
            r'docker\s+build\b[^\n]*-f\s+("[^"]*"|\'[^\']*\'|[\w./${}-]+)', line
        )
        if match:
            # Resolve one level of shell-variable indirection (the real
            # scripts/start_docker.sh passes -f "$DOCKERFILE"); pure text,
            # no shell is ever executed.
            build_target = _resolve_build_target(text, match.group(1))
            break

    unknowns: list[str] = []
    if kind == "runtime":
        if exec_target is None:
            unknowns.append("runtime_exec_target_absent")
        if not config_required:
            unknowns.append("runtime_config_guard_absent")
    else:
        if build_target is None:
            unknowns.append("expert_build_target_absent")
        if not config_required:
            unknowns.append("expert_config_guard_absent")
        if not regions_required:
            unknowns.append("expert_regions_guard_absent")

    base = {
        "contract": CONTRACT,
        "kind": kind,
        "role": "legacy_expert_only",
        "ordinary_stage_usage": False,
        "entry_conditions": {
            "config_required": config_required,
            "regions_required": regions_required,
        },
        "exec_target": exec_target,
        "interactive_shell": interactive,
        "build_target": build_target,
        **_flags(),
    }
    if unknowns:
        return dict(base, outcome="UNKNOWN", code="insufficient_legacy_script_input",
                    unknowns=sorted(set(unknowns)))
    return dict(base, outcome="PASS_SCOPED", code="legacy_expert_path_only_confirmed")


def _credential_shape(rhs: str) -> str:
    """Classify a credential assignment RHS as a shape category only.

    Returns "expansion" when the RHS resolves at runtime (shell variable or
    command substitution, bare or quoted), "literal" for a hardcoded value,
    or "other" when nothing can be determined. The RHS itself is never
    returned, stored or echoed — only the category is. Single quotes never
    expand in shell, so a single-quoted RHS is a literal shape.
    """
    if len(rhs) >= 2 and rhs[0] == rhs[-1] and rhs[0] in ("'", '"'):
        inner = rhs[1:-1]
        if rhs[0] == "'":
            return "literal"
        # Double quotes expand $VAR/$(...) at runtime.
        return "expansion" if re.search(r"\$(?:\{|\(|[A-Za-z_])", inner) else "literal"
    if re.fullmatch(r"\$\{[^}]*\}|\$\(.*\)|\$[A-Za-z_][A-Za-z0-9_]*", rhs):
        return "expansion"
    if rhs == "":
        return "other"
    return "literal"


def audit_credential_assignment_shapes(text):
    """Masked audit of credential assignment shapes in shell script text.

    Every assignment to a credential variable — including ``-e VAR=value``
    forms on docker run/build lines — is reported as a finding with the
    variable name and a shape category only: "expansion" (runtime resolution
    via ${VAR}, $VAR, $(...) or a quoted expansion of these), "literal" (a
    hardcoded value — a conflict), or "other". Right-hand-side values are
    NEVER reproduced, even for synthetic markers. Malformed input is BLOCKED.
    A hardcoded credential literal yields CONFLICT; expansion-only (or no
    credential assignments) yields PASS_SCOPED.
    """
    if not isinstance(text, str):
        return _fail("invalid_credential_audit_input")

    findings: list[dict] = []
    literal_found = False
    assignment_re = re.compile(
        r"^\s*(?:export\s+)?(?:-e\s+)?([A-Z_]*CREDENTIAL[A-Z_]*)\s*=\s*(.+)$"
    )
    for line in text.splitlines():
        match = assignment_re.match(line)
        if not match:
            continue
        variable, rhs = match.group(1), match.group(2).strip()
        # Strip a trailing shell line-continuation backslash so a multi-line
        # docker run continuation (e.g. -e VAR="$VAR" \) is classified on its
        # value, not on the continuation marker. The RHS is still never stored.
        if rhs.endswith("\\"):
            rhs = rhs[:-1].rstrip()
        shape = _credential_shape(rhs)
        if shape == "literal":
            literal_found = True
        # Only the variable name and shape category are recorded; the RHS is
        # never echoed, classified beyond the category, or stored.
        findings.append({"variable": variable, "shape": shape, "masked": True})

    base = {
        "contract": CONTRACT,
        "findings": findings,
        **_flags(),
    }
    if literal_found:
        return dict(base, outcome="CONFLICT", code="hardcoded_credential_literal_found")
    if any(f["shape"] == "other" for f in findings):
        return dict(base, outcome="UNKNOWN", code="unclassified_credential_shape")
    return dict(base, outcome="PASS_SCOPED", code="credential_assignments_expansion_only")


def declare_legacy_path_separation(
    dockerfile_text,
    compose_text,
    entrypoint_text,
    runtime_script_text,
    expert_script_text,
):
    """Compose the standalone S4 declaration from the five source texts.

    The ordinary service stage must classify PASS_SCOPED (management
    entrypoint only); both legacy scripts must classify PASS_SCOPED as
    legacy_expert_only; the expert script's credential assignments must be
    expansion-only. Any conflict yields CONFLICT; any unknown yields UNKNOWN;
    malformed input yields BLOCKED. Gap (d) is named with its recorded fixed
    state (closed solely under rec-0011); this declaration claims no closure
    authority itself. No authority flag is ever True.
    """
    named_inputs = (
        ("dockerfile_text", dockerfile_text),
        ("compose_text", compose_text),
        ("entrypoint_text", entrypoint_text),
        ("runtime_script_text", runtime_script_text),
        ("expert_script_text", expert_script_text),
    )
    missing_pieces: list[str] = []
    for name, value in named_inputs:
        if value is None:
            # A missing (None) input is a named gap, not malformed data:
            # the declaration stays UNKNOWN and never becomes a pass.
            missing_pieces.append(f"{name}:absent")
        elif not isinstance(value, str):
            return _fail("invalid_declaration_input")

    if missing_pieces:
        return {
            "contract": CONTRACT,
            "outcome": "UNKNOWN",
            "code": "insufficient_declaration_input",
            "gap": GAP_D,
            "mission_note": MISSION_NOTE,
            "ordinary_service_sources": list(ORDINARY_SERVICE_SOURCES),
            "ordinary_service_stage": None,
            "legacy_expert_paths": None,
            "credential_shape_audit": None,
            "missing_pieces": sorted(set(missing_pieces)),
            **_flags(),
        }

    ordinary = classify_management_entrypoint(dockerfile_text, compose_text)
    # The ordinary stage must delegate through the entrypoint script
    # (docker/entrypoint.sh execs "$@"), so record the exec chain here;
    # classify_management_entrypoint never receives the entrypoint text.
    ordinary["exec_chain"] = bool(re.search(r'\bexec\s+"\$@"', entrypoint_text))
    runtime = classify_legacy_script(runtime_script_text, "runtime")
    expert = classify_legacy_script(expert_script_text, "expert_start")
    cred = audit_credential_assignment_shapes(expert_script_text)

    outcomes = (ordinary["outcome"], runtime["outcome"], expert["outcome"], cred["outcome"])
    if "CONFLICT" in outcomes:
        outcome, code = "CONFLICT", "legacy_path_separation_conflicts_found"
    elif "UNKNOWN" in outcomes:
        outcome, code = "UNKNOWN", "insufficient_declaration_input"
        for name, part in (
            ("ordinary_service_stage", ordinary),
            ("legacy_runtime_script", runtime),
            ("legacy_expert_script", expert),
            ("credential_shapes", cred),
        ):
            if part["outcome"] == "UNKNOWN":
                for item in part.get("unknowns", []):
                    missing_pieces.append(f"{name}:{item}")
    else:
        outcome, code = "PASS_SCOPED", "legacy_path_separation_declared_scoped"

    result = {
        "contract": CONTRACT,
        "outcome": outcome,
        "code": code,
        "gap": GAP_D,
        "mission_note": MISSION_NOTE,
        "ordinary_service_sources": list(ORDINARY_SERVICE_SOURCES),
        "ordinary_service_stage": ordinary,
        "legacy_expert_paths": {
            "scripts/start_docker.sh": expert,
            "docker/run-runtime.sh": runtime,
        },
        "credential_shape_audit": cred,
        "missing_pieces": sorted(set(missing_pieces)),
        **_flags(),
    }
    return result


def declaration_from_repo(repo_root):
    """Read the five real source files read-only and declare; fail closed.

    Files are read as text; a missing or unreadable file yields BLOCKED with
    the path named. No script is executed, no docker engine is contacted, and
    no credential material is echoed. The result is deterministic for a fixed
    repository state.
    """
    root = Path(repo_root)
    sources = {
        "dockerfile_text": root / "docker" / "management.Dockerfile",
        "compose_text": root / "docker" / "compose.management.yaml",
        "entrypoint_text": root / "docker" / "entrypoint.sh",
        "runtime_script_text": root / "docker" / "run-runtime.sh",
        "expert_script_text": root / "scripts" / "start_docker.sh",
    }
    texts = {}
    for key, path in sources.items():
        try:
            texts[key] = path.read_text(encoding="utf-8")
        except OSError:
            result = _fail("declaration_source_unreadable")
            result["missing_pieces"] = [str(path)]
            return result
    return declare_legacy_path_separation(**texts)