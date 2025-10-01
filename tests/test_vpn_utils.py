# tests/test_vpn_utils.py
import unittest
import tempfile
import os
import shutil
from pathlib import Path
from nexus.utils import vpn_registry, vpn_scoring, vpn_populator, credentials_store

class TestVPNRegistry(unittest.TestCase):
    def setUp(self):
        # Create temporary regions folder
        self.temp_dir = tempfile.mkdtemp()
        self.region = "TestRegion"
        self.region_dir = os.path.join(self.temp_dir, self.region)
        os.makedirs(self.region_dir, exist_ok=True)
        # Create dummy .ovpn file
        self.file_path = os.path.join(self.region_dir, "1-2-3-4.ovpn")
        with open(self.file_path, "w") as f:
            f.write("client\ndev tun\n")
    
    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def test_list_regions(self):
        regions = vpn_registry.list_regions(self.temp_dir)
        self.assertIn(self.region, regions)

    def test_list_files(self):
        files = vpn_registry.list_files(self.region, self.temp_dir)
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0]["filename"], "1-2-3-4.ovpn")
        self.assertIn("sha1", files[0])

    def test_discover_all(self):
        all_map = vpn_registry.discover_all(self.temp_dir)
        self.assertIn(self.region, all_map)
        self.assertEqual(len(all_map[self.region]), 1)

    def test_build_registry_rows(self):
        rows = vpn_registry.build_registry_rows(self.temp_dir)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["region"], self.region)


class TestVPNScoring(unittest.TestCase):
    def setUp(self):
        self.registry = vpn_scoring
