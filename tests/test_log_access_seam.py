"""Frozen oracle for the ND-10 bounded log-access seam (D02 implementation lane).

Population locked 2026-12-09 before implementation. Source-only, fixture-only:
no host, network, process, file, loguru handler or global sink involvement.
Invariants exercised: INV04 (no live/uptime claims from static evidence),
INV08 (secret/data protections), INV10 (capabilities retained behind auth).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from scripts import log_access_seam as seam

ROOT = Path(__file__).resolve().parents[1]
SEAM = ROOT / "scripts" / "log_access_seam.py"

BASE = datetime(2026, 12, 9, 12, 0, 0, tzinfo=timezone.utc)


def grant(*caps, subject="op-1", expires=None):
    return seam.AccessGrant(
        subject=subject,
        capabilities=frozenset(caps),
        expires_at=expires if expires is not None else BASE + timedelta(hours=1),
    )


def record(severity="info", service="vpn", message="started", *, at=None, cid="c-1", **extra):
    row = {
        "timestamp": at if at is not None else BASE,
        "severity": severity,
        "service": service,
        "message": message,
        "correlation_id": cid,
    }
    row.update(extra)
    return row


def window(*rows):
    w = seam.LogWindow(seam.RETENTION_CAP)
    for row in rows:
        w.ingest(row)
    return w


def query(w, **kwargs):
    kwargs.setdefault("grant", grant(seam.CAN_LOG_READ))
    kwargs.setdefault("now", BASE + timedelta(minutes=1))
    return seam.query(w, **kwargs)


# --- constants / placement contract -----------------------------------------

def test_constants_match_log_r_precedent():
    assert seam.RETENTION_CAP == 256
    assert seam.QUERY_ROW_CAP == 64
    assert seam.MESSAGE_CAP == 400


def test_module_is_source_only_and_import_clean():
    # Execute the seam under a private module name: the import must not pull
    # loguru or nexus, and must not attach global sinks. (safe_pytest blocks
    # subprocesses and tests/__init__.py installs a loguru stub, so isolation
    # is proven in-process via sys.modules delta plus module-namespace check.)
    spec = importlib.util.spec_from_file_location("log_access_seam_probe", SEAM)
    module = importlib.util.module_from_spec(spec)
    before = set(sys.modules)
    sys.modules["log_access_seam_probe"] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop("log_access_seam_probe", None)
    pulled = set(sys.modules) - before
    assert "loguru" not in pulled, "seam imported loguru at import time"
    assert not any(name == "nexus" or name.startswith("nexus.")
                   for name in pulled), "seam imported nexus at import time"
    # No global logger object may be captured or exposed by the seam.
    assert not hasattr(module, "logger"), "seam exposes a module-level logger"
    loguru_module = sys.modules.get("loguru")
    logger_obj = getattr(loguru_module, "logger", None)
    for name in dir(module):
        if name.startswith("__"):
            continue
        assert getattr(module, name) is not logger_obj, \
            f"seam captured the global loguru logger as {name!r}"


# --- grant gate (pure predicate; not HTTP auth) ------------------------------

def test_grant_gate_allows_listed_capability():
    assert seam.authorized(grant(seam.CAN_LOG_READ), seam.CAN_LOG_READ, BASE) is True


def test_grant_gate_rejects_missing_capability():
    assert seam.authorized(grant(seam.CAN_LOG_EXPORT), seam.CAN_LOG_READ, BASE) is False


def test_grant_gate_rejects_expired_grant():
    stale = grant(seam.CAN_LOG_READ, expires=BASE - timedelta(seconds=1))
    assert seam.authorized(stale, seam.CAN_LOG_READ, BASE) is False


def test_grant_gate_rejects_boundary_expiry():
    edge = grant(seam.CAN_LOG_READ, expires=BASE)
    assert seam.authorized(edge, seam.CAN_LOG_READ, BASE) is False


def test_grant_gate_rejects_naive_now_and_naive_expiry():
    naive = grant(seam.CAN_LOG_READ, expires=BASE.replace(tzinfo=None))
    assert seam.authorized(naive, seam.CAN_LOG_READ, BASE) is False
    assert seam.authorized(grant(seam.CAN_LOG_READ), seam.CAN_LOG_READ,
                           BASE.replace(tzinfo=None)) is False


def test_require_authorized_raises_without_leaking_detail():
    with pytest.raises(seam.AccessDenied) as err:
        seam.require_authorized(grant(), seam.CAN_LOG_READ, BASE)
    assert "denied" in str(err.value).lower()
    assert "password" not in str(err.value).lower()


def test_query_without_grant_is_refused():
    with pytest.raises(seam.AccessDenied):
        seam.query(window(record()), grant=None, now=BASE)


def test_query_with_expired_grant_is_refused():
    stale = grant(seam.CAN_LOG_READ, expires=BASE - timedelta(seconds=1))
    with pytest.raises(seam.AccessDenied):
        seam.query(window(record()), grant=stale, now=BASE)


def test_query_with_wrong_capability_is_refused():
    with pytest.raises(seam.AccessDenied):
        seam.query(window(record()), grant=grant("admin"), now=BASE)


# --- bounded ingestion / retention ------------------------------------------

def test_retention_cap_evicts_oldest_and_reports_honestly():
    w = seam.LogWindow(seam.RETENTION_CAP)
    evicted = 0
    for i in range(seam.RETENTION_CAP + 10):
        w.ingest(record(message=f"m{i}", at=BASE + timedelta(seconds=i)))
    snap = w.snapshot()
    assert len(snap["rows"]) == seam.RETENTION_CAP
    assert snap["evicted"] == 10
    assert snap["rows"][-1]["message"].endswith("m265")  # newest kept
    assert snap["rows"][0]["message"].endswith("m10")    # oldest 10 dropped


def test_ingest_returns_copied_rows_not_shared_state():
    w = window(record(message="alpha"))
    snap = w.snapshot()
    snap["rows"][0]["message"] = "mutated"
    assert w.snapshot()["rows"][0]["message"] == "alpha"


def test_query_limit_capped_at_query_row_cap():
    w = window(*[record(message=f"m{i}", at=BASE + timedelta(seconds=i))
                 for i in range(100)])
    result = query(w, limit=seam.QUERY_ROW_CAP)
    assert len(result["rows"]) <= seam.QUERY_ROW_CAP
    assert result["metadata"]["omitted_by_cap"] == 100 - seam.QUERY_ROW_CAP
    assert result["metadata"]["matched"] == 100


def test_unbounded_query_attempts_are_rejected_or_capped():
    w = window(record())
    with pytest.raises(seam.InvalidQuery):
        query(w, limit=seam.QUERY_ROW_CAP + 1)
    with pytest.raises(seam.InvalidQuery):
        query(w, limit=0)
    with pytest.raises(seam.InvalidQuery):
        query(w, limit=-1)
    with pytest.raises(seam.InvalidQuery):
        query(w, limit="64")
    with pytest.raises(seam.InvalidQuery):
        query(w, limit=None)  # None must not mean "everything"


def test_query_returns_newest_rows_and_copies_only():
    w = window(*[record(message=f"m{i}", at=BASE + timedelta(seconds=i))
                 for i in range(10)])
    result = query(w, limit=3)
    assert [row["message"][-1] for row in result["rows"]] == ["9", "8", "7"]
    result["rows"][0]["message"] = "mutated"
    assert w.snapshot()["rows"][-1]["message"].endswith("m9")


# --- fixed projection --------------------------------------------------------

def test_projection_exposes_only_fixed_primitive_fields():
    w = window(record(message="hello", cid="c-9"))
    row = query(w)["rows"][0]
    assert set(row) == {"timestamp", "severity", "service", "message", "correlation_id"}


def test_timestamp_is_iso_utc_and_naive_records_rejected():
    w = window(record(at=datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)))
    assert query(w)["rows"][0]["timestamp"].startswith("2026-01-02T03:04:05")
    with pytest.raises(seam.InvalidQuery):
        window(record(at=BASE.replace(tzinfo=None)))  # naive timestamp fails closed


def test_unknown_severity_rejected_fail_closed():
    with pytest.raises(seam.InvalidQuery):
        window(record(severity="fatal"))


def test_malformed_records_rejected_without_echoing_content():
    with pytest.raises(seam.InvalidQuery) as err:
        window({"message": "s3cr3t-token=abc", "severity": "info"})
    assert "s3cr3t" not in str(err.value)


# --- redaction ---------------------------------------------------------------

def test_redaction_scrubs_passwords_and_tokens():
    w = window(record(message="login user=ann password=hunter2 token=abc123XYZ"))
    message = query(w)["rows"][0]["message"]
    assert "hunter2" not in message
    assert "abc123XYZ" not in message
    assert "password" not in message.lower() or "redacted" in message.lower()


def test_redaction_scrubs_bearer_and_private_key_material():
    w = window(record(message="Authorization: Bearer eyJhbGci.secret.value "
                              "-----BEGIN OPENVPN KEY----- MIIDAAAA"))
    message = query(w)["rows"][0]["message"]
    assert "eyJhbGci" not in message
    assert "MIIDAAAA" not in message


def test_redaction_scrubs_raw_ipv4_by_default():
    w = window(record(message="peer 10.20.30.40 port 1194"))
    message = query(w)["rows"][0]["message"]
    assert "10.20.30.40" not in message
    assert "redacted" in message.lower()


def test_redaction_scrubs_ipv6_and_ipv4_mapped_forms():
    w = window(record(message="addr fe80::1c2d:3e4f:5a6b:7c8d and ::ffff:10.0.0.1"))
    message = query(w)["rows"][0]["message"]
    assert "fe80::1c2d" not in message
    assert "10.0.0.1" not in message


def test_redaction_scrubs_attached_exception_text():
    w = window(record(message="attempt failed",
                      exception="Traceback: ConnectionError to 93.184.216.34 "
                                "password=hunter2"))
    message = query(w)["rows"][0]["message"]
    assert "Traceback" not in message
    assert "93.184.216.34" not in message
    assert "hunter2" not in message


def test_redaction_scrubs_exception_like_keys_and_long_messages():
    w = window(record(message="x" * 5000, exc_info={"type": "SecretError"}))
    message = query(w)["rows"][0]["message"]
    assert len(message) <= seam.MESSAGE_CAP
    assert "SecretError" not in message


def test_redaction_never_raises_on_hostile_message():
    class Hostile:
        def __str__(self):
            raise RuntimeError("boom")

    w = seam.LogWindow(seam.RETENTION_CAP)
    w.ingest(record(message=Hostile()))  # must not explode or echo
    snap = w.snapshot()
    assert len(snap["rows"]) == 1


# --- filters: conjunction, never widening -----------------------------------

def test_severity_filter_narrows_and_never_widens():
    w = window(record(severity="info"), record(severity="error"))
    full = query(w)
    filtered = query(w, severity="error")
    assert len(full["rows"]) == 2
    assert len(filtered["rows"]) <= len(full["rows"])
    assert {row["severity"] for row in filtered["rows"]} == {"error"}


def test_service_filter_narrows_and_never_widens():
    w = window(record(service="vpn"), record(service="dns"))
    filtered = query(w, service="dns")
    assert len(filtered["rows"]) <= 2
    assert {row["service"] for row in filtered["rows"]} == {"dns"}


def test_time_window_filters_are_inclusive_and_ordered():
    w = window(*[record(at=BASE + timedelta(seconds=i)) for i in range(10)])
    result = query(w, since=BASE + timedelta(seconds=3),
                   until=BASE + timedelta(seconds=5))
    stamps = [row["timestamp"] for row in result["rows"]]
    assert len(stamps) == 3
    with pytest.raises(seam.InvalidQuery):
        query(w, since=BASE + timedelta(seconds=5),
              until=BASE + timedelta(seconds=3))


def test_naive_filter_bounds_rejected():
    w = window(record())
    with pytest.raises(seam.InvalidQuery):
        query(w, since=BASE.replace(tzinfo=None))


def test_combined_filters_conjunction_does_not_widen():
    w = window(record(severity="info", service="vpn"),
               record(severity="error", service="vpn"),
               record(severity="error", service="dns"))
    full = query(w)
    combo = query(w, severity="error", service="vpn")
    assert len(combo["rows"]) <= len(full["rows"])
    assert len(combo["rows"]) == 1
    assert combo["rows"][0]["service"] == "vpn"


def test_unknown_service_filter_narrows_to_empty_not_all():
    w = window(record(service="vpn"))
    result = query(w, service="nope")
    assert result["rows"] == []
    assert result["metadata"]["matched"] == 0


def test_invalid_severity_filter_rejected():
    w = window(record())
    with pytest.raises(seam.InvalidQuery):
        query(w, severity="fatal")


# --- export digest custody ---------------------------------------------------

def digest_for(rows, **meta):
    return seam.export_digest(rows, **meta)


def test_export_digest_stable_for_identical_content():
    w = window(record(message="same"))
    a = query(w)
    b = query(w)
    assert digest_for(a["rows"], window_meta=a["metadata"]) == \
        digest_for(b["rows"], window_meta=b["metadata"])


def test_export_digest_changes_on_any_content_change():
    w = window(record(message="alpha"))
    base = query(w)
    base_digest = digest_for(base["rows"], window_meta=base["metadata"])
    variants = [
        ([dict(base["rows"][0], message="beta")], base["metadata"]),
        ([dict(base["rows"][0], severity="error")], base["metadata"]),
        ([dict(base["rows"][0], service="dns")], base["metadata"]),
        ([dict(base["rows"][0], correlation_id="c-2")], base["metadata"]),
        ([], base["metadata"]),
        (base["rows"], dict(base["metadata"], matched=99)),
        (base["rows"], dict(base["metadata"], truncated=True)),
    ]
    for rows, meta in variants:
        assert digest_for(rows, window_meta=meta) != base_digest


def test_export_digest_is_sha256_hex_over_canonical_bytes():
    w = window(record(message="alpha"))
    result = query(w)
    canonical = json.dumps(
        {"rows": result["rows"], "row_count": len(result["rows"]),
         "window": result["metadata"]},
        sort_keys=True, ensure_ascii=True, separators=(",", ":"),
    ).encode("utf-8")
    expected = hashlib.sha256(canonical).hexdigest()
    assert digest_for(result["rows"], window_meta=result["metadata"]) == expected


def test_export_digest_never_claims_durable_save():
    w = window(record(message="alpha"))
    result = query(w)
    receipt = seam.export_receipt(result)
    text = json.dumps(receipt).lower()
    assert receipt["digest"].startswith(("a", "b", "c", "d", "e", "f", "0", "1",
                                         "2", "3", "4", "5", "6", "7", "8", "9"))
    assert "saved" not in text and "persisted" not in text and "durably" not in text
    assert "not_durable" in text or "volatile" in text


# --- metadata honesty ---------------------------------------------------------

def test_metadata_reports_omissions_never_fabricates_completeness():
    w = window(*[record(message=f"m{i}", at=BASE + timedelta(seconds=i))
                 for i in range(70)])
    result = query(w, limit=64)
    meta = result["metadata"]
    assert meta["matched"] == 70
    assert meta["returned"] == 64
    assert meta["omitted_by_cap"] == 6
    assert meta["complete"] is False


def test_metadata_marks_empty_window_not_error():
    result = query(seam.LogWindow(seam.RETENTION_CAP))
    assert result["rows"] == []
    assert result["metadata"]["matched"] == 0
    assert result["metadata"]["complete"] is True


def test_metadata_reports_eviction_from_retention():
    w = seam.LogWindow(seam.RETENTION_CAP)
    for i in range(seam.RETENTION_CAP + 3):
        w.ingest(record(message=f"m{i}"))
    result = query(w)
    assert result["metadata"]["evicted"] == 3
    assert result["metadata"]["complete"] is False


def test_window_state_is_volatile_not_durable_or_health():
    result = query(seam.LogWindow(seam.RETENTION_CAP))
    text = json.dumps(result).lower()
    assert "volatile" in text
    assert "not_health" in text or "not health" in text


# --- no side effects ----------------------------------------------------------

def test_seam_touches_no_global_loguru_state():
    # Stub-safe: under safe_pytest, loguru is a no-op dummy (tests/__init__.py),
    # so prove the seam captures no logger and its public surface is inert —
    # invoking query/export must not reach any global logging object.
    from loguru import logger
    w = window(record(message="check"))
    seam.export_receipt(query(w))
    for name in dir(seam):
        if name.startswith("__"):
            continue
        assert getattr(seam, name) is not logger, \
            f"seam exposes the global loguru logger as {name!r}"


def test_seam_has_no_network_file_or_process_references():
    source = SEAM.read_text(encoding="utf-8")
    for token in ("socket", "subprocess", "open(", "os.system", "urllib",
                  "requests.", "http.client"):
        assert token not in source, f"seam references {token}"


def test_seam_placed_outside_packaged_source_and_mirror():
    # scripts/ is deliberately outside src/nexus (packaged) and nexus/ (mirror).
    assert seam.__file__.startswith(str(ROOT / "scripts"))
    assert "src/nexus" not in seam.__file__.replace("\\", "/")
    assert not seam.__file__.replace("\\", "/").startswith("nexus/")