# nexus/config.py
import os
from pathlib import Path

# Root directory of the nexus project
_PACKAGE_ROOT = Path(__file__).resolve().parent
ROOT_DIR = _PACKAGE_ROOT
for candidate in _PACKAGE_ROOT.parents:
    if (candidate / "pyproject.toml").exists() or (candidate / "tests").exists() or (candidate / "docker").exists():
        ROOT_DIR = candidate
        break


def _env_path(name: str, default: Path) -> Path:
    value = os.getenv(name)
    if not value:
        return default
    return Path(value)


def _env_str(name: str, default: str) -> str:
    value = os.getenv(name)
    return value if value is not None else default


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


# Regions directory containing VPN .ovpn files
REGIONS_DIR = _env_path("NEXUS_REGIONS_DIR", ROOT_DIR / "regions")

# Default VPN credentials (can be overridden at runtime)
VPN_USERNAME = _env_str("NEXUS_VPN_USERNAME", "your_vpn_username")
VPN_PASSWORD = _env_str("NEXUS_VPN_PASSWORD", "your_vpn_password")

# Network / proxy configuration
PROXY_HOST = _env_str("NEXUS_PROXY_HOST", "0.0.0.0")  # listen on all interfaces
PROXY_PORT_START = _env_int("NEXUS_PROXY_PORT_START", 8000)  # starting port for dynamic subnet allocation
PROXY_MAX_PORT = _env_int("NEXUS_PROXY_MAX_PORT", 8100)    # max port

# Logging
LOG_LEVEL = _env_str("NEXUS_LOG_LEVEL", "DEBUG")

PROXY_PORTS = {
    PROXY_PORT_START: "US East",
    PROXY_PORT_START + 1: "UK London",
    PROXY_PORT_START + 2: "Italy",
}  # port -> region mapping

# Optional mapping of ingress ports to a pool of egress proxy ports. When a
# request is received on the ingress port the controller will randomly select
# one of the target ports to forward the transaction to, enabling a single
# public endpoint to fan out across multiple VPN regions.
PROXY_PORT_REDISTRIBUTION = {}
LISTENER_HOST = _env_str("NEXUS_LISTENER_HOST", "127.0.0.1")
DEFAULT_TIMEOUT = _env_int("NEXUS_DEFAULT_TIMEOUT", 10)
VPN_LIBRARY_PATH = os.environ.get("VPN_LIBRARY_PATH", "regions")  # relative path by default; override via env

# Default VPN pool role allocations. The `*` region applies to any listener
# without an explicit region-specific override. Backup and discovery pools are
# fixed at a single connection each to guarantee a healthy standby and the
# discovery crawler, while operators size the main pool to match traffic volume.
VPN_POOL_ROLES = {
    "*": {
        "main": 1,
        "backup": 1,
        "discovery": 1,
        "rotation_interval": 900,
    }
}
