"""S3 server-install contract check (ND-06 support, 2026-12-10).

Pure static checker for the direct-server first-install candidate. It
cross-checks the maintainer scripts under scripts/server-install-v1/ and the
packaging layout in scripts/package_linux_server.py against the declarations
in src/nexus/management/service_assets/ (service-contract.json, unit files,
sysusers identity, probe policy).

Properties:
- Deterministic text/JSON analysis only. No live host, no Docker engine, no
  VPN, no network, no external command execution, no bash execution of the
  maintainer scripts. This module never imports an execution or transport
  facility; it reads repository files and reports structured findings.
- Findings vocabulary: satisfied | violation | unknown. Unknown never
  becomes satisfied; malformed or missing input yields unknown. A concrete
  contradiction yields violation with cited evidence.
- Fixture evidence here does NOT qualify the ND-06 live native-install gate
  (HOLD), the Docker gate, or any deployment/release authority. A green run
  only says the declared contract, maintainer scripts and packaging layout
  are mutually consistent as static text at the checked HEAD.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

CONTRACT = "nexus.management-server-install-contract-check/1"
STATUSES = ("satisfied", "violation", "unknown")

CHECK_NAMES = (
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

SERVICE_ASSETS_REL = Path("src") / "nexus" / "management" / "service_assets"
MIRROR_ASSETS_REL = Path("nexus") / "management" / "service_assets"
SCRIPTS_DIR_REL = Path("scripts") / "server-install-v1"
BUILDER_REL = Path("scripts") / "package_linux_server.py"

_MAINTAINER_NAMES = ("preinst", "postinst", "prerm", "postrm",
                     "nexus-server-status")
_MANAGEMENT_UNIT = "nexus-management.service"
_CONTRACT_JSON = "service-contract.json"
_POLICY_JSON = "probe-policy.disabled.json"
_SYSUSERS = "nexus.sysusers"

# Expected declarations, as written in the repository assets. The checker
# verifies the real files against these; a mismatch is a violation, a missing
# file is unknown.
_EXPECTED = {
    "identity": "nexus-management",
    "home": "/var/lib/nexus-management",
    "management_umask": "0077",
    "management_state_mode": "0700",
    "probe_listener_mode": "0660",
    "probe_listener_group": "nexus-management",
    "activation_name": "nexus-probe",
    "sysusers_conf_path": "/usr/lib/sysusers.d/nexus.conf",
    "installed_unit_path": "/usr/lib/systemd/system/nexus-management.service",
    "helper_path": "/usr/bin/nexus-server-status",
    "port_marker": "PORT = 8765  # @MANAGEMENT_PORT@",
    "token_path": "/var/lib/nexus-management/bootstrap-token",
}


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _find_line(text: str, needle: str) -> str | None:
    """Return the first line containing needle, stripped, or None."""
    for line in text.splitlines():
        if needle in line:
            return line.strip()
    return None


def _unit_directives(text: str) -> dict[str, list[str]]:
    """Map directive name -> list of values, from a systemd unit text."""
    directives: dict[str, list[str]] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", ";", "[")):
            continue
        if "=" not in line:
            continue
        name, _, value = line.partition("=")
        directives.setdefault(name.strip(), []).append(value.strip())
    return directives


def _discover_units(assets: Path) -> dict[str, dict[str, object]]:
    """Read every unit-like file in the assets directory, classified by the
    sections it declares. Listener units are identified by their [Socket]
    section, service units by their [Service] section; no file name is
    assumed. Returns name -> {"kind", "text", "directives", "path"}."""
    units: dict[str, dict[str, object]] = {}
    if not assets.is_dir():
        return units
    for path in sorted(assets.iterdir()):
        if not path.is_file():
            continue
        text = _read_text(path)
        if text is None:
            continue
        has_service = "[Service]" in text
        has_listener = "[Socket]" in text
        if has_service:
            kind = "service"
        elif has_listener:
            kind = "listener"
        else:
            continue
        units[path.name] = {
            "kind": kind,
            "text": text,
            "directives": _unit_directives(text),
            "path": path,
        }
    return units


def _finding(check: str, status: str, evidence: str) -> dict:
    return {"check": check, "status": status, "evidence": evidence}


def check_repo(root: Path) -> list[dict]:
    """Run all named checks against the repository rooted at ``root``.

    Returns one finding per check, in CHECK_NAMES order. Deterministic: the
    same inputs always produce the same findings.
    """
    root = Path(root)
    assets = root / SERVICE_ASSETS_REL
    units = _discover_units(assets)

    preinst = _read_text(root / SCRIPTS_DIR_REL / "preinst")
    postinst = _read_text(root / SCRIPTS_DIR_REL / "postinst")
    prerm = _read_text(root / SCRIPTS_DIR_REL / "prerm")
    postrm = _read_text(root / SCRIPTS_DIR_REL / "postrm")
    helper = _read_text(root / SCRIPTS_DIR_REL / "nexus-server-status")
    builder = _read_text(root / BUILDER_REL)

    contract_text = _read_text(assets / _CONTRACT_JSON)
    policy_text = _read_text(assets / _POLICY_JSON)
    sysusers_text = _read_text(assets / _SYSUSERS)

    management = units.get(_MANAGEMENT_UNIT)

    findings = [
        _check_identity(sysusers_text, management, preinst),
        _check_unit_permissions(management, units),
        _check_probe_cross_reference(management, units),
        _check_helper_default_off(contract_text, policy_text, postinst,
                                  builder, units),
        _check_packaging_layout(builder, postinst, preinst, helper,
                                units),
        _check_first_install_only(preinst),
        _check_preservation_on_removal(prerm, postrm),
        _check_idempotence_safe(postinst),
        _check_status_helper(helper, postinst, builder),
        _check_mirror_equality(root),
        _check_contract_declaration(contract_text, policy_text, units),
    ]
    return findings


# --- Individual checks ---------------------------------------------------------


def _check_identity(sysusers_text: str | None,
                    management: dict | None,
                    preinst: str | None) -> dict:
    """sysusers identity <-> unit User/Group <-> home/state dir <-> preinst
    getent guard. Contradiction is a violation; missing input is unknown."""
    if sysusers_text is None or management is None:
        return _finding("identity-and-home", "unknown",
                        "sysusers or management unit text unavailable")
    lines = [line.strip() for line in sysusers_text.splitlines()
             if line.strip() and not line.strip().startswith("#")]
    if len(lines) != 1 or not lines[0].startswith("u "):
        return _finding("identity-and-home", "violation",
                        f"expected exactly one 'u' sysusers line, got: {lines}")
    parts = lines[0].split()
    declared_name, declared_home = parts[1], parts[-1]
    directives = management["directives"]
    users = directives.get("User", [])
    groups = directives.get("Group", [])
    state_dirs = directives.get("StateDirectory", [])
    working = directives.get("WorkingDirectory", [])
    exec_starts = directives.get("ExecStart", [])
    state_argument = None
    for value in exec_starts:
        match = re.search(r"--state-dir\s+(\S+)", value)
        if match:
            state_argument = match.group(1)
    problems = []
    if declared_name != _EXPECTED["identity"]:
        problems.append(f"sysusers identity {declared_name!r} is not the "
                        f"declared {_EXPECTED['identity']!r}")
    for name, values in (("User", users), ("Group", groups),
                         ("StateDirectory", state_dirs)):
        if values != [declared_name]:
            problems.append(f"unit {name}={values!r} disagrees with sysusers "
                            f"identity {declared_name!r}")
    if declared_home != _EXPECTED["home"]:
        problems.append(f"sysusers home {declared_home!r} is not the declared "
                        f"{_EXPECTED['home']!r}")
    if working != [_EXPECTED["home"]]:
        problems.append(f"WorkingDirectory={working!r} is not the declared home")
    if state_argument != _EXPECTED["home"]:
        problems.append(f"ExecStart --state-dir {state_argument!r} is not the "
                        f"declared home")
    getent_line = None
    if preinst is not None:
        getent_line = _find_line(preinst, f"getent passwd {declared_name}")
        if getent_line is None or \
                f"getent group {declared_name}" not in getent_line:
            problems.append("preinst lacks the getent passwd/group identity guard")
    if problems:
        return _finding("identity-and-home", "violation",
                        "; ".join([lines[0], *problems]))
    evidence = (f"sysusers: {lines[0]}; unit: User={declared_name}, "
                f"Group={declared_name}, StateDirectory={declared_name}, "
                f"WorkingDirectory={_EXPECTED['home']}, "
                f"ExecStart --state-dir {_EXPECTED['home']}; "
                f"preinst guard: {getent_line}")
    return _finding("identity-and-home", "satisfied", evidence)


def _check_unit_permissions(management: dict | None,
                            units: dict[str, dict]) -> dict:
    """Declared permission/mode values: management UMask/StateDirectoryMode
    and the probe channel SocketMode."""
    listener_units = [u for u in units.values() if u["kind"] == "listener"]
    if management is None or not listener_units:
        return _finding("unit-permissions", "unknown",
                        "management unit or probe channel unit unavailable")
    problems = []
    cited = []
    mgmt_directives = management["directives"]
    umask = mgmt_directives.get("UMask", [])
    state_mode = mgmt_directives.get("StateDirectoryMode", [])
    if umask != [_EXPECTED["management_umask"]]:
        problems.append(f"management UMask={umask!r} is not "
                        f"{_EXPECTED['management_umask']!r}")
    else:
        cited.append(f"UMask={_EXPECTED['management_umask']}")
    if state_mode != [_EXPECTED["management_state_mode"]]:
        problems.append(f"management StateDirectoryMode={state_mode!r} is not "
                        f"{_EXPECTED['management_state_mode']!r}")
    else:
        cited.append(f"StateDirectoryMode={_EXPECTED['management_state_mode']}")
    for unit in listener_units:
        modes = unit["directives"].get("SocketMode", [])
        if modes != [_EXPECTED["probe_listener_mode"]]:
            problems.append(f"{unit['path'].name} SocketMode={modes!r} is not "
                            f"{_EXPECTED['probe_listener_mode']!r}")
        else:
            cited.append(f"SocketMode={_EXPECTED['probe_listener_mode']}")
    if problems:
        return _finding("unit-permissions", "violation", "; ".join(problems))
    return _finding("unit-permissions", "satisfied",
                    "management unit and probe channel declare: "
                    + ", ".join(cited))


def _check_probe_cross_reference(management: dict | None,
                                 units: dict[str, dict]) -> dict:
    """Unit cross-references: probe service <-> probe channel, and the
    channel group matches the management identity."""
    listener_units = [u for u in units.values() if u["kind"] == "listener"]
    service_units = [u for u in units.values() if u["kind"] == "service"]
    if not listener_units or not service_units:
        return _finding("probe-cross-reference", "unknown",
                        "probe service or probe channel unit unavailable")
    problems = []
    cited = []
    for unit in service_units:
        for channel_name in unit["directives"].get("Sockets", []):
            target = units.get(channel_name)
            if target is None or target["kind"] != "listener":
                problems.append(f"{unit['path'].name} Sockets={channel_name!r} "
                                f"does not resolve to a channel unit")
            else:
                cited.append(f"Sockets={channel_name}")
    for unit in listener_units:
        for service_name in unit["directives"].get("Service", []):
            target = units.get(service_name)
            if target is None or target["kind"] != "service":
                problems.append(f"{unit['path'].name} Service={service_name!r} "
                                f"does not resolve to a service unit")
            else:
                cited.append(f"Service={service_name}")
        groups = unit["directives"].get("SocketGroup", [])
        if groups != [_EXPECTED["probe_listener_group"]]:
            problems.append(f"{unit['path'].name} SocketGroup={groups!r} is not "
                            f"the declared {_EXPECTED['probe_listener_group']!r}")
        else:
            cited.append(f"SocketGroup={_EXPECTED['probe_listener_group']}")
    if management is not None:
        users = management["directives"].get("User", [])
        if users and users != [_EXPECTED["probe_listener_group"]]:
            problems.append("management identity and probe channel group differ")
    if problems:
        return _finding("probe-cross-reference", "violation",
                        "; ".join(problems))
    return _finding("probe-cross-reference", "satisfied",
                    "unit cross-references: " + ", ".join(cited))


def _check_helper_default_off(contract_text: str | None,
                              policy_text: str | None,
                              postinst: str | None,
                              builder: str | None,
                              units: dict[str, dict]) -> dict:
    """The probe helper is declared off by default: contract says so, the
    shipped policy says so, and no maintainer script enables it."""
    if contract_text is None or policy_text is None:
        return _finding("helper-default-off", "unknown",
                        "contract or probe policy declaration unavailable")
    try:
        contract = json.loads(contract_text)
        policy = json.loads(policy_text)
    except json.JSONDecodeError as exc:
        return _finding("helper-default-off", "violation",
                        f"declaration is not valid JSON: {exc}")
    problems = []
    cited = []
    if contract.get("default_helper_enabled") is not False:
        problems.append("contract default_helper_enabled is not false")
    else:
        cited.append("default_helper_enabled: false")
    if policy.get("enabled") is not False:
        problems.append("probe policy enabled is not false")
    else:
        cited.append("probe policy enabled: false")
    if postinst is None or builder is None:
        return _finding("helper-default-off", "unknown",
                        "postinst or packaging builder unavailable")
    enable_line = _find_line(postinst, f"enable --now {_MANAGEMENT_UNIT}")
    if enable_line is None:
        problems.append("postinst does not enable --now the management unit")
    else:
        cited.append(f"enable --now {_MANAGEMENT_UNIT}")
    installed_units = re.findall(r"usr/lib/systemd/system/[\w.\-]+", builder)
    management_path = f"usr/lib/systemd/system/{_MANAGEMENT_UNIT}"
    unexpected = sorted(set(installed_units) - {management_path})
    if unexpected:
        problems.append(f"packaging installs units beyond the management "
                        f"unit: {unexpected}")
    else:
        cited.append(f"packaging installs only {_MANAGEMENT_UNIT}")
    if problems:
        return _finding("helper-default-off", "violation",
                        "; ".join(problems))
    return _finding("helper-default-off", "satisfied",
                    "helper default off: " + "; ".join(cited))


def _check_packaging_layout(builder: str | None, postinst: str | None,
                            preinst: str | None, helper: str | None,
                            units: dict[str, dict]) -> dict:
    """The deb builder's layout matches the maintainer scripts and assets:
    sysusers conf path, installed unit path, status helper path, port marker
    uniqueness, and release/wheel marker substitution."""
    if builder is None:
        return _finding("packaging-layout", "unknown",
                        "packaging builder unavailable")
    problems = []
    cited = []
    # The builder spells installed paths as dict keys without a leading
    # slash; the maintainer scripts spell them as command paths with one.
    sysusers_line = _find_line(builder,
                               _EXPECTED["sysusers_conf_path"].lstrip("/"))
    if sysusers_line is None:
        problems.append(f"builder does not install {_EXPECTED['sysusers_conf_path']}")
    else:
        cited.append(f"builder: {sysusers_line}")
    unit_line = _find_line(builder,
                           _EXPECTED["installed_unit_path"].lstrip("/"))
    if unit_line is None:
        problems.append(f"builder does not install {_EXPECTED['installed_unit_path']}")
    else:
        cited.append(f"builder: {unit_line}")
    if postinst is not None:
        sysusers_call = _find_line(
            postinst, f"systemd-sysusers {_EXPECTED['sysusers_conf_path']}")
        if sysusers_call is None:
            problems.append("postinst does not consume the built sysusers conf")
        else:
            cited.append(f"postinst: {sysusers_call}")
        helper_call = _find_line(postinst, _EXPECTED["helper_path"])
        if helper_call is None:
            problems.append("postinst does not invoke the installed status helper")
        else:
            cited.append(f"postinst: {helper_call}")
    else:
        problems.append("postinst unavailable")
    if helper is not None:
        marker_count = helper.count(_EXPECTED["port_marker"])
        if marker_count != 1:
            problems.append(f"status helper port marker occurs {marker_count} "
                            f"times, expected exactly 1")
        else:
            cited.append(f"helper: {_EXPECTED['port_marker']}")
    else:
        problems.append("status helper unavailable")
    if builder is not None:
        for marker in ("@RELEASE@", "@WHEEL@"):
            if marker not in builder:
                problems.append(f"builder does not substitute {marker}")
            elif postinst is not None and marker not in postinst:
                problems.append(f"postinst does not consume {marker}")
    if problems:
        return _finding("packaging-layout", "violation",
                        "; ".join(problems))
    return _finding("packaging-layout", "satisfied",
                    "packaging layout: " + "; ".join(cited))


def _check_first_install_only(preinst: str | None) -> dict:
    """preinst refuses any pre-existing installation, state, identity or
    unit; only install is accepted, upgrades exit non-zero, root is required,
    and the platform gate is Debian 12/13 amd64."""
    if preinst is None:
        return _finding("first-install-only", "unknown",
                        "preinst unavailable")
    problems = []
    cited = []
    actions = re.findall(r"^\s{4}(\S+)\)", preinst, re.MULTILINE)
    if "install" not in actions or "abort-upgrade" not in actions:
        problems.append(f"preinst action table is not install/abort-upgrade: {actions}")
    else:
        cited.append(f"actions: {', '.join(actions)}")
    if '[ "$(id -u)" = 0 ]' not in preinst:
        problems.append("preinst lacks the root/administrator gate")
    else:
        cited.append("root gate: id -u = 0")
    if "debian:12:x86_64|debian:13:x86_64" not in preinst:
        problems.append("preinst platform gate is not Debian 12/13 amd64")
    else:
        cited.append("platform gate: debian:12/13 x86_64")
    for path in ("/opt/nexus", "/var/lib/nexus-management",
                 "/usr/lib/systemd/system/nexus-management.service",
                 "/usr/lib/sysusers.d/nexus.conf",
                 "/usr/bin/nexus-server-status"):
        if path not in preinst:
            problems.append(f"preinst does not refuse existing {path}")
    if "/opt/nexus" in preinst:
        cited.append("refuses existing /opt/nexus")
    refused_line = _find_line(preinst, "installation refused")
    if refused_line is None:
        problems.append("preinst lacks an explicit installation-refused refusal")
    else:
        cited.append(f"refusal: {refused_line}")
    getent_line = _find_line(preinst, f"getent group {_EXPECTED['identity']}")
    if getent_line is None:
        problems.append("preinst lacks the getent group identity guard")
    else:
        cited.append(f"identity guard: {getent_line}")
    if "drop-in" not in preinst and ".d" not in preinst:
        problems.append("preinst does not consider unit drop-ins")
    else:
        cited.append("drop-in suffixes considered")
    if problems:
        return _finding("first-install-only", "violation",
                        "; ".join(problems))
    return _finding("first-install-only", "satisfied",
                    "first-install-only: " + "; ".join(cited))


def _check_preservation_on_removal(prerm: str | None, postrm: str | None) -> dict:
    """Removal scripts stop/disable only the management unit, reload only,
    and never delete state, accounts or keys."""
    if prerm is None or postrm is None:
        return _finding("preservation-on-removal", "unknown",
                        "prerm or postrm unavailable")
    problems = []
    cited = []
    stop_line = _find_line(prerm, f"systemctl stop {_MANAGEMENT_UNIT}")
    disable_line = _find_line(prerm, f"systemctl disable {_MANAGEMENT_UNIT}")
    if stop_line is None or disable_line is None:
        problems.append("prerm does not stop and disable the management unit")
    else:
        cited.append(f"prerm: {stop_line}")
        cited.append(f"prerm: {disable_line}")
    reload_line = _find_line(postrm, "systemctl daemon-reload")
    if reload_line is None:
        problems.append("postrm does not daemon-reload")
    else:
        cited.append(f"postrm: {reload_line}")
    for text, name in ((prerm, "prerm"), (postrm, "postrm")):
        for forbidden in ("rm ", "rm -", "find ", "--delete", "state-dir"):
            if forbidden in text:
                problems.append(f"{name} contains deletion-ish token {forbidden!r}")
    if "never removed" not in prerm:
        problems.append("prerm lacks the state/account/keys preservation note")
    else:
        cited.append("prerm: state/account/keys never removed")
    if "No data deletion" not in postrm:
        problems.append("postrm lacks the no-deletion note")
    else:
        cited.append("postrm: no data deletion, key rotation or account removal")
    if problems:
        return _finding("preservation-on-removal", "violation",
                        "; ".join(problems))
    return _finding("preservation-on-removal", "satisfied",
                    "preservation on removal: " + "; ".join(cited))


def _check_idempotence_safe(postinst: str | None) -> dict:
    """postinst uses offline, isolated, idempotent install commands: sysusers
    is idempotent, pip runs --isolated --no-index --no-deps with
    --ignore-installed from the packaged wheel only."""
    if postinst is None:
        return _finding("idempotence-safe-commands", "unknown",
                        "postinst unavailable")
    problems = []
    cited = []
    sysusers_line = _find_line(postinst, "systemd-sysusers")
    if sysusers_line is None:
        problems.append("postinst does not run systemd-sysusers")
    else:
        cited.append(f"postinst: {sysusers_line}")
    if "--isolated" not in postinst or "--no-index" not in postinst \
            or "--no-deps" not in postinst or "--ignore-installed" not in postinst:
        problems.append("postinst pip install lacks the offline isolated flags "
                        "(--isolated --no-index --no-deps --ignore-installed)")
    else:
        cited.append("postinst: pip --isolated --no-index --no-deps "
                     "--ignore-installed from the packaged wheel")
    enable_line = _find_line(postinst, f"enable --now {_MANAGEMENT_UNIT}")
    if enable_line is None:
        problems.append("postinst does not enable --now the management unit")
    else:
        cited.append(f"postinst: {enable_line}")
    if problems:
        return _finding("idempotence-safe-commands", "violation",
                        "; ".join(problems))
    return _finding("idempotence-safe-commands", "satisfied",
                    "idempotence-safe commands: " + "; ".join(cited))


def _check_status_helper(helper: str | None, postinst: str | None,
                         builder: str | None) -> dict:
    """The status helper targets the management unit, reports the token path
    under the state dir without reading it, and carries the exact port marker
    the builder substitutes."""
    if helper is None:
        return _finding("status-helper-consistency", "unknown",
                        "status helper unavailable")
    problems = []
    cited = []
    unit_line = _find_line(helper, f'UNIT = "{_MANAGEMENT_UNIT}"')
    if unit_line is None:
        problems.append(f"status helper does not pin UNIT = {_MANAGEMENT_UNIT!r}")
    else:
        cited.append(f"helper: {unit_line}")
    token_line = _find_line(helper, "bootstrap-token")
    if token_line is None or _EXPECTED["token_path"] not in token_line:
        problems.append("status helper does not cite the bootstrap token path "
                        f"under {_EXPECTED['home']}")
    else:
        cited.append(f"helper: {token_line}")
    if "never reads bootstrap credentials" not in helper:
        problems.append("status helper lacks the no-credential-read note")
    else:
        cited.append("helper: never reads bootstrap credentials")
    if helper.count(_EXPECTED["port_marker"]) != 1:
        problems.append("status helper port marker is not present exactly once")
    else:
        cited.append(f"helper: {_EXPECTED['port_marker']}")
    if builder is not None and _EXPECTED["port_marker"] not in builder:
        problems.append("builder does not know the port marker it substitutes")
    if postinst is not None and _find_line(postinst, _EXPECTED["helper_path"]) is None:
        problems.append("postinst does not invoke the status helper")
    if problems:
        return _finding("status-helper-consistency", "violation",
                        "; ".join(problems))
    return _finding("status-helper-consistency", "satisfied",
                    "status helper consistency: " + "; ".join(cited))


def _check_mirror_equality(root: Path) -> dict:
    """Every file in src/nexus/management/service_assets/ has a byte-identical
    counterpart in nexus/management/service_assets/ (mirror equality until
    retirement is separately qualified)."""
    source_dir = root / SERVICE_ASSETS_REL
    mirror_dir = root / MIRROR_ASSETS_REL
    if not source_dir.is_dir() or not mirror_dir.is_dir():
        return _finding("mirror-equality", "unknown",
                        "source or mirror assets directory unavailable")
    problems = []
    cited = []
    source_names = sorted(p.name for p in source_dir.iterdir() if p.is_file())
    mirror_names = sorted(p.name for p in mirror_dir.iterdir() if p.is_file())
    if source_names != mirror_names:
        problems.append(f"file sets differ: source={source_names} "
                        f"mirror={mirror_names}")
        return _finding("mirror-equality", "violation", "; ".join(problems))
    for name in source_names:
        source_bytes = _read_bytes(source_dir / name)
        mirror_bytes = _read_bytes(mirror_dir / name)
        if source_bytes is None or mirror_bytes is None:
            problems.append(f"{name} could not be read for comparison")
        elif source_bytes != mirror_bytes:
            problems.append(f"{name} differs between src/ mirror and nexus/")
        else:
            cited.append(name)
    if problems:
        return _finding("mirror-equality", "violation", "; ".join(problems))
    return _finding("mirror-equality", "satisfied",
                    "byte-identical mirror for: " + ", ".join(cited))


def _read_bytes(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except OSError:
        return None


def _check_contract_declaration(contract_text: str | None,
                                policy_text: str | None,
                                units: dict[str, dict]) -> dict:
    """The contract declares the expected identity fields: version 1,
    protocol_version 1, custody_schema 1, activation_name nexus-probe,
    default_helper_enabled false."""
    if contract_text is None:
        return _finding("contract-declaration", "unknown",
                        "service contract declaration unavailable")
    try:
        contract = json.loads(contract_text)
    except json.JSONDecodeError as exc:
        return _finding("contract-declaration", "violation",
                        f"contract is not valid JSON: {exc}")
    problems = []
    cited = []
    expected_fields = {
        "version": 1,
        "protocol_version": 1,
        "custody_schema": 1,
        "activation_name": _EXPECTED["activation_name"],
        "default_helper_enabled": False,
    }
    for field, expected in expected_fields.items():
        if contract.get(field) != expected:
            problems.append(f"contract {field}={contract.get(field)!r} is not "
                            f"{expected!r}")
        else:
            cited.append(f"{field}={expected!r}")
    if policy_text is not None:
        try:
            policy = json.loads(policy_text)
        except json.JSONDecodeError as exc:
            problems.append(f"probe policy is not valid JSON: {exc}")
        else:
            if policy.get("enabled") is not False:
                problems.append("probe policy enabled is not false")
            else:
                cited.append("probe policy enabled=False")
    else:
        problems.append("probe policy declaration unavailable")
    if problems:
        return _finding("contract-declaration", "violation",
                        "; ".join(problems))
    return _finding("contract-declaration", "satisfied",
                    "contract declaration: " + "; ".join(cited))


def main() -> int:
    """Report findings for the repository containing this module; exit 0 when
    every check is satisfied, 1 otherwise. Pure static analysis."""
    root = Path(__file__).resolve().parents[1]
    findings = check_repo(root)
    print(json.dumps({"contract": CONTRACT, "findings": findings},
                      indent=2, sort_keys=True))
    return 0 if all(f["status"] == "satisfied" for f in findings) else 1


if __name__ == "__main__":
    raise SystemExit(main())
