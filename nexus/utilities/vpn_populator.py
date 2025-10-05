"""Utility to synchronise VPN region files from remote providers."""
from __future__ import annotations

import asyncio
import contextlib
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Tuple

from nexus.config import REGIONS_DIR
from .logger import get_logger
from nexus.utils.async_tools import AsyncQueue, QueuePolicy

HashManifest = Dict[str, str]


@dataclass(slots=True)
class SyncPlan:
    """Represents the actions the populator should perform."""

    download: List[str]
    delete: List[str]
    unchanged: List[str]


class VPNPopulator:
    """Synchronise the on-disk regions directory with remote manifests.

    The JSON specification mandates SHA-256 verification, dry-run support, and
    controlled concurrency for file operations. All methods avoid absolute paths
    and operate relative to the configured ``regions_dir``.
    """

    queue_policy = QueuePolicy(max_size=10, concurrency=2, backpressure="block")

    def __init__(
        self,
        *,
        regions_dir: Optional[Path | str] = None,
        repository_source: Optional[str] = None,
        dry_run: bool = True,
    ) -> None:
        self.regions_dir = Path(regions_dir or REGIONS_DIR)
        self.repository_source = repository_source or "https://github.com/Lars-/PIA-servers"
        self._dry_run = dry_run
        self.logger = get_logger(self.__class__.__name__, dry_run=dry_run)
        self._hash_algorithm = "sha256"

    # ------------------------------------------------------------------
    # Dry-run controls
    @property
    def dry_run(self) -> bool:
        return self._dry_run

    def set_dry_run(self, value: bool) -> None:
        self._dry_run = value
        try:
            self.logger.set_dry_run(value)
        except AttributeError:  # pragma: no cover - legacy logger fallback
            self.logger.dry_run = value

    # ------------------------------------------------------------------
    # Manifest helpers
    def list_local_files(self) -> HashManifest:
        """Return mapping of relative file paths to hashes for local regions."""

        manifest: HashManifest = {}
        if not self.regions_dir.exists():
            return manifest
        for file_path in sorted(self.regions_dir.rglob("*.ovpn")):
            relative = file_path.relative_to(self.regions_dir).as_posix()
            manifest[relative] = self._hash_file(file_path)
        return manifest

    def verify_hashes(self, remote_manifest: HashManifest) -> Dict[str, Iterable]:
        """Compare remote manifest with local hashes.

        Returns a dictionary with keys ``mismatch``, ``missing_local`` and
        ``missing_remote`` to drive reconciliation flows.
        """

        local_manifest = self.list_local_files()
        mismatches: List[Tuple[str, Tuple[str, Optional[str]]]] = []
        missing_local: List[str] = []
        for path, expected_hash in remote_manifest.items():
            actual = local_manifest.get(path)
            if actual is None:
                missing_local.append(path)
                continue
            if actual != expected_hash:
                mismatches.append((path, (expected_hash, actual)))

        missing_remote = [path for path in local_manifest if path not in remote_manifest]
        return {
            "mismatch": mismatches,
            "missing_local": missing_local,
            "missing_remote": missing_remote,
        }

    def flag_updates(self, remote_manifest: HashManifest) -> SyncPlan:
        """Build the list of downloads/deletions required to reach parity."""

        local_manifest = self.list_local_files()
        download: List[str] = []
        delete: List[str] = []
        unchanged: List[str] = []

        for path, expected_hash in remote_manifest.items():
            local_hash = local_manifest.get(path)
            if local_hash is None or local_hash != expected_hash:
                download.append(path)
            else:
                unchanged.append(path)

        for path in local_manifest:
            if path not in remote_manifest:
                delete.append(path)

        return SyncPlan(download=download, delete=delete, unchanged=unchanged)

    # ------------------------------------------------------------------
    async def sync_with_github(
        self,
        remote_manifest: Optional[HashManifest] = None,
        *,
        dry_run: Optional[bool] = None,
        fetch_callback: Optional[Callable[[str], bytes]] = None,
    ) -> Dict[str, List[str]]:
        """Synchronise local files with the supplied manifest.

        The function is provider-agnostic. Callers may supply ``fetch_callback``
        to retrieve raw bytes for a given relative path. When omitted, downloads
        are skipped (useful during dry-run testing).
        """

        manifest = remote_manifest or {}
        plan = self.flag_updates(manifest)
        applied = {
            "downloaded": [],
            "deleted": [],
            "unchanged": plan.unchanged,
        }

        effective_dry_run = self._dry_run if dry_run is None else dry_run
        if effective_dry_run or (not plan.download and not plan.delete):
            self.logger.debug(
                "Dry-run VPN sync plan",
                download=len(plan.download),
                delete=len(plan.delete),
                unchanged=len(plan.unchanged),
            )
            return applied

        queue = AsyncQueue(self.queue_policy, name="vpn-populator")

        async def process(action: Tuple[str, str]) -> None:
            kind, path = action
            if kind == "download":
                if not fetch_callback:
                    self.logger.warning("No fetch callback provided; skipping download", path=path)
                    return
                content = await asyncio.get_running_loop().run_in_executor(None, fetch_callback, path)
                await asyncio.to_thread(self._write_file, path, content)
                applied["downloaded"].append(path)
            elif kind == "delete":
                await asyncio.to_thread(self._delete_file, path)
                applied["deleted"].append(path)

        async def worker() -> None:
            while True:
                async with queue.worker() as action:
                    if action[0] == "stop":
                        break
                    try:
                        await process(action)
                    except Exception as exc:  # pragma: no cover - logged for diagnostics
                        self.logger.error("VPN sync action failed", action=action[0], path=action[1], error=str(exc))

        workers = [asyncio.create_task(worker(), name=f"vpn-populator-{idx}") for idx in range(self.queue_policy.concurrency)]

        async def enqueue(actions: Iterable[Tuple[str, str]]) -> None:
            for action in actions:
                accepted = await queue.put(action)
                if not accepted:
                    self.logger.warning("Action dropped due to queue policy", action=action)

        await enqueue(("download", path) for path in plan.download)
        await enqueue(("delete", path) for path in plan.delete)
        for _ in workers:
            await queue.put(("stop", ""))
        await queue.join()

        for task in workers:
            with contextlib.suppress(asyncio.CancelledError):
                await task

        return applied

    # ------------------------------------------------------------------
    def _hash_file(self, file_path: Path) -> str:
        digest = hashlib.new(self._hash_algorithm)
        with file_path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(8192), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def _write_file(self, relative_path: str, content: bytes) -> None:
        absolute = self.regions_dir / relative_path
        absolute.parent.mkdir(parents=True, exist_ok=True)
        absolute.write_bytes(content)

    def _delete_file(self, relative_path: str) -> None:
        absolute = self.regions_dir / relative_path
        if absolute.exists():
            absolute.unlink()
