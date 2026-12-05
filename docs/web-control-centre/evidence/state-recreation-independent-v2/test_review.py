"""Independent repair review: no application copies, listeners or external state."""
import hashlib
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from nexus.management import state_recreation as recovery
from nexus.management.accounts import AccountStore
from nexus.management.bootstrap import BootstrapError, instance_lock, main, prepare_state
from nexus.management.configuration import ConfigurationStore

HERE = Path(__file__).parent
OWNER = Path("G:/NexusQualification/integrate-ux-docker-v1")


def test_00_unchanged_original_counterexample():
    frozen = OWNER / "docs/web-control-centre/evidence/state-recreation-independent-hold-v1/test_independent.py"
    assert hashlib.sha256(frozen.read_bytes()).hexdigest() == "4f25848d607b3a7a2e01c5ea40e77710ea0163a05c8ba0d0ae061e60c29d09ab"
    spec = importlib.util.spec_from_file_location("retained_original", frozen)
    original = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    original.ROOT = HERE / "resources/original"
    original.test_dotdot_alias_into_source_must_refuse_before_mutation()


def fresh(name):
    root = HERE / "resources" / name
    root.mkdir(parents=True, exist_ok=False)
    return root, prepare_state(root / "source")


def files(state):
    return {str(p.relative_to(state.directory)): p.read_bytes()
            for p in state.directory.rglob("*") if p.is_file() and p.name != ".management.lock"}


@pytest.mark.parametrize("side", ["source", "destination"])
def test_parent_components_refused_before_native_lock(side):
    root, source = fresh("parent-" + side)
    (root / "detour").mkdir()
    before = files(source)
    origin = root / "detour/../source" if side == "source" else source.directory
    target = root / "detour/../outside" if side == "destination" else root / "outside"
    with patch.object(recovery, "instance_lock", side_effect=AssertionError("must reject before lock")):
        with pytest.raises(BootstrapError, match="parent traversal"):
            recovery.recreate_state(origin, target)
    assert files(source) == before
    assert not (source.directory / ".management.lock").exists()
    assert not (root / "outside").exists()


@pytest.mark.parametrize("side", ["source", "destination"])
def test_link_spelling_rejected_before_physical_resolution(side):
    root, source = fresh("link-" + side)
    link = root / "alias"
    link.symlink_to(source.directory if side == "source" else root, target_is_directory=True)
    origin = link if side == "source" else source.directory
    target = root / "destination" if side == "source" else link / "destination"
    before = files(source)
    with patch.object(Path, "resolve", side_effect=AssertionError("must check links first")):
        with pytest.raises(BootstrapError, match="Linked"):
            recovery.recreate_state(origin, target)
    assert files(source) == before
    assert not (root / "destination").exists()
    assert not (source.directory / ".management.lock").exists()


def test_managed_copy_preserves_ciphertext_projection_and_fresh_auth():
    root, source = fresh("managed")
    store = ConfigurationStore(source.config_path)
    accounts = AccountStore(store, source.key_path)
    accounts.save(expected_revision=accounts.snapshot()["configuration_revision"],
                  endpoint_ids=["North:alpha", "South:beta"],
                  username="synthetic-review-user", password="synthetic-review-password")
    old = accounts.snapshot()
    before = files(source)
    old_token = source.token_path.read_text().strip()
    destination = recovery.recreate_state(source.directory, root / "destination")
    assert files(source) == before
    old_document = json.loads(source.config_path.read_bytes())
    new_document = json.loads(destination.config_path.read_bytes())
    assert new_document["credentials"]["fernet_key_file"] == str(destination.key_path)
    assert new_document["credentials"]["entries"] == old_document["credentials"]["entries"]
    new_document["credentials"]["fernet_key_file"] = old_document["credentials"]["fernet_key_file"]
    assert new_document == old_document
    new_accounts = AccountStore(ConfigurationStore(destination.config_path), destination.key_path)
    new = new_accounts.snapshot()
    for name in ("state", "accounts", "live_verification"):
        assert new[name] == old[name]
    assert new["configuration_revision"] != old["configuration_revision"]
    assert new["account_revision"] != old["account_revision"]
    for endpoint in ("North:alpha", "South:beta"):
        assert new_accounts.load_credentials().get_credentials(endpoint) == ("synthetic-review-user", "synthetic-review-password")
    assert destination.key_path.read_bytes() == source.key_path.read_bytes()
    assert destination.identity_path.read_bytes() == source.identity_path.read_bytes()
    assert not destination.token_path.exists() and not destination.auth_path.exists()
    with instance_lock(destination.directory):
        started = prepare_state(destination.directory)
        token = started.token_path.read_text().strip()
        assert token != old_token
        assert not started.consume_login(old_token)
        assert started.consume_login(token)
        assert not started.consume_login(token)
    assert files(source) == before


def test_failed_copy_still_blocks_boot_and_retains_source():
    root, source = fresh("partial")
    before = files(source)
    real_write = recovery.private_write
    def fail_config(path, raw, **kwargs):
        if path.name == "configuration.json":
            raise OSError("synthetic interrupted copy")
        return real_write(path, raw, **kwargs)
    target = root / "destination"
    with patch.object(recovery, "private_write", fail_config):
        with pytest.raises(BootstrapError):
            recovery.recreate_state(source.directory, target)
    assert (target / recovery.MARKER).is_file()
    assert (target / "credential.key").is_file()
    with pytest.raises(BootstrapError, match="Incomplete"):
        prepare_state(target)
    assert not (target / "bootstrap-token").exists()
    assert files(source) == before


def test_no_recovery_option_uses_existing_environment_default():
    root, source = fresh("default")
    key, identity = source.key_path.read_bytes(), source.identity_path.read_bytes()
    with patch.dict("os.environ", {"NEXUS_STATE_DIR": str(source.directory)}):
        with patch("aiohttp.web.run_app") as run, patch.object(recovery, "recreate_state", side_effect=AssertionError("not selected")):
            assert main([]) == 0
    assert run.call_args.kwargs["host"] == "127.0.0.1"
    assert run.call_args.kwargs["port"] == 8765
    assert source.key_path.read_bytes() == key
    assert source.identity_path.read_bytes() == identity
