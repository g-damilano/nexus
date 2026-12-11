"""Minimal synthetic LOG-Q caller controls; canonical source, no network."""
import json
from unittest.mock import Mock

import pytest

from nexus.observability.runtime_logs import RuntimeLogSource
from tests.test_runtime_log_query import (
    env, seed, query, T0, T2, UNAVAILABLE,
)


def facts(control, **values):
    print("LQ_FACT " + json.dumps(dict(control=control, **values), sort_keys=True))


@pytest.mark.asyncio
async def test_matching_older_ring_record_cannot_refill_retrieved_snapshot(env, monkeypatch):
    e = env
    # T0 rows15..206 remain retained but are outside newest64.
    seed(e, [T0] * 206 + [T2] * 64)
    await e.browser.login(e.state)
    before = e.source.snapshot(64)
    real = e.source.snapshot
    spy = Mock(wraps=real)
    monkeypatch.setattr(e.source, "snapshot", spy)
    response = await query(e, from_utc=T0, to_utc=T0, limit=1)
    result = json.loads(response.text)
    facts("LQ-NO-OLDER-REFILL", status=response.status, calls=spy.call_count,
          retrieved=result["retrieved_count"], matched=result["matched_count"],
          returned=result["returned_count"], upstream_truncated=result["source_snapshot"]["truncated"],
          upstream_evicted=result["source_snapshot"]["evicted"])
    assert response.status == 200
    spy.assert_called_once_with(64)
    assert result["rows"] == [] and result["retrieved_count"] == 64
    assert result["matched_count"] == result["returned_count"] == result["query_truncated"] == 0
    assert result["source_snapshot"] == {k: v for k, v in before.items() if k != "rows"}
    assert result["source_snapshot"]["truncated"] == 192
    assert result["source_snapshot"]["evicted"] == 14
    assert real(64) == before


@pytest.mark.asyncio
async def test_source_replacement_during_serialization_discards_export(env, monkeypatch):
    import nexus.management.server as server
    e = env
    seed(e)
    await e.browser.login(e.state)
    replacement = RuntimeLogSource()
    unread = Mock(side_effect=AssertionError("HELDOUT REPLACEMENT READ"))
    monkeypatch.setattr(replacement, "snapshot", unread)
    captured = Mock(wraps=e.source.snapshot)
    monkeypatch.setattr(e.source, "snapshot", captured)
    serialize = server.web.json_response
    def replace_after_serialization(data, **kwargs):
        response = serialize(data, **kwargs)
        if data.get("contract") == "nexus.runtime-log-query/1":
            e.manager.runtime_log_source = replacement
        return response
    monkeypatch.setattr(server.web, "json_response", replace_after_serialization)
    response = await query(e, export=True)
    facts("LQ-SERIALIZATION-SOURCE-DRIFT", status=response.status,
          captured_calls=captured.call_count, replacement_calls=unread.call_count,
          attachment="Content-Disposition" in response.headers)
    assert response.status == 503 and json.loads(response.text) == UNAVAILABLE
    assert "Content-Disposition" not in response.headers
    captured.assert_called_once_with(64)
    unread.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("stamp", [
    "1970-01-01T00:00:00.000000Z", "9998-12-31T23:59:59.999999Z",
])
async def test_supported_time_year_boundaries_are_inclusive(env, monkeypatch, stamp):
    e = env
    seed(e, [stamp])
    await e.browser.login(e.state)
    captured = Mock(wraps=e.source.snapshot)
    monkeypatch.setattr(e.source, "snapshot", captured)
    response = await query(e, from_utc=stamp, to_utc=stamp, limit=1)
    result = json.loads(response.text)
    facts("LQ-VALID-YEAR-BOUNDARY", year=stamp[:4], status=response.status,
          retrieved=result["retrieved_count"], matched=result["matched_count"],
          returned=result["returned_count"], calls=captured.call_count)
    assert response.status == 200
    assert result["rows"][0]["timestamp"] == stamp
    assert result["retrieved_count"] == result["matched_count"] == result["returned_count"] == 1
    assert result["query_truncated"] == 0
    captured.assert_called_once_with(64)
