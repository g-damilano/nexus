"""Pure deployment-bootstrap native producer seam (lane L39, slice R4,
ledger remaining-slice-ledger-20261209.md §3/§5).

Fixture-tested PURE-SOURCE PRODUCERS only, composed from existing landed
declarations and the committed service-asset semantics in
src/nexus/management/service_assets/ (mirrored here as fixed templates; this
module never reads them at runtime, and never reads scripts/server-install-v1
or scripts/package_linux_server.py — L33 in-flight assets are untouched).

Three producers:
1. systemd unit / state generation: ordered pure text assets plus a state
   manifest, deterministic and release-token-bound.
2. uninstall / rollback transaction logic: ordered clean-reversal and
   rollback plans; no partial state, state preserved by default, data removal
   never authorized by a fixture.
3. access-handoff projection: map §2 gap (c) projected as OPEN fixed data;
   closure can never be claimed by a fixture or by this module.

No filesystem, process, network, systemd, Docker or host access anywhere.
Caller values are consumed, never echoed. Every result declares fixture-only
status and PENDING_AUTHORIZATION host qualification. The CONSUMER (actual
install on a host) stays on HOLD; nothing here qualifies a host, performs a
mutation or closes a map gap. The ND-06 native transaction seam
(scripts/management_deployment_native_transaction.py) and the S1/S2 seams
are referenced by vocabulary only; no logic is duplicated or replaced.
"""
import re

CONTRACT = "nexus.bootstrap-native-producer/1"

HOST_QUALIFICATION = "PENDING_AUTHORIZATION"
TARGET_FORM = "native_systemd_host"
ADAPTER = "native_systemd"

# The producer surface is native-only; these are the only declared pairs.
NATIVE_PAIRS = (("DIRECT-SERVER", "direct"), ("DIRECT-SERVER", "ssh"))

# Release tokens are bounded, path-safe, single-component identifiers only.
RELEASE_TOKEN = re.compile(r"^r[0-9]{8}-[0-9]{2}$")

# Fixed vocabulary, never caller-supplied.
UNITS = ("nexus-management.service", "nexus-probe.service",
         "nexus-probe.socket")
PRODUCED_PATHS = (
    "/etc/systemd/system/nexus-management.service",
    "/etc/systemd/system/nexus-probe.service",
    "/etc/systemd/system/nexus-probe.socket",
    "/etc/sysusers.d/nexus.conf",
)
STATE_MANIFEST = (
    ("/var/lib/nexus-management", "0700"),
    ("/var/lib/nexus-probe", "0700"),
    ("/var/log/nexus-probe", "0700"),
)
UNIT_FILE_MODE = 0o644  # world-readable unit config; private state stays 0700

# Probe helper stays disabled by default (service-contract.json semantics).
PROBE_ENABLED = False

# Ordered clean-reversal vocabulary for a fully installed native surface.
UNINSTALL_STEPS = (
    "stop_active_units",
    "disable_installed_units",
    "remove_unit_files",
    "remove_sysusers_fragment",
    "daemon_reload",
)

# Read-only invariants declared False in every result, always.
FLAGS = (
    "process_spawned",
    "network_access",
    "secrets_accessed",
    "host_mutation_performed",
    "live_vpn_touched",
)

# Unit/state templates mirror the committed service assets verbatim, except
# the @RELEASE@ placeholder which the producer substitutes from a validated
# token. Kept as fixed data; no runtime read of the asset tree.
_MANAGEMENT_SERVICE = """[Unit]
Description=Nexus protected local management (no VPN by default)

[Service]
Type=simple
User=nexus-management
Group=nexus-management
ExecStart=/opt/nexus/releases/@RELEASE@/venv/bin/python -I -m nexus.management.bootstrap --state-dir /var/lib/nexus-management
StateDirectory=nexus-management
StateDirectoryMode=0700
WorkingDirectory=/var/lib/nexus-management
Environment=NEXUS_LOG_DIR=/var/lib/nexus-management/logs
UMask=0077
Restart=on-failure
NoNewPrivileges=yes
CapabilityBoundingSet=
AmbientCapabilities=
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
LockPersonality=yes
PrivateTmp=yes
PrivateDevices=yes
RestrictNamespaces=yes
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
StandardOutput=journal
StandardError=journal
"""

_PROBE_SERVICE = """[Unit]
Description=Nexus isolated probe helper (opt-in candidate)
Requires=nexus-probe.socket
After=nexus-probe.socket
RequiresMountsFor=/run/netns /var/lib/nexus-management

[Service]
Type=simple
User=root
Group=root
Sockets=nexus-probe.socket
ExecStart=/opt/nexus/releases/@RELEASE@/venv/bin/python -I -m nexus.management.probe_service
WorkingDirectory=/var/lib/nexus-probe
StateDirectory=nexus-probe
StateDirectoryMode=0700
LogsDirectory=nexus-probe
LogsDirectoryMode=0700
Environment=NEXUS_LOG_DIR=/var/log/nexus-probe
UMask=0077
Restart=no
KillMode=control-group
KillSignal=SIGTERM
TimeoutStopSec=135
SendSIGKILL=yes
NoNewPrivileges=yes
CapabilityBoundingSet=CAP_NET_ADMIN CAP_NET_RAW CAP_SYS_ADMIN CAP_DAC_READ_SEARCH
AmbientCapabilities=
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
LockPersonality=yes
PrivateTmp=yes
PrivateDevices=no
DevicePolicy=closed
DeviceAllow=/dev/net/tun rw
RestrictNamespaces=net mnt
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6 AF_NETLINK
ReadOnlyPaths=/run/netns /var/lib/nexus-management /etc/nexus
StandardOutput=journal
StandardError=journal
"""

_PROBE_SOCKET = """[Unit]
Description=Nexus scoped probe channel (not enabled by default)

[Socket]
ListenStream=/run/nexus-probe/probe.sock
Accept=no
Service=nexus-probe.service
FileDescriptorName=nexus-probe
SocketUser=root
SocketGroup=nexus-management
SocketMode=0660
DirectoryMode=0755
RemoveOnStop=yes
FlushPending=yes
"""

_SYSUSERS = 'u nexus-management - "Nexus local management" /var/lib/nexus-management\n'

# Map §2 gap (c), enumerated as open fixed data; never closable here.
MISSING_PIECES = (
    {"gap": "(c)", "name": "install_to_first_access_handoff_projection",
     "closed": False},
)


def _base():
    result = {"contract": CONTRACT}
    for flag in FLAGS:
        result[flag] = False
    result["fixture_only"] = True
    result["host_qualification"] = HOST_QUALIFICATION
    return result


def _blocked(code):
    result = _base()
    result["outcome"] = "BLOCKED"
    result["code"] = code
    return result


def producer_contract(profile="DIRECT-SERVER", invocation="direct"):
    """Declare the native bootstrap-producer obligation for one profile pair.

    CONTRACT_ONLY: no authority, no host qualification, no mutation."""
    if (profile, invocation) not in NATIVE_PAIRS:
        return _blocked("unsupported_profile_or_invocation")
    result = _base()
    result["outcome"] = "CONTRACT_ONLY"
    result["profile"] = profile
    result["invocation"] = invocation
    result["adapter"] = ADAPTER
    result["target_form"] = TARGET_FORM
    result["units"] = UNITS
    result["probe_enabled"] = PROBE_ENABLED
    result["state_manifest"] = STATE_MANIFEST
    return result


def _valid_target(observed):
    """Native-only gate; observed values consumed, never echoed."""
    if not isinstance(observed, dict):
        return "invalid_observation"
    target = observed.get("target_form")
    if target == "container":
        return "container_target_not_native"
    if target != TARGET_FORM:
        return "native_target_unconfirmed"
    return None


def generate_unit_assets(release):
    """Produce the full native source set as pure text, bound to one release.

    Deterministic; fails closed on any release token outside the bounded
    vocabulary. No writes, no unit-manager invocation, no host access."""
    if not isinstance(release, str) or not RELEASE_TOKEN.match(release):
        return _blocked("invalid_release_token")
    assets = {
        PRODUCED_PATHS[0]: _MANAGEMENT_SERVICE.replace("@RELEASE@", release),
        PRODUCED_PATHS[1]: _PROBE_SERVICE.replace("@RELEASE@", release),
        PRODUCED_PATHS[2]: _PROBE_SOCKET,
        PRODUCED_PATHS[3]: _SYSUSERS,
    }
    result = _base()
    result["outcome"] = "OK"
    result["code"] = "unit_assets_generated_fixture_only"
    result["produced_paths"] = PRODUCED_PATHS
    result["assets"] = assets
    result["asset_modes"] = dict.fromkeys(PRODUCED_PATHS, UNIT_FILE_MODE)
    result["state_manifest"] = STATE_MANIFEST
    result["units"] = UNITS
    result["probe_enabled"] = PROBE_ENABLED
    return result


def evaluate_uninstall(observed):
    """Project a clean full-reversal plan from fixture observations.

    State is preserved by default and never silently deleted; any requested
    data removal is unauthorized. Nothing installed is a clean no-op."""
    reason = _valid_target(observed)
    if reason == "invalid_observation":
        if isinstance(observed, dict) and observed.get("target_form") not in (
                None, "container", TARGET_FORM):
            pass  # fall through: malformed target handled below
        else:
            return _blocked(reason) if reason else _blocked(
                "invalid_observation")
    elif reason:
        return _blocked(reason)
    installed = observed.get("installed_units")
    active = observed.get("active_units")
    state_owned = observed.get("state_owned")
    if (not isinstance(installed, (list, tuple))
            or not isinstance(active, (list, tuple))
            or not isinstance(state_owned, bool)):
        return _blocked("invalid_observation")
    for unit in installed:
        if unit not in UNITS:
            return _blocked("unknown_unit_name")
    for unit in active:
        if unit not in installed:
            return _blocked("active_unit_not_installed")
    if state_owned is not True:
        return _blocked("state_ownership_unconfirmed")
    if observed.get("state_removal_requested"):
        return _blocked("data_removal_unauthorized")
    result = _base()
    result["outcome"] = "OK"
    if installed:
        result["code"] = "uninstall_plan_clean_reversal"
        result["steps"] = UNINSTALL_STEPS
    else:
        result["code"] = "uninstall_nothing_to_reverse"
        result["steps"] = ()
    result["state_preserved"] = True
    result["partial_state"] = False
    result["probe_enabled"] = PROBE_ENABLED
    return result


ROLLBACK_STEPS = ("restore_previous_release", "restart_management",
                  "preserve_state_directory")
ROLLBACK_FIELDS = ("previous_release_intact", "current_release_recorded",
                   "state_preserved")


def evaluate_rollback(observed):
    """Project a rollback plan; clean only when release and state are intact.

    Missing or malformed observations yield UNKNOWN; conflicts are declared,
    never resolved by this module."""
    reason = _valid_target(observed)
    if reason:
        return _blocked(reason)
    if not isinstance(observed, dict):
        return _unknown("rollback_observation_incomplete")
    result = _base()
    incomplete = False
    for field in ROLLBACK_FIELDS:
        value = observed.get(field)
        if not isinstance(value, bool):
            incomplete = True
    if incomplete:
        result["outcome"] = "UNKNOWN"
        result["code"] = "rollback_observation_incomplete"
        result["partial_state"] = False
        return result
    if observed["previous_release_intact"] is not True:
        result["outcome"] = "CONFLICT"
        result["code"] = "previous_release_not_intact"
        result["partial_state"] = False
        return result
    if observed["state_preserved"] is not True:
        result["outcome"] = "CONFLICT"
        result["code"] = "state_preservation_required"
        result["partial_state"] = False
        return result
    if observed["current_release_recorded"] is not True:
        result["outcome"] = "BLOCKED"
        result["code"] = "rollback_target_unresolved"
        result["partial_state"] = False
        return result
    result["outcome"] = "OK"
    result["code"] = "rollback_plan_clean"
    result["steps"] = ROLLBACK_STEPS
    result["partial_state"] = False
    return result


def _unknown(code):
    result = _base()
    result["outcome"] = "UNKNOWN"
    result["code"] = code
    result["partial_state"] = False
    return result


def project_access_handoff(observed):
    """Project the install→first-access handoff as PENDING fixed data.

    Map §2 gap (c) stays OPEN; a caller can never close it here."""
    reason = _valid_target(observed)
    if reason:
        return _blocked(reason)
    if not isinstance(observed, dict):
        return _blocked("invalid_observation")
    if observed.get("gap_closed"):
        return _blocked("gap_closure_unauthorized")
    install_complete = observed.get("install_complete")
    if not isinstance(install_complete, bool):
        return _blocked("invalid_observation")
    if install_complete is not True:
        return _blocked("handoff_precondition_unmet")
    result = _base()
    result["outcome"] = "OK"
    result["code"] = "handoff_projected_pending_authorization"
    result["handoff"] = {
        "endpoint": "loopback_pending_authorization",
        "authentication": "pending_authorization",
        "service_activation": "not_authorized",
        "browser_entry": "pending_authorization",
    }
    result["missing_pieces"] = MISSING_PIECES
    return result
