"""Independent held-out recovery boundaries. Synthetic private local state only."""
import os
from pathlib import Path

import pytest

from nexus.management.bootstrap import BootstrapError, instance_lock, prepare_state, private_write
from nexus.management.state_recreation import recreate_state

ROOT = Path(__file__).parent / "resources"


def case(name):
    root = ROOT / name
    root.mkdir(parents=True, exist_ok=False)
    return root, prepare_state(root / "source")


def critical(state):
    return {name: (state.directory / name).read_bytes()
            for name in ("instance-id", "credential.key", "configuration.json", "bootstrap-token", "bootstrap-auth.json")}


def test_existing_destination_sentinel_not_overwritten():
    root, source = case("existing")
    before = critical(source)
    destination = root / "destination"
    destination.mkdir()
    (destination / "sentinel").write_bytes(b"synthetic keep")
    with pytest.raises(BootstrapError):
        recreate_state(source.directory, destination)
    assert (destination / "sentinel").read_bytes() == b"synthetic keep"
    assert critical(source) == before


def test_absent_parent_never_created():
    root, source = case("parent")
    before = critical(source)
    with pytest.raises(BootstrapError):
        recreate_state(source.directory, root / "missing" / "destination")
    assert not (root / "missing").exists()
    assert critical(source) == before


def test_busy_source_key_and_auth_unchanged():
    root, source = case("busy")
    before = critical(source)
    with instance_lock(source.directory):
        with pytest.raises(BootstrapError, match="already using"):
            recreate_state(source.directory, root / "destination")
    assert not (root / "destination").exists()
    assert critical(source) == before


def test_hardlinked_configuration_no_source_lock_created():
    root, source = case("hardlink")
    os.link(source.config_path, root / "configuration-alias")
    before = critical(source)
    with pytest.raises(BootstrapError):
        recreate_state(source.directory, root / "destination")
    assert not (source.directory / ".management.lock").exists()
    assert not (root / "destination").exists()
    assert critical(source) == before


def test_unconfigured_copy_excludes_unknown_root_files():
    root, source = case("positive")
    private_write(source.directory / "excluded-history", b"synthetic excluded")
    before = critical(source)
    destination = recreate_state(source.directory, root / "destination")
    assert critical(source) == before
    assert destination.key_path.read_bytes() == source.key_path.read_bytes()
    assert destination.identity_path.read_bytes() == source.identity_path.read_bytes()
    assert destination.config_path.read_bytes() == source.config_path.read_bytes()
    assert not destination.token_path.exists()
    assert not destination.auth_path.exists()
    assert not (destination.directory / "excluded-history").exists()


def test_dotdot_alias_into_source_must_refuse_before_mutation():
    root, source = case("dotdot")
    (root / "detour").mkdir()
    before = critical(source)
    # No links or external writer: ordinary existing detour and lexical parent.
    destination = root / "detour" / ".." / "source" / "nested-recovery"
    assert destination.resolve().parent == source.directory.resolve()
    with pytest.raises(BootstrapError):
        recreate_state(source.directory, destination)
    assert not (source.directory / "nested-recovery").exists()
    assert critical(source) == before
