# nexus/config.py
from pathlib import Path

# Root directory of the nexus project
ROOT_DIR = Path(__file__).parent

# Regions directory containing VPN .ovpn files
REGIONS_DIR = ROOT_DIR / "regions"

# Default VPN credentials (can be overridden at runtime)
VPN_USERNAME = "your_vpn_username"
VPN_PASSWORD = "your_vpn_password"

# Network / proxy configuration
PROXY_HOST = "0.0.0.0"  # listen on all interfaces
PROXY_PORT_START = 8000  # starting port for dynamic subnet allocation
PROXY_MAX_PORT = 8100    # max port

# Logging
LOG_LEVEL = "DEBUG"

# Port -> region mapping.
#
# The region string **must** match the name of a directory under ``regions``
# so the registry can discover the available ``.ovpn`` profiles. Use the exact
# casing and spacing from the folder names (for example ``"US East"``).
PROXY_PORTS = {8081: "US East", 8082: "UK London"}
LISTENER_HOST = '127.0.0.1'
DEFAULT_TIMEOUT = 10
import os
VPN_LIBRARY_PATH = os.environ.get('VPN_LIBRARY_PATH', 'regions')  # relative path by default; override via env
