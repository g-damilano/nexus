# vpn_loader.py
import os
from pathlib import Path
from typing import Dict, List
from .log_compat import log

def parse_ip_from_filename(filename: str) -> str:
    # expects filenames like 173-239-194-110.ovpn -> 173.239.194.110
    base = Path(filename).stem
    parts = base.split('-')
    if len(parts) == 4 and all(p.isdigit() for p in parts):
        return '.'.join(parts)
    return base

def load_vpn_endpoints(vpn_root: str = None):
    """Scan the vpn_root directory for subfolders (regions). Each subfolder may
    contain .ovpn files. Returns a dict: { region_name: [ { 'ip': ip, 'path': filepath }, ... ] }
    If vpn_root is None, uses the 'regions' folder inside the package directory.
    """
    results = {}
    try:
        if vpn_root:
            root = Path(vpn_root)
        else:
            # default to the 'regions' folder bundled with the package (nexus/regions)
            root = Path(__file__).resolve().parent / 'regions'
        if not root.exists():
            log.info(f"VPN root folder '{root}' does not exist. No VPN endpoints loaded.")
            return results
        for sub in root.iterdir():
            if not sub.is_dir():
                continue
            region = sub.name
            endpoints = []
            for f in sub.glob('*.ovpn'):
                ip = parse_ip_from_filename(f.name)
                endpoints.append({'ip': ip, 'path': str(f)})
            if endpoints:
                results[region] = endpoints
    except Exception as e:
        log.exception("Failed to load VPN endpoints")
    return results
