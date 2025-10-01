# utils/vpn_populator.py
"""
Reusable VPN repository sync utility. Can be extended to multiple providers.
"""

import os
from abc import ABC, abstractmethod
from typing import Dict, List

try:
    from nexus.logger import logger
except Exception:
    import logger

class RepoProvider(ABC):
    @abstractmethod
    def list_files(self, prefix: str) -> Dict[str, str]:
        """Return mapping of relative_path -> hash"""
        pass

    @abstractmethod
    def fetch_file(self, path: str) -> bytes:
        """Return raw bytes of remote file"""
        pass

class VNPPopulator:
    def __init__(self, provider: RepoProvider, local_dir: str):
        self.provider = provider
        self.local_dir = local_dir

    def check_updates(self, prefix: str = "") -> Dict[str, List[str]]:
        """
        Compare local files with remote hash.
        Returns dict: added, removed, changed, unchanged
        """
        remote_files = self.provider.list_files(prefix)
        local_files = {}
        for root, _, files in os.walk(self.local_dir):
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), self.local_dir).replace(os.sep, "/")
                # naive hash, e.g., SHA1
                import hashlib
                h = hashlib.sha1(open(os.path.join(root,f),"rb").read()).hexdigest()
                local_files[rel] = h

        added = [f for f in remote_files if f not in local_files]
        removed = [f for f in local_files if f not in remote_files]
        changed = [f for f in remote_files if f in local_files and remote_files[f] != local_files[f]]
        unchanged = [f for f in remote_files if f in local_files and remote_files[f] == local_files[f]]
        return {"added": added, "removed": removed, "changed": changed, "unchanged": unchanged}

    def sync(self, prefix: str = "", dry_run: bool = True, overwrite: bool = False) -> List[str]:
        plan = self.check_updates(prefix)
        actions_taken = []
        if dry_run:
            logger.info(f"Dry-run sync plan: {plan}")
            return []
        # download added/changed
        for f in plan["added"] + plan["changed"]:
            dest_path = os.path.join(self.local_dir, f)
            os.makedirs(os.path.dirname(dest_path), exist_ok=True)
            content = self.provider.fetch_file(f)
            with open(dest_path, "wb") as fh:
                fh.write(content)
            actions_taken.append(f)
        # remove removed files
        for f in plan["removed"]:
            os.remove(os.path.join(self.local_dir, f))
            actions_taken.append(f"removed: {f}")
        return actions_taken
