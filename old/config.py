# old/config.py
# Simple configuration for the prototype
PROXY_PORTS = {8081: 'us', 8082: 'uk'}  # port -> region mapping
LISTENER_HOST = '127.0.0.1'
DEFAULT_TIMEOUT = 10
import os
VPN_LIBRARY_PATH = os.environ.get('VPN_LIBRARY_PATH', 'regions')  # relative path by default; override via env
