"""Correct only the illegal service fixture; retain failed original unchanged."""
import copy
import hashlib
import json

import pytest

from nexus.runtime_config import RuntimeConfig
from tests.test_management_advanced_pool_settings import document, make_store, regions


@pytest.mark.parametrize("region", ["*", "west"])
@pytest.mark.parametrize("changes", [{"main": 7}, {"rotation_interval": -2.5}])
def test_numeric_mapping_equivalence_and_precise_affected_revision(tmp_path, region, changes):
    data = document()
    data["vpn_pool_roles"]["*"] = 2
    data["services"]["9013"] = {
        "service_id": "west", "endpoint_ids": ["east:a"],
        "desired_revision": 5, "applied_revision": 4,
    }
    store, path = make_store(tmp_path, data)
    revision = store.advanced_pool_snapshot()["revision"]
    result = store.edit_advanced_pool_settings(
        expected_revision=revision, region=region, **changes)
    saved = json.loads(path.read_bytes())
    runtime_data = dict(saved)
    runtime_data.pop("credentials")
    runtime = RuntimeConfig.from_dict(runtime_data)
    for key, row in regions(result["snapshot"]).items():
        assert {name: row[name] for name in ("main", "backup", "discovery", "rotation_interval")} == runtime.vpn_pool_roles[key].to_dict()
    expected_document = copy.deepcopy(data)
    affected = "9012" if region == "*" else "9013"
    expected_document["services"][affected]["desired_revision"] += 1
    if "rotation_interval" in changes:
        expected_document["vpn_pool_roles"][region] = {
            "main": data["vpn_pool_roles"][region], **changes}
    else:
        expected_document["vpn_pool_roles"][region] = changes["main"]
    assert saved == expected_document
    assert result["snapshot"]["revision"] == hashlib.sha256(path.read_bytes()).hexdigest()
