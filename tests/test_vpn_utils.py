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

    def test_wildcard_region_merges_sorted_inventory(self) -> None:
        other_dir = self.temp_dir / "other-region"
        other_dir.mkdir(parents=True, exist_ok=True)
        (other_dir / "10-0-0-1.ovpn").write_text("client\ndev tun\n")

        registry = VPNRegistry(regions_dir=self.temp_dir, dry_run=True)
        original = registry.get_endpoints("test-region", ordered=False)[0]
        original.current_score = 0.4
        secondary = registry.get_endpoints("other-region", ordered=False)[0]
        secondary.current_score = 0.9

        combined = registry.get_endpoints("*")
        self.assertEqual(len(combined), 2)
        self.assertEqual([endpoint.region for endpoint in combined], ["other-region", "test-region"])

    def test_port_region_map_accepts_wildcard(self) -> None:
        registry = VPNRegistry(
            regions_dir=self.temp_dir,
            port_region_map={8000: "*", 8001: "test-region"},
            dry_run=True,
        )
        self.assertEqual(registry.resolve_region_for_port(8000), "*")
        self.assertEqual(registry.resolve_region_for_port(8001), "test-region")

    def test_role_allocations_with_sparse_inventory(self) -> None:
        (self.region_dir / "5-6-7-8.ovpn").write_text("client\ndev tun\n")
        role_config = {
            "*": {"main": 1, "backup": 1, "discovery": 1},
            "test-region": {"main": 2, "backup": 1, "discovery": 1},
        }
        registry = VPNRegistry(regions_dir=self.temp_dir, role_settings=role_config, dry_run=True)
        endpoints = registry.get_endpoints("test-region", ordered=False)
        endpoints[0].current_score = 0.9
        endpoints[1].current_score = 0.5

        counts = registry.get_role_counts("test-region")
        self.assertEqual((counts.main, counts.backup, counts.discovery), (2, 1, 1))

        allocations = registry.get_role_allocations("test-region")
        self.assertEqual(len(allocations["main"]), 2)
        self.assertEqual(allocations["main"][0].current_score, 0.9)
        self.assertEqual(allocations["backup"][0].endpoint_id, allocations["main"][0].endpoint_id)
        self.assertEqual(allocations["discovery"][0].endpoint_id, allocations["main"][0].endpoint_id)

        limited_main = registry.get_role_slice("test-region", "main", count=1)
        self.assertEqual(len(limited_main), 1)
        self.assertEqual(limited_main[0].endpoint_id, allocations["main"][0].endpoint_id)

    def test_role_policy_rejects_port_overrides(self) -> None:
        role_config = {
            "test-region": {
                "main": 3,
                "ports": {"8000": {"main": 4}},
            }
        }

        with self.assertRaises(ValueError):
            VPNRegistry(regions_dir=self.temp_dir, role_settings=role_config, dry_run=True)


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

    def test_credentials_wildcard_fallback(self) -> None:
        store = CredentialsStore(dry_run=True)
        store.set_credentials("*", "shared-user", "shared-pass")

        # Unknown regions should fall back to the wildcard entry
        creds = store.get_credentials("Spain")
        self.assertEqual(creds, ("shared-user", "shared-pass"))

        # Prefix fallback should still win over the wildcard when present
        store.set_credentials("Spain", "regional-user", "regional-pass")
        regional = store.get_credentials("Spain")
        self.assertEqual(regional, ("regional-user", "regional-pass"))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
