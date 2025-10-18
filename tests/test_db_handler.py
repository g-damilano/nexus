import pytest

from nexus.database.db_handler import DBHandler


@pytest.mark.asyncio
async def test_db_handler_serialises_and_recovers_bytes(tmp_path):
    handler = DBHandler(tmp_path / "records.sqlite")
    payload = {
        "kind": "transaction_result",
        "body": b"hello",
        "nested": {"blob": b"\x00\x01"},
    }

    await handler.write(payload)

    rows = await handler.read()
    assert rows
    record = rows[0]
    assert record["kind"] == "transaction_result"
    assert record["body"] == b"hello"
    assert record["nested"]["blob"] == b"\x00\x01"


@pytest.mark.asyncio
async def test_db_handler_batch_write_handles_bytes(tmp_path):
    handler = DBHandler(tmp_path / "batch.sqlite")
    records = [
        {"kind": "transaction_result", "body": b"alpha"},
        {"kind": "transaction_attempt", "history": [b"beta", {"gamma": b"delta"}]},
    ]

    await handler.batch_write(records)

    rows = await handler.read(2)
    kinds = {row["kind"] for row in rows}
    assert kinds == {"transaction_result", "transaction_attempt"}
    recovered = next(row for row in rows if row["kind"] == "transaction_result")
    assert recovered["body"] == b"alpha"
    recovered_attempt = next(row for row in rows if row["kind"] == "transaction_attempt")
    assert recovered_attempt["history"][0] == b"beta"
    assert recovered_attempt["history"][1]["gamma"] == b"delta"
