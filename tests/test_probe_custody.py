"""Custody bytes/schema and ownership counterexamples; synthetic private files."""
import json
from pathlib import Path
import stat
from types import SimpleNamespace

import pytest

from nexus.management import probe_custody as custody
from nexus.management import probe_supervisor as supervisor


def metadata(**changes):
    return SimpleNamespace(**(dict(st_uid=0, st_mode=stat.S_IFREG | 0o600,
                                   st_nlink=1, st_size=100) | changes))


@pytest.mark.parametrize("changes", [
    {"st_uid": 1001}, {"st_mode": stat.S_IFREG | 0o644},
    {"st_mode": stat.S_IFLNK | 0o600}, {"st_nlink": 2}, {"st_size": 513 * 1024},
])
def test_root_journal_rejects_foreign_readable_linked_or_oversized_metadata(changes):
    with pytest.raises(custody.CustodyError):
        custody.root_file(metadata(**changes), custody.CustodyJournal.MAX_BYTES)


def test_root_journal_metadata_accepts_root_private_regular_single_link():
    custody.root_file(metadata(), custody.CustodyJournal.MAX_BYTES)


@pytest.fixture
def journal(tmp_path, monkeypatch):
    monkeypatch.setattr(custody, "root_directory", lambda *args, **kwargs: None)
    monkeypatch.setattr(custody, "root_file", lambda *args, **kwargs: None)
    return custody.CustodyJournal(tmp_path)


def test_missing_metadata_is_not_fresh_when_unknown_files_remain(journal):
    (journal.directory / "generation-unknown").mkdir()
    with pytest.raises(custody.CustodyError, match="metadata_missing"):
        journal.load()


def test_atomic_private_journal_roundtrip_contains_no_default_key(journal):
    assert journal.load() is None
    record = dict(version=1, clean=False, ticket="synthetic", baseline=[[]] * 6)
    journal.save(record)
    assert journal.load() == record
    assert sorted(p.name for p in journal.directory.iterdir()) == ["probe-custody.json"]


@pytest.mark.parametrize("raw", [
    b'{"clean":true,"clean":false}', b'{"baseline":NaN}',
    b'{"baseline":Infinity}', b'{"clean":', b" " * (512 * 1024 + 1),
])
def test_corrupt_or_ambiguous_custody_is_not_overwritten_or_adopted(journal, raw):
    journal.path.write_bytes(raw)
    with pytest.raises((ValueError, custody.CustodyError)):
        journal.load()
    assert journal.path.read_bytes() == raw


def test_failed_atomic_replace_preserves_prior_record(journal, monkeypatch):
    original = {"clean": False}
    journal.save(original)
    def fail(*args):
        raise OSError("synthetic replace failure")
    monkeypatch.setattr(custody.os, "replace", fail)
    with pytest.raises(OSError):
        journal.save({"clean": True})
    assert journal.load() == original
    assert sorted(p.name for p in journal.directory.iterdir()) == ["probe-custody.json"]


def test_custody_size_limit_checked_before_replacement(journal):
    journal.save({"clean": False})
    with pytest.raises(custody.CustodyError):
        journal.save({"oversized": "x" * journal.MAX_BYTES})
    assert journal.load() == {"clean": False}


def test_supervisor_not_imported_by_default_management_bootstrap():
    root = Path(__file__).resolve().parents[1]
    for name in ("bootstrap.py", "server.py"):
        raw = (root / "src/nexus/management" / name).read_text()
        assert "probe_supervisor" not in raw and "SupervisorPermit" not in raw
