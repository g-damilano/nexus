"""Tests for Nexus utilities: VPNRegistry, VPNPopulator, CredentialsStore."""
from __future__ import annotations

import asyncio
import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path

from nexus.utilities import CredentialsStore, VPNPopulator, VPNRegistry


class TestVPNRegistry(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = Path(tempfile.mkdtemp())
        self.region_dir = self.temp_dir / "test-region"
        self.region_dir.mkdir(parents=True, exist_ok=True)
        (self.region_dir / "1-2-3-4.ovpn").write_text("client\ndev tun\n")

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir)

    def test_region_discovery(self) -> None:
        registry = VPNRegistry(regions_dir=self.temp_dir, dry_run=True)
        self.assertEqual(registry.list_regions(), ["test-region"])
        endpoints = registry.get_endpoints("test-region")
        self.assertEqual(len(endpoints), 1)
        self.assertTrue(endpoints[0].ovpn_path.exists())

    def test_scoring_update_and_selection(self) -> None:
        registry = VPNRegistry(regions_dir=self.temp_dir, dry_run=True)
        endpoint = registry.get_endpoints("test-region")[0]
        registry.update_scoring_metrics(
            endpoint.endpoint_id,
            {"success_rate": 1.0, "latency_ms": 100.0, "connection_drops": 0.0},
        )
        chosen = registry.select_endpoint("test-region")
        self.assertEqual(chosen.endpoint_id, endpoint.endpoint_id)
        self.assertGreaterEqual(chosen.current_score, 0.5)


class TestVPNPopulator(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = Path(tempfile.mkdtemp())
        self.populator = VPNPopulator(regions_dir=self.temp_dir, dry_run=True)
        self.content = b"client\nauth-user-pass\n"
        self.hash = hashlib.sha256(self.content).hexdigest()
        self.manifest = {"us/example.ovpn": self.hash}

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_dir)

    def test_flag_updates_for_missing_files(self) -> None:
        plan = self.populator.flag_updates(self.manifest)
        self.assertEqual(plan.download, ["us/example.ovpn"])
        self.assertEqual(plan.delete, [])
        self.assertEqual(plan.unchanged, [])

    def test_sync_download_and_delete(self) -> None:
        async def run_sync() -> None:
            await self.populator.sync_with_github(
                self.manifest,
                dry_run=False,
                fetch_callback=lambda path: self.content,
            )

        asyncio.run(run_sync())
        local_manifest = self.populator.list_local_files()
        self.assertIn("us/example.ovpn", local_manifest)
        self.assertEqual(local_manifest["us/example.ovpn"], self.hash)

        # Create orphaned file and ensure it is deleted on sync
        orphan_path = self.temp_dir / "us" / "old.ovpn"
        orphan_path.parent.mkdir(parents=True, exist_ok=True)
        orphan_path.write_text("obsolete")

        async def run_cleanup() -> None:
            await self.populator.sync_with_github(
                self.manifest,
                dry_run=False,
                fetch_callback=lambda path: self.content,
            )

        asyncio.run(run_cleanup())
        self.assertFalse(orphan_path.exists())

    def test_verify_hash_mismatch(self) -> None:
        # Populate file with incorrect content
        bad_path = self.temp_dir / "us"
        bad_path.mkdir(parents=True, exist_ok=True)
        (bad_path / "example.ovpn").write_bytes(b"different")
        results = self.populator.verify_hashes(self.manifest)
        self.assertEqual(results["missing_local"], [])
        self.assertEqual(results["missing_remote"], [])
        self.assertEqual(len(results["mismatch"]), 1)


class TestCredentialsStore(unittest.TestCase):
    def test_credentials_round_trip(self) -> None:
        store = CredentialsStore(dry_run=True)
        store.set_credentials("endpoint-1", "user", "pass")
        creds = store.get_credentials("endpoint-1")
        self.assertEqual(creds, ("user", "pass"))
        listed = store.list_credentials()
        self.assertIn("endpoint-1", listed)

    def test_credentials_prefix_match(self) -> None:
        store = CredentialsStore(dry_run=True)
        store.set_credentials("UK London", "user", "pass")

        # Request with extended identifier should fall back to the prefix entry
        creds = store.get_credentials("UK London:138-199-28-248")
        self.assertEqual(creds, ("user", "pass"))

        # Exact matches still take precedence when both entries exist
        store.set_credentials("UK London:138-199-28-248", "specific-user", "specific-pass")
        specific = store.get_credentials("UK London:138-199-28-248")
        self.assertEqual(specific, ("specific-user", "specific-pass"))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
