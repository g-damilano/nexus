"""Bounded fixed-schema events; no network, processes, profiles or runtime I/O."""
from datetime import datetime, timezone

import pytest

from nexus.management.events import EventRequestError, ManagementEvents


def emit(ring, **kwargs):
    ring.append("create", "saved", 200, **kwargs)


def test_exact_schema_UTC_monotonic_sequence_and_defensive_copy():
    ring = ManagementEvents(clock=lambda: 1796299200.125)
    emit(ring, service_id="service-a")
    emit(ring)
    page = ring.page({})
    first, second = page["events"]
    assert set(first) == {"event_id", "sequence", "timestamp", "severity", "kind",
        "outcome", "message", "service_id", "action", "http_status", "scope", "runtime_applied"}
    assert first["timestamp"] == datetime.fromtimestamp(1796299200.125, timezone.utc).isoformat(
        timespec="microseconds").replace("+00:00", "Z")
    assert first["event_id"] == f"{page['generation']}:1"
    assert [first["sequence"], second["sequence"]] == [1, 2]
    assert first["runtime_applied"] is False and first["service_id"] == "service-a"
    first["message"] = "untrusted mutation"
    assert ring.page({})["events"][0]["message"] != "untrusted mutation"
    assert page["gap"] == "initial_memory_window"
    assert page["retention"] == "process_memory_only"
    assert "not_runtime_logs_or_health" in page["coverage"]


def test_512_retention_page_limit_eviction_and_current_cursor():
    ring = ManagementEvents()
    emit(ring)
    cursor = ring.page({})["cursor"]
    for _ in range(513):
        emit(ring)
    page = ring.page({"cursor": cursor, "limit": "128"})
    assert len(ring._rows) == 512 and page["evicted"] == 2
    assert page["oldest_sequence"] == 3 and page["latest_sequence"] == 514
    assert page["gap"] == "evicted" and len(page["events"]) == 128
    sequences = [row["sequence"] for row in page["events"]]
    while page["has_more"]:
        page = ring.page({"cursor": page["cursor"], "limit": "128"})
        assert page["gap"] is None
        sequences += [row["sequence"] for row in page["events"]]
    assert sequences == list(range(3, 515))
    assert ring.page({"cursor": page["cursor"]})["events"] == []


def test_restart_new_generation_discloses_gap_even_empty():
    old, new = ManagementEvents(), ManagementEvents()
    emit(old)
    cursor = old.page({})["cursor"]
    page = new.page({"cursor": cursor})
    assert page["generation"] != old.generation
    assert page["gap"] == "generation_changed" and page["events"] == []
    assert page["retention"] == "process_memory_only"
    emit(new)
    assert new.page({"cursor": cursor})["events"][0]["sequence"] == 1


def test_combined_canonical_service_severity_time_pagination_no_loss():
    now = [1796299200.0]
    ring = ManagementEvents(clock=lambda: now[0])
    for index in range(8):
        now[0] += 1
        ring.append("plan", "blocked" if index % 2 else "allowed", 200,
                    service_id="a" if index < 6 else "b")
    all_rows = ring.page({})["events"]
    filters = {"service": "a", "severity": "warning",
               "since": all_rows[1]["timestamp"], "until": all_rows[5]["timestamp"], "limit": "1"}
    page = ring.page(filters, services={"a", "b"})
    selected = page["events"]
    while page["has_more"]:
        page = ring.page({**filters, "cursor": page["cursor"]}, services={"a", "b"})
        selected += page["events"]
    assert [row["sequence"] for row in selected] == [2, 4, 6]
    assert page["cursor"].endswith(":8")
    # No matches still advances; filters never cause polling amplification.
    assert ring.page({"severity": "error"})["cursor"].endswith(":8")
    assert ring.sequence == 8


@pytest.mark.parametrize("filters", [
    [], None, {"secret": "canary"}, {"limit": True}, {"limit": 2}, {"limit": "0"},
    {"limit": "-1"}, {"limit": "01"}, {"limit": "129"}, {"limit": "999"},
    {"limit": "1.0"}, {"severity": "debug"}, {"severity": "INFO"},
    {"severity": ""}, {"service": "unknown-secret-alias"}, {"service": "a" * 49},
    {"service": "../secret"}, {"service": "UPPER"}, {"cursor": "x" * 81},
    {"cursor": "secret"}, {"cursor": "0" * 32 + ":-1"}, {"cursor": "0" * 32 + ":01"},
    {"since": "2026-12-03"}, {"since": "2026-99-03T00:00:00.000000Z"},
    {"since": "2026-12-03T00:00:00.000000+00:00"},
    {"since": "1969-12-03T00:00:00.000000Z"},
    {"since": "2026-12-04T00:00:00.000000Z", "until": "2026-12-03T00:00:00.000000Z"},
])
def test_strict_filter_types_bounds_no_reflection(filters):
    ring = ManagementEvents()
    with pytest.raises(EventRequestError) as failure:
        ring.page(filters)
    assert str(failure.value) == ""
    assert ring.sequence == 0


def test_future_current_generation_cursor_is_rejected():
    ring = ManagementEvents()
    with pytest.raises(EventRequestError):
        ring.page({"cursor": ring.generation + ":1"})


@pytest.mark.parametrize("identity", ["../secret", "https://secret", "SECRET", "a" * 49, {}, [], None])
def test_unsafe_identity_is_never_stringified(identity):
    ring = ManagementEvents()
    emit(ring, service_id=identity)
    assert ring.page({})["events"][0]["service_id"] is None


def test_append_failure_is_delivery_loss_not_operation_failure(monkeypatch):
    ring = ManagementEvents(clock=lambda: float("nan"))
    ring.record("action", "applied", 200)
    assert ring.sequence == 0 and ring.delivery_failures == 1
    assert ring.page({})["delivery_failures"] == 1
    assert ring.page({})["events"] == []


@pytest.mark.parametrize("operation,outcome,status,action", [
    ("secret", "saved", 200, None), ("create", "secret", 200, None),
    ("create", "saved", True, None), ("create", "saved", 600, None),
    ("action", "applied", 200, "secret"),
])
def test_internal_enums_do_not_accept_arbitrary_messages(operation, outcome, status, action):
    ring = ManagementEvents()
    ring.record(operation, outcome, status, action=action)
    assert ring.page({})["events"] == [] and ring.delivery_failures == 1
