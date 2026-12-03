"""Synthetic coordinator counterexample: observed replacement CAS race."""
import json

import pytest

from nexus.management.configuration import ConfigurationStore, RevisionConflict


def test_observed_replace_race_then_restore_cannot_resurrect_identity(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"services": {}}), encoding="utf-8")
    store = ConfigurationStore(path)
    initial = store.snapshot()
    store.create_service(
        expected_revision=initial["revision"], service_id="owned",
        port=8001, endpoint_ids=["a"], region="UK",
    )
    before = store.management_snapshot()
    original = path.read_bytes()
    token = before["services"][0]["incarnation"]
    real_read = type(path).read_bytes
    reads = 0

    def read_bytes(candidate):
        nonlocal reads
        if candidate == path:
            reads += 1
            if reads == 2:
                # _transact read succeeds; _replace's final CAS observes other bytes.
                path.write_bytes(original + b" ")
        return real_read(candidate)

    with monkeypatch.context() as scoped:
        scoped.setattr(type(path), "read_bytes", read_bytes)
        with pytest.raises(RevisionConflict):
            store.edit_service(
                expected_revision=before["revision"], service_id="owned",
                port=8002, expected_incarnation=token,
            )
    assert path.read_bytes() == original + b" "
    path.write_bytes(original)
    after = store.management_snapshot()
    assert after["revision"] == before["revision"]
    assert after["services"][0]["incarnation"] != token
