"""Static distribution/canonical contract only; PowerShell runs separately."""
import json
from pathlib import Path

import pytest

from scripts.management_deployment_preflight import state_mount_preflight


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/Start-NexusManagementCandidate.ps1"


@pytest.mark.parametrize("volume,target,code", [
    ("", "/var/lib/nexus", "explicit_state_volume_missing"),
    ("nexus-test-state", "/wrong", "state_destination_mismatch"),
    ("nexus-test-state", "/var/lib/nexus", "explicit_named_state_declared"),
])
def test_fixed_adapter_declaration_codes_match_reusable_capacity(volume, target, code):
    declared = [] if not volume else [{
        "type": "volume", "source": volume, "target": target, "read_only": False}]
    assert state_mount_preflight(declared)["code"] == code
    assert code in SCRIPT.read_text(encoding="utf-8")


def test_standalone_distribution_has_no_python_or_checkout_import_dependency():
    source = SCRIPT.read_text(encoding="utf-8")
    assert "#requires -Version 5.1" in source
    assert "nexus.management" not in source  # Installed application remains in the image.
    assert "safe_pytest" not in source and "PYTHONPATH" not in source
    assert "Invoke-Expression" not in source
    assert "Remove-Item" not in source and "'prune'" not in source and "'pull'" not in source
    assert "'--pull=never'" in source


def test_health_and_persistence_are_distinct_and_token_has_no_transport_feature():
    source = SCRIPT.read_text(encoding="utf-8")
    assert "persistence_verified = $false" in source
    assert "token_file = '/var/lib/nexus/bootstrap-token'" in source
    assert "Existing private container file fallback only" in source
    assert "'/api/login'" not in source and "'exec'" not in source and "'cp'" not in source
    assert "Set-Clipboard" not in source and "bootstrap-token?" not in source
