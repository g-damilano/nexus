# utils/vpn_registry.py
"""
VPN registry utility — discovers .ovpn files in the local regions folder and returns
structured metadata ready for DB insertion or reporting.
"""

import os
import hashlib
from typing import List, Dict, Any, Optional

try:
    from nexus.config import REGIONS_DIR
    from nexus.logger import logger
except Exception:
    from ..config import REGIONS_DIR
    from ..logger import logger

def _sha1_file(path: str, block_size: int = 65536) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        while True:
            b = fh.read(block_size)
            if not b:
                break
            h.update(b)
    return h.hexdigest()

def _normalize_region_name(name: str) -> str:
    return " ".join(name.strip().split())

def list_regions(regions_dir: Optional[str] = None) -> List[str]:
    base = regions_dir or REGIONS_DIR
    if not os.path.isdir(base):
        logger.debug(f"Regions directory not found: {base}")
        return []
    items = []
    for entry in os.listdir(base):
        p = os.path.join(base, entry)
        if os.path.isdir(p):
            items.append(_normalize_region_name(entry))
    items.sort()
    return items

def list_files(region_name: str, regions_dir: Optional[str] = None) -> List[Dict[str, Any]]:
    base = regions_dir or REGIONS_DIR
    region_path = os.path.join(base, region_name)
    out: List[Dict[str, Any]] = []
    if not os.path.isdir(region_path):
        logger.debug(f"Region path not found: {region_path}")
        return out

    for root, _dirs, files in os.walk(region_path):
        for fname in files:
            if not fname.lower().endswith(".ovpn"):
                continue
            abs_path = os.path.join(root, fname)
            try:
                stat = os.stat(abs_path)
                size = stat.st_size
                mtime = stat.st_mtime
                sha1 = _sha1_file(abs_path)
                relpath = os.path.relpath(abs_path, base).replace(os.sep, "/")
                out.append({
                    "region": _normalize_region_name(region_name),
                    "relpath": relpath,
                    "abs_path": abs_path,
                    "filename": fname,
                    "size_bytes": size,
                    "mtime": mtime,
                    "sha1": sha1,
                })
            except Exception as e:
                logger.debug(f"Failed to stat/hash {abs_path}: {e}")
                continue
    out.sort(key=lambda x: (x["region"], x["relpath"]))
    return out

def discover_all(regions_dir: Optional[str] = None) -> Dict[str, List[Dict[str, Any]]]:
    base = regions_dir or REGIONS_DIR
    all_map: Dict[str, List[Dict[str, Any]]] = {}
    regions = list_regions(base)
    for r in regions:
        files = list_files(r, base)
        all_map[r] = files
    return all_map

def build_registry_rows(regions_dir: Optional[str] = None) -> List[Dict[str, Any]]:
    rows = []
    all_map = discover_all(regions_dir)
    for region, files in all_map.items():
        for f in files:
            vpn_id = f"{region}::{f['filename']}"
            rows.append({
                "vpn_id": vpn_id,
                "region": region,
                "relpath": f["relpath"],
                "filename": f["filename"],
                "size_bytes": f["size_bytes"],
                "mtime": f["mtime"],
                "sha1": f["sha1"],
                "abs_path": f["abs_path"],
            })
    return rows
