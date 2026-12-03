"""Distribution/authority scope only; native execution is a separate runner."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CORE = (ROOT / "scripts/Start-NexusManagementCandidate.ps1").read_text(encoding="utf-8")
MANAGER = (ROOT / "scripts/Manage-NexusManagementCandidate.ps1").read_text(encoding="utf-8")


def test_adjacent_native_core_not_python_or_second_application():
    assert "'Start-NexusManagementCandidate.ps1'" in MANAGER
    assert ". $script:NexusOwnedCore" in MANAGER
    assert "PYTHONPATH" not in MANAGER and "nexus.management" not in MANAGER
    assert "'/api/login'" not in MANAGER and "'exec'" not in MANAGER and "'cp'" not in MANAGER


def test_default_stopped_verifier_and_cleanup_proofs_remain_strict():
    assert "[bool]$ExpectedRunning = $false" in CORE
    assert "$Info.State.Running -is [bool]" in CORE
    assert "$current.State.Running -is [bool]" in CORE
    assert "$after.State.Running -is [bool]" in CORE


def test_authenticated_manifest_not_user_edited_digest_or_os_profile_store():
    assert "Security.Cryptography.HMACSHA256" in MANAGER
    assert "Assert-NexusOwnedKeyAccess $keyPath" in MANAGER
    assert "owned_launch_evidence_mismatch" in MANAGER
    assert "owned_source_authority_stale" in MANAGER
    assert "ProtectedData" not in MANAGER  # No DPAPI/profile key store.
    assert "AccessControlSections]::Access" in MANAGER


def test_no_adoption_new_storage_retry_or_cleanup_in_owned_operations():
    owned = MANAGER.split("function Invoke-NexusOwnedManagement", 1)[1].split(
        "function Invoke-NexusOwnedEntry", 1)[0]
    assert "'create'" not in owned and "'rm'" not in owned and "'prune'" not in owned
    assert "Get-NexusOwnedObservation $authority" in owned
    assert "$authority.data.container_id" in owned
    assert "owned_daemon_response_uncertain" in owned
    assert "No blind retry or new storage" in owned


def test_status_is_not_auth_persistence_or_browser_entry():
    assert "auth_verified=$false;persistence_verified=$false" in MANAGER
    assert "'Status','Stop','Start'" in MANAGER
    assert "$OpenBrowser -and $health" in MANAGER
    assert "owned_browser_option_rejected" in MANAGER
    assert "Existing private file fallback only" in MANAGER
